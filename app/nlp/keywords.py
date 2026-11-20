"""Keyword and keyphrase extraction engine for student feedback.
Uses tokenization, educational stopword filtering, lemmatization, and n-gram frequency.
Supports per-feedback extraction and aggregated corpus-level extraction (global,
per faculty, or per course).
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Dict, List, Optional
from app.nlp.preprocess import clean_and_tokenize


def extract_keywords(text: str, top_n: int = 5) -> List[str]:
    """Extract top descriptive keywords and keyphrases (unigrams and bigrams)

    from a single student feedback comment.
    """
    tokens = clean_and_tokenize(text, remove_stopwords=True, lemmatize=True)
    if not tokens:
        return []

    # Count unigrams
    unigram_counts = Counter(tokens)

    # Count bigrams
    bigrams = [f"{tokens[i]} {tokens[i+1]}" for i in range(len(tokens) - 1)]
    bigram_counts = Counter(bigrams)

    results: List[str] = []

    # Prioritize high-frequency or prominent bigrams first, then unigrams
    for bg, _ in bigram_counts.most_common(2):
        results.append(bg)

    for ug, _ in unigram_counts.most_common(top_n):
        if ug not in results and not any(ug in bg for bg in results):
            results.append(ug)
        if len(results) >= top_n:
            break

    return results[:top_n]


def extract_corpus_keywords(
    texts: List[str], top_n: int = 15
) -> Dict[str, Any]:
    """Aggregate keywords across a collection of texts (global, per faculty, or per course).

    Returns:
        Dict with 'top_unigrams' and 'top_bigrams' alongside their occurrence counts.
    """
    unigram_counts: Counter[str] = Counter()
    bigram_counts: Counter[str] = Counter()

    for text in texts:
        tokens = clean_and_tokenize(text, remove_stopwords=True, lemmatize=True)
        unigram_counts.update(tokens)
        bigrams = [f"{tokens[i]} {tokens[i+1]}" for i in range(len(tokens) - 1)]
        bigram_counts.update(bigrams)

    top_unigrams = [
        {"word": word, "count": count}
        for word, count in unigram_counts.most_common(top_n)
    ]
    top_bigrams = [
        {"phrase": phrase, "count": count}
        for phrase, count in bigram_counts.most_common(top_n)
    ]

    return {
        "unigrams": top_unigrams,
        "bigrams": top_bigrams,
        "total_words_analyzed": sum(unigram_counts.values()),
    }
