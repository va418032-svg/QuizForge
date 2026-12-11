from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.models.models import (
    AdaptationEvent,
    AnswerOption,
    Category,
    Question,
    Quiz,
    QuizAttempt,
    User,
    UserAnswer,
    UserCategoryProgress,
)
from app.models.factory import QuestionEditorial, QuizEditorial
from app.schemas import AnswerSubmit, UserCreate
from app.services.quiz_service import (
    get_or_create_progress,
    next_question,
    question_payload,
    seed_demo_data,
    update_adaptation,
)

router = APIRouter(prefix="/api")


def _public_quizzes():
    return (
        select(Quiz, QuizEditorial)
        .join(QuizEditorial, Quiz.id == QuizEditorial.quiz_id)
        .where(
            QuizEditorial.status == "ready",
            Quiz.is_published.is_(True),
        )
    )


def _quiz_summary(quiz: Quiz, editorial: QuizEditorial | None = None) -> dict:
    levels = [question.difficulty for question in quiz.questions if question.difficulty]
    return {
        "id": quiz.id,
        "title": quiz.title,
        "description": quiz.description,
        "category_id": quiz.category_id,
        "category_name": quiz.category.name if quiz.category else None,
        "question_count": len(quiz.questions),
        "difficulty": round(sum(levels) / len(levels), 1) if levels else None,
        "mechanic": editorial.mechanic if editorial else "choice",
        "time_limit_seconds": editorial.time_limit_seconds if editorial else 0,
    }


def _attempt_progress(db: Session, attempt: QuizAttempt) -> UserCategoryProgress:
    category_id = db.scalar(
        select(Quiz.category_id).where(Quiz.id == attempt.quiz_id)
    )
    return get_or_create_progress(db, attempt.user_id, category_id)


@router.post("/demo/seed", tags=["Demo"])
def seed(db: Session = Depends(get_db)):
    seed_demo_data(db)
    return {"status": "ok", "message": "Категории и демонстрационные данные готовы"}


@router.get("/demo/user", tags=["Demo"])
def get_demo_user(db: Session = Depends(get_db)):
    """Return a stable local demo identity without requiring registration."""
    user = db.scalar(select(User).where(User.username == "quizforge_guest"))
    if user is None:
        user = User(email="guest@quizforge.local", username="quizforge_guest")
        db.add(user)
        db.commit()
        db.refresh(user)
    return {"id": user.id, "username": user.username}


@router.post("/users", tags=["Users"])
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(409, "Пользователь с таким email уже существует")
    if db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(409, "Пользователь с таким именем уже существует")
    user = User(email=payload.email, username=payload.username)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "email": user.email, "username": user.username}


@router.get("/categories", tags=["Catalog"])
def list_categories(db: Session = Depends(get_db)):
    """Only categories with at least one editorially ready quiz."""
    rows = db.scalars(
        select(Category)
        .join(Quiz, Quiz.category_id == Category.id)
        .join(QuizEditorial, Quiz.id == QuizEditorial.quiz_id)
        .where(
            QuizEditorial.status == "ready",
            Quiz.is_published.is_(True),
        )
        .distinct()
        .order_by(Category.name)
    ).all()
    return [
        {"id": category.id, "name": category.name, "description": category.description}
        for category in rows
    ]


@router.get("/quizzes", tags=["Catalog"])
def list_quizzes(category_id: int | None = None, db: Session = Depends(get_db)):
    stmt = (
        _public_quizzes()
        .options(selectinload(Quiz.questions), selectinload(Quiz.category))
        .order_by(Quiz.id)
    )
    if category_id is not None:
        stmt = stmt.where(Quiz.category_id == category_id)
    rows = db.execute(stmt).all()
    return [_quiz_summary(quiz, editorial) for quiz, editorial in rows]


@router.get("/quizzes/{quiz_id}", tags=["Catalog"])
def quiz_details(
    quiz_id: int,
    preview: bool = False,
    db: Session = Depends(get_db),
):
    quiz = db.scalar(
        select(Quiz)
        .where(Quiz.id == quiz_id)
        .options(
            selectinload(Quiz.questions).selectinload(Question.options),
            selectinload(Quiz.category),
        )
    )
    editorial = db.get(QuizEditorial, quiz_id)
    if not quiz or not editorial:
        raise HTTPException(404, "Опросник не найден")
    public = editorial.status == "ready" and quiz.is_published
    if not public and not preview:
        raise HTTPException(404, "Опросник не найден")
    summary = _quiz_summary(quiz, editorial)
    summary["preview"] = not public
    return summary


@router.post("/attempts", tags=["Attempts"])
def start_attempt(
    user_id: int,
    quiz_id: int,
    preview: bool = False,
    db: Session = Depends(get_db),
):
    user = db.get(User, user_id)
    quiz = db.get(Quiz, quiz_id)
    editorial = db.get(QuizEditorial, quiz_id)
    if not user:
        raise HTTPException(404, "Пользователь не найден")
    if not quiz or not editorial:
        raise HTTPException(404, "Опросник не найден")
    public = editorial.status == "ready" and quiz.is_published
    if not public and not preview:
        raise HTTPException(404, "Опросник не найден")
    attempt = QuizAttempt(user_id=user_id, quiz_id=quiz_id)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    question = next_question(db, attempt)
    progress = _attempt_progress(db, attempt)
    db.commit()
    return {
        "attempt_id": attempt.id,
        "quiz_id": quiz_id,
        "preview": not public,
        "first_question": question_payload(question, progress) if question else None,
    }


