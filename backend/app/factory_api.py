"""Editorial factory API: live popularity, deterministic quiz generation and review."""

from __future__ import annotations

import json
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote
from urllib.request import Request, urlopen

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.data.facts import CATEGORY_META, FACT_BANK
from app.data.images import IMAGE_RIDDLES, attribution, media_page, media_url
from app.models.models import Category, Quiz, Question, AnswerOption
from app.models.factory import (
    FactoryTopic,
    FactorySource,
    QuizEditorial,
    QuestionEditorial,
    QuestionSource,
)

router = APIRouter(prefix="/api/factory", tags=["Quiz factory"])

QUIZ_FORMATS = [
    {
        "label": "Разминка · базовые факты",
        "group": "warmup",
        "mechanic": "choice",
        "time_limit_seconds": 0,
        "note": "Пять базовых фактов с выбором ответа. Каждый вопрос опирается на отдельную статью Wikipedia и цитату.",
    },
    {
        "label": "Угадай по изображению",
        "group": "image",
        "mechanic": "image_guess",
        "time_limit_seconds": 0,
        "note": "Пять разных изображений Wikimedia Commons. У каждого вопроса своя статья, страница файла, автор и лицензия.",
    },
    {
        "label": "Экспертный раунд",
        "group": "expert",
        "mechanic": "choice",
        "time_limit_seconds": 0,
        "note": "Пять более сложных фактов с выбором ответа. Набор не пересекается с разминкой и другими форматами.",
    },
    {
        "label": "Факт-чек: верно или неверно",
        "group": "factcheck",
        "mechanic": "true_false",
        "time_limit_seconds": 0,
        "note": "Отдельная механика: нужно оценить утверждение как верное или неверное.",
    },
    {
        "label": "Блиц · пять вопросов",
        "group": "blitz",
        "mechanic": "blitz",
        "time_limit_seconds": 20,
        "note": "Пять вопросов с ограничением 20 секунд на ответ. Таймер работает в плеере.",
    },
]

TOPIC_SLUGS = list(CATEGORY_META)
TOPICS_CACHE_TTL = 600
_topics_cache: dict = {"at": None, "data": None}


# ---------------------------------------------------------------------------
# Public sources and popularity


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _date_range() -> tuple[date, date]:
    end = _now().date() - timedelta(days=1)
    return end - timedelta(days=6), end


def _pageviews_url(article: str) -> str:
    return (
        "https://pageviews.wmcloud.org/?project=ru.wikipedia.org"
        f"&pages={quote(article.replace(' ', '_'))}&range=last-week"
    )


def _wiki_pageviews(article: str) -> tuple[int, date, date]:
    """Return seven-day user pageviews for one Russian Wikipedia article."""
    start, end = _date_range()
    encoded = quote(article.replace(" ", "_"), safe="")
    url = (
        "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        f"ru.wikipedia/all-access/user/{encoded}/daily/"
        f"{start:%Y%m%d}/{end:%Y%m%d}"
    )
    request = Request(
        url,
        headers={"User-Agent": "QuizForgePrototype/1.0 (educational local project)"},
    )
    with urlopen(request, timeout=8) as response:
        payload = json.loads(response.read().decode("utf-8"))
    views = sum(int(item.get("views", 0)) for item in payload.get("items", []))
    return views, start, end


def _ensure_source(
    db: Session,
    topic: FactoryTopic,
    url: str,
    title: str,
    publisher: str,
    excerpt: str,
    source_type: str,
) -> FactorySource:
    source = db.scalar(
        select(FactorySource).where(
            FactorySource.topic_id == topic.id,
            FactorySource.url == url,
        )
    )
    if source is None:
        source = FactorySource(
            topic_id=topic.id,
            url=url,
            title=title,
            publisher=publisher,
            excerpt=excerpt,
            source_type=source_type,
        )
        db.add(source)
        db.flush()
    else:
        source.title = title
        source.publisher = publisher
        source.excerpt = excerpt
        source.source_type = source_type
    return source


