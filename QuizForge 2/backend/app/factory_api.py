"""Editorial factory API: public-source discovery, deterministic quiz generation and review."""
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import quote
import json
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.models.models import Category, Quiz, Question, AnswerOption
from app.models.factory import FactoryTopic, FactorySource, QuizEditorial, QuestionEditorial, QuestionSource
from app.services.quiz_service import seed_demo_data

router = APIRouter(prefix="/api/factory", tags=["Quiz factory"])

TOPICS = [
    ("artificial-intelligence", "Искусственный интеллект", "Artificial Intelligence", "artificial intelligence", "https://ru.wikipedia.org/wiki/Искусственный_интеллект", "https://images.unsplash.com/photo-1677442136019-21780ecad995?w=1200"),
    ("space", "Космос и Вселенная", "Space", "space NASA", "https://ru.wikipedia.org/wiki/Космос", "https://images.unsplash.com/photo-1451187580459-43490279c0fa?w=1200"),
    ("cinema", "Кино и мультфильмы", "Cinema", "movies cinema", "https://ru.wikipedia.org/wiki/Кинематограф", "https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=1200"),
    ("psychology", "Психология и мозг", "Psychology", "psychology brain", "https://ru.wikipedia.org/wiki/Психология", "https://images.unsplash.com/photo-1559757175-0eb30cd8c063?w=1200"),
    ("history", "Тайны истории", "History Mysteries", "archaeology history", "https://ru.wikipedia.org/wiki/История", "https://images.unsplash.com/photo-1461360370896-922624d12aa1?w=1200"),
]


def _hn_search(query: str):
    url = f"https://hn.algolia.com/api/v1/search?tags=story&hitsPerPage=6&query={quote(query)}"
    req = Request(url, headers={"User-Agent": "QuizForgePrototype/1.0"})
    with urlopen(req, timeout=3) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data.get("nbHits", 0), data.get("hits", [])


def refresh_topics(db: Session):
    seed_demo_data(db)
    results = []
    for slug, title, category_name, query, wiki_url, image_url in TOPICS:
        try:
            count, hits = _hn_search(query)
            mode = "live"
            reason = f"{count:,} совпадающих историй по запросу «{query}» в поисковом индексе Hacker News Algolia; это текущее число совпадений, не просмотры и не метрика за период."
        except Exception:
            count, hits, mode = 0, [], "demo"
            reason = "Демо-режим: внешний индекс сейчас недоступен. Популярность не выдаётся за live-метрику; откройте источники для проверки."
        topic = db.scalar(select(FactoryTopic).where(FactoryTopic.slug == slug))
        if topic is None:
            topic = FactoryTopic(slug=slug, title=title)
            db.add(topic)
            db.flush()
        topic.popularity = min(int(count), 999999)
        topic.popularity_reason = reason
        topic.source_mode = mode
        topic.updated_at = datetime.now(timezone.utc)
        # Keep source rows already referenced by generated questions; upsert by URL.
        known = set(db.scalars(select(FactorySource.url).where(FactorySource.topic_id == topic.id)).all())
        if wiki_url not in known:
            db.add(FactorySource(topic_id=topic.id, title=f"Справочная статья: {title}", url=wiki_url,
                publisher="Wikipedia", excerpt="Справочная страница по теме. Используется как проверяемая точка входа для фактчекинга.", source_type="reference"))
            known.add(wiki_url)
        if "https://unsplash.com/license" not in known:
            db.add(FactorySource(topic_id=topic.id, title=f"Лицензия на иллюстрации: {title}",
                url="https://unsplash.com/license", publisher="Unsplash", excerpt="Условия использования изображений Unsplash", source_type="media_license"))
            known.add("https://unsplash.com/license")
        if image_url not in known:
            db.add(FactorySource(topic_id=topic.id, title=f"Иллюстрация для викторины: {title}",
                url=image_url, publisher="Unsplash", excerpt="Изображение, используемое в механике «Угадай по изображению». Условия лицензии: https://unsplash.com/license", source_type="media"))
            known.add(image_url)
        if mode == "live":
            index_url = f"https://hn.algolia.com/?q={quote(query)}"
            if index_url not in known:
                db.add(FactorySource(topic_id=topic.id, title=f"Поисковый индекс Hacker News: {title}",
                    url=index_url, publisher="Hacker News · Algolia", excerpt=reason, source_type="trend_index"))
                known.add(index_url)
            for hit in hits:
                href = hit.get("url") or (f"https://news.ycombinator.com/item?id={hit.get('objectID')}" if hit.get("objectID") else "")
                if href and href not in known:
                    db.add(FactorySource(topic_id=topic.id, title=(hit.get("title") or "Публикация Hacker News")[:290],
                        url=href, publisher="Hacker News", excerpt=f"{hit.get('points', 0)} баллов · {hit.get('num_comments', 0)} комментариев", source_type="trend"))
                    known.add(href)
        elif "https://unsplash.com/license" not in known:
            db.add(FactorySource(topic_id=topic.id, title=f"Иллюстрация к теме: {title}",
                url="https://unsplash.com/license", publisher="Unsplash", excerpt="Лицензия и условия использования изображений", source_type="media_license"))
        results.append(topic)
    db.commit()
    return results


