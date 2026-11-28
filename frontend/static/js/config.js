/**
 * PlacePath Central Frontend Configuration
 * Single source of truth for API URLs, route mappings, and UI constants.
 * Synchronized with API_CONTRACT.md.
 */

const IS_STATIC_PREVIEW = window.location.pathname.includes("/templates/");

export const API_CONFIG = {
  BASE_URL: window.PLACEPATH_API_BASE || "/api",
  TIMEOUT_MS: 15000,
};

export const API_ENDPOINTS = {
  AUTH: {
    CSRF: "/auth/csrf",
    REGISTER: "/auth/register",
    LOGIN: "/auth/login",
    LOGOUT: "/auth/logout",
    ME: "/auth/me",
  },
  STUDENT: {
    DASHBOARD: "/student/dashboard",
    PROFILE: "/student/profile",
    SKILLS: "/student/skills",
    SKILL_DETAIL: (skillId) => `/student/skills/${skillId}`,
    GAMIFICATION: "/student/gamification",
  },
  RESUME: {
    UPLOAD: "/student/resume/upload",
    CONFIRM: "/resume/confirm-skills",
  },
  READINESS: {
    CARD: "/student/readiness-card",
  },
  SKILLS: {
    CATALOG: "/skills",
    GAP_OPPORTUNITY: (id) => `/analysis/opportunity/${id}`,
    GAP_ROLE: (id) => `/analysis/role-comparison`,
  },
  ROLES: {
    LIST: "/analysis/role-comparison",
    COMPARE: "/analysis/role-comparison",
  },
  OPPORTUNITIES: {
    LIST: "/opportunities",
    DETAIL: (id) => `/opportunities/${id}`,
    APPLY: (id) => `/opportunities/${id}/apply`,
  },
  APPLICATIONS: {
    LIST: "/applications",
    AUTOPSY: (id) => `/applications/${id}/autopsy`,
  },
  ROADMAP: {
    GET: "/roadmap",
    BY_OPPORTUNITY: (oppId) => `/roadmap/${oppId}`,
    SIMULATE: "/analysis/what-if",
  },
  STUDY_PLAN: {
    GET: "/study-plan",
    GENERATE: "/study-plan/generate",
  },
  QUIZZES: {
    LIST: "/quizzes/skills",
    QUESTIONS: (skillId) => `/quizzes/${skillId}`,
    SUBMIT: (skillId) => `/quizzes/${skillId}/submit`,
  },
  NOTIFICATIONS: {
    LIST: "/notifications",
    READ: (id) => `/notifications/${id}/read`,
    READ_ALL: "/notifications/mark-all-read",
  },
  ADMIN: {
    METRICS: "/admin/dashboard",
    HEATMAP: "/admin/analytics/heatmap",
    ANALYTICS: "/admin/analytics/placements",
    OPPORTUNITIES: "/opportunities",
    OPPORTUNITY_DETAIL: (id) => `/opportunities/${id}`,
    APPLICANTS: (id) => `/admin/opportunities/${id}/applicants`,
    APPLICATION_STATUS: (id) => `/applications/${id}/status`,
    ROLES: "/admin/roles",
    ROLE_DETAIL: (id) => `/admin/roles/${id}`,
    SKILLS: "/skills",
    SKILL_DETAIL: (id) => `/skills/${id}`,
    PREREQUISITES: (skillId) => `/admin/skills/${skillId}/prerequisites`,
    PREREQUISITE_DETAIL: (skillId, prereqId) => `/admin/skills/${skillId}/prerequisites/${prereqId}`,
    RESOURCES: "/admin/resources",
    RESOURCE_DETAIL: (id) => `/admin/resources/${id}`,
    QUIZZES: "/admin/quizzes/questions",
    QUIZ_DETAIL: (id) => `/admin/quizzes/questions/${id}`,
    STUDENTS: "/admin/students",
    STUDENT_STATUS: (id) => `/admin/students/${id}/status`,
  },
};

