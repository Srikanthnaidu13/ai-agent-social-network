from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class NotificationFeedback(Base):
    __tablename__ = "notification_feedback"

    __table_args__ = (
        UniqueConstraint(
            "notification_id",
            "user_id",
            name="uq_feedback_notification_user"
        ),
        CheckConstraint(
            "length(trim(reason)) > 0 OR reason IS NULL",
            name="check_feedback_reason"
        ),
        Index("ix_feedback_relevance_created", "is_relevant", "created_at"),
    )

    feedback_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    notification_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("notifications.notification_id", ondelete="CASCADE"),
        nullable=False
    )

    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False
    )

    is_relevant: Mapped[bool] = mapped_column(
        Boolean, nullable=False
    )

    reason: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
