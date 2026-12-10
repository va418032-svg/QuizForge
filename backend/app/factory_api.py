"""Editorial factory API: public-source discovery, deterministic quiz generation and review."""
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import quote
import json
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.models.models import Category, Quiz, Question, AnswerOption
from app.models.factory import FactoryTopic, FactorySource, QuizEditorial, QuestionEditorial, QuestionSource
from app.services.quiz_service import seed_demo_data

router = APIRouter(prefix="/api/factory", tags=["Quiz factory"])

TOPICS = [
    ("artificial-intelligence", "Искусственный интеллект", "Artificial Intelligence", "artificial intelligence", "https://ru.wikipedia.org/wiki/Искусственный_интеллект"),
    ("space", "Космос и Вселенная", "Space", "space NASA", "https://ru.wikipedia.org/wiki/Космос"),
    ("cinema", "Кино и мультфильмы", "Cinema", "movies cinema", "https://ru.wikipedia.org/wiki/Кинематограф"),
    ("psychology", "Психология и мозг", "Psychology", "psychology brain", "https://ru.wikipedia.org/wiki/Психология"),
    ("history", "Тайны истории", "History Mysteries", "archaeology history", "https://ru.wikipedia.org/wiki/История"),
]

# Five genuinely visual questions per topic. Every image is stored on Wikimedia
# Commons and has its own file page, so the editor can verify both the depicted
# object and the media licence. The first option is correct; the player UI
# shuffles options before rendering.
IMAGE_RIDDLES = {
    "artificial-intelligence": [
        {
            "subject": "Гуманоидный робот ASIMO", "file": "ASIMO.jpg",
            "reference_title": "ASIMO", "reference_url": "https://ru.wikipedia.org/wiki/ASIMO",
            "prompt": "Что изображено на фотографии?",
            "explanation": "На фото — гуманоидный робот ASIMO, созданный компанией Honda.",
            "options": ["Человекоподобный робот", "Квадрокоптер", "Промышленный 3D-принтер", "Серверная стойка"],
        },
        {
            "subject": "Схема нейронной сети", "file": "Artificial neural network.svg",
            "reference_title": "Нейронная сеть", "reference_url": "https://ru.wikipedia.org/wiki/Нейронная_сеть",
            "prompt": "Какая схема изображена на картинке?",
            "explanation": "На схеме — искусственная нейронная сеть из связанных узлов-нейронов.",
            "options": ["Нейронная сеть", "Блок-схема алгоритма", "Схема реляционной базы данных", "Электрическая цепь"],
        },
        {
            "subject": "Процессор крупным планом", "file": "HP-HP9000-PARISC-PA7300LC-CPU-Chip 01.jpg",
            "reference_title": "Центральный процессор", "reference_url": "https://ru.wikipedia.org/wiki/Центральный_процессор",
            "prompt": "Что изображено на фотографии?",
            "explanation": "На фото — процессор HP PA-7300LC крупным планом.",
            "options": ["Процессор", "Модуль оперативной памяти", "Жёсткий диск", "Блок питания"],
        },
        {
            "subject": "Серверные стойки дата-центра", "file": "Wikimedia Foundation Servers-8055 14.jpg",
            "reference_title": "Дата-центр", "reference_url": "https://ru.wikipedia.org/wiki/Дата-центр",
            "prompt": "Что изображено на фотографии?",
            "explanation": "Серверные стойки в дата-центре Wikimedia Foundation.",
            "options": ["Дата-центр", "Офис open space", "Научная лаборатория", "Склад"],
        },
        {
            "subject": "QR-код", "file": "Qr Code Free.png",
            "reference_title": "QR-код", "reference_url": "https://ru.wikipedia.org/wiki/QR-код",
            "prompt": "Что изображено на картинке?",
            "explanation": "QR-код кодирует ссылку или текст и считывается камерой.",
            "options": ["QR-код", "Штрихкод", "Почтовая марка", "Печатная плата"],
        },
    ],
    "space": [
        {
            "subject": "Сатурн и его кольца", "file": "Saturn during Equinox.jpg",
            "reference_title": "Сатурн", "reference_url": "https://ru.wikipedia.org/wiki/Сатурн",
            "prompt": "Какая планета изображена на фотографии?",
            "explanation": "На снимке — Сатурн с системой колец, полученный аппаратом Cassini.",
            "options": ["Сатурн", "Юпитер", "Марс", "Венера"],
        },
        {
            "subject": "Полная Луна", "file": "FullMoon2010.jpg",
            "reference_title": "Луна", "reference_url": "https://ru.wikipedia.org/wiki/Луна",
            "prompt": "Какой объект изображён на фотографии?",
            "explanation": "На фото — полная Луна, единственный естественный спутник Земли.",
            "options": ["Луна", "Фобос", "Европа", "Титан"],
        },
        {
            "subject": "Млечный Путь", "file": "ESO-VLT-Laser-phot-33a-07.jpg",
            "reference_title": "Млечный Путь", "reference_url": "https://ru.wikipedia.org/wiki/Млечный_Путь",
            "prompt": "Что изображено на фотографии?",
            "explanation": "На снимке ESO видна полоса Млечного Пути над обсерваторией.",
            "options": ["Млечный Путь", "Полярное сияние", "Солнечное затмение", "Комета"],
        },
        {
            "subject": "Солнце в ультрафиолете", "file": "The Sun by the Atmospheric Imaging Assembly of NASA's Solar Dynamics Observatory - 20100819.jpg",
            "reference_title": "Солнце", "reference_url": "https://ru.wikipedia.org/wiki/Солнце",
            "prompt": "Какая звезда изображена на фотографии?",
            "explanation": "Снимок Солнца в ультрафиолете, полученный обсерваторией SDO.",
            "options": ["Солнце", "Сириус", "Проксима Центавра", "Полярная звезда"],
        },
        {
            "subject": "Земля с Apollo 17", "file": "The Earth seen from Apollo 17.jpg",
            "reference_title": "Земля", "reference_url": "https://ru.wikipedia.org/wiki/Земля",
            "prompt": "Какая планета изображена на фотографии?",
            "explanation": "«Голубой мрамор» — снимок Земли, сделанный экипажем Apollo 17.",
            "options": ["Земля", "Марс", "Венера", "Нептун"],
        },
    ],
    "cinema": [
        {
            "subject": "Кинохлопушка", "file": "Clapperboard, O2 film, September 2008.jpg",
            "reference_title": "Хлопушка (кинематограф)", "reference_url": "https://ru.wikipedia.org/wiki/Хлопушка_(кинематограф)",
            "prompt": "Какой предмет изображён на фотографии?",
            "explanation": "Хлопушка синхронизирует сцену и номер дубля при съёмке.",
            "options": ["Хлопушка", "Монтажный стол", "Микрофон", "Софит"],
        },
        {
            "subject": "Рулон киноплёнки", "file": "Film reel.jpg",
            "reference_title": "Киноплёнка", "reference_url": "https://ru.wikipedia.org/wiki/Киноплёнка",
            "prompt": "Что изображено на фотографии?",
            "explanation": "На фото — рулон киноплёнки, использовавшейся в плёночном кино.",
            "options": ["Киноплёнка", "Магнитная лента", "Грампластинка", "Флеш-карта"],
        },
        {
            "subject": "16-мм киносъёмочная камера", "file": "16 mm Film camera.JPG",
            "reference_title": "Киносъёмочный аппарат", "reference_url": "https://ru.wikipedia.org/wiki/Киносъёмочный_аппарат",
            "prompt": "Какой аппарат изображён на фотографии?",
            "explanation": "На фото — 16-мм киносъёмочная камера.",
            "options": ["Киносъёмочная камера", "Фотоаппарат", "Кинопроектор", "Сканер"],
        },
        {
            "subject": "Зрительный зал кинотеатра", "file": "Lichtburg-Essen-Kinosaal-2025.jpg",
            "reference_title": "Кинотеатр", "reference_url": "https://ru.wikipedia.org/wiki/Кинотеатр",
            "prompt": "Что изображено на фотографии?",
            "explanation": "Зрительный зал кинотеатра Lichtburg в Эссене.",
            "options": ["Кинозал", "Театральная сцена", "Концертный зал", "Стадион"],
        },
        {
            "subject": "Попкорн", "file": "Popcorn in a bowl.jpg",
            "reference_title": "Попкорн", "reference_url": "https://ru.wikipedia.org/wiki/Попкорн",
            "prompt": "Какой кинотеатральный атрибут изображён?",
            "explanation": "Попкорн — традиционный снек для просмотра кино.",
            "options": ["Попкорн", "Чипсы", "Кукурузные хлопья", "Семечки"],
        },
    ],
    "psychology": [
        {
            "subject": "Головной мозг человека", "file": "Human brain.jpg",
            "reference_title": "Головной мозг", "reference_url": "https://ru.wikipedia.org/wiki/Головной_мозг",
            "prompt": "Какой орган изображён на фотографии?",
            "explanation": "На фото — головной мозг человека.",
            "options": ["Головной мозг", "Сердце", "Печень", "Лёгкие"],
        },
        {
            "subject": "Схема нейрона", "file": "Neuron.svg",
            "reference_title": "Нейрон", "reference_url": "https://ru.wikipedia.org/wiki/Нейрон",
            "prompt": "Что изображено на схеме?",
            "explanation": "Нейрон — клетка нервной системы, передающая сигналы.",
            "options": ["Нейрон", "Кровеносный сосуд", "Мышечное волокно", "Костная ткань"],
        },
        {
            "subject": "МРТ головного мозга", "file": "MRI head side.jpg",
            "reference_title": "Магнитно-резонансная томография", "reference_url": "https://ru.wikipedia.org/wiki/Магнитно-резонансная_томография",
            "prompt": "Какое исследование показывает снимок?",
            "explanation": "На снимке — МРТ головы в боковой проекции.",
            "options": ["МРТ головного мозга", "Рентген грудной клетки", "УЗИ сердца", "ЭКГ"],
        },
        {
            "subject": "Схема синапса", "file": "Synapse diagram.png",
            "reference_title": "Синапс", "reference_url": "https://ru.wikipedia.org/wiki/Синапс",
            "prompt": "Что изображено на схеме?",
            "explanation": "Синапс — место передачи сигнала между нейронами.",
            "options": ["Синапс", "Рефлекторная дуга", "ДНК", "Клеточная мембрана"],
        },
        {
            "subject": "ЭЭГ-шапочка с электродами", "file": "EEG Recording Cap.jpg",
            "reference_title": "Электроэнцефалография", "reference_url": "https://ru.wikipedia.org/wiki/Электроэнцефалография",
            "prompt": "Какой метод регистрации активности мозга показан?",
            "explanation": "ЭЭГ регистрирует электрическую активность мозга с помощью электродов.",
            "options": ["ЭЭГ", "МРТ", "УЗИ", "Рентген"],
        },
    ],
    "history": [
        {
            "subject": "Пирамиды Гизы", "file": "Great Pyramid of Giza - 20080716a.jpg",
            "reference_title": "Пирамиды Гизы", "reference_url": "https://ru.wikipedia.org/wiki/Пирамиды_Гизы",
            "prompt": "Какие сооружения изображены на фотографии?",
            "explanation": "Пирамиды Гизы — древнеегипетские усыпальницы фараонов.",
            "options": ["Пирамиды Гизы", "Зиккурат Ура", "Стоунхендж", "Колизей"],
        },
        {
            "subject": "Колизей", "file": "Colosseum in Rome, Italy - April 2007.jpg",
            "reference_title": "Колизей", "reference_url": "https://ru.wikipedia.org/wiki/Колизей",
            "prompt": "Какой древний памятник изображён?",
            "explanation": "Колизей — амфитеатр в Риме, открытый в 80 году н. э.",
            "options": ["Колизей", "Парфенон", "Пантеон", "Акрополь"],
        },
        {
            "subject": "Петра", "file": "Petra Jordan BW 21.JPG",
            "reference_title": "Петра", "reference_url": "https://ru.wikipedia.org/wiki/Петра",
            "prompt": "Какой древний город изображён?",
            "explanation": "Петра — древний город в Иордании, высеченный в скалах.",
            "options": ["Петра", "Пальмира", "Баальбек", "Эфес"],
        },
        {
            "subject": "Мачу-Пикчу", "file": "Machu Picchu, Peru.jpg",
            "reference_title": "Мачу-Пикчу", "reference_url": "https://ru.wikipedia.org/wiki/Мачу-Пикчу",
            "prompt": "Какой памятник изображён?",
            "explanation": "Мачу-Пикчу — город инков в Перу.",
            "options": ["Мачу-Пикчу", "Тикаль", "Чичен-Ица", "Теотиуакан"],
        },
        {
            "subject": "Терракотовая армия", "file": "Terracotta Army.jpg",
            "reference_title": "Терракотовая армия", "reference_url": "https://ru.wikipedia.org/wiki/Терракотовая_армия",
            "prompt": "Что изображено на фотографии?",
            "explanation": "Терракотовая армия — погребальные статуи в гробнице Цинь Шихуанди.",
            "options": ["Терракотовая армия", "Римские легионеры", "Глиняная посуда", "Скульптуры Ангкор-Вата"],
        },
    ],
}


