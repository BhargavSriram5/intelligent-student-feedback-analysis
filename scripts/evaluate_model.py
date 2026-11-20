"""Model evaluation and threshold grid-search script.
Evaluates:
1. Standard NLTK VADER (baseline without domain adaptation, thresholds 0.05 / -0.05).
2. Domain-Augmented VADER (with educational domain lexicon).
3. Tuned VADER (grid-searched threshold calibration maximizing macro F1).
4. TF-IDF + Logistic Regression baseline for comparison.

Computes Accuracy, Precision, Recall, F1 (per-class and macro), and confusion matrices.
Saves comprehensive results to data/evaluation_report.json.
"""

from __future__ import annotations

import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from nltk.sentiment.vader import SentimentIntensityAnalyzer

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app.nlp.domain_lexicon import DOMAIN_LEXICON, get_enhanced_vader_analyzer
from app.nlp.preprocess import clean_text_for_vader

DATA_DIR = BASE_DIR / "data"
CSV_FILE = DATA_DIR / "synthetic_feedback.csv"
REPORT_FILE = DATA_DIR / "evaluation_report.json"
LABELS = ["Negative", "Neutral", "Positive"]


def load_dataset() -> Tuple[List[str], List[str]]:
    """Load text and true sentiment labels from synthetic_feedback.csv."""
    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found at {CSV_FILE}. Run scripts/generate_synthetic_data.py first."
        )

    texts: List[str] = []
    labels: List[str] = []
    with open(CSV_FILE, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            texts.append(row["text"])
            labels.append(row["true_label"])
    return texts, labels


def classify_vader(
    texts: List[str],
    analyzer: SentimentIntensityAnalyzer,
    pos_thresh: float = 0.05,
    neg_thresh: float = -0.05,
) -> List[str]:
    """Run VADER classification on preprocessed texts."""
    preds: List[str] = []
    for t in texts:
        cleaned = clean_text_for_vader(t)
        score = analyzer.polarity_scores(cleaned)["compound"]
        if score >= pos_thresh:
            preds.append("Positive")
        elif score <= neg_thresh:
            preds.append("Negative")
        else:
            preds.append("Neutral")
    return preds


def compute_metrics(y_true: List[str], y_pred: List[str]) -> Dict[str, Any]:
    """Compute accuracy, per-class metrics, macro average, and confusion matrix."""
    acc = float(accuracy_score(y_true, y_pred))
    p, r, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=LABELS, zero_division=0
    )
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    cm = confusion_matrix(y_true, y_pred, labels=LABELS).tolist()

    per_class = {}
    for i, label in enumerate(LABELS):
        per_class[label] = {
            "precision": round(float(p[i]), 4),
            "recall": round(float(r[i]), 4),
            "f1_score": round(float(f1[i]), 4),
            "support": int(support[i]),
        }

    return {
        "accuracy": round(acc, 4),
        "macro_f1": round(macro_f1, 4),
        "per_class": per_class,
        "confusion_matrix": cm,
        "labels": LABELS,
    }


def grid_search_thresholds(
    texts: List[str], y_true: List[str], analyzer: SentimentIntensityAnalyzer
) -> Tuple[float, float, float]:
    """Grid search pos_threshold and neg_threshold to maximize Macro F1 score."""
    pos_candidates = [0.02, 0.05, 0.08, 0.10, 0.12, 0.15, 0.18, 0.20]
    neg_candidates = [-0.20, -0.18, -0.15, -0.12, -0.10, -0.08, -0.05, -0.02]

    # Pre-calculate compound scores to make grid search near-instantaneous
    cleaned_texts = [clean_text_for_vader(t) for t in texts]
    compounds = [analyzer.polarity_scores(c)["compound"] for c in cleaned_texts]

    best_macro_f1 = -1.0
    best_pos = 0.05
    best_neg = -0.05

    for pos_t in pos_candidates:
        for neg_t in neg_candidates:
            if neg_t >= pos_t:
                continue
            preds = []
            for sc in compounds:
                if sc >= pos_t:
                    preds.append("Positive")
                elif sc <= neg_t:
                    preds.append("Negative")
                else:
                    preds.append("Neutral")

            mf1 = f1_score(y_true, preds, average="macro", zero_division=0)
            if mf1 > best_macro_f1:
                best_macro_f1 = mf1
                best_pos = pos_t
                best_neg = neg_t

    return best_pos, best_neg, round(best_macro_f1, 4)


def train_sklearn_baseline(
    texts: List[str], labels: List[str]
) -> Dict[str, Any]:
    """Train TF-IDF + Logistic Regression baseline on 80/20 train/test split."""
    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.20, random_state=42, stratify=labels
    )
    vectorizer = TfidfVectorizer(max_features=2500, ngram_range=(1, 2))
    x_train_vec = vectorizer.fit_transform(x_train)
    x_test_vec = vectorizer.transform(x_test)

    clf = LogisticRegression(max_iter=1000, random_state=42)
    clf.fit(x_train_vec, y_train)

    y_pred = clf.predict(x_test_vec)
    metrics = compute_metrics(y_test, y_pred)
    return metrics


