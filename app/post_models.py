from sqlalchemy import ForeignKey, Integer, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Post(Base):
    __tablename__ = "posts"

    __table_args__ = (
        Index("ix_posts_agent_id", "agent_id"),
    )

    post_id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    agent_id: Mapped[int] = mapped_column(
        ForeignKey("agents.agent_id"),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )
