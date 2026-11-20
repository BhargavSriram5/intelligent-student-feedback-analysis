"""Tests for form validation and length restrictions."""

import pytest
from app.models import Faculty, Course


def test_submission_too_short(client, app):
    with app.app_context():
        fac = Faculty.query.first()
        crs = Course.query.first()

    # Feedback under 15 characters
    res = client.post(
        "/api/feedback",
        json={
            "faculty_id": fac.id,
            "course_id": crs.id,
            "rating": 5,
            "text": "Too short",
        },
    )
    assert res.status_code == 400
    assert "at least 15 characters" in res.get_json()["errors"][0]


def test_submission_too_long(client, app):
    with app.app_context():
        fac = Faculty.query.first()
        crs = Course.query.first()

    res = client.post(
        "/api/feedback",
        json={
            "faculty_id": fac.id,
            "course_id": crs.id,
            "rating": 5,
            "text": "A" * 1005,
        },
    )
    assert res.status_code == 400
    assert "must not exceed 1000 characters" in res.get_json()["errors"][0]


def test_invalid_rating_bounds(client, app):
    with app.app_context():
        fac = Faculty.query.first()
        crs = Course.query.first()

    res = client.post(
        "/api/feedback",
        json={
            "faculty_id": fac.id,
            "course_id": crs.id,
            "rating": 7,  # invalid rating
            "text": "This is a valid length comment for testing.",
        },
    )
    assert res.status_code == 400
    assert "Rating must be between 1 and 5" in res.get_json()["errors"][0]
