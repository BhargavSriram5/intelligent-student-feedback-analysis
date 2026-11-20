"""Application entrypoint for the Student Feedback Analysis System.
Run locally with:
    python run.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Ensure application package is discoverable
sys.path.insert(0, str(Path(__file__).resolve().parent))

from app import create_app
from app.models import db, Admin, Faculty, Course

app = create_app()

if __name__ == "__main__":
    with app.app_context():
        # Ensure database tables exist on start
        db.create_all()

        # Ensure default administrator exists
        admin_user = Admin.query.filter_by(username=app.config["ADMIN_USERNAME"]).first()
        if not admin_user:
            admin_user = Admin(username=app.config["ADMIN_USERNAME"])
            admin_user.set_password(app.config["ADMIN_PASSWORD"])
            db.session.add(admin_user)
            db.session.commit()
            print(f"[+] Initialized default administrator: {app.config['ADMIN_USERNAME']}")

    def get_free_port(preferred: int) -> int:
        import socket
        for p in range(preferred, preferred + 20):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                try:
                    s.bind(("127.0.0.1", p))
                    return p
                except OSError:
                    continue
        return preferred

    desired_port = int(os.getenv("PORT", 5000))
    port = get_free_port(desired_port)

    debug = os.getenv("FLASK_DEBUG", "0") in ("1", "true", "True")

    print(f"[*] Starting Intelligent Student Feedback Analysis Server on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=debug, threaded=True)
