# PlacePath – REST API Contract & Interface Specification

**Single Source of Truth** for Frontend (Developer 1) and Backend (Developer 2).  
All API endpoints follow strict REST conventions, explicit JSON envelopes, and standard HTTP response status codes.

---

## 1. Global Conventions

### 1.1 Base URLs
- Local Development: `http://localhost:5000/api` (and `/api/v1` for backward compatibility)
- Both prefixes `/api/...` and `/api/v1/...` are actively supported by the Flask backend.

### 1.2 Request Headers & Credentials
- All API requests use `application/json` (except multipart file uploads such as resume PDFs).
- Frontend sends `credentials: "include"` on all `fetch()` calls to support Flask session cookies (`HttpOnly`, `SameSite=Lax`).
- Standard headers:
  ```http
  Content-Type: application/json
  Accept: application/json
  X-CSRFToken: <csrf-token>
  ```

### 1.3 CSRF Protection (Flask-WTF)
- Backend exposes CSRF tokens through two methods:
  1. `<meta name="csrf-token" content="{{ csrf_token() }}">` rendered on all HTML pages.
  2. `GET /api/auth/csrf` (and `GET /api/v1/auth/csrf`) returning:
     ```json
     {
       "success": true,
       "data": { "csrf_token": "..." },
       "message": "CSRF token generated successfully"
     }
     ```
- Frontend automatically includes `X-CSRFToken` on all state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`).

### 1.4 Standard JSON Response Envelope

**Success Response (`200 OK`, `201 Created`):**
```json
{
  "success": true,
  "data": {},
  "message": "Human readable confirmation message"
}
```

**Error Response (`400`, `401`, `403`, `404`, `409`, `500`):**
```json
{
  "success": false,
  "error": "ValidationError",
  "message": "Validation failed for registration input.",
  "details": [
    { "field": "email", "issue": "A valid email address is required." }
  ]
}
```

---

## 2. Phase Status & Implementation Matrix

| Module | Route Prefix | Phase | Status |
| :--- | :--- | :--- | :--- |
| **System Health** | `/api/health` | Phase 1 | ✅ **Live / Active** |
| **Authentication & Session** | `/api/auth/` | Phase 2 | ✅ **Live / Active** |
| **Student Profile & Skills** | `/api/student/` | Phase 3 | 📋 Up Next |
| **Opportunities & Eligibility** | `/api/opportunities/` | Phase 3 | 📋 Up Next |
| **Applications & Tracker** | `/api/applications/` | Phase 3 | 📋 Up Next |
| **Explainable Skill Engine** | `/api/skills/`, `/api/roles/` | Phase 4 | 📋 Contract Ready |
| **What-If Simulator & Roadmap**| `/api/roadmap/` | Phase 4 | 📋 Contract Ready |
| **Quizzes & Verification** | `/api/quizzes/` | Phase 5 | 📋 Contract Ready |
| **Resume Parser & Study Plan**| `/api/resume/`, `/api/study-plan/` | Phase 5 | 📋 Contract Ready |
| **Admin CRUD & Analytics** | `/api/admin/`, `/api/analytics/` | Phase 6 | 📋 Contract Ready |
| **Gamification & Notifications**| `/api/notifications/`, `/api/readiness/` | Phase 7 | 📋 Contract Ready |

---

## 3. Implemented Endpoints: Phase 1 & Phase 2

### 3.1 System Health

#### `GET /api/health` (also `/api/v1/health`)
- **Auth:** None (Public)
- **Response `200 OK`:**
```json
{
  "success": true,
  "status": "healthy",
  "service": "PlacePath Backend API",
  "version": "1.0.0"
}
```

---

### 3.2 Authentication & Session (`/api/auth` & `/api/v1/auth`)

#### `GET /api/auth/csrf` (also `/api/v1/auth/csrf`)
- **Auth:** None (Public)
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "csrf_token": "IjFlMjdhNTQzMGNiM2UwNTRiMjZmYTNl..."
  },
  "message": "CSRF token generated successfully"
}
```

#### `POST /api/auth/register` (also `/api/v1/auth/register`)
- **Auth:** None (Public)
- **Request Body:**
```json
{
  "full_name": "Aarav Sharma",
  "email": "aarav.sharma@placepath.edu",
  "roll_number": "21CSE001",
  "branch": "CSE",
  "graduation_year": 2025,
  "cgpa": 8.85,
  "password": "Password@123"
}
```
- **Validation Rules:**
  - `full_name`: string, min 2 characters
  - `email`: valid email format, unique
  - `roll_number`: string, min 2 characters, unique
  - `branch`: one of `["CSE", "IT", "ECE", "EEE", "MECH", "CIVIL", "AIDS", "CSBS"]`
  - `graduation_year`: integer between 2020 and 2035
  - `cgpa`: optional float between `0.0` and `10.0`
  - `password`: string, min 8 characters
