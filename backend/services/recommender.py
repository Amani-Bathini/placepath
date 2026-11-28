"""
PlacePath - Recommender Service
Computes readiness across all Job Roles and Opportunities using the Explainable Skill-Gap Engine,
ranking them deterministically to identify the student's Best-Fit role and matching opportunities.
"""

from typing import Dict, List, Any
from app.models import JobRole, Opportunity, StudentProfile
from services.skill_engine import evaluate_skill_gap


def get_student_skills_dict(student_profile: StudentProfile) -> Dict[str, Dict[str, Any]]:
    """Helper to convert StudentProfile.skills into a dictionary for skill_engine."""
    skills_dict = {}
    for ss in student_profile.skills:
        if ss.skill:
            skills_dict[ss.skill.name] = {
                "proficiency_level": ss.proficiency_level,
                "is_verified": ss.is_verified,
                "source": ss.source,
            }
    return skills_dict


def compare_student_against_roles(student_profile: StudentProfile) -> Dict[str, Any]:
    """
    Evaluates student readiness against every Job Role in the database.
    Ranks roles by readiness percentage and returns explainable recommendations.
    """
    student_skills = get_student_skills_dict(student_profile)
    roles = JobRole.query.all()
    rankings = []

    for role in roles:
        req_skills = []
        for rrs in role.required_skills:
            if rrs.skill:
                req_skills.append({
                    "skill_id": rrs.skill.id,
                    "skill_name": rrs.skill.name,
                    "required_level": rrs.required_level,
                    "weight": rrs.weight,
                    "importance": rrs.importance,
                    "importance_multiplier": rrs.importance_multiplier,
                })

        gap_result = evaluate_skill_gap(req_skills, student_skills)

        rankings.append({
            "role_id": role.id,
            "role_title": role.title,
            "slug": role.slug,
            "category": role.category,
            "avg_base_salary": role.avg_base_salary,
            "readiness_percentage": gap_result["readiness_percentage"],
            "readiness_status": gap_result["readiness_status"],
            "acquired_count": gap_result["acquired_skills_count"],
            "missing_count": gap_result["missing_skills_count"],
            "missing_critical_skills": gap_result["missing_critical_skills"],
            "breakdown": gap_result["skills_breakdown"],
        })

    # Sort descending by readiness percentage
    rankings.sort(key=lambda r: r["readiness_percentage"], reverse=True)

    best_fit = rankings[0] if rankings else None
    explanation = ""
    if best_fit:
        explanation = (
            f"You are best suited for '{best_fit['role_title']}' with an explainable readiness score of "
            f"{best_fit['readiness_percentage']}%. You have acquired {best_fit['acquired_count']} "
            f"out of {len(best_fit['breakdown'])} required skills."
        )
        if best_fit["missing_critical_skills"]:
            explanation += f" Focus on closing critical gaps in: {', '.join(best_fit['missing_critical_skills'])}."

    return {
        "best_fit_role": best_fit,
        "recommendation_reason": explanation,
        "role_rankings": rankings,
    }


def evaluate_opportunity_matching(
    opportunity: Opportunity, student_profile: StudentProfile
) -> Dict[str, Any]:
    """
    Evaluates student readiness and eligibility for a specific Opportunity.
    Returns match percentage, eligibility status, and reasons.
    """
    student_skills = get_student_skills_dict(student_profile)

    req_skills = []
    for os in opportunity.required_skills:
        if os.skill:
            req_skills.append({
                "skill_id": os.skill.id,
                "skill_name": os.skill.name,
                "required_level": os.required_level,
                "weight": os.weight,
                "importance": os.importance,
                "importance_multiplier": os.importance_multiplier,
            })

    gap_result = evaluate_skill_gap(req_skills, student_skills)

    # Check hard eligibility criteria
    eligibility_issues = []

    # 1. CGPA Check
    if student_profile.cgpa < opportunity.min_cgpa:
        eligibility_issues.append(
            f"Your CGPA ({student_profile.cgpa}) is below the required minimum of {opportunity.min_cgpa}."
        )

    # 2. Branch Check
    allowed_branches = [b.strip().upper() for b in opportunity.allowed_branches.split(",") if b.strip()]
    if student_profile.department.upper() not in allowed_branches:
        eligibility_issues.append(
            f"Your department ({student_profile.department}) is not eligible. Allowed: {', '.join(allowed_branches)}."
        )

    # 3. Graduation Year Check
    allowed_years = [int(y.strip()) for y in opportunity.graduation_years.split(",") if y.strip().isdigit()]
    if student_profile.graduation_year not in allowed_years:
        eligibility_issues.append(
            f"Your graduation year ({student_profile.graduation_year}) does not match hiring cohort ({', '.join(map(str, allowed_years))})."
        )

    is_eligible = len(eligibility_issues) == 0

    return {
        "opportunity_id": opportunity.id,
        "opportunity_title": opportunity.title,
        "company_name": opportunity.company_name,
        "is_eligible": is_eligible,
        "eligibility_issues": eligibility_issues,
        "match_score": gap_result["readiness_percentage"],
        "readiness_status": gap_result["readiness_status"],
        "missing_critical_skills": gap_result["missing_critical_skills"],
        "skills_breakdown": gap_result["skills_breakdown"],
    }
