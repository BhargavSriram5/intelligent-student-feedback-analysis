
"""Dashboard views for the Student Feedback NLP System.

Includes analytics, faculty leaderboards, course analysis,
feedback exploration, and REAL/SYNTHETIC/ALL filtering.
"""

from __future__ import annotations

import json
from pathlib import Path

from flask import Blueprint, current_app, render_template, request
from sqlalchemy import func

from app.models import Course, Faculty, Feedback, db
from app.nlp.aspects import ASPECTS_CONFIG, get_common_concerns
from app.nlp.keywords import extract_corpus_keywords
from app.routes.auth import login_required


dashboard_bp = Blueprint("dashboard", __name__)


# ==========================================================
# HELPER FUNCTIONS
# ==========================================================

def load_evaluation_report() -> dict:
    """Load saved NLP model evaluation results."""

    report_path = (
        Path(current_app.root_path).parent
        / "data"
        / "evaluation_report.json"
    )

    if report_path.exists():
        try:
            with open(report_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass

    return {}


def get_selected_data_source():
    """Get selected data source, defaulting to REAL."""

    source = request.args.get(
        "data_source", "REAL"
    ).upper()

    if source not in ("REAL", "SYNTHETIC", "ALL"):
        source = "REAL"

    return source


def get_filtered_feedback_query(data_source):
    """Return a filtered SQLAlchemy feedback query."""

    query = Feedback.query

    if data_source != "ALL":
        query = query.filter(
            Feedback.data_source == data_source
        )

    return query


# ==========================================================
# MAIN ANALYTICS DASHBOARD
# ==========================================================

@dashboard_bp.route("/dashboard")
@login_required
def dashboard():

    data_source = get_selected_data_source()

    feedback_query = get_filtered_feedback_query(
        data_source
    )

    faculty_list = Faculty.query.order_by(
        Faculty.name
    ).all()

    courses_list = Course.query.order_by(
        Course.code
    ).all()

    # Total feedback
    total_feedback = feedback_query.count()

    # Sentiment counts
    pos_count = feedback_query.filter(
        Feedback.sentiment_label == "Positive"
    ).count()

    neu_count = feedback_query.filter(
        Feedback.sentiment_label == "Neutral"
    ).count()

    neg_count = feedback_query.filter(
        Feedback.sentiment_label == "Negative"
    ).count()

    # Percentages
    pos_pct = (
        round(pos_count / total_feedback * 100, 1)
        if total_feedback else 0.0
    )

    neu_pct = (
        round(neu_count / total_feedback * 100, 1)
        if total_feedback else 0.0
    )

    neg_pct = (
        round(neg_count / total_feedback * 100, 1)
        if total_feedback else 0.0
    )

    # Average compound score
    avg_compound = (
        feedback_query
        .with_entities(func.avg(Feedback.compound_score))
        .scalar()
        or 0.0
    )

    # Average rating
    avg_rating = (
        feedback_query
        .filter(Feedback.rating.isnot(None))
        .with_entities(func.avg(Feedback.rating))
        .scalar()
        or 0.0
    )

    # Common negative feedback concerns
    negative_feedbacks = feedback_query.filter(
        Feedback.sentiment_label == "Negative"
    ).all()

    concerns_data = get_common_concerns(
        negative_feedbacks,
        top_n=5
    )

    # Existing model evaluation report
    eval_report = load_evaluation_report()

    # Latest feedback for selected source
    recent_feedback = (
        feedback_query
        .order_by(
            Feedback.created_at.desc(),
            Feedback.id.desc()
        )
        .limit(5)
        .all()
    )

    # Source counts
    real_count = Feedback.query.filter(
        Feedback.data_source == "REAL"
    ).count()

    synthetic_count = Feedback.query.filter(
        Feedback.data_source == "SYNTHETIC"
    ).count()

    all_count = Feedback.query.count()

    return render_template(
        "dashboard.html",
        total_feedback=total_feedback,
        pos_count=pos_count,
        neu_count=neu_count,
        neg_count=neg_count,
        pos_pct=pos_pct,
        neu_pct=neu_pct,
        neg_pct=neg_pct,
        avg_compound=round(float(avg_compound), 4),
        avg_rating=round(float(avg_rating), 2),
        faculty_list=faculty_list,
        courses_list=courses_list,
        concerns=concerns_data,
        eval_report=eval_report,
        recent_feedback=recent_feedback,
        aspects_config=ASPECTS_CONFIG,
        data_source=data_source,
        real_count=real_count,
        synthetic_count=synthetic_count,
        all_count=all_count,
    )


# ==========================================================
# FACULTY LEADERBOARD - FILTERED
# ==========================================================

@dashboard_bp.route("/faculty")
@login_required
def faculty_list_view():
    """Faculty rankings based on the selected feedback source."""

    data_source = get_selected_data_source()

    all_faculty = Faculty.query.order_by(
        Faculty.name
    ).all()

    leaderboard = []

    for faculty in all_faculty:

        # Get feedback only from the selected source
        feedbacks = (
            get_filtered_feedback_query(data_source)
            .filter(Feedback.faculty_id == faculty.id)
            .all()
        )

        
        count = len(feedbacks)

        # Show only faculty who received feedback
        # from the selected data source
        if count == 0 and data_source == "REAL":
            continue

        if count > 0:


            positive_count = sum(
                1 for fb in feedbacks
                if fb.sentiment_label == "Positive"
            )

            negative_count = sum(
                1 for fb in feedbacks
                if fb.sentiment_label == "Negative"
            )

            avg_compound = (
                sum(fb.compound_score for fb in feedbacks)
                / count
            )

            ratings = [
                fb.rating for fb in feedbacks
                if fb.rating is not None
            ]

            avg_rating = (
                sum(ratings) / len(ratings)
                if ratings else 0.0
            )

            positive_pct = (
                positive_count / count * 100
            )

        else:

            positive_count = 0
            negative_count = 0
            avg_compound = 0.0
            avg_rating = 0.0
            positive_pct = 0.0

        leaderboard.append({
            "faculty": faculty,
            "total_feedback": count,
            "positive_count": positive_count,
            "negative_count": negative_count,
            "positive_pct": round(positive_pct, 1),
            "avg_compound": round(avg_compound, 4),
            "avg_rating": round(avg_rating, 2),
        })

    # Faculty without feedback appear last
    leaderboard.sort(
        key=lambda item: (
            item["total_feedback"] > 0,
            item["positive_pct"],
            item["avg_compound"]
        ),
        reverse=True
    )

    return render_template(
        "faculty.html",
        leaderboard=leaderboard,
        data_source=data_source,
    )


# ==========================================================
# FACULTY DETAIL - FILTERED
# ==========================================================

@dashboard_bp.route("/faculty/<int:id>")
@login_required
def faculty_detail_view(id: int):
    """Detailed faculty analytics for selected data source."""

    faculty = Faculty.query.get_or_404(id)

    data_source = get_selected_data_source()

    feedbacks = (
        get_filtered_feedback_query(data_source)
        .filter(Feedback.faculty_id == id)
        .order_by(
            Feedback.created_at.desc(),
            Feedback.id.desc()
        )
        .all()
    )

    total = len(feedbacks)

    pos = sum(
        1 for fb in feedbacks
        if fb.sentiment_label == "Positive"
    )

    neu = sum(
        1 for fb in feedbacks
        if fb.sentiment_label == "Neutral"
    )

    neg = sum(
        1 for fb in feedbacks
        if fb.sentiment_label == "Negative"
    )

    pos_pct = (
        round(pos / total * 100, 1)
        if total else 0.0
    )

    neu_pct = (
        round(neu / total * 100, 1)
        if total else 0.0
    )

    neg_pct = (
        round(neg / total * 100, 1)
        if total else 0.0
    )

    avg_comp = (
        sum(fb.compound_score for fb in feedbacks) / total
        if total else 0.0
    )

    ratings = [
        fb.rating for fb in feedbacks
        if fb.rating is not None
    ]

    avg_rtg = (
        sum(ratings) / len(ratings)
        if ratings else 0.0
    )

    texts = [fb.text for fb in feedbacks]

    keywords_data = extract_corpus_keywords(
        texts,
        top_n=12
    )

    return render_template(
        "faculty_detail.html",
        faculty=faculty,
        feedbacks=feedbacks,
        total=total,
        pos=pos,
        neu=neu,
        neg=neg,
        pos_pct=pos_pct,
        neu_pct=neu_pct,
        neg_pct=neg_pct,
        avg_compound=round(avg_comp, 4),
        avg_rating=round(avg_rtg, 2),
        keywords=keywords_data,
        aspects_config=ASPECTS_CONFIG,
        data_source=data_source,
    )


# ==========================================================
# COURSE LEADERBOARD
# ==========================================================


@dashboard_bp.route("/course")
@login_required
def course_list_view():
    """Course overview filtered by feedback data source."""

    data_source = get_selected_data_source()

    all_courses = Course.query.order_by(Course.code).all()
    course_data = []

    for course in all_courses:

        feedbacks = (
            get_filtered_feedback_query(data_source)
            .filter(Feedback.course_id == course.id)
            .all()
        )

        count = len(feedbacks)

        # Hide courses without matching feedback in REAL mode
        if data_source == "REAL" and count == 0:
            continue

        positive_count = sum(
            1 for fb in feedbacks
            if fb.sentiment_label == "Positive"
        )

        negative_count = sum(
            1 for fb in feedbacks
            if fb.sentiment_label == "Negative"
        )

        avg_compound = (
            sum(fb.compound_score for fb in feedbacks) / count
            if count else 0.0
        )

        ratings = [
            fb.rating for fb in feedbacks
            if fb.rating is not None
        ]

        avg_rating = (
            sum(ratings) / len(ratings)
            if ratings else 0.0
        )

        positive_pct = (
            round(positive_count / count * 100, 1)
            if count else 0.0
        )

        course_data.append({
            "course": course,
            "total_feedback": count,
            "positive_count": positive_count,
            "negative_count": negative_count,
            "positive_pct": positive_pct,
            "avg_compound": round(avg_compound, 4),
            "avg_rating": round(avg_rating, 2),
        })

    return render_template(
        "course.html",
        courses=course_data,
        data_source=data_source,
    )


# ==========================================================
# COURSE DETAIL
# ==========================================================

@dashboard_bp.route("/course/<int:id>")
@login_required
def course_detail_view(id: int):
    """Detailed analytics for an individual course."""

    course = Course.query.get_or_404(id)

    
    data_source = get_selected_data_source()

    feedbacks = (
        get_filtered_feedback_query(data_source)
        .filter(Feedback.course_id == id)
        .order_by(Feedback.created_at.desc())
        .all()
    )


    total = len(feedbacks)

    pos = sum(
        1 for fb in feedbacks
        if fb.sentiment_label == "Positive"
    )

    neu = sum(
        1 for fb in feedbacks
        if fb.sentiment_label == "Neutral"
    )

    neg = sum(
        1 for fb in feedbacks
        if fb.sentiment_label == "Negative"
    )

    pos_pct = (
        round(pos / total * 100, 1)
        if total else 0.0
    )

    neu_pct = (
        round(neu / total * 100, 1)
        if total else 0.0
    )

    neg_pct = (
        round(neg / total * 100, 1)
        if total else 0.0
    )

    avg_comp = (
        sum(fb.compound_score for fb in feedbacks) / total
        if total else 0.0
    )

    ratings = [
        fb.rating for fb in feedbacks
        if fb.rating is not None
    ]

    avg_rtg = (
        sum(ratings) / len(ratings)
        if ratings else 0.0
    )

    texts = [fb.text for fb in feedbacks]

    keywords_data = extract_corpus_keywords(
        texts,
        top_n=12
    )

    return render_template(
        "course_detail.html",
        course=course,
        feedbacks=feedbacks,
        total=total,
        pos=pos,
        neu=neu,
        neg=neg,
        data_source=data_source,
        pos_pct=pos_pct,
        neu_pct=neu_pct,
        neg_pct=neg_pct,
        avg_compound=round(avg_comp, 4),
        avg_rating=round(avg_rtg, 2),
        keywords=keywords_data,
        aspects_config=ASPECTS_CONFIG,
    )


# ==========================================================
# FEEDBACK EXPLORER
# ==========================================================


@dashboard_bp.route("/feedback-list")
@login_required
def feedback_list_view():
    """Feedback Explorer with source and search filtering."""

    faculty_list = Faculty.query.order_by(
        Faculty.name
    ).all()

    courses_list = Course.query.order_by(
        Course.code
    ).all()

    # Selected feedback source
    data_source = get_selected_data_source()

    # Existing filters
    search = request.args.get("search", "").strip()

    faculty_id = request.args.get(
        "faculty_id", type=int
    )

    course_id = request.args.get(
        "course_id", type=int
    )

    sentiment = request.args.get("sentiment")

    page = request.args.get("page", 1, type=int)
    page = max(1, page or 1)

    limit = 20

    # Start with source-filtered feedback
    query = get_filtered_feedback_query(data_source)

    # Faculty filter
    if faculty_id:
        query = query.filter(
            Feedback.faculty_id == faculty_id
        )

    # Course filter
    if course_id:
        query = query.filter(
            Feedback.course_id == course_id
        )

    # Sentiment filter
    if sentiment in ("Positive", "Neutral", "Negative"):
        query = query.filter(
            Feedback.sentiment_label == sentiment
        )

    # Search text
    if search:
        query = query.filter(
            Feedback.text.ilike(f"%{search}%")
        )

    # Count matching records
    total = query.count()

    total_pages = (
        (total + limit - 1) // limit
        if total else 1
    )

    # Retrieve current page
    feedbacks = (
        query
        .order_by(
            Feedback.created_at.desc(),
            Feedback.id.desc()
        )
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    return render_template(
        "feedback_list.html",
        feedbacks=feedbacks,
        faculty_list=faculty_list,
        courses_list=courses_list,
        page=page,
        total_pages=total_pages,
        total_items=total,
        current_faculty=faculty_id,
        current_course=course_id,
        current_sentiment=sentiment,
        search_query=search,
        data_source=data_source,
    )