def _ensure_static_sources(
    db: Session, topic: FactoryTopic
) -> dict[str, FactorySource]:
    meta = CATEGORY_META[topic.slug]
    overview_url = (
        "https://ru.wikipedia.org/wiki/"
        + quote(meta["wiki_title"].replace(" ", "_"), safe="")
    )
    sources = {
        overview_url: _ensure_source(
            db,
            topic,
            overview_url,
            f"Справочная статья: {meta['wiki_title']}",
            "Wikipedia",
            "Обзорная статья по теме; проверяемая точка входа для фактчекинга.",
            "reference",
        )
    }
    if topic.source_mode == "live":
        url = _pageviews_url(meta["wiki_title"])
        sources[url] = _ensure_source(
            db,
            topic,
            url,
            f"Просмотры статьи «{meta['wiki_title']}»",
            "Wikimedia Pageviews",
            topic.popularity_reason,
            "trend_index",
        )
    for riddle in IMAGE_RIDDLES.get(topic.slug, []):
        sources[riddle["reference_url"]] = _ensure_source(
            db,
            topic,
            riddle["reference_url"],
            f"Wikipedia: {riddle['reference_title']}",
            "Wikipedia",
            f"Статья, подтверждающая факт визуального вопроса: {riddle['subject']}.",
            "reference",
        )
        page = media_page(riddle["file"])
        sources[page] = _ensure_source(
            db,
            topic,
            page,
            f"Изображение: {riddle['subject']}",
            "Wikimedia Commons",
            f"Файл изображения. {riddle['attribution']}.",
            "media",
        )
    return sources


def _ensure_fact_source(
    db: Session, topic: FactoryTopic, fact: dict
) -> FactorySource:
    source = fact["source"]
    return _ensure_source(
        db,
        topic,
        source["url"],
        f"Wikipedia: {source['title']}",
        "Wikipedia",
        source["quote"],
        "reference",
    )


def _ensure_topics(db: Session) -> list[FactoryTopic]:
    topics = {topic.slug: topic for topic in db.scalars(select(FactoryTopic)).all()}
    for slug, meta in CATEGORY_META.items():
        topic = topics.get(slug)
        if topic is None:
            topic = FactoryTopic(
                slug=slug,
                title=meta["title"],
                popularity=0,
                popularity_reason=(
                    "Популярность ещё не загружена. Нажмите «Обновить темы», "
                    "чтобы получить реальные просмотры Wikimedia Pageviews."
                ),
                source_mode="demo",
            )
            db.add(topic)
            db.flush()
            topics[slug] = topic
        else:
            topic.title = meta["title"]
    return [topics[slug] for slug in TOPIC_SLUGS]


def refresh_topics(db: Session) -> list[FactoryTopic]:
    """Fetch pageviews in parallel and update topics with short transactions."""
    topics = {topic.slug: topic for topic in _ensure_topics(db)}
    db.commit()

    fetched: dict[str, tuple[int, date, date] | None] = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {
            pool.submit(_wiki_pageviews, CATEGORY_META[slug]["wiki_title"]): slug
            for slug in TOPIC_SLUGS
        }
        for future in as_completed(futures):
            slug = futures[future]
            try:
                fetched[slug] = future.result()
            except Exception:
                fetched[slug] = None

    # Remove legacy Hacker News rows from older versions of the prototype.
    legacy_ids = [
        source.id
        for source in db.scalars(
            select(FactorySource).where(FactorySource.publisher.like("Hacker News%"))
        ).all()
    ]
    if legacy_ids:
        db.query(QuestionSource).filter(
            QuestionSource.source_id.in_(legacy_ids)
        ).delete(synchronize_session=False)
        db.query(FactorySource).filter(
            FactorySource.id.in_(legacy_ids)
        ).delete(synchronize_session=False)

    for slug in TOPIC_SLUGS:
        topic = topics[slug]
        meta = CATEGORY_META[slug]
        data = fetched.get(slug)
        if data is None:
            topic.popularity = 0
            topic.source_mode = "demo"
            topic.popularity_reason = (
                "Демо-режим: Wikimedia Pageviews сейчас недоступен. "
                "Число просмотров не подменяется фиктивным значением; "
                "повторите обновление позже или откройте источники."
            )
        else:
            views, start, end = data
            topic.popularity = views
            topic.source_mode = "live"
            topic.popularity_reason = (
                f"{views:,} просмотров статьи «{meta['wiki_title']}» "
                f"в русской Википедии за 7 дней ({start:%d.%m.%Y}–{end:%d.%m.%Y}). "
                "Это реальные просмотры Pageviews API, а не число совпадений в поиске."
            ).replace(",", " ")
        topic.updated_at = _now()
        _ensure_static_sources(db, topic)

    db.commit()
    _topics_cache.update(at=None, data=None)
    return sorted(topics.values(), key=lambda topic: (-topic.popularity, topic.id))


