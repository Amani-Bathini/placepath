import io
import csv
from collections import defaultdict
from flask import Blueprint, request, jsonify, Response
from app.extensions import db
from app.models import (
    User,
    StudentProfile,
    StudentSkill,
    Skill,
    SkillPrerequisite,
    JobRole,
    RoleRequiredSkill,
    Opportunity,
    OpportunitySkill,
    Application,
    ApplicationStatusHistory,
    LearningResource,
    QuizQuestion,
)
from app.services.skill_engine import IMPORTANCE_MULTIPLIERS
from app.utils.auth import login_required, role_required, get_current_user

admin_bp = Blueprint("admin", __name__)


# ============================================================================
# 1. ADMIN DASHBOARD & HIGH-LEVEL PLACEMENT METRICS
# ============================================================================
@admin_bp.route("/dashboard", methods=["GET"])
@admin_bp.route("/analytics/metrics", methods=["GET"])
@admin_bp.route("/analytics/placements", methods=["GET"])
@login_required
@role_required("admin")
def get_admin_metrics():
    """
    Returns placement rate, total applications, status distribution,
    top hiring partners, and skill demand metrics.
    """
    total_students = StudentProfile.query.count()
    total_opps = Opportunity.query.count()
    total_apps = Application.query.count()

    # Placed students (Selected)
    selected_apps = Application.query.filter_by(current_status="Selected").all()
    placed_student_ids = {a.student_id for a in selected_apps}
    placed_count = len(placed_student_ids)

    placement_rate = 0.0
    if total_students > 0:
        placement_rate = round((placed_count / float(total_students)) * 100.0, 1)

    # Status distribution
    status_counts = defaultdict(int)
    all_apps = Application.query.all()
    for a in all_apps:
        status_counts[a.current_status] += 1

    # Top hiring companies
    company_counts = defaultdict(int)
    for a in all_apps:
        if a.opportunity:
            company_counts[a.opportunity.company_name] += 1
    top_companies = [
        {"company": comp, "applications_count": cnt}
        for comp, cnt in sorted(company_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    ]

    # Skill Demand across all opportunities
    demand_counts = defaultdict(int)
    opp_skills = OpportunitySkill.query.all()
    for os in opp_skills:
        if os.skill:
            demand_counts[os.skill.name] += 1
    top_demanded_skills = [
        {"skill_name": sk, "required_in_drives": cnt}
        for sk, cnt in sorted(demand_counts.items(), key=lambda x: x[1], reverse=True)[:8]
    ]

    return jsonify({
        "success": True,
        "data": {
            "total_students": total_students,
            "total_opportunities": total_opps,
            "total_applications": total_apps,
            "placed_students_count": placed_count,
            "placement_rate_pct": placement_rate,
            "status_distribution": {
                "Applied": status_counts["Applied"],
                "Under Review": status_counts["Under Review"],
                "Shortlisted": status_counts["Shortlisted"],
                "Interview Scheduled": status_counts["Interview Scheduled"],
                "Selected": status_counts["Selected"],
                "Rejected": status_counts["Rejected"],
            },
            "top_hiring_companies": top_companies,
            "top_demanded_skills": top_demanded_skills,
        },
        "message": "Admin metrics calculated successfully."
    }), 200


# ============================================================================
# 2. COHORT SKILL-GAP HEATMAP
# ============================================================================
@admin_bp.route("/analytics/heatmap", methods=["GET"])
@login_required
@role_required("admin")
def get_cohort_skill_gap_heatmap():
    """
    Computes cohort skill-gap matrix:
    Calculates the exact percentage of students in each branch who lack a particular skill.
    """
    departments = ["CSE", "IT", "ECE"]
    skills = Skill.query.order_by(Skill.name.asc()).all()

    # Pre-fetch students grouped by department
    dept_students = defaultdict(list)
    all_students = StudentProfile.query.all()
    for s in all_students:
        dept = s.department.upper()
        dept_students[dept].append(s)

    # Pre-fetch all student skills
    # (student_id, skill_id) -> proficiency
    student_skill_map = {
        (ss.student_id, ss.skill_id): ss.proficiency_level
        for ss in StudentSkill.query.all()
    }

    heatmap_matrix = []
    for skill in skills:
        row = {
            "skill_id": skill.id,
            "skill_name": skill.name,
            "category": skill.category,
        }

        for dept in departments:
            students_in_dept = dept_students.get(dept, [])
            total_in_dept = len(students_in_dept)

            if total_in_dept == 0:
                row[f"{dept}_deficit_pct"] = 0.0
                row[f"{dept}_proficient_pct"] = 0.0
                continue

            # A student is deficient in this skill if they do not have it or proficiency < 3
            deficient_count = 0
            for st in students_in_dept:
                prof = student_skill_map.get((st.id, skill.id), 0)
                if prof < 3:
                    deficient_count += 1

            deficit_pct = round((deficient_count / float(total_in_dept)) * 100.0, 1)
            proficient_pct = round(100.0 - deficit_pct, 1)

            row[f"{dept}_deficit_pct"] = deficit_pct
            row[f"{dept}_proficient_pct"] = proficient_pct
            row[f"{dept}_total_students"] = total_in_dept
            row[f"{dept}_deficient_students"] = deficient_count

        heatmap_matrix.append(row)

    return jsonify({
        "success": True,
        "data": {
            "departments": departments,
            "heatmap_matrix": heatmap_matrix,
        },
        "message": "Cohort skill-gap heatmap matrix computed successfully."
    }), 200


# ============================================================================
# 3. RANKED APPLICANTS PER OPPORTUNITY
# ============================================================================
@admin_bp.route("/opportunities/<int:opp_id>/applicants", methods=["GET"])
@login_required
@role_required("admin")
def get_opportunity_applicants(opp_id: int):
    """
    Returns ranked applicants for a specific opportunity.
    Sorted by explainable match score at application descending, then CGPA descending.
    """
    opp = Opportunity.query.get(opp_id)
    if not opp:
        return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404

    apps = Application.query.filter_by(opportunity_id=opp.id).all()

    ranked_list = []
    for a in apps:
        item = a.to_dict(include_history=True, include_snapshot=True)
        ranked_list.append(item)

    # Sort: match score descending, then CGPA descending
    ranked_list.sort(key=lambda x: (x.get("match_score_at_apply", 0.0), x.get("cgpa", 0.0)), reverse=True)

    return jsonify({
        "success": True,
        "data": {
            "opportunity_id": opp.id,
            "opportunity_title": opp.title,
            "company_name": opp.company_name,
            "total_applicants": len(ranked_list),
            "applicants": ranked_list,
        },
        "message": "Ranked applicants retrieved successfully."
    }), 200


# ============================================================================
# 4. CSV EXPORT OF APPLICANTS
# ============================================================================
@admin_bp.route("/export/applicants.csv", methods=["GET"])
@login_required
@role_required("admin")
def export_applicants_csv():
    """Exports applicant data with explainable readiness scores to CSV."""
    apps = Application.query.order_by(Application.applied_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Application ID",
        "Student Name",
        "Roll Number",
        "Department",
        "CGPA",
        "Company",
        "Role Title",
        "Current Status",
        "Match Score (%)",
        "Applied At",
    ])

    for a in apps:
        writer.writerow([
            a.id,
            a.student.full_name if a.student else "N/A",
            a.student.roll_number if a.student else "N/A",
            a.student.department if a.student else "N/A",
            a.student.cgpa if a.student else "N/A",
            a.opportunity.company_name if a.opportunity else "N/A",
            a.opportunity.title if a.opportunity else "N/A",
            a.current_status,
            a.match_score_at_apply,
            a.applied_at.strftime("%Y-%m-%d %H:%M") if a.applied_at else "",
        ])

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=placepath_applicants_export.csv"}
    )


