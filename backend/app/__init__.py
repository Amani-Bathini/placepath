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
    """Flask Application Factory with integrated Frontend templates & static assets."""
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

    # Register Blueprints
    from app.blueprints.auth import auth_bp
    from app.blueprints.student import student_bp
    from app.blueprints.admin import admin_bp
    from app.blueprints.skills import skills_bp
    from app.blueprints.opportunities import opportunities_bp
    from app.blueprints.quiz import quiz_bp
    from app.blueprints.api import api_bp

    # Register Blueprints under both /api and /api/v1
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(auth_bp, url_prefix="/api/v1/auth", name="auth_v1")
    app.register_blueprint(student_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(skills_bp)
    app.register_blueprint(opportunities_bp)
    app.register_blueprint(quiz_bp)
    app.register_blueprint(api_bp)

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

    @app.route("/base", methods=["GET"])
    @app.route("/app", methods=["GET"])
    def app_shell():
        return render_template("base.html")

    @app.route("/student/dashboard", methods=["GET"])
    def student_dashboard_page():
        return render_template("student/dashboard.html")

    @app.route("/student/profile", methods=["GET"])
    def student_profile_page():
        return render_template("student/profile.html")

    @app.route("/student/resume", methods=["GET"])
    def student_resume_page():
        return render_template("student/resume.html")

    @app.route("/student/opportunities", methods=["GET"])
    def student_opportunities_page():
        return render_template("student/opportunities.html")

    @app.route("/student/opportunity", methods=["GET"])
    def student_opportunity_detail_page():
        return render_template("student/opportunity_detail.html")

    @app.route("/student/applications", methods=["GET"])
    def student_applications_page():
        return render_template("student/applications.html")

    @app.route("/student/skill-gap", methods=["GET"])
    def student_skill_gap_page():
        return render_template("student/skill_gap.html")

    @app.route("/student/what-if", methods=["GET"])
    def student_what_if_page():
        return render_template("student/what_if.html")

    @app.route("/student/roles", methods=["GET"])
    def student_roles_page():
        return render_template("student/role_comparison.html")

    @app.route("/student/roadmap", methods=["GET"])
    def student_roadmap_page():
        return render_template("student/roadmap.html")

    @app.route("/student/study-plan", methods=["GET"])
    def student_study_plan_page():
        return render_template("student/study_plan.html")

    @app.route("/student/quizzes", methods=["GET"])
    def student_quizzes_page():
        return render_template("student/quizzes.html")

    @app.route("/student/gamification", methods=["GET"])
    def student_gamification_page():
        return render_template("student/gamification.html")

    @app.route("/student/notifications", methods=["GET"])
    def student_notifications_page():
        return render_template("student/notifications.html")

    @app.route("/student/readiness-card", methods=["GET"])
    def student_readiness_card_page():
        return render_template("student/readiness_card.html")

    @app.route("/admin/dashboard", methods=["GET"])
    def admin_dashboard_page():
        return render_template("admin/dashboard.html")

    @app.route("/admin/opportunities", methods=["GET"])
    def admin_opportunities_page():
        return render_template("admin/opportunities.html")

    @app.route("/admin/roles", methods=["GET"])
    def admin_roles_page():
        return render_template("admin/roles.html")

    @app.route("/admin/skills", methods=["GET"])
    def admin_skills_page():
        return render_template("admin/skills.html")

    @app.route("/admin/resources", methods=["GET"])
    def admin_resources_page():
        return render_template("admin/resources.html")

    @app.route("/admin/quizzes", methods=["GET"])
    def admin_quizzes_page():
        return render_template("admin/quizzes.html")

    @app.route("/admin/students", methods=["GET"])
    def admin_students_page():
        return render_template("admin/students.html")

    @app.route("/admin/applicants", methods=["GET"])
    def admin_applicants_page():
        return render_template("admin/applicants.html")

    @app.route("/admin/heatmap", methods=["GET"])
    def admin_heatmap_page():
        return render_template("admin/heatmap.html")

    @app.route("/admin/analytics", methods=["GET"])
    def admin_analytics_page():
        return render_template("admin/analytics.html")

    # CSRF Token API Endpoint (expected by frontend/static/js/api.js)
    @app.route("/api/auth/csrf", methods=["GET"])
    @app.route("/api/v1/auth/csrf", methods=["GET"])
    def get_csrf_token():
        return jsonify({
            "success": True,
            "data": {
                "csrf_token": generate_csrf()
            },
            "message": "CSRF token generated"
        }), 200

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
