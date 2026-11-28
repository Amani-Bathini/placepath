from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, session
from app.extensions import db
from app.models import (
    Opportunity,
    OpportunitySkill,
    Application,
    ApplicationStatusHistory,
    Skill,
    JobRole,
    XPLog,
    utc_now,
)
from app.utils.auth import (
    login_required,
    role_required,
    get_current_student,
    get_current_user,
)
from app.services.recommender import evaluate_opportunity_matching
from app.services.notifications import create_notification

opportunities_bp = Blueprint("opportunities", __name__)


# ============================================================================
# 1. LIST OPPORTUNITIES (WITH DYNAMIC STUDENT MATCHING & FILTERS)
# ============================================================================
@opportunities_bp.route("", methods=["GET"])
@opportunities_bp.route("/", methods=["GET"])
def list_opportunities():
    """
    Search and filter opportunities.
    For logged-in students, dynamically computes explainable match percentage and eligibility.
    """
    query_param = request.args.get("search", "").strip()
    opp_type = request.args.get("type", "").strip().lower()
    min_cgpa_param = request.args.get("min_cgpa")
    status_param = request.args.get("status", "open").strip().lower()

    q = Opportunity.query

    if status_param in ("open", "closed"):
        q = q.filter(Opportunity.status == status_param)

    if opp_type in ("placement", "internship"):
        q = q.filter(Opportunity.type == opp_type)

    if query_param:
        search_filter = f"%{query_param}%"
        q = q.filter(
            db.or_(
                Opportunity.title.ilike(search_filter),
                Opportunity.company_name.ilike(search_filter),
                Opportunity.location.ilike(search_filter),
            )
        )

    if min_cgpa_param:
        try:
            val = float(min_cgpa_param)
            q = q.filter(Opportunity.min_cgpa <= val)
        except (ValueError, TypeError):
            pass

    opportunities = q.order_by(Opportunity.application_deadline.asc()).all()

    student = get_current_student()
    applied_opp_ids = set()
    if student:
        applied_apps = Application.query.filter_by(student_id=student.id).all()
        applied_opp_ids = {a.opportunity_id for a in applied_apps}

    results = []
    for opp in opportunities:
        item = opp.to_dict(include_skills=True)

        if student:
            eval_res = evaluate_opportunity_matching(opp, student)
            item["student_match_score"] = eval_res["match_score"]
            item["readiness_status"] = eval_res["readiness_status"]
            item["is_eligible"] = eval_res["is_eligible"]
            item["eligibility_issues"] = eval_res["eligibility_issues"]
            item["already_applied"] = opp.id in applied_opp_ids
        else:
            item["student_match_score"] = None
            item["is_eligible"] = True
            item["already_applied"] = False

        results.append(item)

    # If student is logged in, sort primarily by match score
    if student:
        results.sort(key=lambda x: (x["student_match_score"] or 0), reverse=True)

    return jsonify({
        "success": True,
        "data": results,
        "count": len(results),
        "message": "Opportunities retrieved successfully."
    }), 200


# ============================================================================
# 2. OPPORTUNITY DETAILS & CRITERIA
# ============================================================================
@opportunities_bp.route("/<int:opp_id>", methods=["GET"])
def get_opportunity_detail(opp_id: int):
    """Retrieve complete opportunity details, required skill weights, and student eligibility."""
    opp = Opportunity.query.get(opp_id)
    if not opp:
        return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404

    data = opp.to_dict(include_skills=True)
    student = get_current_student()

    if student:
        eval_res = evaluate_opportunity_matching(opp, student)
        data["student_match"] = {
            "match_score": eval_res["match_score"],
            "readiness_status": eval_res["readiness_status"],
            "is_eligible": eval_res["is_eligible"],
            "eligibility_issues": eval_res["eligibility_issues"],
            "missing_critical_skills": eval_res["missing_critical_skills"],
            "skills_breakdown": eval_res["skills_breakdown"],
        }
        existing_app = Application.query.filter_by(student_id=student.id, opportunity_id=opp.id).first()
        data["application_status"] = existing_app.current_status if existing_app else None
    else:
        data["student_match"] = None
        data["application_status"] = None

    return jsonify({
        "success": True,
        "data": data,
        "message": "Opportunity details retrieved successfully."
    }), 200