def main() -> None:
    print("=" * 70)
    print("  STUDENT FEEDBACK NLP MODEL EVALUATION & TUNING PIPELINE")
    print("=" * 70)

    texts, y_true = load_dataset()
    print(f"Loaded {len(texts)} samples from {CSV_FILE}")

    # 1. Standard VADER (Without domain lexicon)
    print("\n[1/4] Evaluating Baseline VADER (Raw Lexicon, Pos: 0.05, Neg: -0.05)...")
    raw_vader = SentimentIntensityAnalyzer()
    raw_preds = classify_vader(texts, raw_vader, pos_thresh=0.05, neg_thresh=-0.05)
    baseline_metrics = compute_metrics(y_true, raw_preds)

    # 2. VADER with Domain Lexicon (Default thresholds)
    print("[2/4] Evaluating Domain-Augmented VADER (With Education Lexicon)...")
    enhanced_vader = get_enhanced_vader_analyzer()
    enhanced_preds = classify_vader(texts, enhanced_vader, pos_thresh=0.05, neg_thresh=-0.05)
    domain_metrics = compute_metrics(y_true, enhanced_preds)

    # 3. Grid-search thresholds on Domain-Augmented VADER
    print("[3/4] Running Grid Search for Optimal Threshold Calibration...")
    best_pos, best_neg, best_grid_f1 = grid_search_thresholds(texts, y_true, enhanced_vader)
    print(f"      Optimal thresholds found: Positive >= {best_pos:.2f}, Negative <= {best_neg:.2f}")

    tuned_preds = classify_vader(texts, enhanced_vader, pos_thresh=best_pos, neg_thresh=best_neg)
    tuned_metrics = compute_metrics(y_true, tuned_preds)

    # 4. Optional Skikit-Learn TF-IDF + Logistic Regression Baseline
    print("[4/4] Training TF-IDF + Logistic Regression Reference Baseline (80/20 split)...")
    lr_metrics = train_sklearn_baseline(texts, y_true)

    # Prepare summary report
    report_data = {
        "dataset_size": len(texts),
        "best_thresholds": {
            "positive_threshold": best_pos,
            "negative_threshold": best_neg,
        },
        "models": {
            "vader_baseline": {
                "name": "NLTK VADER (Standard Lexicon, Defaults)",
                "thresholds": {"positive": 0.05, "negative": -0.05},
                "metrics": baseline_metrics,
            },
            "vader_domain": {
                "name": "NLTK VADER + Domain Lexicon (Defaults)",
                "thresholds": {"positive": 0.05, "negative": -0.05},
                "metrics": domain_metrics,
            },
            "vader_tuned": {
                "name": "NLTK VADER + Domain Lexicon (Tuned Thresholds)",
                "thresholds": {"positive": best_pos, "negative": best_neg},
                "metrics": tuned_metrics,
            },
            "sklearn_logistic_regression": {
                "name": "TF-IDF (1-2 gram) + Logistic Regression Baseline",
                "metrics": lr_metrics,
            },
        },
    }

    # Save to JSON
    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2)

    print(f"\n[+] Saved complete evaluation report to: {REPORT_FILE}")

    # Display comparison table
    print("\n" + "=" * 70)
    print(f"{'Model':<40} | {'Accuracy':<10} | {'Macro F1':<10}")
    print("-" * 70)
    print(
        f"{report_data['models']['vader_baseline']['name']:<40} | "
        f"{baseline_metrics['accuracy']:<10.4f} | "
        f"{baseline_metrics['macro_f1']:<10.4f}"
    )
    print(
        f"{report_data['models']['vader_domain']['name']:<40} | "
        f"{domain_metrics['accuracy']:<10.4f} | "
        f"{domain_metrics['macro_f1']:<10.4f}"
    )
    print(
        f"{report_data['models']['vader_tuned']['name']:<40} | "
        f"{tuned_metrics['accuracy']:<10.4f} | "
        f"{tuned_metrics['macro_f1']:<10.4f}"
    )
    print(
        f"{report_data['models']['sklearn_logistic_regression']['name']:<40} | "
        f"{lr_metrics['accuracy']:<10.4f} | "
        f"{lr_metrics['macro_f1']:<10.4f}"
    )
    print("=" * 70)
    print(f"Confusion Matrix (Tuned VADER, rows: True [Neg, Neu, Pos], cols: Pred):")
    for row in tuned_metrics["confusion_matrix"]:
        print(f"  {row}")
    print("=" * 70)


if __name__ == "__main__":
    main()