def _topic_payload(topic: FactoryTopic) -> dict:
    return {
        "id": topic.id,
        "slug": topic.slug,
        "title": topic.title,
        "popularity": topic.popularity,
        "popularity_reason": topic.popularity_reason,
        "source_mode": topic.source_mode,
        "metric_label": "Wikimedia Pageviews",
        "updated_at": topic.updated_at.isoformat(),
    }


@router.get("/topics")
def list_topics(db: Session = Depends(get_db)):
    """Read topics from SQLite. Network refresh is an explicit POST /refresh."""
    now = _now()
    cached_at = _topics_cache.get("at")
    if _topics_cache.get("data") is not None and cached_at is not None:
        if (now - cached_at).total_seconds() < TOPICS_CACHE_TTL:
            return _topics_cache["data"]
    _ensure_topics(db)
    db.commit()
    topics = db.scalars(
        select(FactoryTopic).order_by(
            FactoryTopic.popularity.desc(), FactoryTopic.id
        )
    ).all()
    data = [_topic_payload(topic) for topic in topics]
    _topics_cache.update(at=now, data=data)
    return data


@router.post("/refresh")
def refresh(db: Session = Depends(get_db)):
    topics = refresh_topics(db)
    return {
        "updated": len(topics),
        "topics": [_topic_payload(topic) for topic in topics],
    }


@router.get("/topics/{topic_id}/sources")
def topic_sources(topic_id: int, db: Session = Depends(get_db)):
    topic = db.get(FactoryTopic, topic_id)
    if not topic:
        raise HTTPException(404, "Тема не найдена")
    sources = db.scalars(
        select(FactorySource)
        .where(FactorySource.topic_id == topic_id)
        .order_by(FactorySource.id)
    ).all()
    return [
        {
            "id": source.id,
            "title": source.title,
            "url": source.url,
            "publisher": source.publisher,
            "excerpt": source.excerpt,
            "type": source.source_type,
        }
        for source in sources
    ]


# ---------------------------------------------------------------------------
# Generation


class GeneratePayload(BaseModel):
    topic_id: int


def _add_question(
    db: Session,
    quiz: Quiz,
    *,
    prompt: str,
    explanation: str,
    difficulty: int,
    options: list[tuple[str, bool]],
    mechanic: str,
    source: FactorySource,
    quote: str,
    image_url: str | None = None,
    image_attribution: str | None = None,
) -> Question:
    question = Question(
        quiz_id=quiz.id,
        prompt=prompt,
        explanation=explanation,
        difficulty=difficulty,
    )
    db.add(question)
    db.flush()
    db.add(
        QuestionEditorial(
            question_id=question.id,
            mechanic=mechanic,
            image_url=image_url,
            image_attribution=image_attribution,
            verified=False,
            edited=False,
        )
    )
    for text, is_correct in options:
        db.add(
            AnswerOption(
                question_id=question.id,
                text=text,
                is_correct=is_correct,
            )
        )
    db.add(
        QuestionSource(
            question_id=question.id,
            source_id=source.id,
            quote=quote,
        )
    )
    return question


