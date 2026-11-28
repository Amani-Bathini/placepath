from flask import Blueprint, request, jsonify, session
from flask_wtf.csrf import generate_csrf
from app.extensions import db
from app.models import User, StudentProfile, XPLog
from app.utils.auth import (
    get_current_user,
    login_required,
    role_required,
    calculate_profile_completion,
    EMAIL_REGEX,
)

auth_bp = Blueprint("auth", __name__)


# ============================================================================
# 1. CSRF TOKEN ENDPOINT
# ============================================================================
@auth_bp.route("/csrf", methods=["GET"])
def get_csrf():
    """Returns a fresh CSRF token for frontend fetch requests."""
    token = generate_csrf()
    return jsonify({
        "success": True,
        "data": {
            "csrf_token": token
        },
        "message": "CSRF token generated successfully"
    }), 200


# ============================================================================
# 2. STUDENT REGISTRATION
# ============================================================================
@auth_bp.route("/register", methods=["POST"])
def register():
    """
    Registers a new student, generates their academic profile,
    and establishes an authenticated session.
    """
    data = request.get_json(silent=True) or {}
    errors = []

    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    roll_number = str(data.get("roll_number", "")).strip().upper()
    branch = str(data.get("branch") or data.get("department") or "").strip().upper()
    graduation_year = data.get("graduation_year")
    cgpa = data.get("cgpa")
    password = str(data.get("password", ""))

    # Field Validations
    if len(full_name) < 2:
        errors.append({"field": "full_name", "issue": "Full name must be at least 2 characters."})

    if not email or not EMAIL_REGEX.match(email):
        errors.append({"field": "email", "issue": "A valid email address is required."})

    if not roll_number or len(roll_number) < 2:
        errors.append({"field": "roll_number", "issue": "Valid roll number is required."})

    allowed_branches = {"CSE", "IT", "ECE", "EEE", "MECH", "CIVIL", "AIDS", "CSBS"}
    if not branch or branch not in allowed_branches:
        errors.append({"field": "branch", "issue": f"Branch must be one of: {', '.join(sorted(allowed_branches))}."})

    try:
        graduation_year = int(graduation_year)
        if graduation_year < 2020 or graduation_year > 2035:
            errors.append({"field": "graduation_year", "issue": "Graduation year must be between 2020 and 2035."})
    except (ValueError, TypeError):
        errors.append({"field": "graduation_year", "issue": "Graduation year must be a valid integer."})

    if cgpa is not None and cgpa != "":
        try:
            cgpa = float(cgpa)
            if cgpa < 0.0 or cgpa > 10.0:
                errors.append({"field": "cgpa", "issue": "CGPA must be between 0.0 and 10.0."})
        except (ValueError, TypeError):
            errors.append({"field": "cgpa", "issue": "CGPA must be a valid number between 0.0 and 10.0."})
    else:
        cgpa = 0.0

    if len(password) < 8:
        errors.append({"field": "password", "issue": "Password must be at least 8 characters long."})

    # Uniqueness Checks
    if not errors:
        if User.query.filter_by(email=email).first():
            errors.append({"field": "email", "issue": "An account with this email address already exists."})

        if StudentProfile.query.filter_by(roll_number=roll_number).first():
            errors.append({"field": "roll_number", "issue": "A student with this roll number is already registered."})

    if errors:
        return jsonify({
            "success": False,
            "error": "ValidationError",
            "message": "Validation failed for registration input.",
            "details": errors
        }), 400

    try:
        # Create user account
        user = User(
            email=email,
            role="student",
            is_active=True,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        # Create student profile
        profile = StudentProfile(
            user_id=user.id,
            full_name=full_name,
            roll_number=roll_number,
            department=branch,
            graduation_year=graduation_year,
            cgpa=cgpa if cgpa is not None else 0.0,
            xp_points=50,
            current_streak=1,
            level=1,
        )
        profile.profile_completed_pct = calculate_profile_completion(profile)
        db.session.add(profile)
        db.session.flush()

        # Log initial registration XP
        xp = XPLog(
            student_id=profile.id,
            activity_type="account_created",
            points_earned=50,
            description="Welcome bonus for joining PlacePath",
        )
        db.session.add(xp)
        db.session.commit()

        # Establish authenticated session
        session.clear()
        session["user_id"] = user.id
        session["role"] = user.role
        session.permanent = True

        return jsonify({
            "success": True,
            "data": {
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "role": user.role,
                    "profile_id": profile.id,
                    "full_name": profile.full_name,
                    "roll_number": profile.roll_number,
                    "department": profile.department,
                    "graduation_year": profile.graduation_year,
                    "cgpa": profile.cgpa,
                    "profile_completed_pct": profile.profile_completed_pct,
                    "xp_points": profile.xp_points,
                },
                "redirect_to": "/student/dashboard"
            },
            "message": f"Welcome to PlacePath, {profile.full_name}! Account created successfully."
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            "success": False,
            "error": "DatabaseError",
            "message": f"Failed to register account: {str(e)}"
        }), 500


