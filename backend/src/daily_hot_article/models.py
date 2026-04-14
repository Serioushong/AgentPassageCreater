"""Database models for the application"""
from datetime import datetime
from enum import Enum

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for all models."""
    pass


class TaskStatus(str, Enum):
    """Task status enumeration."""
    PENDING = "pending"
    TITLES = "titles"  # Waiting for title selection
    TITLE_SELECTED = "title_selected"
    OUTLINE = "outline"  # Generating outline
    OUTLINE_EDITING = "outline_editing"  # Human editing outline
    OUTLINE_CONFIRMED = "outline_confirmed"
    BODY = "body"  # Generating body
    IMAGE_PLAN = "image_plan"  # Planning images
    IMAGES = "images"  # Generating images
    COMPLETED = "completed"
    FAILED = "failed"


class User(Base):
    """User model for authentication and VIP management."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    vip_tier = Column(Integer, default=0, nullable=False)
    quota_json = Column(Text, default="{}", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    tasks = relationship("ArticleTask", back_populates="user")


class ArticleTask(Base):
    """Article generation task model."""

    __tablename__ = "article_tasks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    topic = Column(String(500), nullable=False)
    status = Column(String(50), default=TaskStatus.PENDING.value, nullable=False)
    selected_title = Column(String(255), nullable=True)
    outline_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="tasks")
    article = relationship("Article", back_populates="task", uselist=False)


class Article(Base):
    """Article content model."""

    __tablename__ = "articles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(Integer, ForeignKey("article_tasks.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    body_markdown = Column(Text, nullable=True)
    cover_image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    task = relationship("ArticleTask", back_populates="article")