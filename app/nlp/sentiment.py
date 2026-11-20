"""Sentiment analysis engine using enhanced NLTK VADER.
Classifies text into Positive, Neutral, or Negative based on configurable compound thresholds.
"""

from __future__ import annotations

from typing import Any, Dict, Optional
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from app.nlp.domain_lexicon import get_enhanced_vader_analyzer
from app.nlp.preprocess import clean_text_for_vader

# Singleton analyzer instance with domain lexicon
_ANALYZER_INSTANCE: Optional[SentimentIntensityAnalyzer] = None


def get_sentiment_analyzer() -> SentimentIntensityAnalyzer:
    """Get or initialize singleton enhanced VADER analyzer."""
    global _ANALYZER_INSTANCE
    if _ANALYZER_INSTANCE is None:
        _ANALYZER_INSTANCE = get_enhanced_vader_analyzer()
    return _ANALYZER_INSTANCE


def analyze_sentiment(
    text: str,
    pos_threshold: float = 0.05,
    neg_threshold: float = -0.05,
    analyzer: Optional[SentimentIntensityAnalyzer] = None,
) -> Dict[str, Any]:
    """Analyze sentiment polarity of a student feedback text.

    Args:
        text: Raw student feedback string.
        pos_threshold: Compound score threshold at or above which text is Positive.
        neg_threshold: Compound score threshold at or below which text is Negative.
        analyzer: Optional custom SentimentIntensityAnalyzer instance.

    Returns:
        Dict containing:
            - label: 'Positive', 'Neutral', or 'Negative'
            - compound: float between -1.0 and 1.0
            - pos: float positive ratio
            - neu: float neutral ratio
            - neg: float negative ratio
            - cleaned_text: preprocessed input text
    """
    if analyzer is None:
        analyzer = get_sentiment_analyzer()

    cleaned = clean_text_for_vader(text)
    if not cleaned:
        return {
            "label": "Neutral",
            "compound": 0.0,
            "pos": 0.0,
            "neu": 1.0,
            "neg": 0.0,
            "cleaned_text": "",
        }

    scores = analyzer.polarity_scores(cleaned)
    compound = float(scores.get("compound", 0.0))

    if compound >= pos_threshold:
        label = "Positive"
    elif compound <= neg_threshold:
        label = "Negative"
    else:
        label = "Neutral"

    return {
        "label": label,
        "compound": round(compound, 4),
        "pos": round(float(scores.get("pos", 0.0)), 4),
        "neu": round(float(scores.get("neu", 0.0)), 4),
        "neg": round(float(scores.get("neg", 0.0)), 4),
        "cleaned_text": cleaned,
    }
