from datetime import datetime, timezone
from sqlalchemy import Date, DateTime, Integer, String, Text, ForeignKey
from artist_hub.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    email = db.Column(
        db.String(255),
        nullable=False,
        unique=True
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )
    role = db.Column(
    db.String(50),
    nullable=False,
    default="artist"
    )

    created_at = db.Column(
    DateTime(timezone=True),
    nullable=False,
    default=lambda: datetime.now(timezone.utc)
)
    tasks = db.relationship(
    "Task",
    back_populates="owner",
    cascade="all, delete-orphan"
)
    

class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(Integer, primary_key=True)

    title = db.Column(String(255), nullable=False)

    description = db.Column(Text, nullable=True)

    category = db.Column(String(100), nullable=False)

    status = db.Column(
        String(50),
        nullable=False,
        default="pending"
    )

    priority = db.Column(
        String(50),
        nullable=False,
        default="medium"
    )

    due_date = db.Column(Date, nullable=True)

    created_at = db.Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = db.Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    user_id = db.Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    owner = db.relationship(
    "User",
    back_populates="tasks"
)