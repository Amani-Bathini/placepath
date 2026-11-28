import os
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify, current_app
from app.extensions import db
from app.models import Skill, StudentSkill, XPLog
from app.utils.auth import login_required, role_required, get_current_student, calculate_profile_completion
from app.services.resume_parser import extract_text_from_pdf, parse_resume_content

resume_bp = Blueprint("resume", __name__)


@resume_bp.route("/upload", methods=["POST"])
@login_required
@role_required("student")
def upload_and_parse_resume():
    """Uploads a PDF resume, saves it securely, extracts skills, and returns detections."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    if "resume" not in request.files:
        return jsonify({"success": False, "error": "ValidationError", "message": "No resume file provided."}), 400

    file = request.files["resume"]
    if not file or file.filename == "":
        return jsonify({"success": False, "error": "ValidationError", "message": "Empty filename."}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext != "pdf":
        return jsonify({"success": False, "error": "ValidationError", "message": "Only PDF files are supported."}), 400

    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    filename = secure_filename(f"resume_student_{student.id}_{file.filename}")
    save_path = os.path.join(upload_dir, filename)
    file.save(save_path)

    student.resume_filename = file.filename
    student.profile_completed_pct = calculate_profile_completion(student)

    db.session.add(XPLog(
        student_id=student.id,
        activity_type="resume_uploaded",
        points_earned=30,
        description="Uploaded PDF resume to PlacePath",
    ))
    student.xp_points += 30
    db.session.commit()

    raw_text = extract_text_from_pdf(save_path)
    parsed_results = parse_resume_content(raw_text)

    if not student.phone and parsed_results.get("extracted_phone"):
        student.phone = parsed_results["extracted_phone"]
    if student.cgpa == 0.0 and parsed_results.get("extracted_cgpa"):
        student.cgpa = parsed_results["extracted_cgpa"]
    db.session.commit()

    return jsonify({
        "success": True,
        "data": {
            "filename": student.resume_filename,
            "resume_filename": student.resume_filename,
            "profile_completed_pct": student.profile_completed_pct,
            "detected_skills": parsed_results.get("detected_skills", []),
            "parsed": parsed_results,
        },
        "message": "Resume uploaded and parsed successfully. Please confirm detected skills."
    }), 200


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


@resume_bp.route("/confirm", methods=["POST"])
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