# ============================================================================
# 5. STUDENT MANAGEMENT
# ============================================================================
@admin_bp.route("/students", methods=["GET"])
@login_required
@role_required("admin")
def list_students():
    """List all registered students with optional branch/search filters."""
    branch = request.args.get("department", "").strip().upper()
    search = request.args.get("search", "").strip()

    q = StudentProfile.query.join(User)
    if branch:
        q = q.filter(StudentProfile.department == branch)
    if search:
        like_str = f"%{search}%"
        q = q.filter(
            db.or_(
                StudentProfile.full_name.ilike(like_str),
                StudentProfile.roll_number.ilike(like_str),
                User.email.ilike(like_str),
            )
        )

    students = q.order_by(StudentProfile.cgpa.desc()).all()
    results = []
    for s in students:
        d = s.to_dict()
        d["email"] = s.user.email if s.user else None
        d["is_active"] = s.user.is_active if s.user else False
        d["skills_count"] = len(s.skills)
        d["verified_skills_count"] = sum(1 for sk in s.skills if sk.is_verified)
        d["applications_count"] = len(s.applications)
        results.append(d)

    return jsonify({
        "success": True,
        "data": results,
        "count": len(results),
        "message": "Students retrieved successfully."
    }), 200


@admin_bp.route("/students/<int:student_id>/status", methods=["PATCH"])
@login_required
@role_required("admin")
def toggle_student_status(student_id: int):
    """Activate or deactivate a student user account."""
    student = StudentProfile.query.get(student_id)
    if not student or not student.user:
        return jsonify({"success": False, "error": "NotFound", "message": "Student not found."}), 404

    data = request.get_json(silent=True) or {}
    if "is_active" in data:
        student.user.is_active = bool(data["is_active"])
    else:
        student.user.is_active = not student.user.is_active

    db.session.commit()
    return jsonify({
        "success": True,
        "data": {"student_id": student.id, "is_active": student.user.is_active},
        "message": f"Student account {'activated' if student.user.is_active else 'deactivated'}."
    }), 200


