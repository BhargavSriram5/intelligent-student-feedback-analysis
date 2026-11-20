"""Blueprint module packaging."""

from app.routes.feedback import feedback_bp
from app.routes.dashboard import dashboard_bp
from app.routes.api import api_bp
from app.routes.auth import auth_bp

__all__ = ["feedback_bp", "dashboard_bp", "api_bp", "auth_bp"]
