from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.models.models import (
    User, Category, Quiz, Question, AnswerOption, QuizAttempt,
    UserAnswer, UserCategoryProgress, AdaptationEvent,
)
from app.schemas import UserCreate, AnswerSubmit
from app.services.quiz_service import (
    get_or_create_progress, question_payload, next_question,
    update_adaptation, seed_demo_data,
)

router = APIRouter(prefix="/api")

@router.post("/demo/seed", tags=["Demo"])
def seed(db: Session = Depends(get_db)):
    seed_demo_data(db)
    return {"status": "ok", "message": "Demo content is ready"}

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
        raise HTTPException(409, "Email already exists")
    if db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(409, "Username already exists")
    user = User(email=payload.email, username=payload.username)
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "email": user.email, "username": user.username}

@router.get("/categories", tags=["Catalog"])
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.name)).all()

def _quiz_summary(quiz: Quiz):
    levels = [question.difficulty for question in quiz.questions if question.difficulty]
    return {
        "id": quiz.id, "title": quiz.title, "description": quiz.description,
        "category_id": quiz.category_id,
        "category_name": quiz.category.name if quiz.category else None,
        "question_count": len(quiz.questions),
        "difficulty": round(sum(levels) / len(levels), 1) if levels else None,
    }

@router.get("/quizzes", tags=["Catalog"])
def list_quizzes(category_id: int | None = None, db: Session = Depends(get_db)):
    stmt = (select(Quiz).where(Quiz.is_published.is_(True))
            .options(selectinload(Quiz.questions), selectinload(Quiz.category))
            .order_by(Quiz.id))
    if category_id is not None:
        stmt = stmt.where(Quiz.category_id == category_id)
    return [_quiz_summary(quiz) for quiz in db.scalars(stmt).all()]

@router.get("/quizzes/{quiz_id}", tags=["Catalog"])
def quiz_details(quiz_id: int, db: Session = Depends(get_db)):
    quiz = db.scalar(select(Quiz).where(Quiz.id == quiz_id).options(
        selectinload(Quiz.questions).selectinload(Question.options),
        selectinload(Quiz.category),
    ))
    if not quiz or not quiz.is_published:
        raise HTTPException(404, "Quiz not found")
    return _quiz_summary(quiz)