def _media_url(filename: str) -> str:
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{quote(filename)}?width=1200"


def _media_page(filename: str) -> str:
    return f"https://commons.wikimedia.org/wiki/File:{quote(filename.replace(' ', '_'))}"


def _topic_meta(slug: str):
    return next(topic for topic in TOPICS if topic[0] == slug)


def _ensure_static_sources(db: Session, topic: FactoryTopic) -> dict[str, FactorySource]:
    """Create/find the Wikipedia and Wikimedia Commons rows used by questions."""
    slug, title, _, _, wiki_url = _topic_meta(topic.slug)
    specs = [(wiki_url, f"Справочная статья: {title}", "Wikipedia",
              "Обзорная статья по теме; проверяемая точка входа для фактчекинга.", "reference")]
    for riddle in IMAGE_RIDDLES.get(slug, []):
        specs.append((riddle["reference_url"], f"Справочная статья: {riddle['reference_title']}",
                      "Wikipedia", "Статья, подтверждающая факт из вопроса.", "reference"))
        specs.append((_media_page(riddle["file"]), f"Изображение: {riddle['subject']}",
                      "Wikimedia Commons", "Файл изображения; автор и лицензия указаны на странице файла.", "media"))
    existing = {source.url: source for source in db.scalars(
        select(FactorySource).where(FactorySource.topic_id == topic.id)).all()}
    for url, source_title, publisher, excerpt, source_type in specs:
        if url not in existing:
            source = FactorySource(topic_id=topic.id, title=source_title, url=url,
                                   publisher=publisher, excerpt=excerpt, source_type=source_type)
            db.add(source)
            db.flush()
            existing[url] = source
    return existing


