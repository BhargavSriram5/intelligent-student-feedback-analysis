"""Text preprocessing pipeline for student feedback.
Provides:
1. Preprocessing for VADER sentiment analysis:
   - Contraction expansion
   - URL & emoji removal
   - Extra whitespace normalization
   - Preserves negation particles (not, never, no, neither, nor, without) so VADER's
     negation detection functions with high precision.
2. Tokenization, stopword removal, and lemmatization for aspect matching and keyword extraction.
"""

from __future__ import annotations

import os
import re
import unicodedata
from typing import List, Set
import nltk

# Automatic download of required NLTK corpora
_NLTK_RESOURCES_CHECKED = False


# Paths where each required NLTK resource is expected to be found
_NLTK_RESOURCE_PATHS = {
    "vader_lexicon": ["sentiment/vader_lexicon.zip", "sentiment/vader_lexicon/vader_lexicon.txt"],
    "stopwords": ["corpora/stopwords", "corpora/stopwords.zip"],
    "punkt": ["tokenizers/punkt", "tokenizers/punkt.zip"],
    "punkt_tab": ["tokenizers/punkt_tab", "tokenizers/punkt_tab.zip"],
    "wordnet": ["corpora/wordnet", "corpora/wordnet.zip"],
    "omw-1.4": ["corpora/omw-1.4", "corpora/omw-1.4.zip"],
}


def _nltk_resource_present(paths: List[str]) -> bool:
    for path in paths:
        try:
            nltk.data.find(path)
            return True
        except LookupError:
            continue
    return False


def ensure_nltk_resources() -> None:
    """Safely check and download required NLTK datasets on first run."""
    global _NLTK_RESOURCES_CHECKED
    if _NLTK_RESOURCES_CHECKED:
        return

    # Pick a writable folder for downloads (the app folder is read-only on Vercel).
    download_dir = None
    for candidate in ("/tmp/nltk_data", os.path.join(os.path.expanduser("~"), "nltk_data")):
        try:
            os.makedirs(candidate, exist_ok=True)
            if os.access(candidate, os.W_OK):
                download_dir = candidate
                break
        except OSError:
            continue

    for res, paths in _NLTK_RESOURCE_PATHS.items():
        if _nltk_resource_present(paths):
            continue
        try:
            nltk.download(res, download_dir=download_dir, quiet=True)
        except Exception:
            pass
    _NLTK_RESOURCES_CHECKED = True


# Run resource verification upon module import
ensure_nltk_resources()

from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

# Contractions dictionary for English text
CONTRACTIONS_DICT = {
    "ain't": "am not",
    "aren't": "are not",
    "can't": "cannot",
    "can't've": "cannot have",
    "'cause": "because",
    "could've": "could have",
    "couldn't": "could not",
    "couldn't've": "could not have",
    "didn't": "did not",
    "doesn't": "does not",
    "don't": "do not",
    "hadn't": "had not",
    "hadn't've": "had not have",
    "hasn't": "has not",
    "haven't": "have not",
    "he'd": "he would",
    "he'd've": "he would have",
    "he'll": "he will",
    "he'll've": "he will have",
    "he's": "he is",
    "how'd": "how did",
    "how'd'y": "how do you",
    "how'll": "how will",
    "how's": "how is",
    "i'd": "i would",
    "i'd've": "i would have",
    "i'll": "i will",
    "i'll've": "i will have",
    "i'm": "i am",
    "i've": "i have",
    "isn't": "is not",
    "it'd": "it would",
    "it'd've": "it would have",
    "it'll": "it will",
    "it'll've": "it will have",
    "it's": "it is",
    "let's": "let us",
    "ma'am": "madam",
    "mayn't": "may not",
    "might've": "might have",
    "mightn't": "might not",
    "mightn't've": "might not have",
    "must've": "must have",
    "mustn't": "must not",
    "mustn't've": "must not have",
    "needn't": "need not",
    "needn't've": "need not have",
    "o'clock": "of the clock",
    "oughtn't": "ought not",
    "oughtn't've": "ought not have",
    "shan't": "shall not",
    "sha'n't": "shall not",
    "shan't've": "shall not have",
    "she'd": "she would",
    "she'd've": "she would have",
    "she'll": "she will",
    "she'll've": "she will have",
    "she's": "she is",
    "should've": "should have",
    "shouldn't": "should not",
    "shouldn't've": "should not have",
    "so've": "so have",
    "so's": "so is",
    "that'd": "that would",
    "that'd've": "that would have",
    "that's": "that is",
    "there'd": "there would",
    "there'd've": "there would have",
    "there's": "there is",
    "they'd": "they would",
    "they'd've": "they would have",
    "they'll": "they will",
    "they'll've": "they will have",
    "they're": "they are",
    "they've": "they have",
    "to've": "to have",
    "wasn't": "was not",
    "we'd": "we would",
    "we'd've": "we would have",
    "we'll": "we will",
    "we'll've": "we will have",
    "we're": "we are",
    "we've": "we have",
    "weren't": "were not",
    "what'll": "what will",
    "what'll've": "what will have",
    "what're": "what are",
    "what's": "what is",
    "what've": "what have",
    "when's": "when is",
    "when've": "when have",
    "where'd": "where did",
    "where's": "where is",
    "where've": "where have",
    "who'll": "who will",
    "who'll've": "who will have",
    "who's": "who is",
    "who've": "who have",
    "why's": "why is",
    "why've": "why have",
    "will've": "will have",
    "won't": "will not",
    "won't've": "will not have",
    "would've": "would have",
    "wouldn't": "would not",
    "wouldn't've": "would not have",
    "y'all": "you all",
    "y'all'd": "you all would",
    "y'all'd've": "you all would have",
    "y'all're": "you all are",
    "y'all've": "you all have",
    "you'd": "you would",
    "you'd've": "you would have",
    "you'll": "you will",
    "you'll've": "you will have",
    "you're": "you are",
    "you've": "you have",
}

