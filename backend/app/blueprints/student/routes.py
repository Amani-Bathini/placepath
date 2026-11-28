import os
from werkzeug.utils import secure_filename
from flask import Blueprint, request, jsonify, current_app
from app.extensions import db
from app.models import (
    StudentProfile,
    StudentSkill,
    Skill,
    Opportunity,
    Application,
    XPLog,
    utc_now,
)
from app.utils.auth import (
    login_required,
    role_required,
    get_current_user,
    get_current_student,
    calculate_profile_completion,
)
from app.services.recommender import compare_student_against_roles, evaluate_opportunity_matching
from app.services.resume_parser import extract_text_from_pdf, parse_resume_content
from app.services.notifications import check_and_generate_deadline_alerts

student_bp = Blueprint("student", __name__)


# ============================================================================
# 1. STUDENT PROFILE GET & UPDATE
# ============================================================================
@student_bp.route("/profile", methods=["GET"])
@login_required
@role_required("student")
def get_profile():
    """Retrieve full student profile with skills, progress, and badges."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    # Recalculate profile completion percentage dynamically
    student.profile_completed_pct = calculate_profile_completion(student)
    db.session.commit()

    skills_data = [s.to_dict() for s in student.skills]
    payload = student.to_dict()
    payload["skills"] = skills_data
    payload["email"] = student.user.email if student.user else None

    return jsonify({
        "success": True,
        "data": payload,
        "message": "Profile retrieved successfully."
    }), 200


@student_bp.route("/profile", methods=["PUT"])
@login_required
@role_required("student")
def update_profile():
    """Update editable student profile fields."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    data = request.get_json(silent=True) or {}

    if "full_name" in data and len(str(data["full_name"]).strip()) >= 2:
        student.full_name = str(data["full_name"]).strip()

    if "department" in data or "branch" in data:
        dept = str(data.get("department") or data.get("branch")).strip().upper()
        if dept:
            student.department = dept

    if "graduation_year" in data:
        try:
            year = int(data["graduation_year"])
            if 2020 <= year <= 2035:
                student.graduation_year = year
        except (ValueError, TypeError):
            pass

    if "cgpa" in data:
        try:
            val = float(data["cgpa"])
            if 0.0 <= val <= 10.0:
                student.cgpa = val
        except (ValueError, TypeError):
            pass

    if "phone" in data:
        student.phone = str(data["phone"]).strip()

    if "bio" in data:
        student.bio = str(data["bio"]).strip()

    if "headline" in data:
        student.headline = str(data["headline"]).strip()

    if "projects" in data and isinstance(data["projects"], list):
        student.set_projects(data["projects"])

    if "certifications" in data and isinstance(data["certifications"], list):
        student.set_certifications(data["certifications"])

    student.profile_completed_pct = calculate_profile_completion(student)
    db.session.commit()

    return jsonify({
        "success": True,
        "data": student.to_dict(),
        "message": "Profile updated successfully."
    }), 200


