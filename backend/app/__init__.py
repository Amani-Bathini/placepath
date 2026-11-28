import os
from pathlib import Path
from flask import Flask, jsonify, render_template
from app.config import config_by_name
from app.extensions import db, csrf


def create_app(config_name=None):
    """Flask Application Factory."""
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    repo_root = Path(__file__).resolve().parents[2]
    frontend_dir = repo_root / "frontend"

    app = Flask(
        __name__,
        template_folder=str(frontend_dir / "templates"),
        static_folder=str(frontend_dir / "static"),
        static_url_path="/static",
    )
    app.config.from_object(config_by_name.get(config_name, config_by_name["default"]))

    # Ensure uploads directory exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    csrf.init_app(app)

    # Register Blueprints
    from app.blueprints.auth import auth_bp
    from app.blueprints.student import student_bp
    from app.blueprints.admin import admin_bp
    from app.blueprints.skills import skills_bp
    from app.blueprints.opportunities import opportunities_bp
    from app.blueprints.quiz import quiz_bp
    from app.blueprints.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(skills_bp)
    app.register_blueprint(opportunities_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(api_bp)

    # Global Error Handlers (Unified JSON response format)
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({
            "success": False,
            "error": "Bad Request",
            "message": str(error.description if hasattr(error, "description") else error),
        }), 400

    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({
            "success": False,
            "error": "Unauthorized",
            "message": "Authentication required to access this resource",
        }), 401

    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({
            "success": False,
            "error": "Forbidden",
            "message": "You do not have permission to perform this action",
        }), 403

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({
            "success": False,
            "error": "Not Found",
            "message": "The requested resource was not found",
        }), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({
            "success": False,
            "error": "Method Not Allowed",
            "message": "The HTTP method is not allowed for this endpoint",
        }), 405

    @app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({
            "success": False,
            "error": "Internal Server Error",
            "message": "An unexpected error occurred on the server",
        }), 500

    # CSRF Error Handler
    from flask_wtf.csrf import CSRFError
    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        return jsonify({
            "success": False,
            "error": "CSRF Error",
            "message": e.description,
        }), 400

    # System Health Check endpoint
    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "success": True,
            "status": "healthy",
            "service": "PlacePath Backend API",
            "version": "1.0.0",
        }), 200

    # Frontend Page Routes (Combined Dev Server)
    @app.route("/", methods=["GET"])
    def landing_page():
        return render_template("landing.html")

    @app.route("/login", methods=["GET"])
    def login_page():
        return render_template("auth/login.html")

    @app.route("/register", methods=["GET"])
    def register_page():
        return render_template("auth/register.html")

    @app.route("/base", methods=["GET"])
    def base_shell_page():
        return render_template("base.html")

    @app.route("/student/dashboard", methods=["GET"])
    def student_dashboard_page():
        return render_template("student/dashboard.html")

    @app.route("/student/profile", methods=["GET"])
    def student_profile_page():
        return render_template("student/profile.html")

    return app
