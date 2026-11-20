"""Database models for Student Feedback Analysis System.
All database access is parameterized through SQLAlchemy ORM.
No personal identifiable information (PII) such as IP addresses, student names,
or emails is stored.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Faculty(db.Model):
    """Faculty member entity."""

    __tablename__ = "faculty"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    department = db.Column(
        db.String(100), default="Computer Science & Engineering", nullable=False
    )
    title = db.Column(db.String(50), default="Professor", nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    feedbacks = db.relationship(
        "Feedback", back_populates="faculty", cascade="all, delete-orphan", lazy="dynamic"
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "department": self.department,
            "title": self.title,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Faculty id={self.id} name='{self.name}'>"


class Course(db.Model):
    """Course entity."""

    __tablename__ = "course"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    department = db.Column(
        db.String(100), default="Computer Science & Engineering", nullable=False
    )
    semester = db.Column(db.String(20), default="Fall 2026", nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    feedbacks = db.relationship(
        "Feedback", back_populates="course", cascade="all, delete-orphan", lazy="dynamic"
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "department": self.department,
            "semester": self.semester,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Course id={self.id} code='{self.code}'>"


class Feedback(db.Model):
    """Anonymous student feedback entity.

    Contains sentiment scores, aspect breakdowns, and extracted keywords.
    PII is strictly excluded.
    """

    __tablename__ = "feedback"

    id = db.Column(db.Integer, primary_key=True)
    faculty_id = db.Column(
        db.Integer, db.ForeignKey("faculty.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_id = db.Column(
        db.Integer, db.ForeignKey("course.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rating = db.Column(db.Integer, nullable=True)  # Optional 1-5 star rating
    text = db.Column(db.Text, nullable=False)
    cleaned_text = db.Column(db.Text, nullable=True)
    sentiment_label = db.Column(
        db.String(20), nullable=False, index=True
    )  # Positive, Neutral, Negative
    compound_score = db.Column(db.Float, nullable=False, index=True)
    pos_score = db.Column(db.Float, nullable=False, default=0.0)
    neu_score = db.Column(db.Float, nullable=False, default=0.0)
    neg_score = db.Column(db.Float, nullable=False, default=0.0)

    # Serialized JSON structures for rich NLP features
    aspects_json = db.Column(db.Text, nullable=True)
    keywords_json = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)
    
    # Identify whether feedback is synthetic or submitted by a student
    data_source = db.Column(
        db.String(20),
        nullable=False,
        default="REAL",
        server_default="REAL"
    )

    # Relationships
    faculty = db.relationship("Faculty", back_populates="feedbacks")
    course = db.relationship("Course", back_populates="feedbacks")

    @property
    def aspects(self) -> Dict[str, Any]:
        if not self.aspects_json:
            return {}
        try:
            return json.loads(self.aspects_json)
        except Exception:
            return {}

    @aspects.setter
    def aspects(self, val: Dict[str, Any]) -> None:
        self.aspects_json = json.dumps(val)

    @property
    def keywords(self) -> List[str]:
        if not self.keywords_json:
            return []
        try:
            return json.loads(self.keywords_json)
        except Exception:
            return []

    @keywords.setter
    def keywords(self, val: List[str]) -> None:
        self.keywords_json = json.dumps(val)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "faculty_id": self.faculty_id,
            "faculty_name": self.faculty.name if self.faculty else None,
            "course_id": self.course_id,
            "course_code": self.course.code if self.course else None,
            "course_name": self.course.name if self.course else None,
            "rating": self.rating,
            "text": self.text,
            "cleaned_text": self.cleaned_text,
            "sentiment_label": self.sentiment_label,
            "compound_score": round(self.compound_score, 4),
            "pos_score": round(self.pos_score, 4),
            "neu_score": round(self.neu_score, 4),
            "neg_score": round(self.neg_score, 4),
            "aspects": self.aspects,
            "keywords": self.keywords,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S")
            if self.created_at
            else None,
        }

    def __repr__(self) -> str:
        return f"<Feedback id={self.id} sentiment='{self.sentiment_label}' compound={self.compound_score}>"


class Admin(db.Model):
    """Administrator credentials entity."""

    __tablename__ = "admin"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<Admin id={self.id} username='{self.username}'>"


class FacultyCourse(db.Model):
    """Stores faculty-to-course teaching assignments."""

    __tablename__ = "faculty_course"

    id = db.Column(db.Integer, primary_key=True)

    faculty_id = db.Column(
        db.Integer,
        db.ForeignKey("faculty.id"),
        nullable=False,
        index=True
    )

    course_id = db.Column(
        db.Integer,
        db.ForeignKey("course.id"),
        nullable=False,
        index=True
    )

    __table_args__ = (
        db.UniqueConstraint(
            "faculty_id",
            "course_id",
            name="uq_faculty_course"
        ),
    )
