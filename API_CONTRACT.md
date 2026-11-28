# PlacePath – REST API Contract & Interface Specification

**Single Source of Truth** for Frontend (Developer 1) and Backend (Developer 2).  
All API endpoints follow strict REST conventions, explicit JSON envelopes, and standard HTTP response status codes.

---

## 1. General API Conventions

### Base URL
- Local Development: `http://localhost:5000/api`

### Request Headers
```http
Content-Type: application/json
Accept: application/json
X-CSRFToken: <csrf-token-retrieved-from-meta-tag-or-cookie>
```
*Note: For multipart/form-data uploads (e.g. resume PDF), omit `Content-Type` header so browser automatically sets boundary.*

### Standard Success Response Envelope (HTTP 200, 201)
```json
{
  "success": true,
  "data": { ... },
  "message": "Human readable confirmation string"
}
```

### Standard Error Response Envelope (HTTP 400, 401, 403, 404, 405, 500)
```json
{
  "success": false,
  "error": "ErrorCategory",
  "message": "Detailed explanation of failure",
  "details": [
    { "field": "cgpa", "issue": "CGPA must be a float between 0.0 and 10.0" }
  ]
}
```

---

## 2. Phase Status & Implementation Matrix

| Module | Route Prefix | Phase | Status |
| :--- | :--- | :--- | :--- |
| **System Health** | `/api/health` | Phase 1 | ✅ **Live / Active** |
| **Authentication & Session** | `/api/auth/` | Phase 2 | 📋 Contract Ready |
| **Student Profile & Skills** | `/api/student/` | Phase 3 | 📋 Contract Ready |
| **Opportunities & Eligibility** | `/api/opportunities/` | Phase 3 | 📋 Contract Ready |
| **Applications & Tracker** | `/api/applications/` | Phase 3 | 📋 Contract Ready |
| **Explainable Skill Engine** | `/api/skills/`, `/api/roles/` | Phase 4 | 📋 Contract Ready |
| **What-If Simulator & Roadmap**| `/api/roadmap/` | Phase 4 | 📋 Contract Ready |
| **Quizzes & Verification** | `/api/quizzes/` | Phase 5 | 📋 Contract Ready |
| **Resume Parser & Study Plan**| `/api/resume/`, `/api/study-plan/` | Phase 5 | 📋 Contract Ready |
| **Admin CRUD & Analytics** | `/api/admin/`, `/api/analytics/` | Phase 6 | 📋 Contract Ready |
| **Gamification & Notifications**| `/api/notifications/`, `/api/readiness/` | Phase 7 | 📋 Contract Ready |

---

## 3. Endpoints Detail

### 3.1 System Health
#### `GET /api/health`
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

### 3.2 Authentication (`/api/auth`)

#### `POST /api/auth/register`
- **Auth:** None (Public)
- **Request Body:**
```json
{
  "email": "student@placepath.edu",
  "password": "Password@123",
  "role": "student",
  "full_name": "Aarav Sharma",
  "roll_number": "21CSE001",
  "department": "CSE",
  "graduation_year": 2025,
  "cgpa": 8.85
}
```
- **Response `201 Created`:**
```json
{
  "success": true,
  "data": {
    "user_id": 2,
    "email": "student@placepath.edu",
    "role": "student",
    "student_id": 1,
    "full_name": "Aarav Sharma"
  },
  "message": "Registration successful. Please log in."
}
```
- **Errors:** `400 Bad Request` (Email already registered, validation errors).

