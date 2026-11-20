"""Tests for REST API endpoints."""

import pytest
from app.models import Faculty, Course, Feedback


def test_api_submit_and_stats(client, app):
    with app.app_context():
        fac = Faculty.query.first()
        crs = Course.query.first()

    # 1. Submit positive feedback
    payload = {
        "faculty_id": fac.id,
        "course_id": crs.id,
        "rating": 5,
        "text": "The professor is wonderfully engaging, patient, and the lab sessions are great.",
    }
    post_res = client.post("/api/feedback", json=payload)
    assert post_res.status_code == 201
    json_data = post_res.get_json()
    assert json_data["status"] == "success"
    assert json_data["data"]["sentiment_label"] == "Positive"

    # 2. Query stats endpoint
    stats_res = client.get("/api/stats")
    assert stats_res.status_code == 200
    stats = stats_res.get_json()
    assert stats["total"] == 1
    assert stats["positive"] == 1
    assert stats["positive_pct"] == 100.0


def test_api_aspects_and_keywords(client, app):
    with app.app_context():
        fac = Faculty.query.first()
        crs = Course.query.first()

    # Submit feedback with aspects
    payload = {
        "faculty_id": fac.id,
        "course_id": crs.id,
        "rating": 4,
        "text": "The lecture slides and teaching quality were clear and the textbook topics were well covered.",
    }
    client.post("/api/feedback", json=payload)

    # Keywords endpoint
    kw_res = client.get("/api/keywords")
    assert kw_res.status_code == 200
    kw_data = kw_res.get_json()
    assert "unigrams" in kw_data

    # Aspects endpoint
    asp_res = client.get("/api/aspects")
    assert asp_res.status_code == 200
    asp_data = asp_res.get_json()
    assert "categories" in asp_data
    assert "Teaching Quality" in asp_data["categories"]


def test_export_csv_endpoint(client, app):
    res = client.get("/api/export.csv")
    assert res.status_code == 200
    assert res.mimetype == "text/csv"
    assert b"Compound Score" in res.data
