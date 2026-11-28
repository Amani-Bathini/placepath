"""
PlacePath - Study Plan Generator Service
Generates a prerequisite-aware weekly study schedule based on available weeks
and weekly hour commitment, respecting skill learning resource durations.
"""

from typing import Dict, List, Any
from services.roadmap import topological_sort_skills
from app.models import Skill, LearningResource


def generate_weekly_study_plan(
    deficit_skills: List[Dict[str, Any]],
    weeks: int = 6,
    hours_per_week: float = 10.0,
) -> Dict[str, Any]:
    """
    Allocates learning milestones across calendar weeks based on total study budget.
    """
    total_budget_hours = float(weeks) * float(hours_per_week)

    if not deficit_skills:
        return {
            "total_weeks": weeks,
            "hours_per_week": hours_per_week,
            "total_budget_hours": total_budget_hours,
            "planned_hours": 0.0,
            "weekly_schedule": [],
            "deferred_skills": [],
        }

    # Fetch skill objects
    skill_names = [d["skill_name"] for d in deficit_skills]
    skill_objs = Skill.query.filter(Skill.name.in_(skill_names)).all()
    skill_map = {s.name: s for s in skill_objs}

    # Topological ordering
    target_ids = [s.id for s in skill_objs]
    ordered_ids = topological_sort_skills(target_ids)

    weekly_schedule = [
        {"week": w, "allocated_hours": 0.0, "topics": []}
        for w in range(1, weeks + 1)
    ]
    deferred_skills = []
    current_week_idx = 0
    total_planned_hours = 0.0

    for sid in ordered_ids:
        skill = Skill.query.get(sid)
        if not skill:
            continue

        resources = [r.to_dict() for r in skill.learning_resources]
        skill_duration = sum(r["estimated_hours"] for r in resources) if resources else 8.0

        # Find deficit metadata
        deficit_meta = next(
            (d for d in deficit_skills if d["skill_name"].lower() == skill.name.lower()),
            {"priority": 1.0, "importance": "Important", "required_level": 3}
        )

        topic_entry = {
            "skill_id": skill.id,
            "skill_name": skill.name,
            "category": skill.category,
            "importance": deficit_meta.get("importance", "Important"),
            "target_level": deficit_meta.get("required_level", 3),
            "estimated_hours": skill_duration,
            "resources": resources,
        }

        # Check if skill fits in current week, else advance to next week
        placed = False
        while current_week_idx < weeks:
            week_curr = weekly_schedule[current_week_idx]
            remaining_in_week = hours_per_week - week_curr["allocated_hours"]

            # Place if week is empty or skill fits comfortably
            if len(week_curr["topics"]) == 0 or remaining_in_week >= (skill_duration * 0.5):
                week_curr["topics"].append(topic_entry)
                week_curr["allocated_hours"] = round(week_curr["allocated_hours"] + skill_duration, 1)
                total_planned_hours += skill_duration
                placed = True
                if week_curr["allocated_hours"] >= hours_per_week:
                    current_week_idx += 1
                break
            else:
                current_week_idx += 1

        if not placed:
            deferred_skills.append({
                **topic_entry,
                "reason": "Exceeds total time budget for selected duration. Recommended for subsequent study phase.",
            })

    return {
        "total_weeks": weeks,
        "hours_per_week": hours_per_week,
        "total_budget_hours": total_budget_hours,
        "total_planned_hours": round(total_planned_hours, 1),
        "total_topics_planned": sum(len(w["topics"]) for w in weekly_schedule),
        "total_topics_deferred": len(deferred_skills),
        "weekly_schedule": weekly_schedule,
        "deferred_skills": deferred_skills,
    }
