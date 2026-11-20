"""Database seeding script.
Initializes tables, creates catalog (Faculty, Courses, Admin user),
and populates feedback entries from data/synthetic_feedback.csv.
Runs each feedback through the full NLP pipeline (sentiment, aspects, keywords),
and spreads creation timestamps across the past 90 days for realistic trend lines.
"""

from __future__ import annotations

import csv
import json
import os
import random
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from app import create_app
from app.models import db, Faculty, Course, Feedback, Admin
from app.nlp.preprocess import clean_text_for_vader
from app.nlp.sentiment import analyze_sentiment
from app.nlp.aspects import extract_aspect_sentiments
from app.nlp.keywords import extract_keywords
from app.config import Config, get_tuned_thresholds

CSV_FILE = BASE_DIR / "data" / "synthetic_feedback.csv"


def seed_database() -> None:
    app = create_app()

    with app.app_context():
        print("Ensuring database tables exist...")
        db.create_all()

        # 1. Seed or retrieve Admin user
        admin_user = Admin.query.filter_by(username=app.config["ADMIN_USERNAME"]).first()
        if not admin_user:
            admin_user = Admin(username=app.config["ADMIN_USERNAME"])
            admin_user.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(admin_user)
            db.session.commit()
            print(f"[+] Created admin user: '{app.config['ADMIN_USERNAME']}'")
        else:
            print(f"[*] Admin user '{app.config['ADMIN_USERNAME']}' already exists.")

        # 2. Check if feedback dataset is available
        if not CSV_FILE.exists():
            print(f"[-] CSV file not found at {CSV_FILE}.")
            print("    Please run `python scripts/generate_synthetic_data.py` first.")
            return

        # 3. Read dataset
        with open(CSV_FILE, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        print(f"[*] Processing {len(rows)} feedback records from CSV...")

        # 4. Cache or create Faculty & Courses in DB
        faculty_map = {}
        for f in Faculty.query.all():
            faculty_map[f.name] = f

        course_map = {}
        for c in Course.query.all():
            course_map[f"{c.code} - {c.name}"] = c

        # Distinct faculty and courses from dataset
        distinct_faculty = sorted(list({r["faculty"] for r in rows}))
        distinct_courses = sorted(list({r["course"] for r in rows}))

        for f_name in distinct_faculty:
            if f_name not in faculty_map:
                new_f = Faculty(name=f_name, department="Computer Science & Engineering")
                db.session.add(new_f)
                faculty_map[f_name] = new_f

        for c_full in distinct_courses:
            if c_full not in course_map:
                parts = c_full.split(" - ", 1)
                code = parts[0]
                name = parts[1] if len(parts) > 1 else parts[0]
                new_c = Course(code=code, name=name, department="Computer Science & Engineering")
                db.session.add(new_c)
                course_map[c_full] = new_c

        db.session.commit()

        # 5. Clear existing feedback for clean re-seed
        Feedback.query.delete()
        db.session.commit()
        print("[*] Cleared prior feedback entries for fresh seed.")

        # 6. Retrieve tuned thresholds
        pos_thresh, neg_thresh = get_tuned_thresholds()
        print(f"[*] Using VADER thresholds: Positive >= {pos_thresh}, Negative <= {neg_thresh}")

        now = datetime.now(timezone.utc)
        feedback_objects = []

        # Process each feedback item through the NLP pipeline
        for idx, row in enumerate(rows):
            text = row["text"].strip()
            faculty_obj = faculty_map[row["faculty"]]
            course_obj = course_map[row["course"]]
            rating = int(row["rating"]) if row.get("rating") else None

            # Sentiment analysis
            sentiment_res = analyze_sentiment(
                text, pos_threshold=pos_thresh, neg_threshold=neg_thresh
            )

            # Aspect analysis (sentence-level)
            aspect_res = extract_aspect_sentiments(
                text, pos_threshold=pos_thresh, neg_threshold=neg_thresh
            )

            # Keyword extraction
            keywords_res = extract_keywords(text, top_n=5)

            # Spread timestamps realistically over the past 90 days
            # Random uniform spread with daily clustering
            days_ago = random.uniform(0, 90)
            seconds_in_day = random.randint(0, 86400)
            created_at = now - timedelta(days=days_ago) + timedelta(seconds=seconds_in_day)
            if created_at > now:
                created_at = now

            fb = Feedback(
                faculty_id=faculty_obj.id,
                course_id=course_obj.id,
                rating=rating,
                text=text,
                cleaned_text=sentiment_res["cleaned_text"],
                sentiment_label=sentiment_res["label"],
                compound_score=sentiment_res["compound"],
                pos_score=sentiment_res["pos"],
                neu_score=sentiment_res["neu"],
                neg_score=sentiment_res["neg"],
                aspects_json=json.dumps(aspect_res),
                keywords_json=json.dumps(keywords_res),
                created_at=created_at,
            )
            feedback_objects.append(fb)

            # Batch insert every 500 records
            if len(feedback_objects) >= 500:
                db.session.bulk_save_objects(feedback_objects)
                db.session.commit()
                feedback_objects.clear()
                print(f"    Inserted {idx + 1}/{len(rows)} records...")

        if feedback_objects:
            db.session.bulk_save_objects(feedback_objects)
            db.session.commit()

        total_count = Feedback.query.count()
        print(f"[+] Seeding complete! Total feedback records in database: {total_count}")


if __name__ == "__main__":
    seed_database()
