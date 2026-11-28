import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from services.skill_engine import (
    calculate_skill_credit,
    classify_skill,
    calculate_priority,
    generate_explainable_reason,
    evaluate_skill_gap,
    IMPORTANCE_MULTIPLIERS,
)


def test_calculate_skill_credit_verified():
    """Test credit formula when skill is verified via quiz."""
    # student 3 / required 4 -> 0.75 * 1.0 = 0.75
    assert calculate_skill_credit(3, 4, is_verified=True) == 0.75

    # student 5 / required 4 -> min(5/4, 1.0) * 1.0 = 1.0
    assert calculate_skill_credit(5, 4, is_verified=True) == 1.0

    # student 0 (missing) -> 0.0
    assert calculate_skill_credit(0, 3, is_verified=True) == 0.0


def test_calculate_skill_credit_unverified():
    """Test 20% penalty applied when skill is self-reported (unverified)."""
    # student 4 / required 4 -> 1.0 * 0.8 = 0.8
    assert calculate_skill_credit(4, 4, is_verified=False) == 0.8

    # student 2 / required 4 -> 0.5 * 0.8 = 0.4
    assert calculate_skill_credit(2, 4, is_verified=False) == 0.4

    # student 0 -> 0.0
    assert calculate_skill_credit(0, 3, is_verified=False) == 0.0


def test_classify_skill():
    """Test exact classification thresholds: Acquired (>=0.9), Partially matched, Missing."""
    assert classify_skill(1.0) == "Acquired"
    assert classify_skill(0.9) == "Acquired"
    assert classify_skill(0.89) == "Partially matched"
    assert classify_skill(0.4) == "Partially matched"
    assert classify_skill(0.0) == "Missing"


def test_calculate_priority():
    """Test priority formula: weight * (1 - credit) * importance_multiplier."""
    # Critical multiplier = 3.0, weight = 2.0, credit = 0.5 -> 2.0 * 0.5 * 3.0 = 3.0
    assert calculate_priority(weight=2.0, credit=0.5, importance="Critical") == 3.0

    # Missing Critical skill (credit=0): 2.0 * 1.0 * 3.0 = 6.0
    assert calculate_priority(weight=2.0, credit=0.0, importance="Critical") == 6.0

    # Fully Acquired skill (credit=1.0): 2.0 * 0.0 * 3.0 = 0.0
    assert calculate_priority(weight=2.0, credit=1.0, importance="Critical") == 0.0

    # Important multiplier = 2.0, weight = 1.5, credit = 0.6 -> 1.5 * 0.4 * 2.0 = 1.2
    assert calculate_priority(weight=1.5, credit=0.6, importance="Important") == 1.2

    # Nice-to-have multiplier = 1.0, weight = 1.0, credit = 0.0 -> 1.0 * 1.0 * 1.0 = 1.0
    assert calculate_priority(weight=1.0, credit=0.0, importance="Nice-to-have") == 1.0


def test_overall_readiness_calculation():
    """
    Test overall readiness percentage: (sum(weight * credit) / sum(weight)) * 100.
    Skill 1 (Critical): wt=3.0, req=4, student=4 (verified) -> credit=1.0 -> weighted=3.0
    Skill 2 (Important): wt=2.0, req=3, student=3 (unverified) -> credit=0.8 -> weighted=1.6
    Skill 3 (Nice-to-have): wt=1.0, req=2, student=0 (missing) -> credit=0.0 -> weighted=0.0
    Total Weight = 6.0, Total Weighted = 4.6
    Readiness = (4.6 / 6.0) * 100 = 76.67%
    """
    required_skills = [
        {"skill_name": "Python", "required_level": 4, "weight": 3.0, "importance": "Critical"},
        {"skill_name": "SQL", "required_level": 3, "weight": 2.0, "importance": "Important"},
        {"skill_name": "Docker", "required_level": 2, "weight": 1.0, "importance": "Nice-to-have"},
    ]
    student_skills = {
        "Python": {"proficiency_level": 4, "is_verified": True},
        "SQL": {"proficiency_level": 3, "is_verified": False},
        # Docker is missing
    }

    result = evaluate_skill_gap(required_skills, student_skills)

    assert result["readiness_percentage"] == 76.67
    assert result["readiness_status"] == "Near Ready"
    assert result["total_weight"] == 6.0
    assert result["total_weighted_credit"] == 4.6
    assert result["acquired_skills_count"] == 1
    assert result["partially_matched_count"] == 1
    assert result["missing_skills_count"] == 1
    assert result["missing_critical_skills"] == []

    # Check that highest priority (Docker) is first in breakdown
    assert result["skills_breakdown"][0]["skill_name"] == "Docker"
    assert result["skills_breakdown"][0]["classification"] == "Missing"
    assert result["skills_breakdown"][0]["priority"] == 1.0


def test_critical_gap_triggers_preparation_status():
    """If a Critical skill is completely missing, readiness status cannot be 'Ready'."""
    required = [
        {"skill_name": "Python", "required_level": 4, "weight": 1.0, "importance": "Critical"},
        {"skill_name": "HTML/CSS", "required_level": 2, "weight": 4.0, "importance": "Important"},
    ]
    student = {
        # Python is missing (Critical)
        "HTML/CSS": {"proficiency_level": 4, "is_verified": True},
    }
    res = evaluate_skill_gap(required, student)
    assert "Python" in res["missing_critical_skills"]
    assert res["is_critical_gap"] is True
    # Even if mathematical percentage is 80%, status should not be 'Ready' because of missing critical skill
    assert res["readiness_status"] != "Ready"
