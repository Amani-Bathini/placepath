import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from app import create_app
from app.extensions import db
from app.models import User, StudentProfile, Skill


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()

        admin = User(email="admin@placepath.edu", role="admin")
        admin.set_password("Admin@123")
        db.session.add(admin)

        student_user = User(email="student@placepath.edu", role="student")
        student_user.set_password("Student@123")
        db.session.add(student_user)
        db.session.flush()

        profile = StudentProfile(
            user_id=student_user.id,
            full_name="Test Student",
            roll_number="21CSE101",
            department="CSE",
            graduation_year=2025,
            cgpa=8.6,
        )
        db.session.add(profile)

        py = Skill(name="Python", category="Programming")
        flask = Skill(name="Flask", category="Web")
        db.session.add_all([py, flask])
        db.session.commit()

        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login_admin(client):
    return client.post("/api/auth/login", json={"email": "admin@placepath.edu", "password": "Admin@123"})


def login_student(client):
    return client.post("/api/auth/login", json={"email": "student@placepath.edu", "password": "Student@123"})


def test_student_projects_and_certifications(client):
    """Test updating and retrieving student projects and certifications."""
    login_student(client)
    res = client.put("/api/student/profile", json={
        "projects": [
            {"title": "PlacePath", "tech_stack": "Flask, SQLAlchemy", "description": "Placement portal"}
        ],
        "certifications": [
            {"name": "AWS Cloud Practitioner", "issuer": "Amazon", "year": 2025}
        ]
    })
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert len(data["projects"]) == 1
    assert data["projects"][0]["title"] == "PlacePath"
    assert len(data["certifications"]) == 1
    assert data["certifications"][0]["name"] == "AWS Cloud Practitioner"


def test_admin_student_management(client):
    """Test admin listing students and toggling active status."""
    login_admin(client)
    res = client.get("/api/admin/students")
    assert res.status_code == 200
    students = res.get_json()["data"]
    assert len(students) == 1
    student_id = students[0]["id"]

    # Deactivate
    res_toggle = client.patch(f"/api/admin/students/{student_id}/status", json={"is_active": False})
    assert res_toggle.status_code == 200
    assert res_toggle.get_json()["data"]["is_active"] is False

    # Activate back
    res_toggle2 = client.patch(f"/api/admin/students/{student_id}/status", json={"is_active": True})
    assert res_toggle2.status_code == 200
    assert res_toggle2.get_json()["data"]["is_active"] is True


def test_admin_job_role_and_required_skills_crud(client):
    """Test job role CRUD and role-required skill management."""
    login_admin(client)
    skills = client.get("/api/skills").get_json()["data"]
    py_id = skills[0]["id"]

    # Create role
    res_create = client.post("/api/admin/roles", json={
        "title": "ML Engineer",
        "category": "AI",
        "avg_base_salary": "14 LPA",
        "required_skills": [{"skill_id": py_id, "required_level": 4, "weight": 3.0, "importance": "Critical"}]
    })
    assert res_create.status_code == 201
    role_id = res_create.get_json()["data"]["id"]

    # Update role
    res_upd = client.put(f"/api/admin/roles/{role_id}", json={"avg_base_salary": "16 LPA"})
    assert res_upd.status_code == 200
    assert res_upd.get_json()["data"]["avg_base_salary"] == "16 LPA"

    # Update role-required skill
    res_rskill = client.post(f"/api/admin/roles/{role_id}/skills", json={
        "skill_id": py_id, "required_level": 5, "weight": 3.5, "importance": "Critical"
    })
    assert res_rskill.status_code == 200
    assert res_rskill.get_json()["data"]["required_level"] == 5

    # Delete role-required skill
    res_del_rskill = client.delete(f"/api/admin/roles/{role_id}/skills/{py_id}")
    assert res_del_rskill.status_code == 200

    # Delete role
    res_del = client.delete(f"/api/admin/roles/{role_id}")
    assert res_del.status_code == 200


def test_admin_skills_and_prerequisites_crud(client):
    """Test skill PUT/DELETE and prerequisite links."""
    login_admin(client)
    res_new = client.post("/api/skills", json={"name": "FastAPI", "category": "Web"})
    assert res_new.status_code == 201
    fastapi_id = res_new.get_json()["data"]["id"]

    # Update skill
    res_upd = client.put(f"/api/skills/{fastapi_id}", json={"description": "Async Python web framework"})
    assert res_upd.status_code == 200
    assert res_upd.get_json()["data"]["description"] == "Async Python web framework"

    # Add prerequisite
    skills = client.get("/api/skills").get_json()["data"]
    py_id = next(s["id"] for s in skills if s["name"] == "Python")

    # Self-loop check
    res_self = client.post(f"/api/admin/skills/{fastapi_id}/prerequisites", json={"prerequisite_skill_id": fastapi_id})
    assert res_self.status_code == 400

    res_pre = client.post(f"/api/admin/skills/{fastapi_id}/prerequisites", json={"prerequisite_skill_id": py_id})
    assert res_pre.status_code == 201

    res_list_pre = client.get(f"/api/admin/skills/{fastapi_id}/prerequisites")
    assert res_list_pre.status_code == 200
    assert len(res_list_pre.get_json()["data"]) == 1

    res_del_pre = client.delete(f"/api/admin/skills/{fastapi_id}/prerequisites/{py_id}")
    assert res_del_pre.status_code == 200

    res_del_skill = client.delete(f"/api/skills/{fastapi_id}")
    assert res_del_skill.status_code == 200


def test_admin_resources_and_quiz_questions_crud(client):
    """Test learning resource and quiz question CRUD endpoints."""
    login_admin(client)
    skills = client.get("/api/skills").get_json()["data"]
    py_id = skills[0]["id"]

    # Learning resource
    res_lr = client.post("/api/admin/resources", json={
        "skill_id": py_id,
        "title": "Python Docs",
        "url": "https://docs.python.org",
        "estimated_hours": 10.0,
    })
    assert res_lr.status_code == 201
    lr_id = res_lr.get_json()["data"]["id"]
    assert len(client.get("/api/admin/resources").get_json()["data"]) == 1
    assert client.delete(f"/api/admin/resources/{lr_id}").status_code == 200

    # Quiz question
    res_qq = client.post("/api/admin/quizzes/questions", json={
        "skill_id": py_id,
        "question_text": "Which keyword defines a function in Python?",
        "option_a": "func",
        "option_b": "def",
        "option_c": "function",
        "option_d": "define",
        "correct_option": "B",
        "explanation": "def defines functions in Python."
    })
    assert res_qq.status_code == 201
    qq_id = res_qq.get_json()["data"]["id"]
    assert len(client.get("/api/admin/quizzes/questions").get_json()["data"]) == 1
    assert client.delete(f"/api/admin/quizzes/questions/{qq_id}").status_code == 200
