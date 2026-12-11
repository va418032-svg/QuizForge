from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FactoryTopic(Base):
    __tablename__ = "factory_topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(180))
    popularity: Mapped[int] = mapped_column(Integer, default=0)
    popularity_reason: Mapped[str] = mapped_column(Text, default="")
    source_mode: Mapped[str] = mapped_column(String(20), default="live")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )


class FactorySource(Base):
    __tablename__ = "factory_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("factory_topics.id", ondelete="CASCADE")
    )
    title: Mapped[str] = mapped_column(String(300))
    url: Mapped[str] = mapped_column(Text)
    publisher: Mapped[str] = mapped_column(String(120), default="")
    excerpt: Mapped[str] = mapped_column(Text, default="")
    source_type: Mapped[str] = mapped_column(String(30), default="article")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )


class QuizEditorial(Base):
    __tablename__ = "quiz_editorial"

    quiz_id: Mapped[int] = mapped_column(
        ForeignKey("quizzes.id", ondelete="CASCADE"), primary_key=True
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("factory_topics.id", ondelete="CASCADE")
    )
    mechanic: Mapped[str] = mapped_column(String(40), default="choice")
    status: Mapped[str] = mapped_column(String(30), default="draft")
    generation_note: Mapped[str] = mapped_column(Text, default="")
    time_limit_seconds: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )


class QuestionEditorial(Base):
    __tablename__ = "question_editorial"

    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE"), primary_key=True
    )
    mechanic: Mapped[str] = mapped_column(String(40), default="choice")
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    edited: Mapped[bool] = mapped_column(Boolean, default=False)


class QuestionSource(Base):
    __tablename__ = "question_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id", ondelete="CASCADE")
    )
    source_id: Mapped[int] = mapped_column(
        ForeignKey("factory_sources.id", ondelete="CASCADE")
    )
    quote: Mapped[str] = mapped_column(Text, default="")
