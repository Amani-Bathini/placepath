"""
PlacePath - Resume Parser Service
Extracts text from PDF/DOCX resumes locally using PyPDF2 without external paid APIs.
Detects candidate skills using keyword matching and synonym dictionary mapping,
extracts email, phone, and CGPA, and prepares detected skills for student confirmation.
"""

import re
from pathlib import Path
from typing import Dict, List, Any
import PyPDF2
from app.models import Skill

# Comprehensive synonym mapping to normalize resume jargon to database skills
SKILL_SYNONYMS = {
    "python": "Python",
    "py": "Python",
    "python3": "Python",
    "javascript": "JavaScript",
    "js": "JavaScript",
    "es6": "JavaScript",
    "typescript": "TypeScript",
    "ts": "TypeScript",
    "html": "HTML/CSS",
    "css": "HTML/CSS",
    "html5": "HTML/CSS",
    "css3": "HTML/CSS",
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "flask": "Flask",
    "django": "Django",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "sql": "SQL",
    "mysql": "SQL",
    "sqlite": "SQL",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "redis": "Redis",
    "git": "Git",
    "github": "Git",
    "gitlab": "Git",
    "docker": "Docker",
    "container": "Docker",
    "kubernetes": "Kubernetes",
    "k8s": "Kubernetes",
    "aws": "AWS",
    "amazon web services": "AWS",
    "ec2": "AWS",
    "s3": "AWS",
    "linux": "Linux/Bash",
    "bash": "Linux/Bash",
    "shell": "Linux/Bash",
    "ubuntu": "Linux/Bash",
    "ci/cd": "CI/CD",
    "github actions": "CI/CD",
    "jenkins": "CI/CD",
    "data structures": "Data Structures",
    "dsa": "Data Structures",
    "algorithms": "Data Structures",
    "c++": "C++",
    "cpp": "C++",
    "java": "Java",
    "pandas": "Pandas/Numpy",
    "numpy": "Pandas/Numpy",
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "scikit-learn": "Machine Learning",
    "sklearn": "Machine Learning",
    "deep learning": "Deep Learning",
    "dl": "Deep Learning",
    "neural networks": "Deep Learning",
    "pytorch": "Deep Learning",
    "tensorflow": "Deep Learning",
    "data visualization": "Data Visualization",
    "chart.js": "Data Visualization",
    "matplotlib": "Data Visualization",
    "seaborn": "Data Visualization",
    "computer networks": "Computer Networks",
    "networking": "Computer Networks",
    "tcp/ip": "Computer Networks",
}


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extracts raw text from a local PDF file."""
    text = ""
    try:
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception as e:
        print(f"Error extracting PDF text: {e}")
    return text


def parse_resume_content(text: str) -> Dict[str, Any]:
    """
    Analyzes raw resume text to extract candidate contact info, CGPA,
    and detect matching skills against the database catalog.
    """
    # 1. Extract Email
    email_match = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
    extracted_email = email_match.group(0) if email_match else None

    # 2. Extract Phone Number
    phone_match = re.search(r"(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}", text)
    extracted_phone = phone_match.group(0) if phone_match else None

    # 3. Extract CGPA (e.g., "CGPA: 8.85" or "8.5 / 10" or "GPA 3.8")
    cgpa_match = re.search(r"(?:cgpa|gpa|pointer)\s*[:=-]?\s*([0-9]+(?:\.[0-9]+)?)(?:\s*/\s*10)?", text, re.IGNORECASE)
    extracted_cgpa = None
    if cgpa_match:
        try:
            val = float(cgpa_match.group(1))
            if 0.0 <= val <= 10.0:
                extracted_cgpa = val
        except ValueError:
            pass

    # 4. Detect Skills
    detected_skills = set()
    cleaned_text = re.sub(r"[^\w\s\+\#\/]", " ", text.lower())
    words_and_phrases = cleaned_text.split()

    # Search individual keywords
    for word in words_and_phrases:
        if word in SKILL_SYNONYMS:
            detected_skills.add(SKILL_SYNONYMS[word])

    # Search multi-word phrases (e.g., "machine learning", "data structures")
    lower_text = text.lower()
    for phrase, canonical_name in SKILL_SYNONYMS.items():
        if " " in phrase or "/" in phrase:
            if phrase in lower_text:
                detected_skills.add(canonical_name)

    # Cross-reference with database skills
    db_skills = Skill.query.all()
    matched_skills = []
    for skill in db_skills:
        if skill.name in detected_skills or skill.name.lower() in lower_text:
            matched_skills.append({
                "skill_id": skill.id,
                "skill_name": skill.name,
                "category": skill.category,
                "confidence": 0.90,
                "suggested_proficiency": 3,
            })

    return {
        "extracted_email": extracted_email,
        "extracted_phone": extracted_phone,
        "extracted_cgpa": extracted_cgpa,
        "detected_skills_count": len(matched_skills),
        "detected_skills": matched_skills,
    }
