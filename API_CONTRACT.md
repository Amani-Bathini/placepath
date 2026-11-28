# PlacePath – REST API Contract & Interface Specification

**Single Source of Truth** for Frontend (Developer 1) and Backend (Developer 2).  
All API endpoints follow strict REST conventions, explicit JSON envelopes, and standard HTTP response status codes.

---

## 1. Global Conventions

### 1.1 Base URLs
- Local Development: `http://localhost:5000/api` (and `/api/v1` for backward compatibility).
- Both `/api/...` and `/api/v1/...` prefixes are registered and active in Flask.

### 1.2 Request Headers & Credentials
- All API requests use `application/json` (except multipart file uploads such as resume PDFs, which use `multipart/form-data`).
- Frontend sends `credentials: "include"` on all `fetch()` calls to support Flask session cookies (`HttpOnly`, `SameSite=Lax`).
- Standard headers:
  ```http
  Content-Type: application/json
  Accept: application/json
  X-CSRFToken: <csrf-token>
  ```

### 1.3 CSRF Protection (Flask-WTF)
- Backend exposes CSRF tokens through:
  1. `<meta name="csrf-token" content="{{ csrf_token() }}">` rendered on all HTML pages.
  2. `GET /api/auth/csrf` (and `GET /api/v1/auth/csrf`) returning `{ "success": true, "data": { "csrf_token": "..." } }`.
