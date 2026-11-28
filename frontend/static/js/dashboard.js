/**
 * PlacePath Student Dashboard Controller
 * Fetches real dashboard KPIs, charts, opportunities, deadlines, and notifications.
 */

import { API_ENDPOINTS, APP_ROUTES } from "./config.js";
import { api } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  escapeHtml,
  formatDate,
  getChartThemeColors,
  getDaysRemaining,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  showPageLoader,
  hidePageLoader,
} from "./ui.js";

let appChartInstance = null;
let skillChartInstance = null;
let latestDashboardData = null;

function bindRoutes() {
  document.querySelectorAll("[data-route]").forEach((el) => {
    const key = el.getAttribute("data-route");
    if (APP_ROUTES[key]) el.setAttribute("href", APP_ROUTES[key]);
  });
}

function renderKpis(data) {
  const stats = data.stats || data;
  const totalOpp = stats.total_opportunities ?? 0;
  const submitted = stats.applications_submitted ?? 0;
  const shortlisted = stats.shortlisted_applications ?? 0;
  const rejected = stats.rejected_applications ?? 0;
  const profilePct = Math.round(stats.profile_completed_pct ?? 0);
  const readinessPct = Math.round(stats.skill_readiness_pct ?? 0);

  document.getElementById("kpiTotalOpportunities").textContent = totalOpp;
  document.getElementById("kpiSubmitted").textContent = submitted;
  document.getElementById("kpiShortlisted").textContent = shortlisted;
  document.getElementById("kpiRejected").textContent = rejected;
  document.getElementById("kpiProfilePct").textContent = `${profilePct}%`;
  document.getElementById("kpiProfileBar").style.width = `${Math.min(100, Math.max(0, profilePct))}%`;
  document.getElementById("kpiReadinessPct").textContent = `${readinessPct}%`;
  document.getElementById("kpiReadinessBar").style.width = `${Math.min(100, Math.max(0, readinessPct))}%`;

  const heading = document.getElementById("welcomeHeading");
  const studentName = data.student?.full_name || data.full_name;
  if (heading && studentName) {
    heading.textContent = `Welcome back, ${studentName}`;
  }
}

