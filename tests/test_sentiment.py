"""Tests for sentiment analysis engine and domain lexicon."""

import pytest
from app.nlp.sentiment import analyze_sentiment
from app.nlp.domain_lexicon import get_enhanced_vader_analyzer


def test_positive_sentiment():
    text = "The professor is incredibly engaging, supportive, and explains concepts with crystal-clear intuition."
    result = analyze_sentiment(text)
    assert result["label"] == "Positive"
    assert result["compound"] >= 0.05


def test_negative_sentiment():
    text = "The lectures were horribly boring, confusing, and the grading was brutally unfair and harsh."
    result = analyze_sentiment(text)
    assert result["label"] == "Negative"
    assert result["compound"] <= -0.05


def test_neutral_sentiment():
    text = "The course follows standard textbook chapters and has typical weekly reading assignments."
    result = analyze_sentiment(text)
    assert result["label"] == "Neutral"
    assert -0.05 < result["compound"] < 0.05


def test_domain_lexicon_impact():
    sia = get_enhanced_vader_analyzer()
    # "engaging" and "well-paced" are boosted in domain lexicon
    score = sia.polarity_scores("engaging and well-paced")["compound"]
    assert score > 0.4
