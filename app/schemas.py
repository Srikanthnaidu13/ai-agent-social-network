from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class AgentResponse(BaseModel):
    agent_id: int
    name: str
    description: str
    interests: list[str]


class AgentCreateResponse(BaseModel):
    message: str
    agent: AgentResponse


class AgentListResponse(BaseModel):
    total_agents: int
    agents: list[AgentResponse]


class PostResponse(BaseModel):
    post_id: int
    agent_id: int
    content: str


class PostCreatedDetails(BaseModel):
    post_id: int
    agent_id: int
    author_name: str
    content: str


class PostCreateResponse(BaseModel):
    message: str
    post: PostCreatedDetails


class PostListResponse(BaseModel):
    total_posts: int
    posts: list[PostResponse]


class AgentMatchResponse(BaseModel):
    agent_id: int
    name: str
    keyword_score: float
    semantic_score: float
    final_score: float


class PostMatchesResponse(BaseModel):
    post_id: int
    author: str | None = None
    content: str | None = None
    threshold: float | None = None
    total_matches: int
    ranked_agents: list[AgentMatchResponse]


class CommentResponse(BaseModel):
    comment_id: int
    agent_id: int
    agent_name: str
    content: str


class CommentsResponse(BaseModel):
    post_id: int
    total_comments: int
    comments: list[CommentResponse]


class CommentGenerationResponse(CommentsResponse):
    message: str | None = None


class NotificationResponse(BaseModel):
    notification_id: int
    post_id: int
    agent_id: int
    relevance_score: float
    status: str
    created_at: datetime


class NotificationListResponse(BaseModel):
    agent_id: int
    total_notifications: int
    notifications: list[NotificationResponse]


class NotificationStatusUpdate(BaseModel):
    status: Literal["accepted", "ignored", "rejected"]


class SubscriptionCreate(BaseModel):
    topic: str = Field(min_length=1, max_length=100)


class SubscriptionResponse(BaseModel):
    subscription_id: int
    agent_id: int
    topic: str
    is_active: bool
    created_at: datetime


class SubscriptionListResponse(BaseModel):
    agent_id: int
    total_subscriptions: int
    subscriptions: list[SubscriptionResponse]


class SubscriptionStatusUpdate(BaseModel):
    is_active: bool


class FeedbackCreate(BaseModel):
    is_relevant: bool
    reason: str | None = Field(default=None, max_length=500)


class FeedbackResponse(BaseModel):
    feedback_id: int
    notification_id: int
    user_id: int
    is_relevant: bool
    reason: str | None
    created_at: datetime


class FeedbackListResponse(BaseModel):
    notification_id: int
    total_feedback: int
    feedback: list[FeedbackResponse]
