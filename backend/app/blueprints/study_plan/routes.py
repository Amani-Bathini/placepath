from flask import Blueprint, request, jsonify
from app.utils.auth import login_required, role_required, get_current_student
from app.services.recommender import compare_student_against_roles
from app.services.study_plan import generate_weekly_study_plan

study_plan_bp = Blueprint("study_plan", __name__)


@study_plan_bp.route("", methods=["GET"])
@study_plan_bp.route("/", methods=["GET"])
@study_plan_bp.route("/generate", methods=["POST"])
@login_required
@role_required("student")
def generate_study_plan():
    """Generates a weekly milestone schedule respecting time budget and prerequisites."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    data = request.get_json(silent=True) or {}
    weeks = int(data.get("weeks", 6))
    hours_per_week = float(data.get("hours_per_week", 10.0))

    if weeks < 1 or weeks > 52:
        return jsonify({"success": False, "error": "ValidationError", "message": "Weeks must be between 1 and 52."}), 400

    if hours_per_week < 1.0 or hours_per_week > 80.0:
        return jsonify({"success": False, "error": "ValidationError", "message": "Hours per week must be between 1 and 80."}), 400

    role_eval = compare_student_against_roles(student)
    best_role = role_eval.get("best_fit_role")

    deficit_skills = []
    if best_role:
        deficit_skills = [
            item for item in best_role["breakdown"]
            if item["classification"] != "Acquired"
        ]

    plan = generate_weekly_study_plan(deficit_skills, weeks=weeks, hours_per_week=hours_per_week)
    plan["target_role"] = best_role["role_title"] if best_role else "Software Engineer"

    return jsonify({
        "success": True,
        "data": plan,
        "message": f"{weeks}-week study plan generated successfully."
    }), 200