#### `POST /api/auth/login`
- **Auth:** None (Public)
- **Request Body:**
```json
{
  "email": "student@placepath.edu",
  "password": "Password@123"
}
```
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "user_id": 2,
    "email": "student@placepath.edu",
    "role": "student",
    "full_name": "Aarav Sharma",
    "profile_id": 1
  },
  "message": "Login successful"
}
```
- **Errors:** `401 Unauthorized` (Invalid credentials).

#### `POST /api/auth/logout`
- **Auth:** Session cookie required
- **Response `200 OK`:**
```json
{
  "success": true,
  "message": "Logged out successfully"
}
```

#### `GET /api/auth/me`
- **Auth:** Session cookie required
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "user_id": 2,
    "email": "student@placepath.edu",
    "role": "student",
    "is_active": true,
    "profile": {
      "full_name": "Aarav Sharma",
      "roll_number": "21CSE001",
      "department": "CSE",
      "graduation_year": 2025,
      "cgpa": 8.85
    }
  }
}
```
- **Errors:** `401 Unauthorized` if not logged in.

---

### 3.3 Student Profile & Skills (`/api/student`)

#### `GET /api/student/profile`
- **Auth:** `student` role
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "id": 1,
    "full_name": "Aarav Sharma",
    "roll_number": "21CSE001",
    "department": "CSE",
    "graduation_year": 2025,
    "cgpa": 8.85,
    "headline": "Aspiring Full Stack & Cloud Developer",
    "bio": "Final year CSE undergrad...",
    "profile_completed_pct": 85.0,
    "xp_points": 250,
    "current_streak": 3,
    "level": 2,
    "skills": [
      {
        "skill_id": 1,
        "skill_name": "Python",
        "category": "Programming",
        "proficiency_level": 4,
        "is_verified": true,
        "source": "quiz_verified"
      }
    ]
  }
}
```

#### `PUT /api/student/profile`
- **Auth:** `student` role
- **Request Body:**
```json
{
  "headline": "Full Stack Engineer | React & Python",
  "bio": "Updated bio text",
  "phone": "+91 9876543210"
}
```

#### `POST /api/student/skills`
- **Auth:** `student` role
- **Request Body:**
```json
{
  "skill_id": 7,
  "proficiency_level": 3
}
```
- **Response `201 Created`:**
```json
{
  "success": true,
  "data": {
    "student_id": 1,
    "skill_id": 7,
    "skill_name": "React",
    "proficiency_level": 3,
    "is_verified": false,
    "source": "self_reported"
  },
  "message": "Skill added successfully"
}
```

---

### 3.4 Explainable Skill-Gap Engine & What-If Simulator

#### Exact Formula Specification
- $\text{credit} = \min\left(\frac{\text{student\_level}}{\text{required\_level}}, 1.0\right) \times (1.0 \text{ if verified else } 0.8)$
- $\text{readiness} = \left(\frac{\sum (\text{weight} \times \text{credit})}{\sum \text{weight}}\right) \times 100$
- **Classification:**
  - $\text{Acquired}$: $\text{credit} \ge 0.9$
  - $\text{Partially matched}$: $0 < \text{credit} < 0.9$
  - $\text{Missing}$: $\text{credit} == 0$
- $\text{priority} = \text{weight} \times (1 - \text{credit}) \times \text{importance\_multiplier}$  
  Where multipliers are: `Critical: 3.0`, `Important: 2.0`, `Nice-to-have: 1.0`.

#### `GET /api/skills/gap/opportunity/<int:id>`
- **Auth:** `student` role
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "opportunity_id": 1,
    "opportunity_title": "Software Development Engineer - I (Full Stack)",
    "readiness_percentage": 88.5,
    "status": "Ready",
    "skills_breakdown": [
      {
        "skill_name": "Python",
        "required_level": 3,
        "student_level": 4,
        "is_verified": true,
        "credit": 1.0,
        "weight": 2.0,
        "weighted_contribution": 2.0,
        "classification": "Acquired",
        "priority": 0.0,
        "reason": "Exceeds required level 3 with verified quiz status. Full points awarded."
      },
      {
        "skill_name": "Docker",
        "required_level": 2,
        "student_level": 0,
        "is_verified": false,
        "credit": 0.0,
        "weight": 1.0,
        "weighted_contribution": 0.0,
        "classification": "Missing",
        "priority": 1.0,
        "reason": "Skill missing from profile. Requires elementary level 2."
      }
    ]
  }
}
```

