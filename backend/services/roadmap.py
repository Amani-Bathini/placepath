"""
PlacePath - Learning Roadmap Service
Implements topological sorting over the SkillPrerequisite Directed Acyclic Graph (DAG)
and prioritizes learning based on explainable skill-gap deficit priority.
"""

from collections import defaultdict, deque
from typing import Dict, List, Any, Set
from app.models import Skill, SkillPrerequisite, LearningResource, SkillProgress


def build_prerequisite_graph() -> Dict[int, Set[int]]:
    """
    Builds an adjacency list of skill prerequisites.
    graph[skill_id] = {set of prerequisite_skill_ids that must be learned BEFORE skill_id}
    """
    graph = defaultdict(set)
    all_prereqs = SkillPrerequisite.query.all()
    for p in all_prereqs:
        graph[p.skill_id].add(p.prerequisite_skill_id)
    return graph


def topological_sort_skills(target_skill_ids: List[int]) -> List[int]:
    """
    Returns a topologically sorted list of skill IDs where all prerequisites
    appear strictly BEFORE the dependent skill.
    """
    prereq_graph = build_prerequisite_graph()

    # Find full dependency closure for target skills (using DFS/BFS)
    needed_skills: Set[int] = set()
    queue = deque(target_skill_ids)
    while queue:
        curr = queue.popleft()
        if curr not in needed_skills:
            needed_skills.add(curr)
            for prereq in prereq_graph.get(curr, set()):
                if prereq not in needed_skills:
                    queue.append(prereq)

    # In-degree count restricted to needed_skills
    in_degree = {sid: 0 for sid in needed_skills}
    subgraph = defaultdict(list)

    for sid in needed_skills:
        for prereq in prereq_graph.get(sid, set()):
            if prereq in needed_skills:
                # prereq -> sid
                subgraph[prereq].append(sid)
                in_degree[sid] += 1

    # Kahn's algorithm for topological sorting
    ready_queue = deque([sid for sid, deg in in_degree.items() if deg == 0])
    ordered_ids = []

    while ready_queue:
        curr = ready_queue.popleft()
        ordered_ids.append(curr)
        for neighbor in subgraph[curr]:
            in_degree[neighbor] -= 1
            if in_degree[neighbor] == 0:
                ready_queue.append(neighbor)

    # If cycle detected (unlikely in curated data), append remaining
    for sid in needed_skills:
        if sid not in ordered_ids:
            ordered_ids.append(sid)

    return ordered_ids


def generate_learning_roadmap(
    deficit_skills: List[Dict[str, Any]],
    student_id: int,
) -> Dict[str, Any]:
    """
    Constructs an actionable, step-by-step roadmap for all skills where student has a gap.
    Sorts by prerequisite order and prioritized urgency.
    """
    if not deficit_skills:
        return {
            "total_milestones": 0,
            "total_estimated_hours": 0.0,
            "roadmap_steps": [],
        }

    skill_name_to_deficit = {d["skill_name"].lower(): d for d in deficit_skills}
    target_skill_names = list(skill_name_to_deficit.keys())

    # Fetch skill entities from DB
    skills_in_db = Skill.query.all()
    name_to_skill = {s.name.lower(): s for s in skills_in_db}

    target_skill_ids = [
        name_to_skill[sname].id
        for sname in target_skill_names
        if sname in name_to_skill
    ]

    # Get topological ordering
    sorted_skill_ids = topological_sort_skills(target_skill_ids)

    # Fetch student's current progress
    progress_records = SkillProgress.query.filter_by(student_id=student_id).all()
    progress_map = {p.skill_id: p for p in progress_records}

    roadmap_steps = []
    total_hours = 0.0
    step_num = 1

    for sid in sorted_skill_ids:
        skill_obj = Skill.query.get(sid)
        if not skill_obj:
            continue

        deficit_info = skill_name_to_deficit.get(skill_obj.name.lower(), {})
        priority = deficit_info.get("priority", 1.0)
        required_level = deficit_info.get("required_level", 3)
        importance = deficit_info.get("importance", "Important")

        # Fetch resources
        resources = [r.to_dict() for r in skill_obj.learning_resources]
        step_hours = sum(r["estimated_hours"] for r in resources) if resources else 8.0
        total_hours += step_hours

        # Fetch progress status
        prog = progress_map.get(sid)
        status = prog.status if prog else "not_started"
        hours_spent = prog.hours_spent if prog else 0.0

        roadmap_steps.append({
            "step": step_num,
            "skill_id": skill_obj.id,
            "skill_name": skill_obj.name,
            "category": skill_obj.category,
            "icon": skill_obj.icon,
            "importance": importance,
            "priority": priority,
            "target_level": required_level,
            "estimated_hours": round(step_hours, 1),
            "hours_spent": hours_spent,
            "status": status,
            "prerequisites": [
                p.prerequisite_skill.name for p in skill_obj.prerequisites
            ],
            "resources": resources,
        })
        step_num += 1

    return {
        "total_milestones": len(roadmap_steps),
        "total_estimated_hours": round(total_hours, 1),
        "roadmap_steps": roadmap_steps,
    }