# ============================================================================
# 6. JOB ROLE CRUD & ROLE-REQUIRED SKILL MANAGEMENT
# ============================================================================
@admin_bp.route("/roles", methods=["GET"])
@login_required
@role_required("admin")
def list_job_roles():
    """List all job roles along with their weighted skill requirements."""
    roles = JobRole.query.order_by(JobRole.title.asc()).all()
    return jsonify({
        "success": True,
        "data": [r.to_dict(include_skills=True) for r in roles],
        "count": len(roles),
        "message": "Job roles retrieved successfully."
    }), 200


@admin_bp.route("/roles", methods=["POST"])
@login_required
@role_required("admin")
def create_job_role():
    """Create a new job role with optional initial required skills."""
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    category = str(data.get("category", "Software Engineering")).strip()
    description = str(data.get("description", "")).strip()
    avg_base_salary = str(data.get("avg_base_salary", "")).strip()
    min_exp = float(data.get("min_experience_years", 0.0))

    if not title:
        return jsonify({"success": False, "error": "ValidationError", "message": "Job role title is required."}), 400

    slug = str(data.get("slug") or title.lower().replace(" ", "-")).strip()
    if JobRole.query.filter(db.or_(JobRole.title.ilike(title), JobRole.slug == slug)).first():
        return jsonify({"success": False, "error": "ConflictError", "message": "Job role with this title or slug already exists."}), 409

    role = JobRole(
        title=title,
        slug=slug,
        category=category,
        description=description,
        min_experience_years=min_exp,
        avg_base_salary=avg_base_salary,
    )
    db.session.add(role)
    db.session.flush()

    for sk in data.get("required_skills", []):
        skill_id = sk.get("skill_id")
        if skill_id and Skill.query.get(skill_id):
            imp = sk.get("importance", "Important")
            mult = IMPORTANCE_MULTIPLIERS.get(imp, 2.0)
            db.session.add(RoleRequiredSkill(
                job_role_id=role.id,
                skill_id=skill_id,
                required_level=int(sk.get("required_level", 3)),
                weight=float(sk.get("weight", 1.0)),
                importance=imp,
                importance_multiplier=mult,
            ))

    db.session.commit()
    return jsonify({
        "success": True,
        "data": role.to_dict(include_skills=True),
        "message": f"Job role '{role.title}' created successfully."
    }), 201


