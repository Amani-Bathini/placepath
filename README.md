<p align="center">
  <strong>Bridging the gap between student skills and industry requirements.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-Backend-000000?logo=flask&logoColor=white" />
  <img src="https://img.shields.io/badge/JavaScript-Frontend-F7DF1E?logo=javascript&logoColor=black" />
  <img src="https://img.shields.io/badge/Bootstrap-5-7952B3?logo=bootstrap&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLAlchemy-ORM-D71F00" />
  <img src="https://img.shields.io/badge/Database-SQLite%20%7C%20MySQL-4479A1?logo=mysql&logoColor=white" />
  <img src="https://img.shields.io/badge/Testing-Pytest-0A9EDC?logo=pytest&logoColor=white" />
</p>


# 🚀 PlacePath

### Smart Placement & Internship Portal with an Explainable Skill-Gap Tracker

## 📌 Overview

**PlacePath** is a full-stack smart placement and internship portal designed to help engineering students evaluate their career readiness, identify skill gaps, and discover relevant placement and internship opportunities.

Unlike traditional placement portals that primarily display job openings, PlacePath introduces an explainable skill-gap analysis engine that compares students' existing skills with industry-required skills.

The platform provides transparent readiness calculations, personalized learning roadmaps, skill verification through quizzes, role comparisons, and placement tracking.

Its primary objective is to help students understand not just where they stand, but also what they need to improve to become industry-ready.

## 🎯 Problem Statement

Students often struggle to understand whether their technical skills meet the requirements of specific job roles.

Some of the major challenges include:

- Lack of clarity about industry-required technical skills.
- Difficulty identifying missing or insufficient skills.
- Limited personalized placement preparation guidance.
- Difficulty finding suitable internship and placement opportunities.
- Lack of transparent skill assessment and readiness tracking.
- Difficulty prioritizing the skills that require improvement.

## 💡 Proposed Solution

PlacePath addresses these challenges through a centralized placement preparation platform.

It combines opportunity management with a deterministic and explainable skill-gap analysis engine.

The platform helps students:

- Build and manage their professional profiles.
- Maintain their technical skills and proficiency levels.
- Discover relevant placement and internship opportunities.
- Understand skill matches and missing requirements.
- Calculate placement readiness using transparent formulas.
- Compare readiness across different job roles.
- Follow personalized, prerequisite-aware learning roadmaps.
- Verify skills through assessments and quizzes.
- Track applications and placement progress.

## ✨ Key Features

### 👨‍🎓 1. Student Management

- Student registration and login.
- Profile creation and management.
- Technical skill management.
- Resume upload and parsing.
- Student dashboard with placement insights.

### 🧠 2. Explainable Skill-Gap Analysis Engine

One of the core components of PlacePath.

- Compares student proficiency with job-role requirements.
- Calculates individual skill credits.
- Considers skill verification status.
- Identifies acquired, partially matched, and missing skills.
- Calculates weighted placement readiness.
- Prioritizes skills based on importance and improvement needs.
- Provides understandable explanations for matching results.

### 📊 3. Placement Readiness Analysis

- Overall readiness percentage.
- Job-role-based skill matching.
- Best-fit job role identification.
- Role comparison and ranking.
- Readiness visualization using charts.

### 🔄 4. What-If Skill Simulator

- Simulates improvements in student proficiency levels.
- Compares baseline and simulated readiness.
- Shows the impact of improving specific skills.
- Identifies opportunities that may become eligible after skill improvements.

### 📚 5. Personalized Learning Roadmap

- Identifies missing and partially matched skills.
- Considers skill prerequisites.
- Generates an ordered learning roadmap.
- Provides learning resources.
- Supports weekly study-plan generation.

### 📝 6. Skill Verification & Quizzes

- Skill-based multiple-choice assessments.
- Automated quiz evaluation.
- Skill verification based on assessment results.
- XP rewards for successful verification.

### 💼 7. Placement & Internship Management

- Browse placement and internship opportunities.
- Check eligibility requirements.
- View explainable matching scores.
- Apply for opportunities.
- Track application status and history.
- View application-related insights.

### 🛡️ 8. Admin Dashboard

- Student management.
- Job-role and skill management.
- Placement and internship management.
- Learning resource management.
- Quiz question management.
- Placement analytics and reporting.
- Branch-wise skill-deficit heatmaps.
- Applicant ranking and CSV export.

### 🏆 9. Gamification & Notifications

- XP points and levels.
- Learning streaks.
- Achievement badges.
- Activity tracking.
- Application and system notifications.

---

## 🏗️ System Architecture

PlacePath follows a modular client-server architecture.