# Regex for URL removal
URL_PATTERN = re.compile(r"https?://\S+|www\.\S+")

# Compiled contraction regex for case-insensitive replacement
CONTRACTION_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in CONTRACTIONS_DICT.keys()) + r")\b",
    flags=re.IGNORECASE,
)

# Negation words that must NOT be removed by stopwords for sentiment/keywords
NEGATION_WORDS: Set[str] = {
    "not",
    "no",
    "never",
    "neither",
    "nor",
    "hardly",
    "scarcely",
    "barely",
    "cannot",
    "without",
}

# Customized stopword set
_base_stopwords = set(stopwords.words("english"))
STOPWORDS_WITH_NEGATIONS_PRESERVED = _base_stopwords - NEGATION_WORDS

# Standard stopword set for pure keyword extraction (nouns/adjectives)
STANDARD_STOPWORDS = _base_stopwords.union(
    {
        "course",
        "faculty",
        "student",
        "students",
        "class",
        "semester",
        "professor",
        "teacher",
        "really",
        "much",
        "also",
        "get",
        "would",
        "could",
        "make",
        "even",
        "every",
        "well",
        "way",
        "many",
        "like",
        "one",
        "two",
    }
)

_lemmatizer = WordNetLemmatizer()


def expand_contractions(text: str) -> str:
    """Expand contractions (e.g., 'don't' -> 'do not')."""
    def replace(match: re.Match) -> str:
        matched_str = match.group(0).lower()
        return CONTRACTIONS_DICT.get(matched_str, matched_str)

    return CONTRACTION_PATTERN.sub(replace, text)


def remove_emojis_and_symbols(text: str) -> str:
    """Strip emojis and non-standard symbols while keeping standard ASCII/Latin punctuation."""
    # Normalize unicode to decomposed form then remove non-ASCII symbols
    cleaned_chars = []
    for char in text:
        cat = unicodedata.category(char)
        # So: Other Symbol (emojis), Cs: Surrogate, Cn: Unassigned
        if cat.startswith("So") or cat.startswith("Cs"):
            continue
        cleaned_chars.append(char)
    cleaned = "".join(cleaned_chars)
    # Filter out residual emoji ranges
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F300-\U0001F5FF"  # symbols & pictographs
        "\U0001F680-\U0001F6FF"  # transport & map symbols
        "\U0001F1E0-\U0001F1FF"  # flags (iOS)
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "]+",
        flags=re.UNICODE,
    )
    return emoji_pattern.sub(r" ", cleaned)


def clean_text_for_vader(text: str) -> str:
    """Preprocess text for VADER sentiment analysis:
    - Lowercase
    - Expand contractions
    - Remove URLs
    - Remove emojis
    - Normalize extra whitespace
    - Negations (not, never, no) remain intact.
    """
    if not text:
        return ""

    # 1. Expand contractions first to retain 'do not', 'cannot', etc.
    text = expand_contractions(text)

    # 2. Lowercase as specified in requirements
    text = text.lower()

    # 3. Remove URLs
    text = URL_PATTERN.sub(" ", text)

    # 4. Remove emojis & non-text symbols
    text = remove_emojis_and_symbols(text)

    # 5. Normalize extra whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


def clean_and_tokenize(
    text: str, remove_stopwords: bool = True, lemmatize: bool = True
) -> List[str]:
    """Tokenize and optionally lemmatize cleaned text for keywords/aspects."""
    cleaned = clean_text_for_vader(text)
    # Remove punctuation for word token extraction
    tokens = word_tokenize(cleaned)
    words = [t for t in tokens if t.isalpha()]

    if remove_stopwords:
        words = [w for w in words if w not in STANDARD_STOPWORDS and len(w) > 2]

    if lemmatize:
        words = [_lemmatizer.lemmatize(w) for w in words]

    return words
