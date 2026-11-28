/**
 * PlacePath Student Application Tracker Controller
 * Renders 6-stage application timelines and explainable application autopsies.
 */

import { API_ENDPOINTS, APP_CONSTANTS, APP_ROUTES } from "./config.js";
import { api } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  bindDataRoutes,
  escapeHtml,
  formatDate,
  getApplicationStatusBadge,
  hidePageLoader,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  showPageLoader,
  showToast,
} from "./ui.js";

let allApplications = [];

function renderTimeline(currentStatus) {
  const positiveStages = [
    "Applied",
    "Under Review",
    "Shortlisted",
    "Interview Scheduled",
    "Selected",
  ];
  const isRejected = currentStatus === "Rejected";
  const currentIdx = positiveStages.indexOf(currentStatus);

  const stages = isRejected ? [...positiveStages.slice(0, 2), "Rejected"] : positiveStages;

  return `
    <div class="pp-timeline mt-3">
      ${stages
        .map((stage, idx) => {
          let cls = "";
          let icon = "bi-circle";
          if (isRejected && stage === "Rejected") {
            cls = "rejected";
            icon = "bi-x-lg";
          } else if (!isRejected && idx < currentIdx) {
            cls = "done";
            icon = "bi-check-lg";
          } else if (!isRejected && idx === currentIdx) {
            cls = "current";
            icon = "bi-dot";
          } else if (isRejected) {
            cls = "done";
            icon = "bi-check-lg";
          }

          return `
            <div class="pp-timeline-step ${cls}">
              <div class="pp-timeline-dot"><i class="bi ${icon}"></i></div>
              <div class="small fw-medium" style="font-size: 0.75rem;">${escapeHtml(stage)}</div>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

function renderApplicationsList() {
  const listEl = document.getElementById("applicationsList");
  const filter = document.getElementById("appStatusFilter")?.value || "";
  const filtered = filter
    ? allApplications.filter((a) => a.current_status === filter)
    : allApplications;

  if (!filtered.length) {
    renderEmptyState(listEl, {
      icon: "bi-kanban",
      title: allApplications.length ? "No applications in this stage" : "No applications submitted yet",
      message: allApplications.length
        ? "Switch the status filter to see your other applications."
        : "Browse open placement and internship drives to submit your first application.",
    });
    return;
  }

  listEl.innerHTML = filtered
    .map((app) => {
      const score = Math.round(app.match_score_at_apply ?? 0);
      return `
        <div class="pp-card p-4">
          <div class="d-flex flex-wrap justify-content-between align-items-start gap-3">
            <div>
              <div class="d-flex align-items-center gap-2 mb-1">
                <h3 class="h6 fw-bold mb-0">${escapeHtml(app.opportunity_title)}</h3>
                ${getApplicationStatusBadge(app.current_status)}
              </div>
              <div class="small text-secondary-pp">
                <i class="bi bi-building me-1"></i>${escapeHtml(app.company_name)} · Applied ${formatDate(app.applied_at)}
              </div>
            </div>
            <div class="d-flex align-items-center gap-2">
              <div class="text-end me-2">
                <div class="small text-muted-pp">Readiness at Apply</div>
                <div class="fw-bold text-gradient">${score}%</div>
              </div>
              <button type="button" class="btn btn-pp-outline btn-sm" data-autopsy-id="${app.id}">
                <i class="bi bi-activity me-1"></i> Timeline &amp; Autopsy
              </button>
              <a href="${APP_ROUTES.STUDENT_OPPORTUNITY_DETAIL}?id=${app.opportunity_id}" class="btn btn-pp-primary btn-sm">
                View Drive
              </a>
            </div>
          </div>

          ${renderTimeline(app.current_status)}
        </div>
      `;
    })
    .join("");

  listEl.querySelectorAll("[data-autopsy-id]").forEach((btn) => {
    btn.addEventListener("click", () => openAutopsyModal(Number(btn.dataset.autopsyId)));
  });
}

async function openAutopsyModal(appId) {
  const modalEl = document.getElementById("autopsyModal");
  const titleEl = document.getElementById("autopsyModalTitle");
  const subEl = document.getElementById("autopsyModalSub");
  const bodyEl = document.getElementById("autopsyModalBody");

  bodyEl.innerHTML = `<div class="py-4 text-center"><div class="spinner-border text-primary"></div></div>`;
  window.bootstrap.Modal.getOrCreateInstance(modalEl).show();

  try {
    const res = await api.get(API_ENDPOINTS.APPLICATIONS.AUTOPSY(appId));
    const data = res?.data || {};
    const snapshot = data.full_snapshot || data.snapshot || {};
    const history = data.status_history || [];

    titleEl.textContent = data.opportunity_title || "Application Autopsy";
    subEl.textContent = `${data.company_name || ""} · Match at apply: ${Math.round(data.match_score_at_apply ?? 0)}%`;

    const missingSkills = snapshot.missing_skills || data.missing_critical_skills || [];
    const missingHtml = missingSkills.length
      ? missingSkills
          .map((s) =>
            typeof s === "string"
              ? `<li class="d-flex justify-content-between align-items-center py-2 border-bottom" style="border-color: var(--pp-border-subtle) !important;">
                   <span><strong>${escapeHtml(s)}</strong></span>
                   <span class="pp-badge pp-badge-danger">Critical</span>
                 </li>`
              : `<li class="d-flex justify-content-between align-items-center py-2 border-bottom" style="border-color: var(--pp-border-subtle) !important;">
                   <span><strong>${escapeHtml(s.skill_name)}</strong> (Target Lv ${s.required_level})</span>
                   <span class="pp-badge pp-badge-danger">${escapeHtml(s.importance || "Critical")}</span>
                 </li>`
          )
          .join("")
      : `<li class="text-success small">No critical missing skills recorded at application time.</li>`;

    const reasonsList = data.autopsy_reasons || snapshot.reasons || [];
    const reasonsHtml = reasonsList.length
      ? reasonsList.map((r) => `<li>${escapeHtml(r)}</li>`).join("")
      : `<li>Application is evaluated against verified skills and academic eligibility.</li>`;

    const historyHtml = history.length
      ? history
          .map(
            (h) => `
          <div class="d-flex justify-content-between align-items-start py-2 border-bottom small" style="border-color: var(--pp-border-subtle) !important;">
            <div>
              <div class="fw-semibold">${escapeHtml(h.status)}</div>
              ${h.remarks ? `<div class="text-secondary-pp">${escapeHtml(h.remarks)}</div>` : ""}
            </div>
            <span class="text-muted-pp">${formatDate(h.changed_at)}</span>
          </div>`
          )
          .join("")
      : `<div class="small text-secondary-pp">No status transitions logged yet.</div>`;

    bodyEl.innerHTML = `
      <div class="mb-4">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <h6 class="fw-semibold mb-0">Explainable Snapshot Breakdown</h6>
          ${snapshot.recommended_study_hours ? `<span class="pp-badge pp-badge-purple">Est. ${snapshot.recommended_study_hours}h to close gaps</span>` : ""}
        </div>
        <ul class="list-unstyled small mb-3">${missingHtml}</ul>
        <div class="p-3 rounded small" style="background-color: var(--pp-bg-input);">
          <div class="fw-semibold mb-1">Engine Notes</div>
          <ul class="mb-0 ps-3 text-secondary-pp">${reasonsHtml}</ul>
        </div>
      </div>

      <div>
        <h6 class="fw-semibold mb-2">Status Audit History</h6>
        ${historyHtml}
      </div>
    `;
  } catch (err) {
    showToast({ type: "danger", title: "Autopsy Error", message: err.message });
    renderErrorState(bodyEl, { title: "Failed to load autopsy", message: err.message });
  }
}

async function loadApplications() {
  const errorBox = document.getElementById("applicationsErrorBox");
  const listEl = document.getElementById("applicationsList");
  errorBox.classList.add("d-none");
  showPageLoader("Loading applications...");

  try {
    const user = await requireAuth("student");
    if (!user) return;
    initAppShell({ role: "student", activeKey: "applications", user });

    const res = await api.get(API_ENDPOINTS.APPLICATIONS.LIST);
    allApplications = res?.data?.applications || res?.data || [];
    renderApplicationsList();
  } catch (err) {
    listEl.innerHTML = "";
    errorBox.classList.remove("d-none");
    renderErrorState(errorBox, {
      title: "Unable to load applications",
      message: err.message,
      onRetry: loadApplications,
    });
  } finally {
    hidePageLoader();
  }
}

document.addEventListener("DOMContentLoaded", () => {
  bindDataRoutes();
  initAppShell({ role: "student", activeKey: "applications" });
  document.getElementById("appStatusFilter")?.addEventListener("change", renderApplicationsList);
  loadApplications();
});