def _hn_search(query: str):
    url = f"https://hn.algolia.com/api/v1/search?tags=story&hitsPerPage=6&query={quote(query)}"
    req = Request(url, headers={"User-Agent": "QuizForgePrototype/1.0"})
    with urlopen(req, timeout=3) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data.get("nbHits", 0), data.get("hits", [])


def refresh_topics(db: Session):
    seed_demo_data(db)
    # Keep catalog visibility in sync with the editorial state, including rows
    # created by older versions where generated drafts were published at once.
    draft_ids = select(QuizEditorial.quiz_id).where(QuizEditorial.status != "ready")
    db.execute(update(Quiz).where(Quiz.id.in_(draft_ids)).values(is_published=False))
    # Release the SQLite write lock before slow external HTTP calls below.
    # Otherwise a concurrent /topics request can fail with "database is locked".
    db.commit()
    results = []
    for slug, title, category_name, query, wiki_url in TOPICS:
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
        known = set(_ensure_static_sources(db, topic))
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
    # Static sources: overview article, per-riddle reference articles and the
    # Wikimedia Commons file pages. Trend links only explain popularity.
    sources = _ensure_static_sources(db, topic)
    _, _, _, _, wiki_url = _topic_meta(topic.slug)
    source_ids = [sources[wiki_url].id]
    riddles = IMAGE_RIDDLES.get(topic.slug, [])
    if len(riddles) < 5:
        raise HTTPException(422, "Для темы не хватает изображений для механики «Угадай по картинке»")
    base_quiz = db.scalar(select(Quiz).where(Quiz.category_id == category.id).order_by(Quiz.id))
    if not base_quiz: raise HTTPException(422, "Для темы пока нет проверенной базы вопросов")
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
    titles = ["Разминка · базовые факты", "Угадай по изображению", "Экспертный раунд", "Блиц · пять вопросов", "Факт-чек"]
    mechanics = ["choice", "image_guess", "choice", "choice", "choice"]
    created = []
    for idx, title in enumerate(titles):
        quiz = Quiz(category_id=category.id, title=f"{topic.title}: {title}",
                    description="Сгенерировано QuizForge из материалов выбранной темы. Перед публикацией проверьте каждый факт и источник.", is_published=False)
        db.add(quiz); db.flush()
        db.add(QuizEditorial(quiz_id=quiz.id, topic_id=topic.id, mechanic=mechanics[idx], status="draft",
            generation_note="Шаблонная генерация из локального факт-набора. Черновик не публикуется, пока редактор не проверит все вопросы."))
        if mechanics[idx] == "image_guess":
            for riddle in riddles[:5]:
                q = Question(quiz_id=quiz.id, prompt=riddle["prompt"],
                             explanation=riddle["explanation"], difficulty=2)
                db.add(q); db.flush()
                db.add(QuestionEditorial(question_id=q.id, mechanic="image_guess",
                                         image_url=_media_url(riddle["file"]), verified=False, edited=False))
                for option_index, text in enumerate(riddle["options"]):
                    db.add(AnswerOption(question_id=q.id, text=text,
                                        is_correct=option_index == riddle.get("correct", 0)))
                db.add(QuestionSource(question_id=q.id,
                                      source_id=sources[riddle["reference_url"]].id))
                db.add(QuestionSource(question_id=q.id,
                                      source_id=sources[_media_page(riddle["file"])].id))
        else:
            # Four choice formats use different subsets/ordering of the local
            # fact bank, so the five generated quizzes are not identical.
            start = (idx * 2) % len(base_questions)
            selected = [base_questions[(start + j) % len(base_questions)] for j in range(5)]
            for original in selected:
                q = Question(quiz_id=quiz.id, prompt=original.prompt, explanation=original.explanation,
                             difficulty=max(1, min(5, original.difficulty + (1 if idx == 2 else 0))))
                db.add(q); db.flush()
                db.add(QuestionEditorial(question_id=q.id, mechanic="choice",
                                         image_url=None, verified=False, edited=False))
                for opt in original.options:
                    db.add(AnswerOption(question_id=q.id, text=opt.text, is_correct=opt.is_correct))
                for sid in source_ids:
                    db.add(QuestionSource(question_id=q.id, source_id=sid))
        created.append({"id": quiz.id, "title": quiz.title, "mechanic": mechanics[idx], "status": "draft", "question_count": 5})
    db.commit()
    return {"created": created, "count": len(created), "message": "Создано 5 черновиков. Факты требуют проверки редактором."}