@admin_bp.route("/roles/<int:role_id>", methods=["PUT"])
@login_required
@role_required("admin")
def update_job_role(role_id: int):
    """Update a job role's metadata."""
    role = JobRole.query.get(role_id)
    if not role:
        return jsonify({"success": False, "error": "NotFound", "message": "Job role not found."}), 404

    data = request.get_json(silent=True) or {}
    if "title" in data and str(data["title"]).strip():
        role.title = str(data["title"]).strip()
    if "category" in data:
        role.category = str(data["category"]).strip()
    if "description" in data:
        role.description = str(data["description"]).strip()
    if "avg_base_salary" in data:
        role.avg_base_salary = str(data["avg_base_salary"]).strip()
    if "min_experience_years" in data:
        role.min_experience_years = float(data["min_experience_years"])

    db.session.commit()
    return jsonify({
        "success": True,
        "data": role.to_dict(include_skills=True),
        "message": "Job role updated successfully."
    }), 200


@admin_bp.route("/roles/<int:role_id>", methods=["DELETE"])
@login_required
@role_required("admin")
def delete_job_role(role_id: int):
    """Delete a job role."""
    role = JobRole.query.get(role_id)
    if not role:
        return jsonify({"success": False, "error": "NotFound", "message": "Job role not found."}), 404

    db.session.delete(role)
    db.session.commit()
    return jsonify({"success": True, "message": "Job role deleted successfully."}), 200


@admin_bp.route("/roles/<int:role_id>/skills", methods=["POST"])
@login_required
@role_required("admin")
def upsert_role_required_skill(role_id: int):
    """Add or update a required skill on a job role."""
    role = JobRole.query.get(role_id)
    if not role:
        return jsonify({"success": False, "error": "NotFound", "message": "Job role not found."}), 404

    data = request.get_json(silent=True) or {}
    skill_id = data.get("skill_id")
    if not skill_id or not Skill.query.get(skill_id):
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    req_level = int(data.get("required_level", 3))
    weight = float(data.get("weight", 1.0))
    importance = data.get("importance", "Important")
    if importance not in IMPORTANCE_MULTIPLIERS:
        return jsonify({"success": False, "error": "ValidationError", "message": "Invalid importance level."}), 400

    mult = IMPORTANCE_MULTIPLIERS[importance]
    rrs = RoleRequiredSkill.query.filter_by(job_role_id=role_id, skill_id=skill_id).first()
    if rrs:
        rrs.required_level = req_level
        rrs.weight = weight
        rrs.importance = importance
        rrs.importance_multiplier = mult
    else:
        rrs = RoleRequiredSkill(
            job_role_id=role_id,
            skill_id=skill_id,
            required_level=req_level,
            weight=weight,
            importance=importance,
            importance_multiplier=mult,
        )
        db.session.add(rrs)

    db.session.commit()
    return jsonify({
        "success": True,
        "data": rrs.to_dict(),
        "message": "Role skill requirement saved."
    }), 200


@admin_bp.route("/roles/<int:role_id>/skills/<int:skill_id>", methods=["DELETE"])
@login_required
@role_required("admin")
def delete_role_required_skill(role_id: int, skill_id: int):
    """Remove a required skill from a job role."""
    rrs = RoleRequiredSkill.query.filter_by(job_role_id=role_id, skill_id=skill_id).first()
    if not rrs:
        return jsonify({"success": False, "error": "NotFound", "message": "Role skill requirement not found."}), 404

    db.session.delete(rrs)
    db.session.commit()
    return jsonify({"success": True, "message": "Role skill requirement removed."}), 200


# ============================================================================
# 7. SKILL PREREQUISITES MANAGEMENT
# ============================================================================
@admin_bp.route("/skills/<int:skill_id>/prerequisites", methods=["GET"])
@login_required
@role_required("admin")
def list_skill_prerequisites(skill_id: int):
    """List prerequisites for a skill."""
    skill = Skill.query.get(skill_id)
    if not skill:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    return jsonify({
        "success": True,
        "data": [p.to_dict() for p in skill.prerequisites],
        "message": "Prerequisites retrieved successfully."
    }), 200


