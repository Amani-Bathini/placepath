# PlacePath – REST API Contract & Interface Specification

**Single Source of Truth** for Frontend (Developer 1) and Backend (Developer 2).  
All API endpoints follow REST conventions, explicit JSON envelopes, and standard HTTP status codes.

---

## 1. General API Conventions

### Base URL
- Local Development: `http://127.0.0.1:5000/api` (configured in `frontend/static/js/config.js` as `/api`).
- Auth blueprint is mounted on `/api/auth` (and aliased on `/api/v1/auth`).

### Request Headers & Credentials
```http
Content-Type: application/json
Accept: application/json
X-CSRFToken: <csrf-token-from-meta-tag-or-GET-/api/auth/csrf>
```
- Frontend sends `credentials: "include"` on all `fetch()` calls for Flask session cookies (`HttpOnly`, `SameSite=Lax`).
- For `multipart/form-data` uploads (e.g., resume PDF), omit `Content-Type` so the browser sets the boundary automatically.

### Standard Success Response Envelope (HTTP 200, 201)
```json
{
  "success": true,
  "data": { ... },
  "message": "Human-readable confirmation string"
}
```

### Standard Error Response Envelope (HTTP 400, 401, 403, 404, 405, 409, 422, 500)
```json
{
  "success": false,
  "error": "ValidationError",
  "message": "Detailed explanation of failure",
  "details": [
    { "field": "cgpa", "issue": "CGPA must be between 0.0 and 10.0." }
  ]
}
```

---

## 2. Phase Status & Implementation Matrix

| Module | Route Prefix | Phase | Status |
| :--- | :--- | :--- | :--- |
| **System Health** | `/api/health` | Phase 1 | Live / Active |
| **Authentication & Session** | `/api/auth/` | Phase 2 (BE) / Phase 1 (FE) | Live / Active |
| **Student Dashboard, Profile & Skills** | `/api/student/`, `/api/skills` | Phase 2 (FE) / Phase 3 (BE) | Contract Ready |
| **Opportunities & Eligibility** | `/api/opportunities/` | Phase 3 | Contract Ready |
| **Applications & Tracker** | `/api/applications/` | Phase 3 | Contract Ready |
| **Explainable Skill Engine & What-If** | `/api/skills/`, `/api/roles/`, `/api/roadmap/` | Phase 4 | Contract Ready |
| **Quizzes, Resume Parser & Study Plan** | `/api/quizzes/`, `/api/resume/`, `/api/study-plan/` | Phase 5 | Contract Ready |
| **Admin CRUD & Analytics** | `/api/admin/`, `/api/analytics/` | Phase 6 | Contract Ready |
| **Gamification, Notifications & Card** | `/api/notifications/`, `/api/readiness/` | Phase 7 | Contract Ready |

---

## 3. Endpoints Detail

### 3.1 System Health

#### `GET /api/health`
- **Auth:** Public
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

### 3.2 Authentication (`/api/auth`)

#### `GET /api/auth/csrf`
- **Auth:** Public
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": { "csrf_token": "..." },
  "message": "CSRF token generated successfully"
}
```

#### `POST /api/auth/register`
- **Auth:** Public (creates a `student` account and establishes session)
- **Request Body:**
```json
{
  "full_name": "Aarav Sharma",
  "email": "aarav.sharma@college.edu",
  "roll_number": "22CSE104",
  "branch": "CSE",
  "graduation_year": 2027,
  "cgpa": 8.45,
  "password": "StrongPassword@123"
}
```
  - `branch` allowed values: `CSE`, `IT`, `ECE`, `EEE`, `MECH`, `CIVIL`, `AIDS`, `CSBS`
- **Response `201 Created`:**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": 2,
      "email": "aarav.sharma@college.edu",
      "role": "student",
      "profile_id": 1,
      "full_name": "Aarav Sharma",
      "roll_number": "22CSE104",
      "department": "CSE",
      "graduation_year": 2027,
      "cgpa": 8.45,
      "profile_completed_pct": 50.0,
      "xp_points": 50
    },
    "redirect_to": "/student/dashboard"
  },
  "message": "Welcome to PlacePath, Aarav Sharma! Account created successfully."
}
```

#### `POST /api/auth/login`
- **Auth:** Public
- **Request Body:** `{ "email": "...", "password": "...", "remember_me": true }`
- **Response `200 OK`:** `{ "success": true, "data": { "user": { ... }, "redirect_to": "/student/dashboard" }, "message": "..." }`
  *(For `admin` users, `redirect_to` is `"/admin/dashboard"`.)*

