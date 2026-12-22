"""Production entrypoint for WSGI servers (waitress on hosts such as Render).

Start locally with:
    python -m waitress --listen=127.0.0.1:8000 wsgi:app
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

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

    # Seed demo data only when the database is empty (e.g. a fresh deployment)
    if Feedback.query.count() == 0:
        from scripts.seed_db import seed_database

        seed_database()
