/**
 * PlacePath Shared UI Utilities & Authenticated App Shell
 * Handles theme toggling, toast notifications, loading indicators,
 * validation error rendering, empty/error states, and sidebar navigation.
 */

import { APP_CONSTANTS, APP_ROUTES, API_ENDPOINTS } from "./config.js";
import { api } from "./api.js";

/* ==========================================================================
   Theme Management (Dark Navy Default / Light Toggle)
   ========================================================================== */
export function getPreferredTheme() {
  const saved = window.localStorage.getItem(APP_CONSTANTS.THEME_STORAGE_KEY);
  if (saved === "dark" || saved === "light") return saved;
  return APP_CONSTANTS.DEFAULT_THEME;
}

export function applyTheme(theme) {
  document.documentElement.setAttribute("data-theme", theme);
  window.localStorage.setItem(APP_CONSTANTS.THEME_STORAGE_KEY, theme);

  document.querySelectorAll("[data-theme-icon]").forEach((icon) => {
    icon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-stars-fill";
  });

  document.querySelectorAll("[data-theme-label]").forEach((label) => {
    label.textContent = theme === "dark" ? "Light Mode" : "Dark Mode";
  });
}

export function initThemeToggle() {
  applyTheme(getPreferredTheme());
  document.querySelectorAll("[data-action='toggle-theme']").forEach((btn) => {
    btn.addEventListener("click", () => {
      const current = document.documentElement.getAttribute("data-theme") || "dark";
      applyTheme(current === "dark" ? "light" : "dark");
    });
  });
}

/* ==========================================================================
   Toast Notifications
   ========================================================================== */
function ensureToastContainer() {
  let container = document.getElementById("ppToastContainer");
  if (!container) {
    container = document.createElement("div");
    container.id = "ppToastContainer";
    container.className = "pp-toast-container";
    container.setAttribute("aria-live", "polite");
    container.setAttribute("aria-atomic", "true");
    document.body.appendChild(container);
  }
  return container;
}

export function showToast({ type = "info", title = "", message = "", delay = 4200 } = {}) {
  const container = ensureToastContainer();
  const iconMap = {
    success: "bi-check-circle-fill text-success",
    danger: "bi-exclamation-octagon-fill text-danger",
    warning: "bi-exclamation-triangle-fill text-warning",
    info: "bi-info-circle-fill text-info",
  };

  const toastEl = document.createElement("div");
  toastEl.className = "toast pp-toast show";
  toastEl.setAttribute("role", "alert");
  toastEl.innerHTML = `
    <div class="toast-body d-flex align-items-start gap-2 p-3">
      <i class="bi ${iconMap[type] || iconMap.info} fs-5 mt-1 flex-shrink-0"></i>
      <div class="flex-grow-1">
        ${title ? `<div class="fw-semibold small mb-1">${escapeHtml(title)}</div>` : ""}
        <div class="small text-secondary-pp">${escapeHtml(message)}</div>
      </div>
      <button type="button" class="btn-close btn-close-white ms-2" aria-label="Close"></button>
    </div>
  `;

  const closeBtn = toastEl.querySelector(".btn-close");
  const removeToast = () => toastEl.remove();
  closeBtn?.addEventListener("click", removeToast);
  container.appendChild(toastEl);

  if (delay > 0) {
    window.setTimeout(removeToast, delay);
  }
}

/* ==========================================================================
   Loading Indicators
   ========================================================================== */
export function setButtonLoading(button, isLoading, loadingText = "Please wait...") {
  if (!button) return;
  if (isLoading) {
    if (!button.dataset.originalHtml) {
      button.dataset.originalHtml = button.innerHTML;
    }
    button.disabled = true;
    button.innerHTML = `
      <span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
      <span>${escapeHtml(loadingText)}</span>
    `;
  } else {
    button.disabled = false;
    if (button.dataset.originalHtml) {
      button.innerHTML = button.dataset.originalHtml;
    }
  }
}

export function showPageLoader(message = "Loading PlacePath...") {
  let loader = document.getElementById("ppPageLoader");
  if (!loader) {
    loader = document.createElement("div");
    loader.id = "ppPageLoader";
    loader.className = "pp-page-loader";
    loader.innerHTML = `
      <div class="spinner-border text-primary" style="width: 2.5rem; height: 2.5rem;" role="status"></div>
      <div class="small fw-medium text-light" data-loader-text></div>
    `;
    document.body.appendChild(loader);
  }
  const textEl = loader.querySelector("[data-loader-text]");
  if (textEl) textEl.textContent = message;
  loader.classList.remove("d-none");
}