@router.get("/attempts/{attempt_id}/next", tags=["Attempts"])
def get_next_question(attempt_id: int, db: Session = Depends(get_db)):
    attempt = db.get(QuizAttempt, attempt_id)
    if not attempt:
        raise HTTPException(404, "Попытка не найдена")
    if attempt.completed_at:
        raise HTTPException(409, "Попытка уже завершена")
    question = next_question(db, attempt)
    progress = _attempt_progress(db, attempt)
    db.commit()
    if question is None:
        return {"completed": True, "question": None}
    return {
        "completed": False,
        "question": question_payload(question, progress),
    }


@router.post("/attempts/{attempt_id}/answer", tags=["Attempts"])
def submit_answer(
    attempt_id: int,
    payload: AnswerSubmit,
    db: Session = Depends(get_db),
):
    attempt = db.get(QuizAttempt, attempt_id)
    if not attempt:
        raise HTTPException(404, "Попытка не найдена")
    if attempt.completed_at:
        raise HTTPException(409, "Попытка уже завершена")

    question = db.scalar(
        select(Question)
        .where(
            Question.id == payload.question_id,
            Question.quiz_id == attempt.quiz_id,
        )
        .options(selectinload(Question.options))
    )
    if not question:
        raise HTTPException(404, "Вопрос не относится к этому опроснику")
    if db.scalar(
        select(UserAnswer.id).where(
            UserAnswer.attempt_id == attempt_id,
            UserAnswer.question_id == payload.question_id,
        )
    ):
        raise HTTPException(409, "На этот вопрос уже был дан ответ")

    option = None
    if not payload.timed_out:
        if payload.option_id is None:
            raise HTTPException(422, "Выберите вариант ответа или отметьте время истёкшим")
        option = db.scalar(
            select(AnswerOption).where(
                AnswerOption.id == payload.option_id,
                AnswerOption.question_id == question.id,
            )
        )
        if not option:
            raise HTTPException(400, "Некорректный вариант ответа")

    answer = UserAnswer(
        attempt_id=attempt_id,
        question_id=question.id,
        selected_option_id=option.id if option else None,
        is_correct=bool(option and option.is_correct),
    )
    db.add(answer)
    db.flush()
    progress = update_adaptation(
        db,
        attempt.user_id,
        db.scalar(select(Quiz.category_id).where(Quiz.id == attempt.quiz_id)),
        answer,
    )
    following = next_question(db, attempt)
    db.commit()
    return {
        "correct": answer.is_correct,
        "timed_out": bool(payload.timed_out),
        "correct_option_id": next(
            (item.id for item in question.options if item.is_correct), None
        ),
        "explanation": question.explanation,
        "knowledge_score": progress.knowledge_score,
        "difficulty": progress.current_difficulty,
        "selection_reason": (
            question_payload(following, progress)["selection_reason"]
            if following
            else None
        ),
        "next_question": question_payload(following, progress) if following else None,
    }


@router.post("/attempts/{attempt_id}/complete", tags=["Attempts"])
def complete_attempt(attempt_id: int, db: Session = Depends(get_db)):
    attempt = db.get(QuizAttempt, attempt_id)
    if not attempt:
        raise HTTPException(404, "Попытка не найдена")
    if attempt.completed_at:
        raise HTTPException(409, "Попытка уже завершена")
    total = db.scalar(
        select(func.count(UserAnswer.id)).where(UserAnswer.attempt_id == attempt_id)
    ) or 0
    if total == 0:
        raise HTTPException(400, "Ответьте хотя бы на один вопрос перед завершением")
    correct = db.scalar(
        select(func.count(UserAnswer.id)).where(
            UserAnswer.attempt_id == attempt_id,
            UserAnswer.is_correct.is_(True),
        )
    ) or 0
    attempt.score_percent = round(correct / total * 100, 2)
    attempt.completed_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "attempt_id": attempt.id,
        "total_answered": total,
        "correct_answers": correct,
        "score_percent": attempt.score_percent,
    }


