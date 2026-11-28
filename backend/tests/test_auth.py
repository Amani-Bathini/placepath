import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from app import create_app
from app.extensions import db
from app.models import User, StudentProfile
from app.utils.auth import login_required, role_required
from flask import jsonify


@pytest.fixture
def app():
    app = create_app("testing")

    # Add a mock admin-only route and student-only route for testing RBAC decorators
    @app.route("/api/test-admin-only", methods=["GET"])
    @login_required
    @role_required("admin")
    def test_admin_only():
        return jsonify({"success": True, "message": "Admin area accessed."}), 200

    @app.route("/api/test-student-only", methods=["GET"])
    @login_required
    @role_required("student")
    def test_student_only():
        return jsonify({"success": True, "message": "Student area accessed."}), 200

    with app.app_context():
        db.create_all()

        # Seed admin
        admin = User(email="admin@placepath.edu", role="admin", is_active=True)
        admin.set_password("Admin@123")
        db.session.add(admin)

        # Seed an existing student for collision testing
        student = User(email="existing@placepath.edu", role="student", is_active=True)
        student.set_password("Student@123")
        db.session.add(student)
        db.session.flush()

        profile = StudentProfile(
            user_id=student.id,
            full_name="Existing Student",
            roll_number="21CSE001",
            department="CSE",
            graduation_year=2025,
            cgpa=8.5,
        )
        db.session.add(profile)
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


# ============================================================================
# 1. CSRF ENDPOINT TESTS
# ============================================================================
def test_csrf_token_endpoint(client):
    """Verify that CSRF token endpoint returns 200 and a non-empty token."""
    response = client.get("/api/auth/csrf")
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert "csrf_token" in data["data"]
    assert len(data["data"]["csrf_token"]) > 10

    # Also test /api/v1 prefix alias
    v1_response = client.get("/api/v1/auth/csrf")
    assert v1_response.status_code == 200


