"""Authentication blueprint for administrative access.
Secures the analytics dashboard while keeping the student feedback submission form public.
"""

from __future__ import annotations

import functools
from datetime import datetime, timezone
from typing import Any, Callable
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from app.models import Admin

auth_bp = Blueprint("auth", __name__)


def login_required(view: Callable) -> Callable:
    """Decorator to restrict access to authenticated administrators."""
    @functools.wraps(view)
    def wrapped_view(**kwargs: Any):
        if not session.get("admin_logged_in"):
            flash("Please sign in to access the analytics dashboard.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(**kwargs)

    return wrapped_view


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Admin login page and authentication handler."""
    if session.get("admin_logged_in"):
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        # Check credentials in DB or fallback to environment variables
        admin_user = Admin.query.filter_by(username=username).first()
        valid = False

        if admin_user and admin_user.check_password(password):
            valid = True
        elif (
            username == current_app.config["ADMIN_USERNAME"]
            and password == current_app.config["ADMIN_PASSWORD"]
        ):
            valid = True

        if valid:
            session.clear()
            session["admin_logged_in"] = True
            session["admin_username"] = username
            session["login_time"] = datetime.now(timezone.utc).isoformat()
            flash(f"Welcome back, {username}!", "success")

            next_url = request.args.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect(url_for("dashboard.dashboard"))

        flash("Invalid username or password. Please try again.", "danger")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    """Clear admin session and redirect to landing page."""
    session.clear()
    flash("You have been signed out successfully.", "info")
    return redirect(url_for("feedback.index"))
