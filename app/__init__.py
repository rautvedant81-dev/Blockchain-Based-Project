"""
PharmaGuard Blockchain Telemetry Application Package
"""
from pathlib import Path

def create_app():
    """Application factory for Flask app with explicit static and template paths."""
    from flask import Flask
    from app.config import FLASK_DEBUG
    from app.web.routes import web_bp

    base_dir = Path(__file__).resolve().parent
    static_folder = base_dir / "web" / "static"
    template_folder = base_dir / "web" / "templates"

    app = Flask(
        __name__,
        static_folder=str(static_folder),
        template_folder=str(template_folder),
        static_url_path="/static"
    )
    app.config["DEBUG"] = FLASK_DEBUG
    app.register_blueprint(web_bp)
    return app