- Frontend attaches `X-CSRFToken` on all state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`).

### 1.4 Standard JSON Response Envelope

**Success (`200 OK`, `201 Created`):**
```json
{
  "success": true,
  "data": {},
  "message": "Human readable confirmation message"
}
```

**Error (`400`, `401`, `403`, `404`, `409`, `500`):**
```json
{
  "success": false,
  "error": "ValidationError",
  "message": "Detailed explanation of failure",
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
| **Student Profile & Skills** | `/api/student/` | Phase 3 | ✅ **Live / Active** |
| **Opportunities & Eligibility** | `/api/opportunities/` | Phase 3 | ✅ **Live / Active** |
| **Applications & Tracker** | `/api/applications/` | Phase 3 | ✅ **Live / Active** |
| **Explainable Skill Engine** | `/api/skills/`, `/api/analysis/` | Phase 4 | ✅ **Live / Active** |
| **What-If Simulator & Roadmap**| `/api/analysis/what-if`, `/api/roadmap/` | Phase 4 | ✅ **Live / Active** |
| **Role Comparison** | `/api/analysis/role-comparison` | Phase 5 | ✅ **Live / Active** |
| **Quizzes & Verification** | `/api/quizzes/` | Phase 5 | ✅ **Live / Active** |
| **Resume Parser & Study Plan**| `/api/resume/`, `/api/study-plan/` | Phase 5 | ✅ **Live / Active** |
| **Admin CRUD, Heatmap & Analytics**| `/api/admin/` | Phase 6 | ✅ **Live / Active** |
| **Gamification, Autopsy, Card & Notifications**| `/api/student/`, `/api/applications/`, `/api/notifications/` | Phase 7 | ✅ **Live / Active** |

---

## 3. Endpoints Reference

### 3.1 System & Authentication
- `GET /api/health` — Public health check.
- `GET /api/auth/csrf` — Issue CSRF token.
- `POST /api/auth/register` — Register student, create profile, establish session (`201 Created`).
- `POST /api/auth/login` — Authenticate student or admin (`200 OK`).
- `POST /api/auth/logout` — Clear session (`200 OK`).
- `GET /api/auth/me` — Return active session user & student profile (`200 OK` / `401`).

### 3.2 Student Profile, Skills, Gamification & Readiness Card (`/api/student`)
- `GET /api/student/profile` — Full profile, recalculated `profile_completed_pct`, and skills.
- `PUT /api/student/profile` — Update `full_name`, `department`/`branch`, `graduation_year`, `cgpa`, `phone`, `bio`, `headline`, `projects` (list), `certifications` (list).
- `GET /api/student/dashboard` — Aggregated KPIs, application status distribution, best-fit role, top matched opportunities, recent applications.
- `GET /api/student/skills` — List student's skills.
- `POST /api/student/skills` — Add or update skill (`skill_id` or `skill_name`, `proficiency_level` 1–5).
- `DELETE /api/student/skills/<int:skill_id>` — Remove skill from profile.
- `POST /api/student/resume/upload` (alias `/api/student/resume`) — Multipart PDF upload (`resume` field, `.pdf` only, max 16 MB), local PyPDF2 extraction & skill detection.
- `GET /api/student/gamification` — XP points, level, streak, earned badges, and `xp_log`.
- `GET /api/student/readiness-card` — Verified skills, best-fit role, readiness score, and `verification_hash` for QR generation.

### 3.3 Skills Catalog (`/api/skills`)
- `GET /api/skills` — List all catalog skills (optional `?category=`).
- `GET /api/skills/<int:skill_id>` — Skill details, prerequisites, and learning resources.
- `POST /api/skills` — *(Admin only)* Add a new skill to the catalog.
- `PUT /api/skills/<int:skill_id>` — *(Admin only)* Update an existing skill.
- `DELETE /api/skills/<int:skill_id>` — *(Admin only)* Delete a skill.

### 3.4 Opportunities & Applications (`/api/opportunities`, `/api/applications`)
- `GET /api/opportunities` — Filter by `?search=`, `?type=placement|internship`, `?min_cgpa=`, `?status=open|closed`. Returns dynamic `student_match_score`, `is_eligible`, `eligibility_issues`, `already_applied`.
- `GET /api/opportunities/<int:opp_id>` — Full criteria + explainable `student_match` breakdown.
- `POST /api/opportunities/<int:opp_id>/apply` — *(Student only)* Validates deadline (`400`), duplicate (`409`), eligibility (`400`), persists skill-gap snapshot, awards +30 XP (`201 Created`).
- `POST /api/opportunities` / `PUT /api/opportunities/<int:opp_id>` / `DELETE /api/opportunities/<int:opp_id>` — *(Admin only)* Opportunity CRUD.
- `GET /api/applications` — Student's applications (or Admin filtered by `?opportunity_id=`, `?status=`).
- `GET /api/applications/<int:app_id>` — Full details, timeline history, and stored snapshot.
- `GET /api/applications/<int:app_id>/autopsy` — Explainable autopsy for rejected applications using application-time snapshot.
- `PATCH /api/applications/<int:app_id>/status` — *(Admin only)* Update status (`Applied`, `Under Review`, `Shortlisted`, `Interview Scheduled`, `Selected`, `Rejected`), append history, notify student.

### 3.5 Explainable Skill Engine, Simulator, Role Comparison & Roadmap (`/api/analysis`, `/api/roadmap`)
- `GET /api/analysis/opportunity/<int:opp_id>` — Full per-skill credit, weight, classification, priority, and audit-trailed reasons.
- `POST /api/analysis/what-if` — Accepts `{ "opportunity_id"?, "simulated_skills": [{"skill_name"|"skill_id", "proficiency_level", "is_verified"}] }`. Returns `baseline_readiness`, `simulated_readiness`, `readiness_delta`, `newly_eligible_opportunities`, and `explanation`.
- `GET /api/analysis/role-comparison` (also `POST`) — Evaluates readiness across all job roles, ranks them, returns `best_fit_role`, `recommendation_reason`, and `radar_chart` data.
- `GET /api/roadmap` — Topological prerequisite-sorted learning roadmap for the student's Best-Fit role gaps.
- `GET /api/roadmap/<int:opp_id>` — Topological learning roadmap for a specific opportunity's gaps.

### 3.6 Quizzes, Resume Parser & Study Plan (`/api/quizzes`, `/api/resume`, `/api/study-plan`)
- `GET /api/quizzes/skills` — List skills with verification quizzes and student's pass/verified status.
- `GET /api/quizzes/<int:skill_id>` — Fetch MCQs without answers.
- `POST /api/quizzes/<int:skill_id>/submit` — Grade `{ "answers": { "<q_id>": "A" } }`. Pass >= 70% verifies skill and awards +100 XP.
- `POST /api/resume/parse` — Parse raw resume text and detect skills, email, phone, CGPA.
- `POST /api/resume/confirm-skills` — Merge student-confirmed skills (`[{ "skill_id", "proficiency_level" }]`) into profile.
- `GET /api/study-plan` & `POST /api/study-plan/generate` — Generate prerequisite-aware weekly study schedule for `{ "weeks": 6, "hours_per_week": 10 }`.

### 3.7 Admin Analytics, Heatmap & Notifications (`/api/admin`, `/api/notifications`)
- `GET /api/admin/dashboard` (aliases `/api/admin/analytics/metrics`, `/api/admin/analytics/placements`) — Registered students, applications, placement rate, status distribution, top hiring companies, and demanded skills.
- `GET /api/admin/analytics/heatmap` — Branch-wise (`CSE`, `IT`, `ECE`) skill deficit percentage matrix.
- `GET /api/admin/opportunities/<int:opp_id>/applicants` — Ranked applicants sorted by `match_score_at_apply` and `cgpa`.
- `GET /api/admin/export/applicants.csv` — Downloadable CSV export of applicants and readiness scores.
- `GET /api/admin/students` & `PATCH /api/admin/students/<int:student_id>/status` — List students and toggle active status.
- `GET/POST /api/admin/roles` & `PUT/DELETE /api/admin/roles/<int:role_id>` — Job role CRUD.
- `POST /api/admin/roles/<int:role_id>/skills` & `DELETE /api/admin/roles/<int:role_id>/skills/<int:skill_id>` — Role-required skill management.
- `GET/POST /api/admin/skills/<int:skill_id>/prerequisites` & `DELETE /api/admin/skills/<int:skill_id>/prerequisites/<int:prereq_id>` — Skill prerequisite DAG management.
- `GET/POST /api/admin/resources` & `DELETE /api/admin/resources/<int:resource_id>` — Learning resource CRUD.
- `GET/POST /api/admin/quizzes/questions` & `DELETE /api/admin/quizzes/questions/<int:question_id>` — Quiz MCQ management.
- `GET /api/notifications` — List notifications and `unread_count`.
- `PATCH /api/notifications/<int:notif_id>/read` — Mark notification as read.
- `PATCH /api/notifications/mark-all-read` — Mark all notifications as read.
