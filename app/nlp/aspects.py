"""Aspect-based sentiment analysis for student feedback.
Detects 6 key educational aspects using keyword and phrase dictionaries:
1. Teaching Quality
2. Course Difficulty
3. Syllabus Content
4. Learning Experience
5. Assessment & Grading
6. Facilities/Resources

Evaluates sentiment at the sentence level so contrasting sentiments within the
same feedback (e.g. 'teaching is great but exams are too hard') are attributed
accurately to their respective aspects.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, List, Optional
import nltk
from nltk.tokenize import sent_tokenize
from app.nlp.preprocess import clean_text_for_vader, clean_and_tokenize, _lemmatizer
from app.nlp.sentiment import analyze_sentiment, get_sentiment_analyzer

# Comprehensive aspect keyword dictionaries
ASPECTS_CONFIG: Dict[str, Dict[str, Any]] = {
    "Teaching Quality": {
        "display_name": "Teaching Quality",
        "icon": "chalkboard-teacher",
        "keywords": [
            "teach",
            "teacher",
            "teaching",
            "professor",
            "faculty",
            "instructor",
            "lecturer",
            "lecture",
            "lectures",
            "explanation",
            "explanations",
            "explain",
            "explains",
            "delivery",
            "clarity",
            "engaging",
            "pedagogy",
            "communication",
            "slides",
            "office hours",
            "approachable",
            "patient",
            "monotonous",
            "boring",
            "unclear",
            "slide reader",
        ],
    },
    "Course Difficulty": {
        "display_name": "Course Difficulty",
        "icon": "tachometer-alt",
        "keywords": [
            "difficulty",
            "difficult",
            "hard",
            "easy",
            "tough",
            "complex",
            "complexity",
            "pace",
            "pacing",
            "heavy",
            "rigorous",
            "workload",
            "manageable",
            "demanding",
            "challenging",
            "fast-paced",
            "slow-paced",
            "level",
            "steep",
            "overwhelming",
            "struggle",
        ],
    },
    "Syllabus Content": {
        "display_name": "Syllabus Content",
        "icon": "book-open",
        "keywords": [
            "syllabus",
            "curriculum",
            "content",
            "topic",
            "topics",
            "material",
            "materials",
            "subject",
            "theory",
            "coverage",
            "outdated",
            "modern",
            "relevant",
            "relevance",
            "depth",
            "breadth",
            "textbook",
            "readings",
            "modules",
            "theoretical",
        ],
    },
    "Learning Experience": {
        "display_name": "Learning Experience",
        "icon": "lightbulb",
        "keywords": [
            "experience",
            "learning",
            "learned",
            "insight",
            "insightful",
            "skill",
            "skills",
            "practical",
            "hands-on",
            "project",
            "projects",
            "coding",
            "assignment",
            "assignments",
            "growth",
            "motivation",
            "interactive",
            "interesting",
            "inspiring",
            "fun",
            "enriching",
            "real-world",
        ],
    },
    "Assessment & Grading": {
        "display_name": "Assessment & Grading",
        "icon": "clipboard-check",
        "keywords": [
            "exam",
            "exams",
            "grading",
            "grade",
            "grades",
            "graded",
            "quiz",
            "quizzes",
            "marks",
            "test",
            "tests",
            "evaluation",
            "evaluations",
            "scoring",
            "rubric",
            "harsh",
            "fair",
            "unfair",
            "midterm",
            "midterms",
            "final",
            "finals",
            "feedback",
            "curve",
            "arbitrary",
            "lenient",
            "strict",
        ],
    },
    "Facilities/Resources": {
        "display_name": "Facilities & Resources",
        "icon": "desktop",
        "keywords": [
            "lab",
            "labs",
            "facility",
            "facilities",
            "computer",
            "computers",
            "system",
            "systems",
            "software",
            "hardware",
            "wifi",
            "internet",
            "network",
            "library",
            "resource",
            "resources",
            "portal",
            "classroom",
            "projector",
            "recording",
            "recordings",
            "equipment",
            "workstation",
        ],
    },
}


def _sentence_matches_aspect(sentence_lower: str, keywords: List[str]) -> bool:
    """Check if a lowercase sentence matches any keyword or phrase for an aspect."""
    for kw in keywords:
        if " " in kw:
            # Multi-word phrase search
            if kw in sentence_lower:
                return True
        else:
            # Word boundary regex search
            if re.search(r"\b" + re.escape(kw) + r"\b", sentence_lower):
                return True
    return False


def extract_aspect_sentiments(
    text: str,
    pos_threshold: float = 0.05,
    neg_threshold: float = -0.05,
) -> Dict[str, Dict[str, Any]]:
    """Extract aspects mentioned in the text and analyze sentiment for each aspect

    at the sentence level.

    Args:
        text: Raw student feedback string.
        pos_threshold: Threshold for positive sentiment.
        neg_threshold: Threshold for negative sentiment.

    Returns:
        Dict mapping aspect names to:
            - detected (bool)
            - sentiment ('Positive' | 'Neutral' | 'Negative')
            - compound (float)
            - mentions (list of matching sentences)
    """
    analyzer = get_sentiment_analyzer()
    sentences = sent_tokenize(text)

    # Initialize container for each aspect
    aspect_results: Dict[str, Dict[str, Any]] = {}
    for aspect_name in ASPECTS_CONFIG:
        aspect_results[aspect_name] = {
            "detected": False,
            "sentiment": "Neutral",
            "compound": 0.0,
            "mention_count": 0,
            "mentions": [],
        }

    # If no sentences found, return default
    if not sentences:
        return aspect_results

    # Evaluate each sentence
    for sent in sentences:
        cleaned_sent = clean_text_for_vader(sent)
        if not cleaned_sent:
            continue

        sent_score = analyzer.polarity_scores(cleaned_sent)["compound"]

        # Check which aspect(s) this sentence discusses
        for aspect_name, conf in ASPECTS_CONFIG.items():
            if _sentence_matches_aspect(cleaned_sent, conf["keywords"]):
                aspect_results[aspect_name]["detected"] = True
                aspect_results[aspect_name]["mention_count"] += 1
                aspect_results[aspect_name]["mentions"].append(sent.strip())
                # Accumulate compound score
                aspect_results[aspect_name]["compound"] += sent_score

    # Compute averages and assign sentiment labels for detected aspects
    for aspect_name, data in aspect_results.items():
        if data["detected"] and data["mention_count"] > 0:
            avg_comp = data["compound"] / data["mention_count"]
            data["compound"] = round(avg_comp, 4)
            if avg_comp >= pos_threshold:
                data["sentiment"] = "Positive"
            elif avg_comp <= neg_threshold:
                data["sentiment"] = "Negative"
            else:
                data["sentiment"] = "Neutral"
        else:
            data["compound"] = 0.0
            data["sentiment"] = "Not Mentioned"

    return aspect_results


def get_common_concerns(feedback_items: List[Any], top_n: int = 5) -> Dict[str, Any]:
    """Aggregate negative feedback to identify the most common student concerns:

    1. Most frequently criticized aspects.
    2. Most frequent negative bigrams / phrases.
    """
    from app.nlp.keywords import extract_keywords

    aspect_counter: Counter[str] = Counter()
    negative_texts: List[str] = []

    for fb in feedback_items:
        # Determine sentiment and aspect data
        sentiment = (
            fb.sentiment_label
            if hasattr(fb, "sentiment_label")
            else fb.get("sentiment_label", "")
        )
        if sentiment == "Negative":
            text = fb.text if hasattr(fb, "text") else fb.get("text", "")
            negative_texts.append(text)

            aspects = fb.aspects if hasattr(fb, "aspects") else fb.get("aspects", {})
            for asp, d in aspects.items():
                if isinstance(d, dict) and d.get("detected") and d.get("sentiment") == "Negative":
                    aspect_counter[asp] += 1

    # Extract negative bigrams
    bigram_counter: Counter[str] = Counter()
    for text in negative_texts:
        tokens = clean_and_tokenize(text, remove_stopwords=True, lemmatize=True)
        for i in range(len(tokens) - 1):
            bg = f"{tokens[i]} {tokens[i+1]}"
            bigram_counter[bg] += 1

    top_aspects = [
        {"aspect": asp, "count": count}
        for asp, count in aspect_counter.most_common(top_n)
    ]
    top_bigrams = [
        {"phrase": bg, "count": count}
        for bg, count in bigram_counter.most_common(top_n)
    ]

    return {
        "negative_feedback_count": len(negative_texts),
        "top_criticized_aspects": top_aspects,
        "top_negative_phrases": top_bigrams,
    }
