"""Domain-specific sentiment lexicon for university and course feedback.
Augments NLTK VADER's lexicon with education-specific vocabulary and phrase polarities.
VADER uses scores on a scale from -4.0 (extremely negative) to +4.0 (extremely positive).
"""

from __future__ import annotations

from typing import Dict
from nltk.sentiment.vader import SentimentIntensityAnalyzer

# Education-specific domain lexicon mapping words/phrases to polarity scores (-4.0 to +4.0)
DOMAIN_LEXICON: Dict[str, float] = {
    # Positive pedagogical attributes
    "engaging": 2.8,
    "well-paced": 2.5,
    "well paced": 2.5,
    "lucid": 2.6,
    "crystal-clear": 3.0,
    "crystal clear": 3.0,
    "approachable": 2.6,
    "inspiring": 3.2,
    "insightful": 2.7,
    "knowledgeable": 2.8,
    "interactive": 2.4,
    "supportive": 2.8,
    "thorough": 2.3,
    "organized": 2.4,
    "well-organized": 2.9,
    "well organized": 2.9,
    "well-structured": 2.8,
    "well structured": 2.8,
    "practical": 2.4,
    "hands-on": 2.6,
    "hands on": 2.6,
    "industry-relevant": 2.7,
    "industry relevant": 2.7,
    "responsive": 2.5,
    "patient": 2.5,
    "clear explanations": 3.0,
    "fair grading": 2.8,
    "transparent grading": 2.7,
    "stimulating": 2.6,
    "motivating": 2.8,
    "encouraging": 2.7,
    "enriching": 2.8,
    "illuminating": 2.9,
    "clear slides": 2.2,
    "helpful feedback": 2.9,
    "office hours": 1.5,
    "receptive": 2.4,
    "accommodating": 2.5,
    "practical skills": 2.7,
    "real-world": 2.5,
    "real world": 2.5,

    # Negative pedagogical & classroom issues
    "boring": -2.7,
    "confusing": -2.6,
    "outdated": -2.6,
    "lecture-heavy": -2.3,
    "lecture heavy": -2.3,
    "disorganized": -2.8,
    "monotonous": -2.5,
    "harsh grading": -2.8,
    "unfair": -3.0,
    "unresponsive": -2.9,
    "rushed": -2.4,
    "unapproachable": -2.8,
    "dull": -2.5,
    "poorly-structured": -2.8,
    "poorly structured": -2.8,
    "irrelevant": -2.6,
    "overwhelming": -2.6,
    "unclear": -2.5,
    "vague": -2.3,
    "strict": -1.6,
    "unhelpful": -2.7,
    "waste of time": -3.4,
    "reading off slides": -2.6,
    "slides reader": -2.7,
    "unprepared": -2.8,
    "unorganized": -2.8,
    "arbitrary": -2.5,
    "harshly": -2.6,
    "punishing": -2.5,
    "dry": -2.2,
    "tedious": -2.6,
    "chaotic": -2.9,
    "slow paced": -1.8,
    "slow-paced": -1.8,
    "fast paced": -1.2,
    "fast-paced": -1.2,
    "curve is brutal": -3.0,
    "brutal grading": -3.0,
    "unfair exams": -3.1,
    "network issues": -2.2,
    "broken equipment": -2.6,
    "obsolete": -2.7,
}


def get_enhanced_vader_analyzer() -> SentimentIntensityAnalyzer:
    """Instantiate a SentimentIntensityAnalyzer augmented with the education domain lexicon."""
    sia = SentimentIntensityAnalyzer()
    sia.lexicon.update(DOMAIN_LEXICON)
    return sia