#### `POST /api/auth/logout`
- **Auth:** Authenticated
- **Response `200 OK`:** `{ "success": true, "message": "Signed out successfully.", "redirect_to": "/login" }`

#### `GET /api/auth/me`
- **Auth:** Authenticated (`@login_required`)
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
      "student_profile": {
        "id": 1,
        "full_name": "Aarav Sharma",
        "roll_number": "21CSE001",
        "department": "CSE",
        "graduation_year": 2025,
        "cgpa": 8.85,
        "skills": []
      }
    }
  },
  "message": "Session profile retrieved successfully."
}
```

---

### 3.3 Student Dashboard, Profile & Skills (`/api/student`, `/api/skills`)

#### `GET /api/student/dashboard`
- **Auth:** `student` role
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "student": { "full_name": "Aarav Sharma", "department": "CSE", "graduation_year": 2025 },
    "stats": {
      "total_opportunities": 12,
      "applications_submitted": 4,
      "shortlisted_applications": 1,
      "rejected_applications": 1,
      "profile_completed_pct": 85.0,
      "skill_readiness_pct": 78.5
    },
    "application_status_distribution": {
      "Applied": 1,
      "Under Review": 1,
      "Shortlisted": 1,
      "Interview Scheduled": 0,
      "Selected": 0,
      "Rejected": 1
    },
    "skills_summary": [
      { "skill_id": 1, "skill_name": "Python", "proficiency_level": 4, "is_verified": true }
    ],
    "recent_opportunities": [],
    "upcoming_deadlines": [],
    "recent_notifications": []
  }
}
```

#### `GET /api/student/profile`
- **Auth:** `student` role
- **Response `200 OK`:** Returns `StudentProfile.to_dict()` plus `skills: [{ skill_id, skill_name, category, proficiency_level, is_verified, source }]`.

#### `PUT /api/student/profile`
- **Auth:** `student` role
- **Request Body:** `{ "full_name": "...", "department": "CSE", "graduation_year": 2025, "cgpa": 8.85, "phone": "...", "headline": "...", "bio": "..." }`

#### `GET /api/skills`
- **Auth:** Authenticated user
- **Response `200 OK`:** `{ "success": true, "data": [ { "id": 1, "name": "Python", "category": "Programming", "description": "...", "icon": "bi-code-slash" } ] }`

#### `POST /api/student/skills`
- **Auth:** `student` role
- **Request Body:** `{ "skill_id": 7, "proficiency_level": 3 }` (1–5)

#### `PUT /api/student/skills/<int:skill_id>`
- **Auth:** `student` role
- **Request Body:** `{ "proficiency_level": 4 }` (1–5)

#### `DELETE /api/student/skills/<int:skill_id>`
- **Auth:** `student` role

---

### 3.4 Explainable Skill-Gap Engine & What-If Simulator (Phase 4)

#### Formula Specification
- $\text{credit} = \min\left(\frac{\text{student\_level}}{\text{required\_level}}, 1.0\right) \times (1.0 \text{ if verified else } 0.8)$
- $\text{readiness} = \left(\frac{\sum (\text{weight} \times \text{credit})}{\sum \text{weight}}\right) \times 100$
- **Classification:** `Acquired` ($\text{credit} \ge 0.9$), `Partially matched` ($0 < \text{credit} < 0.9$), `Missing` ($\text{credit} == 0$)
- $\text{priority} = \text{weight} \times (1 - \text{credit}) \times \text{importance\_multiplier}$ (`Critical: 3.0`, `Important: 2.0`, `Nice-to-have: 1.0`)

- `GET /api/skills/gap/opportunity/<int:id>` — Returns `{ opportunity_id, opportunity_title, readiness_percentage, status, skills_breakdown: [{ skill_id, skill_name, required_level, student_level, is_verified, credit, weight, weighted_contribution, classification, priority, reason }] }`
- `GET /api/skills/gap/role/<int:id>` — Same explainable breakdown for a `JobRole`
- `POST /api/roadmap/simulate` — Body `{ opportunity_id, simulated_skills: [{ skill_id, proficiency_level, is_verified }] }` → Returns `{ current_readiness, simulated_readiness, readiness_delta, newly_eligible_opportunities, explanation }`

---