@admin_bp.route("/skills/<int:skill_id>/prerequisites", methods=["POST"])
@login_required
@role_required("admin")
def add_skill_prerequisite(skill_id: int):
    """Add a prerequisite relationship between two skills."""
    data = request.get_json(silent=True) or {}
    prereq_id = data.get("prerequisite_skill_id")

    if not prereq_id:
        return jsonify({"success": False, "error": "ValidationError", "message": "prerequisite_skill_id is required."}), 400
    if int(prereq_id) == skill_id:
        return jsonify({"success": False, "error": "ValidationError", "message": "A skill cannot be a prerequisite of itself."}), 400
    if not Skill.query.get(skill_id) or not Skill.query.get(prereq_id):
        return jsonify({"success": False, "error": "NotFound", "message": "Skill or prerequisite skill not found."}), 404

    if SkillPrerequisite.query.filter_by(skill_id=skill_id, prerequisite_skill_id=prereq_id).first():
        return jsonify({"success": False, "error": "ConflictError", "message": "Prerequisite already exists."}), 409

    sp = SkillPrerequisite(skill_id=skill_id, prerequisite_skill_id=prereq_id)
    db.session.add(sp)
    db.session.commit()
    return jsonify({
        "success": True,
        "data": sp.to_dict(),
        "message": "Prerequisite added successfully."
    }), 201


@admin_bp.route("/skills/<int:skill_id>/prerequisites/<int:prereq_id>", methods=["DELETE"])
@login_required
@role_required("admin")
def delete_skill_prerequisite(skill_id: int, prereq_id: int):
    """Remove a prerequisite relationship."""
    sp = SkillPrerequisite.query.filter_by(skill_id=skill_id, prerequisite_skill_id=prereq_id).first()
    if not sp:
        return jsonify({"success": False, "error": "NotFound", "message": "Prerequisite link not found."}), 404

    db.session.delete(sp)
    db.session.commit()
    return jsonify({"success": True, "message": "Prerequisite removed successfully."}), 200


# ============================================================================
# 8. LEARNING RESOURCES CRUD
# ============================================================================
@admin_bp.route("/resources", methods=["GET"])
@login_required
@role_required("admin")
def list_learning_resources():
    """List all learning resources (optionally filtered by skill_id)."""
    skill_id = request.args.get("skill_id")
    q = LearningResource.query
    if skill_id:
        q = q.filter_by(skill_id=skill_id)
    resources = q.order_by(LearningResource.skill_id.asc()).all()
    return jsonify({
        "success": True,
        "data": [r.to_dict() for r in resources],
        "count": len(resources),
        "message": "Learning resources retrieved successfully."
    }), 200


@admin_bp.route("/resources", methods=["POST"])
@login_required
@role_required("admin")
def create_learning_resource():
    """Add a new learning resource for a skill."""
    data = request.get_json(silent=True) or {}
    skill_id = data.get("skill_id")
    title = str(data.get("title", "")).strip()
    url = str(data.get("url", "")).strip()

    if not skill_id or not title or not url:
        return jsonify({"success": False, "error": "ValidationError", "message": "skill_id, title, and url are required."}), 400
    if not Skill.query.get(skill_id):
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    lr = LearningResource(
        skill_id=skill_id,
        title=title,
        url=url,
        resource_type=data.get("resource_type", "Documentation"),
        estimated_hours=float(data.get("estimated_hours", 5.0)),
        difficulty_level=data.get("difficulty_level", "Beginner"),
        is_free=bool(data.get("is_free", True)),
    )
    db.session.add(lr)
    db.session.commit()
    return jsonify({
        "success": True,
        "data": lr.to_dict(),
        "message": "Learning resource added successfully."
    }), 201


@admin_bp.route("/resources/<int:resource_id>", methods=["DELETE"])
@login_required
@role_required("admin")
def delete_learning_resource(resource_id: int):
    """Delete a learning resource."""
    lr = LearningResource.query.get(resource_id)
    if not lr:
        return jsonify({"success": False, "error": "NotFound", "message": "Learning resource not found."}), 404

    db.session.delete(lr)
    db.session.commit()
    return jsonify({"success": True, "message": "Learning resource deleted."}), 200


# ============================================================================
# 9. QUIZ QUESTION MANAGEMENT
# ============================================================================
@admin_bp.route("/quizzes", methods=["GET"])
@admin_bp.route("/quizzes/questions", methods=["GET"])
@login_required
@role_required("admin")
def list_quiz_questions():
    """List all quiz questions with answers (Admin only)."""
    skill_id = request.args.get("skill_id")
    q = QuizQuestion.query
    if skill_id:
        q = q.filter_by(skill_id=skill_id)
    questions = q.order_by(QuizQuestion.skill_id.asc(), QuizQuestion.id.asc()).all()
    return jsonify({
        "success": True,
        "data": [item.to_dict(include_answer=True) for item in questions],
        "count": len(questions),
        "message": "Quiz questions retrieved successfully."
    }), 200


