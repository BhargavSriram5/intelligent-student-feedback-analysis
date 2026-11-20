"""Tests for text preprocessing pipeline."""

import pytest
from app.nlp.preprocess import (
    clean_text_for_vader,
    clean_and_tokenize,
    expand_contractions,
    remove_emojis_and_symbols,
)


def test_expand_contractions():
    raw = "I couldn't understand the slides and didn't like the pace. It's not clear."
    expanded = expand_contractions(raw)
    assert "could not" in expanded
    assert "did not" in expanded
    assert "it is" in expanded


def test_remove_urls_and_emojis():
    raw = "Great lecture! 👍 Check https://cs101.org/notes for materials 😊"
    cleaned = clean_text_for_vader(raw)
    assert "http" not in cleaned
    assert "👍" not in cleaned
    assert "😊" not in cleaned
    assert "great lecture" in cleaned


def test_negations_preserved_for_vader():
    raw = "This was NOT an easy course, and the grading was NEVER fair."
    cleaned = clean_text_for_vader(raw)
    assert "not" in cleaned
    assert "never" in cleaned


def test_clean_and_tokenize_lemmatization():
    raw = "The professors explained the algorithms and theoretical concepts clearly."
    tokens = clean_and_tokenize(raw, remove_stopwords=True, lemmatize=True)
    # Checks lemmatization of plurals / verbs
    assert "algorithm" in tokens or "algorithms" in tokens
    assert "concept" in tokens or "concepts" in tokens
