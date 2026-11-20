
"""Authentication blueprint for administrative access."""

from __future__ import annotations

import functools
from datetime import datetime, timezone
from typing import Any, Callable

from flask import (
    Blueprint,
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
    """Restrict access to authenticated administrators."""

    @functools.wraps(view)
    def wrapped_view(**kwargs: Any):
        if not session.get("admin_logged_in"):
            flash(
                "Please sign in to access the analytics dashboard.",
                "warning",
            )
            return redirect(
                url_for("auth.login", next=request.path)
            )

        return view(**kwargs)

    return wrapped_view


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate admins using the database."""

    if session.get("admin_logged_in"):
        return redirect(url_for("dashboard.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin_user = Admin.query.filter_by(
            username=username
        ).first()

        # Authenticate only against the stored password hash.
        valid = (
            admin_user is not None
            and admin_user.check_password(password)
        )

        if valid:
            session.clear()
            session["admin_logged_in"] = True
            session["admin_username"] = username
            session["login_time"] = (
                datetime.now(timezone.utc).isoformat()
            )

            flash(
                f"Welcome back, {username}!",
                "success",
            )

            next_url = request.args.get("next")

            if (
                next_url
                and next_url.startswith("/")
                and not next_url.startswith("//")
                and not next_url.startswith("/\\")
            ):
                return redirect(next_url)

            return redirect(url_for("dashboard.dashboard"))

        flash(
            "Invalid username or password. Please try again.",
            "danger",
        )

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    """Clear admin session and log out."""

    session.clear()

    flash(
        "You have been signed out successfully.",
        "info",
    )

    return redirect(url_for("feedback.index"))