function renderApplicationChart(data) {
  const wrap = document.getElementById("appChartWrap");
  const emptyEl = document.getElementById("appChartEmpty");
  const dist = data.application_status_distribution || {};
  const labels = Object.keys(dist);
  const values = Object.values(dist).map((v) => Number(v) || 0);
  const total = values.reduce((acc, n) => acc + n, 0);

  if (appChartInstance) {
    appChartInstance.destroy();
    appChartInstance = null;
  }

  if (!labels.length || total === 0) {
    wrap.classList.add("d-none");
    emptyEl.classList.remove("d-none");
    renderEmptyState(emptyEl, {
      icon: "bi-send",
      title: "No applications submitted yet",
      message: "Apply to matching placement or internship drives to track your pipeline here.",
    });
    return;
  }

  wrap.classList.remove("d-none");
  emptyEl.classList.add("d-none");

  const theme = getChartThemeColors();
  const palette = ["#3b82f6", "#8b5cf6", "#10b981", "#06b6d4", "#22c55e", "#ef4444"];
  const ctx = document.getElementById("applicationStatusChart").getContext("2d");

  appChartInstance = new window.Chart(ctx, {
    type: "doughnut",
    data: {
      labels,
      datasets: [
        {
          data: values,
          backgroundColor: labels.map((_, i) => palette[i % palette.length]),
          borderColor: theme.surfaceColor,
          borderWidth: 3,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "66%",
      plugins: {
        legend: {
          position: "bottom",
          labels: { color: theme.textColor, boxWidth: 12, padding: 14 },
        },
      },
    },
  });
}

function renderSkillChart(data) {
  const wrap = document.getElementById("skillChartWrap");
  const emptyEl = document.getElementById("skillChartEmpty");
  const skills = (data.skills_summary || data.skills || []).slice(0, 8);

  if (skillChartInstance) {
    skillChartInstance.destroy();
    skillChartInstance = null;
  }

  if (!skills.length) {
    wrap.classList.add("d-none");
    emptyEl.classList.remove("d-none");
    renderEmptyState(emptyEl, {
      icon: "bi-cpu",
      title: "No skills added yet",
      message: "Add your technical skills in Profile & Skills to visualize proficiency.",
    });
    return;
  }

  wrap.classList.remove("d-none");
  emptyEl.classList.add("d-none");

  const theme = getChartThemeColors();
  const ctx = document.getElementById("skillProficiencyChart").getContext("2d");

  skillChartInstance = new window.Chart(ctx, {
    type: "bar",
    data: {
      labels: skills.map((s) => s.skill_name || s.name),
      datasets: [
        {
          label: "Proficiency (1–5)",
          data: skills.map((s) => Number(s.proficiency_level) || 0),
          backgroundColor: skills.map((s) =>
            s.is_verified ? "rgba(16, 185, 129, 0.85)" : "rgba(139, 92, 246, 0.8)"
          ),
          borderRadius: 6,
          barThickness: 18,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: {
          min: 0,
          max: 5,
          ticks: { stepSize: 1, color: theme.textColor },
          grid: { color: theme.gridColor },
        },
        y: {
          ticks: { color: theme.textColor },
          grid: { display: false },
        },
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            afterLabel: (ctxItem) => {
              const skill = skills[ctxItem.dataIndex];
              return skill?.is_verified
                ? "Status: Verified (1.0x credit)"
                : "Status: Self-reported (0.8x credit)";
            },
          },
        },
      },
    },
  });
}

function renderRecentOpportunities(list) {
  const container = document.getElementById("recentOpportunitiesList");
  if (!list || !list.length) {
    container.innerHTML = `<div class="p-3"></div>`;
    renderEmptyState(container.firstElementChild, {
      icon: "bi-briefcase",
      title: "No open opportunities",
      message: "New placement and internship drives will appear here once published.",
    });
    return;
  }

  container.innerHTML = list
    .map((opp) => {
      const readiness = opp.match_score ?? opp.student_readiness ?? opp.readiness_percentage;
      const readinessLabel =
        typeof readiness === "number" ? `${Math.round(readiness)}% fit` : "Analyze fit";
      const typeClass = opp.type === "internship" ? "pp-badge-blue" : "pp-badge-purple";

      return `
        <div class="pp-list-item">
          <div class="d-flex justify-content-between align-items-start gap-2 mb-1">
            <div>
              <div class="fw-semibold small">${escapeHtml(opp.title)}</div>
              <div class="small text-secondary-pp">${escapeHtml(opp.company_name)} · ${escapeHtml(opp.location || "Remote")}</div>
            </div>
            <span class="pp-badge ${typeClass} text-capitalize">${escapeHtml(opp.type || "placement")}</span>
          </div>
          <div class="d-flex justify-content-between align-items-center mt-2">
            <span class="small text-muted-pp">${escapeHtml(opp.stipend_or_salary || "Competitive")}</span>
            <a href="${APP_ROUTES.STUDENT_OPPORTUNITY_DETAIL}?id=${opp.id}" class="small fw-semibold">${escapeHtml(readinessLabel)} <i class="bi bi-arrow-right"></i></a>
          </div>
        </div>
      `;
    })
    .join("");
}

function renderUpcomingDeadlines(list) {
  const container = document.getElementById("upcomingDeadlinesList");
  if (!list || !list.length) {
    container.innerHTML = `<div class="p-3"></div>`;
    renderEmptyState(container.firstElementChild, {
      icon: "bi-calendar-check",
      title: "No urgent deadlines",
      message: "All active drive deadlines are comfortably ahead.",
    });
    return;
  }

  container.innerHTML = list
    .map((item) => {
      const days = item.days_left ?? getDaysRemaining(item.application_deadline);
      let badgeClass = "pp-badge-blue";
      let badgeText = formatDate(item.application_deadline);
      if (typeof days === "number") {
        if (days <= 2) badgeClass = "pp-badge-danger";
        else if (days <= 5) badgeClass = "pp-badge-warning";
        badgeText = days <= 0 ? "Closing today" : `${days}d left`;
      }

      return `
        <div class="pp-list-item">
          <div class="d-flex justify-content-between align-items-center gap-2 mb-1">
            <span class="fw-semibold small text-truncate">${escapeHtml(item.company_name || item.title)}</span>
            <span class="pp-badge ${badgeClass} flex-shrink-0">${escapeHtml(badgeText)}</span>
          </div>
          <div class="small text-secondary-pp text-truncate">${escapeHtml(item.title)}</div>
        </div>
      `;
    })
    .join("");
}

function renderRecentNotifications(list) {
  const container = document.getElementById("recentNotificationsList");
  if (!list || !list.length) {
    container.innerHTML = `<div class="p-3"></div>`;
    renderEmptyState(container.firstElementChild, {
      icon: "bi-bell-slash",
      title: "All caught up",
      message: "Deadline alerts and application updates will show up here.",
    });
    return;
  }

  container.innerHTML = list
    .map((n) => `
      <div class="pp-list-item">
        <div class="d-flex justify-content-between align-items-start gap-2 mb-1">
          <div class="fw-semibold small">
            ${!n.is_read ? '<span class="badge bg-primary rounded-circle p-1 me-1" style="width:7px;height:7px;"> </span>' : ""}
            ${escapeHtml(n.title)}
          </div>
          <span class="small text-muted-pp flex-shrink-0">${formatDate(n.created_at)}</span>
        </div>
        <p class="small text-secondary-pp mb-0">${escapeHtml(n.message)}</p>
      </div>
    `)
    .join("");
}

async function loadDashboard() {
  const errorBox = document.getElementById("dashboardErrorBox");
  const contentBox = document.getElementById("dashboardContent");

  errorBox.classList.add("d-none");
  contentBox.classList.remove("d-none");
  showPageLoader("Loading student dashboard...");

  try {
    const user = await requireAuth("student");
    if (!user) return;
    initAppShell({ role: "student", activeKey: "dashboard", user });

    const [res, skillsRes, notifRes] = await Promise.all([
      api.get(API_ENDPOINTS.STUDENT.DASHBOARD),
      api.get(API_ENDPOINTS.STUDENT.SKILLS).catch(() => ({ data: [] })),
      api.get(API_ENDPOINTS.NOTIFICATIONS.LIST).catch(() => ({ data: [] })),
    ]);
    const data = res?.data || {};
    if (!data.skills_summary && !data.skills) {
      data.skills_summary = skillsRes?.data || [];
    }
    latestDashboardData = data;

    const opps = data.top_opportunities || data.recent_opportunities || [];
    const deadlines =
      data.upcoming_deadlines ||
      [...opps].sort(
        (a, b) => new Date(a.application_deadline) - new Date(b.application_deadline)
      );
    const notifications =
      data.recent_notifications ||
      notifRes?.data?.notifications ||
      (Array.isArray(notifRes?.data) ? notifRes.data : []);

    renderKpis(data);
    renderApplicationChart(data);
    renderSkillChart(data);
    renderRecentOpportunities(opps);
    renderUpcomingDeadlines(deadlines);
    renderRecentNotifications(notifications.slice(0, 5));
  } catch (err) {
    contentBox.classList.add("d-none");
    errorBox.classList.remove("d-none");
    renderErrorState(errorBox, {
      title: "Unable to load Student Dashboard",
      message: err.message || "Backend endpoint did not respond as expected.",
      onRetry: loadDashboard,
    });
  } finally {
    hidePageLoader();
  }
}

document.addEventListener("DOMContentLoaded", () => {
  bindRoutes();
  initAppShell({ role: "student", activeKey: "dashboard" });
  document.getElementById("refreshDashboardBtn")?.addEventListener("click", loadDashboard);

  // Re-render charts on theme switch so axis/grid colors stay readable
  document.querySelectorAll("[data-action='toggle-theme']").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (latestDashboardData) {
        window.setTimeout(() => {
          renderApplicationChart(latestDashboardData);
          renderSkillChart(latestDashboardData);
        }, 30);
      }
    });
  });

  loadDashboard();
});