const FLASK_ROUTES = {
  LANDING: "/",
  LOGIN: "/login",
  REGISTER: "/register",
  STUDENT_DASHBOARD: "/student/dashboard",
  STUDENT_PROFILE: "/student/profile",
  STUDENT_RESUME: "/student/resume",
  STUDENT_OPPORTUNITIES: "/student/opportunities",
  STUDENT_OPPORTUNITY_DETAIL: "/student/opportunity",
  STUDENT_APPLICATIONS: "/student/applications",
  STUDENT_SKILL_GAP: "/student/skill-gap",
  STUDENT_WHAT_IF: "/student/what-if",
  STUDENT_ROLES: "/student/roles",
  STUDENT_ROADMAP: "/student/roadmap",
  STUDENT_STUDY_PLAN: "/student/study-plan",
  STUDENT_QUIZZES: "/student/quizzes",
  STUDENT_GAMIFICATION: "/student/gamification",
  STUDENT_NOTIFICATIONS: "/student/notifications",
  STUDENT_READINESS_CARD: "/student/readiness-card",
  ADMIN_DASHBOARD: "/admin/dashboard",
  ADMIN_OPPORTUNITIES: "/admin/opportunities",
  ADMIN_ROLES: "/admin/roles",
  ADMIN_SKILLS: "/admin/skills",
  ADMIN_RESOURCES: "/admin/resources",
  ADMIN_QUIZZES: "/admin/quizzes",
  ADMIN_STUDENTS: "/admin/students",
  ADMIN_APPLICANTS: "/admin/applicants",
  ADMIN_HEATMAP: "/admin/heatmap",
  ADMIN_ANALYTICS: "/admin/analytics",
};

const STATIC_ROUTES = {
  LANDING: "/templates/landing.html",
  LOGIN: "/templates/auth/login.html",
  REGISTER: "/templates/auth/register.html",
  STUDENT_DASHBOARD: "/templates/student/dashboard.html",
  STUDENT_PROFILE: "/templates/student/profile.html",
  STUDENT_RESUME: "/templates/student/resume.html",
  STUDENT_OPPORTUNITIES: "/templates/student/opportunities.html",
  STUDENT_OPPORTUNITY_DETAIL: "/templates/student/opportunity_detail.html",
  STUDENT_APPLICATIONS: "/templates/student/applications.html",
  STUDENT_SKILL_GAP: "/templates/student/skill_gap.html",
  STUDENT_WHAT_IF: "/templates/student/what_if.html",
  STUDENT_ROLES: "/templates/student/role_comparison.html",
  STUDENT_ROADMAP: "/templates/student/roadmap.html",
  STUDENT_STUDY_PLAN: "/templates/student/study_plan.html",
  STUDENT_QUIZZES: "/templates/student/quizzes.html",
  STUDENT_GAMIFICATION: "/templates/student/gamification.html",
  STUDENT_NOTIFICATIONS: "/templates/student/notifications.html",
  STUDENT_READINESS_CARD: "/templates/student/readiness_card.html",
  ADMIN_DASHBOARD: "/templates/admin/dashboard.html",
  ADMIN_OPPORTUNITIES: "/templates/admin/opportunities.html",
  ADMIN_ROLES: "/templates/admin/roles.html",
  ADMIN_SKILLS: "/templates/admin/skills.html",
  ADMIN_RESOURCES: "/templates/admin/resources.html",
  ADMIN_QUIZZES: "/templates/admin/quizzes.html",
  ADMIN_STUDENTS: "/templates/admin/students.html",
  ADMIN_APPLICANTS: "/templates/admin/applicants.html",
  ADMIN_HEATMAP: "/templates/admin/heatmap.html",
  ADMIN_ANALYTICS: "/templates/admin/analytics.html",
};

export const APP_ROUTES = IS_STATIC_PREVIEW ? STATIC_ROUTES : FLASK_ROUTES;

export function resolveRoute(routeKeyOrPath) {
  if (!routeKeyOrPath) return APP_ROUTES.LANDING;
  if (APP_ROUTES[routeKeyOrPath]) return APP_ROUTES[routeKeyOrPath];
  if (IS_STATIC_PREVIEW) {
    const matchedKey = Object.keys(FLASK_ROUTES).find(
      (k) => FLASK_ROUTES[k] === routeKeyOrPath
    );
    if (matchedKey) return STATIC_ROUTES[matchedKey];
  }
  return routeKeyOrPath;
}

export const APP_CONSTANTS = {
  THEME_STORAGE_KEY: "placepath_theme",
  DEFAULT_THEME: "dark",
  APPLICATION_STAGES: [
    "Applied",
    "Under Review",
    "Shortlisted",
    "Interview Scheduled",
    "Selected",
    "Rejected",
  ],
  BRANCH_OPTIONS: [
    { value: "CSE", label: "Computer Science & Engineering (CSE)" },
    { value: "IT", label: "Information Technology (IT)" },
    { value: "ECE", label: "Electronics & Communication (ECE)" },
    { value: "EEE", label: "Electrical & Electronics (EEE)" },
    { value: "MECH", label: "Mechanical Engineering (MECH)" },
    { value: "CIVIL", label: "Civil Engineering (CIVIL)" },
    { value: "AIDS", label: "AI & Data Science (AIDS)" },
    { value: "CSBS", label: "CS & Business Systems (CSBS)" },
  ],
};
