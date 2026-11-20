"""NLP package for Student Feedback Analysis.
Contains preprocessing, domain-augmented VADER sentiment analysis,
aspect-based sentiment extraction, and keyword extraction.
"""

from app.nlp.preprocess import clean_text_for_vader, clean_and_tokenize, ensure_nltk_resources
from app.nlp.sentiment import analyze_sentiment, get_sentiment_analyzer
from app.nlp.aspects import extract_aspect_sentiments, ASPECTS_CONFIG, get_common_concerns
from app.nlp.keywords import extract_keywords, extract_corpus_keywords
from app.nlp.domain_lexicon import DOMAIN_LEXICON, get_enhanced_vader_analyzer

__all__ = [
    "clean_text_for_vader",
    "clean_and_tokenize",
    "ensure_nltk_resources",
    "analyze_sentiment",
    "get_sentiment_analyzer",
    "extract_aspect_sentiments",
    "ASPECTS_CONFIG",
    "get_common_concerns",
    "extract_keywords",
    "extract_corpus_keywords",
    "DOMAIN_LEXICON",
    "get_enhanced_vader_analyzer",
]
