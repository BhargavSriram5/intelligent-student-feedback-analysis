
"""REST API and Real-Time SSE endpoints.

Provides JSON services for dashboard charts, metrics,
faculty/course analysis, filtering, CSV export,
and Server-Sent Events streaming.

Supports REAL, SYNTHETIC and ALL feedback sources.
"""

from __future__ import annotations

import csv
import io
import json
import queue
import time

from datetime import datetime, timedelta, timezone
from typing import Any, Dict

from flask import (
    Blueprint,
    Response,
    current_app,
    jsonify,
    request,
    stream_with_context,
)

from sqlalchemy import func

from app.models import (
    Course,
    Faculty,
    FacultyCourse,
    Feedback,
    db,
)

from app.nlp.aspects import (
    ASPECTS_CONFIG,
    extract_aspect_sentiments,
)

from app.nlp.keywords import (
    extract_corpus_keywords,
    extract_keywords,
)

from app.nlp.sentiment import analyze_sentiment
from app.routes.sse import sse_broadcaster

api_bp = Blueprint("api", __name__, url_prefix="/api")


# =====================================================
# DATA SOURCE FILTER HELPERS
# =====================================================

def get_data_source():
    """Get REAL, SYNTHETIC or ALL from query parameters."""

    source = request.args.get(
        "data_source", "REAL"
    ).upper()

    if source not in ("REAL", "SYNTHETIC", "ALL"):
        source = "REAL"

    return source


def filtered_feedback_query():
    """Return feedback filtered by data source."""

    query = Feedback.query
    source = get_data_source()

    if source != "ALL":
        query = query.filter(
            Feedback.data_source == source
        )

    return query


def apply_faculty_course_filters(query):
    """Apply optional faculty and course filters."""

    faculty_id = request.args.get(
        "faculty_id", type=int
    )

    course_id = request.args.get(
        "course_id", type=int
    )

    if faculty_id:
        query = query.filter(
            Feedback.faculty_id == faculty_id
        )

    if course_id:
        query = query.filter(
            Feedback.course_id == course_id
        )

    return query


def apply_list_filters(query):
    """Apply search, sentiment and date filters."""

    query = apply_faculty_course_filters(query)

    sentiment = request.args.get("sentiment")
    search = request.args.get("search", "").strip()

    if sentiment in ("Positive", "Neutral", "Negative"):
        query = query.filter(
            Feedback.sentiment_label == sentiment
        )

    if search:
        query = query.filter(
            Feedback.text.ilike(f"%{search}%")
        )

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    if start_date:
        try:
            start = datetime.strptime(
                start_date, "%Y-%m-%d"
            )
            query = query.filter(
                Feedback.created_at >= start
            )
        except ValueError:
            pass

    if end_date:
        try:
            end = datetime.strptime(
                end_date, "%Y-%m-%d"
            ) + timedelta(days=1)

            query = query.filter(
                Feedback.created_at < end
            )
        except ValueError:
            pass

    return query


# =====================================================
# API FEEDBACK SUBMISSION
# =====================================================