@router.post("/generate")
def generate(payload: GeneratePayload, db: Session = Depends(get_db)):
    topic = db.get(FactoryTopic, payload.topic_id)
    if not topic:
        raise HTTPException(404, "Тема не найдена. Обновите список тем.")
    if topic.slug not in CATEGORY_META or topic.slug not in FACT_BANK:
        raise HTTPException(422, "Для этой темы нет проверенного банка фактов")

    meta = CATEGORY_META[topic.slug]
    category = db.scalar(select(Category).where(Category.name == meta["category"]))
    if category is None:
        category = Category(
            name=meta["category"],
            description=meta["description"],
        )
        db.add(category)
        db.flush()

    sources = _ensure_static_sources(db, topic)
    existing = db.execute(
        select(Quiz, QuizEditorial)
        .join(QuizEditorial, Quiz.id == QuizEditorial.quiz_id)
        .where(QuizEditorial.topic_id == topic.id)
        .order_by(Quiz.id)
    ).all()
    existing_titles = {
        quiz.title.split(": ", 1)[-1]
        for quiz, _ in existing
    }
    created: list[Quiz] = []

    for format_spec in QUIZ_FORMATS:
        label = format_spec["label"]
        if label in existing_titles:
            continue
        quiz = Quiz(
            category_id=category.id,
            title=f"{topic.title}: {label}",
            description=(
                "Сгенерировано QuizForge из проверяемого банка фактов. "
                "Перед публикацией редактор подтверждает каждый вопрос и источник."
            ),
            is_published=False,
        )
        db.add(quiz)
        db.flush()
        db.add(
            QuizEditorial(
                quiz_id=quiz.id,
                topic_id=topic.id,
                mechanic=format_spec["mechanic"],
                status="draft",
                generation_note=format_spec["note"],
                time_limit_seconds=format_spec["time_limit_seconds"],
            )
        )

        if format_spec["group"] == "image":
            riddles = IMAGE_RIDDLES.get(topic.slug, [])
            if len(riddles) < 5:
                raise HTTPException(
                    422,
                    "Для темы не хватает изображений для механики «Угадай по картинке»",
                )
            for riddle in riddles[:5]:
                question = _add_question(
                    db,
                    quiz,
                    prompt=riddle["prompt"],
                    explanation=riddle["explanation"],
                    difficulty=riddle.get("difficulty", 2),
                    options=[
                        (text, index == 0)
                        for index, text in enumerate(riddle["options"])
                    ],
                    mechanic="image_guess",
                    source=sources[riddle["reference_url"]],
                    quote=(
                        f"{riddle['subject']}. {riddle['explanation']} "
                        f"Источник медиа: {riddle['attribution']}."
                    ),
                    image_url=media_url(riddle["file"]),
                    image_attribution=attribution(riddle["file"]),
                )
                media_source = sources[media_page(riddle["file"])]
                db.add(
                    QuestionSource(
                        question_id=question.id,
                        source_id=media_source.id,
                        quote=riddle["attribution"],
                    )
                )
        else:
            facts = FACT_BANK[topic.slug][format_spec["group"]]
            if len(facts) < 5:
                raise HTTPException(422, "В банке фактов недостаточно вопросов")
            for fact in facts[:5]:
                source = _ensure_fact_source(db, topic, fact)
                _add_question(
                    db,
                    quiz,
                    prompt=fact["prompt"],
                    explanation=fact["explanation"],
                    difficulty=fact["difficulty"],
                    options=fact["options"],
                    mechanic=format_spec["mechanic"],
                    source=source,
                    quote=fact["source"]["quote"],
                )
        created.append(quiz)

    db.commit()

    rows = db.execute(
        select(Quiz, QuizEditorial)
        .join(QuizEditorial, Quiz.id == QuizEditorial.quiz_id)
        .where(QuizEditorial.topic_id == topic.id)
        .order_by(Quiz.id)
    ).all()
    return {
        "created": [
            {
                "id": quiz.id,
                "title": quiz.title,
                "mechanic": editorial.mechanic,
                "status": editorial.status,
                "question_count": db.query(Question)
                .filter(Question.quiz_id == quiz.id)
                .count(),
            }
            for quiz, editorial in rows
        ],
        "count": len(rows),
        "message": (
            "Создано пять черновиков без пересечений по фактам. "
            "Каждый вопрос нужно подтвердить в редакторе."
            if created
            else "Для этой темы опросники уже созданы. Повторная генерация не создаёт дубликаты."
        ),
    }


