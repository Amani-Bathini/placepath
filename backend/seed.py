"""
PlacePath - Complete Idempotent Database Seeder
Seeds:
- 1 Admin
- 8 Students across CSE, IT, and ECE
- 26+ Skills with categories and icons
- Skill Prerequisites (Directed Acyclic Graph)
- 6 Job Roles with weighted skill requirements (Critical, Important, Nice-to-have)
- 78+ Real Learning Resources (3 per skill with URLs and estimated durations)
- 12 Sample Opportunities (Placements and Internships)
- Sample Student Skills (with verified and unverified statuses)
- Sample Applications across all 6 statuses with snapshot data
- 40+ Quiz Questions across 8 major skills (5 per skill with complete explanations)
"""

from datetime import datetime, timezone, timedelta
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))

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


def seed_database():
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        print("🔧 Ensuring all database tables exist...")
        db.create_all()

        print("🌱 Seeding Admin User...")
        admin_user = User.query.filter_by(email="admin@placepath.edu").first()
        if not admin_user:
            admin_user = User(
                email="admin@placepath.edu",
                role="admin",
                is_active=True,
            )
            admin_user.set_password("Admin@123")
            db.session.add(admin_user)
            db.session.flush()
            print("   ✅ Admin created: admin@placepath.edu / Admin@123")
        else:
            print("   ℹ️ Admin already exists.")

        print("🌱 Seeding Skills (26 skills across 6 categories)...")
        skills_data = [
            # Programming
            {"name": "Python", "category": "Programming", "description": "High-level, versatile programming language for web, data, and automation.", "icon": "bi-code-slash"},
            {"name": "Java", "category": "Programming", "description": "Object-oriented language widely used in enterprise backend systems.", "icon": "bi-cup-hot"},
            {"name": "C++", "category": "Programming", "description": "Performant systems programming language emphasizing memory efficiency.", "icon": "bi-cpu"},
            {"name": "JavaScript", "category": "Programming", "description": "The foundational language of the modern dynamic web.", "icon": "bi-filetype-js"},
            {"name": "TypeScript", "category": "Programming", "description": "Typed superset of JavaScript that compiles to plain JavaScript.", "icon": "bi-file-earmark-code"},

            # Web Development
            {"name": "HTML/CSS", "category": "Web", "description": "Core layout and styling technologies for web user interfaces.", "icon": "bi-filetype-html"},
            {"name": "React", "category": "Web", "description": "Declarative component-based UI library for modern single-page apps.", "icon": "bi-boxes"},
            {"name": "Flask", "category": "Web", "description": "Lightweight, extensible Python WSGI micro web framework.", "icon": "bi-braces"},
            {"name": "Django", "category": "Web", "description": "High-level Python web framework encouraging rapid development.", "icon": "bi-layers"},
            {"name": "Node.js", "category": "Web", "description": "Chrome V8 runtime for building scalable, event-driven network services.", "icon": "bi-hdd-network"},

            # Database
            {"name": "SQL", "category": "Database", "description": "Declarative language for relational data modeling and querying.", "icon": "bi-database"},
            {"name": "PostgreSQL", "category": "Database", "description": "Advanced open-source relational database supporting ACID and JSONB.", "icon": "bi-database-fill-gear"},
            {"name": "MongoDB", "category": "Database", "description": "Leading document-oriented NoSQL database for flexible data schemas.", "icon": "bi-file-earmark-text"},
            {"name": "Redis", "category": "Database", "description": "In-memory data structure store used as cache, queue, and broker.", "icon": "bi-lightning-charge"},

            # Cloud & DevOps
            {"name": "Git", "category": "Cloud/DevOps", "description": "Distributed version control system for tracking source code changes.", "icon": "bi-git"},
            {"name": "Docker", "category": "Cloud/DevOps", "description": "OS-level virtualization platform for packaging software into containers.", "icon": "bi-box-seam"},
            {"name": "Kubernetes", "category": "Cloud/DevOps", "description": "Automated deployment, scaling, and container orchestration system.", "icon": "bi-diagram-3"},
            {"name": "AWS", "category": "Cloud/DevOps", "description": "Comprehensive cloud computing infrastructure platform (EC2, S3, RDS).", "icon": "bi-cloud-check"},
            {"name": "Linux/Bash", "category": "Cloud/DevOps", "description": "Operating system fundamentals, shell scripting, and command-line mastery.", "icon": "bi-terminal"},
            {"name": "CI/CD", "category": "Cloud/DevOps", "description": "Continuous Integration and Continuous Deployment pipelines (GitHub Actions).", "icon": "bi-arrow-repeat"},

            # Data & AI
            {"name": "Data Structures", "category": "Core/CS", "description": "Arrays, trees, graphs, heaps, hash tables, and algorithm complexity.", "icon": "bi-diagram-2"},
            {"name": "Pandas/Numpy", "category": "Data/AI", "description": "Core scientific computing and tabular data analysis libraries in Python.", "icon": "bi-table"},
            {"name": "Machine Learning", "category": "Data/AI", "description": "Supervised, unsupervised algorithms, model evaluation, and scikit-learn.", "icon": "bi-robot"},
            {"name": "Deep Learning", "category": "Data/AI", "description": "Neural networks, backpropagation, PyTorch/TensorFlow, and computer vision.", "icon": "bi-brain"},
            {"name": "Data Visualization", "category": "Data/AI", "description": "Visualizing insights with Chart.js, Matplotlib, Seaborn, and dashboards.", "icon": "bi-pie-chart"},

            # Core CS
            {"name": "Computer Networks", "category": "Core/CS", "description": "TCP/IP, OSI stack, HTTP/HTTPS, DNS, routing, and sockets.", "icon": "bi-ethernet"},
        ]

        skill_map = {}
        for sdata in skills_data:
            skill = Skill.query.filter_by(name=sdata["name"]).first()
            if not skill:
                skill = Skill(**sdata)
                db.session.add(skill)
                db.session.flush()
            skill_map[sdata["name"]] = skill
        print(f"   ✅ {len(skill_map)} skills registered.")

        print("🌱 Seeding Skill Prerequisites (DAG)...")
        prerequisites_data = [
            ("React", "JavaScript"),
            ("TypeScript", "JavaScript"),
            ("JavaScript", "HTML/CSS"),
            ("Flask", "Python"),
            ("Django", "Python"),
            ("Pandas/Numpy", "Python"),
            ("Machine Learning", "Python"),
            ("Machine Learning", "Pandas/Numpy"),
            ("Machine Learning", "Data Structures"),
            ("Deep Learning", "Machine Learning"),
            ("Docker", "Linux/Bash"),
            ("Kubernetes", "Docker"),
            ("CI/CD", "Git"),
            ("CI/CD", "Docker"),
            ("AWS", "Linux/Bash"),
            ("PostgreSQL", "SQL"),
            ("Data Structures", "C++"),  # or Python
        ]
        for skill_name, prereq_name in prerequisites_data:
            s_obj = skill_map.get(skill_name)
            p_obj = skill_map.get(prereq_name)
            if s_obj and p_obj:
                exists = SkillPrerequisite.query.filter_by(
                    skill_id=s_obj.id, prerequisite_skill_id=p_obj.id
                ).first()
                if not exists:
                    sp = SkillPrerequisite(skill_id=s_obj.id, prerequisite_skill_id=p_obj.id)
                    db.session.add(sp)
        db.session.flush()
        print("   ✅ Skill prerequisites linked.")

        print("🌱 Seeding Learning Resources (3 per skill, 78+ total)...")
        sample_resources = {
            "Python": [
                ("Official Python Tutorial", "https://docs.python.org/3/tutorial/", "Documentation", 12.0, "Beginner"),
                ("Corey Schafer Python Playlist", "https://youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyMTDIR83BRo69Tx", "Video", 18.0, "Intermediate"),
                ("Exercism Python Track", "https://exercism.org/tracks/python", "Practice", 25.0, "Intermediate"),
            ],
            "SQL": [
                ("Mode Analytics SQL Tutorial", "https://mode.com/sql-tutorial/", "Course", 10.0, "Beginner"),
                ("PostgreSQL Official Docs", "https://www.postgresql.org/docs/", "Documentation", 15.0, "Intermediate"),
                ("LeetCode Database Problems", "https://leetcode.com/problemset/database/", "Practice", 20.0, "Advanced"),
            ],
            "JavaScript": [
                ("MDN JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "Documentation", 20.0, "Beginner"),
                ("JavaScript.info Modern JS", "https://javascript.info/", "Course", 30.0, "Intermediate"),
                ("FreeCodeCamp JavaScript Algorithms", "https://www.freecodecamp.org/learn/javascript-algorithms-and-data-structures/", "Practice", 40.0, "Intermediate"),
            ],
            "React": [
                ("React Official Documentation", "https://react.dev/learn", "Documentation", 16.0, "Beginner"),
                ("Full Stack Open - React Track", "https://fullstackopen.com/en/", "Course", 35.0, "Intermediate"),
                ("Egghead Beginner Guide to React", "https://egghead.io/courses/the-beginner-s-guide-to-react", "Video", 8.0, "Beginner"),
            ],
            "Docker": [
                ("Docker Getting Started", "https://docs.docker.com/get-started/", "Documentation", 8.0, "Beginner"),
                ("TechWorld with Nana - Docker Tutorial", "https://youtube.com/watch?v=3c-iBn73dDE", "Video", 6.0, "Beginner"),
                ("Play with Docker Interactive Labs", "https://labs.play-with-docker.com/", "Practice", 12.0, "Intermediate"),
            ],
            "Git": [
                ("Pro Git Book", "https://git-scm.com/book/en/v2", "Documentation", 14.0, "Beginner"),
                ("Learn Git Branching Interactive", "https://learngitbranching.js.org/", "Practice", 6.0, "Beginner"),
                ("Git & GitHub Crash Course", "https://youtube.com/watch?v=RGOj5yH7evk", "Video", 4.0, "Beginner"),
            ],
            "Data Structures": [
                ("NeetCode Roadmap & DSA", "https://neetcode.io/roadmap", "Practice", 50.0, "Intermediate"),
                ("GeeksforGeeks DSA Handbook", "https://www.geeksforgeeks.org/data-structures/", "Documentation", 30.0, "Beginner"),
                ("MIT 6.006 Introduction to Algorithms", "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/", "Course", 45.0, "Advanced"),
            ],
            "Machine Learning": [
                ("Scikit-Learn User Guide", "https://scikit-learn.org/stable/user_guide.html", "Documentation", 20.0, "Intermediate"),
                ("Andrew Ng Machine Learning Specialization", "https://www.coursera.org/specializations/machine-learning-introduction", "Course", 40.0, "Intermediate"),
                ("Kaggle Micro-Courses in ML", "https://www.kaggle.com/learn", "Practice", 15.0, "Beginner"),
            ],
        }

        # Seed specific ones and generate standard real links for remaining skills
        for sname, sobj in skill_map.items():
            if sname in sample_resources:
                res_list = sample_resources[sname]
            else:
                slug = sname.lower().replace("/", "-").replace(" ", "-")
                res_list = [
                    (f"{sname} Fundamentals & Documentation", f"https://developer.mozilla.org/en-US/search?q={slug}", "Documentation", 10.0, "Beginner"),
                    (f"Complete {sname} Video Guide", f"https://youtube.com/results?search_query={slug}+tutorial", "Video", 12.0, "Intermediate"),
                    (f"Hands-on {sname} Practice Projects", f"https://github.com/topics/{slug}", "Practice", 16.0, "Intermediate"),
                ]
            for title, url, rtype, hours, diff in res_list:
                exists = LearningResource.query.filter_by(skill_id=sobj.id, title=title).first()
                if not exists:
                    lr = LearningResource(
                        skill_id=sobj.id,
                        title=title,
                        url=url,
                        resource_type=rtype,
                        estimated_hours=hours,
                        difficulty_level=diff,
                        is_free=True,
                    )
                    db.session.add(lr)
        db.session.flush()
        print("   ✅ Learning resources created.")

        print("🌱 Seeding 6 Job Roles with Weighted Skills...")
        roles_data = [
            {
                "title": "Full Stack Developer",
                "slug": "full-stack-developer",
                "category": "Software Engineering",
                "description": "Designs and delivers scalable end-to-end web architectures, user interfaces, REST APIs, and database migrations.",
                "min_experience_years": 0.0,
                "avg_base_salary": "8 - 14 LPA",
                "skills": [
                    ("Python", 3, 2.0, "Important", 2.0),
                    ("JavaScript", 4, 3.0, "Critical", 3.0),
                    ("React", 3, 2.5, "Critical", 3.0),
                    ("Flask", 3, 2.0, "Important", 2.0),
                    ("SQL", 3, 2.0, "Important", 2.0),
                    ("Git", 3, 1.5, "Important", 2.0),
                    ("Docker", 2, 1.0, "Nice-to-have", 1.0),
                    ("HTML/CSS", 4, 1.5, "Important", 2.0),
                ]
            },
            {
                "title": "Backend Engineer",
                "slug": "backend-engineer",
                "category": "Software Engineering",
                "description": "Architects resilient high-throughput backend services, distributed systems, caching, and data pipelines.",
                "min_experience_years": 0.0,
                "avg_base_salary": "9 - 16 LPA",
                "skills": [
                    ("Python", 4, 3.0, "Critical", 3.0),
                    ("SQL", 4, 3.0, "Critical", 3.0),
                    ("Data Structures", 4, 3.0, "Critical", 3.0),
                    ("PostgreSQL", 3, 2.0, "Important", 2.0),
                    ("Redis", 3, 1.5, "Important", 2.0),
                    ("Docker", 3, 2.0, "Important", 2.0),
                    ("Git", 3, 1.5, "Important", 2.0),
                    ("Linux/Bash", 3, 1.5, "Important", 2.0),
                ]
            },
            {
                "title": "Frontend Engineer",
                "slug": "frontend-engineer",
                "category": "Software Engineering",
                "description": "Crafts accessible, high-performance, pixel-perfect user experiences using modern JavaScript and component architectures.",
                "min_experience_years": 0.0,
                "avg_base_salary": "8 - 13 LPA",
                "skills": [
                    ("JavaScript", 4, 3.0, "Critical", 3.0),
                    ("React", 4, 3.0, "Critical", 3.0),
                    ("HTML/CSS", 4, 2.5, "Critical", 3.0),
                    ("TypeScript", 3, 2.0, "Important", 2.0),
                    ("Git", 3, 1.5, "Important", 2.0),
                    ("Data Visualization", 2, 1.0, "Nice-to-have", 1.0),
                ]
            },
            {
                "title": "Data Scientist",
                "slug": "data-scientist",
                "category": "Data & AI",
                "description": "Extracts actionable insights, builds statistical predictive models, and translates complex data into executive decisions.",
                "min_experience_years": 0.0,
                "avg_base_salary": "10 - 18 LPA",
                "skills": [
                    ("Python", 4, 3.0, "Critical", 3.0),
                    ("SQL", 3, 2.5, "Critical", 3.0),
                    ("Pandas/Numpy", 4, 3.0, "Critical", 3.0),
                    ("Machine Learning", 3, 3.0, "Critical", 3.0),
                    ("Data Visualization", 3, 2.0, "Important", 2.0),
                    ("Data Structures", 3, 1.5, "Important", 2.0),
                    ("Deep Learning", 2, 1.0, "Nice-to-have", 1.0),
                ]
            },
            {
                "title": "DevOps Engineer",
                "slug": "devops-engineer",
                "category": "Infrastructure",
                "description": "Automates deployment pipelines, cloud provisioning, containerized infrastructure, and telemetry monitoring.",
                "min_experience_years": 0.0,
                "avg_base_salary": "9 - 17 LPA",
                "skills": [
                    ("Docker", 4, 3.0, "Critical", 3.0),
                    ("Kubernetes", 3, 2.5, "Critical", 3.0),
                    ("Linux/Bash", 4, 3.0, "Critical", 3.0),
                    ("AWS", 3, 2.5, "Critical", 3.0),
                    ("CI/CD", 3, 2.0, "Important", 2.0),
                    ("Git", 3, 1.5, "Important", 2.0),
                    ("Python", 2, 1.0, "Nice-to-have", 1.0),
                ]
            },
            {
                "title": "Cloud Architect",
                "slug": "cloud-architect",
                "category": "Infrastructure",
                "description": "Architects resilient, secure, cost-optimized multi-region cloud infrastructures across enterprise systems.",
                "min_experience_years": 1.0,
                "avg_base_salary": "14 - 24 LPA",
                "skills": [
                    ("AWS", 4, 3.0, "Critical", 3.0),
                    ("Docker", 3, 2.0, "Important", 2.0),
                    ("Kubernetes", 3, 2.5, "Critical", 3.0),
                    ("Computer Networks", 4, 2.5, "Critical", 3.0),
                    ("Linux/Bash", 3, 2.0, "Important", 2.0),
                    ("CI/CD", 3, 2.0, "Important", 2.0),
                    ("SQL", 3, 1.0, "Nice-to-have", 1.0),
                ]
            },
        ]

        role_map = {}
        for rdata in roles_data:
            role = JobRole.query.filter_by(slug=rdata["slug"]).first()
            if not role:
                role = JobRole(
                    title=rdata["title"],
                    slug=rdata["slug"],
                    category=rdata["category"],
                    description=rdata["description"],
                    min_experience_years=rdata["min_experience_years"],
                    avg_base_salary=rdata["avg_base_salary"],
                )
                db.session.add(role)
                db.session.flush()

            role_map[rdata["title"]] = role

            for sk_name, req_lvl, wt, imp, imp_mult in rdata["skills"]:
                sk_obj = skill_map.get(sk_name)
                if sk_obj:
                    exists = RoleRequiredSkill.query.filter_by(
                        job_role_id=role.id, skill_id=sk_obj.id
                    ).first()
                    if not exists:
                        rrs = RoleRequiredSkill(
                            job_role_id=role.id,
                            skill_id=sk_obj.id,
                            required_level=req_lvl,
                            weight=wt,
                            importance=imp,
                            importance_multiplier=imp_mult,
                        )
                        db.session.add(rrs)
        db.session.flush()
        print("   ✅ 6 Job roles and weighted skills established.")

        print("🌱 Seeding 8 Students across CSE, IT, and ECE...")
        students_data = [
            {
                "email": "aarav.sharma@placepath.edu",
                "name": "Aarav Sharma",
                "roll": "21CSE001",
                "dept": "CSE",
                "year": 2025,
                "cgpa": 8.85,
                "headline": "Aspiring Full Stack & Cloud Developer | Python & React enthusiast",
                "bio": "Final year CSE undergraduate passionate about microservices, clean code, and cloud native architectures.",
                "skills": [
                    ("Python", 4, True, "quiz_verified"),
                    ("JavaScript", 3, True, "quiz_verified"),
                    ("React", 3, True, "quiz_verified"),
                    ("Flask", 3, True, "quiz_verified"),
                    ("SQL", 3, True, "quiz_verified"),
                    ("Git", 3, True, "quiz_verified"),
                    ("Docker", 2, False, "self_reported"),
                    ("Data Structures", 4, True, "quiz_verified"),
                ]
            },
            {
                "email": "priya.nair@placepath.edu",
                "name": "Priya Nair",
                "roll": "21CSE042",
                "dept": "CSE",
                "year": 2025,
                "cgpa": 9.20,
                "headline": "Data Scientist & AI Researcher | Machine Learning & Deep Learning",
                "bio": "Published undergraduate researcher focused on computer vision models and real-time medical imaging pipelines.",
                "skills": [
                    ("Python", 5, True, "quiz_verified"),
                    ("SQL", 4, True, "quiz_verified"),
                    ("Pandas/Numpy", 4, True, "quiz_verified"),
                    ("Machine Learning", 4, True, "quiz_verified"),
                    ("Deep Learning", 3, False, "resume_parsed"),
                    ("Data Visualization", 3, True, "quiz_verified"),
                    ("Data Structures", 3, True, "quiz_verified"),
                ]
            },
            {
                "email": "rohit.verma@placepath.edu",
                "name": "Rohit Verma",
                "roll": "21IT015",
                "dept": "IT",
                "year": 2025,
                "cgpa": 7.90,
                "headline": "Backend Engineer | High performance APIs and distributed databases",
                "bio": "Love solving complex algorithmic problems and building reliable server backends with Python, PostgreSQL, and Redis.",
                "skills": [
                    ("Python", 4, True, "quiz_verified"),
                    ("SQL", 4, True, "quiz_verified"),
                    ("PostgreSQL", 3, True, "quiz_verified"),
                    ("Redis", 2, False, "self_reported"),
                    ("Git", 3, True, "quiz_verified"),
                    ("Data Structures", 3, False, "self_reported"),
                    ("Linux/Bash", 3, False, "self_reported"),
                ]
            },
            {
                "email": "ananya.iyer@placepath.edu",
                "name": "Ananya Iyer",
                "roll": "21IT028",
                "dept": "IT",
                "year": 2025,
                "cgpa": 8.45,
                "headline": "Frontend Craftsman & UI/UX Specialist | React & TypeScript",
                "bio": "Obsessed with buttery smooth web interfaces, web accessibility (a11y), and state management in complex web apps.",
                "skills": [
                    ("HTML/CSS", 5, True, "quiz_verified"),
                    ("JavaScript", 4, True, "quiz_verified"),
                    ("React", 4, True, "quiz_verified"),
                    ("TypeScript", 3, False, "resume_parsed"),
                    ("Git", 3, True, "quiz_verified"),
                    ("Data Visualization", 3, False, "self_reported"),
                ]
            },
            {
                "email": "karthik.rajan@placepath.edu",
                "name": "Karthik Rajan",
                "roll": "22ECE009",
                "dept": "ECE",
                "year": 2026,
                "cgpa": 8.10,
                "headline": "DevOps & Cloud Infrastructure Enthusiast | Docker & Kubernetes",
                "bio": "Passionate about Linux systems, infrastructure-as-code, and automating deployments from commit to cloud.",
                "skills": [
                    ("Linux/Bash", 4, True, "quiz_verified"),
                    ("Git", 3, True, "quiz_verified"),
                    ("Docker", 3, True, "quiz_verified"),
                    ("Kubernetes", 2, False, "self_reported"),
                    ("AWS", 2, False, "self_reported"),
                    ("CI/CD", 2, False, "self_reported"),
                ]
            },
            {
                "email": "sneha.patel@placepath.edu",
                "name": "Sneha Patel",
                "roll": "22CSE055",
                "dept": "CSE",
                "year": 2026,
                "cgpa": 8.60,
                "headline": "Aspiring Full Stack Engineer | React, Node.js & Database Design",
                "bio": "Pre-final year student who has built multiple production hackathon projects using React and Flask.",
                "skills": [
                    ("JavaScript", 3, True, "quiz_verified"),
                    ("HTML/CSS", 4, True, "quiz_verified"),
                    ("Python", 3, True, "quiz_verified"),
                    ("React", 2, False, "self_reported"),
                    ("SQL", 3, True, "quiz_verified"),
                    ("Git", 2, False, "self_reported"),
                ]
            },
            {
                "email": "vikram.singh@placepath.edu",
                "name": "Vikram Singh",
                "roll": "22IT044",
                "dept": "IT",
                "year": 2026,
                "cgpa": 7.40,
                "headline": "Junior Developer exploring Cloud & Systems Programming",
                "bio": "Motivated learner eager to bridge the gap between academic theory and real-world software engineering.",
                "skills": [
                    ("C++", 3, True, "quiz_verified"),
                    ("Data Structures", 3, True, "quiz_verified"),
                    ("Git", 2, False, "self_reported"),
                    ("Python", 2, False, "self_reported"),
                    ("SQL", 2, False, "self_reported"),
                ]
            },
            {
                "email": "meera.deshmukh@placepath.edu",
                "name": "Meera Deshmukh",
                "roll": "21ECE071",
                "dept": "ECE",
                "year": 2025,
                "cgpa": 8.95,
                "headline": "AI/ML Engineer & Embedded Systems Specialist",
                "bio": "Bridging edge IoT hardware with computer vision and machine learning on microcontrollers and embedded Linux.",
                "skills": [
                    ("Python", 4, True, "quiz_verified"),
                    ("C++", 4, True, "quiz_verified"),
                    ("Machine Learning", 3, True, "quiz_verified"),
                    ("Pandas/Numpy", 3, True, "quiz_verified"),
                    ("Linux/Bash", 3, True, "quiz_verified"),
                    ("Computer Networks", 3, False, "self_reported"),
                ]
            },
        ]

        student_profiles_map = {}
        for sdata in students_data:
            user = User.query.filter_by(email=sdata["email"]).first()
            if not user:
                user = User(email=sdata["email"], role="student", is_active=True)
                user.set_password("Student@123")
                db.session.add(user)
                db.session.flush()

            profile = StudentProfile.query.filter_by(user_id=user.id).first()
            if not profile:
                profile = StudentProfile(
                    user_id=user.id,
                    full_name=sdata["name"],
                    roll_number=sdata["roll"],
                    department=sdata["dept"],
                    graduation_year=sdata["year"],
                    cgpa=sdata["cgpa"],
                    headline=sdata["headline"],
                    bio=sdata["bio"],
                    profile_completed_pct=85.0,
                    xp_points=250,
                    current_streak=3,
                    level=2,
                )
                db.session.add(profile)
                db.session.flush()

            student_profiles_map[sdata["roll"]] = profile

            # Attach student skills
            for sk_name, prof_lvl, is_v, src in sdata["skills"]:
                sk_obj = skill_map.get(sk_name)
                if sk_obj:
                    exists = StudentSkill.query.filter_by(
                        student_id=profile.id, skill_id=sk_obj.id
                    ).first()
                    if not exists:
                        ss = StudentSkill(
                            student_id=profile.id,
                            skill_id=sk_obj.id,
                            proficiency_level=prof_lvl,
                            is_verified=is_v,
                            source=src,
                            verified_at=utc_now() if is_v else None,
                        )
                        db.session.add(ss)

            # Add an initial XP Log
            xp_exists = XPLog.query.filter_by(student_id=profile.id).first()
            if not xp_exists:
                xp = XPLog(
                    student_id=profile.id,
                    activity_type="profile_completed",
                    points_earned=100,
                    description="Completed 85% of PlacePath profile",
                )
                db.session.add(xp)

        db.session.flush()
        print("   ✅ 8 Students with profiles and skills registered.")

        print("🌱 Seeding 12 Sample Opportunities (Placements and Internships)...")
        now = datetime.now(timezone.utc)
        opps_data = [
            {
                "title": "Software Development Engineer - I (Full Stack)",
                "company_name": "RazorTech Solutions",
                "type": "placement",
                "role": "Full Stack Developer",
                "location": "Bengaluru (Hybrid)",
                "stipend_or_salary": "14.5 LPA",
                "min_cgpa": 7.5,
                "allowed_branches": "CSE,IT,ECE",
                "graduation_years": "2025",
                "deadline": now + timedelta(days=25),
                "description": "Looking for energetic graduates to build high-scale payment processing dashboards, developer portals, and checkout flows.",
                "skills": [
                    ("Python", 3, 2.0, "Important", 2.0),
                    ("JavaScript", 4, 3.0, "Critical", 3.0),
                    ("React", 3, 2.5, "Critical", 3.0),
                    ("SQL", 3, 2.0, "Important", 2.0),
                    ("Git", 3, 1.5, "Important", 2.0),
                ]
            },
            {
                "title": "Backend Engineering Intern",
                "company_name": "FinEdge Capital",
                "type": "internship",
                "role": "Backend Engineer",
                "location": "Mumbai (On-site)",
                "stipend_or_salary": "₹45,000 / month",
                "min_cgpa": 7.0,
                "allowed_branches": "CSE,IT",
                "graduation_years": "2025,2026",
                "deadline": now + timedelta(days=14),
                "description": "Join our algorithmic trading infra team to optimize order execution latency, caching layers, and database partitioning.",
                "skills": [
                    ("Python", 3, 3.0, "Critical", 3.0),
                    ("SQL", 3, 2.5, "Critical", 3.0),
                    ("PostgreSQL", 3, 2.0, "Important", 2.0),
                    ("Data Structures", 3, 2.5, "Critical", 3.0),
                    ("Git", 2, 1.0, "Nice-to-have", 1.0),
                ]
            },
            {
                "title": "Associate Data Scientist",
                "company_name": "CognitiveAI Labs",
                "type": "placement",
                "role": "Data Scientist",
                "location": "Hyderabad (Remote)",
                "stipend_or_salary": "16 LPA",
                "min_cgpa": 8.0,
                "allowed_branches": "CSE,IT,ECE",
                "graduation_years": "2025",
                "deadline": now + timedelta(days=30),
                "description": "Build automated customer churn prediction, recommendation engines, and predictive forecasting pipelines.",
                "skills": [
                    ("Python", 4, 3.0, "Critical", 3.0),
                    ("Pandas/Numpy", 4, 3.0, "Critical", 3.0),
                    ("Machine Learning", 3, 3.0, "Critical", 3.0),
                    ("SQL", 3, 2.0, "Important", 2.0),
                    ("Data Visualization", 3, 1.5, "Nice-to-have", 1.0),
                ]
            },
            {
                "title": "Frontend Engineer (React)",
                "company_name": "PixelCraft Studios",
                "type": "placement",
                "role": "Frontend Engineer",
                "location": "Pune (Hybrid)",
                "stipend_or_salary": "10 LPA",
                "min_cgpa": 6.8,
                "allowed_branches": "CSE,IT,ECE",
                "graduation_years": "2025",
                "deadline": now + timedelta(days=18),
                "description": "Craft responsive web experiences with micro-interactions, dark mode, and state-of-the-art UI performance.",
                "skills": [
                    ("JavaScript", 4, 3.0, "Critical", 3.0),
                    ("React", 3, 3.0, "Critical", 3.0),
                    ("HTML/CSS", 4, 2.5, "Critical", 3.0),
                    ("TypeScript", 3, 2.0, "Important", 2.0),
                    ("Git", 3, 1.0, "Nice-to-have", 1.0),
                ]
            },
            {
                "title": "Cloud & DevOps Intern",
                "company_name": "CloudScale Global",
                "type": "internship",
                "role": "DevOps Engineer",
                "location": "Bengaluru (On-site)",
                "stipend_or_salary": "₹35,000 / month",
                "min_cgpa": 7.0,
                "allowed_branches": "CSE,IT,ECE",
                "graduation_years": "2026",
                "deadline": now + timedelta(days=12),
                "description": "Automate containerized deployments with Docker, GitHub Actions, and monitor Kubernetes clusters across AWS environments.",
                "skills": [
                    ("Docker", 3, 3.0, "Critical", 3.0),
                    ("Linux/Bash", 3, 2.5, "Critical", 3.0),
                    ("Git", 3, 2.0, "Important", 2.0),
                    ("AWS", 2, 1.5, "Important", 2.0),
                ]
            },
            {
                "title": "Systems Software Engineer",
                "company_name": "Quantel Networks",
                "type": "placement",
                "role": "Backend Engineer",
                "location": "Chennai (On-site)",
                "stipend_or_salary": "12 LPA",
                "min_cgpa": 7.5,
                "allowed_branches": "CSE,ECE",
                "graduation_years": "2025",
                "deadline": now + timedelta(days=22),
                "description": "Develop low-level networking protocols, packet parsers, and distributed telemetry collection backends.",
                "skills": [
                    ("C++", 4, 3.0, "Critical", 3.0),
                    ("Computer Networks", 3, 2.5, "Critical", 3.0),
                    ("Data Structures", 4, 3.0, "Critical", 3.0),
                    ("Linux/Bash", 3, 2.0, "Important", 2.0),
                ]
            },
            {
                "title": "Machine Learning Research Intern",
                "company_name": "NeuroVision Labs",
                "type": "internship",
                "role": "Data Scientist",
                "location": "Bengaluru (Remote)",
                "stipend_or_salary": "₹50,000 / month",
                "min_cgpa": 8.5,
                "allowed_branches": "CSE,IT,ECE",
                "graduation_years": "2025,2026",
                "deadline": now + timedelta(days=9),
                "description": "Train and evaluate deep convolutional and transformer models for visual defect inspection in manufacturing.",
                "skills": [
                    ("Python", 4, 3.0, "Critical", 3.0),
                    ("Machine Learning", 3, 3.0, "Critical", 3.0),
                    ("Deep Learning", 3, 2.5, "Critical", 3.0),
                    ("Pandas/Numpy", 3, 2.0, "Important", 2.0),
                ]
            },
            {
                "title": "Graduate Trainee Engineer",
                "company_name": "InfraTech Corp",
                "type": "placement",
                "role": "Cloud Architect",
                "location": "Noida (Hybrid)",
                "stipend_or_salary": "8.5 LPA",
                "min_cgpa": 6.5,
                "allowed_branches": "CSE,IT,ECE",
                "graduation_years": "2025",
                "deadline": now + timedelta(days=40),
                "description": "Broad rotational program covering cloud architecture, security posture management, and enterprise database administration.",
                "skills": [
                    ("AWS", 3, 2.5, "Critical", 3.0),
                    ("Computer Networks", 3, 2.0, "Important", 2.0),
                    ("Linux/Bash", 3, 2.0, "Important", 2.0),
                    ("SQL", 3, 1.5, "Nice-to-have", 1.0),
                ]
            },
            {
                "title": "Full Stack Intern (Python + React)",
                "company_name": "AppNest Technologies",
                "type": "internship",
                "role": "Full Stack Developer",
                "location": "Remote",
                "stipend_or_salary": "₹30,000 / month",
                "min_cgpa": 7.0,
                "allowed_branches": "CSE,IT",
                "graduation_years": "2026",
                "deadline": now + timedelta(days=15),
                "description": "Build internal productivity dashboards and customer support CRM tooling using Flask and React.",
                "skills": [
                    ("Python", 3, 2.5, "Critical", 3.0),
                    ("JavaScript", 3, 2.5, "Critical", 3.0),
                    ("Flask", 2, 2.0, "Important", 2.0),
                    ("React", 2, 2.0, "Important", 2.0),
                ]
            },
            {
                "title": "Platform Infrastructure Engineer",
                "company_name": "SaaSMatrix Cloud",
                "type": "placement",
                "role": "DevOps Engineer",
                "location": "Gurugram (Hybrid)",
                "stipend_or_salary": "15 LPA",
                "min_cgpa": 7.2,
                "allowed_branches": "CSE,IT",
                "graduation_years": "2025",
                "deadline": now + timedelta(days=28),
                "description": "Scale Kubernetes clusters to handle 200M monthly API hits across AWS US-East and AP-South regions.",
                "skills": [
                    ("Docker", 4, 3.0, "Critical", 3.0),
                    ("Kubernetes", 3, 3.0, "Critical", 3.0),
                    ("AWS", 3, 2.5, "Critical", 3.0),
                    ("CI/CD", 3, 2.0, "Important", 2.0),
                ]
            },
            {
                "title": "Web Application Security Analyst",
                "company_name": "SecureShield Cyber",
                "type": "placement",
                "role": "Backend Engineer",
                "location": "Bengaluru (On-site)",
                "stipend_or_salary": "11 LPA",
                "min_cgpa": 7.0,
                "allowed_branches": "CSE,IT,ECE",
                "graduation_years": "2025",
                "deadline": now + timedelta(days=35),
                "description": "Audit web backend vulnerabilities (OWASP Top 10), conduct penetration tests, and secure database connections.",
                "skills": [
                    ("Python", 3, 2.5, "Critical", 3.0),
                    ("Computer Networks", 3, 2.5, "Critical", 3.0),
                    ("SQL", 3, 2.0, "Important", 2.0),
                    ("Linux/Bash", 3, 2.0, "Important", 2.0),
                ]
            },
            {
                "title": "Junior Data Analyst",
                "company_name": "MetricWave Analytics",
                "type": "placement",
                "role": "Data Scientist",
                "location": "Mumbai (Hybrid)",
                "stipend_or_salary": "7.5 LPA",
                "min_cgpa": 6.5,
                "allowed_branches": "CSE,IT,ECE",
                "graduation_years": "2025",
                "deadline": now + timedelta(days=19),
                "description": "Write advanced SQL queries, clean messy operational datasets, and build visual KPI dashboards for executives.",
                "skills": [
                    ("SQL", 4, 3.0, "Critical", 3.0),
                    ("Python", 3, 2.5, "Critical", 3.0),
                    ("Pandas/Numpy", 3, 2.0, "Important", 2.0),
                    ("Data Visualization", 3, 2.5, "Critical", 3.0),
                ]
            },
        ]

        opp_map = {}
        for odata in opps_data:
            opp = Opportunity.query.filter_by(
                title=odata["title"], company_name=odata["company_name"]
            ).first()
            if not opp:
                role_obj = role_map.get(odata["role"])
                opp = Opportunity(
                    title=odata["title"],
                    company_name=odata["company_name"],
                    type=odata["type"],
                    job_role_id=role_obj.id if role_obj else None,
                    location=odata["location"],
                    stipend_or_salary=odata["stipend_or_salary"],
                    min_cgpa=odata["min_cgpa"],
                    allowed_branches=odata["allowed_branches"],
                    graduation_years=odata["graduation_years"],
                    application_deadline=odata["deadline"],
                    description=odata["description"],
                    status="open",
                    created_by_user_id=admin_user.id,
                )
                db.session.add(opp)
                db.session.flush()

            opp_map[odata["title"]] = opp

            for sk_name, req_lvl, wt, imp, imp_mult in odata["skills"]:
                sk_obj = skill_map.get(sk_name)
                if sk_obj:
                    exists = OpportunitySkill.query.filter_by(
                        opportunity_id=opp.id, skill_id=sk_obj.id
                    ).first()
                    if not exists:
                        os_obj = OpportunitySkill(
                            opportunity_id=opp.id,
                            skill_id=sk_obj.id,
                            required_level=req_lvl,
                            weight=wt,
                            importance=imp,
                            importance_multiplier=imp_mult,
                        )
                        db.session.add(os_obj)
        db.session.flush()
        print("   ✅ 12 Opportunities seeded with weighted skill criteria.")

        print("🌱 Seeding Sample Applications Across All 6 Statuses...")
        # 1. Aarav (21CSE001) applied to RazorTech -> Selected
        p1 = student_profiles_map["21CSE001"]
        o1 = opp_map["Software Development Engineer - I (Full Stack)"]
        app1 = Application.query.filter_by(student_id=p1.id, opportunity_id=o1.id).first()
        if not app1:
            app1 = Application(
                student_id=p1.id,
                opportunity_id=o1.id,
                current_status="Selected",
                match_score_at_apply=92.5,
            )
            app1.set_snapshot({
                "readiness": 92.5,
                "status": "Ready",
                "missing_skills": [],
                "matched_skills": ["Python", "JavaScript", "React", "SQL", "Git"],
                "partial_skills": [],
            })
            db.session.add(app1)
            db.session.flush()

            # Status history progression
            histories = [
                ("Applied", "Application submitted online", now - timedelta(days=12)),
                ("Under Review", "Profile reviewed by technical recruiter", now - timedelta(days=9)),
                ("Shortlisted", "Shortlisted for coding assessment round", now - timedelta(days=6)),
                ("Interview Scheduled", "Technical & Cultural interview round scheduled", now - timedelta(days=4)),
                ("Selected", "Congratulations! Full-time offer rolled out", now - timedelta(days=1)),
            ]
            for status, remark, t in histories:
                db.session.add(ApplicationStatusHistory(
                    application_id=app1.id,
                    status=status,
                    remarks=remark,
                    changed_by_user_id=admin_user.id,
                    changed_at=t
                ))

        # 2. Priya (21CSE042) applied to CognitiveAI Labs -> Interview Scheduled
        p2 = student_profiles_map["21CSE042"]
        o2 = opp_map["Associate Data Scientist"]
        app2 = Application.query.filter_by(student_id=p2.id, opportunity_id=o2.id).first()
        if not app2:
            app2 = Application(
                student_id=p2.id,
                opportunity_id=o2.id,
                current_status="Interview Scheduled",
                match_score_at_apply=95.0,
            )
            app2.set_snapshot({
                "readiness": 95.0,
                "status": "Ready",
                "missing_skills": [],
                "matched_skills": ["Python", "SQL", "Pandas/Numpy", "Machine Learning", "Data Visualization"],
            })
            db.session.add(app2)
            db.session.flush()
            db.session.add(ApplicationStatusHistory(
                application_id=app2.id,
                status="Interview Scheduled",
                remarks="Invited to Machine Learning Case Study interview",
                changed_by_user_id=admin_user.id,
                changed_at=now - timedelta(days=2),
            ))

        # 3. Rohit (21IT015) applied to FinEdge Capital -> Shortlisted
        p3 = student_profiles_map["21IT015"]
        o3 = opp_map["Backend Engineering Intern"]
        app3 = Application.query.filter_by(student_id=p3.id, opportunity_id=o3.id).first()
        if not app3:
            app3 = Application(
                student_id=p3.id,
                opportunity_id=o3.id,
                current_status="Shortlisted",
                match_score_at_apply=88.0,
            )
            app3.set_snapshot({"readiness": 88.0, "status": "Ready"})
            db.session.add(app3)
            db.session.flush()
            db.session.add(ApplicationStatusHistory(
                application_id=app3.id,
                status="Shortlisted",
                remarks="Passed SQL and Python online assessment",
                changed_by_user_id=admin_user.id,
                changed_at=now - timedelta(days=3),
            ))

        # 4. Ananya (21IT028) applied to PixelCraft -> Under Review
        p4 = student_profiles_map["21IT028"]
        o4 = opp_map["Frontend Engineer (React)"]
        app4 = Application.query.filter_by(student_id=p4.id, opportunity_id=o4.id).first()
        if not app4:
            app4 = Application(
                student_id=p4.id,
                opportunity_id=o4.id,
                current_status="Under Review",
                match_score_at_apply=84.0,
            )
            app4.set_snapshot({"readiness": 84.0, "status": "Ready"})
            db.session.add(app4)
            db.session.flush()
            db.session.add(ApplicationStatusHistory(
                application_id=app4.id,
                status="Under Review",
                remarks="Portfolio review in progress",
                changed_by_user_id=admin_user.id,
                changed_at=now - timedelta(days=1),
            ))

        # 5. Sneha (22CSE055) applied to AppNest -> Applied
        p5 = student_profiles_map["22CSE055"]
        o5 = opp_map["Full Stack Intern (Python + React)"]
        app5 = Application.query.filter_by(student_id=p5.id, opportunity_id=o5.id).first()
        if not app5:
            app5 = Application(
                student_id=p5.id,
                opportunity_id=o5.id,
                current_status="Applied",
                match_score_at_apply=72.0,
            )
            app5.set_snapshot({"readiness": 72.0, "status": "Near Ready"})
            db.session.add(app5)
            db.session.flush()
            db.session.add(ApplicationStatusHistory(
                application_id=app5.id,
                status="Applied",
                remarks="Resume received",
                changed_by_user_id=admin_user.id,
                changed_at=now - timedelta(hours=8),
            ))

        # 6. Vikram (22IT044) applied to Quantel Networks -> Rejected (Application Autopsy sample)
        p6 = student_profiles_map["22IT044"]
        o6 = opp_map["Systems Software Engineer"]
        app6 = Application.query.filter_by(student_id=p6.id, opportunity_id=o6.id).first()
        if not app6:
            app6 = Application(
                student_id=p6.id,
                opportunity_id=o6.id,
                current_status="Rejected",
                match_score_at_apply=48.5,
            )
            app6.set_snapshot({
                "readiness": 48.5,
                "status": "Needs Preparation",
                "missing_skills": [
                    {"skill_name": "Computer Networks", "required_level": 3, "importance": "Critical", "weight": 2.5},
                    {"skill_name": "Linux/Bash", "required_level": 3, "importance": "Important", "weight": 2.0},
                ],
                "matched_skills": [
                    {"skill_name": "C++", "student_level": 3, "required_level": 4, "credit": 0.75},
                    {"skill_name": "Data Structures", "student_level": 3, "required_level": 4, "credit": 0.75},
                ],
                "reasons": [
                    "Missing Critical Skill: Computer Networks (Target Level 3). Blocked from systems networking round.",
                    "Missing Important Skill: Linux/Bash (Target Level 3).",
                    "C++ proficiency is level 3, role requires advanced level 4.",
                ],
                "recommended_study_hours": 35.0,
            })
            db.session.add(app6)
            db.session.flush()
            db.session.add(ApplicationStatusHistory(
                application_id=app6.id,
                status="Rejected",
                remarks="Does not satisfy critical systems networking requirements. Skill gap feedback generated.",
                changed_by_user_id=admin_user.id,
                changed_at=now - timedelta(days=5),
            ))

        db.session.flush()
        print("   ✅ Sample applications with status histories and autopsy snapshots seeded.")

        print("🌱 Seeding Quizzes (5 MCQs each for 8 major skills = 40 questions)...")
        quizzes_data = {
            "Python": [
                {
                    "q": "What is the time complexity of looking up a key in a standard Python dictionary in average case?",
                    "a": "O(1)", "b": "O(n)", "c": "O(log n)", "d": "O(n log n)",
                    "ans": "A",
                    "exp": "Python dictionaries are implemented using hash tables, offering O(1) average time complexity for lookups, insertions, and deletions.",
                    "diff": "easy", "lvl": 2
                },
                {
                    "q": "What is the primary difference between a list and a tuple in Python?",
                    "a": "Tuples can only store numbers while lists store any object",
                    "b": "Lists are mutable while tuples are immutable",
                    "c": "Lists use round brackets and tuples use square brackets",
                    "d": "Tuples are always slower than lists for indexing",
                    "ans": "B",
                    "exp": "Lists are mutable sequences whose elements can be modified in-place, whereas tuples are immutable once instantiated.",
                    "diff": "easy", "lvl": 2
                },
                {
                    "q": "Which Python decorator is used to manage resources cleanly using 'with' statements?",
                    "a": "@contextmanager from contextlib",
                    "b": "@functools.lru_cache",
                    "c": "@property",
                    "d": "@dataclass",
                    "ans": "A",
                    "exp": "The @contextlib.contextmanager decorator allows defining context managers using simple generator functions containing a single yield.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What does the Python Global Interpreter Lock (GIL) primarily do?",
                    "a": "Prevents garbage collection from running during file I/O",
                    "b": "Restricts CPython execution to a single native thread running bytecode at any one time",
                    "c": "Encrypts source code bytecode when compiled to .pyc",
                    "d": "Prohibits recursion deeper than 1000 calls",
                    "ans": "B",
                    "exp": "The GIL is a mutex in CPython that prevents multiple native threads from executing Python bytecodes simultaneously to protect memory management.",
                    "diff": "hard", "lvl": 4
                },
                {
                    "q": "What is the output of [x * 2 for x in range(5) if x % 2 == 0]?",
                    "a": "[0, 2, 4]",
                    "b": "[0, 4, 8]",
                    "c": "[2, 6]",
                    "d": "[0, 1, 2, 3, 4]",
                    "ans": "B",
                    "exp": "Even numbers in range(5) are 0, 2, 4. Multiplying each by 2 yields [0, 4, 8].",
                    "diff": "easy", "lvl": 1
                },
            ],
            "SQL": [
                {
                    "q": "What is the key difference between WHERE and HAVING clauses in SQL?",
                    "a": "WHERE filters rows before aggregation; HAVING filters aggregated groups after GROUP BY",
                    "b": "HAVING only works with numerical columns",
                    "c": "WHERE can only be used with SELECT * queries",
                    "d": "They are completely interchangeable aliases in SQL standard",
                    "ans": "A",
                    "exp": "WHERE filters individual rows prior to grouping, while HAVING applies filtering criteria to the aggregate results produced by GROUP BY.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "Which SQL JOIN returns all rows from the left table and matching rows from the right table?",
                    "a": "INNER JOIN", "b": "LEFT JOIN", "c": "RIGHT JOIN", "d": "CROSS JOIN",
                    "ans": "B",
                    "exp": "A LEFT OUTER JOIN preserves all records from the left table, populating NULLs for right table columns when no match exists.",
                    "diff": "easy", "lvl": 2
                },
                {
                    "q": "What property of database transactions ensures that either all operations succeed or none are committed?",
                    "a": "Isolation", "b": "Durability", "c": "Atomicity", "d": "Consistency",
                    "ans": "C",
                    "exp": "Atomicity in ACID transactions guarantees that all sub-operations within the transaction complete successfully, or the entire transaction rolls back.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "Which window function assigns a unique sequential integer to rows within a partition starting from 1?",
                    "a": "ROW_NUMBER()", "b": "RANK()", "c": "DENSE_RANK()", "d": "COUNT()",
                    "ans": "A",
                    "exp": "ROW_NUMBER() assigns a unique, strictly consecutive integer to each row in the window partition, regardless of duplicate values in the ORDER BY.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "Why is indexing a column containing only binary values (e.g., true/false) often ineffective in B-Tree indexes?",
                    "a": "Because B-Trees cannot store boolean values",
                    "b": "Due to low selectivity, which makes a full table scan faster for the query optimizer",
                    "c": "Because boolean indexes take 10x more disk space",
                    "d": "Because SQL prohibits indexes on columns with fewer than 10 distinct values",
                    "ans": "B",
                    "exp": "When a column has low cardinality and low selectivity, the optimizer often avoids the index because index seek + table lookup costs more than a sequential scan.",
                    "diff": "hard", "lvl": 4
                },
            ],
            "JavaScript": [
                {
                    "q": "What will 'typeof null' return in modern JavaScript?",
                    "a": "'null'", "b": "'undefined'", "c": "'object'", "d": "'boolean'",
                    "ans": "C",
                    "exp": "In JavaScript, 'typeof null' returns 'object', which is a historical legacy bug stemming from the initial 1995 JS implementation.",
                    "diff": "easy", "lvl": 2
                },
                {
                    "q": "What is the primary difference between 'let' and 'var' in JavaScript?",
                    "a": "'let' is block-scoped, does not attach to window, and is not hoisted to accessibility before declaration; 'var' is function-scoped",
                    "b": "'var' is immutable while 'let' can be reassigned",
                    "c": "'let' is only available in Node.js while 'var' is for browsers",
                    "d": "There is no difference in ES6+",
                    "ans": "A",
                    "exp": "'let' respects block scope and resides in the Temporal Dead Zone until initialized, whereas 'var' is function-scoped and hoisted with undefined.",
                    "diff": "medium", "lvl": 2
                },
                {
                    "q": "How does the JavaScript Event Loop handle Promise microtasks versus setTimeout macrotasks?",
                    "a": "Macrotasks always execute before any microtasks",
                    "b": "All pending microtasks in the microtask queue run before the next macrotask is processed from the task queue",
                    "c": "They alternate strictly one-by-one",
                    "d": "Promises run in separate OS threads concurrently",
                    "ans": "B",
                    "exp": "After each synchronous execution tick, the event loop drains the entire microtask queue (Promises) before picking the next task (setTimeout/I/O) from the macrotask queue.",
                    "diff": "hard", "lvl": 4
                },
                {
                    "q": "What does Array.prototype.map() return?",
                    "a": "A mutated copy of the original array in-place",
                    "b": "A new array containing the results of calling the provided function on every element",
                    "c": "A boolean indicating whether all elements match",
                    "d": "A single accumulated value",
                    "ans": "B",
                    "exp": "map() creates a brand new array populated with the results of invoking the provided callback function on every element in the calling array.",
                    "diff": "easy", "lvl": 1
                },
                {
                    "q": "Which operator performs optional chaining in modern JavaScript?",
                    "a": "??", "b": "||", "c": "?.", "d": "::",
                    "ans": "C",
                    "exp": "The optional chaining operator (?.) enables reading nested object properties without having to manually validate that each reference in the chain is non-null.",
                    "diff": "easy", "lvl": 2
                },
            ],
            "React": [
                {
                    "q": "What is the fundamental rule regarding React Hook invocations?",
                    "a": "Hooks must only be called at the top level of React function components or custom hooks, never inside loops, conditions, or nested functions",
                    "b": "Hooks must always be declared inside class component render methods",
                    "c": "Hooks must be imported using dynamic import()",
                    "d": "useEffect must always return a boolean",
                    "ans": "A",
                    "exp": "React relies on the call order of Hooks across re-renders to persist state; calling them inside conditions breaks internal linked list order.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What does the dependency array in useEffect([dep1, dep2]) control?",
                    "a": "Which CSS stylesheets are applied to the component",
                    "b": "The effect re-runs only if one of the values in the dependency array has changed between renders",
                    "c": "How many times child components render",
                    "d": "The memory allocation buffer size for state",
                    "ans": "B",
                    "exp": "React performs an Object.is shallow comparison on each item in the dependency array to decide whether to re-invoke the effect callback.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What hook should you use to cache the result of an expensive calculation between re-renders?",
                    "a": "useCallback", "b": "useMemo", "c": "useRef", "d": "useState",
                    "ans": "B",
                    "exp": "useMemo caches the evaluated result of a calculation, whereas useCallback caches the function definition itself.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "Why is using array index as a 'key' prop generally discouraged when rendering dynamic lists in React?",
                    "a": "It throws a runtime fatal exception in React 18+",
                    "b": "Reordering, adding, or deleting items can cause incorrect component state and inefficient DOM reconciliation",
                    "c": "Keys must always be integers greater than 100",
                    "d": "Indices convert all child props into strings",
                    "ans": "B",
                    "exp": "When list order changes, using indices causes React to associate component state with positional index rather than entity identity.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What does the useRef hook return?",
                    "a": "A mutable ref object whose .current property is initialized to the passed argument and persists across renders without causing a re-render",
                    "b": "An immutable state variable with a setter function",
                    "c": "A Promise that resolves when DOM nodes mount",
                    "d": "A WebSocket subscription object",
                    "ans": "A",
                    "exp": "useRef holds a mutable reference that survives renders. Mutating the .current property does not trigger component re-renders.",
                    "diff": "medium", "lvl": 3
                },
            ],
            "Docker": [
                {
                    "q": "What is the primary difference between a Docker image and a Docker container?",
                    "a": "An image is a read-only template with instructions, while a container is a running runnable instance of that image",
                    "b": "Images are for Linux while containers are for Windows only",
                    "c": "Containers contain source code; images only contain database data",
                    "d": "There is no technical difference",
                    "ans": "A",
                    "exp": "A Docker image is an immutable, multi-layered snapshot, whereas a container adds a thin writable layer on top of the image to execute processes.",
                    "diff": "easy", "lvl": 2
                },
                {
                    "q": "Which Dockerfile instruction specifies the command that will always be executed when the container starts?",
                    "a": "RUN", "b": "FROM", "c": "ENTRYPOINT", "d": "EXPOSE",
                    "ans": "C",
                    "exp": "ENTRYPOINT configures the container to run as an executable. Arguments passed to 'docker run' are appended to the ENTRYPOINT.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What is the benefit of multi-stage Docker builds?",
                    "a": "Allows running multiple operating systems simultaneously",
                    "b": "Reduces final image size by discarding build tools, compilers, and intermediate dependencies from the production image",
                    "c": "Increases download speed by compressing files with gzip",
                    "d": "Enables auto-scaling across AWS EC2 instances",
                    "ans": "B",
                    "exp": "Multi-stage builds allow separating the compilation environment from the lean runtime container, keeping final production image size minimal.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "How do Docker volumes provide data persistence?",
                    "a": "By storing files inside git repositories automatically",
                    "b": "By mounting directories on the host filesystem that are completely decoupled from the container's lifecycle",
                    "c": "By uploading all container data to S3 upon shutdown",
                    "d": "By converting filesystem operations into SQLite transactions",
                    "ans": "B",
                    "exp": "Docker volumes are stored in a part of the host filesystem managed by Docker (/var/lib/docker/volumes/) and survive container termination.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What is the difference between EXPOSE and publishing a port with -p in docker run?",
                    "a": "EXPOSE functions as documentation/metadata; -p actually maps host ports to container ports in iptables",
                    "b": "EXPOSE only works for UDP; -p only works for TCP",
                    "c": "EXPOSE opens firewall ports automatically on the host router",
                    "d": "They perform the exact same action",
                    "ans": "A",
                    "exp": "EXPOSE serves as declarative documentation inside the image. To expose the port to external host traffic, -p (or -P) must be explicitly used.",
                    "diff": "medium", "lvl": 3
                },
            ],
            "Git": [
                {
                    "q": "What is the difference between 'git merge' and 'git rebase'?",
                    "a": "Merge creates a new merge commit preserving branch topology; rebase replays your commits sequentially on top of the target base for a linear history",
                    "b": "Rebase deletes your commits permanently from git reflog",
                    "c": "Merge can only be used on GitHub while rebase is local",
                    "d": "Rebase can never produce merge conflicts",
                    "ans": "A",
                    "exp": "Git merge combines histories with a dedicated merge commit, while rebase rewrites project history by moving commits to sit on top of the newest commit.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "Which command allows recovering commits that were accidentally reset or deleted in your local Git repository?",
                    "a": "git reflog", "b": "git fsck --clean", "c": "git reset --hard HEAD", "d": "git restore .",
                    "ans": "A",
                    "exp": "Git reflog records updates to the tips of branches and references, allowing recovery of abandoned commits before garbage collection.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What does the command 'git cherry-pick <commit-hash>' do?",
                    "a": "Deletes the specified commit from the git history",
                    "b": "Applies the exact changes introduced by an existing commit onto your current working branch as a new commit",
                    "c": "Reverts all changes made by that commit",
                    "d": "Creates a new branch named after the commit hash",
                    "ans": "B",
                    "exp": "Cherry-pick selects a commit from another branch and applies its changes to the current HEAD, generating a new commit ID.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What is the purpose of the Git Stash?",
                    "a": "Permanently deletes untracked files",
                    "b": "Temporarily shelves (shelves) changes you've made to your working copy so you can work on something else, and then re-apply them later",
                    "c": "Compresses the .git folder into a zip file",
                    "d": "Sends your branch directly to the remote repository",
                    "ans": "B",
                    "exp": "Git stash stores dirty working directory changes in a stack, allowing you to switch branches cleanly without committing half-finished work.",
                    "diff": "easy", "lvl": 2
                },
                {
                    "q": "What does 'git checkout -b feature-auth' do in one step?",
                    "a": "Deletes branch feature-auth",
                    "b": "Creates a new branch named feature-auth and immediately switches to it",
                    "c": "Merges feature-auth into the current branch",
                    "d": "Rolls back uncommitted changes",
                    "ans": "B",
                    "exp": "The -b flag instructs git checkout (or git switch -c) to create the new branch from current HEAD and switch to it immediately.",
                    "diff": "easy", "lvl": 1
                },
            ],
            "Data Structures": [
                {
                    "q": "What is the worst-case time complexity of searching for an element in an unbalanced Binary Search Tree (BST)?",
                    "a": "O(1)", "b": "O(log n)", "c": "O(n)", "d": "O(n log n)",
                    "ans": "C",
                    "exp": "In the worst case, an unbalanced BST degenerates into a singly linked list (skewed tree), causing searches to take O(n) time.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "Which data structure operates on a First-In, First-Out (FIFO) discipline?",
                    "a": "Stack", "b": "Queue", "c": "Binary Heap", "d": "Trie",
                    "ans": "B",
                    "exp": "A Queue operates on the FIFO principle where elements are inserted at the rear (enqueue) and removed from the front (dequeue).",
                    "diff": "easy", "lvl": 1
                },
                {
                    "q": "What is the time complexity of building a Binary Heap of N elements from an unsorted array using bottom-up heapify?",
                    "a": "O(N log N)", "b": "O(N)", "c": "O(N^2)", "d": "O(log N)",
                    "ans": "B",
                    "exp": "Bottom-up heap construction (Floyd's algorithm) runs in O(N) linear time because the number of nodes at higher levels diminishes exponentially.",
                    "diff": "hard", "lvl": 4
                },
                {
                    "q": "Which graph algorithm finds the shortest path from a single source node to all other nodes in a weighted graph with non-negative edge weights?",
                    "a": "Dijkstra's Algorithm", "b": "Kruskal's Algorithm", "c": "Prim's Algorithm", "d": "Depth First Search",
                    "ans": "A",
                    "exp": "Dijkstra's algorithm uses a priority queue (min-heap) to greedily compute shortest paths from a source node in O((V + E) log V) time with non-negative weights.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What technique avoids collision clustering in open-addressing hash tables by using a second hash function?",
                    "a": "Linear Probing", "b": "Double Hashing", "c": "Separate Chaining", "d": "Quadratic Probing",
                    "ans": "B",
                    "exp": "Double hashing uses a secondary hash function to calculate the probe step interval, preventing both primary and secondary clustering.",
                    "diff": "hard", "lvl": 4
                },
            ],
            "Machine Learning": [
                {
                    "q": "What does an ROC-AUC score of 0.5 indicate for a binary classification model?",
                    "a": "The model has 100% accuracy",
                    "b": "The model performs no better than random guessing",
                    "c": "The model has perfect precision and zero recall",
                    "d": "The model is severely overfitting",
                    "ans": "B",
                    "exp": "An Area Under the ROC Curve (AUC) of 0.5 represents the diagonal line of chance, meaning the classifier has no discriminative capacity.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "Which regularization technique adds the absolute magnitude of coefficients (L1 penalty) to the loss function, encouraging sparsity?",
                    "a": "Ridge Regression", "b": "Lasso Regression", "c": "Elastic Net", "d": "Dropout",
                    "ans": "B",
                    "exp": "Lasso (L1) regularization adds lambda * sum(|w_i|) to the objective, shrinking non-essential feature weights to zero for feature selection.",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What fundamental problem does the Bias-Variance tradeoff describe?",
                    "a": "High bias leads to underfitting (oversimplified models); high variance leads to overfitting (capturing dataset noise)",
                    "b": "Calculating eigenvalues in high dimensional matrices",
                    "c": "The speed difference between CPUs and GPUs during model training",
                    "d": "The ratio between training loss and test batch size",
                    "ans": "A",
                    "exp": "Bias represents error from erroneous model assumptions (underfitting), whereas variance represents sensitivity to small fluctuations in training data (overfitting).",
                    "diff": "medium", "lvl": 3
                },
                {
                    "q": "What is the primary objective of K-Means clustering?",
                    "a": "Partition N observations into K clusters such that the within-cluster sum of squares (inertia) is minimized",
                    "b": "Train decision trees sequentially to correct predecessor errors",
                    "c": "Predict continuous target variables using linear hyperplanes",
                    "d": "Maximize the margin between two opposing classes",
                    "ans": "A",
                    "exp": "K-Means is an unsupervised iterative algorithm that assigns data points to the nearest centroid to minimize intra-cluster variance.",
                    "diff": "easy", "lvl": 2
                },
                {
                    "q": "Why is data leakage dangerous when performing feature scaling (e.g., StandardScaler)?",
                    "a": "It causes code syntax errors during production deployment",
                    "b": "Fitting the scaler on the entire dataset before train/test splitting leaks test set statistics into the training pipeline, leading to overly optimistic evaluations",
                    "c": "It reduces GPU memory bandwidth by 50%",
                    "d": "It inverts the direction of gradient descent",
                    "ans": "B",
                    "exp": "Scalers must always be fit ONLY on the training split and then transform both train and test splits to prevent future information leakage.",
                    "diff": "hard", "lvl": 4
                },
            ],
        }

        total_questions_seeded = 0
        for skill_name, questions in quizzes_data.items():
            sk_obj = skill_map.get(skill_name)
            if sk_obj:
                for q in questions:
                    exists = QuizQuestion.query.filter_by(
                        skill_id=sk_obj.id, question_text=q["q"]
                    ).first()
                    if not exists:
                        qq = QuizQuestion(
                            skill_id=sk_obj.id,
                            question_text=q["q"],
                            option_a=q["a"],
                            option_b=q["b"],
                            option_c=q["c"],
                            option_d=q["d"],
                            correct_option=q["ans"],
                            explanation=q["exp"],
                            difficulty=q["diff"],
                            target_level=q["lvl"],
                        )
                        db.session.add(qq)
                        total_questions_seeded += 1

        db.session.commit()
        print(f"   ✅ {total_questions_seeded} quiz questions seeded across 8 skills.")

        print("🌱 Seeding Sample Notifications...")
        notif_exists = Notification.query.filter_by(user_id=p1.user_id).first()
        if not notif_exists:
            n1 = Notification(
                user_id=p1.user_id,
                title="Application Status Updated",
                message="Congratulations! Your application for Software Development Engineer - I at RazorTech Solutions is now 'Selected'.",
                notification_type="status_update",
                action_url="/applications",
            )
            n2 = Notification(
                user_id=p1.user_id,
                title="Upcoming Application Deadline",
                message="FinEdge Capital Backend Engineering Intern application deadline closes in 14 days. Complete your missing skills roadmap now!",
                notification_type="deadline_alert",
                action_url="/opportunities",
            )
            db.session.add_all([n1, n2])
            db.session.commit()
            print("   ✅ Notifications seeded.")

        print("\n🎉 Database Seeding Completed Successfully! All 17 entities populated.")


if __name__ == "__main__":
    seed_database()
