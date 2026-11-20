"""Public student feedback routes.
Includes landing hero page and anonymous feedback submission form.
Enforces validation (15-1000 characters, rating bounds, valid faculty/course IDs),
CSRF protection, and session-based rate limiting.
Never collects or persists student identity or IP addresses.
"""

from __future__ import annotations

import json
import secrets
import time
from datetime import datetime, timezone
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from app.models import Course, Faculty, Feedback, FacultyCourse, db
from app.nlp.aspects import extract_aspect_sentiments
from app.nlp.keywords import extract_keywords
from app.nlp.sentiment import analyze_sentiment
from app.routes.sse import sse_broadcaster

feedback_bp = Blueprint("feedback", __name__)


def generate_csrf_token() -> str:
    """Generate or retrieve CSRF token in session."""
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(24)
    return session["_csrf_token"]


def validate_csrf() -> bool:
    """Verify request CSRF token matches session token."""
    token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    expected = session.get("_csrf_token")
    return bool(token and expected and secrets.compare_digest(token, expected))


@feedback_bp.context_processor
def inject_csrf_token():
    return {"csrf_token": generate_csrf_token}


@feedback_bp.route("/")
def index():
    """Landing page featuring value proposition, quick stats preview, and direct CTAs."""
    total_feedbacks = Feedback.query.count()
    pos_feedbacks = Feedback.query.filter_by(sentiment_label="Positive").count()
    total_faculty = Faculty.query.count()
    total_courses = Course.query.count()

    positive_rate = round((pos_feedbacks / total_feedbacks * 100), 1) if total_feedbacks else 0.0

    return render_template(
        "index.html",
        total_feedbacks=total_feedbacks,
        positive_rate=positive_rate,
        total_faculty=total_faculty,
        total_courses=total_courses,
    )



@feedback_bp.route("/submit", methods=["GET", "POST"])
def submit_feedback():
    """Anonymous feedback submission with faculty-course validation."""

    faculty_list = Faculty.query.order_by(Faculty.name).all()
    courses_list = Course.query.order_by(Course.code).all()

    # 1. Build faculty-course mapping
    assignments = FacultyCourse.query.all()

    faculty_course_map = {}

    for assignment in assignments:
        faculty_id = assignment.faculty_id
        course_id = assignment.course_id

        if faculty_id not in faculty_course_map:
            faculty_course_map[faculty_id] = []

        faculty_course_map[faculty_id].append(course_id)

    if request.method == "POST":

        # 2. CSRF Verification
        if not validate_csrf():
            flash(
                "Security validation failed (invalid CSRF token). Please try again.",
                "danger"
            )
            return redirect(url_for("feedback.submit_feedback"))

        # 3. Rate Limiting Check
        last_submission = session.get("last_submission_time", 0)
        cooldown = current_app.config.get("RATELIMIT_SECONDS", 2)

        elapsed = time.time() - last_submission

        if elapsed < cooldown:
            flash(
                f"Please wait {int(cooldown - elapsed) + 1} more second(s) before submitting again.",
                "warning"
            )
            return redirect(url_for("feedback.submit_feedback"))

        # 4. Extract Form Data
        faculty_id_raw = request.form.get("faculty_id")
        course_id_raw = request.form.get("course_id")
        rating_raw = request.form.get("rating")
        text = request.form.get("text", "").strip()

        # 5. Server-Side Validation
        errors = []

        faculty = None
        course = None

        # Validate faculty
        if not faculty_id_raw or not faculty_id_raw.isdigit():
            errors.append("Please select a valid faculty member.")
        else:
            faculty = db.session.get(Faculty, int(faculty_id_raw))

            if not faculty:
                errors.append("Selected faculty does not exist.")

        # Validate course
        if not course_id_raw or not course_id_raw.isdigit():
            errors.append("Please select a valid course.")
        else:
            course = db.session.get(Course, int(course_id_raw))

            if not course:
                errors.append("Selected course does not exist.")

        # 6. Validate Faculty-Course Assignment
        if faculty is not None and course is not None:

            valid_assignment = FacultyCourse.query.filter_by(
                faculty_id=faculty.id,
                course_id=course.id
            ).first()

            if valid_assignment is None:
                errors.append(
                    "This course is not assigned to the selected faculty member. "
                    "Please choose a valid faculty-course combination."
                )

        # 7. Validate Rating
        rating = None

        if rating_raw:
            try:
                rating = int(rating_raw)

                if rating < 1 or rating > 5:
                    errors.append(
                        "Star rating must be between 1 and 5."
                    )

            except ValueError:
                errors.append("Invalid rating format.")

        # 8. Validate Feedback Text
        if len(text) < 15:
            errors.append(
                "Feedback must contain at least 15 characters."
            )

        elif len(text) > 1000:
            errors.append(
                "Feedback must not exceed 1000 characters."
            )

        # 9. Display Validation Errors
        if errors:
            for err in errors:
                flash(err, "danger")

            return render_template(
                "submit.html",
                faculty_list=faculty_list,
                courses_list=courses_list,
                faculty_course_map=faculty_course_map,
                form_data=request.form,
            )

        # 10. Run NLP Pipeline
        pos_t = current_app.config["VADER_POS_THRESHOLD"]
        neg_t = current_app.config["VADER_NEG_THRESHOLD"]

        sentiment_res = analyze_sentiment(
            text,
            pos_threshold=pos_t,
            neg_threshold=neg_t
        )

        aspects_res = extract_aspect_sentiments(
            text,
            pos_threshold=pos_t,
            neg_threshold=neg_t
        )

        keywords_res = extract_keywords(
            text,
            top_n=5
        )

        # 11. Save Feedback to Database
        # No student name, email, ID, or IP is stored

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

        # 12. Update Rate Limit Tracker
        session["last_submission_time"] = time.time()

        # 13. Broadcast New Feedback to Dashboard
        broadcast_data = feedback.to_dict()

        sse_broadcaster.broadcast(
            broadcast_data,
            event_type="new_feedback"
        )

        # 14. Display NLP Analysis Results
        return render_template(
            "submit.html",
            submission_success=True,
            sentiment=sentiment_res,
            aspects=aspects_res,
            keywords=keywords_res,
            rating=rating,
            feedback_id=feedback.id,
            faculty_name=faculty.name,
            course_code=course.code,
            course_name=course.name,
        )

    # 15. Display Feedback Form (GET)
    return render_template(
        "submit.html",
        faculty_list=faculty_list,
        courses_list=courses_list,
        faculty_course_map=faculty_course_map,
    )
