"""
PlacePath - Explainable Skill-Gap Engine
Pure Python service providing deterministic, transparent, and audit-trailed calculations.
Reused across Opportunity Matching, Role Comparison, What-If Simulator, and Application Snapshots.

Exact Formula Specification:
1. Per-skill credit:
   credit = min(student_level / required_level, 1.0)
   If unverified: credit = credit * 0.8

2. Overall readiness percentage:
   readiness = (sum(weight * credit) / sum(weight)) * 100

3. Classification:
   - Acquired: credit >= 0.9
   - Partially matched: 0.0 < credit < 0.9
   - Missing: credit == 0.0

4. Learning priority:
   priority = weight * (1.0 - credit) * importance_multiplier
   Multipliers: Critical = 3.0, Important = 2.0, Nice-to-have = 1.0
"""

from typing import Dict, List, Any, Optional

IMPORTANCE_MULTIPLIERS = {
    "Critical": 3.0,
    "Important": 2.0,
    "Nice-to-have": 1.0,
}


def calculate_skill_credit(student_level: int, required_level: int, is_verified: bool) -> float:
    """
    Computes per-skill credit based on proficiency ratio and verification status.
    """
    if required_level <= 0:
        return 1.0
    if student_level <= 0:
        return 0.0

    raw_ratio = min(student_level / float(required_level), 1.0)
    multiplier = 1.0 if is_verified else 0.8
    return round(raw_ratio * multiplier, 4)


def classify_skill(credit: float) -> str:
    """Classifies matching status based on exact threshold rules."""
    if credit >= 0.9:
        return "Acquired"
    elif credit > 0.0:
        return "Partially matched"
    return "Missing"


def calculate_priority(weight: float, credit: float, importance: str) -> float:
    """Calculates learning deficit priority."""
    multiplier = IMPORTANCE_MULTIPLIERS.get(importance, 2.0)
    deficit = max(0.0, 1.0 - credit)
    return round(weight * deficit * multiplier, 4)


def generate_explainable_reason(
    skill_name: str,
    required_level: int,
    student_level: int,
    is_verified: bool,
    credit: float,
    classification: str,
    importance: str,
) -> str:
    """
    Generates human-understandable, audit-trailed explanation for the calculated credit and priority.
    """
    if classification == "Acquired":
        if is_verified:
            return (
                f"Full credit awarded for {skill_name}. Student demonstrates Level {student_level} "
                f"(requires Level {required_level}) with verified quiz credentials."
            )
        return (
            f"{skill_name} meets target Level {required_level} (Level {student_level} reported), "
            f"earning 80% maximum credit pending quiz verification."
        )

    elif classification == "Partially matched":
        gap = required_level - student_level
        if is_verified:
            return (
                f"{skill_name} is verified at Level {student_level}, but the role requires Level {required_level} "
                f"({gap} level deficit). Earning {round(credit * 100, 1)}% credit."
            )
        return (
            f"{skill_name} reported at Level {student_level} (requires Level {required_level}). "
            f"Credit is {round(credit * 100, 1)}% due to both level deficit and unverified status."
        )

    else:
        # Missing
        return (
            f"Missing {importance} skill: {skill_name} (Target Level {required_level}). "
            f"Contributes 0.0 credit and carries high learning priority."
        )


def evaluate_skill_gap(
    required_skills: List[Dict[str, Any]],
    student_skills: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluates student readiness against required skill criteria.

    :param required_skills: List of dicts with keys:
           - 'name' or 'skill_name': str
           - 'skill_id': int (optional)
           - 'required_level': int (1-5)
           - 'weight': float
           - 'importance': str ('Critical', 'Important', 'Nice-to-have')
    :param student_skills: Dict mapping skill_name (case-insensitive) to:
           - 'proficiency_level': int (1-5)
           - 'is_verified': bool
    :return: Complete explainable breakdown dictionary.
    """
    total_weight = 0.0
    total_weighted_credit = 0.0
    breakdown = []
    missing_critical = []
    acquired_count = 0
    partial_count = 0
    missing_count = 0

    # Normalize student skills map to lowercase for resilient matching
    normalized_student_skills = {
        k.strip().lower(): v for k, v in student_skills.items()
    }

    for req in required_skills:
        skill_name = req.get("name") or req.get("skill_name") or "Unknown"
        skill_id = req.get("skill_id")
        required_level = int(req.get("required_level", 3))
        weight = float(req.get("weight", 1.0))
        importance = req.get("importance", "Important")
        multiplier = req.get("importance_multiplier") or IMPORTANCE_MULTIPLIERS.get(importance, 2.0)

        # Lookup student proficiency
        student_data = normalized_student_skills.get(skill_name.strip().lower(), {})
        student_level = int(student_data.get("proficiency_level", 0))
        is_verified = bool(student_data.get("is_verified", False))

        credit = calculate_skill_credit(student_level, required_level, is_verified)
        classification = classify_skill(credit)
        weighted_contribution = round(weight * credit, 4)
        priority = calculate_priority(weight, credit, importance)

        reason = generate_explainable_reason(
            skill_name, required_level, student_level, is_verified, credit, classification, importance
        )

        total_weight += weight
        total_weighted_credit += weighted_contribution

        if classification == "Acquired":
            acquired_count += 1
        elif classification == "Partially matched":
            partial_count += 1
        else:
            missing_count += 1
            if importance == "Critical":
                missing_critical.append(skill_name)

        breakdown.append({
            "skill_id": skill_id,
            "skill_name": skill_name,
            "required_level": required_level,
            "student_level": student_level,
            "is_verified": is_verified,
            "credit": credit,
            "weight": weight,
            "importance": importance,
            "importance_multiplier": multiplier,
            "weighted_contribution": weighted_contribution,
            "classification": classification,
            "priority": priority,
            "reason": reason,
        })

    # Sort breakdown: highest priority first (skills that need the most attention)
    breakdown.sort(key=lambda x: x["priority"], reverse=True)

    readiness = 0.0
    if total_weight > 0.0:
        readiness = round((total_weighted_credit / total_weight) * 100.0, 2)

    # Determine readiness status tier
    if readiness >= 80.0 and len(missing_critical) == 0:
        readiness_status = "Ready"
    elif readiness >= 55.0:
        readiness_status = "Near Ready"
    else:
        readiness_status = "Needs Preparation"

    return {
        "readiness_percentage": readiness,
        "readiness_status": readiness_status,
        "total_weight": round(total_weight, 2),
        "total_weighted_credit": round(total_weighted_credit, 2),
        "total_skills_count": len(required_skills),
        "acquired_skills_count": acquired_count,
        "partially_matched_count": partial_count,
        "missing_skills_count": missing_count,
        "missing_critical_skills": missing_critical,
        "is_critical_gap": len(missing_critical) > 0,
        "skills_breakdown": breakdown,
    }
