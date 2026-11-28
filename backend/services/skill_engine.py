"""
PlacePath - Explainable Skill-Gap Engine
Deterministic calculations based strictly on project formulas:
- Per-skill credit = min(student_level / required_level, 1.0) * (1.0 if verified else 0.8)
- Overall readiness = (sum(weight * credit) / sum(weight)) * 100
- Classification: Acquired (>= 0.9), Partially matched (0 < credit < 0.9), Missing (== 0)
- Priority = weight * (1 - credit) * importance_multiplier
"""

IMPORTANCE_MULTIPLIERS = {
    "Critical": 3.0,
    "Important": 2.0,
    "Nice-to-have": 1.0,
}