- **Response `201 Created`:**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": 2,
      "email": "aarav.sharma@placepath.edu",
      "role": "student",
      "profile_id": 1,
      "full_name": "Aarav Sharma",
      "roll_number": "21CSE001",
      "department": "CSE",
      "graduation_year": 2025,
      "cgpa": 8.85,
      "profile_completed_pct": 50.0,
      "xp_points": 50
    },
    "redirect_to": "/student/dashboard"
  },
  "message": "Welcome to PlacePath, Aarav Sharma! Account created successfully."
}
```
- **Error Responses:**
  - `400 Bad Request` (`ValidationError` with field-level issues)

#### `POST /api/auth/login` (also `/api/v1/auth/login`)
- **Auth:** None (Public)
- **Request Body:**
```json
{
  "email": "aarav.sharma@placepath.edu",
  "password": "Password@123",
  "remember_me": true
}
```
- **Response `200 OK` (Student):**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": 2,
      "email": "aarav.sharma@placepath.edu",
      "role": "student",
      "profile_id": 1,
      "full_name": "Aarav Sharma",
      "roll_number": "21CSE001",
      "department": "CSE",
      "graduation_year": 2025,
      "cgpa": 8.85,
      "profile_completed_pct": 85.0,
      "xp_points": 250,
      "current_streak": 3,
      "level": 2
    },
    "redirect_to": "/student/dashboard"
  },
  "message": "Welcome back, Aarav Sharma!"
}
```
- **Response `200 OK` (Admin):**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": 1,
      "email": "admin@placepath.edu",
      "role": "admin",
      "full_name": "Placement Administrator"
    },
    "redirect_to": "/admin/dashboard"
  },
  "message": "Welcome back, Placement Administrator!"
}
```
- **Error Responses:**
  - `401 Unauthorized`: `"Invalid email or password. Please verify your credentials and try again."`
  - `403 Forbidden`: `"Your account has been deactivated. Please contact the placement administrator."`

#### `POST /api/auth/logout` (also `/api/v1/auth/logout`)
- **Auth:** Session cookie required
- **Response `200 OK`:**
```json
{
  "success": true,
  "message": "Signed out successfully.",
  "redirect_to": "/login"
}
```

#### `GET /api/auth/me` (also `/api/v1/auth/me`)
- **Auth:** Session cookie required (`@login_required`)
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": 2,
      "email": "aarav.sharma@placepath.edu",
      "role": "student",
      "is_active": true,
      "created_at": "2026-11-28T09:03:00.000000Z",
      "student_profile": {
        "id": 1,
        "full_name": "Aarav Sharma",
        "roll_number": "21CSE001",
        "department": "CSE",
        "graduation_year": 2025,
        "cgpa": 8.85,
        "profile_completed_pct": 85.0,
        "xp_points": 250,
        "current_streak": 3,
        "level": 2,
        "skills": [
          {
            "id": 1,
            "skill_name": "Python",
            "category": "Programming",
            "proficiency_level": 4,
            "is_verified": true,
            "source": "quiz_verified"
          }
        ]
      }
    }
  },
  "message": "Session profile retrieved successfully."
}
```
- **Error Responses:**
  - `401 Unauthorized`: `"Authentication required. Please sign in."`

---

## 4. Upcoming Phase Endpoints Specification

### 4.1 Phase 3: Student Profile & Skills (`/api/student`)
- `GET /api/student/profile` — Full profile details with skills, progress, and badges.
- `PUT /api/student/profile` — Update headline, bio, phone, CGPA.
- `GET /api/student/skills` — List all student skills with verification status.
- `POST /api/student/skills` — Add/update skill proficiency (`skill_id`, `proficiency_level`).
- `DELETE /api/student/skills/<int:skill_id>` — Remove a skill from student profile.
- `POST /api/student/resume/upload` — Upload and validate PDF resume (max 16MB).

### 4.2 Phase 3: Opportunities & Applications (`/api/opportunities`, `/api/applications`)
- `GET /api/opportunities` — Search and filter placement and internship postings.
- `GET /api/opportunities/<int:id>` — Opportunity details with required skill weights and student eligibility status.
- `POST /api/opportunities/<int:id>/apply` — Submit application (captures application-time skill-gap snapshot).
- `GET /api/applications` — Student's application history with timeline tracking.
- `GET /api/applications/<int:id>/autopsy` — Explainable autopsy breakdown for rejected applications.

### 4.3 Phase 4: Explainable Skill-Gap Engine & What-If Simulator
- `GET /api/skills/gap/opportunity/<int:id>` — Mathematical breakdown: credits, weighted contributions, classifications (`Acquired`, `Partially matched`, `Missing`), and learning priorities.
- `POST /api/roadmap/simulate` — What-If simulator: projected readiness scores for simulated skills without mutating actual database profile.
- `GET /api/roadmap/<int:opportunity_id>` — Prerequisite DAG topological ordering and prioritized learning roadmap.

### 4.4 Phase 5: Quizzes, Resume Parser & Study Plan
- `GET /api/quizzes/skills` — List skills with available verification quizzes.
- `GET /api/quizzes/<int:skill_id>` — Fetch quiz questions (without answers).
- `POST /api/quizzes/<int:skill_id>/submit` — Evaluate answers, update skill verified status, award XP.
- `POST /api/resume/parse` — Extract text, identify skills and contact info from PDF locally.
- `POST /api/study-plan/generate` — Generate weekly milestone schedule respecting prerequisites and time commitment.

### 4.5 Phase 6: Admin CRUD & Analytics (`/api/admin`, `/api/analytics`)
- `GET /api/admin/metrics` — High-level cohort placement and conversion metrics.
- `GET /api/admin/analytics/heatmap` — Department vs skill deficit percentage matrix.
- `GET /api/admin/opportunities/<int:id>/applicants` — Ranked applicants sorted by explainable readiness score and CGPA.
- `PATCH /api/admin/applications/<int:id>/status` — Advance application status (`Shortlisted`, `Interview Scheduled`, `Selected`, `Rejected`).
- `GET /api/admin/export/applicants.csv` — CSV export of applicants with readiness scores.

### 4.6 Phase 7: Gamification & Readiness Card
- `GET /api/student/gamification` — XP points, streak count, level progression, and badges.
- `GET /api/student/readiness-card` — Verified skills, best-fit role, and student QR verification payload.
- `GET /api/notifications` — Notification list with deadline warnings and unread counters.