@api_bp.route("/feedback", methods=["POST"])
def api_submit_feedback():
    """Submit anonymous feedback through the JSON API."""

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "error",
            "errors": ["A valid JSON object is required."]
        }), 400

    faculty_id = data.get("faculty_id")
    course_id = data.get("course_id")
    rating = data.get("rating")
    text = data.get("text", "")

    errors = []

    faculty = None
    course = None

    try:
        faculty_id = int(faculty_id)
        if faculty_id <= 0:
            raise ValueError()
        faculty = db.session.get(Faculty, faculty_id)
    except (ValueError, TypeError):
        faculty_id = None

    try:
        course_id = int(course_id)
        if course_id <= 0:
            raise ValueError()
        course = db.session.get(Course, course_id)
    except (ValueError, TypeError):
        course_id = None

    if not faculty:
        errors.append("Invalid or missing faculty_id.")

    if not course:
        errors.append("Invalid or missing course_id.")

    # Verify faculty-course teaching assignment
    if faculty is not None and course is not None:
        assignment = FacultyCourse.query.filter_by(
            faculty_id=faculty.id,
            course_id=course.id
        ).first()

        if assignment is None:
            errors.append(
                "The selected course is not assigned "
                "to this faculty member."
            )

    # Validate rating
    if rating is not None and rating != "":
        try:
            rating = int(rating)
            if not 1 <= rating <= 5:
                errors.append(
                    "Rating must be between 1 and 5."
                )
        except (ValueError, TypeError):
            errors.append(
                "Rating must be an integer."
            )
    else:
        rating = None

    # Validate feedback text
    if not isinstance(text, str):
        errors.append("Feedback text must be a string.")
        text = ""
    else:
        text = text.strip()

    if len(text) < 15:
        errors.append(
            "Feedback must contain at least 15 characters."
        )

    elif len(text) > 1000:
        errors.append(
            "Feedback must not exceed 1000 characters."
        )

    if errors:
        return jsonify({
            "status": "error",
            "errors": errors,
        }), 400

    # NLP processing
    pos_t = current_app.config["VADER_POS_THRESHOLD"]
    neg_t = current_app.config["VADER_NEG_THRESHOLD"]

    sentiment_res = analyze_sentiment(
        text,
        pos_threshold=pos_t,
        neg_threshold=neg_t,
    )

    aspects_res = extract_aspect_sentiments(
        text,
        pos_threshold=pos_t,
        neg_threshold=neg_t,
    )

    keywords_res = extract_keywords(
        text,
        top_n=5,
    )

    # Save new submission as REAL
    feedback = Feedback(
        faculty_id=faculty.id,
        course_id=course.id,
        rating=rating,
        text=text,
        data_source="REAL",
        cleaned_text=sentiment_res["cleaned_text"],
        sentiment_label=sentiment_res["label"],
        compound_score=sentiment_res["compound"],
        pos_score=sentiment_res["pos"],
        neu_score=sentiment_res["neu"],
        neg_score=sentiment_res["neg"],
        aspects_json=json.dumps(aspects_res),
        keywords_json=json.dumps(keywords_res),
        created_at=datetime.now(timezone.utc),
    )

    db.session.add(feedback)
    db.session.commit()

    feedback_dict = feedback.to_dict()
    feedback_dict["data_source"] = feedback.data_source

    # Real-time notification
    sse_broadcaster.broadcast(
        feedback_dict,
        event_type="new_feedback",
    )

    return jsonify({
        "status": "success",
        "message": "Feedback submitted successfully.",
        "data": feedback_dict,
    }), 201


# =====================================================
# DASHBOARD STATISTICS API
# =====================================================

@api_bp.route("/stats", methods=["GET"])
def get_stats():
    """Return statistics for the selected feedback source."""

    query = apply_faculty_course_filters(
        filtered_feedback_query()
    )

    total = query.count()

    pos_count = query.filter(
        Feedback.sentiment_label == "Positive"
    ).count()

    neu_count = query.filter(
        Feedback.sentiment_label == "Neutral"
    ).count()

    neg_count = query.filter(
        Feedback.sentiment_label == "Negative"
    ).count()

    avg_compound = (
        query.with_entities(
            func.avg(Feedback.compound_score)
        ).scalar()
        or 0.0
    )

    avg_rating = (
        query.filter(
            Feedback.rating.isnot(None)
        ).with_entities(
            func.avg(Feedback.rating)
        ).scalar()
        or 0.0
    )

    def percentage(count):
        return (
            round(count / total * 100, 1)
            if total else 0.0
        )

    return jsonify({
        "data_source": get_data_source(),
        "total": total,
        "positive": pos_count,
        "neutral": neu_count,
        "negative": neg_count,
        "positive_pct": percentage(pos_count),
        "neutral_pct": percentage(neu_count),
        "negative_pct": percentage(neg_count),
        "avg_compound": round(float(avg_compound), 4),
        "avg_rating": round(float(avg_rating), 2),
    })


# =====================================================
# SENTIMENT TRENDS API
# =====================================================