# ============================================================================
# 2. STUDENT REGISTRATION TESTS
# ============================================================================
def test_student_registration_success(client):
    """Test successful student registration, profile creation, and auto-login."""
    payload = {
        "full_name": "Kabir Das",
        "email": "kabir.das@placepath.edu",
        "roll_number": "22IT099",
        "branch": "IT",
        "graduation_year": 2026,
        "cgpa": 8.75,
        "password": "StrongPassword@123",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    data = response.get_json()
    assert data["success"] is True
    assert data["data"]["user"]["email"] == "kabir.das@placepath.edu"
    assert data["data"]["user"]["roll_number"] == "22IT099"
    assert data["data"]["user"]["department"] == "IT"
    assert data["data"]["user"]["profile_completed_pct"] > 0
    assert data["data"]["redirect_to"] == "/student/dashboard"

    # Verify session is established
    with client.session_transaction() as sess:
        assert sess.get("user_id") is not None
        assert sess.get("role") == "student"


def test_registration_validation_errors(client):
    """Test comprehensive input validation for student registration."""
    # Test invalid email and short password
    payload = {
        "full_name": "A",
        "email": "not-an-email",
        "roll_number": "",
        "branch": "INVALID_DEPT",
        "graduation_year": 2050,
        "cgpa": 12.5,
        "password": "short",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data["success"] is False
    assert data["error"] == "ValidationError"
    fields_with_errors = [d["field"] for d in data["details"]]
    assert "full_name" in fields_with_errors
    assert "email" in fields_with_errors
    assert "roll_number" in fields_with_errors
    assert "branch" in fields_with_errors
    assert "graduation_year" in fields_with_errors
    assert "cgpa" in fields_with_errors
    assert "password" in fields_with_errors


def test_registration_duplicate_email(client):
    """Test rejection when email is already registered."""
    payload = {
        "full_name": "Another Student",
        "email": "existing@placepath.edu",  # Duplicate email
        "roll_number": "22ECE050",
        "branch": "ECE",
        "graduation_year": 2026,
        "cgpa": 8.0,
        "password": "Password@123",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data["success"] is False
    assert any(d["field"] == "email" for d in data["details"])


def test_registration_duplicate_roll_number(client):
    """Test rejection when roll number is already registered."""
    payload = {
        "full_name": "Duplicate Roll Student",
        "email": "new.unique.email@placepath.edu",
        "roll_number": "21CSE001",  # Duplicate roll number
        "branch": "CSE",
        "graduation_year": 2025,
        "cgpa": 7.5,
        "password": "Password@123",
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data["success"] is False
    assert any(d["field"] == "roll_number" for d in data["details"])


# ============================================================================
# 3. LOGIN & LOGOUT TESTS
# ============================================================================
def test_student_login_success(client):
    """Test student login and redirect resolution."""
    response = client.post("/api/auth/login", json={
        "email": "existing@placepath.edu",
        "password": "Student@123"
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["data"]["user"]["role"] == "student"
    assert data["data"]["redirect_to"] == "/student/dashboard"

    with client.session_transaction() as sess:
        assert sess.get("user_id") is not None
        assert sess.get("role") == "student"


def test_admin_login_success(client):
    """Test admin login and redirect to admin dashboard."""
    response = client.post("/api/auth/login", json={
        "email": "admin@placepath.edu",
        "password": "Admin@123"
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data["success"] is True
    assert data["data"]["user"]["role"] == "admin"
    assert data["data"]["redirect_to"] == "/admin/dashboard"

    with client.session_transaction() as sess:
        assert sess.get("user_id") is not None
        assert sess.get("role") == "admin"


def test_login_invalid_credentials(client):
    """Test rejection with wrong password or unregistered email."""
    # Wrong password
    res1 = client.post("/api/auth/login", json={
        "email": "existing@placepath.edu",
        "password": "WrongPassword"
    })
    assert res1.status_code == 401
    assert res1.get_json()["success"] is False

    # Non-existent email
    res2 = client.post("/api/auth/login", json={
        "email": "ghost@placepath.edu",
        "password": "SomePassword@123"
    })
    assert res2.status_code == 401
    assert res2.get_json()["success"] is False


def test_logout(client):
    """Test that logout invalidates session."""
    # First log in
    client.post("/api/auth/login", json={
        "email": "existing@placepath.edu",
        "password": "Student@123"
    })
    with client.session_transaction() as sess:
        assert sess.get("user_id") is not None

    # Then log out
    logout_res = client.post("/api/auth/logout")
    assert logout_res.status_code == 200
    assert logout_res.get_json()["success"] is True

    with client.session_transaction() as sess:
        assert sess.get("user_id") is None


# ============================================================================
# 4. AUTHORIZATION & RBAC TESTS
# ============================================================================
def test_get_current_user_me(client):
    """Test /api/auth/me for authenticated vs unauthenticated users."""
    # Unauthenticated -> 401
    res1 = client.get("/api/auth/me")
    assert res1.status_code == 401

    # Log in as student -> 200
    client.post("/api/auth/login", json={
        "email": "existing@placepath.edu",
        "password": "Student@123"
    })
    res2 = client.get("/api/auth/me")
    assert res2.status_code == 200
    user_data = res2.get_json()["data"]["user"]
    assert user_data["email"] == "existing@placepath.edu"
    assert "student_profile" in user_data


def test_role_based_access_control(client):
    """Test RBAC enforcement between student and admin protected routes."""
    # 1. Unauthenticated request to protected route
    res = client.get("/api/test-admin-only")
    assert res.status_code == 401

    # 2. Student attempts to access admin route -> 403 Forbidden
    client.post("/api/auth/login", json={
        "email": "existing@placepath.edu",
        "password": "Student@123"
    })
    res_student_on_admin = client.get("/api/test-admin-only")
    assert res_student_on_admin.status_code == 403
    assert res_student_on_admin.get_json()["error"] == "Forbidden"

    # Student accessing student route -> 200 OK
    res_student_on_student = client.get("/api/test-student-only")
    assert res_student_on_student.status_code == 200

    # 3. Log out, then log in as Admin
    client.post("/api/auth/logout")
    client.post("/api/auth/login", json={
        "email": "admin@placepath.edu",
        "password": "Admin@123"
    })

    # Admin accessing admin route -> 200 OK
    res_admin_on_admin = client.get("/api/test-admin-only")
    assert res_admin_on_admin.status_code == 200

    # Admin accessing student route -> 403 Forbidden
    res_admin_on_student = client.get("/api/test-student-only")
    assert res_admin_on_student.status_code == 403
