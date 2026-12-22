"""Pytest test configuration and fixtures."""

from __future__ import annotations

import os
import sys
from pathlib import Path
import pytest

# Ensure application package is discoverable
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import create_app
from app.config import TestConfig
from app.models import db, Admin, Faculty, Course, Feedback, FacultyCourse


@pytest.fixture
def app():
    """Create and configure a fresh Flask application instance for each test."""
    app_instance = create_app(TestConfig)

    with app_instance.app_context():
        db.create_all()

        # Seed test catalog
        admin = Admin(username="testadmin")
        admin.set_password("testpass123")
        db.session.add(admin)

        faculty = Faculty(name="Dr. Test Turing", department="Computer Science")
        db.session.add(faculty)

        course = Course(code="CS101", name="Test Algorithms", department="Computer Science")
        db.session.add(course)
        db.session.commit()

        # Assign the course to the faculty member so submission checks pass
        assignment = FacultyCourse(faculty_id=faculty.id, course_id=course.id)
        db.session.add(assignment)
        db.session.commit()

        yield app_instance

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    """Flask test client fixture."""
    return app.test_client()


@pytest.fixture
def auth_client(client, app):
    """Authenticated admin test client fixture."""
    with client.session_transaction() as sess:
        sess["admin_logged_in"] = True
        sess["admin_username"] = "testadmin"
    return client
