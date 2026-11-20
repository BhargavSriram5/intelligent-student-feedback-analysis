"""Tests for aspect-based sentiment analysis."""

import pytest
from app.nlp.aspects import extract_aspect_sentiments, get_common_concerns


def test_mixed_sentence_aspect_detection():
    # Sentence 1: Teaching Quality (Positive)
    # Sentence 2: Assessment & Grading (Negative)
    text = "The professor's explanation and lecture delivery was fantastic. However, the midterm exam and grading were terribly harsh."
    aspects = extract_aspect_sentiments(text)

    # Check Teaching Quality
    tq = aspects["Teaching Quality"]
    assert tq["detected"] is True
    assert tq["sentiment"] == "Positive"

    # Check Assessment & Grading
    ag = aspects["Assessment & Grading"]
    assert ag["detected"] is True
    assert ag["sentiment"] == "Negative"


def test_common_concerns_aggregation():
    feedbacks = [
        {
            "sentiment_label": "Negative",
            "text": "The exams were too hard and grading was arbitrary.",
            "aspects": {
                "Assessment & Grading": {"detected": True, "sentiment": "Negative"}
            },
        },
        {
            "sentiment_label": "Negative",
            "text": "Outdated syllabus and boring lectures with bad grading.",
            "aspects": {
                "Assessment & Grading": {"detected": True, "sentiment": "Negative"},
                "Teaching Quality": {"detected": True, "sentiment": "Negative"},
            },
        },
    ]

    concerns = get_common_concerns(feedbacks, top_n=3)
    assert concerns["negative_feedback_count"] == 2
    top_aspects = [a["aspect"] for a in concerns["top_criticized_aspects"]]
    assert "Assessment & Grading" in top_aspects
