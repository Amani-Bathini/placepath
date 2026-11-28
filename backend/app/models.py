from datetime import datetime, timezone
import json
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


def utc_now():
    """Return timezone-aware current UTC datetime."""
    return datetime.now(timezone.utc)


# ============================================================================
# 1. USER & AUTHENTICATION
# ============================================================================
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student", index=True)  # 'student', 'admin'
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    student_profile = db.relationship("StudentProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    notifications = db.relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    posted_opportunities = db.relationship("Opportunity", back_populates="creator")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ============================================================================
# 2. STUDENT PROFILE
# ============================================================================
class StudentProfile(db.Model):
    __tablename__ = "student_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    roll_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    department = db.Column(db.String(50), nullable=False, index=True)  # 'CSE', 'IT', 'ECE', etc.
    graduation_year = db.Column(db.Integer, nullable=False, index=True)
    cgpa = db.Column(db.Float, nullable=False, default=0.0)
    phone = db.Column(db.String(20), nullable=True)
    bio = db.Column(db.Text, nullable=True)
    headline = db.Column(db.String(255), nullable=True)
    projects = db.Column(db.Text, nullable=True)  # JSON list of projects
    certifications = db.Column(db.Text, nullable=True)  # JSON list of certifications
    resume_filename = db.Column(db.String(255), nullable=True)
    profile_completed_pct = db.Column(db.Float, default=0.0, nullable=False)
    xp_points = db.Column(db.Integer, default=0, nullable=False)
    current_streak = db.Column(db.Integer, default=0, nullable=False)
    level = db.Column(db.Integer, default=1, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="student_profile")
    skills = db.relationship("StudentSkill", back_populates="student", cascade="all, delete-orphan")
    applications = db.relationship("Application", back_populates="student", cascade="all, delete-orphan")
    quiz_attempts = db.relationship("QuizAttempt", back_populates="student", cascade="all, delete-orphan")
    skill_progresses = db.relationship("SkillProgress", back_populates="student", cascade="all, delete-orphan")
    xp_logs = db.relationship("XPLog", back_populates="student", cascade="all, delete-orphan")

    def get_projects(self):
        if not self.projects:
            return []
        try:
            data = json.loads(self.projects)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def set_projects(self, projects_list):
        self.projects = json.dumps(projects_list if isinstance(projects_list, list) else [])

    def get_certifications(self):
        if not self.certifications:
            return []
        try:
            data = json.loads(self.certifications)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def set_certifications(self, certs_list):
        self.certifications = json.dumps(certs_list if isinstance(certs_list, list) else [])

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "full_name": self.full_name,
            "roll_number": self.roll_number,
            "department": self.department,
            "graduation_year": self.graduation_year,
            "cgpa": self.cgpa,
            "phone": self.phone,
            "bio": self.bio,
            "headline": self.headline,
            "projects": self.get_projects(),
            "certifications": self.get_certifications(),
            "resume_filename": self.resume_filename,
            "profile_completed_pct": self.profile_completed_pct,
            "xp_points": self.xp_points,
            "current_streak": self.current_streak,
            "level": self.level,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ============================================================================
# 3. SKILLS
# ============================================================================
class Skill(db.Model):
    __tablename__ = "skills"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)  # 'Programming', 'Web', 'Data/AI', 'Cloud/DevOps', 'Database', 'Core/CS'
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    prerequisites = db.relationship(
        "SkillPrerequisite",
        foreign_keys="SkillPrerequisite.skill_id",
        back_populates="skill",
        cascade="all, delete-orphan"
    )
    is_prerequisite_for = db.relationship(
        "SkillPrerequisite",
        foreign_keys="SkillPrerequisite.prerequisite_skill_id",
        back_populates="prerequisite_skill",
        cascade="all, delete-orphan"
    )
    learning_resources = db.relationship("LearningResource", back_populates="skill", cascade="all, delete-orphan")
    quiz_questions = db.relationship("QuizQuestion", back_populates="skill", cascade="all, delete-orphan")
    role_requirements = db.relationship("RoleRequiredSkill", back_populates="skill", cascade="all, delete-orphan")
    opportunity_requirements = db.relationship("OpportunitySkill", back_populates="skill", cascade="all, delete-orphan")
    student_skills = db.relationship("StudentSkill", back_populates="skill", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "icon": self.icon,
        }


