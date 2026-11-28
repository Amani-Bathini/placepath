import re
from functools import wraps
from flask import session, request, jsonify, redirect, url_for
from app.models import User, StudentProfile

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def get_current_user():
    """Retrieve the currently authenticated User from session, or None."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.query.filter_by(id=user_id, is_active=True).first()


def get_current_student():
    """Retrieve the currently authenticated StudentProfile from session, or None."""
    user = get_current_user()
    if not user or user.role != "student":
        return None
    return user.student_profile


def login_required(f):
    """
    Decorator to ensure user is logged in.
    Returns 401 JSON error for API calls, or redirects to /login for HTML requests.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            if request.path.startswith("/api"):
                return jsonify({
                    "success": False,
                    "error": "Unauthorized",
                    "message": "Authentication required. Please sign in.",
                }), 401
            return redirect(url_for("login_page"))

        user = User.query.filter_by(id=user_id, is_active=True).first()
        if not user:
            session.clear()
            if request.path.startswith("/api"):
                return jsonify({
                    "success": False,
                    "error": "Unauthorized",
                    "message": "User session is invalid or deactivated.",
                }), 401
            return redirect(url_for("login_page"))

        return f(*args, **kwargs)
    return decorated_function


def role_required(*allowed_roles):
    """
    Decorator to enforce Role-Based Access Control (RBAC).
    Usage: @role_required('student') or @role_required('admin')
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_id = session.get("user_id")
            if not user_id:
                if request.path.startswith("/api"):
                    return jsonify({
                        "success": False,
                        "error": "Unauthorized",
                        "message": "Authentication required. Please sign in.",
                    }), 401
                return redirect(url_for("login_page"))

            user_role = session.get("role")
            if not user_role or user_role not in allowed_roles:
                return jsonify({
                    "success": False,
                    "error": "Forbidden",
                    "message": f"Access denied. Requires one of roles: {', '.join(allowed_roles)}.",
                }), 403

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def calculate_profile_completion(profile: StudentProfile) -> float:
    """
    Calculate deterministic profile completion percentage (0.0 to 100.0%).
    Checks required and optional profile attributes.
    """
    if not profile:
        return 0.0

    score = 0.0
    # Core academic info (50%)
    if profile.full_name:
        score += 10.0
    if profile.roll_number:
        score += 10.0
    if profile.department:
        score += 10.0
    if profile.graduation_year:
        score += 10.0
    if profile.cgpa and profile.cgpa > 0.0:
        score += 10.0

    # Contact & Personal Bio (20%)
    if profile.phone:
        score += 5.0
    if profile.headline:
        score += 5.0
    if profile.bio:
        score += 10.0

    # Professional assets (30%)
    if profile.resume_filename:
        score += 15.0
    if profile.skills and len(profile.skills) > 0:
        score += 15.0

    return min(100.0, score)
