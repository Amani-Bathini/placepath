from flask import Blueprint, request, jsonify
from app.models import Opportunity, JobRole
from app.utils.auth import login_required, role_required, get_current_student
from app.services.skill_engine import evaluate_skill_gap
from app.services.recommender import get_student_skills_dict, compare_student_against_roles, evaluate_opportunity_matching

analysis_bp = Blueprint("analysis", __name__)


# ============================================================================
# 1. WHAT-IF READINESS SIMULATOR
# ============================================================================
@analysis_bp.route("/what-if", methods=["POST"])
@login_required
@role_required("student")
def what_if_simulator():
    """
    What-If Simulator: Accepts planned skills and proposed proficiency levels,
    calculates baseline vs simulated readiness, detects newly eligible opportunities,
    and returns immediate recalculated results without mutating the database profile.
    """
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Student profile not found."}), 404

    data = request.get_json(silent=True) or {}
    opportunity_id = data.get("opportunity_id")
    role_id = data.get("job_role_id") or data.get("role_id")
    simulated_inputs = data.get("simulated_skills", [])

    # 1. Base student skills
    base_skills = get_student_skills_dict(student)

    # 2. Simulated student skills (overlaid copy)
    simulated_skills = {k: dict(v) for k, v in base_skills.items()}

    from app.models import Skill
    for sim in simulated_inputs:
        sid = sim.get("skill_id")
        sname = sim.get("skill_name")
        target_prof = int(sim.get("proficiency_level", 3))
        is_ver = bool(sim.get("is_verified", True))

        skill_obj = None
        if sid:
            skill_obj = Skill.query.get(sid)
        elif sname:
            skill_obj = Skill.query.filter(Skill.name.ilike(sname.strip())).first()

        if skill_obj:
            simulated_skills[skill_obj.name] = {
                "proficiency_level": target_prof,
                "is_verified": is_ver,
                "source": "simulated",
            }

    # 3. Evaluate Target (Opportunity or Best-Fit Role)
    baseline_readiness = 0.0
    projected_readiness = 0.0
    target_title = ""

    if opportunity_id:
        opp = Opportunity.query.get(opportunity_id)
        if not opp:
            return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404
        target_title = f"{opp.title} at {opp.company_name}"
        req_skills = [
            {
                "skill_name": os.skill.name,
                "required_level": os.required_level,
                "weight": os.weight,
                "importance": os.importance,
                "importance_multiplier": os.importance_multiplier,
            }
            for os in opp.required_skills if os.skill
        ]
        base_res = evaluate_skill_gap(req_skills, base_skills)
        sim_res = evaluate_skill_gap(req_skills, simulated_skills)
        baseline_readiness = base_res["readiness_percentage"]
        projected_readiness = sim_res["readiness_percentage"]
        breakdown = sim_res["skills_breakdown"]
    else:
        # Evaluate for Best-Fit role
        roles_eval_base = compare_student_against_roles(student)
        best_role = roles_eval_base.get("best_fit_role")
        target_title = best_role["role_title"] if best_role else "Software Engineer"
        baseline_readiness = best_role["readiness_percentage"] if best_role else 0.0

        if best_role:
            role_obj = JobRole.query.get(best_role["role_id"])
            req_skills = [
                {
                    "skill_name": rrs.skill.name,
                    "required_level": rrs.required_level,
                    "weight": rrs.weight,
                    "importance": rrs.importance,
                    "importance_multiplier": rrs.importance_multiplier,
                }
                for rrs in role_obj.required_skills if rrs.skill
            ]
            sim_res = evaluate_skill_gap(req_skills, simulated_skills)
            projected_readiness = sim_res["readiness_percentage"]
            breakdown = sim_res["skills_breakdown"]
        else:
            projected_readiness = baseline_readiness
            breakdown = []

    delta = round(projected_readiness - baseline_readiness, 2)

    # 4. Check newly eligible opportunities
    newly_eligible = []
    all_opps = Opportunity.query.filter_by(status="open").all()
    for opp in all_opps:
        # Check if student was ineligible or below 75% before, but reaches >= 75% now
        opp_skills = [
            {
                "skill_name": os.skill.name,
                "required_level": os.required_level,
                "weight": os.weight,
                "importance": os.importance,
            }
            for os in opp.required_skills if os.skill
        ]
        b_score = evaluate_skill_gap(opp_skills, base_skills)["readiness_percentage"]
        s_score = evaluate_skill_gap(opp_skills, simulated_skills)["readiness_percentage"]

        if b_score < 75.0 and s_score >= 75.0:
            newly_eligible.append({
                "opportunity_id": opp.id,
                "title": opp.title,
                "company_name": opp.company_name,
                "previous_match": b_score,
                "new_match": s_score,
            })

    explanation = (
        f"Simulating these skills improves your readiness for {target_title} by +{delta}% "
        f"(from {baseline_readiness}% to {projected_readiness}%)."
    )
    if newly_eligible:
        explanation += f" You would become newly competitive for {len(newly_eligible)} opportunities!"

    return jsonify({
        "success": True,
        "data": {
            "target": target_title,
            "baseline_readiness": baseline_readiness,
            "simulated_readiness": projected_readiness,
            "readiness_delta": delta,
            "explanation": explanation,
            "newly_eligible_opportunities": newly_eligible,
            "simulated_breakdown": breakdown,
        },
        "message": "What-If simulation computed successfully."
    }), 200


# ============================================================================
# 2. ROLE COMPARISON & BEST-FIT RECOMMENDATIONS
# ============================================================================
@analysis_bp.route("/role-comparison", methods=["GET", "POST"])
@login_required
@role_required("student")
def role_comparison():
    """Returns side-by-side readiness scores across all job roles with radar metrics."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Student profile not found."}), 404

    comparison_data = compare_student_against_roles(student)

    # Radar chart formatting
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


# ============================================================================
# 3. EXPLAINABLE OPPORTUNITY GAP ANALYSIS
# ============================================================================
@analysis_bp.route("/opportunity/<int:opp_id>", methods=["GET"])
@login_required
@role_required("student")
def opportunity_analysis(opp_id: int):
    """Detailed explainable breakdown for a specific opportunity."""
    student = get_current_student()
    opp = Opportunity.query.get(opp_id)
    if not opp:
        return jsonify({"success": False, "error": "NotFound", "message": "Opportunity not found."}), 404

    eval_res = evaluate_opportunity_matching(opp, student)

    return jsonify({
        "success": True,
        "data": eval_res,
        "message": "Opportunity gap analysis computed successfully."
    }), 200