export function hidePageLoader() {
  const loader = document.getElementById("ppPageLoader");
  if (loader) loader.classList.add("d-none");
}

/* ==========================================================================
   Form Validation & Error Rendering
   ========================================================================== */
export function clearFormErrors(formEl, alertBoxId = null) {
  if (!formEl) return;
  formEl.querySelectorAll(".is-invalid").forEach((el) => el.classList.remove("is-invalid"));
  formEl.querySelectorAll("[data-error-for]").forEach((el) => {
    el.textContent = "";
    el.classList.add("d-none");
  });
  if (alertBoxId) {
    const alertBox = document.getElementById(alertBoxId);
    if (alertBox) {
      alertBox.classList.add("d-none");
      alertBox.textContent = "";
    }
  }
}

export function setFieldError(formEl, fieldName, message) {
  const input = formEl.querySelector(`[name="${fieldName}"]`);
  if (input) input.classList.add("is-invalid");

  const feedback = formEl.querySelector(`[data-error-for="${fieldName}"]`);
  if (feedback) {
    feedback.textContent = message;
    feedback.classList.remove("d-none");
  }
}

export function showFormAlert(alertBoxId, message, type = "danger") {
  const alertBox = document.getElementById(alertBoxId);
  if (!alertBox) return;
  alertBox.className = `pp-alert pp-alert-${type} mb-3`;
  alertBox.innerHTML = `
    <i class="bi ${type === "danger" ? "bi-exclamation-circle-fill" : "bi-check-circle-fill"} mt-1"></i>
    <div>${escapeHtml(message)}</div>
  `;
  alertBox.classList.remove("d-none");
}

export function applyBackendErrors(formEl, apiError, alertBoxId = null) {
  if (apiError?.details && typeof apiError.details === "object") {
    const entries = Object.entries(apiError.details);
    entries.forEach(([field, msg]) => {
      setFieldError(formEl, field, Array.isArray(msg) ? msg[0] : String(msg));
    });
  }
  if (alertBoxId && apiError?.message) {
    showFormAlert(alertBoxId, apiError.message, "danger");
  }
}

/* ==========================================================================
   Empty & Error States
   ========================================================================== */
export function renderEmptyState(container, { icon = "bi-inbox", title = "No records found", message = "" } = {}) {
  if (!container) return;
  container.innerHTML = `
    <div class="pp-state-box">
      <div class="pp-state-icon"><i class="bi ${icon}"></i></div>
      <h6 class="fw-semibold mb-1">${escapeHtml(title)}</h6>
      <p class="small text-secondary-pp mb-0">${escapeHtml(message)}</p>
    </div>
  `;
}

export function renderErrorState(container, { title = "Could not load data", message = "Please try again.", onRetry = null } = {}) {
  if (!container) return;
  container.innerHTML = `
    <div class="pp-state-box">
      <div class="pp-state-icon text-danger"><i class="bi bi-wifi-off"></i></div>
      <h6 class="fw-semibold mb-1">${escapeHtml(title)}</h6>
      <p class="small text-secondary-pp mb-3">${escapeHtml(message)}</p>
      ${onRetry ? `<button type="button" class="btn btn-pp-outline btn-sm" data-retry-btn>Retry</button>` : ""}
    </div>
  `;
  if (onRetry) {
    container.querySelector("[data-retry-btn]")?.addEventListener("click", onRetry);
  }
}

/* ==========================================================================
   Navigation Shell Builder (Student & Admin Sidebars)
   ========================================================================== */
