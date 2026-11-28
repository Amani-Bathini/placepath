import sys
from pathlib import Path
from datetime import timedelta

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from app import create_app
from app.extensions import db
from app.models import (
    User,
    StudentProfile,
    StudentSkill,
    Skill,
    SkillPrerequisite,
    JobRole,
    RoleRequiredSkill,
    Opportunity,
    OpportunitySkill,
    Application,
    QuizQuestion,
    LearningResource,
    Notification,
    utc_now,
)


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()

        # 1. Admin
        admin = User(email="admin@placepath.edu", role="admin")
        admin.set_password("Admin@123")
        db.session.add(admin)

        # 2. Student 1 (CSE, strong profile)
        u1 = User(email="student1@placepath.edu", role="student")
        u1.set_password("Student@123")
        db.session.add(u1)
        db.session.flush()

        p1 = StudentProfile(
            user_id=u1.id,
            full_name="Student One",
            roll_number="21CSE001",
            department="CSE",
            graduation_year=2025,
            cgpa=8.5,
            headline="Full Stack Aspirant",
            profile_completed_pct=75.0,
            xp_points=200,
            current_streak=3,
        )
        db.session.add(p1)

        # 3. Student 2 (ECE, lower CGPA for eligibility tests)
        u2 = User(email="student2@placepath.edu", role="student")
        u2.set_password("Student@123")
        db.session.add(u2)
        db.session.flush()

        p2 = StudentProfile(
            user_id=u2.id,
            full_name="Student Two",
            roll_number="22ECE002",
            department="ECE",
            graduation_year=2026,
            cgpa=6.5,
        )
        db.session.add(p2)

        # 4. Skills
        py = Skill(name="Python", category="Programming", description="Python")
        js = Skill(name="JavaScript", category="Programming", description="JS")
        docker = Skill(name="Docker", category="Cloud/DevOps", description="Docker")
        db.session.add_all([py, js, docker])
        db.session.flush()

        # Prerequisites: Docker requires Linux, Python requires nothing
        prereq = SkillPrerequisite(skill_id=docker.id, prerequisite_skill_id=py.id)
        db.session.add(prereq)

        # Student 1 skills: Python (Level 4, verified), JavaScript (Level 3, unverified)
        s1_py = StudentSkill(student_id=p1.id, skill_id=py.id, proficiency_level=4, is_verified=True, source="quiz_verified")
        s1_js = StudentSkill(student_id=p1.id, skill_id=js.id, proficiency_level=3, is_verified=False, source="self_reported")
        db.session.add_all([s1_py, s1_js])

        # 5. Role: Full Stack Developer
        role = JobRole(title="Full Stack Developer", slug="full-stack-developer", category="Software")
        db.session.add(role)
        db.session.flush()

        rrs1 = RoleRequiredSkill(job_role_id=role.id, skill_id=py.id, required_level=3, weight=2.0, importance="Critical", importance_multiplier=3.0)
        rrs2 = RoleRequiredSkill(job_role_id=role.id, skill_id=js.id, required_level=4, weight=2.0, importance="Critical", importance_multiplier=3.0)
        rrs3 = RoleRequiredSkill(job_role_id=role.id, skill_id=docker.id, required_level=2, weight=1.0, importance="Important", importance_multiplier=2.0)
        db.session.add_all([rrs1, rrs2, rrs3])

        # 6. Opportunity: TechCorp
        opp = Opportunity(
            title="SDE Intern",
            company_name="TechCorp",
            type="internship",
            job_role_id=role.id,
            description="Great opportunity",
            location="Bengaluru",
            stipend_or_salary="₹40,000/mo",
            min_cgpa=7.5,
            allowed_branches="CSE,IT",
            graduation_years="2025",
            application_deadline=utc_now() + timedelta(days=15),
            status="open",
            created_by_user_id=admin.id,
        )
        db.session.add(opp)
        db.session.flush()

        os1 = OpportunitySkill(opportunity_id=opp.id, skill_id=py.id, required_level=3, weight=2.0, importance="Critical", importance_multiplier=3.0)
        os2 = OpportunitySkill(opportunity_id=opp.id, skill_id=docker.id, required_level=2, weight=1.0, importance="Important", importance_multiplier=2.0)
        db.session.add_all([os1, os2])

        # 7. Learning resources
        lr = LearningResource(skill_id=docker.id, title="Docker Tutorial", url="https://docker.com", estimated_hours=6.0)
        db.session.add(lr)

        # 8. Quiz Questions for Python
        q1 = QuizQuestion(
            skill_id=py.id,
            question_text="What is the output of len([1, 2, 3])?",
            option_a="1", option_b="2", option_c="3", option_d="4",
            correct_option="C",
            explanation="The list has 3 elements.",
        )
        db.session.add(q1)

        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login_as(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


# ============================================================================
# TESTS
# ============================================================================
def test_student_profile_update(client):
    """Test updating student profile fields and recalculating completion."""
    login_as(client, "student1@placepath.edu", "Student@123")
    res = client.put("/api/student/profile", json={
        "headline": "Senior Full Stack Enthusiast",
        "bio": "Passionate about web architectures.",
        "phone": "+91 9988776655",
    })
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["headline"] == "Senior Full Stack Enthusiast"
    assert data["phone"] == "+91 9988776655"
    assert data["profile_completed_pct"] > 75.0


def test_student_skills_crud(client):
    """Test adding, listing, and removing a skill."""
    login_as(client, "student1@placepath.edu", "Student@123")

    # Add Docker skill
    res_add = client.post("/api/student/skills", json={
        "skill_name": "Docker",
        "proficiency_level": 3,
    })
    assert res_add.status_code == 200
    assert res_add.get_json()["data"]["proficiency_level"] == 3

    # List skills
    res_list = client.get("/api/student/skills")
    assert res_list.status_code == 200
    skill_names = [s["skill_name"] for s in res_list.get_json()["data"]]
    assert "Docker" in skill_names

    # Delete skill
    docker_skill_id = res_add.get_json()["data"]["skill_id"]
    res_del = client.delete(f"/api/student/skills/{docker_skill_id}")
    assert res_del.status_code == 200


def test_opportunity_flow_eligibility_and_apply(client):
    """Test opportunity listing, eligibility check, and application flow."""
    # 1. Eligible student (Student 1: CSE, CGPA 8.5)
    login_as(client, "student1@placepath.edu", "Student@123")
    res_list = client.get("/api/opportunities")
    assert res_list.status_code == 200
    opps = res_list.get_json()["data"]
    assert len(opps) == 1
    assert opps[0]["is_eligible"] is True
    assert opps[0]["student_match_score"] > 0.0

    # Apply
    opp_id = opps[0]["id"]
    res_apply = client.post(f"/api/opportunities/{opp_id}/apply")
    assert res_apply.status_code == 201
    app_data = res_apply.get_json()["data"]
    assert app_data["status"] == "Applied"

    # Duplicate apply rejection
    res_dup = client.post(f"/api/opportunities/{opp_id}/apply")
    assert res_dup.status_code == 409

    # 2. Ineligible student (Student 2: ECE, CGPA 6.5, drive requires CSE/IT & CGPA 7.5)
    client.post("/api/auth/logout")
    login_as(client, "student2@placepath.edu", "Student@123")
    res_ineligible_apply = client.post(f"/api/opportunities/{opp_id}/apply")
    assert res_ineligible_apply.status_code == 400
    data = res_ineligible_apply.get_json()
    assert data["error"] == "IneligibleError"


def test_application_autopsy(client):
    """Test explainable application autopsy on rejected application."""
    # 1. Student applies to opportunity
    login_as(client, "student1@placepath.edu", "Student@123")
    res_opps = client.get("/api/opportunities")
    opp_id = res_opps.get_json()["data"][0]["id"]
    res_apply = client.post(f"/api/opportunities/{opp_id}/apply")
    app_id = res_apply.get_json()["data"]["application_id"]

    # 2. Log in as Admin to reject the application
    client.post("/api/auth/logout")
    login_as(client, "admin@placepath.edu", "Admin@123")
    res_reject = client.patch(f"/api/applications/{app_id}/status", json={
        "status": "Rejected",
        "remarks": "Missing Docker proficiency at application time."
    })
    assert res_reject.status_code == 200

    # 3. Log in as student to view autopsy
    client.post("/api/auth/logout")
    login_as(client, "student1@placepath.edu", "Student@123")
    res_autopsy = client.get(f"/api/applications/{app_id}/autopsy")
    assert res_autopsy.status_code == 200
    autopsy = res_autopsy.get_json()["data"]
    assert autopsy["current_status"] == "Rejected"
    assert "snapshot_readiness" in autopsy
    assert len(autopsy["autopsy_reasons"]) > 0


def test_what_if_simulator(client):
    """Test What-If simulator endpoint calculating before/after delta."""
    login_as(client, "student1@placepath.edu", "Student@123")
    res = client.post("/api/analysis/what-if", json={
        "simulated_skills": [
            {"skill_name": "Docker", "proficiency_level": 4, "is_verified": True}
        ]
    })
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["simulated_readiness"] >= data["baseline_readiness"]
    assert data["readiness_delta"] >= 0.0
    assert "explanation" in data


def test_role_comparison(client):
    """Test side-by-side role ranking and Best-Fit recommendation."""
    login_as(client, "student1@placepath.edu", "Student@123")
    res = client.get("/api/analysis/role-comparison")
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert "best_fit_role" in data
    assert "role_rankings" in data
    assert "radar_chart" in data


def test_learning_roadmap(client):
    """Test roadmap endpoint returning topologically ordered steps."""
    login_as(client, "student1@placepath.edu", "Student@123")
    res = client.get("/api/roadmap")
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert "roadmap_steps" in data


def test_quiz_verification_submission(client):
    """Test quiz taking, grading, and automatic skill verification."""
    login_as(client, "student1@placepath.edu", "Student@123")

    # Get quiz for Python
    res_quiz = client.get("/api/quizzes/skills")
    assert res_quiz.status_code == 200
    py_skill = next(s for s in res_quiz.get_json()["data"] if s["skill_name"] == "Python")
    skill_id = py_skill["skill_id"]

    res_questions = client.get(f"/api/quizzes/{skill_id}")
    assert res_questions.status_code == 200
    questions = res_questions.get_json()["data"]["questions"]
    assert len(questions) == 1
    q_id = questions[0]["id"]

    # Submit correct answer (C)
    res_submit = client.post(f"/api/quizzes/{skill_id}/submit", json={
        "answers": {str(q_id): "C"}
    })
    assert res_submit.status_code == 200
    result = res_submit.get_json()["data"]
    assert result["score_percentage"] == 100.0
    assert result["passed"] is True


def test_admin_metrics_and_heatmap(client):
    """Test admin placement metrics and cohort skill-gap heatmap matrix."""
    login_as(client, "admin@placepath.edu", "Admin@123")

    # Metrics
    res_metrics = client.get("/api/admin/analytics/metrics")
    assert res_metrics.status_code == 200
    assert "placement_rate_pct" in res_metrics.get_json()["data"]

    # Heatmap
    res_heatmap = client.get("/api/admin/analytics/heatmap")
    assert res_heatmap.status_code == 200
    matrix = res_heatmap.get_json()["data"]["heatmap_matrix"]
    assert len(matrix) > 0
    assert "CSE_deficit_pct" in matrix[0]
    assert "IT_deficit_pct" in matrix[0]
    assert "ECE_deficit_pct" in matrix[0]
