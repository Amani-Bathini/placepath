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
  // Phase 1: Authentication & Session (Defined in API_CONTRACT.md)
  AUTH: {
    CSRF: "/auth/csrf",
    REGISTER: "/auth/register",
    LOGIN: "/auth/login",
    LOGOUT: "/auth/logout",
    ME: "/auth/me",
  },
  // Upcoming Phases (To be detailed in API_CONTRACT.md per phase)
  STUDENT: {
    DASHBOARD: "/student/dashboard",
    PROFILE: "/student/profile",
    SKILLS: "/student/skills",
    SKILL_DETAIL: (skillId) => `/student/skills/${skillId}`,
    RESUME: "/student/resume",
    GAMIFICATION: "/student/gamification",
    READINESS_CARD: "/student/readiness-card",
  },
  SKILLS: {
    CATALOG: "/skills",
  },
  OPPORTUNITIES: {
    LIST: "/opportunities",
    DETAIL: (id) => `/opportunities/${id}`,
    APPLY: (id) => `/opportunities/${id}/apply`,
  },
  APPLICATIONS: {
    LIST: "/applications",
  },
  ANALYSIS: {
    OPPORTUNITY: (id) => `/analysis/opportunity/${id}`,
    WHAT_IF: "/analysis/what-if",
    ROLE_COMPARISON: "/analysis/role-comparison",
  },
  ROADMAP: {
    GET: "/roadmap",
  },
  STUDY_PLAN: {
    GET: "/study-plan",
    GENERATE: "/study-plan/generate",
  },
  QUIZZES: {
    SKILLS: "/quizzes/skills",
    DETAIL: (skillId) => `/quizzes/${skillId}`,
    SUBMIT: (skillId) => `/quizzes/${skillId}/submit`,
  },
  NOTIFICATIONS: {
    LIST: "/notifications",
    READ: (id) => `/notifications/${id}/read`,
  },
  ADMIN: {
    DASHBOARD: "/admin/dashboard",
    OPPORTUNITIES: "/admin/opportunities",
    ROLES: "/admin/roles",
    SKILLS: "/admin/skills",
    RESOURCES: "/admin/resources",
    QUIZZES: "/admin/quizzes",
    STUDENTS: "/admin/students",
    APPLICANTS: (id) => `/admin/opportunities/${id}/applicants`,
    HEATMAP: "/admin/analytics/heatmap",
    ANALYTICS: "/admin/analytics/placements",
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
  STUDENT_APPLICATIONS: "/student/applications",
  STUDENT_SKILL_GAP: "/student/skill-gap",
  STUDENT_WHAT_IF: "/student/what-if",
  STUDENT_ROLES: "/student/roles",
  STUDENT_ROADMAP: "/student/roadmap",
  STUDENT_STUDY_PLAN: "/student/study-plan",
  STUDENT_QUIZZES: "/student/quizzes",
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
  STUDENT_APPLICATIONS: "/templates/student/applications.html",
  STUDENT_SKILL_GAP: "/templates/student/skill-gap.html",
  STUDENT_WHAT_IF: "/templates/student/what-if.html",
  STUDENT_ROLES: "/templates/student/role-comparison.html",
  STUDENT_ROADMAP: "/templates/student/roadmap.html",
  STUDENT_STUDY_PLAN: "/templates/student/study-plan.html",
  STUDENT_QUIZZES: "/templates/student/quizzes.html",
  STUDENT_NOTIFICATIONS: "/templates/student/notifications.html",
  STUDENT_READINESS_CARD: "/templates/student/readiness-card.html",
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
  BRANCH_OPTIONS: [
    "Computer Science & Engineering",
    "Information Technology",
    "Electronics & Communication",
    "Electrical Engineering",
    "Mechanical Engineering",
    "Civil Engineering",
    "Artificial Intelligence & Data Science",
  ],
};