@admin_bp.route("/quizzes", methods=["POST"])
@admin_bp.route("/quizzes/questions", methods=["POST"])
@login_required
@role_required("admin")
def create_quiz_question():
    """Create a new quiz MCQ for a skill."""
    data = request.get_json(silent=True) or {}
    skill_id = data.get("skill_id")
    q_text = str(data.get("question_text", "")).strip()
    opt_a = str(data.get("option_a", "")).strip()
    opt_b = str(data.get("option_b", "")).strip()
    opt_c = str(data.get("option_c", "")).strip()
    opt_d = str(data.get("option_d", "")).strip()
    correct = str(data.get("correct_option", "")).strip().upper()

    if not all([skill_id, q_text, opt_a, opt_b, opt_c, opt_d]) or correct not in ("A", "B", "C", "D"):
        return jsonify({
            "success": False,
            "error": "ValidationError",
            "message": "skill_id, question_text, all 4 options, and valid correct_option (A/B/C/D) are required."
        }), 400

    if not Skill.query.get(skill_id):
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    qq = QuizQuestion(
        skill_id=skill_id,
        question_text=q_text,
        option_a=opt_a,
        option_b=opt_b,
        option_c=opt_c,
        option_d=opt_d,
        correct_option=correct,
        explanation=str(data.get("explanation", "")).strip(),
        difficulty=data.get("difficulty", "medium"),
        target_level=int(data.get("target_level", 3)),
    )
    db.session.add(qq)
    db.session.commit()
    return jsonify({
        "success": True,
        "data": qq.to_dict(include_answer=True),
        "message": "Quiz question created successfully."
    }), 201


@admin_bp.route("/quizzes/<int:question_id>", methods=["DELETE"])
@admin_bp.route("/quizzes/questions/<int:question_id>", methods=["DELETE"])
@login_required
@role_required("admin")
def delete_quiz_question(question_id: int):
    """Delete a quiz question."""
    qq = QuizQuestion.query.get(question_id)
    if not qq:
        return jsonify({"success": False, "error": "NotFound", "message": "Quiz question not found."}), 404

    db.session.delete(qq)
    db.session.commit()
    return jsonify({"success": True, "message": "Quiz question deleted."}), 200


@admin_bp.route("/quizzes/<int:question_id>", methods=["PUT"])
@admin_bp.route("/quizzes/questions/<int:question_id>", methods=["PUT"])
@login_required
@role_required("admin")
def update_quiz_question(question_id: int):
    """Update an existing quiz MCQ."""
    qq = QuizQuestion.query.get(question_id)
    if not qq:
        return jsonify({"success": False, "error": "NotFound", "message": "Quiz question not found."}), 404

    data = request.get_json(silent=True) or {}
    for field in ("question_text", "option_a", "option_b", "option_c", "option_d", "explanation", "difficulty"):
        if field in data:
            setattr(qq, field, str(data[field]).strip())
    if "correct_option" in data and str(data["correct_option"]).strip().upper() in ("A", "B", "C", "D"):
        qq.correct_option = str(data["correct_option"]).strip().upper()
    if "target_level" in data:
        qq.target_level = int(data["target_level"])
    if "skill_id" in data and Skill.query.get(data["skill_id"]):
        qq.skill_id = int(data["skill_id"])

    db.session.commit()
    return jsonify({"success": True, "data": qq.to_dict(include_answer=True), "message": "Quiz question updated."}), 200


