from sqlalchemy import ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Comment(Base):
    __tablename__ = "comments"

    __table_args__ = (
        UniqueConstraint(
            "post_id",
            "agent_id",
            name="uq_comment_post_agent"
        ),
    )

    comment_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.post_id"),
        nullable=False
    )

    agent_id: Mapped[int] = mapped_column(
        ForeignKey("agents.agent_id"),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
