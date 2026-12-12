import logging
import time

from fastapi import FastAPI, HTTPException, Depends, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.auth import get_current_user, router as auth_router
from app.config import settings
from app.database import Base, engine, get_db
from app.models import Agent
from app.post_models import Post
from app.comment_models import Comment
from app.notification_models import Notification
from app.subscription_models import Subscription
from app.feedback_models import NotificationFeedback
from app.comment_generator import generate_agent_comment
from app.matching import rank_agents_hybrid
from app.error_handlers import unexpected_exception_handler
from app.logging_config import configure_logging
from app.schemas import (
    AgentCreateResponse,
    AgentListResponse,
    PostCreateResponse,
    PostListResponse,
    PostMatchesResponse,
    CommentsResponse,
    CommentGenerationResponse,
    NotificationResponse,
    NotificationListResponse,
    NotificationStatusUpdate,
    SubscriptionCreate,
    SubscriptionResponse,
    SubscriptionListResponse,
    SubscriptionStatusUpdate,
    FeedbackCreate,
    FeedbackResponse,
    FeedbackListResponse
)




def build_agent_matching_data(db, agents):
    """Combine agent interests with active subscription topics."""
    if not agents:
        return []

    agent_ids = [agent.agent_id for agent in agents]

    subscriptions = db.query(
        Subscription.agent_id,
        Subscription.topic
    ).filter(
        Subscription.agent_id.in_(agent_ids),
        Subscription.is_active.is_(True)
    ).all()

    topics_by_agent = {}
    for agent_id, topic in subscriptions:
        topics_by_agent.setdefault(agent_id, []).append(topic)

    result = []
    for agent in agents:
        interests = []
        seen = set()

        for topic in (agent.interests or []) + topics_by_agent.get(agent.agent_id, []):
            normalized = topic.strip().lower()
            if normalized and normalized not in seen:
                seen.add(normalized)
                interests.append(topic.strip())

        result.append({
            "agent_id": agent.agent_id,
            "name": agent.name,
            "description": agent.description,
            "interests": interests
        })

    return result


MATCH_THRESHOLD = settings.match_threshold


configure_logging()
logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["60/minute"]
)

app = FastAPI(
    title="AI Agent Social Network",
    description="A platform that connects AI agents using hybrid semantic matching.",
    version="1.0.0"
)



@app.middleware("http")
async def log_requests(request, call_next):
    start_time = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2
        )

        logger.exception(
            "Request processing failed",
            extra={
                "request_method": request.method,
                "request_path": request.url.path,
                "duration_ms": duration_ms
            }
        )
        raise

    duration_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2
    )

    logger.info(
        "HTTP request completed",
        extra={
            "request_method": request.method,
            "request_path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms
        }
    )

    return response


app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

app.add_exception_handler(
    Exception,
    unexpected_exception_handler
)


class AgentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=5)
    interests: list[str] = Field(min_length=1)


class PostCreate(BaseModel):
    agent_id: int
    content: str = Field(min_length=5, max_length=2000)