@api_bp.route("/trends", methods=["GET"])
def get_trends():
    """Return daily or weekly sentiment trends."""

    interval = request.args.get(
        "interval", "daily"
    )

    if interval not in ("daily", "weekly"):
        interval = "daily"

    days = request.args.get(
        "days", 90, type=int
    )

    days = max(1, min(days or 90, 3650))

    cutoff_date = (
        datetime.now(timezone.utc)
        - timedelta(days=days)
    )

    feedbacks = (
        filtered_feedback_query()
        .filter(
            Feedback.created_at >= cutoff_date
        )
        .order_by(
            Feedback.created_at.asc()
        )
        .all()
    )

    date_buckets: Dict[str, Dict[str, int]] = {}

    for fb in feedbacks:

        if interval == "weekly":
            bucket_date = (
                fb.created_at
                - timedelta(
                    days=fb.created_at.weekday()
                )
            )
        else:
            bucket_date = fb.created_at

        bucket_key = bucket_date.strftime(
            "%Y-%m-%d"
        )

        if bucket_key not in date_buckets:
            date_buckets[bucket_key] = {
                "Positive": 0,
                "Neutral": 0,
                "Negative": 0,
                "Total": 0,
            }

        sentiment = fb.sentiment_label

        if sentiment in (
            "Positive", "Neutral", "Negative"
        ):
            date_buckets[bucket_key][sentiment] += 1

        date_buckets[bucket_key]["Total"] += 1

    labels = sorted(date_buckets.keys())

    return jsonify({
        "data_source": get_data_source(),
        "interval": interval,
        "labels": labels,
        "positive": [
            date_buckets[d]["Positive"]
            for d in labels
        ],
        "neutral": [
            date_buckets[d]["Neutral"]
            for d in labels
        ],
        "negative": [
            date_buckets[d]["Negative"]
            for d in labels
        ],
    })


# =====================================================
# FACULTY DETAILS API
# =====================================================

@api_bp.route("/faculty/<int:id>", methods=["GET"])
def get_faculty_details(id: int):
    """Return faculty analytics for the selected source."""

    faculty = Faculty.query.get_or_404(id)

    feedbacks = (
        filtered_feedback_query()
        .filter(Feedback.faculty_id == id)
        .order_by(Feedback.created_at.desc())
        .all()
    )

    total = len(feedbacks)

    pos = sum(
        1 for f in feedbacks
        if f.sentiment_label == "Positive"
    )

    neu = sum(
        1 for f in feedbacks
        if f.sentiment_label == "Neutral"
    )

    neg = sum(
        1 for f in feedbacks
        if f.sentiment_label == "Negative"
    )

    avg_compound = (
        sum(f.compound_score for f in feedbacks) / total
        if total else 0.0
    )

    rated = [
        f.rating for f in feedbacks
        if f.rating is not None
    ]

    avg_rating = (
        sum(rated) / len(rated)
        if rated else 0.0
    )

    aspect_scores: Dict[str, Dict[str, Any]] = {
        name: {
            "positive": 0,
            "neutral": 0,
            "negative": 0,
            "compound_sum": 0.0,
            "count": 0,
        }
        for name in ASPECTS_CONFIG
    }

    for f in feedbacks:
        for asp, data in f.aspects.items():

            if asp in aspect_scores and data.get("detected"):

                sentiment = data.get("sentiment")

                if sentiment in (
                    "Positive", "Neutral", "Negative"
                ):
                    aspect_scores[asp][sentiment.lower()] += 1

                aspect_scores[asp]["compound_sum"] += (
                    data.get("compound", 0.0)
                )

                aspect_scores[asp]["count"] += 1

    formatted_aspects = {}

    for asp, val in aspect_scores.items():

        cnt = val["count"]

        formatted_aspects[asp] = {
            "mentions": cnt,
            "positive": val["positive"],
            "neutral": val["neutral"],
            "negative": val["negative"],
            "avg_compound": (
                round(
                    val["compound_sum"] / cnt, 4
                )
                if cnt else 0.0
            ),
        }

    texts = [f.text for f in feedbacks]

    keywords_data = extract_corpus_keywords(
        texts, top_n=10
    )

    recent = [
        f.to_dict()
        for f in feedbacks[:5]
    ]

    def pct(count):
        return round(count / total * 100, 1) if total else 0.0

    return jsonify({
        "data_source": get_data_source(),
        "faculty": faculty.to_dict(),
        "total_feedback": total,
        "avg_compound": round(avg_compound, 4),
        "avg_rating": round(avg_rating, 2),
        "sentiment_counts": {
            "Positive": pos,
            "Neutral": neu,
            "Negative": neg,
            "positive_pct": pct(pos),
            "neutral_pct": pct(neu),
            "negative_pct": pct(neg),
        },
        "aspects": formatted_aspects,
        "top_keywords": keywords_data,
        "recent_feedback": recent,
    })


# =====================================================
# COURSE DETAILS API
# =====================================================

