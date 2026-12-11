from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    username: str = Field(min_length=2, max_length=80)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    username: str


class CategoryOut(BaseModel):
    id: int
    name: str
    description: str | None


class QuizOut(BaseModel):
    id: int
    category_id: int
    title: str
    description: str | None


class AnswerOptionOut(BaseModel):
    id: int
    text: str


class QuestionOut(BaseModel):
    id: int
    prompt: str
    explanation: str | None
    difficulty: int
    options: list[AnswerOptionOut]


class AttemptOut(BaseModel):
    id: int
    user_id: int
    quiz_id: int
    started_at: str
    completed_at: str | None
    score_percent: float | None


class AnswerSubmit(BaseModel):
    question_id: int
    option_id: int | None = None
    timed_out: bool = False


class AnswerResult(BaseModel):
    correct: bool
    explanation: str | None
    knowledge_score: float
    difficulty: int
    next_question: QuestionOut | None


class ProgressOut(BaseModel):
    category_id: int
    category_name: str
    knowledge_score: float
    current_difficulty: int
    total_answered: int
    total_correct: int
    accuracy_percent: float
    updated_at: str


class ResetOut(BaseModel):
    status: str
    deleted_events: int
    reset_categories: int