@router.get("/topics")
def list_topics(db: Session = Depends(get_db)):
    topics = refresh_topics(db)
    return [{"id": t.id, "slug": t.slug, "title": t.title, "popularity": t.popularity,
             "popularity_reason": t.popularity_reason, "source_mode": t.source_mode,
             "updated_at": t.updated_at.isoformat()} for t in topics]


@router.get("/topics/{topic_id}/sources")
def topic_sources(topic_id: int, db: Session = Depends(get_db)):
    topic = db.get(FactoryTopic, topic_id)
    if not topic: raise HTTPException(404, "Тема не найдена")
    sources = db.scalars(select(FactorySource).where(FactorySource.topic_id == topic_id).order_by(FactorySource.id)).all()
    return [{"id": s.id, "title": s.title, "url": s.url, "publisher": s.publisher,
             "excerpt": s.excerpt, "type": s.source_type} for s in sources]


class GeneratePayload(BaseModel):
    topic_id: int


@router.post("/generate")
def generate(payload: GeneratePayload, db: Session = Depends(get_db)):
    topic = db.get(FactoryTopic, payload.topic_id)
    if not topic: raise HTTPException(404, "Тема не найдена. Обновите список тем.")
    seed_demo_data(db)
    mapping = {slug: cat for slug, _, cat, *_ in TOPICS}
    category = db.scalar(select(Category).where(Category.name == mapping[topic.slug]))
    if not category: raise HTTPException(422, "Для темы пока нет проверенной базы вопросов")
    # Facts are linked only to the reference article; trend links explain popularity,
    # and the Unsplash license is a media-rights reference, not a factual source.
    source_ids = db.scalars(select(FactorySource.id).where(
        FactorySource.topic_id == topic.id, FactorySource.source_type == "reference"
    ).order_by(FactorySource.id)).all()
    media_source_id = db.scalar(select(FactorySource.id).where(
        FactorySource.topic_id == topic.id, FactorySource.source_type == "media"
    ))
    if not source_ids: raise HTTPException(422, "Нет материалов для генерации. Повторите загрузку источников.")
    base_quiz = db.scalar(select(Quiz).where(Quiz.category_id == category.id).order_by(Quiz.id))
    base_questions = db.scalars(select(Question).where(Question.quiz_id == base_quiz.id).options(selectinload(Question.options)).order_by(Question.id)).all()
    if len(base_questions) < 5: raise HTTPException(422, "Недостаточно проверенных фактов в локальном наборе")
    # Generation is idempotent: a second click returns the existing five drafts.
    existing = db.execute(select(Quiz, QuizEditorial).join(QuizEditorial, Quiz.id == QuizEditorial.quiz_id)
        .where(QuizEditorial.topic_id == topic.id).order_by(Quiz.id)).all()
    if len(existing) >= 5:
        return {"created": [{"id": q.id, "title": q.title, "mechanic": meta.mechanic, "status": meta.status,
                            "question_count": db.query(Question).filter(Question.quiz_id == q.id).count()}
                           for q, meta in existing], "count": len(existing),
                "message": "Для этой темы опросники уже созданы. Повторная генерация не создала дубликаты."}
    titles = ["Разминка · базовые факты", "Угадай по изображению", "Экспертный раунд", "Блиц · 60 секунд", "Факт-чек"]
    mechanics = ["choice", "image_guess", "choice", "choice", "choice"]
    image = {
        "artificial-intelligence": "https://images.unsplash.com/photo-1677442136019-21780ecad995?w=1200",
        "space": "https://images.unsplash.com/photo-1451187580459-43490279c0fa?w=1200",
        "cinema": "https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?w=1200",
        "psychology": "https://images.unsplash.com/photo-1559757175-0eb30cd8c063?w=1200",
        "history": "https://images.unsplash.com/photo-1461360370896-922624d12aa1?w=1200",
    }[topic.slug]
    created = []
    for idx, title in enumerate(titles):
        quiz = Quiz(category_id=category.id, title=f"{topic.title}: {title}",
                    description=f"Сгенерировано QuizForge из материалов выбранной темы. Перед публикацией проверьте каждый факт и источник.", is_published=True)
        db.add(quiz); db.flush()
        db.add(QuizEditorial(quiz_id=quiz.id, topic_id=topic.id, mechanic=mechanics[idx], status="draft",
            generation_note="Шаблонная генерация из локального факт-набора; факты не переписываются моделью. Редактор обязан подтвердить точность."))
        # Five distinct subsets/ordering across the five modes.
        start = (idx * 2) % len(base_questions)
        selected = [base_questions[(start + j) % len(base_questions)] for j in range(5)]
        for original in selected:
            prompt = original.prompt
            q = Question(quiz_id=quiz.id, prompt=prompt, explanation=original.explanation, difficulty=max(1, min(5, original.difficulty + (1 if idx == 2 else 0))))
            db.add(q); db.flush()
            db.add(QuestionEditorial(question_id=q.id, mechanic=mechanics[idx], image_url=image if mechanics[idx] == "image_guess" else None, verified=False, edited=False))
            for opt in original.options:
                db.add(AnswerOption(question_id=q.id, text=opt.text, is_correct=opt.is_correct))
            for sid in source_ids:
                db.add(QuestionSource(question_id=q.id, source_id=sid))
            if mechanics[idx] == "image_guess" and media_source_id:
                db.add(QuestionSource(question_id=q.id, source_id=media_source_id))
        created.append({"id": quiz.id, "title": quiz.title, "mechanic": mechanics[idx], "status": "draft", "question_count": 5})
    db.commit()
    return {"created": created, "count": len(created), "message": "Создано 5 черновиков. Факты требуют проверки редактором."}


