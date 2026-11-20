"""Application factory module.
Configures Flask, SQLAlchemy, blueprints, Jinja filters, and error handlers.
"""

from __future__ import annotations

import logging
from typing import Optional, Type
from flask import Flask, render_template
from app.config import Config
from app.models import db
from app.nlp.preprocess import ensure_nltk_resources

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s in %(module)s: %(message)s",
)


def create_app(config_class: Type[Config] = Config) -> Flask:
    """Initialize and configure Flask application instance."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)

    # Pre-warm NLTK resources
    ensure_nltk_resources()

    # Register blueprints
    from app.routes.feedback import feedback_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.api import api_bp
    from app.routes.auth import auth_bp
    from app.routes.admin_management import admin_management_bp

    app.register_blueprint(feedback_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_management_bp)

    # Register Jinja custom filters
    @app.template_filter("badge_color")
    def badge_color_filter(sentiment: Optional[str]) -> str:
        s = (sentiment or "").lower()
        if s == "positive":
            return "badge-positive"
        if s == "negative":
            return "badge-negative"
        return "badge-neutral"

    @app.template_filter("format_dt")
    def format_dt_filter(dt_val) -> str:
        if not dt_val:
            return ""
        if isinstance(dt_val, str):
            return dt_val
        return dt_val.strftime("%b %d, %Y %I:%M %p")

    # Error handling
    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return render_template(
            "404.html",
            error_code=500,
            error_title="Internal Server Error",
            error_message="An unexpected error occurred. Please try again later.",
        ), 500

    
    # Create missing database tables
    with app.app_context():
        from app.models import FacultyCourse
        db.create_all()

    return app