```text
                  STUDENT / ADMIN
                         |
                         v
                FRONTEND APPLICATION
             HTML | CSS | JavaScript
                  Bootstrap 5
                    Chart.js
                         |
                         v
                  HTTP REQUESTS
                    REST APIs
                         |
                         v
                  FLASK BACKEND
                Application Factory
                    Blueprints
                         |
          +--------------+--------------+
          |              |              |
          v              v              v
      AUTH MODULE    STUDENT MODULE   ADMIN MODULE
          |              |              |
          +--------------+--------------+
                         |
                         v
                  SERVICE LAYER
          +--------------+--------------+
          |              |              |
          v              v              v
      Skill Engine   Resume Parser   Roadmap Engine
          |              |              |
          +--------------+--------------+
                         |
                         v
                   SQLALCHEMY ORM
                         |
                         v
                   DATABASE LAYER
                    SQLite / MySQL
```

### 🔄 Application Workflow

1. Students and administrators interact with the frontend.
2. JavaScript Fetch API sends HTTP requests to Flask REST endpoints.
3. Flask Blueprints route requests to the appropriate backend modules.
4. Backend services execute authentication, business logic, and skill analysis.
5. SQLAlchemy handles database operations.
6. The backend returns structured JSON responses.
7. The frontend dynamically displays the results through dashboards, tables, and charts.

---

## 🧮 Explainable Skill-Gap Calculation

PlacePath uses a deterministic Python-based skill engine instead of opaque AI-generated matching scores.

The calculations are based on student proficiency, required proficiency, verification status, skill weight, and importance.

### 1. Individual Skill Credit

[
Credit = \min\left(\frac{StudentLevel}{RequiredLevel},1\right)
\times VerificationFactor
]

Where:

- Verified skill = 1.0
- Unverified skill = 0.8

### 2. Overall Placement Readiness

[
Readiness =
\frac{\sum(Weight \times Credit)}{\sum Weight}
\times 100
]

### 3. Skill Classification

| Classification    | Condition        |
| ----------------- | ---------------- |
| Acquired          | Credit ≥ 0.9     |
| Partially Matched | 0 < Credit < 0.9 |
| Missing           | Credit = 0       |

### 4. Learning Priority

[
Priority = Weight \times (1-Credit)
\times ImportanceMultiplier
]

Importance multipliers:

| Skill Importance | Multiplier |
| ---------------- | ---------: |
| Critical         |        3.0 |
| Important        |        2.0 |
| Nice-to-have     |        1.0 |

These formulas make skill assessments transparent and explainable.

---

## 🛠️ Technology Stack

| Category             | Technologies                                  |
| -------------------- | --------------------------------------------- |
| Programming Language | Python 3.10+                                  |
| Backend Framework    | Flask                                         |
| Frontend             | HTML5, CSS3, JavaScript                       |
| CSS Framework        | Bootstrap 5                                   |
| API Communication    | REST APIs, JavaScript Fetch API               |
| ORM                  | SQLAlchemy                                    |
| Database             | SQLite, MySQL 8.0+                            |
| Data Visualization   | Chart.js                                      |
| Security             | Flask-WTF, CSRF Protection, Werkzeug Security |
| Testing              | Pytest                                        |
| Version Control      | Git, GitHub                                   |

---

## 📂 Project Structure

```text
PlacePath/
│
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── extensions.py
│   │   ├── models.py
│   │   │
│   │   └── blueprints/
│   │       ├── auth/
│   │       ├── student/
│   │       ├── admin/
│   │       └── other_modules/
│   │
│   ├── services/
│   │   ├── skill_engine.py
│   │   ├── resume_parser.py
│   │   └── roadmap.py
│   │
│   ├── uploads/
│   ├── tests/
│   ├── seed.py
│   ├── schema.sql
│   ├── requirements.txt
│   ├── run.py
│   └── README.md
│
├── frontend/
│   ├── HTML files
│   ├── CSS files
│   ├── JavaScript files
│   └── assets/
│
├── API_CONTRACT.md
├── pytest.ini
├── run.py
├── .gitignore
└── README.md
```

*The structure is a simplified overview; consult the repository for the complete implementation.*

---

## ⚙️ Installation & Setup

Follow these steps to run PlacePath locally.

### Prerequisites

- Python 3.10 or higher.
- Git.
- A code editor such as VS Code.
- A modern web browser.

### Step 1: Clone the Repository

```bash
git clone https://github.com/Amani-Bathini/placepath.git
```

### Step 2: Navigate to the Project

