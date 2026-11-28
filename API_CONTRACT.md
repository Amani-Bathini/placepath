# PlacePath – API Contract (`API_CONTRACT.md`)

> **Source of Truth** for Frontend ↔ Backend integration.  
> Base URL (default local Flask): `/api/v1` (configurable in `frontend/static/js/config.js`).  
> Neither developer should change endpoints, field names, or status codes here without updating this file and notifying the other developer.

---

## 1. Global Conventions

### 1.1 Content Type & Credentials
- Request & response bodies use `application/json` (except file uploads such as resume PDF/DOCX, which use `multipart/form-data`).
- Frontend sends `credentials: "include"` on all `fetch()` calls to support Flask session cookies (`HttpOnly`, `SameSite=Lax`).

### 1.2 CSRF Protection (Flask-WTF)
- Backend exposes a CSRF token via:
  1. `<meta name="csrf-token" content="{{ csrf_token() }}">` in Flask-rendered HTML templates, **and/or**
  2. `GET /api/v1/auth/csrf` returning `{ "success": true, "data": { "csrf_token": "..." } }`.
- Frontend attaches `X-CSRFToken: <token>` header to all `POST`, `PUT`, `PATCH`, and `DELETE` requests.

### 1.3 Standard JSON Response Envelope

**Success (`2xx`):**
```json
{
  "success": true,
  "message": "Human-readable status message",
  "data": {}
}
```

**Error (`4xx` / `5xx`):**
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "One or more fields failed validation.",
    "details": {
      "email": "Must be a valid email address."
    }
  }
}
```

### 1.4 Standard HTTP Status Codes & Error Codes
| HTTP Status | `error.code` | Meaning |
| :--- | :--- | :--- |
| `400` | `BAD_REQUEST` | Malformed JSON or missing required payload |
| `401` | `UNAUTHORIZED` | Not logged in or session expired |
| `403` | `FORBIDDEN` | Authenticated user lacks required role (`student` / `admin`) or invalid CSRF |
| `404` | `NOT_FOUND` | Requested resource does not exist |
| `409` | `CONFLICT` | Duplicate resource (e.g., email already registered, already applied) |
| `422` | `VALIDATION_ERROR` | Field-level validation failed (`error.details` maps field name → error string) |
| `500` | `INTERNAL_ERROR` | Unexpected server error |

---

## 2. Phase 1 Endpoints — Authentication & Session

### `GET /api/v1/auth/csrf`
Fetch a fresh CSRF token when running decoupled or before mutating requests if no meta tag is present.

- **Auth:** Public
- **Response `200 OK`:**
```json
{
  "success": true,
  "message": "CSRF token issued.",
  "data": {
    "csrf_token": "IjRk..."
  }
}
```

---

### `POST /api/v1/auth/register`
Register a new **Student** account and establish a logged-in session (or return created user).  
*(Admin accounts are seeded/provisioned by backend CLI and cannot be self-registered.)*

- **Auth:** Public
- **Request Body:**
```json
{
  "full_name": "Aarav Sharma",
  "email": "aarav.sharma@college.edu",
  "roll_number": "22CS104",
  "branch": "Computer Science",
  "graduation_year": 2027,
  "cgpa": 8.45,
  "password": "StrongPassword@123"
}
```
- **Validation Rules:**
  - `full_name`: required, 2–100 chars
  - `email`: required, valid email, unique
  - `roll_number`: required, 2–30 chars
  - `branch`: required, non-empty string
  - `graduation_year`: required integer (e.g., 2024–2032)
  - `cgpa`: optional or float between `0.0` and `10.0`
  - `password`: required, min 8 chars
- **Response `201 Created`:**
```json
{
  "success": true,
  "message": "Registration successful.",
  "data": {
    "user": {
      "id": 12,
      "full_name": "Aarav Sharma",
      "email": "aarav.sharma@college.edu",
      "role": "student"
    },
    "redirect_to": "/student/dashboard"
  }
}
```
- **Errors:** `409 CONFLICT` (email/roll already exists), `422 VALIDATION_ERROR`.

---

### `POST /api/v1/auth/login`
Authenticate a Student or Admin / Placement Officer via Flask session.

- **Auth:** Public
- **Request Body:**
```json
{
  "email": "aarav.sharma@college.edu",
  "password": "StrongPassword@123",
  "remember_me": true
}
```
- **Response `200 OK`:**
```json
{
  "success": true,
  "message": "Login successful.",
  "data": {
    "user": {
      "id": 12,
      "full_name": "Aarav Sharma",
      "email": "aarav.sharma@college.edu",
      "role": "student"
    },
    "redirect_to": "/student/dashboard"
  }
}
```
*(For `role: "admin"`, `redirect_to` is `"/admin/dashboard"`.)*
- **Errors:** `401 UNAUTHORIZED` (`Invalid email or password`), `422 VALIDATION_ERROR`.

---

### `POST /api/v1/auth/logout`
Clear the active Flask session.

- **Auth:** Authenticated (`student` or `admin`)
- **Request Body:** `{}`
- **Response `200 OK`:**
```json
{
  "success": true,
  "message": "Logged out successfully.",
  "data": null
}
```

---

### `GET /api/v1/auth/me`
Return the currently authenticated user's identity and basic summary for session validation and navbar rendering.

- **Auth:** Authenticated (`student` or `admin`)
- **Response `200 OK`:**
```json
{
  "success": true,
  "message": "Authenticated user fetched.",
  "data": {
    "user": {
      "id": 12,
      "full_name": "Aarav Sharma",
      "email": "aarav.sharma@college.edu",
      "role": "student",
      "unread_notifications": 3
    }
  }
}
```
- **Errors:** `401 UNAUTHORIZED` when session is missing or expired.

---

## 3. Planned Contracts for Upcoming Phases (To Be Detailed Per Phase)

- **Phase 2:** `/student/dashboard`, `/student/profile`, `/student/skills`
- **Phase 3:** `/opportunities`, `/opportunities/<id>`, `/opportunities/<id>/apply`, `/applications`
- **Phase 4:** `/analysis/opportunity/<id>`, `/analysis/role/<id>`, `/analysis/what-if`
- **Phase 5:** `/analysis/role-comparison`, `/roadmap`, `/quizzes`, `/student/resume`, `/study-plan`
- **Phase 6:** `/admin/dashboard`, `/admin/opportunities`, `/admin/roles`, `/admin/skills`, `/admin/resources`, `/admin/quizzes`, `/admin/students`, `/admin/opportunities/<id>/applicants`, `/admin/analytics/heatmap`, `/admin/analytics/placements`
- **Phase 7:** `/student/gamification`, `/notifications`, `/student/readiness-card`
