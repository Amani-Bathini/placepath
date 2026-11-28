import os
from pathlib import Path
from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import generate_csrf
from app.config import config_by_name
from app.extensions import db, csrf

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_TEMPLATES = PROJECT_ROOT / "frontend" / "templates"
FRONTEND_STATIC = PROJECT_ROOT / "frontend" / "static"


def create_app(config_name=None):
    """Flask Application Factory with full blueprint registrations and dual /api & /api/v1 routing."""
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(
        __name__,
        template_folder=str(FRONTEND_TEMPLATES) if FRONTEND_TEMPLATES.exists() else "templates",
        static_folder=str(FRONTEND_STATIC) if FRONTEND_STATIC.exists() else "static",
        static_url_path="/static",
    )
    app.config.from_object(config_by_name.get(config_name, config_by_name["default"]))

    # Ensure uploads directory exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    csrf.init_app(app)

    # Inject csrf_token into Jinja templates
    @app.context_processor
    def inject_csrf_token():
        return dict(csrf_token=generate_csrf)

    # Import Blueprints
    from app.blueprints.auth import auth_bp
    from app.blueprints.student import student_bp
    from app.blueprints.opportunities import opportunities_bp
    from app.blueprints.applications import applications_bp
    from app.blueprints.analysis import analysis_bp
    from app.blueprints.roadmap import roadmap_bp
    from app.blueprints.quiz import quiz_bp
    from app.blueprints.resume import resume_bp
    from app.blueprints.study_plan import study_plan_bp
    from app.blueprints.admin import admin_bp
    from app.blueprints.notifications import notifications_bp
    from app.blueprints.skills import skills_bp

    # Helper to register blueprint under both /api and /api/v1 prefixes
    def register_dual_blueprint(blueprint, prefix):
        app.register_blueprint(blueprint, url_prefix=f"/api{prefix}")
        clean_name = blueprint.name.replace("_bp", "")
        app.register_blueprint(blueprint, url_prefix=f"/api/v1{prefix}", name=f"{clean_name}_v1")

    register_dual_blueprint(auth_bp, "/auth")
    register_dual_blueprint(student_bp, "/student")
    register_dual_blueprint(opportunities_bp, "/opportunities")
    register_dual_blueprint(applications_bp, "/applications")
    register_dual_blueprint(analysis_bp, "/analysis")
    register_dual_blueprint(roadmap_bp, "/roadmap")
    register_dual_blueprint(quiz_bp, "/quizzes")
    register_dual_blueprint(resume_bp, "/resume")
    register_dual_blueprint(study_plan_bp, "/study-plan")
    register_dual_blueprint(admin_bp, "/admin")
    register_dual_blueprint(notifications_bp, "/notifications")
    register_dual_blueprint(skills_bp, "/skills")

    # Frontend Page Rendering Routes
    @app.route("/", methods=["GET"])
    def landing_page():
        return render_template("landing.html")

    @app.route("/login", methods=["GET"])
    def login_page():
        return render_template("auth/login.html")

    @app.route("/register", methods=["GET"])
    def register_page():
        return render_template("auth/register.html")

    @app.route("/student/dashboard", methods=["GET"])
    def student_dashboard_page():
        template_path = FRONTEND_TEMPLATES / "student" / "dashboard.html"
        if template_path.exists():
            return render_template("student/dashboard.html")
        return render_template("base.html")

    @app.route("/student/profile", methods=["GET"])
    def student_profile_page():
        template_path = FRONTEND_TEMPLATES / "student" / "profile.html"
        if template_path.exists():
            return render_template("student/profile.html")
        return render_template("base.html")

    @app.route("/student/<path:subpath>", methods=["GET"])
    @app.route("/admin/<path:subpath>", methods=["GET"])
    @app.route("/app", methods=["GET"])
    def app_shell(subpath=None):
        return render_template("base.html")

    # System Health Check endpoint
    @app.route("/api/health", methods=["GET"])
    @app.route("/api/v1/health", methods=["GET"])
    def health_check():
        return jsonify({
            "success": True,
            "status": "healthy",
            "service": "PlacePath Backend API",
            "version": "1.0.0",
        }), 200

    # Global Error Handlers (Unified JSON response format for API, HTML for views)
    @app.errorhandler(400)
    def bad_request(error):
        if request.path.startswith("/api"):
            return jsonify({
                "success": False,
                "error": "Bad Request",
                "message": str(error.description if hasattr(error, "description") else error),
            }), 400
        return render_template("landing.html"), 400

    @app.errorhandler(401)
    def unauthorized(error):
        if request.path.startswith("/api"):
            return jsonify({
                "success": False,
                "error": "Unauthorized",
                "message": "Authentication required to access this resource",
            }), 401
        return render_template("auth/login.html"), 401

    @app.errorhandler(403)
    def forbidden(error):
        if request.path.startswith("/api"):
            return jsonify({
                "success": False,
                "error": "Forbidden",
                "message": "You do not have permission to perform this action",
            }), 403
        return render_template("auth/login.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api"):
            return jsonify({
                "success": False,
                "error": "Not Found",
                "message": "The requested resource was not found",
            }), 404
        return render_template("landing.html"), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        if request.path.startswith("/api"):
            return jsonify({
                "success": False,
                "error": "Method Not Allowed",
                "message": "The HTTP method is not allowed for this endpoint",
            }), 405
        return render_template("landing.html"), 405

    @app.errorhandler(500)
    def internal_server_error(error):
        if request.path.startswith("/api"):
            return jsonify({
                "success": False,
                "error": "Internal Server Error",
                "message": "An unexpected error occurred on the server",
            }), 500
        return render_template("landing.html"), 500

    from flask_wtf.csrf import CSRFError
    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        return jsonify({
            "success": False,
            "error": "CSRF Error",
            "message": e.description,
        }), 400

    return app
