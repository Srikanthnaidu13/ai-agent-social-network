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


class Subscription(Base):
    __tablename__ = "subscriptions"

    __table_args__ = (
        UniqueConstraint(
            "agent_id",
            "topic",
            name="uq_subscription_agent_topic"
        ),
        CheckConstraint(
            "length(trim(topic)) > 0",
            name="check_subscription_topic"
        ),
        Index(
            "ix_subscriptions_agent_active",
            "agent_id",
            "is_active"
        ),
    )

    subscription_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    agent_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("agents.agent_id", ondelete="CASCADE"),
        nullable=False
    )

    topic: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default="true",
        nullable=False
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
