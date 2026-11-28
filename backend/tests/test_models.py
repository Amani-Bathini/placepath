import sys
from pathlib import Path

# Add backend directory to sys.path so 'app' can be found regardless of how tests are invoked
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from datetime import timedelta
from app import create_app
from app.extensions import db
from app.models import (
    User,
    StudentProfile,
    Skill,
    SkillPrerequisite,
    JobRole,
    RoleRequiredSkill,
    StudentSkill,
    Opportunity,
    OpportunitySkill,
    Application,
    ApplicationStatusHistory,
    LearningResource,
    SkillProgress,
    QuizQuestion,
    QuizAttempt,
    Notification,
    XPLog,
    utc_now,
)


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_health_check(client):
    """Test that the /api/health endpoint returns 200 OK and valid JSON."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["status"] == "healthy"
    assert "version" in data


def test_user_password_hashing(app):
    """Test that passwords are properly hashed with Werkzeug and verified."""
    user = User(email="test@placepath.edu", role="student")
    user.set_password("SecurePassword@123")
    db.session.add(user)
    db.session.commit()

    assert user.password_hash != "SecurePassword@123"
    assert user.check_password("SecurePassword@123") is True
    assert user.check_password("WrongPassword") is False


def test_student_profile_relationship(app):
    """Test 1:1 relationship between User and StudentProfile with cascading delete."""
    user = User(email="student.test@placepath.edu", role="student")
    user.set_password("Student@123")
    db.session.add(user)
    db.session.commit()

    profile = StudentProfile(
        user_id=user.id,
        full_name="Test Student",
        roll_number="21CSE999",
        department="CSE",
        graduation_year=2025,
        cgpa=8.5,
    )
    db.session.add(profile)
    db.session.commit()

    assert user.student_profile.roll_number == "21CSE999"
    assert profile.user.email == "student.test@placepath.edu"

    # Test cascade delete
    db.session.delete(user)
    db.session.commit()
    assert StudentProfile.query.filter_by(roll_number="21CSE999").first() is None


def test_skill_and_prerequisites(app):
    """Test Skill and SkillPrerequisite foreign keys and unique constraints."""
    python = Skill(name="Python", category="Programming", description="Python language")
    flask = Skill(name="Flask", category="Web", description="Flask framework")
    db.session.add_all([python, flask])
    db.session.commit()

    prereq = SkillPrerequisite(skill_id=flask.id, prerequisite_skill_id=python.id)
    db.session.add(prereq)
    db.session.commit()

    assert len(flask.prerequisites) == 1
    assert flask.prerequisites[0].prerequisite_skill.name == "Python"
    assert len(python.is_prerequisite_for) == 1
    assert python.is_prerequisite_for[0].skill.name == "Flask"


def test_job_role_and_weighted_skills(app):
    """Test JobRole, RoleRequiredSkill weights and importance multipliers."""
    role = JobRole(title="Backend Developer", slug="backend-developer", category="Engineering")
    python = Skill(name="Python", category="Programming")
    db.session.add_all([role, python])
    db.session.commit()

    req = RoleRequiredSkill(
        job_role_id=role.id,
        skill_id=python.id,
        required_level=4,
        weight=3.0,
        importance="Critical",
        importance_multiplier=3.0,
    )
    db.session.add(req)
    db.session.commit()

    assert len(role.required_skills) == 1
    assert role.required_skills[0].skill.name == "Python"
    assert role.required_skills[0].weight == 3.0
    assert role.required_skills[0].importance_multiplier == 3.0


def test_opportunity_and_application_flow(app):
    """Test Opportunity creation, student application, and status history."""
    admin = User(email="admin@placepath.edu", role="admin")
    admin.set_password("Admin@123")
    student_user = User(email="applicant@placepath.edu", role="student")
    student_user.set_password("Student@123")
    db.session.add_all([admin, student_user])
    db.session.commit()

    profile = StudentProfile(
        user_id=student_user.id,
        full_name="Applicant One",
        roll_number="21IT100",
        department="IT",
        graduation_year=2025,
        cgpa=8.2,
    )
    db.session.add(profile)
    db.session.commit()

    opp = Opportunity(
        title="Software Intern",
        company_name="TechCorp",
        type="internship",
        location="Bengaluru",
        stipend_or_salary="₹30,000/mo",
        min_cgpa=7.0,
        allowed_branches="CSE,IT",
        graduation_years="2025",
        application_deadline=utc_now() + timedelta(days=10),
        description="Great internship opportunity",
        created_by_user_id=admin.id,
    )
    db.session.add(opp)
    db.session.commit()

    application = Application(
        opportunity_id=opp.id,
        student_id=profile.id,
        current_status="Applied",
        match_score_at_apply=85.0,
    )
    application.set_snapshot({"readiness": 85.0, "status": "Ready"})
    db.session.add(application)
    db.session.commit()

    history = ApplicationStatusHistory(
        application_id=application.id,
        status="Applied",
        remarks="Submitted online",
        changed_by_user_id=student_user.id,
    )
    db.session.add(history)
    db.session.commit()

    assert application.current_status == "Applied"
    assert application.get_snapshot()["readiness"] == 85.0
    assert len(application.status_history) == 1
    assert application.status_history[0].status == "Applied"