@router.get("/attempts/{attempt_id}/result", tags=["Attempts"])
def attempt_result(attempt_id: int, db: Session = Depends(get_db)):
    attempt = db.get(QuizAttempt, attempt_id)
    if not attempt:
        raise HTTPException(404, "Попытка не найдена")
    quiz = db.get(Quiz, attempt.quiz_id)
    rows = db.execute(
        select(UserAnswer, Question, AnswerOption)
        .join(Question, Question.id == UserAnswer.question_id)
        .outerjoin(AnswerOption, AnswerOption.id == UserAnswer.selected_option_id)
        .where(UserAnswer.attempt_id == attempt_id)
        .order_by(UserAnswer.id)
    ).all()
    answers = []
    for answer, question, selected in rows:
        correct_option = db.scalar(
            select(AnswerOption).where(
                AnswerOption.question_id == question.id,
                AnswerOption.is_correct.is_(True),
            )
        )
        editorial = db.get(QuestionEditorial, question.id)
        answers.append(
            {
                "question_id": question.id,
                "prompt": question.prompt,
                "explanation": question.explanation,
                "difficulty": question.difficulty,
                "mechanic": editorial.mechanic if editorial else "choice",
                "image_url": editorial.image_url if editorial else None,
                "chosen_option_id": selected.id if selected else None,
                "chosen_text": selected.text if selected else None,
                "correct_option_id": correct_option.id if correct_option else None,
                "correct_text": correct_option.text if correct_option else None,
                "is_correct": answer.is_correct,
                "timed_out": selected is None,
            }
        )
    events = db.scalars(
        select(AdaptationEvent)
        .where(
            AdaptationEvent.answer_id.in_(
                [answer.id for answer, _, _ in rows] or [0]
            )
        )
        .order_by(AdaptationEvent.id)
    ).all()
    progress = _attempt_progress(db, attempt)
    adaptation = {
        "old_score": events[0].old_score if events else progress.knowledge_score,
        "new_score": events[-1].new_score if events else progress.knowledge_score,
        "old_difficulty": events[0].old_difficulty if events else progress.current_difficulty,
        "new_difficulty": events[-1].new_difficulty if events else progress.current_difficulty,
        "current_score": progress.knowledge_score,
        "current_difficulty": progress.current_difficulty,
        "next_difficulty": progress.current_difficulty,
    }
    return {
        "attempt_id": attempt.id,
        "quiz_id": attempt.quiz_id,
        "title": quiz.title if quiz else "Опросник",
        "category_name": quiz.category.name if quiz and quiz.category else None,
        "completed": attempt.completed_at is not None,
        "total_answered": len(answers),
        "correct_answers": sum(1 for answer in answers if answer["is_correct"]),
        "score_percent": attempt.score_percent
        if attempt.score_percent is not None
        else round(
            sum(1 for answer in answers if answer["is_correct"]) / len(answers) * 100,
            2,
        )
        if answers
        else 0,
        "answers": answers,
        "adaptation": adaptation,
    }


@router.get("/users/{user_id}/progress", tags=["Adaptation"])
def user_progress(user_id: int, db: Session = Depends(get_db)):
    if not db.get(User, user_id):
        raise HTTPException(404, "Пользователь не найден")
    rows = db.execute(
        select(UserCategoryProgress, Category.name)
        .join(Category, Category.id == UserCategoryProgress.category_id)
        .where(UserCategoryProgress.user_id == user_id)
        .order_by(Category.name)
    ).all()
    return [
        {
            "category_id": progress.category_id,
            "category_name": name,
            "knowledge_score": progress.knowledge_score,
            "current_difficulty": progress.current_difficulty,
            "total_answered": progress.total_answered,
            "total_correct": progress.total_correct,
            "accuracy_percent": round(
                progress.total_correct / progress.total_answered * 100, 2
            )
            if progress.total_answered
            else 0,
            "updated_at": progress.updated_at.isoformat(),
        }
        for progress, name in rows
    ]


@router.get("/users/{user_id}/adaptation-history", tags=["Adaptation"])
def adaptation_history(user_id: int, db: Session = Depends(get_db)):
    if not db.get(User, user_id):
        raise HTTPException(404, "Пользователь не найден")
    rows = db.execute(
        select(AdaptationEvent, Category.name)
        .join(Category, Category.id == AdaptationEvent.category_id)
        .where(AdaptationEvent.user_id == user_id)
        .order_by(AdaptationEvent.created_at.desc(), AdaptationEvent.id.desc())
    ).all()
    return [
        {
            "id": event.id,
            "category_id": event.category_id,
            "category_name": category_name,
            "answer_id": event.answer_id,
            "old_score": event.old_score,
            "new_score": event.new_score,
            "old_difficulty": event.old_difficulty,
            "new_difficulty": event.new_difficulty,
            "reason": event.reason,
            "created_at": event.created_at.isoformat(),
        }
        for event, category_name in rows
    ]


@router.post("/users/{user_id}/adaptation/reset", tags=["Adaptation"])
def reset_adaptation(user_id: int, db: Session = Depends(get_db)):
    if not db.get(User, user_id):
        raise HTTPException(404, "Пользователь не найден")
    deleted = (
        db.query(AdaptationEvent)
        .filter(AdaptationEvent.user_id == user_id)
        .delete(synchronize_session=False)
    )
    updated = (
        db.query(UserCategoryProgress)
        .filter(UserCategoryProgress.user_id == user_id)
        .update(
            {
                UserCategoryProgress.knowledge_score: 50.0,
                UserCategoryProgress.current_difficulty: 2,
                UserCategoryProgress.total_answered: 0,
                UserCategoryProgress.total_correct: 0,
            },
            synchronize_session=False,
        )
    )
    db.commit()
    return {
        "status": "reset",
        "deleted_events": deleted,
        "reset_categories": updated,
    }