# ============================================================================
# 4. SKILL PREREQUISITES
# ============================================================================
class SkillPrerequisite(db.Model):
    __tablename__ = "skill_prerequisites"
    __table_args__ = (
        db.UniqueConstraint("skill_id", "prerequisite_skill_id", name="uq_skill_prerequisite"),
    )

    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    prerequisite_skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    skill = db.relationship("Skill", foreign_keys=[skill_id], back_populates="prerequisites")
    prerequisite_skill = db.relationship("Skill", foreign_keys=[prerequisite_skill_id], back_populates="is_prerequisite_for")

    def to_dict(self):
        return {
            "id": self.id,
            "skill_id": self.skill_id,
            "skill_name": self.skill.name if self.skill else None,
            "prerequisite_skill_id": self.prerequisite_skill_id,
            "prerequisite_skill_name": self.prerequisite_skill.name if self.prerequisite_skill else None,
        }


# ============================================================================
# 5. JOB ROLES
# ============================================================================
class JobRole(db.Model):
    __tablename__ = "job_roles"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), unique=True, nullable=False, index=True)
    slug = db.Column(db.String(120), unique=True, nullable=False, index=True)
    category = db.Column(db.String(50), nullable=False, index=True)
    description = db.Column(db.Text, nullable=True)
    min_experience_years = db.Column(db.Float, default=0.0, nullable=False)
    avg_base_salary = db.Column(db.String(50), nullable=True)  # e.g., "8 - 14 LPA"
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    required_skills = db.relationship("RoleRequiredSkill", back_populates="job_role", cascade="all, delete-orphan")
    opportunities = db.relationship("Opportunity", back_populates="job_role")

    def to_dict(self, include_skills=False):
        data = {
            "id": self.id,
            "title": self.title,
            "slug": self.slug,
            "category": self.category,
            "description": self.description,
            "min_experience_years": self.min_experience_years,
            "avg_base_salary": self.avg_base_salary,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_skills:
            data["required_skills"] = [s.to_dict() for s in self.required_skills]
        return data


# ============================================================================
# 6. ROLE REQUIRED SKILLS
# ============================================================================
class RoleRequiredSkill(db.Model):
    __tablename__ = "role_required_skills"
    __table_args__ = (
        db.UniqueConstraint("job_role_id", "skill_id", name="uq_role_skill"),
    )

    id = db.Column(db.Integer, primary_key=True)
    job_role_id = db.Column(db.Integer, db.ForeignKey("job_roles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    required_level = db.Column(db.Integer, nullable=False, default=3)  # 1 to 5
    weight = db.Column(db.Float, nullable=False, default=1.0)
    importance = db.Column(db.String(20), nullable=False, default="Important")  # 'Critical', 'Important', 'Nice-to-have'
    importance_multiplier = db.Column(db.Float, nullable=False, default=2.0)  # Critical=3.0, Important=2.0, Nice-to-have=1.0
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    job_role = db.relationship("JobRole", back_populates="required_skills")
    skill = db.relationship("Skill", back_populates="role_requirements")

    def to_dict(self):
        return {
            "id": self.id,
            "job_role_id": self.job_role_id,
            "skill_id": self.skill_id,
            "skill_name": self.skill.name if self.skill else None,
            "category": self.skill.category if self.skill else None,
            "required_level": self.required_level,
            "weight": self.weight,
            "importance": self.importance,
            "importance_multiplier": self.importance_multiplier,
        }


# ============================================================================
# 7. STUDENT SKILLS
# ============================================================================
class StudentSkill(db.Model):
    __tablename__ = "student_skills"
    __table_args__ = (
        db.UniqueConstraint("student_id", "skill_id", name="uq_student_skill"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    proficiency_level = db.Column(db.Integer, nullable=False, default=1)  # 1 to 5
    is_verified = db.Column(db.Boolean, default=False, nullable=False)
    source = db.Column(db.String(30), default="self_reported", nullable=False)  # 'self_reported', 'resume_parsed', 'quiz_verified'
    verified_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    student = db.relationship("StudentProfile", back_populates="skills")
    skill = db.relationship("Skill", back_populates="student_skills")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "skill_id": self.skill_id,
            "skill_name": self.skill.name if self.skill else None,
            "category": self.skill.category if self.skill else None,
            "proficiency_level": self.proficiency_level,
            "is_verified": self.is_verified,
            "source": self.source,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


# ============================================================================
# 8. OPPORTUNITIES
# ============================================================================
class Opportunity(db.Model):
    __tablename__ = "opportunities"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False, index=True)
    company_name = db.Column(db.String(120), nullable=False, index=True)
    type = db.Column(db.String(20), nullable=False, index=True)  # 'placement', 'internship'
    job_role_id = db.Column(db.Integer, db.ForeignKey("job_roles.id", ondelete="SET NULL"), nullable=True, index=True)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(100), nullable=False)
    stipend_or_salary = db.Column(db.String(80), nullable=False)  # e.g. "12 LPA" or "₹40,000/month"
    min_cgpa = db.Column(db.Float, default=0.0, nullable=False)
    allowed_branches = db.Column(db.String(255), default="CSE,IT,ECE", nullable=False)  # Comma-separated
    graduation_years = db.Column(db.String(100), default="2025,2026", nullable=False)  # Comma-separated
    application_deadline = db.Column(db.DateTime, nullable=False, index=True)
    status = db.Column(db.String(20), default="open", nullable=False, index=True)  # 'open', 'closed'
    created_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    job_role = db.relationship("JobRole", back_populates="opportunities")
    creator = db.relationship("User", back_populates="posted_opportunities")
    required_skills = db.relationship("OpportunitySkill", back_populates="opportunity", cascade="all, delete-orphan")
    applications = db.relationship("Application", back_populates="opportunity", cascade="all, delete-orphan")

    def to_dict(self, include_skills=True):
        data = {
            "id": self.id,
            "title": self.title,
            "company_name": self.company_name,
            "type": self.type,
            "job_role_id": self.job_role_id,
            "job_role_title": self.job_role.title if self.job_role else None,
            "description": self.description,
            "location": self.location,
            "stipend_or_salary": self.stipend_or_salary,
            "min_cgpa": self.min_cgpa,
            "allowed_branches": [b.strip() for b in self.allowed_branches.split(",") if b.strip()],
            "graduation_years": [int(y.strip()) for y in self.graduation_years.split(",") if y.strip().isdigit()],
            "application_deadline": self.application_deadline.isoformat() if self.application_deadline else None,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
        if include_skills:
            data["required_skills"] = [s.to_dict() for s in self.required_skills]
        return data


# ============================================================================
# 9. OPPORTUNITY SKILLS
# ============================================================================
class OpportunitySkill(db.Model):
    __tablename__ = "opportunity_skills"
    __table_args__ = (
        db.UniqueConstraint("opportunity_id", "skill_id", name="uq_opportunity_skill"),
    )

    id = db.Column(db.Integer, primary_key=True)
    opportunity_id = db.Column(db.Integer, db.ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    required_level = db.Column(db.Integer, nullable=False, default=3)  # 1 to 5
    weight = db.Column(db.Float, nullable=False, default=1.0)
    importance = db.Column(db.String(20), nullable=False, default="Important")  # 'Critical', 'Important', 'Nice-to-have'
    importance_multiplier = db.Column(db.Float, nullable=False, default=2.0)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    opportunity = db.relationship("Opportunity", back_populates="required_skills")
    skill = db.relationship("Skill", back_populates="opportunity_requirements")

    def to_dict(self):
        return {
            "id": self.id,
            "opportunity_id": self.opportunity_id,
            "skill_id": self.skill_id,
            "skill_name": self.skill.name if self.skill else None,
            "category": self.skill.category if self.skill else None,
            "required_level": self.required_level,
            "weight": self.weight,
            "importance": self.importance,
            "importance_multiplier": self.importance_multiplier,
        }


# ============================================================================
# 10. APPLICATIONS
# ============================================================================
class Application(db.Model):
    __tablename__ = "applications"
    __table_args__ = (
        db.UniqueConstraint("opportunity_id", "student_id", name="uq_opportunity_student_application"),
    )

    id = db.Column(db.Integer, primary_key=True)
    opportunity_id = db.Column(db.Integer, db.ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    current_status = db.Column(
        db.String(30),
        nullable=False,
        default="Applied",
        index=True
    )  # 'Applied', 'Under Review', 'Shortlisted', 'Interview Scheduled', 'Selected', 'Rejected'
    match_score_at_apply = db.Column(db.Float, nullable=False, default=0.0)
    snapshot_data = db.Column(db.Text, nullable=True)  # JSON text storing full explainable breakdown at application time
    applied_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    opportunity = db.relationship("Opportunity", back_populates="applications")
    student = db.relationship("StudentProfile", back_populates="applications")
    status_history = db.relationship("ApplicationStatusHistory", back_populates="application", cascade="all, delete-orphan", order_by="ApplicationStatusHistory.changed_at.desc()")

    def get_snapshot(self):
        if not self.snapshot_data:
            return {}
        try:
            return json.loads(self.snapshot_data)
        except Exception:
            return {}

    def set_snapshot(self, data_dict):
        self.snapshot_data = json.dumps(data_dict)

    def to_dict(self, include_history=False, include_snapshot=False):
        data = {
            "id": self.id,
            "opportunity_id": self.opportunity_id,
            "opportunity_title": self.opportunity.title if self.opportunity else None,
            "company_name": self.opportunity.company_name if self.opportunity else None,
            "type": self.opportunity.type if self.opportunity else None,
            "student_id": self.student_id,
            "student_name": self.student.full_name if self.student else None,
            "roll_number": self.student.roll_number if self.student else None,
            "department": self.student.department if self.student else None,
            "cgpa": self.student.cgpa if self.student else None,
            "current_status": self.current_status,
            "match_score_at_apply": self.match_score_at_apply,
            "applied_at": self.applied_at.isoformat() if self.applied_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_history:
            data["status_history"] = [h.to_dict() for h in self.status_history]
        if include_snapshot:
            data["snapshot"] = self.get_snapshot()
        return data


# ============================================================================
# 11. APPLICATION STATUS HISTORY
# ============================================================================
class ApplicationStatusHistory(db.Model):
    __tablename__ = "application_status_history"

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False)
    remarks = db.Column(db.Text, nullable=True)
    changed_by_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    changed_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    application = db.relationship("Application", back_populates="status_history")
    changed_by = db.relationship("User")

    def to_dict(self):
        return {
            "id": self.id,
            "application_id": self.application_id,
            "status": self.status,
            "remarks": self.remarks,
            "changed_by": self.changed_by.email if self.changed_by else "System",
            "changed_at": self.changed_at.isoformat() if self.changed_at else None,
        }


# ============================================================================
# 12. LEARNING RESOURCES
# ============================================================================
class LearningResource(db.Model):
    __tablename__ = "learning_resources"

    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    resource_type = db.Column(db.String(30), default="Documentation", nullable=False)  # 'Documentation', 'Course', 'Video', 'Article', 'Practice'
    estimated_hours = db.Column(db.Float, default=5.0, nullable=False)
    difficulty_level = db.Column(db.String(20), default="Beginner", nullable=False)  # 'Beginner', 'Intermediate', 'Advanced'
    is_free = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    skill = db.relationship("Skill", back_populates="learning_resources")

    def to_dict(self):
        return {
            "id": self.id,
            "skill_id": self.skill_id,
            "skill_name": self.skill.name if self.skill else None,
            "title": self.title,
            "url": self.url,
            "resource_type": self.resource_type,
            "estimated_hours": self.estimated_hours,
            "difficulty_level": self.difficulty_level,
            "is_free": self.is_free,
        }


# ============================================================================
# 13. SKILL PROGRESS
# ============================================================================
class SkillProgress(db.Model):
    __tablename__ = "skill_progress"
    __table_args__ = (
        db.UniqueConstraint("student_id", "skill_id", name="uq_student_skill_progress"),
    )

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    status = db.Column(db.String(30), default="not_started", nullable=False)  # 'not_started', 'in_progress', 'completed'
    hours_spent = db.Column(db.Float, default=0.0, nullable=False)
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    student = db.relationship("StudentProfile", back_populates="skill_progresses")
    skill = db.relationship("Skill")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "skill_id": self.skill_id,
            "skill_name": self.skill.name if self.skill else None,
            "status": self.status,
            "hours_spent": self.hours_spent,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


# ============================================================================
# 14. QUIZ QUESTIONS
# ============================================================================
class QuizQuestion(db.Model):
    __tablename__ = "quiz_questions"

    id = db.Column(db.Integer, primary_key=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.String(255), nullable=False)
    option_b = db.Column(db.String(255), nullable=False)
    option_c = db.Column(db.String(255), nullable=False)
    option_d = db.Column(db.String(255), nullable=False)
    correct_option = db.Column(db.String(1), nullable=False)  # 'A', 'B', 'C', 'D'
    explanation = db.Column(db.Text, nullable=True)
    difficulty = db.Column(db.String(20), default="medium", nullable=False)  # 'easy', 'medium', 'hard'
    target_level = db.Column(db.Integer, default=3, nullable=False)  # 1 to 5
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    skill = db.relationship("Skill", back_populates="quiz_questions")

    def to_dict(self, include_answer=False):
        data = {
            "id": self.id,
            "skill_id": self.skill_id,
            "skill_name": self.skill.name if self.skill else None,
            "question_text": self.question_text,
            "options": {
                "A": self.option_a,
                "B": self.option_b,
                "C": self.option_c,
                "D": self.option_d,
            },
            "difficulty": self.difficulty,
            "target_level": self.target_level,
        }
        if include_answer:
            data["correct_option"] = self.correct_option
            data["explanation"] = self.explanation
        return data


# ============================================================================
# 15. QUIZ ATTEMPTS
# ============================================================================
class QuizAttempt(db.Model):
    __tablename__ = "quiz_attempts"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = db.Column(db.Integer, db.ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)
    total_questions = db.Column(db.Integer, nullable=False)
    correct_answers = db.Column(db.Integer, nullable=False)
    score_percentage = db.Column(db.Float, nullable=False)
    passed = db.Column(db.Boolean, nullable=False)  # True if score >= 70%
    attempted_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    student = db.relationship("StudentProfile", back_populates="quiz_attempts")
    skill = db.relationship("Skill")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "skill_id": self.skill_id,
            "skill_name": self.skill.name if self.skill else None,
            "total_questions": self.total_questions,
            "correct_answers": self.correct_answers,
            "score_percentage": self.score_percentage,
            "passed": self.passed,
            "attempted_at": self.attempted_at.isoformat() if self.attempted_at else None,
        }


# ============================================================================
# 16. NOTIFICATIONS
# ============================================================================
class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(30), default="status_update", nullable=False)  # 'deadline_alert', 'status_update', 'skill_recommendation', 'quiz_result'
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    action_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    user = db.relationship("User", back_populates="notifications")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "title": self.title,
            "message": self.message,
            "notification_type": self.notification_type,
            "is_read": self.is_read,
            "action_url": self.action_url,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


# ============================================================================
# 17. XP LOG (GAMIFICATION)
# ============================================================================
class XPLog(db.Model):
    __tablename__ = "xp_log"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_type = db.Column(db.String(50), nullable=False)  # 'quiz_passed', 'skill_added', 'profile_completed', 'streak_maintained', 'application_submitted'
    points_earned = db.Column(db.Integer, nullable=False)
    description = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    # Relationships
    student = db.relationship("StudentProfile", back_populates="xp_logs")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "activity_type": self.activity_type,
            "points_earned": self.points_earned,
            "description": self.description,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