# ============================================================================
# 2. STUDENT DASHBOARD AGGREGATED METRICS & KPIS
# ============================================================================
@student_bp.route("/dashboard", methods=["GET"])
@login_required
@role_required("student")
def get_dashboard():
    """Returns aggregated KPIs, application stats, deadline alerts, and recommendations."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    # Check for approaching deadlines and trigger notifications
    check_and_generate_deadline_alerts(student.user_id)

    # 1. Total Opportunities
    total_opportunities = Opportunity.query.filter_by(status="open").count()

    # 2. Applications stats & distribution
    applications = Application.query.filter_by(student_id=student.id).all()
    submitted_count = len(applications)
    shortlisted_count = sum(1 for a in applications if a.current_status in ("Shortlisted", "Interview Scheduled", "Selected"))
    rejected_count = sum(1 for a in applications if a.current_status == "Rejected")

    status_dist = {
        "Applied": sum(1 for a in applications if a.current_status == "Applied"),
        "Under Review": sum(1 for a in applications if a.current_status == "Under Review"),
        "Shortlisted": sum(1 for a in applications if a.current_status == "Shortlisted"),
        "Interview Scheduled": sum(1 for a in applications if a.current_status == "Interview Scheduled"),
        "Selected": sum(1 for a in applications if a.current_status == "Selected"),
        "Rejected": rejected_count,
    }

    # 3. Best-Fit Role & Overall Readiness
    role_eval = compare_student_against_roles(student)
    best_fit = role_eval.get("best_fit_role")
    readiness_pct = best_fit["readiness_percentage"] if best_fit else 0.0

    # 4. Top Recommended Opportunities
    all_opps = Opportunity.query.filter_by(status="open").all()
    matched_opps = []
    for opp in all_opps:
        opp_eval = evaluate_opportunity_matching(opp, student)
        matched_opps.append({
            "id": opp.id,
            "title": opp.title,
            "company_name": opp.company_name,
            "type": opp.type,
            "stipend_or_salary": opp.stipend_or_salary,
            "location": opp.location,
            "application_deadline": opp.application_deadline.isoformat(),
            "match_score": opp_eval["match_score"],
            "readiness_status": opp_eval["readiness_status"],
            "is_eligible": opp_eval["is_eligible"],
            "already_applied": any(a.opportunity_id == opp.id for a in applications),
        })

    matched_opps.sort(key=lambda o: o["match_score"], reverse=True)

    # 5. Recent application updates
    recent_apps = [a.to_dict(include_history=False) for a in applications[:5]]

    return jsonify({
        "success": True,
        "data": {
            "student": student.to_dict(),
            "stats": {
                "total_opportunities": total_opportunities,
                "applications_submitted": submitted_count,
                "shortlisted_applications": shortlisted_count,
                "rejected_applications": rejected_count,
                "profile_completed_pct": student.profile_completed_pct,
                "skill_readiness_pct": readiness_pct,
            },
            "application_status_distribution": status_dist,
            "best_fit_role": best_fit,
            "top_opportunities": matched_opps[:6],
            "recent_applications": recent_apps,
        },
        "message": "Dashboard data retrieved successfully."
    }), 200


# ============================================================================
# 3. STUDENT SKILLS CRUD
# ============================================================================
@student_bp.route("/skills", methods=["GET"])
@login_required
@role_required("student")
def list_student_skills():
    """Retrieve all skills associated with student profile."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    return jsonify({
        "success": True,
        "data": [s.to_dict() for s in student.skills],
        "message": "Skills retrieved successfully."
    }), 200


@student_bp.route("/skills", methods=["POST"])
@login_required
@role_required("student")
def add_or_update_skill():
    """Add a new skill or update proficiency level (1 to 5)."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    data = request.get_json(silent=True) or {}
    skill_id = data.get("skill_id")
    skill_name = data.get("skill_name")
    proficiency = data.get("proficiency_level", 1)

    try:
        proficiency = int(proficiency)
        if proficiency < 1 or proficiency > 5:
            return jsonify({"success": False, "error": "ValidationError", "message": "Proficiency level must be an integer between 1 and 5."}), 400
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "ValidationError", "message": "Invalid proficiency level."}), 400

    skill_obj = None
    if skill_id:
        skill_obj = Skill.query.get(skill_id)
    elif skill_name:
        skill_obj = Skill.query.filter(Skill.name.ilike(skill_name.strip())).first()

    if not skill_obj:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found in catalog."}), 404

    student_skill = StudentSkill.query.filter_by(student_id=student.id, skill_id=skill_obj.id).first()
    if student_skill:
        student_skill.proficiency_level = proficiency
        student_skill.updated_at = utc_now()
    else:
        student_skill = StudentSkill(
            student_id=student.id,
            skill_id=skill_obj.id,
            proficiency_level=proficiency,
            is_verified=False,
            source="self_reported",
        )
        db.session.add(student_skill)

        # Award XP for adding skill
        db.session.add(XPLog(
            student_id=student.id,
            activity_type="skill_added",
            points_earned=15,
            description=f"Added {skill_obj.name} (Level {proficiency}) to profile",
        ))
        student.xp_points += 15

    student.profile_completed_pct = calculate_profile_completion(student)
    db.session.commit()

    return jsonify({
        "success": True,
        "data": student_skill.to_dict(),
        "message": f"Skill '{skill_obj.name}' updated successfully."
    }), 200


@student_bp.route("/skills/<int:skill_id>", methods=["PUT"])
@login_required
@role_required("student")
def update_student_skill_level(skill_id: int):
    """Update proficiency level (1 to 5) of an existing student skill."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    data = request.get_json(silent=True) or {}
    try:
        proficiency = int(data.get("proficiency_level", 1))
        if proficiency < 1 or proficiency > 5:
            return jsonify({"success": False, "error": "ValidationError", "message": "Proficiency level must be between 1 and 5."}), 400
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "ValidationError", "message": "Invalid proficiency level."}), 400

    record = StudentSkill.query.filter_by(student_id=student.id, skill_id=skill_id).first()
    if not record:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not associated with profile."}), 404

    record.proficiency_level = proficiency
    record.updated_at = utc_now()
    db.session.commit()

    return jsonify({
        "success": True,
        "data": record.to_dict(),
        "message": "Skill proficiency updated successfully."
    }), 200