# ============================================================================
# 3. USER LOGIN
# ============================================================================
@auth_bp.route("/login", methods=["POST"])
def login():
    """
    Authenticates a student or admin, establishes a secure session,
    and returns role-specific redirection.
    """
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    remember_me = bool(data.get("remember_me", False))

    errors = []
    if not email or not EMAIL_REGEX.match(email):
        errors.append({"field": "email", "issue": "Please enter a valid email address."})

    if not password:
        errors.append({"field": "password", "issue": "Password is required."})

    if errors:
        return jsonify({
            "success": False,
            "error": "ValidationError",
            "message": "Missing credentials.",
            "details": errors
        }), 400

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return jsonify({
            "success": False,
            "error": "AuthenticationError",
            "message": "Invalid email or password. Please verify your credentials and try again."
        }), 401

    if not user.is_active:
        return jsonify({
            "success": False,
            "error": "AccountDisabledError",
            "message": "Your account has been deactivated. Please contact the placement administrator."
        }), 403

    # Establish session
    session.clear()
    session["user_id"] = user.id
    session["role"] = user.role
    session.permanent = remember_me

    # Build response payload
    user_data = {
        "id": user.id,
        "email": user.email,
        "role": user.role,
    }

    if user.role == "student" and user.student_profile:
        p = user.student_profile
        user_data.update({
            "profile_id": p.id,
            "full_name": p.full_name,
            "roll_number": p.roll_number,
            "department": p.department,
            "graduation_year": p.graduation_year,
            "cgpa": p.cgpa,
            "profile_completed_pct": p.profile_completed_pct,
            "xp_points": p.xp_points,
            "current_streak": p.current_streak,
            "level": p.level,
        })
        redirect_to = "/student/dashboard"
    else:
        user_data["full_name"] = "Placement Administrator"
        redirect_to = "/admin/dashboard"

    return jsonify({
        "success": True,
        "data": {
            "user": user_data,
            "redirect_to": redirect_to
        },
        "message": f"Welcome back, {user_data.get('full_name')}!"
    }), 200


# ============================================================================
# 4. USER LOGOUT
# ============================================================================
@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Clears the current session and logs out user."""
    session.clear()
    return jsonify({
        "success": True,
        "message": "Signed out successfully.",
        "redirect_to": "/login"
    }), 200


# ============================================================================
# 5. CURRENT USER / SESSION PROFILE
# ============================================================================
@auth_bp.route("/me", methods=["GET"])
@login_required
def get_current_user_profile():
    """Returns the authenticated user's profile and active session state."""
    user = get_current_user()
    if not user:
        return jsonify({
            "success": False,
            "error": "Unauthorized",
            "message": "Session expired or invalid. Please sign in again."
        }), 401

    payload = {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }

    if user.role == "student" and user.student_profile:
        payload["student_profile"] = user.student_profile.to_dict()
        payload["student_profile"]["skills"] = [
            s.to_dict() for s in user.student_profile.skills
        ]

    return jsonify({
        "success": True,
        "data": {
            "user": payload
        },
        "message": "Session profile retrieved successfully."
    }), 200