# ============================================================================
# 3. APPLY TO OPPORTUNITY (APPLICATION ENGINE & SNAPSHOT PERSISTENCE)
# ============================================================================
@opportunities_bp.route("/<int:opp_id>/apply", methods=["POST"])
@login_required
@role_required("student")
def apply_to_opportunity(opp_id: int):
    """
    Submits application for a drive with strict deadline & eligibility verification,
    computing and persisting the application-time skill-gap snapshot.
    """
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Student profile not found."}), 404

    opp = Opportunity.query.get(opp_id)
    if not opp:
        return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404

    now = datetime.now(timezone.utc)

    # 1. Deadline check
    opp_deadline = opp.application_deadline
    if opp_deadline.tzinfo is None:
        opp_deadline = opp_deadline.replace(tzinfo=timezone.utc)

    if now > opp_deadline or opp.status == "closed":
        return jsonify({
            "success": False,
            "error": "DeadlinePassedError",
            "message": f"Applications for {opp.company_name} closed on {opp.application_deadline.strftime('%Y-%m-%d %H:%M UTC')}."
        }), 400

    # 2. Duplicate application check
    existing_app = Application.query.filter_by(student_id=student.id, opportunity_id=opp.id).first()
    if existing_app:
        return jsonify({
            "success": False,
            "error": "DuplicateApplicationError",
            "message": f"You have already applied for this role. Current status: '{existing_app.current_status}'."
        }), 409

    # 3. Eligibility Verification
    eval_res = evaluate_opportunity_matching(opp, student)
    if not eval_res["is_eligible"]:
        return jsonify({
            "success": False,
            "error": "IneligibleError",
            "message": "You do not meet the minimum eligibility requirements for this drive.",
            "details": eval_res["eligibility_issues"]
        }), 400

    # 4. Compute and persist Application Snapshot
    snapshot_data = {
        "applied_at": now.isoformat(),
        "readiness_percentage": eval_res["match_score"],
        "readiness_status": eval_res["readiness_status"],
        "cgpa_at_apply": student.cgpa,
        "department": student.department,
        "graduation_year": student.graduation_year,
        "missing_critical_skills": eval_res["missing_critical_skills"],
        "skills_breakdown": eval_res["skills_breakdown"],
    }

    application = Application(
        opportunity_id=opp.id,
        student_id=student.id,
        current_status="Applied",
        match_score_at_apply=eval_res["match_score"],
    )
    application.set_snapshot(snapshot_data)
    db.session.add(application)
    db.session.flush()

    # 5. Insert initial status history
    history = ApplicationStatusHistory(
        application_id=application.id,
        status="Applied",
        remarks="Application submitted online through PlacePath portal.",
        changed_by_user_id=student.user_id,
    )
    db.session.add(history)

    # 6. Award application submission XP
    db.session.add(XPLog(
        student_id=student.id,
        activity_type="application_submitted",
        points_earned=30,
        description=f"Applied for {opp.title} at {opp.company_name}",
    ))
    student.xp_points += 30

    # 7. Create in-app notification
    create_notification(
        user_id=student.user_id,
        title="Application Submitted",
        message=f"Your application for {opp.title} at {opp.company_name} was received successfully.",
        notification_type="status_update",
        action_url="/applications",
    )

    db.session.commit()

    return jsonify({
        "success": True,
        "data": {
            "application_id": application.id,
            "opportunity_id": opp.id,
            "status": application.current_status,
            "match_score_at_apply": application.match_score_at_apply,
            "applied_at": application.applied_at.isoformat(),
        },
        "message": f"Successfully applied for {opp.title} at {opp.company_name}!"
    }), 201