@student_bp.route("/skills/<int:skill_id>", methods=["DELETE"])
@login_required
@role_required("student")
def delete_student_skill(skill_id: int):
    """Remove a skill from the student profile."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    record = StudentSkill.query.filter_by(student_id=student.id, skill_id=skill_id).first()
    if not record:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not associated with profile."}), 404

    db.session.delete(record)
    student.profile_completed_pct = calculate_profile_completion(student)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Skill removed from profile successfully."
    }), 200


# ============================================================================
# 4. RESUME UPLOAD & PARSING
# ============================================================================
@student_bp.route("/resume/upload", methods=["POST"])
@student_bp.route("/resume", methods=["POST"])
@login_required
@role_required("student")
def upload_resume():
    """Uploads a PDF resume, saves it securely, extracts skills, and returns detections."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    if "resume" not in request.files:
        return jsonify({"success": False, "error": "ValidationError", "message": "No resume file provided."}), 400

    file = request.files["resume"]
    if not file or file.filename == "":
        return jsonify({"success": False, "error": "ValidationError", "message": "Empty filename."}), 400

    # Validate file extension
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext != "pdf":
        return jsonify({"success": False, "error": "ValidationError", "message": "Only PDF files are supported."}), 400

    # Save file with secure unique name
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    filename = secure_filename(f"resume_student_{student.id}_{file.filename}")
    save_path = os.path.join(upload_dir, filename)
    file.save(save_path)

    student.resume_filename = file.filename
    student.profile_completed_pct = calculate_profile_completion(student)

    # Award XP for resume upload
    db.session.add(XPLog(
        student_id=student.id,
        activity_type="resume_uploaded",
        points_earned=30,
        description="Uploaded PDF resume to PlacePath",
    ))
    student.xp_points += 30
    db.session.commit()

    # Parse text locally with resume parser service
    raw_text = extract_text_from_pdf(save_path)
    parsed_results = parse_resume_content(raw_text)

    # Auto-populate student phone/cgpa if missing in profile
    if not student.phone and parsed_results.get("extracted_phone"):
        student.phone = parsed_results["extracted_phone"]
    if student.cgpa == 0.0 and parsed_results.get("extracted_cgpa"):
        student.cgpa = parsed_results["extracted_cgpa"]
    db.session.commit()

    return jsonify({
        "success": True,
        "data": {
            "resume_filename": student.resume_filename,
            "profile_completed_pct": student.profile_completed_pct,
            "parsed": parsed_results,
        },
        "message": "Resume uploaded and parsed successfully. Please confirm detected skills."
    }), 200


