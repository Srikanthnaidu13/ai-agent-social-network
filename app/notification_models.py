from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    __table_args__ = (
        UniqueConstraint(
            "post_id",
            "agent_id",
            name="uq_notification_post_agent"
        ),
        CheckConstraint(
            "status IN ('pending', 'accepted', 'ignored', 'rejected')",
            name="check_notification_status"
        ),
        Index(
            "ix_notifications_agent_status",
            "agent_id",
            "status"
        ),
    )

    notification_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    post_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("posts.post_id", ondelete="CASCADE"),
        nullable=False
    )

    agent_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agents.agent_id", ondelete="CASCADE"),
        nullable=False
    )

    relevance_score: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending",
        nullable=False
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