@api_bp.route("/course/<int:id>", methods=["GET"])
def get_course_details(id: int):
    """Return course analytics for the selected source."""

    course = Course.query.get_or_404(id)

    feedbacks = (
        filtered_feedback_query()
        .filter(Feedback.course_id == id)
        .order_by(Feedback.created_at.desc())
        .all()
    )

    total = len(feedbacks)

    pos = sum(
        1 for f in feedbacks
        if f.sentiment_label == "Positive"
    )

    neu = sum(
        1 for f in feedbacks
        if f.sentiment_label == "Neutral"
    )

    neg = sum(
        1 for f in feedbacks
        if f.sentiment_label == "Negative"
    )

    avg_compound = (
        sum(f.compound_score for f in feedbacks) / total
        if total else 0.0
    )

    rated = [
        f.rating for f in feedbacks
        if f.rating is not None
    ]

    avg_rating = (
        sum(rated) / len(rated)
        if rated else 0.0
    )

    aspect_scores: Dict[str, Dict[str, Any]] = {
        name: {
            "positive": 0,
            "neutral": 0,
            "negative": 0,
            "compound_sum": 0.0,
            "count": 0,
        }
        for name in ASPECTS_CONFIG
    }

    for f in feedbacks:
        for asp, data in f.aspects.items():

            if asp in aspect_scores and data.get("detected"):

                sentiment = data.get("sentiment")

                if sentiment in (
                    "Positive", "Neutral", "Negative"
                ):
                    aspect_scores[asp][sentiment.lower()] += 1

                aspect_scores[asp]["compound_sum"] += (
                    data.get("compound", 0.0)
                )

                aspect_scores[asp]["count"] += 1

    formatted_aspects = {}

    for asp, val in aspect_scores.items():

        cnt = val["count"]

        formatted_aspects[asp] = {
            "mentions": cnt,
            "positive": val["positive"],
            "neutral": val["neutral"],
            "negative": val["negative"],
            "avg_compound": (
                round(val["compound_sum"] / cnt, 4)
                if cnt else 0.0
            ),
        }

    texts = [f.text for f in feedbacks]

    keywords_data = extract_corpus_keywords(
        texts, top_n=10
    )

    recent = [
        f.to_dict()
        for f in feedbacks[:5]
    ]

    def pct(count):
        return round(count / total * 100, 1) if total else 0.0

    return jsonify({
        "data_source": get_data_source(),
        "course": course.to_dict(),
        "total_feedback": total,
        "avg_compound": round(avg_compound, 4),
        "avg_rating": round(avg_rating, 2),
        "sentiment_counts": {
            "Positive": pos,
            "Neutral": neu,
            "Negative": neg,
            "positive_pct": pct(pos),
            "neutral_pct": pct(neu),
            "negative_pct": pct(neg),
        },
        "aspects": formatted_aspects,
        "top_keywords": keywords_data,
        "recent_feedback": recent,
    })


# =====================================================
# KEYWORDS API
# =====================================================

@api_bp.route("/keywords", methods=["GET"])
def get_keywords():
    """Return keywords from the selected feedback source."""

    top_n = request.args.get(
        "top_n", 15, type=int
    )

    top_n = max(1, min(top_n or 15, 100))

    query = apply_faculty_course_filters(
        filtered_feedback_query()
    )

    feedbacks = query.all()

    texts = [
        f.text for f in feedbacks
    ]

    corpus_keywords = extract_corpus_keywords(
        texts,
        top_n=top_n,
    )

    return jsonify(corpus_keywords)


# =====================================================
# ASPECT ANALYSIS API
# =====================================================