#### `POST /api/roadmap/simulate` (What-If Simulator)
- **Auth:** `student` role
- **Request Body:**
```json
{
  "opportunity_id": 1,
  "simulated_skills": [
    { "skill_id": 16, "proficiency_level": 3, "is_verified": true }
  ]
}
```
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "current_readiness": 88.5,
    "simulated_readiness": 96.0,
    "readiness_delta": 7.5,
    "newly_eligible_opportunities": [
      { "id": 5, "title": "Cloud & DevOps Intern", "company": "CloudScale Global" }
    ],
    "explanation": "Adding verified Docker at level 3 closes your Critical gap and raises readiness by 7.5%."
  }
}
```

---

### 3.5 Opportunities & Application Tracker (`/api/opportunities`, `/api/applications`)

#### `GET /api/opportunities`
- **Auth:** Authenticated user
- **Query Params:** `?type=placement&search=software&min_cgpa=7.5&status=open`
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "title": "Software Development Engineer - I (Full Stack)",
      "company_name": "RazorTech Solutions",
      "type": "placement",
      "location": "Bengaluru (Hybrid)",
      "stipend_or_salary": "14.5 LPA",
      "min_cgpa": 7.5,
      "allowed_branches": ["CSE", "IT", "ECE"],
      "graduation_years": [2025],
      "application_deadline": "2026-12-23T03:33:23.000000Z",
      "status": "open",
      "student_readiness": 92.5
    }
  ]
}
```

#### `POST /api/opportunities/<int:id>/apply`
- **Auth:** `student` role
- **Response `201 Created`:**
```json
{
  "success": true,
  "data": {
    "application_id": 1,
    "opportunity_id": 1,
    "status": "Applied",
    "match_score_at_apply": 92.5,
    "applied_at": "2026-11-28T09:00:00Z"
  },
  "message": "Application submitted successfully."
}
```
- **Errors:**
  - `400 Bad Request`: Deadline passed, CGPA criteria not met, or student department not eligible.
  - `409 Conflict`: Application already submitted for this opportunity.

#### `GET /api/applications/<int:id>/autopsy` (Application Autopsy)
- **Auth:** `student` or `admin`
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "application_id": 6,
    "status": "Rejected",
    "match_score_at_apply": 48.5,
    "snapshot": {
      "missing_skills": [
        { "skill_name": "Computer Networks", "required_level": 3, "importance": "Critical" }
      ],
      "reasons": [
        "Missing Critical Skill: Computer Networks (Target Level 3). Blocked from systems networking round."
      ],
      "recommended_study_hours": 35.0
    }
  }
}
```

---

### 3.6 Admin APIs (`/api/admin`, `/api/analytics`)

#### `GET /api/analytics/metrics`
- **Auth:** `admin` role
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "total_students": 8,
    "total_opportunities": 12,
    "total_applications": 6,
    "placed_students_count": 1,
    "placement_rate_pct": 12.5,
    "status_distribution": {
      "Applied": 1,
      "Under Review": 1,
      "Shortlisted": 1,
      "Interview Scheduled": 1,
      "Selected": 1,
      "Rejected": 1
    }
  }
}
```

#### `GET /api/analytics/cohort-heatmap`
- **Auth:** `admin` role
- **Response `200 OK`:**
```json
{
  "success": true,
  "data": {
    "departments": ["CSE", "IT", "ECE"],
    "skills": ["Docker", "Kubernetes", "AWS", "Machine Learning", "React"],
    "heatmap_matrix": [
      {
        "skill": "Docker",
        "CSE_deficit_pct": 75.0,
        "IT_deficit_pct": 100.0,
        "ECE_deficit_pct": 50.0
      }
    ]
  }
}
```
