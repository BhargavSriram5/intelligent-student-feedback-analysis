"""Production entrypoint for WSGI servers and Vercel.

Local / Render:
    python -m waitress --listen=127.0.0.1:8000 wsgi:app

Vercel (Flask preset) loads the ``app`` callable from this file.
The project folder is read-only on Vercel, so the SQLite database must live
in /tmp. NLTK data is bundled in the repo (``nltk_data/``) so no download is
needed at cold start.
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

IS_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))

if IS_VERCEL:
    bundled_nltk = ROOT / "nltk_data"
    if bundled_nltk.is_dir():
        os.environ.setdefault("NLTK_DATA", str(bundled_nltk))

    # Copy a pre-seeded database to /tmp before the app opens any connection.
    if not os.getenv("DATABASE_URL"):
        target_db = Path("/tmp/feedback.db")
        try:
            if not target_db.exists():
                target_db.parent.mkdir(parents=True, exist_ok=True)
                for name in ("seed_feedback.db", "feedback.db"):
                    bundled = ROOT / "data" / name
                    if bundled.exists():
                        shutil.copyfile(bundled, target_db)
                        break
        except OSError:
            pass

from app import create_app
from app.models import db, Admin, Feedback

app = create_app()

with app.app_context():
    db.create_all()

    admin_user = Admin.query.filter_by(username=app.config["ADMIN_USERNAME"]).first()
    if not admin_user:
        admin_user = Admin(username=app.config["ADMIN_USERNAME"])
        admin_user.set_password(app.config["ADMIN_PASSWORD"])
        db.session.add(admin_user)
        db.session.commit()

    # Seed demo data only when the database is empty (e.g. a fresh deployment
    # without the bundled database). Skipped on Vercel, where the bundled
    # database is copied to /tmp above.
    if Feedback.query.count() == 0 and not IS_VERCEL:
        from scripts.seed_db import seed_database

        seed_database()
