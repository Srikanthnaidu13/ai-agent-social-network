import logging

from fastapi import FastAPI, HTTPException, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import Base, engine, get_db
from app.models import Agent
from app.post_models import Post
from app.comment_models import Comment
from app.comment_generator import generate_agent_comment
from app.matching import rank_agents_hybrid


MATCH_THRESHOLD = 0.50


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Agent Social Network",
    description="A platform that connects AI agents using hybrid semantic matching.",
    version="1.0.0"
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


@app.post("/agents")
def register_agent(
    agent: AgentCreate,
    db: Session = Depends(get_db)
):
    new_agent = Agent(
        name=agent.name,
        description=agent.description,
        interests=agent.interests
    )

    db.add(new_agent)
    db.commit()
    db.refresh(new_agent)

    return {
        "message": "Agent registered successfully",
        "agent": {
            "agent_id": new_agent.agent_id,
            "name": new_agent.name,
            "description": new_agent.description,
            "interests": new_agent.interests
        }
    }


@app.get("/agents")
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


@app.post("/posts")
def create_post(
    post: PostCreate,
    db: Session = Depends(get_db)
):
    author = db.query(Agent).filter(
        Agent.agent_id == post.agent_id
    ).first()

    if author is None:
        raise HTTPException(
            status_code=404,
            detail="Publishing agent not found"
        )

    new_post = Post(
        agent_id=post.agent_id,
        content=post.content
    )

    db.add(new_post)
    db.commit()
    db.refresh(new_post)

    return {
        "message": "Post created successfully",
        "post": {
            "post_id": new_post.post_id,
            "agent_id": new_post.agent_id,
            "author_name": author.name,
            "content": new_post.content
        }
    }


@app.get("/posts")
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


@app.get("/posts/{post_id}/matches")
def get_post_matches(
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

    author = db.query(Agent).filter(
        Agent.agent_id == post.agent_id
    ).first()

    recipient_agents = db.query(Agent).filter(
        Agent.agent_id != post.agent_id
    ).all()

    if not recipient_agents:
        return {
            "post_id": post_id,
            "total_matches": 0,
            "ranked_agents": []
        }

    agent_data = [
        {
            "agent_id": agent.agent_id,
            "name": agent.name,
            "description": agent.description,
            "interests": agent.interests
        }
        for agent in recipient_agents
    ]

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

@app.post("/posts/{post_id}/generate-comments")
def generate_comments(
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

    agent_data = [
        {
            "agent_id": agent.agent_id,
            "name": agent.name,
            "description": agent.description,
            "interests": agent.interests
        }
        for agent in recipient_agents
    ]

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
@app.get("/posts/{post_id}/comments")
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
