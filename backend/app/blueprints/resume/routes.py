from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import Skill, StudentSkill, XPLog
from app.utils.auth import login_required, role_required, get_current_student, calculate_profile_completion
from app.services.resume_parser import parse_resume_content

resume_bp = Blueprint("resume", __name__)


@resume_bp.route("/parse", methods=["POST"])
@login_required
@role_required("student")
def parse_resume_text():
    """Parses raw text or resume input and returns detected skills and profile data."""
    data = request.get_json(silent=True) or {}
    raw_text = data.get("text", "")
    if not raw_text:
        return jsonify({"success": False, "error": "ValidationError", "message": "Text content required."}), 400

    results = parse_resume_content(raw_text)
    return jsonify({
        "success": True,
        "data": results,
        "message": "Resume parsed successfully."
    }), 200


@resume_bp.route("/confirm-skills", methods=["POST"])
@login_required
@role_required("student")
def confirm_skills():
    """
    Merges student-confirmed skills into profile.
    Only skills explicitly approved by the student are saved.
    """
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    data = request.get_json(silent=True) or {}
    skills_to_merge = data.get("skills", [])  # [{"skill_id": 1, "proficiency_level": 3}]

    merged_count = 0
    for item in skills_to_merge:
        sid = item.get("skill_id")
        prof = int(item.get("proficiency_level", 3))

        skill = Skill.query.get(sid)
        if not skill:
            continue

        existing = StudentSkill.query.filter_by(student_id=student.id, skill_id=skill.id).first()
        if existing:
            # Upgrade proficiency if higher
            if prof > existing.proficiency_level:
                existing.proficiency_level = prof
                existing.source = "resume_parsed"
        else:
            new_ss = StudentSkill(
                student_id=student.id,
                skill_id=skill.id,
                proficiency_level=prof,
                is_verified=False,
                source="resume_parsed",
            )
            db.session.add(new_ss)
            merged_count += 1

    student.profile_completed_pct = calculate_profile_completion(student)
    db.session.commit()

    return jsonify({
        "success": True,
        "data": {
            "skills": [s.to_dict() for s in student.skills],
            "profile_completed_pct": student.profile_completed_pct,
        },
        "message": f"Successfully merged {merged_count} new skills into your profile."
    }), 200