```bash
cd placepath
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment.

**Windows:**

```bash
venv\Scripts\activate
```

**Linux / macOS:**

```bash
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r backend/requirements.txt
```

### Step 5: Configure the Database

By default, PlacePath uses SQLite, so no additional database configuration is required.

For MySQL 8.0+, configure the `DATABASE_URL` environment variable.

**Windows CMD:**

```bash
set DATABASE_URL=mysql://username:password@localhost:3306/placepath_db
```

**Linux / macOS:**

```bash
export DATABASE_URL=mysql://username:password@localhost:3306/placepath_db
```

Replace the example database credentials with your local MySQL configuration.

### Step 6: Initialize the Database

Run the database seeding script:

```bash
python backend/seed.py
```

The seed script initializes sample data, including students, skills, job roles, learning resources, opportunities, and quiz questions.

The seeding process is designed to be idempotent.

### Step 7: Run the Application

```bash
python backend/run.py
```

The backend server starts at:

```text
http://127.0.0.1:5000
```

### Step 8: Check API Health

Open the following endpoint in your browser:

```text
http://127.0.0.1:5000/api/health
```

### Step 9: Run Tests

From the project root:

```bash
pytest backend/tests/test_models.py -v
```

---

## 🔗 REST API Documentation

PlacePath uses RESTful API endpoints to connect the frontend and backend.

All API responses follow a consistent JSON response structure.

**Example success response:**

```json
{
  "success": true,
  "data": {},
  "message": "Operation completed successfully"
}
```

### Main API Modules

| Module         | Endpoint Prefix       | Purpose                          |
| -------------- | --------------------- | -------------------------------- |
| Authentication | `/api/auth/`          | Registration, login, logout      |
| Student        | `/api/student/`       | Profile, skills, dashboard       |
| Skills         | `/api/skills/`        | Skill catalog and management     |
| Opportunities  | `/api/opportunities/` | Job and internship listings      |
| Applications   | `/api/applications/`  | Application tracking             |
| Analysis       | `/api/analysis/`      | Skill-gap and readiness analysis |
| Roadmap        | `/api/roadmap/`       | Personalized learning roadmaps   |
| Quizzes        | `/api/quizzes/`       | Skill verification               |
| Resume         | `/api/resume/`        | Resume parsing                   |
| Study Plan     | `/api/study-plan/`    | Weekly study plans               |
| Admin          | `/api/admin/`         | Management and analytics         |
| Notifications  | `/api/notifications/` | Notification management          |

For complete endpoint specifications, request payloads, response formats, and implementation details, refer to:

[📄 API_CONTRACT.md](API_CONTRACT.md)

---

## 🔐 Security

PlacePath incorporates security measures to protect application data and user sessions.

- Session-based authentication.
- Password hashing using Werkzeug Security.
- CSRF protection using Flask-WTF.
- Secure session cookies.
- Role-based access control.
- Input validation and error handling.
- Secure resume upload handling.

**Note:** Use dedicated demo credentials for local testing. Never commit real passwords, secret keys, database credentials, or private environment files to GitHub.

---

## 👥 Team Collaboration

PlacePath is developed as a collaborative project by a two-member team.

| Team Member   | Responsibility       |
| ------------- | -------------------- |
| Amani Bathini | Backend Development  |
| Team Member 2 | Frontend Development |

### Backend Contribution

- Flask application architecture.
- REST API development.
- Database design and integration.
- SQLAlchemy models and relationships.
- Explainable skill-gap analysis engine.
- Authentication and application business logic.

### Frontend Contribution

- User interface development.
- Responsive page design.
- JavaScript-based API integration.
- Dashboard and data visualization.
- Frontend and backend communication.

---

## 🚀 Future Enhancements

- Integration with external job portals.
- Advanced resume-based skill extraction.
- Expanded industry-specific skill recommendations.
- More personalized career guidance.
- Enhanced learning resource recommendations.
- Deployment with cloud infrastructure.
- Additional automated testing and performance improvements.

---

## 🎯 Project Impact

PlacePath aims to transform traditional placement preparation into a structured, measurable, and skill-oriented process.

By combining opportunity discovery, explainable skill analysis, learning roadmaps, and placement tracking, the platform helps students make informed decisions about their career preparation.

**The goal is simple: Help students identify their skill gaps, improve their readiness, and move closer to their career goals.**

---

## 👩‍💻 Project Team

**Developed by Amani Bathini & Team**

GitHub: [Amani-Bathini](https://github.com/Amani-Bathini)

Project Repository: [PlacePath](https://github.com/Amani-Bathini/placepath)

---

\<p align="center">   ⭐ If you find PlacePath interesting, consider giving this repository a star! \</p>