### 3.5 Opportunities & Application Tracker (Phase 3)
- `GET /api/opportunities` — Query params: `type`, `search`, `min_cgpa`, `status`; returns list including `student_readiness`, `is_eligible`, `already_applied`
- `GET /api/opportunities/<int:id>` — Full opportunity detail + `required_skills` + `eligibility_reasons`
- `POST /api/opportunities/<int:id>/apply` — Submits application & captures readiness snapshot (`201 Created`, `400`, `409`)
- `GET /api/applications` — Student applications with `current_status`, `match_score_at_apply`, `applied_at`
- `GET /api/applications/<int:id>/autopsy` — Returns `{ snapshot: { missing_skills, reasons, recommended_study_hours }, status_history }`

---

### 3.6 Role Comparison, Roadmap, Quizzes, Resume & Study Plan (Phase 5)
- `GET /api/roles` — List of job roles (`id`, `title`, `category`, `avg_base_salary`)
- `GET /api/roles/compare` — Returns `{ best_fit, ranked_roles, radar: { labels, datasets } }`
- `GET /api/roadmap?role_id=<id>` — Prerequisite-sorted steps `{ total_estimated_hours, roadmap: [{ skill_id, skill_name, required_level, student_level, importance, estimated_hours, prerequisites, recommended_topics, resources, progress_status }] }`
- `PATCH /api/roadmap/progress/<int:skill_id>` — Body `{ status: "not_started" | "in_progress" | "completed" }`
- `GET /api/study-plan` & `POST /api/study-plan/generate` — Body `{ role_id, weeks, hours_per_week }` → Returns `{ schedule: [{ week_number, allocated_hours, tasks }], deferred_topics }`
- `PATCH /api/study-plan/tasks/<int:task_id>` — Body `{ is_completed: boolean }`
- `GET /api/quizzes` — Available skill quizzes + best score / verified status
- `GET /api/quizzes/skill/<int:skill_id>` — Quiz questions (`id`, `question_text`, `options: { A, B, C, D }`, `difficulty`)
- `POST /api/quizzes/skill/<int:skill_id>/submit` — Body `{ answers: { "<q_id>": "A" } }` → Returns `{ score_percentage, correct_answers, total_questions, passed, review }`
- `POST /api/resume/upload` — Multipart `resume` PDF → Returns `{ filename, detected_skills: [{ skill_id, skill_name, category, suggested_level }] }`
- `POST /api/resume/confirm` — Body `{ skills: [{ skill_id, proficiency_level }] }`

---

### 3.7 Admin CRUD & Analytics (Phase 6)
- `GET /api/analytics/metrics` — `{ total_students, total_opportunities, total_applications, placement_rate_pct, status_distribution, top_demanded_skills, top_hiring_companies }`
- `GET /api/analytics/cohort-heatmap` — `{ departments, skills, heatmap_matrix }`
- `GET /api/analytics/placements` — `{ department_stats, funnel }`
- `GET/POST /api/admin/opportunities`, `PUT/DELETE /api/admin/opportunities/<int:id>`
- `GET /api/admin/opportunities/<int:id>/applicants` — Ranked applicants with `readiness_score`, `cgpa`, `current_status`
- `PATCH /api/admin/applications/<int:id>/status` — Body `{ status }`
- `GET/POST /api/admin/roles`, `PUT/DELETE /api/admin/roles/<int:id>`
- `GET/POST /api/admin/skills`, `PUT/DELETE /api/admin/skills/<int:id>`, `GET/POST /api/admin/skills/prerequisites`, `DELETE /api/admin/skills/prerequisites/<int:id>`
- `GET/POST /api/admin/resources`, `PUT/DELETE /api/admin/resources/<int:id>`
- `GET/POST /api/admin/quizzes`, `PUT/DELETE /api/admin/quizzes/<int:id>`
- `GET /api/admin/students`, `PATCH /api/admin/students/<int:id>/status`

---

### 3.8 Gamification, Notifications & Readiness Card (Phase 7)
- `GET /api/student/gamification` — `{ level, xp_points, next_level_xp, current_streak, badges, skill_tree, xp_logs }`
- `GET /api/notifications`, `PATCH /api/notifications/<int:id>/read`, `PATCH /api/notifications/read-all`
- `GET /api/readiness/card` — `{ full_name, roll_number, department, graduation_year, cgpa, overall_readiness_pct, best_fit_role, level, xp_points, verified_skills, verification_url, generated_at }`