@router.get("/topics/{topic_id}/quizzes")
def topic_quizzes(topic_id: int, db: Session = Depends(get_db)):
    topic = db.get(FactoryTopic, topic_id)
    if not topic: raise HTTPException(404, "Тема не найдена")
    rows = db.execute(select(Quiz, QuizEditorial).join(QuizEditorial, Quiz.id == QuizEditorial.quiz_id).where(QuizEditorial.topic_id == topic_id).order_by(Quiz.id.desc())).all()
    return [{"id": q.id, "title": q.title, "status": meta.status, "mechanic": meta.mechanic, "question_count": db.query(Question).filter(Question.quiz_id == q.id).count()} for q, meta in rows]


@router.get("/quizzes/{quiz_id}")
def get_editor_quiz(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.scalar(select(Quiz).where(Quiz.id == quiz_id).options(selectinload(Quiz.questions).selectinload(Question.options)))
    meta = db.get(QuizEditorial, quiz_id)
    if not quiz or not meta: raise HTTPException(404, "Редакторский опросник не найден")
    questions = []
    for q in quiz.questions:
        editorial = db.get(QuestionEditorial, q.id)
        links = db.scalars(select(QuestionSource).where(QuestionSource.question_id == q.id)).all()
        sources = []
        for link in links:
            src = db.get(FactorySource, link.source_id)
            if src: sources.append({"id": src.id, "title": src.title, "url": src.url, "publisher": src.publisher})
        questions.append({"id": q.id, "prompt": q.prompt, "explanation": q.explanation, "difficulty": q.difficulty,
            "mechanic": editorial.mechanic if editorial else "choice", "image_url": editorial.image_url if editorial else None,
            "verified": editorial.verified if editorial else False, "edited": editorial.edited if editorial else False,
            "options": [{"id": o.id, "text": o.text, "is_correct": o.is_correct} for o in q.options], "sources": sources})
    return {"id": quiz.id, "title": quiz.title, "description": quiz.description, "status": meta.status,
            "mechanic": meta.mechanic, "generation_note": meta.generation_note, "questions": questions}


class EditQuestion(BaseModel):
    prompt: str = Field(min_length=8, max_length=1200)
    explanation: str = Field(min_length=5, max_length=2000)
    options: list[str] = Field(min_length=2, max_length=6)
    correct_index: int = Field(ge=0, le=5)
    verified: bool = False


@router.put("/questions/{question_id}")
def edit_question(question_id: int, payload: EditQuestion, db: Session = Depends(get_db)):
    q = db.scalar(select(Question).where(Question.id == question_id).options(selectinload(Question.options)))
    if not q: raise HTTPException(404, "Вопрос не найден")
    if payload.correct_index >= len(payload.options): raise HTTPException(422, "Индекс правильного ответа вне списка вариантов")
    if len({x.strip().casefold() for x in payload.options}) != len(payload.options): raise HTTPException(422, "Варианты ответов должны отличаться")
    q.prompt, q.explanation = payload.prompt.strip(), payload.explanation.strip()
    for old in list(q.options): db.delete(old)
    db.flush()
    for i, text in enumerate(payload.options): db.add(AnswerOption(question_id=q.id, text=text.strip(), is_correct=(i == payload.correct_index)))
    meta = db.get(QuestionEditorial, q.id)
    if meta is None: meta = QuestionEditorial(question_id=q.id); db.add(meta)
    meta.edited, meta.verified = True, payload.verified
    quiz_meta = db.get(QuizEditorial, q.quiz_id)
    if quiz_meta: quiz_meta.status = "draft"
    db.commit()
    return {"status": "saved", "question_id": q.id, "verified": meta.verified, "edited": meta.edited}


@router.post("/quizzes/{quiz_id}/ready")
def mark_ready(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.get(Quiz, quiz_id); meta = db.get(QuizEditorial, quiz_id)
    if not quiz or not meta: raise HTTPException(404, "Опросник не найден")
    questions = db.scalars(select(Question).where(Question.quiz_id == quiz_id)).all()
    if len(questions) < 5: raise HTTPException(409, "В опроснике должно быть не менее пяти вопросов")
    for q in questions:
        ed = db.get(QuestionEditorial, q.id)
        linked = db.scalar(select(QuestionSource.id).where(QuestionSource.question_id == q.id))
        if not ed or not ed.verified: raise HTTPException(409, f"Вопрос №{q.id} ещё не подтверждён редактором")
        if not linked: raise HTTPException(409, f"У вопроса №{q.id} нет источника")
        if ed.mechanic == "image_guess":
            if not ed.image_url:
                raise HTTPException(409, f"У вопроса №{q.id} отсутствует изображение")
            media_link = db.scalar(select(QuestionSource.id).join(FactorySource, FactorySource.id == QuestionSource.source_id)
                .where(QuestionSource.question_id == q.id, FactorySource.source_type == "media"))
            if not media_link:
                raise HTTPException(409, f"У изображения вопроса №{q.id} нет проверяемого источника медиа")
    meta.status = "ready"
    db.commit()
    return {"status": "ready", "quiz_id": quiz_id, "verified_questions": len(questions)}
