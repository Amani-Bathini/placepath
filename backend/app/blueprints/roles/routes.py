from flask import Blueprint, jsonify
from app.models import JobRole
from app.utils.auth import login_required, role_required, get_current_student
from app.services.recommender import compare_student_against_roles

roles_bp = Blueprint("roles", __name__)


@roles_bp.route("", methods=["GET"])
@roles_bp.route("/", methods=["GET"])
def list_roles():
    """List all job roles with their weighted required skills."""
    roles = JobRole.query.order_by(JobRole.title.asc()).all()
    return jsonify({
        "success": True,
        "data": [r.to_dict(include_skills=True) for r in roles],
        "count": len(roles),
        "message": "Job roles retrieved successfully."
    }), 200


@roles_bp.route("/compare", methods=["GET", "POST"])
@login_required
@role_required("student")
def compare_roles():
    """Compare student readiness across all job roles."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Student profile not found."}), 404

    comparison_data = compare_student_against_roles(student)
    radar_labels = [r["role_title"] for r in comparison_data["role_rankings"]]
    radar_scores = [r["readiness_percentage"] for r in comparison_data["role_rankings"]]

    return jsonify({
        "success": True,
        "data": {
            **comparison_data,
            "radar_chart": {
                "labels": radar_labels,
                "scores": radar_scores,
            }
        },
        "message": "Role comparison analysis computed successfully."
    }), 200