@router.post("/attempts", tags=["Attempts"])
def start_attempt(user_id: int, quiz_id: int, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    quiz = db.get(Quiz, quiz_id)
    if not user:
        raise HTTPException(404, "User not found")
    if not quiz or not quiz.is_published:
        raise HTTPException(404, "Quiz not found")
    attempt = QuizAttempt(user_id=user_id, quiz_id=quiz_id)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    question = next_question(db, attempt)
    db.commit()
    return {"attempt_id": attempt.id, "quiz_id": quiz_id,
            "first_question": question_payload(question) if question else None}

@router.get("/attempts/{attempt_id}/next", tags=["Attempts"])
def get_next_question(attempt_id: int, db: Session = Depends(get_db)):
    attempt = db.get(QuizAttempt, attempt_id)
    if not attempt:
        raise HTTPException(404, "Attempt not found")
    if attempt.completed_at:
        raise HTTPException(409, "Attempt is already completed")
    question = next_question(db, attempt)
    db.commit()
    if question is None:
        return {"completed": True, "question": None}
    return {"completed": False, "question": question_payload(question)}

@router.post("/attempts/{attempt_id}/answer", tags=["Attempts"])
def submit_answer(attempt_id: int, payload: AnswerSubmit, db: Session = Depends(get_db)):
    attempt = db.get(QuizAttempt, attempt_id)
    if not attempt:
        raise HTTPException(404, "Attempt not found")
    if attempt.completed_at:
        raise HTTPException(409, "Attempt is already completed")

    question = db.scalar(select(Question).where(
        Question.id == payload.question_id, Question.quiz_id == attempt.quiz_id
    ).options(selectinload(Question.options)))
    if not question:
        raise HTTPException(404, "Question does not belong to this quiz")
    if db.scalar(select(UserAnswer.id).where(
        UserAnswer.attempt_id == attempt_id,
        UserAnswer.question_id == payload.question_id
    )):
        raise HTTPException(409, "This question has already been answered")
    option = db.scalar(select(AnswerOption).where(
        AnswerOption.id == payload.option_id,
        AnswerOption.question_id == question.id
    ))
    if not option:
        raise HTTPException(400, "Invalid answer option")

    answer = UserAnswer(attempt_id=attempt_id, question_id=question.id,
                        selected_option_id=option.id, is_correct=option.is_correct)
    db.add(answer)
    db.flush()
    category_id = db.scalar(select(Quiz.category_id).where(Quiz.id == attempt.quiz_id))
    progress = update_adaptation(db, attempt.user_id, category_id, answer)
    following = next_question(db, attempt)
    db.commit()
    return {
        "correct": answer.is_correct,
        "correct_option_id": next((o.id for o in question.options if o.is_correct), None),
        "explanation": question.explanation,
        "knowledge_score": progress.knowledge_score,
        "difficulty": progress.current_difficulty,
        "next_question": question_payload(following) if following else None,
    }

@router.post("/attempts/{attempt_id}/complete", tags=["Attempts"])
def complete_attempt(attempt_id: int, db: Session = Depends(get_db)):
    attempt = db.get(QuizAttempt, attempt_id)
    if not attempt:
        raise HTTPException(404, "Attempt not found")
    if attempt.completed_at:
        raise HTTPException(409, "Attempt is already completed")
    total = db.scalar(select(func.count(UserAnswer.id)).where(
        UserAnswer.attempt_id == attempt_id
    )) or 0
    if total == 0:
        raise HTTPException(400, "Answer at least one question before completing")
    correct = db.scalar(select(func.count(UserAnswer.id)).where(
        UserAnswer.attempt_id == attempt_id, UserAnswer.is_correct.is_(True)
    )) or 0
    attempt.score_percent = round(correct / total * 100, 2)
    attempt.completed_at = datetime.now(timezone.utc)
    db.commit()
    return {"attempt_id": attempt.id, "total_answered": total,
            "correct_answers": correct, "score_percent": attempt.score_percent}

@router.get("/users/{user_id}/progress", tags=["Adaptation"])
def user_progress(user_id: int, db: Session = Depends(get_db)):
    if not db.get(User, user_id):
        raise HTTPException(404, "User not found")
    rows = db.execute(
        select(UserCategoryProgress, Category.name)
        .join(Category, Category.id == UserCategoryProgress.category_id)
        .where(UserCategoryProgress.user_id == user_id)
        .order_by(Category.name)
    ).all()
    return [{
        "category_id": p.category_id, "category_name": name,
        "knowledge_score": p.knowledge_score,
        "current_difficulty": p.current_difficulty,
        "total_answered": p.total_answered, "total_correct": p.total_correct,
        "accuracy_percent": round(p.total_correct / p.total_answered * 100, 2)
            if p.total_answered else 0,
        "updated_at": p.updated_at.isoformat(),
    } for p, name in rows]

@router.get("/users/{user_id}/adaptation-history", tags=["Adaptation"])
def adaptation_history(user_id: int, db: Session = Depends(get_db)):
    if not db.get(User, user_id):
        raise HTTPException(404, "User not found")
    rows = db.execute(
        select(AdaptationEvent, Category.name)
        .join(Category, Category.id == AdaptationEvent.category_id)
        .where(AdaptationEvent.user_id == user_id)
        .order_by(AdaptationEvent.created_at.desc(), AdaptationEvent.id.desc())
    ).all()
    return [{
        "id": event.id, "category_id": event.category_id, "category_name": category_name,
        "answer_id": event.answer_id,
        "old_score": event.old_score, "new_score": event.new_score,
        "old_difficulty": event.old_difficulty, "new_difficulty": event.new_difficulty,
        "reason": event.reason, "created_at": event.created_at.isoformat(),
    } for event, category_name in rows]

@router.post("/users/{user_id}/adaptation/reset", tags=["Adaptation"])
def reset_adaptation(user_id: int, db: Session = Depends(get_db)):
    if not db.get(User, user_id):
        raise HTTPException(404, "User not found")
    deleted = db.query(AdaptationEvent).filter(
        AdaptationEvent.user_id == user_id
    ).delete(synchronize_session=False)
    updated = db.query(UserCategoryProgress).filter(
        UserCategoryProgress.user_id == user_id
    ).update({
        UserCategoryProgress.knowledge_score: 50.0,
        UserCategoryProgress.current_difficulty: 1,
        UserCategoryProgress.total_answered: 0,
        UserCategoryProgress.total_correct: 0,
    }, synchronize_session=False)
    db.commit()
    return {"status": "reset", "deleted_events": deleted, "reset_categories": updated}
