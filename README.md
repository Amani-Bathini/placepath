# PlacePath – Smart Placement & Internship Portal with an Explainable Skill-Gap Tracker

PlacePath is a production-grade full-stack portal designed to bridge the gap between engineering students and high-impact placement/internship opportunities through **deterministic, explainable skill-gap analytics**.

---

## Architecture Overview

- **Backend:** Python Flask (Application Factory, Blueprints), SQLAlchemy ORM, Flask-WTF, Werkzeug Security.
- **Frontend (Developer 1):** HTML5, CSS3, JavaScript (Fetch + CSRF), Bootstrap 5, Chart.js.
- **Database:** SQLite by default (`placepath.db`), MySQL 8.0+ supported seamlessly through `DATABASE_URL`.
- **Explainable Analytics:** Pure Python Skill Engine enforcing transparent mathematical matching formulas without opaque AI black boxes.

```
backend/
    app/
        __init__.py          # Flask App Factory, Error Handlers, Blueprint registration
        config.py            # Development, Testing, Production configurations
        extensions.py        # db (SQLAlchemy), csrf (CSRFProtect)
        models.py            # 17 SQLAlchemy entities with full relationships & indexes
        blueprints/          # Modular route controllers (auth, student, admin, etc.)
    services/                # Core business logic (skill_engine, resume_parser, roadmap, etc.)
    uploads/                 # Secure resume storage
    seed.py                  # Comprehensive, idempotent database seeder
    schema.sql               # Pure MySQL production DDL schema
    requirements.txt         # Pinned backend dependencies
    run.py                   # Server entrypoint
    README.md                # Backend setup guide
    tests/                   # Pytest test suite
```

---

## Quickstart & Installation

### 1. Prerequisites
- Python 3.10+ (Tested on Python 3.13)
- Virtual Environment (`venv`)

### 2. Activate Virtual Environment & Install Dependencies
```bash
# In the project root:
.\venv\Scripts\activate       # On Windows
# source venv/bin/activate    # On Linux / macOS

pip install -r backend/requirements.txt
```

### 3. Database Configuration
By default, the backend runs on **SQLite** (`backend/placepath.db`) with zero configuration required.

To connect to a **MySQL** database, simply set the `DATABASE_URL` environment variable:
```bash
# Example MySQL connection string:
set DATABASE_URL=mysql://username:password@localhost:3306/placepath_db
```

### 4. Seed Database
The seeding script creates all 17 tables, 1 Admin, 8 Students across CSE/IT/ECE, 26 Skills, Prerequisites DAG, 6 Job Roles, 78+ Learning Resources, 12 Opportunities, Applications across all statuses, and 40 Quiz MCQs:
```bash
python backend/seed.py
```
*(The script is completely idempotent and safe to run multiple times).*

### 5. Run the Server
```bash
python backend/run.py
```
The server starts at `http://127.0.0.1:5000` with the health check live at:
`http://127.0.0.1:5000/api/health`

### 6. Run the Test Suite
```bash
pytest backend/tests/test_models.py -v
```

---

## Demo Credentials (Seeded)

### Admin / Placement Officer
- **Email:** `admin@placepath.edu`
- **Password:** `Admin@123`

### Students (Sample Cohort)
| Student Name | Roll Number | Department | Email | Password |
| :--- | :--- | :--- | :--- | :--- |
| **Aarav Sharma** | `21CSE001` | CSE | `aarav.sharma@placepath.edu` | `Student@123` |
| **Priya Nair** | `21CSE042` | CSE | `priya.nair@placepath.edu` | `Student@123` |
| **Rohit Verma** | `21IT015` | IT | `rohit.verma@placepath.edu` | `Student@123` |
| **Ananya Iyer** | `21IT028` | IT | `ananya.iyer@placepath.edu` | `Student@123` |
| **Karthik Rajan** | `22ECE009` | ECE | `karthik.rajan@placepath.edu` | `Student@123` |
| **Sneha Patel** | `22CSE055` | CSE | `sneha.patel@placepath.edu` | `Student@123` |
| **Vikram Singh** | `22IT044` | IT | `vikram.singh@placepath.edu` | `Student@123` |
| **Meera Deshmukh**| `21ECE071` | ECE | `meera.deshmukh@placepath.edu`| `Student@123` |

---

## Explainable Skill-Gap Formula Specification

1. **Per-Skill Credit:**
   $$\text{credit} = \min\left(\frac{\text{student\_level}}{\text{required\_level}}, 1.0\right) \times (1.0 \text{ if verified else } 0.8)$$

2. **Overall Readiness Percentage:**
   $$\text{readiness} = \left( \frac{\sum (\text{weight} \times \text{credit})}{\sum \text{weight}} \right) \times 100$$

3. **Classification:**
   - $\text{Acquired}$: $\text{credit} \ge 0.9$
   - $\text{Partially matched}$: $0 < \text{credit} < 0.9$
   - $\text{Missing}$: $\text{credit} == 0$

4. **Learning Priority:**
   $$\text{priority} = \text{weight} \times (1 - \text{credit}) \times \text{importance\_multiplier}$$
   - `Critical` multiplier = $3.0$
   - `Important` multiplier = $2.0$
   - `Nice-to-have` multiplier = $1.0$

---

## API Documentation
See [API_CONTRACT.md](API_CONTRACT.md) for full endpoint specifications, request payloads, and response envelopes.