@router.get("/topics/{topic_id}/quizzes")
def topic_quizzes(topic_id: int, db: Session = Depends(get_db)):
    topic = db.get(FactoryTopic, topic_id)
    if not topic: raise HTTPException(404, "Тема не найдена")
    rows = db.execute(select(Quiz, QuizEditorial).join(QuizEditorial, Quiz.id == QuizEditorial.quiz_id).where(QuizEditorial.topic_id == topic_id).order_by(Quiz.id)).all()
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
    # Update options in place: keeping their IDs preserves the history of
    # answers selected before the edit, including attempts on other screens.
    existing = sorted(q.options, key=lambda option: option.id)
    target = [text.strip() for text in payload.options]
    for index, text in enumerate(target):
        if index < len(existing):
            existing[index].text = text
            existing[index].is_correct = index == payload.correct_index
        else:
            db.add(AnswerOption(question_id=q.id, text=text,
                                is_correct=index == payload.correct_index))
    for extra in existing[len(target):]:
        db.delete(extra)
    meta = db.get(QuestionEditorial, q.id)
    if meta is None: meta = QuestionEditorial(question_id=q.id); db.add(meta)
    meta.edited, meta.verified = True, payload.verified
    quiz_meta = db.get(QuizEditorial, q.quiz_id)
    if quiz_meta: quiz_meta.status = "draft"
    quiz = db.get(Quiz, q.quiz_id)
    if quiz: quiz.is_published = False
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
    # A ready quiz is the only editorial state that is allowed in the public
    # catalog; drafts stay hidden until every question is checked.
    quiz.is_published = True
    db.commit()
    return {"status": "ready", "quiz_id": quiz_id, "verified_questions": len(questions)}
