from __future__ import annotations

import random

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.data.facts import CATEGORY_META
from app.models.models import (
    Category,
    Question,
    Quiz,
    QuizAttempt,
    UserAnswer,
    UserCategoryProgress,
    AdaptationEvent,
)


def get_or_create_progress(db: Session, user_id: int, category_id: int):
    progress = db.scalar(
        select(UserCategoryProgress).where(
            UserCategoryProgress.user_id == user_id,
            UserCategoryProgress.category_id == category_id,
        )
    )
    if progress is None:
        progress = UserCategoryProgress(
            user_id=user_id,
            category_id=category_id,
            knowledge_score=50.0,
            current_difficulty=2,
            total_answered=0,
            total_correct=0,
        )
        db.add(progress)
        db.flush()
    return progress


def question_payload(
    question: Question,
    progress: UserCategoryProgress | None = None,
) -> dict:
    editorial = getattr(question, "editorial", None)
    mechanic = editorial.mechanic if editorial else "choice"
    options = [
        {"id": option.id, "text": option.text}
        for option in question.options
    ]
    # The correct option is never marked in the question payload. Shuffling on
    # the server also prevents the "first option is always correct" leak.
    if mechanic != "true_false":
        random.shuffle(options)
    selection_reason = None
    if progress is not None:
        difference = abs(question.difficulty - progress.current_difficulty)
        if difference == 0:
            selection_reason = (
                f"Сложность вопроса совпадает с вашим уровнем "
                f"{progress.current_difficulty}/5."
            )
        elif question.difficulty > progress.current_difficulty:
            selection_reason = (
                f"Вопрос на {difference} уровня сложнее вашего текущего "
                f"уровня {progress.current_difficulty}/5; выбран как ближайший "
                "из доступных."
            )
        else:
            selection_reason = (
                f"Вопрос на {difference} уровня проще вашего текущего "
                f"уровня {progress.current_difficulty}/5; выбран как ближайший "
                "из доступных."
            )
    return {
        "id": question.id,
        "prompt": question.prompt,
        "difficulty": question.difficulty,
        "mechanic": mechanic,
        "image_url": editorial.image_url if editorial else None,
        "image_attribution": editorial.image_attribution if editorial else None,
        "selection_reason": selection_reason,
        "options": options,
    }


def next_question(db: Session, attempt: QuizAttempt):
    answered_ids = select(UserAnswer.question_id).where(
        UserAnswer.attempt_id == attempt.id
    )
    category_id = db.scalar(
        select(Quiz.category_id).where(Quiz.id == attempt.quiz_id)
    )
    progress = get_or_create_progress(db, attempt.user_id, category_id)
    stmt = (
        select(Question)
        .where(
            Question.quiz_id == attempt.quiz_id,
            Question.id.not_in(answered_ids),
        )
        .options(
            selectinload(Question.options),
            selectinload(Question.editorial),
        )
        .order_by(
            func.abs(Question.difficulty - progress.current_difficulty),
            Question.id,
        )
    )
    return db.scalars(stmt).first()


def update_adaptation(
    db: Session,
    user_id: int,
    category_id: int,
    answer: UserAnswer,
):
    progress = get_or_create_progress(db, user_id, category_id)
    old_score = float(progress.knowledge_score)
    old_difficulty = int(progress.current_difficulty)
    observed = 100.0 if answer.is_correct else 0.0
    new_score = 0.75 * old_score + 0.25 * observed
    progress.knowledge_score = round(max(0.0, min(100.0, new_score)), 2)
    progress.total_answered += 1
    if answer.is_correct:
        progress.total_correct += 1
    if progress.knowledge_score >= 80:
        progress.current_difficulty = min(5, old_difficulty + 1)
    elif progress.knowledge_score < 40:
        progress.current_difficulty = max(1, old_difficulty - 1)
    else:
        progress.current_difficulty = old_difficulty

    reason = (
        f"{'Правильный' if answer.is_correct else 'Неверный'} ответ; "
        f"score {old_score:.1f} → {progress.knowledge_score:.1f}, "
        f"уровень {old_difficulty} → {progress.current_difficulty}"
    )
    db.add(
        AdaptationEvent(
            user_id=user_id,
            category_id=category_id,
            answer_id=answer.id,
            old_score=old_score,
            new_score=progress.knowledge_score,
            old_difficulty=old_difficulty,
            new_difficulty=progress.current_difficulty,
            reason=reason,
        )
    )
    return progress


def seed_demo_data(db: Session):
    """Create catalog categories without publishing unchecked seed quizzes."""
    for meta in CATEGORY_META.values():
        category = db.scalar(select(Category).where(Category.name == meta["category"]))
        if category is None:
            db.add(
                Category(
                    name=meta["category"],
                    description=meta["description"],
                )
            )
    db.commit()