const STUDENT_NAV = [
  {
    section: "Overview",
    items: [
      { key: "dashboard", label: "Dashboard", icon: "bi-grid-1x2-fill", href: APP_ROUTES.STUDENT_DASHBOARD },
      { key: "profile", label: "Profile & Skills", icon: "bi-person-badge-fill", href: APP_ROUTES.STUDENT_PROFILE },
      { key: "resume", label: "Resume Parser", icon: "bi-file-earmark-arrow-up-fill", href: APP_ROUTES.STUDENT_RESUME },
    ],
  },
  {
    section: "Placements",
    items: [
      { key: "opportunities", label: "Opportunities", icon: "bi-briefcase-fill", href: APP_ROUTES.STUDENT_OPPORTUNITIES },
      { key: "applications", label: "Application Tracker", icon: "bi-kanban-fill", href: APP_ROUTES.STUDENT_APPLICATIONS },
    ],
  },
  {
    section: "Skill-Gap Engine",
    items: [
      { key: "skill-gap", label: "Skill-Gap Analysis", icon: "bi-bullseye", href: APP_ROUTES.STUDENT_SKILL_GAP },
      { key: "what-if", label: "What-If Simulator", icon: "bi-sliders2-vertical", href: APP_ROUTES.STUDENT_WHAT_IF },
      { key: "roles", label: "Role Comparison", icon: "bi-diagram-3-fill", href: APP_ROUTES.STUDENT_ROLES },
      { key: "roadmap", label: "Learning Roadmap", icon: "bi-signpost-split-fill", href: APP_ROUTES.STUDENT_ROADMAP },
      { key: "study-plan", label: "Study Plan", icon: "bi-calendar2-week-fill", href: APP_ROUTES.STUDENT_STUDY_PLAN },
      { key: "quizzes", label: "Skill Quizzes", icon: "bi-patch-check-fill", href: APP_ROUTES.STUDENT_QUIZZES },
    ],
  },
  {
    section: "Profile & Alerts",
    items: [
      { key: "gamification", label: "XP & Skill Tree", icon: "bi-trophy-fill", href: APP_ROUTES.STUDENT_GAMIFICATION },
      { key: "readiness-card", label: "Readiness Card", icon: "bi-qr-code", href: APP_ROUTES.STUDENT_READINESS_CARD },
      { key: "notifications", label: "Notifications", icon: "bi-bell-fill", href: APP_ROUTES.STUDENT_NOTIFICATIONS },
    ],
  },
];

const ADMIN_NAV = [
  {
    section: "Overview",
    items: [
      { key: "admin-dashboard", label: "Admin Dashboard", icon: "bi-speedometer2", href: APP_ROUTES.ADMIN_DASHBOARD },
      { key: "admin-analytics", label: "Placement Analytics", icon: "bi-bar-chart-line-fill", href: APP_ROUTES.ADMIN_ANALYTICS },
      { key: "admin-heatmap", label: "Cohort Gap Heatmap", icon: "bi-grid-3x3-gap-fill", href: APP_ROUTES.ADMIN_HEATMAP },
    ],
  },
  {
    section: "Placement Operations",
    items: [
      { key: "admin-opportunities", label: "Opportunities", icon: "bi-briefcase-fill", href: APP_ROUTES.ADMIN_OPPORTUNITIES },
      { key: "admin-applicants", label: "Applicant Ranking", icon: "bi-trophy-fill", href: APP_ROUTES.ADMIN_APPLICANTS },
      { key: "admin-students", label: "Students", icon: "bi-people-fill", href: APP_ROUTES.ADMIN_STUDENTS },
    ],
  },
  {
    section: "Taxonomy & Content",
    items: [
      { key: "admin-roles", label: "Job Roles", icon: "bi-diagram-3-fill", href: APP_ROUTES.ADMIN_ROLES },
      { key: "admin-skills", label: "Skills & Prereqs", icon: "bi-cpu-fill", href: APP_ROUTES.ADMIN_SKILLS },
      { key: "admin-resources", label: "Learning Resources", icon: "bi-book-fill", href: APP_ROUTES.ADMIN_RESOURCES },
      { key: "admin-quizzes", label: "Skill Quizzes", icon: "bi-ui-checks-grid", href: APP_ROUTES.ADMIN_QUIZZES },
    ],
  },
];

export function renderSidebarNav(role = "student", activeKey = "dashboard") {
  const container = document.getElementById("ppSidebarNav");
  if (!container) return;

  const groups = role === "admin" ? ADMIN_NAV : STUDENT_NAV;
  container.innerHTML = groups
    .map(
      (group) => `
      <div class="pp-nav-section-label">${escapeHtml(group.section)}</div>
      ${group.items
        .map(
          (item) => `
        <a href="${item.href}" class="pp-nav-link ${item.key === activeKey ? "active" : ""}">
          <i class="bi ${item.icon}"></i>
          <span>${escapeHtml(item.label)}</span>
        </a>`
        )
        .join("")}
    `
    )
    .join("");
}

