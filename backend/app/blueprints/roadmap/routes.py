from flask import Blueprint, request, jsonify
from app.models import Opportunity
from app.utils.auth import login_required, role_required, get_current_student
from app.services.recommender import compare_student_against_roles, evaluate_opportunity_matching
from app.services.roadmap import generate_learning_roadmap

roadmap_bp = Blueprint("roadmap", __name__)


@roadmap_bp.route("", methods=["GET"])
@roadmap_bp.route("/", methods=["GET"])
@login_required
@role_required("student")
def get_student_roadmap():
    """Generates personalized learning roadmap based on gaps in the student's Best-Fit role."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Student profile not found."}), 404

    role_eval = compare_student_against_roles(student)
    best_role = role_eval.get("best_fit_role")

    if not best_role:
        return jsonify({"success": True, "data": {"roadmap_steps": [], "total_milestones": 0}}), 200

    deficit_skills = [
        item for item in best_role["breakdown"]
        if item["classification"] != "Acquired"
    ]

    roadmap = generate_learning_roadmap(deficit_skills, student.id)
    roadmap["target_role"] = best_role["role_title"]
    roadmap["current_readiness"] = best_role["readiness_percentage"]

    return jsonify({
        "success": True,
        "data": roadmap,
        "message": f"Personalized learning roadmap for {best_role['role_title']} generated successfully."
    }), 200


@roadmap_bp.route("/<int:opp_id>", methods=["GET"])
@login_required
@role_required("student")
def get_opportunity_roadmap(opp_id: int):
    """Generates prioritized learning roadmap specifically for an opportunity's skill gaps."""
    student = get_current_student()
    opp = Opportunity.query.get(opp_id)
    if not opp:
        return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404

    opp_eval = evaluate_opportunity_matching(opp, student)
    deficit_skills = [
        item for item in opp_eval["skills_breakdown"]
        if item["classification"] != "Acquired"
    ]

    roadmap = generate_learning_roadmap(deficit_skills, student.id)
    roadmap["target_opportunity"] = f"{opp.title} ({opp.company_name})"
    roadmap["current_match_score"] = opp_eval["match_score"]

    return jsonify({
        "success": True,
        "data": roadmap,
        "message": f"Roadmap for {opp.company_name} generated successfully."
    }), 200
