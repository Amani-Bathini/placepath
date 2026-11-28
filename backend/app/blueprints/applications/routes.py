from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import (
    Application,
    ApplicationStatusHistory,
    StudentProfile,
    utc_now,
)
from app.utils.auth import (
    login_required,
    role_required,
    get_current_student,
    get_current_user,
)
from app.services.notifications import create_notification

applications_bp = Blueprint("applications", __name__)


# ============================================================================
# 1. LIST STUDENT APPLICATIONS
# ============================================================================
@applications_bp.route("", methods=["GET"])
@applications_bp.route("/", methods=["GET"])
@login_required
def list_applications():
    """
    Lists applications.
    For students: lists their own applications with timeline history.
    For admins: lists all applications.
    """
    user = get_current_user()
    if not user:
        return jsonify({"success": False, "error": "Unauthorized", "message": "Sign in required."}), 401

    if user.role == "student":
        student = user.student_profile
        if not student:
            return jsonify({"success": True, "data": []}), 200
        apps = Application.query.filter_by(student_id=student.id).order_by(Application.applied_at.desc()).all()
    else:
        # Admin view
        opp_id = request.args.get("opportunity_id")
        status_filter = request.args.get("status")
        q = Application.query
        if opp_id:
            q = q.filter_by(opportunity_id=opp_id)
        if status_filter:
            q = q.filter_by(current_status=status_filter)
        apps = q.order_by(Application.applied_at.desc()).all()

    return jsonify({
        "success": True,
        "data": [a.to_dict(include_history=True) for a in apps],
        "count": len(apps),
        "message": "Applications retrieved successfully."
    }), 200


# ============================================================================
# 2. APPLICATION DETAIL
# ============================================================================
@applications_bp.route("/<int:app_id>", methods=["GET"])
@login_required
def get_application_detail(app_id: int):
    """Retrieve full application details, status timeline, and stored snapshot."""
    user = get_current_user()
    app_record = Application.query.get(app_id)
    if not app_record:
        return jsonify({"success": False, "error": "NotFound", "message": "Application not found."}), 404

    # Security check: students can only see their own application
    if user.role == "student" and user.student_profile.id != app_record.student_id:
        return jsonify({"success": False, "error": "Forbidden", "message": "Access denied."}), 403

    return jsonify({
        "success": True,
        "data": app_record.to_dict(include_history=True, include_snapshot=True),
        "message": "Application details retrieved successfully."
    }), 200


# ============================================================================
# 3. APPLICATION AUTOPSY (FOR REJECTED APPLICATIONS)
# ============================================================================
@applications_bp.route("/<int:app_id>/autopsy", methods=["GET"])
@login_required
def get_application_autopsy(app_id: int):
    """
    Returns an Explainable Application Autopsy for rejected applications,
    analyzing the snapshot taken at application time to pinpoint missing skills
    and generate a recovery roadmap.
    """
    user = get_current_user()
    app_record = Application.query.get(app_id)
    if not app_record:
        return jsonify({"success": False, "error": "NotFound", "message": "Application not found."}), 404

    if user.role == "student" and user.student_profile.id != app_record.student_id:
        return jsonify({"success": False, "error": "Forbidden", "message": "Access denied."}), 403

    snapshot = app_record.get_snapshot()
    if not snapshot:
        return jsonify({
            "success": False,
            "error": "NoSnapshotError",
            "message": "No historical snapshot exists for this application.",
        }), 404

    missing_critical = snapshot.get("missing_critical_skills", [])
    breakdown = snapshot.get("skills_breakdown", [])

    # Identify primary rejection reasons based on snapshot data
    autopsy_reasons = []
    if missing_critical:
        for skill_name in missing_critical:
            autopsy_reasons.append(
                f"Critical skill blocker: '{skill_name}' was completely missing from your profile at application time."
            )

    for item in breakdown:
        if item.get("classification") == "Missing":
            if item.get("skill_name") not in missing_critical:
                autopsy_reasons.append(
                    f"Missing {item.get('importance', 'Important')} skill: '{item.get('skill_name')}' (Target Level {item.get('required_level', 3)})."
                )
        elif item.get("classification") == "Partially matched":
            autopsy_reasons.append(
                f"Level deficit in {item.get('skill_name')}: You had Level {item.get('student_level')} "
                f"versus required Level {item.get('required_level')}."
            )
        elif not item.get("is_verified") and item.get("classification") != "Missing":
            autopsy_reasons.append(
                f"Unverified skill: {item.get('skill_name')} was self-reported without quiz verification, "
                f"reducing match credit by 20%."
            )

    recommended_focus_skills = [
        item["skill_name"]
        for item in sorted(breakdown, key=lambda x: x.get("priority", 0.0), reverse=True)
        if item.get("classification") != "Acquired"
    ][:4]

    return jsonify({
        "success": True,
        "data": {
            "application_id": app_record.id,
            "opportunity_title": app_record.opportunity.title if app_record.opportunity else None,
            "company_name": app_record.opportunity.company_name if app_record.opportunity else None,
            "current_status": app_record.current_status,
            "match_score_at_apply": app_record.match_score_at_apply,
            "applied_at": app_record.applied_at.isoformat(),
            "snapshot_readiness": snapshot.get("readiness_percentage"),
            "autopsy_reasons": autopsy_reasons,
            "missing_critical_skills": missing_critical,
            "recommended_focus_skills": recommended_focus_skills,
            "full_snapshot": snapshot,
        },
        "message": "Application autopsy generated successfully."
    }), 200


# ============================================================================
# 4. ADMIN UPDATE APPLICATION STATUS
# ============================================================================
@applications_bp.route("/<int:app_id>/status", methods=["PATCH", "PUT"])
@login_required
@role_required("admin")
def update_application_status(app_id: int):
    """
    Updates the application status and inserts an immutable status history audit log.
    Valid statuses: 'Applied', 'Under Review', 'Shortlisted', 'Interview Scheduled', 'Selected', 'Rejected'
    """
    admin_user = get_current_user()
    app_record = Application.query.get(app_id)
    if not app_record:
        return jsonify({"success": False, "error": "NotFound", "message": "Application not found."}), 404

    data = request.get_json(silent=True) or {}
    new_status = data.get("status")
    remarks = data.get("remarks", "")

    valid_statuses = {
        "Applied",
        "Under Review",
        "Shortlisted",
        "Interview Scheduled",
        "Selected",
        "Rejected",
    }

    if not new_status or new_status not in valid_statuses:
        return jsonify({
            "success": False,
            "error": "ValidationError",
            "message": f"Invalid status. Must be one of: {', '.join(sorted(valid_statuses))}."
        }), 400

    old_status = app_record.current_status
    app_record.current_status = new_status
    app_record.updated_at = utc_now()

    # Append status history
    history = ApplicationStatusHistory(
        application_id=app_record.id,
        status=new_status,
        remarks=remarks or f"Status transitioned from {old_status} to {new_status}.",
        changed_by_user_id=admin_user.id if admin_user else None,
    )
    db.session.add(history)

    # Dispatch notification to student
    if app_record.student and app_record.student.user_id:
        create_notification(
            user_id=app_record.student.user_id,
            title=f"Application Update: {app_record.opportunity.company_name}",
            message=f"Your application status for {app_record.opportunity.title} is now '{new_status}'.",
            notification_type="status_update",
            action_url="/applications",
        )

    db.session.commit()

    return jsonify({
        "success": True,
        "data": app_record.to_dict(include_history=True),
        "message": f"Application status updated to '{new_status}' successfully."
    }), 200
