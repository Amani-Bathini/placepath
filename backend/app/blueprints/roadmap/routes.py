from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import Opportunity, JobRole, Skill, SkillProgress, StudentSkill, XPLog, utc_now
from app.utils.auth import login_required, role_required, get_current_student
from app.services.recommender import (
    compare_student_against_roles,
    evaluate_opportunity_matching,
    get_student_skills_dict,
)
from app.services.skill_engine import evaluate_skill_gap
from app.services.roadmap import generate_learning_roadmap
from app.blueprints.analysis.routes import what_if_simulator

roadmap_bp = Blueprint("roadmap", __name__)


@roadmap_bp.route("", methods=["GET"])
@roadmap_bp.route("/", methods=["GET"])
@login_required
@role_required("student")
def get_student_roadmap():
    """Generates personalized learning roadmap for a selected role_id or the student's Best-Fit role."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Student profile not found."}), 404

    role_id = request.args.get("role_id", type=int)
    if role_id:
        role = JobRole.query.get(role_id)
        if not role:
            return jsonify({"success": False, "error": "NotFound", "message": "Job role not found."}), 404
        req_skills = [
            {
                "skill_id": rrs.skill.id,
                "skill_name": rrs.skill.name,
                "required_level": rrs.required_level,
                "weight": rrs.weight,
                "importance": rrs.importance,
                "importance_multiplier": rrs.importance_multiplier,
            }
            for rrs in role.required_skills if rrs.skill
        ]
        gap = evaluate_skill_gap(req_skills, get_student_skills_dict(student))
        target_title = role.title
        readiness = gap["readiness_percentage"]
        deficit_skills = [i for i in gap["skills_breakdown"] if i["classification"] != "Acquired"]
    else:
        role_eval = compare_student_against_roles(student)
        best_role = role_eval.get("best_fit_role")
        if not best_role:
            return jsonify({"success": True, "data": {"roadmap_steps": [], "total_milestones": 0}}), 200
        target_title = best_role["role_title"]
        readiness = best_role["readiness_percentage"]
        deficit_skills = [i for i in best_role["breakdown"] if i["classification"] != "Acquired"]

    roadmap = generate_learning_roadmap(deficit_skills, student.id)
    roadmap["target_role"] = target_title
    roadmap["current_readiness"] = readiness

    return jsonify({
        "success": True,
        "data": roadmap,
        "message": f"Personalized learning roadmap for {target_title} generated successfully."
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


@roadmap_bp.route("/simulate", methods=["POST"])
@login_required
@role_required("student")
def simulate_roadmap_what_if():
    """Alias for What-If Simulator (/api/roadmap/simulate -> what_if_simulator)."""
    return what_if_simulator()


@roadmap_bp.route("/progress/<int:skill_id>", methods=["PATCH", "POST"])
@login_required
@role_required("student")
def update_roadmap_progress(skill_id: int):
    """Updates learning progress for a skill and upgrades student skill when completed."""
    student = get_current_student()
    skill = Skill.query.get(skill_id)
    if not skill:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "in_progress")
    if new_status not in ("not_started", "in_progress", "completed"):
        return jsonify({"success": False, "error": "ValidationError", "message": "Invalid status."}), 400

    prog = SkillProgress.query.filter_by(student_id=student.id, skill_id=skill.id).first()
    if not prog:
        prog = SkillProgress(student_id=student.id, skill_id=skill.id, status=new_status)
        db.session.add(prog)
    else:
        prog.status = new_status

    if new_status == "completed":
        prog.completed_at = utc_now()
        ss = StudentSkill.query.filter_by(student_id=student.id, skill_id=skill.id).first()
        if ss:
            if ss.proficiency_level < 3:
                ss.proficiency_level = 3
        else:
            db.session.add(StudentSkill(
                student_id=student.id,
                skill_id=skill.id,
                proficiency_level=3,
                is_verified=False,
                source="roadmap_completed",
            ))
        db.session.add(XPLog(
            student_id=student.id,
            activity_type="roadmap_milestone",
            points_earned=25,
            description=f"Completed roadmap milestone for {skill.name}",
        ))
        student.xp_points += 25

    db.session.commit()
    return jsonify({
        "success": True,
        "data": prog.to_dict(),
        "message": f"Progress for {skill.name} updated to '{new_status}'."
    }), 200