export function mountShellChrome() {
  const shell = document.querySelector("[data-pp-shell]");
  if (!shell || document.getElementById("ppSidebar")) return;

  const role = shell.dataset.role || "student";
  const title = shell.dataset.title || "PlacePath";
  const subtitle = shell.dataset.subtitle || "";
  const mainEl = shell.querySelector("main.pp-content");
  if (!mainEl) return;

  const backdrop = document.createElement("div");
  backdrop.id = "ppSidebarBackdrop";
  backdrop.className = "pp-sidebar-backdrop";

  const sidebar = document.createElement("aside");
  sidebar.id = "ppSidebar";
  sidebar.className = "pp-sidebar";
  sidebar.setAttribute("aria-label", "Primary Navigation");
  sidebar.innerHTML = `
    <div class="pp-sidebar-header">
      <a href="${APP_ROUTES.LANDING}" class="pp-brand">
        <span class="pp-brand-icon"><i class="bi bi-compass-fill"></i></span>
        <span>Place<span class="text-gradient">Path</span></span>
      </a>
      <button id="ppCloseSidebarBtn" type="button" class="btn btn-pp-icon d-lg-none" aria-label="Close sidebar">
        <i class="bi bi-x-lg"></i>
      </button>
    </div>
    <nav id="ppSidebarNav" class="pp-sidebar-body"></nav>
    <div class="pp-sidebar-footer">
      <button type="button" class="btn btn-pp-outline w-100 btn-sm d-flex align-items-center justify-content-center gap-2" data-action="logout">
        <i class="bi bi-box-arrow-left"></i>
        <span>Sign Out</span>
      </button>
    </div>
  `;

  const mainWrapper = document.createElement("div");
  mainWrapper.className = "pp-main-wrapper";
  const notifHref =
    role === "admin" ? APP_ROUTES.ADMIN_DASHBOARD : APP_ROUTES.STUDENT_NOTIFICATIONS;
  const profileHref =
    role === "admin" ? APP_ROUTES.ADMIN_DASHBOARD : APP_ROUTES.STUDENT_PROFILE;

  mainWrapper.innerHTML = `
    <header class="pp-topbar">
      <div class="d-flex align-items-center gap-3">
        <button id="ppMobileMenuBtn" type="button" class="btn btn-pp-icon d-lg-none" aria-label="Open navigation">
          <i class="bi bi-list fs-5"></i>
        </button>
        <div>
          <h1 id="ppTopbarTitle" class="h6 mb-0 fw-semibold">${escapeHtml(title)}</h1>
          ${subtitle ? `<div id="ppTopbarSubtitle" class="small text-muted-pp d-none d-sm-block">${escapeHtml(subtitle)}</div>` : ""}
        </div>
      </div>
      <div class="d-flex align-items-center gap-2">
        <button type="button" class="btn btn-pp-icon" data-action="toggle-theme" title="Toggle Theme" aria-label="Toggle theme">
          <i data-theme-icon class="bi bi-sun-fill"></i>
        </button>
        ${
          role === "student"
            ? `<a href="${notifHref}" class="btn btn-pp-icon position-relative" aria-label="Notifications">
                 <i class="bi bi-bell"></i>
                 <span id="ppNotifCount" class="position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger d-none" style="font-size: 0.65rem;">0</span>
               </a>`
            : ""
        }
        <div class="dropdown">
          <button class="pp-user-chip dropdown-toggle border-0" type="button" data-bs-toggle="dropdown" aria-expanded="false">
            <span id="ppUserAvatar" class="pp-avatar">${role === "admin" ? "AD" : "ST"}</span>
            <span class="d-none d-md-flex flex-column text-start lh-sm me-1">
              <span id="ppUserName" class="small fw-semibold">${role === "admin" ? "Placement Officer" : "Student"}</span>
              <span id="ppUserRole" class="text-muted-pp" style="font-size: 0.72rem;">${role === "admin" ? "Placement Officer" : "Student"}</span>
            </span>
          </button>
          <ul class="dropdown-menu dropdown-menu-end shadow-lg" style="background-color: var(--pp-bg-elevated); border-color: var(--pp-border-subtle);">
            <li><a class="dropdown-item text-body d-flex align-items-center gap-2" href="${profileHref}"><i class="bi bi-person"></i> ${role === "admin" ? "Admin Overview" : "Profile &amp; Skills"}</a></li>
            ${
              role === "student"
                ? `<li><a class="dropdown-item text-body d-flex align-items-center gap-2" href="${APP_ROUTES.STUDENT_READINESS_CARD}"><i class="bi bi-qr-code"></i> Readiness Card</a></li>`
                : ""
            }
            <li><hr class="dropdown-divider" /></li>
            <li><button type="button" class="dropdown-item text-danger d-flex align-items-center gap-2" data-action="logout"><i class="bi bi-box-arrow-right"></i> Sign Out</button></li>
          </ul>
        </div>
      </div>
    </header>
  `;

  mainWrapper.appendChild(mainEl);
  shell.appendChild(backdrop);
  shell.appendChild(sidebar);
  shell.appendChild(mainWrapper);
}