@api_bp.route("/aspects", methods=["GET"])
def get_aspects():
    """Return aspect-based sentiment statistics."""

    query = apply_faculty_course_filters(
        filtered_feedback_query()
    )

    feedbacks = query.all()

    aspects_summary: Dict[str, Dict[str, Any]] = {
        name: {
            "positive": 0,
            "neutral": 0,
            "negative": 0,
            "total": 0,
            "compound_sum": 0.0,
        }
        for name in ASPECTS_CONFIG
    }

    for fb in feedbacks:

        for aspect_name, data in fb.aspects.items():

            if (
                aspect_name in aspects_summary
                and data.get("detected")
            ):

                item = aspects_summary[aspect_name]
                item["total"] += 1

                sentiment = data.get(
                    "sentiment", "Neutral"
                )

                if sentiment == "Positive":
                    item["positive"] += 1

                elif sentiment == "Negative":
                    item["negative"] += 1

                else:
                    item["neutral"] += 1

                item["compound_sum"] += data.get(
                    "compound", 0.0
                )

    categories = list(
        ASPECTS_CONFIG.keys()
    )

    pos_data = [
        aspects_summary[c]["positive"]
        for c in categories
    ]

    neu_data = [
        aspects_summary[c]["neutral"]
        for c in categories
    ]

    neg_data = [
        aspects_summary[c]["negative"]
        for c in categories
    ]

    avg_compounds = []

    for category in categories:

        item = aspects_summary[category]

        if item["total"] > 0:
            average = round(
                item["compound_sum"] / item["total"],
                4,
            )
        else:
            average = 0.0

        avg_compounds.append(average)

    return jsonify({
        "data_source": get_data_source(),
        "categories": categories,
        "positive": pos_data,
        "neutral": neu_data,
        "negative": neg_data,
        "avg_compound": avg_compounds,
        "detailed": aspects_summary,
    })


# =====================================================
# FEEDBACK LIST API
# =====================================================

@api_bp.route("/feedback", methods=["GET"])
def get_feedback_list():
    """Return paginated feedback records."""

    search_query = apply_list_filters(
        filtered_feedback_query()
    )

    page = request.args.get(
        "page", 1, type=int
    )

    page = max(1, page or 1)

    limit = request.args.get(
        "limit", 20, type=int
    )

    limit = min(100, max(5, limit or 20))

    total = search_query.count()

    total_pages = (
        (total + limit - 1) // limit
        if total else 1
    )

    feedbacks = (
        search_query
        .order_by(
            Feedback.created_at.desc(),
            Feedback.id.desc()
        )
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    items = []

    for feedback in feedbacks:
        item = feedback.to_dict()
        item["data_source"] = feedback.data_source
        items.append(item)

    return jsonify({
        "data_source": get_data_source(),
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "items": items,
    })


# =====================================================
# CSV EXPORT API
# =====================================================

@api_bp.route("/export.csv", methods=["GET"])
def export_csv():
    """Export feedback filtered by selected data source."""

    query = apply_list_filters(
        filtered_feedback_query()
    )

    records = (
        query
        .order_by(
            Feedback.created_at.desc(),
            Feedback.id.desc()
        )
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "ID",
        "Date",
        "Faculty",
        "Course Code",
        "Course Name",
        "Rating",
        "Sentiment",
        "Compound Score",
        "Feedback Text",
        "Keywords",
        "Data Source",
    ])

    for fb in records:

        writer.writerow([
            fb.id,
            fb.created_at.strftime(
                "%Y-%m-%d %H:%M:%S"
            ) if fb.created_at else "",
            fb.faculty.name if fb.faculty else "",
            fb.course.code if fb.course else "",
            fb.course.name if fb.course else "",
            fb.rating if fb.rating is not None else "N/A",
            fb.sentiment_label,
            round(fb.compound_score, 4),
            fb.text,
            ", ".join(fb.keywords),
            fb.data_source,
        ])

    output.seek(0)

    source = get_data_source().lower()

    filename = (
        f"feedback_{source}_"
        f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.csv"
    )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
                f"attachment; filename={filename}"
        },
    )


# =====================================================
# REAL-TIME SSE STREAM
# =====================================================

@api_bp.route("/stream", methods=["GET"])
def stream():
    """Broadcast new feedback events to connected clients."""

    @stream_with_context
    def event_stream():

        client_queue = sse_broadcaster.subscribe()

        try:
            yield (
                "event: connected\n"
                f"data: {json.dumps({'status': 'connected', 'timestamp': time.time()})}\n\n"
            )

            while True:

                try:
                    msg = client_queue.get(timeout=25)

                    event_type = msg.get(
                        "event", "feedback"
                    )

                    payload = msg.get(
                        "data", {}
                    )

                    yield (
                        f"event: {event_type}\n"
                        f"data: {json.dumps(payload)}\n\n"
                    )

                except queue.Empty:
                    yield ": ping\n\n"

        except GeneratorExit:
            pass

        finally:
            sse_broadcaster.unsubscribe(client_queue)

    return Response(
        event_stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