@admin_bp.route("/resources/<int:resource_id>", methods=["PUT"])
@login_required
@role_required("admin")
def update_learning_resource(resource_id: int):
    """Update an existing learning resource."""
    lr = LearningResource.query.get(resource_id)
    if not lr:
        return jsonify({"success": False, "error": "NotFound", "message": "Learning resource not found."}), 404

    data = request.get_json(silent=True) or {}
    if "title" in data:
        lr.title = str(data["title"]).strip()
    if "url" in data:
        lr.url = str(data["url"]).strip()
    if "resource_type" in data:
        lr.resource_type = str(data["resource_type"]).strip()
    if "estimated_hours" in data:
        lr.estimated_hours = float(data["estimated_hours"])
    if "difficulty_level" in data:
        lr.difficulty_level = str(data["difficulty_level"]).strip()
    if "skill_id" in data and Skill.query.get(data["skill_id"]):
        lr.skill_id = int(data["skill_id"])

    db.session.commit()
    return jsonify({"success": True, "data": lr.to_dict(), "message": "Learning resource updated."}), 200


# ============================================================================
# 10. FRONTEND-ALIGNED ADMIN ALIASES (OPPORTUNITIES, APPLICATIONS, SKILLS, PREREQS)
# ============================================================================
@admin_bp.route("/opportunities", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_opportunities_proxy():
    from app.blueprints.opportunities.routes import list_opportunities, create_opportunity
    return list_opportunities() if request.method == "GET" else create_opportunity()


@admin_bp.route("/opportunities/<int:opp_id>", methods=["GET", "PUT", "DELETE"])
@login_required
@role_required("admin")
def admin_opportunity_detail_proxy(opp_id: int):
    from app.blueprints.opportunities.routes import get_opportunity_detail, update_opportunity, delete_opportunity
    if request.method == "GET":
        return get_opportunity_detail(opp_id)
    if request.method == "PUT":
        return update_opportunity(opp_id)
    return delete_opportunity(opp_id)


@admin_bp.route("/applications/<int:app_id>/status", methods=["PATCH", "PUT"])
@login_required
@role_required("admin")
def admin_application_status_proxy(app_id: int):
    from app.blueprints.applications.routes import update_application_status
    return update_application_status(app_id)


@admin_bp.route("/skills", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_skills_proxy():
    from app.blueprints.skills.routes import list_skills, create_skill
    return list_skills() if request.method == "GET" else create_skill()


@admin_bp.route("/skills/<int:skill_id>", methods=["GET", "PUT", "DELETE"])
@login_required
@role_required("admin")
def admin_skill_detail_proxy(skill_id: int):
    from app.blueprints.skills.routes import get_skill_detail, update_skill, delete_skill
    if request.method == "GET":
        return get_skill_detail(skill_id)
    if request.method == "PUT":
        return update_skill(skill_id)
    return delete_skill(skill_id)


@admin_bp.route("/skills/prerequisites", methods=["GET", "POST"])
@login_required
@role_required("admin")
def admin_all_prerequisites():
    if request.method == "GET":
        prereqs = SkillPrerequisite.query.all()
        return jsonify({
            "success": True,
            "data": [p.to_dict() for p in prereqs],
            "message": "Prerequisites retrieved."
        }), 200

    data = request.get_json(silent=True) or {}
    skill_id = data.get("skill_id")
    prereq_id = data.get("prerequisite_skill_id")
    if not skill_id or not prereq_id:
        return jsonify({"success": False, "error": "ValidationError", "message": "skill_id and prerequisite_skill_id required."}), 400
    if int(skill_id) == int(prereq_id):
        return jsonify({"success": False, "error": "ValidationError", "message": "A skill cannot be a prerequisite of itself."}), 400
    if SkillPrerequisite.query.filter_by(skill_id=skill_id, prerequisite_skill_id=prereq_id).first():
        return jsonify({"success": False, "error": "ConflictError", "message": "Prerequisite already exists."}), 409

    sp = SkillPrerequisite(skill_id=skill_id, prerequisite_skill_id=prereq_id)
    db.session.add(sp)
    db.session.commit()
    return jsonify({"success": True, "data": sp.to_dict(), "message": "Prerequisite added."}), 201


@admin_bp.route("/skills/prerequisites/<int:prereq_link_id>", methods=["DELETE"])
@login_required
@role_required("admin")
def admin_delete_prerequisite_by_id(prereq_link_id: int):
    sp = SkillPrerequisite.query.get(prereq_link_id)
    if not sp:
        return jsonify({"success": False, "error": "NotFound", "message": "Prerequisite not found."}), 404
    db.session.delete(sp)
    db.session.commit()
    return jsonify({"success": True, "message": "Prerequisite deleted."}), 200