export function initAppShell({ role = "student", activeKey = "dashboard", user = null } = {}) {
  mountShellChrome();
  initThemeToggle();
  renderSidebarNav(role, activeKey);

  // Mobile sidebar drawer
  const sidebar = document.getElementById("ppSidebar");
  const backdrop = document.getElementById("ppSidebarBackdrop");
  const openBtn = document.getElementById("ppMobileMenuBtn");
  const closeBtn = document.getElementById("ppCloseSidebarBtn");

  const toggleDrawer = (open) => {
    sidebar?.classList.toggle("open", open);
    backdrop?.classList.toggle("show", open);
  };

  openBtn?.addEventListener("click", () => toggleDrawer(true));
  closeBtn?.addEventListener("click", () => toggleDrawer(false));
  backdrop?.addEventListener("click", () => toggleDrawer(false));

  // Populate user identity if available
  if (user) {
    const normalizedName =
      user.full_name || user.student_profile?.full_name || user.profile?.full_name || user.email || "Student";
    const normalizedRole = user.role || "student";
    const unreadCount =
      typeof user.unread_notifications === "number"
        ? user.unread_notifications
        : null;

    const nameEl = document.getElementById("ppUserName");
    const roleEl = document.getElementById("ppUserRole");
    const avatarEl = document.getElementById("ppUserAvatar");
    const notifBadge = document.getElementById("ppNotifCount");

    if (nameEl) nameEl.textContent = normalizedName;
    if (roleEl) roleEl.textContent = normalizedRole === "admin" ? "Placement Officer" : "Student";
    if (avatarEl) {
      const initials = normalizedName
        .split(/\s+/)
        .slice(0, 2)
        .map((p) => p[0]?.toUpperCase() || "")
        .join("");
      avatarEl.textContent = initials || "U";
    }
    if (notifBadge && unreadCount !== null) {
      notifBadge.textContent = unreadCount;
      notifBadge.classList.toggle("d-none", unreadCount <= 0);
    }
  }

  // Logout action
  document.querySelectorAll("[data-action='logout']").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api.post(API_ENDPOINTS.AUTH.LOGOUT, {}, { redirectOn401: false });
      } catch {
        // Proceed to login even if session already expired
      }
      window.location.href = APP_ROUTES.LOGIN;
    });
  });
}

export function getChartThemeColors() {
  const isLight = document.documentElement.getAttribute("data-theme") === "light";
  return {
    textColor: isLight ? "#475569" : "#94a3b8",
    gridColor: isLight ? "rgba(15, 23, 42, 0.08)" : "rgba(148, 163, 184, 0.12)",
    surfaceColor: isLight ? "#ffffff" : "#162038",
  };
}

export function formatDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function getDaysRemaining(isoString) {
  if (!isoString) return null;
  const target = new Date(isoString);
  if (Number.isNaN(target.getTime())) return null;
  const diffMs = target.getTime() - Date.now();
  return Math.ceil(diffMs / (1000 * 60 * 60 * 24));
}

export function getApplicationStatusBadge(status) {
  const map = {
    Applied: "pp-badge-blue",
    "Under Review": "pp-badge-purple",
    Shortlisted: "pp-badge-success",
    "Interview Scheduled": "pp-badge-warning",
    Selected: "pp-badge-success",
    Rejected: "pp-badge-danger",
  };
  return `<span class="pp-badge ${map[status] || "pp-badge-blue"}">${escapeHtml(status || "Applied")}</span>`;
}

export function bindDataRoutes() {
  document.querySelectorAll("[data-route]").forEach((el) => {
    const key = el.getAttribute("data-route");
    if (APP_ROUTES[key]) el.setAttribute("href", APP_ROUTES[key]);
  });
}

export function escapeHtml(str) {
  return String(str ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}