# ============================================================================
# 5. GAMIFICATION & READINESS CARD
# ============================================================================
@student_bp.route("/gamification", methods=["GET"])
@login_required
@role_required("student")
def get_gamification_profile():
    """Returns XP points, level, current streak, badges, and recent activity log."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    logs = XPLog.query.filter_by(student_id=student.id).order_by(XPLog.created_at.desc()).limit(15).all()

    # Determine badges dynamically based on achievements
    badges = [
        {
            "name": "Profile Pro",
            "icon": "bi-award-fill",
            "desc": "Completed 80%+ of profile",
            "description": "Completed 80%+ of profile",
            "unlocked": student.profile_completed_pct >= 80.0,
        },
        {
            "name": "Consistent Learner",
            "icon": "bi-fire",
            "desc": "Maintained 3+ days active streak",
            "description": "Maintained 3+ days active streak",
            "unlocked": student.current_streak >= 3,
        },
        {
            "name": "Skill Collector",
            "icon": "bi-collection-fill",
            "desc": "Added 5 or more technical skills",
            "description": "Added 5 or more technical skills",
            "unlocked": len(student.skills) >= 5,
        },
        {
            "name": "Verified Pro",
            "icon": "bi-patch-check-fill",
            "desc": "Passed skill verification quiz",
            "description": "Passed skill verification quiz",
            "unlocked": any(s.is_verified for s in student.skills),
        },
        {
            "name": "Candidate",
            "icon": "bi-send-check-fill",
            "desc": "Submitted first placement application",
            "description": "Submitted first placement application",
            "unlocked": len(student.applications) >= 1,
        },
    ]

    # Build skill tree grouped by category
    from collections import defaultdict
    all_skills = Skill.query.order_by(Skill.category.asc(), Skill.name.asc()).all()
    student_skill_map = {ss.skill_id: ss for ss in student.skills}
    grouped_tree = defaultdict(list)
    for sk in all_skills:
        ss = student_skill_map.get(sk.id)
        grouped_tree[sk.category].append({
            "skill_id": sk.id,
            "name": sk.name,
            "proficiency_level": ss.proficiency_level if ss else 0,
            "is_verified": ss.is_verified if ss else False,
        })
    skill_tree = [
        {"category": cat, "nodes": nodes}
        for cat, nodes in grouped_tree.items()
    ]

    serialized_logs = [log.to_dict() for log in logs]

    return jsonify({
        "success": True,
        "data": {
            "xp_points": student.xp_points,
            "level": student.level,
            "current_streak": student.current_streak,
            "badges": badges,
            "skill_tree": skill_tree,
            "xp_logs": serialized_logs,
            "activity_logs": serialized_logs,
        },
        "message": "Gamification status retrieved successfully."
    }), 200


@student_bp.route("/readiness-card", methods=["GET"])
@login_required
@role_required("student")
def get_readiness_card():
    """Generates structured student readiness card for recruiter sharing & QR verification."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    role_eval = compare_student_against_roles(student)
    best_fit = role_eval.get("best_fit_role")

    verified_skills = [
        {"name": s.skill.name, "level": s.proficiency_level}
        for s in student.skills
        if s.is_verified and s.skill
    ]

    return jsonify({
        "success": True,
        "data": {
            "student_name": student.full_name,
            "roll_number": student.roll_number,
            "department": student.department,
            "graduation_year": student.graduation_year,
            "cgpa": student.cgpa,
            "best_fit_role": best_fit["role_title"] if best_fit else "Software Engineer",
            "readiness_score": best_fit["readiness_percentage"] if best_fit else 0.0,
            "readiness_status": best_fit["readiness_status"] if best_fit else "In Progress",
            "verified_skills": verified_skills,
            "total_skills_count": len(student.skills),
            "profile_url": f"/student/profile",
            "verification_hash": f"PP-{student.id}-{student.roll_number}-{int(student.cgpa*10)}",
        },
        "message": "Readiness card generated successfully."
    }), 200