@router.get("/topics/{topic_id}/quizzes")
def topic_quizzes(topic_id: int, db: Session = Depends(get_db)):
    topic = db.get(FactoryTopic, topic_id)
    if not topic:
        raise HTTPException(404, "Тема не найдена")
    rows = db.execute(
        select(Quiz, QuizEditorial)
        .join(QuizEditorial, Quiz.id == QuizEditorial.quiz_id)
        .where(QuizEditorial.topic_id == topic_id)
        .order_by(Quiz.id)
    ).all()
    return [
        {
            "id": quiz.id,
            "title": quiz.title,
            "status": editorial.status,
            "mechanic": editorial.mechanic,
            "time_limit_seconds": editorial.time_limit_seconds,
            "question_count": db.query(Question)
            .filter(Question.quiz_id == quiz.id)
            .count(),
        }
        for quiz, editorial in rows
    ]


# ---------------------------------------------------------------------------
# Editor and readiness


@router.get("/quizzes/{quiz_id}")
def get_editor_quiz(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.scalar(
        select(Quiz)
        .where(Quiz.id == quiz_id)
        .options(selectinload(Quiz.questions).selectinload(Question.options))
    )
    editorial = db.get(QuizEditorial, quiz_id)
    if not quiz or not editorial:
        raise HTTPException(404, "Редакторский опросник не найден")
    questions = []
    for question in quiz.questions:
        question_editorial = db.get(QuestionEditorial, question.id)
        links = db.scalars(
            select(QuestionSource).where(
                QuestionSource.question_id == question.id
            )
        ).all()
        sources = []
        for link in links:
            source = db.get(FactorySource, link.source_id)
            if source:
                sources.append(
                    {
                        "id": source.id,
                        "title": source.title,
                        "url": source.url,
                        "publisher": source.publisher,
                        "excerpt": source.excerpt,
                        "type": source.source_type,
                        "quote": link.quote,
                    }
                )
        questions.append(
            {
                "id": question.id,
                "prompt": question.prompt,
                "explanation": question.explanation,
                "difficulty": question.difficulty,
                "mechanic": question_editorial.mechanic if question_editorial else "choice",
                "image_url": question_editorial.image_url if question_editorial else None,
                "image_attribution": question_editorial.image_attribution if question_editorial else None,
                "verified": question_editorial.verified if question_editorial else False,
                "edited": question_editorial.edited if question_editorial else False,
                "options": [
                    {"id": option.id, "text": option.text, "is_correct": option.is_correct}
                    for option in question.options
                ],
                "sources": sources,
            }
        )
    return {
        "id": quiz.id,
        "title": quiz.title,
        "description": quiz.description,
        "status": editorial.status,
        "mechanic": editorial.mechanic,
        "time_limit_seconds": editorial.time_limit_seconds,
        "generation_note": editorial.generation_note,
        "questions": questions,
    }


class EditQuestion(BaseModel):
    prompt: str = Field(min_length=8, max_length=1200)
    explanation: str = Field(min_length=5, max_length=2000)
    options: list[str] = Field(min_length=2, max_length=6)
    correct_index: int = Field(ge=0, le=5)
    verified: bool = False


@router.put("/questions/{question_id}")
def edit_question(
    question_id: int, payload: EditQuestion, db: Session = Depends(get_db)
):
    question = db.scalar(
        select(Question)
        .where(Question.id == question_id)
        .options(selectinload(Question.options))
    )
    if not question:
        raise HTTPException(404, "Вопрос не найден")
    if payload.correct_index >= len(payload.options):
        raise HTTPException(422, "Индекс правильного ответа вне списка вариантов")
    cleaned = [text.strip() for text in payload.options]
    if any(not text for text in cleaned):
        raise HTTPException(422, "Варианты ответов не должны быть пустыми")
    if len({text.casefold() for text in cleaned}) != len(cleaned):
        raise HTTPException(422, "Варианты ответов должны отличаться")

    existing = sorted(question.options, key=lambda option: option.id)
    content_changed = (
        question.prompt != payload.prompt.strip()
        or (question.explanation or "") != payload.explanation.strip()
        or [option.text for option in existing] != cleaned
        or [option.is_correct for option in existing]
        != [index == payload.correct_index for index in range(len(existing))]
    )

    question.prompt = payload.prompt.strip()
    question.explanation = payload.explanation.strip()
    for index, text in enumerate(cleaned):
        if index < len(existing):
            existing[index].text = text
            existing[index].is_correct = index == payload.correct_index
        else:
            db.add(
                AnswerOption(
                    question_id=question.id,
                    text=text,
                    is_correct=index == payload.correct_index,
                )
            )
    for extra in existing[len(cleaned) :]:
        db.delete(extra)

    meta = db.get(QuestionEditorial, question.id)
    if meta is None:
        meta = QuestionEditorial(question_id=question.id, mechanic="choice")
        db.add(meta)
    meta.edited = meta.edited or content_changed
    # The editor must re-check a fact after any change. The frontend resets the
    # checkbox; the server also refuses to keep an old confirmation silently.
    meta.verified = bool(payload.verified)
    quiz_meta = db.get(QuizEditorial, question.quiz_id)
    if quiz_meta:
        quiz_meta.status = "draft"
    quiz = db.get(Quiz, question.quiz_id)
    if quiz:
        quiz.is_published = False
    db.commit()
    return {
        "status": "saved",
        "question_id": question.id,
        "verified": meta.verified,
        "edited": meta.edited,
        "changed": content_changed,
    }


@router.post("/quizzes/{quiz_id}/ready")
def mark_ready(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.get(Quiz, quiz_id)
    meta = db.get(QuizEditorial, quiz_id)
    if not quiz or not meta:
        raise HTTPException(404, "Опросник не найден")
    questions = db.scalars(
        select(Question).where(Question.quiz_id == quiz_id).order_by(Question.id)
    ).all()
    problems: list[str] = []
    if len(questions) < 5:
        problems.append(
            f"В опроснике {len(questions)} вопрос(а/ов), нужно не менее пяти."
        )
    for index, question in enumerate(questions, start=1):
        editorial = db.get(QuestionEditorial, question.id)
        linked = db.scalar(
            select(QuestionSource.id).where(
                QuestionSource.question_id == question.id
            )
        )
        if not editorial or not editorial.verified:
            problems.append(
                f"Вопрос {index} из {len(questions)}: факт ещё не подтверждён редактором."
            )
        if not linked:
            problems.append(
                f"Вопрос {index} из {len(questions)}: не привязан источник."
            )
        if editorial and editorial.mechanic == "image_guess":
            if not editorial.image_url:
                problems.append(
                    f"Вопрос {index} из {len(questions)}: отсутствует изображение."
                )
            media_link = db.scalar(
                select(QuestionSource.id)
                .join(FactorySource, FactorySource.id == QuestionSource.source_id)
                .where(
                    QuestionSource.question_id == question.id,
                    FactorySource.source_type == "media",
                )
            )
            if not media_link:
                problems.append(
                    f"Вопрос {index} из {len(questions)}: у изображения нет проверяемого источника медиа."
                )
    if problems:
        raise HTTPException(
            409,
            detail={
                "message": "Опросник пока нельзя опубликовать.",
                "problems": problems,
            },
        )
    meta.status = "ready"
    quiz.is_published = True
    db.commit()
    return {
        "status": "ready",
        "quiz_id": quiz_id,
        "verified_questions": len(questions),
    }
