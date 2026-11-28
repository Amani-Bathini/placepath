from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import (
    Skill,
    QuizQuestion,
    QuizAttempt,
    StudentSkill,
    XPLog,
    utc_now,
)
from app.utils.auth import (
    login_required,
    role_required,
    get_current_student,
)

quiz_bp = Blueprint("quiz", __name__)


# ============================================================================
# 1. LIST SKILLS WITH AVAILABLE QUIZZES
# ============================================================================
@quiz_bp.route("", methods=["GET"])
@quiz_bp.route("/", methods=["GET"])
@quiz_bp.route("/skills", methods=["GET"])
@login_required
@role_required("student")
def list_quiz_skills():
    """Returns skills that have verification MCQs, along with student's pass status."""
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    skills_with_quizzes = Skill.query.join(QuizQuestion).group_by(Skill.id).all()

    student_skills_map = {ss.skill_id: ss for ss in student.skills}
    attempts = QuizAttempt.query.filter_by(student_id=student.id).all()
    passed_skill_ids = {a.skill_id for a in attempts if a.passed}
    best_scores = {}
    for a in attempts:
        best_scores[a.skill_id] = max(best_scores.get(a.skill_id, 0.0), a.score_percentage)

    results = []
    for skill in skills_with_quizzes:
        ss = student_skills_map.get(skill.id)
        q_count = len(skill.quiz_questions)
        results.append({
            "skill_id": skill.id,
            "skill_name": skill.name,
            "category": skill.category,
            "icon": skill.icon,
            "question_count": q_count,
            "total_questions": q_count,
            "is_verified": ss.is_verified if ss else False,
            "has_passed": skill.id in passed_skill_ids,
            "passed": skill.id in passed_skill_ids,
            "best_score": best_scores.get(skill.id),
            "student_proficiency": ss.proficiency_level if ss else 0,
        })

    return jsonify({
        "success": True,
        "data": results,
        "count": len(results),
        "message": "Quiz skills catalog retrieved successfully."
    }), 200


# ============================================================================
# 2. GET QUIZ QUESTIONS (WITHOUT CORRECT ANSWERS)
# ============================================================================
@quiz_bp.route("/<int:skill_id>", methods=["GET"])
@quiz_bp.route("/skill/<int:skill_id>", methods=["GET"])
@login_required
@role_required("student")
def get_quiz_questions(skill_id: int):
    """Fetches quiz questions for a skill without revealing correct answers."""
    skill = Skill.query.get(skill_id)
    if not skill:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    questions = QuizQuestion.query.filter_by(skill_id=skill.id).all()
    if not questions:
        return jsonify({"success": False, "error": "NotFound", "message": "No quiz questions available for this skill."}), 404

    return jsonify({
        "success": True,
        "data": {
            "skill_id": skill.id,
            "skill_name": skill.name,
            "category": skill.category,
            "passing_percentage": 70.0,
            "total_questions": len(questions),
            "questions": [q.to_dict(include_answer=False) for q in questions],
        },
        "message": f"Quiz for {skill.name} loaded."
    }), 200


# ============================================================================
# 3. SUBMIT QUIZ & VERIFY SKILL
# ============================================================================
@quiz_bp.route("/<int:skill_id>/submit", methods=["POST"])
@quiz_bp.route("/skill/<int:skill_id>/submit", methods=["POST"])
@login_required
@role_required("student")
def submit_quiz(skill_id: int):
    """
    Evaluates submitted answers, computes percentage score,
    updates skill verified status if score >= 70%, and records attempt.
    """
    student = get_current_student()
    if not student:
        return jsonify({"success": False, "error": "NotFound", "message": "Profile not found."}), 404

    skill = Skill.query.get(skill_id)
    if not skill:
        return jsonify({"success": False, "error": "NotFound", "message": "Skill not found."}), 404

    questions = QuizQuestion.query.filter_by(skill_id=skill.id).all()
    if not questions:
        return jsonify({"success": False, "error": "NotFound", "message": "No questions exist for this quiz."}), 404

    data = request.get_json(silent=True) or {}
    answers = data.get("answers", {})  # e.g. {"question_id": "A"}

    total = len(questions)
    correct_count = 0
    feedback = []

    for q in questions:
        user_ans = str(answers.get(str(q.id)) or answers.get(q.id) or "").strip().upper()
        is_correct = (user_ans == q.correct_option)
        if is_correct:
            correct_count += 1

        feedback.append({
            "question_id": q.id,
            "question_text": q.question_text,
            "selected_option": user_ans,
            "correct_option": q.correct_option,
            "is_correct": is_correct,
            "explanation": q.explanation,
        })

    score_pct = round((correct_count / float(total)) * 100.0, 2)
    passed = score_pct >= 70.0

    # Record attempt
    attempt = QuizAttempt(
        student_id=student.id,
        skill_id=skill.id,
        total_questions=total,
        correct_answers=correct_count,
        score_percentage=score_pct,
        passed=passed,
    )
    db.session.add(attempt)

    # If passed, upgrade StudentSkill to verified and bump proficiency
    if passed:
        student_skill = StudentSkill.query.filter_by(student_id=student.id, skill_id=skill.id).first()
        if student_skill:
            student_skill.is_verified = True
            student_skill.source = "quiz_verified"
            student_skill.verified_at = utc_now()
            if student_skill.proficiency_level < 3:
                student_skill.proficiency_level = 3
        else:
            student_skill = StudentSkill(
                student_id=student.id,
                skill_id=skill.id,
                proficiency_level=3,
                is_verified=True,
                source="quiz_verified",
                verified_at=utc_now(),
            )
            db.session.add(student_skill)

        # Award verification XP
        db.session.add(XPLog(
            student_id=student.id,
            activity_type="quiz_passed",
            points_earned=100,
            description=f"Passed verification quiz for {skill.name} ({score_pct}%)",
        ))
        student.xp_points += 100

    db.session.commit()

    return jsonify({
        "success": True,
        "data": {
            "skill_id": skill.id,
            "skill_name": skill.name,
            "total_questions": total,
            "correct_answers": correct_count,
            "score_percentage": score_pct,
            "passed": passed,
            "passing_mark": 70.0,
            "feedback": feedback,
        },
        "message": "Congratulations! Skill verified." if passed else f"Scored {score_pct}%. Passing threshold is 70%."
    }), 200
