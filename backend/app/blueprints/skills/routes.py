from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import Skill, SkillPrerequisite, Opportunity, JobRole
from app.utils.auth import login_required, role_required, get_current_student
from app.services.skill_engine import evaluate_skill_gap
from app.services.recommender import get_student_skills_dict, evaluate_opportunity_matching

skills_bp = Blueprint("skills", __name__)


@skills_bp.route("", methods=["GET"])
@skills_bp.route("/", methods=["GET"])
def list_skills():
    """Retrieve full catalog of registered skills with categories and icons."""
    category = request.args.get("category")
    q = Skill.query
    if category:
        q = q.filter_by(category=category)

    skills = q.order_by(Skill.category.asc(), Skill.name.asc()).all()

    return jsonify({
        "success": True,
        "data": [s.to_dict() for s in skills],
        "count": len(skills),
        "message": "Skill catalog retrieved successfully."
    }), 200


@skills_bp.route("/<int:skill_id>", methods=["GET"])
def get_skill_detail(skill_id: int):
    """Retrieve detailed skill info including prerequisites and resources."""
    skill = Skill.query.get(skill_id)
    if not skill:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    data = skill.to_dict()
    data["prerequisites"] = [
        {"skill_id": p.prerequisite_skill_id, "skill_name": p.prerequisite_skill.name}
        for p in skill.prerequisites if p.prerequisite_skill
    ]
    data["learning_resources"] = [r.to_dict() for r in skill.learning_resources]

    return jsonify({
        "success": True,
        "data": data,
        "message": "Skill details retrieved successfully."
    }), 200


@skills_bp.route("", methods=["POST"])
@skills_bp.route("/", methods=["POST"])
@login_required
@role_required("admin")
def create_skill():
    """Add a new skill to the platform catalog (Admin only)."""
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "General")).strip()
    description = str(data.get("description", "")).strip()
    icon = str(data.get("icon", "bi-code-slash")).strip()

    if not name:
        return jsonify({"success": False, "error": "ValidationError", "message": "Skill name is required."}), 400

    if Skill.query.filter(Skill.name.ilike(name)).first():
        return jsonify({"success": False, "error": "ConflictError", "message": "Skill already exists."}), 409

    skill = Skill(name=name, category=category, description=description, icon=icon)
    db.session.add(skill)
    db.session.commit()

    return jsonify({
        "success": True,
        "data": skill.to_dict(),
        "message": f"Skill '{skill.name}' created successfully."
    }), 201


@skills_bp.route("/<int:skill_id>", methods=["PUT"])
@login_required
@role_required("admin")
def update_skill(skill_id: int):
    """Update an existing skill (Admin only)."""
    skill = Skill.query.get(skill_id)
    if not skill:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    data = request.get_json(silent=True) or {}
    if "name" in data and str(data["name"]).strip():
        new_name = str(data["name"]).strip()
        existing = Skill.query.filter(Skill.name.ilike(new_name), Skill.id != skill_id).first()
        if existing:
            return jsonify({"success": False, "error": "ConflictError", "message": "Another skill with this name already exists."}), 409
        skill.name = new_name
    if "category" in data:
        skill.category = str(data["category"]).strip()
    if "description" in data:
        skill.description = str(data["description"]).strip()
    if "icon" in data:
        skill.icon = str(data["icon"]).strip()

    db.session.commit()
    return jsonify({
        "success": True,
        "data": skill.to_dict(),
        "message": f"Skill '{skill.name}' updated successfully."
    }), 200


@skills_bp.route("/<int:skill_id>", methods=["DELETE"])
@login_required
@role_required("admin")
def delete_skill(skill_id: int):
    """Delete a skill from the catalog (Admin only)."""
    skill = Skill.query.get(skill_id)
    if not skill:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    db.session.delete(skill)
    db.session.commit()
    return jsonify({
        "success": True,
        "message": "Skill deleted successfully."
    }), 200


@skills_bp.route("/gap/opportunity/<int:opp_id>", methods=["GET"])
@login_required
@role_required("student")
def skill_gap_for_opportunity(opp_id: int):
    """Explainable skill-gap breakdown for a specific opportunity."""
    student = get_current_student()
    opp = Opportunity.query.get(opp_id)
    if not opp:
        return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404

    eval_res = evaluate_opportunity_matching(opp, student)
    return jsonify({
        "success": True,
        "data": eval_res,
        "message": "Opportunity skill-gap analysis retrieved."
    }), 200


@skills_bp.route("/gap/role/<int:role_id>", methods=["GET"])
@login_required
@role_required("student")
def skill_gap_for_role(role_id: int):
    """Explainable skill-gap breakdown for a specific job role."""
    student = get_current_student()
    role = JobRole.query.get(role_id)
    if not role:
        return jsonify({"success": False, "error": "NotFound", "message": "Job role not found."}), 404

    student_skills = get_student_skills_dict(student)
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
    gap_res = evaluate_skill_gap(req_skills, student_skills)
    gap_res["role_id"] = role.id
    gap_res["role_title"] = role.title

    return jsonify({
        "success": True,
        "data": gap_res,
        "message": "Role skill-gap analysis retrieved."
    }), 200