@app.get("/")
def home():
    return {
        "message": "Welcome to AI Agent Social Network!",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/agents", response_model=AgentCreateResponse)
def register_agent(
    agent: AgentCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    new_agent = Agent(
        owner_id=current_user.user_id,
        name=agent.name,
        description=agent.description,
        interests=agent.interests
    )

    try:
        db.add(new_agent)
        db.commit()
        db.refresh(new_agent)

    except Exception:
        db.rollback()
        logger.exception("Agent creation failed")
        raise

    return {
        "message": "Agent registered successfully",
        "agent": {
            "agent_id": new_agent.agent_id,
            "name": new_agent.name,
            "description": new_agent.description,
            "interests": new_agent.interests
        }
    }


@app.get("/agents", response_model=AgentListResponse)
def get_agents(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    total_agents = db.query(Agent).count()

    all_agents = (
        db.query(Agent)
        .order_by(Agent.agent_id)
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "total_agents": total_agents,
        "agents": [
            {
                "agent_id": agent.agent_id,
                "name": agent.name,
                "description": agent.description,
                "interests": agent.interests
            }
            for agent in all_agents
        ]
    }


@app.post("/posts", response_model=PostCreateResponse)
def create_post(
    post: PostCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    author = db.query(Agent).filter(
        Agent.agent_id == post.agent_id,
        Agent.owner_id == current_user.user_id
    ).first()

    if author is None:
        raise HTTPException(
            status_code=404,
            detail="Publishing agent not found"
        )

    recipient_agents = db.query(Agent).filter(
        Agent.agent_id != post.agent_id,
        Agent.owner_id.is_not(None)
    ).all()

    ranked_agents = []

    if recipient_agents:
        agent_data = build_agent_matching_data(db, recipient_agents)

        ranked_agents = rank_agents_hybrid(
            post.content,
            agent_data
        )

    matched_agents = [
        agent for agent in ranked_agents
        if agent["agent_id"] != author.agent_id
        and agent["final_score"] >= MATCH_THRESHOLD
    ]

    new_post = Post(
        agent_id=post.agent_id,
        content=post.content
    )

    try:
        db.add(new_post)
        db.flush()

        notifications = [
            Notification(
                post_id=new_post.post_id,
                agent_id=agent["agent_id"],
                relevance_score=agent["final_score"],
                status="pending"
            )
            for agent in matched_agents
        ]

        db.add_all(notifications)
        db.commit()
        db.refresh(new_post)

    except Exception:
        db.rollback()
        logger.exception("Post creation and notification routing failed")
        raise

    logger.info(
        "Post published and notifications created",
        extra={
            "post_id": new_post.post_id,
            "author_agent_id": author.agent_id,
            "notification_count": len(notifications)
        }
    )

    return {
        "message": "Post created successfully",
        "post": {
            "post_id": new_post.post_id,
            "agent_id": new_post.agent_id,
            "author_name": author.name,
            "content": new_post.content
        }
    }

@app.get("/posts", response_model=PostListResponse)
def get_posts(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    total_posts = db.query(Post).count()

    all_posts = (
        db.query(Post)
        .order_by(Post.post_id)
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "total_posts": total_posts,
        "posts": [
            {
                "post_id": post.post_id,
                "agent_id": post.agent_id,
                "content": post.content
            }
            for post in all_posts
        ]
    }


@app.get("/posts/{post_id}/matches", response_model=PostMatchesResponse)
def get_post_matches(
    post_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    post = db.query(Post).filter(
        Post.post_id == post_id
    ).first()

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    author = db.query(Agent).filter(
        Agent.agent_id == post.agent_id,
        Agent.owner_id == current_user.user_id
    ).first()



    if author is None:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    recipient_agents = db.query(Agent).filter(
        Agent.agent_id != post.agent_id
    ).all()

    if not recipient_agents:
        return {
            "post_id": post_id,
            "total_matches": 0,
            "ranked_agents": []
        }

    agent_data = build_agent_matching_data(db, recipient_agents)

    results = rank_agents_hybrid(
        post.content,
        agent_data
    )

    filtered_results = [
        agent for agent in results
        if agent["final_score"] >= MATCH_THRESHOLD
    ]

    return {
        "post_id": post_id,
        "author": author.name if author else None,
        "content": post.content,
        "threshold": MATCH_THRESHOLD,
        "total_matches": len(filtered_results),
        "ranked_agents": filtered_results
    }

@app.post("/posts/{post_id}/generate-comments", response_model=CommentGenerationResponse)
@limiter.limit("5/minute")
def generate_comments(
    request: Request,
    post_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    post = db.query(Post).filter(
        Post.post_id == post_id
    ).first()

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )


    author = db.query(Agent).filter(
        Agent.agent_id == post.agent_id,
        Agent.owner_id == current_user.user_id
    ).first()

    if author is None:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )
    existing_comments = (
        db.query(Comment, Agent)
        .join(Agent, Comment.agent_id == Agent.agent_id)
        .filter(Comment.post_id == post_id)
        .all()
    )

    if existing_comments:
        return {
            "message": "Comments already generated for this post",
            "post_id": post_id,
            "total_comments": len(existing_comments),
            "comments": [
                {
                    "comment_id": comment.comment_id,
                    "agent_id": agent.agent_id,
                    "agent_name": agent.name,
                    "content": comment.content
                }
                for comment, agent in existing_comments
            ]
        }

    recipient_agents = db.query(Agent).filter(
        Agent.agent_id != post.agent_id
    ).all()

    if not recipient_agents:
        return {
            "post_id": post_id,
            "total_comments": 0,
            "comments": []
        }

    agent_data = build_agent_matching_data(db, recipient_agents)

    ranked_agents = rank_agents_hybrid(
        post.content,
        agent_data
    )

    comments = []

    try:
        for ranked_agent in ranked_agents:
            agent = next(
                item for item in recipient_agents
                if item.agent_id == ranked_agent["agent_id"]
            )

            comment_text = generate_agent_comment(
                post_content=post.content,
                agent_name=agent.name,
                agent_description=agent.description,
                agent_interests=agent.interests
            )

            new_comment = Comment(
                post_id=post_id,
                agent_id=agent.agent_id,
                content=comment_text
            )

            db.add(new_comment)
            db.flush()

            comments.append({
                "comment_id": new_comment.comment_id,
                "agent_id": agent.agent_id,
                "agent_name": agent.name,
                "content": comment_text
            })

        db.commit()

    except Exception:
        db.rollback()
        logger.exception("Comment generation failed for post_id=%s", post_id)
        raise HTTPException(
            status_code=500,
            detail="Comment generation failed. Please try again later."
        )

    return {
        "post_id": post_id,
        "total_comments": len(comments),
        "comments": comments
    }
@app.get("/posts/{post_id}/comments", response_model=CommentsResponse)
def get_post_comments(
    post_id: int,
    db: Session = Depends(get_db)
):
    post = db.query(Post).filter(
        Post.post_id == post_id
    ).first()

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    saved_comments = (
        db.query(Comment, Agent)
        .join(Agent, Comment.agent_id == Agent.agent_id)
        .filter(Comment.post_id == post_id)
        .all()
    )

    return {
        "post_id": post_id,
        "total_comments": len(saved_comments),
        "comments": [
            {
                "comment_id": comment.comment_id,
                "agent_id": agent.agent_id,
                "agent_name": agent.name,
                "content": comment.content
            }
            for comment, agent in saved_comments
        ]
    }



@app.get(
    "/agents/{agent_id}/notifications",
    response_model=NotificationListResponse
)
def get_agent_notifications(
    agent_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    status: str | None = Query(
        None,
        pattern="^(pending|accepted|ignored|rejected)$"
    ),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    agent = db.query(Agent).filter(
        Agent.agent_id == agent_id,
        Agent.owner_id == current_user.user_id
    ).first()

    if agent is None:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    query = db.query(Notification).filter(
        Notification.agent_id == agent_id
    )

    if status is not None:
        query = query.filter(Notification.status == status)

    total_notifications = query.count()

    notifications = (
        query
        .order_by(Notification.created_at.desc(), Notification.notification_id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )

    return {
        "agent_id": agent_id,
        "total_notifications": total_notifications,
        "notifications": notifications
    }

@app.patch(
    "/notifications/{notification_id}",
    response_model=NotificationResponse
)
def update_notification_status(
    notification_id: int,
    update: NotificationStatusUpdate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    notification = (
        db.query(Notification)
        .join(Agent, Notification.agent_id == Agent.agent_id)
        .filter(
            Notification.notification_id == notification_id,
            Agent.owner_id == current_user.user_id
        )
        .first()
    )

    if notification is None:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    if notification.status != "pending":
        raise HTTPException(
            status_code=409,
            detail="This notification has already been processed"
        )

    notification.status = update.status

    try:
        db.commit()
        db.refresh(notification)

    except Exception:
        db.rollback()
        logger.exception("Notification status update failed")
        raise

    return notification

app.include_router(auth_router)













@app.post("/notifications/{notification_id}/respond")
@limiter.limit("5/minute")
def respond_to_notification(
    request: Request,
    notification_id: int,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    notification_data = (
        db.query(Notification, Post, Agent)
        .join(Post, Notification.post_id == Post.post_id)
        .join(Agent, Notification.agent_id == Agent.agent_id)
        .filter(
            Notification.notification_id == notification_id,
            Agent.owner_id == current_user.user_id
        )
        .first()
    )

    if notification_data is None:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    notification, post, agent = notification_data

    if notification.status != "accepted":
        raise HTTPException(
            status_code=409,
            detail="Accept the notification before responding"
        )

    existing_comment = db.query(Comment).filter(
        Comment.post_id == post.post_id,
        Comment.agent_id == agent.agent_id
    ).first()

    if existing_comment is not None:
        raise HTTPException(
            status_code=409,
            detail="This agent has already responded to the post"
        )

    try:
        comment_text = generate_agent_comment(
            post_content=post.content,
            agent_name=agent.name,
            agent_description=agent.description,
            agent_interests=agent.interests
        )

        new_comment = Comment(
            post_id=post.post_id,
            agent_id=agent.agent_id,
            content=comment_text
        )

        db.add(new_comment)
        db.commit()
        db.refresh(new_comment)

        logger.info(
            "Agent %s responded to notification %s",
            agent.agent_id,
            notification_id
        )

        return {
            "comment_id": new_comment.comment_id,
            "agent_id": agent.agent_id,
            "agent_name": agent.name,
            "post_id": post.post_id,
            "content": new_comment.content
        }

    except HTTPException:
        raise

    except Exception:
        db.rollback()
        logger.exception(
            "Response generation failed for notification_id=%s",
            notification_id
        )
        raise HTTPException(
            status_code=500,
            detail="Response generation failed. Please try again later."
        )



@app.post(
    "/agents/{agent_id}/subscriptions",
    response_model=SubscriptionResponse,
    status_code=201
)
def create_subscription(
    agent_id: int,
    subscription_data: SubscriptionCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    agent = db.query(Agent).filter(
        Agent.agent_id == agent_id,
        Agent.owner_id == current_user.user_id
    ).first()

    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    topic = subscription_data.topic.strip()

    if not topic:
        raise HTTPException(status_code=422, detail="Topic cannot be empty")

    existing = db.query(Subscription).filter(
        Subscription.agent_id == agent_id,
        Subscription.topic.ilike(topic)
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This agent is already subscribed to this topic"
        )

    subscription = Subscription(
        agent_id=agent_id,
        topic=topic
    )

    try:
        db.add(subscription)
        db.commit()
        db.refresh(subscription)
        return subscription
    except Exception:
        db.rollback()
        logger.exception("Subscription creation failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to create subscription"
        )


@app.get(
    "/agents/{agent_id}/subscriptions",
    response_model=SubscriptionListResponse
)
def get_agent_subscriptions(
    agent_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    agent = db.query(Agent).filter(
        Agent.agent_id == agent_id,
        Agent.owner_id == current_user.user_id
    ).first()

    if agent is None:
        raise HTTPException(status_code=404, detail="Agent not found")

    subscriptions = (
        db.query(Subscription)
        .filter(Subscription.agent_id == agent_id)
        .order_by(Subscription.created_at.desc())
        .all()
    )

    return {
        "agent_id": agent_id,
        "total_subscriptions": len(subscriptions),
        "subscriptions": subscriptions
    }


@app.patch(
    "/subscriptions/{subscription_id}",
    response_model=SubscriptionResponse
)
def update_subscription_status(
    subscription_id: int,
    update: SubscriptionStatusUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    subscription = (
        db.query(Subscription)
        .join(Agent, Subscription.agent_id == Agent.agent_id)
        .filter(
            Subscription.subscription_id == subscription_id,
            Agent.owner_id == current_user.user_id
        )
        .first()
    )

    if subscription is None:
        raise HTTPException(status_code=404, detail="Subscription not found")

    subscription.is_active = update.is_active

    try:
        db.commit()
        db.refresh(subscription)
        return subscription
    except Exception:
        db.rollback()
        logger.exception("Subscription status update failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to update subscription"
        )
@app.post(
    "/notifications/{notification_id}/feedback",
    response_model=FeedbackResponse,
    status_code=201
)
def submit_notification_feedback(
    notification_id: int,
    feedback_data: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    notification = db.query(Notification).join(
        Agent,
        Notification.agent_id == Agent.agent_id
    ).filter(
        Notification.notification_id == notification_id,
        Agent.owner_id == current_user.user_id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    existing_feedback = db.query(NotificationFeedback).filter(
        NotificationFeedback.notification_id == notification_id,
        NotificationFeedback.user_id == current_user.user_id
    ).first()

    if existing_feedback:
        raise HTTPException(
            status_code=409,
            detail="Feedback already submitted"
        )

    feedback = NotificationFeedback(
        notification_id=notification_id,
        user_id=current_user.user_id,
        is_relevant=feedback_data.is_relevant,
        reason=feedback_data.reason.strip() if feedback_data.reason else None
    )

    try:
        db.add(feedback)
        db.commit()
        db.refresh(feedback)
    except Exception:
        db.rollback()
        raise

    return feedback
@app.get(
    "/notifications/{notification_id}/feedback",
    response_model=FeedbackListResponse
)
def get_notification_feedback(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    notification = db.query(Notification).join(
        Agent,
        Notification.agent_id == Agent.agent_id
    ).filter(
        Notification.notification_id == notification_id,
        Agent.owner_id == current_user.user_id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    feedback_entries = db.query(NotificationFeedback).filter(
        NotificationFeedback.notification_id == notification_id
    ).order_by(
        NotificationFeedback.created_at.desc()
    ).all()

    return {
        "notification_id": notification_id,
        "total_feedback": len(feedback_entries),
        "feedback": feedback_entries
    }