# ============================================================================
# 4. ADMIN OPPORTUNITY CRUD
# ============================================================================
@opportunities_bp.route("", methods=["POST"])
@opportunities_bp.route("/", methods=["POST"])
@login_required
@role_required("admin")
def create_opportunity():
    """Create a new job/internship opportunity with required skill weights (Admin only)."""
    admin_user = get_current_user()
    data = request.get_json(silent=True) or {}

    title = str(data.get("title", "")).strip()
    company_name = str(data.get("company_name", "")).strip()
    opp_type = str(data.get("type", "placement")).strip().lower()
    description = str(data.get("description", "")).strip()
    location = str(data.get("location", "")).strip()
    stipend = str(data.get("stipend_or_salary", "")).strip()
    deadline_str = data.get("application_deadline")

    if not title or not company_name or not description or not deadline_str:
        return jsonify({"success": False, "error": "ValidationError", "message": "Missing required fields."}), 400

    try:
        deadline = datetime.fromisoformat(deadline_str.replace("Z", "+00:00"))
    except ValueError:
        return jsonify({"success": False, "error": "ValidationError", "message": "Invalid deadline format. Use ISO format."}), 400

    job_role_id = data.get("job_role_id")
    min_cgpa = float(data.get("min_cgpa", 0.0))
    allowed_branches = data.get("allowed_branches", "CSE,IT,ECE")
    if isinstance(allowed_branches, list):
        allowed_branches = ",".join(allowed_branches)
    graduation_years = data.get("graduation_years", "2025,2026")
    if isinstance(graduation_years, list):
        graduation_years = ",".join(map(str, graduation_years))

    opp = Opportunity(
        title=title,
        company_name=company_name,
        type=opp_type,
        job_role_id=job_role_id,
        description=description,
        location=location or "Remote",
        stipend_or_salary=stipend or "Competitive",
        min_cgpa=min_cgpa,
        allowed_branches=allowed_branches,
        graduation_years=graduation_years,
        application_deadline=deadline,
        status="open",
        created_by_user_id=admin_user.id if admin_user else None,
    )
    db.session.add(opp)
    db.session.flush()

    # Attach required skills
    skills_input = data.get("skills", [])
    for sk in skills_input:
        skill_id = sk.get("skill_id")
        if skill_id:
            os_obj = OpportunitySkill(
                opportunity_id=opp.id,
                skill_id=skill_id,
                required_level=int(sk.get("required_level", 3)),
                weight=float(sk.get("weight", 1.0)),
                importance=sk.get("importance", "Important"),
                importance_multiplier=float(sk.get("importance_multiplier", 2.0)),
            )
            db.session.add(os_obj)

    db.session.commit()

    return jsonify({
        "success": True,
        "data": opp.to_dict(include_skills=True),
        "message": f"Opportunity for '{opp.company_name}' created successfully."
    }), 201


@opportunities_bp.route("/<int:opp_id>", methods=["PUT"])
@login_required
@role_required("admin")
def update_opportunity(opp_id: int):
    """Update opportunity details (Admin only)."""
    opp = Opportunity.query.get(opp_id)
    if not opp:
        return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404

    data = request.get_json(silent=True) or {}
    if "title" in data:
        opp.title = str(data["title"]).strip()
    if "company_name" in data:
        opp.company_name = str(data["company_name"]).strip()
    if "status" in data and data["status"] in ("open", "closed"):
        opp.status = data["status"]
    if "min_cgpa" in data:
        opp.min_cgpa = float(data["min_cgpa"])
    if "stipend_or_salary" in data:
        opp.stipend_or_salary = str(data["stipend_or_salary"]).strip()
    if "location" in data:
        opp.location = str(data["location"]).strip()
    if "description" in data:
        opp.description = str(data["description"]).strip()

    db.session.commit()

    return jsonify({
        "success": True,
        "data": opp.to_dict(include_skills=True),
        "message": "Opportunity updated successfully."
    }), 200


@opportunities_bp.route("/<int:opp_id>", methods=["DELETE"])
@login_required
@role_required("admin")
def delete_opportunity(opp_id: int):
    """Delete an opportunity (Admin only)."""
    opp = Opportunity.query.get(opp_id)
    if not opp:
        return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404

    db.session.delete(opp)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Opportunity deleted successfully."
    }), 200
