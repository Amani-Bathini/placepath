/**
 * PlacePath Role Comparison, Learning Roadmap & Study Plan Controller
 */

import { API_ENDPOINTS, APP_ROUTES } from "./config.js";
import { api, withSubmitLock } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  bindDataRoutes,
  clearFormErrors,
  escapeHtml,
  getChartThemeColors,
  hidePageLoader,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  setButtonLoading,
  setFieldError,
  showPageLoader,
  showToast,
} from "./ui.js";

let radarChartInstance = null;

/* ==========================================================================
   A. Role Comparison & Best-Fit
   ========================================================================== */
function renderRoleComparison(data) {
  const content = document.getElementById("rolesContent");
  content.classList.remove("d-none");

  const roles = data.role_rankings || data.ranked_roles || data.roles || [];
  const bestFit = data.best_fit_role || data.best_fit || roles[0] || null;
  const bestFitCard = document.getElementById("bestFitCard");

  if (!roles.length) {
    bestFitCard.innerHTML = "";
    renderEmptyState(bestFitCard, {
      icon: "bi-diagram-3",
      title: "No job roles available",
      message: "Job roles configured by the placement office will appear here.",
    });
    return;
  }

  bestFitCard.innerHTML = `
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-3">
      <div>
        <span class="pp-badge pp-badge-success mb-2"><i class="bi bi-stars"></i> Best-Fit Recommendation</span>
        <h3 class="h4 fw-bold mb-1">${escapeHtml(bestFit.role_title || bestFit.title)}</h3>
        <p class="small text-secondary-pp mb-0">
          ${escapeHtml(data.recommendation_reason || bestFit.recommendation_reason || bestFit.description || "Highest weighted skill match across your current verified profile.")}
        </p>
      </div>
      <div class="text-md-end">
        <div class="display-6 fw-bold text-gradient">${Math.round(bestFit.readiness_percentage ?? 0)}%</div>
        <div class="small text-muted-pp mb-2">${escapeHtml(bestFit.avg_base_salary || "Competitive")}</div>
        <a href="${APP_ROUTES.STUDENT_SKILL_GAP}?role_id=${bestFit.role_id || bestFit.id}" class="btn btn-pp-primary btn-sm">
          Inspect Role Gap
        </a>
      </div>
    </div>
  `;

  const rankedList = document.getElementById("rankedRolesList");
  rankedList.innerHTML = roles
    .map((r, idx) => {
      const pct = Math.round(r.readiness_percentage ?? 0);
      const blockers = (r.top_gaps || r.missing_skills || []).slice(0, 3);
      return `
        <div class="pp-list-item">
          <div class="d-flex justify-content-between align-items-start gap-2 mb-1">
            <div>
              <span class="pp-badge pp-badge-purple me-1">#${idx + 1}</span>
              <span class="fw-semibold">${escapeHtml(r.role_title || r.title)}</span>
            </div>
            <span class="fw-bold ${pct >= 75 ? "text-success" : pct >= 50 ? "text-warning" : "text-danger"}">${pct}%</span>
          </div>
          <div class="pp-progress my-2"><div class="pp-progress-bar" style="width: ${Math.min(100, Math.max(0, pct))}%;"></div></div>
          <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 small">
            <span class="text-muted-pp">${blockers.length ? `Top gaps: ${blockers.map(escapeHtml).join(", ")}` : "All key skills covered"}</span>
            <a href="${APP_ROUTES.STUDENT_SKILL_GAP}?role_id=${r.role_id || r.id}" class="fw-medium">Analyze Gap</a>
          </div>
        </div>
      `;
    })
    .join("");

  const theme = getChartThemeColors();
  const ctx = document.getElementById("roleRadarChart")?.getContext("2d");
  if (ctx) {
    if (radarChartInstance) radarChartInstance.destroy();
    const radar = data.radar_chart || data.radar || {};
    const labels = radar.labels || roles.map((r) => r.role_title || r.title);
    const values = radar.scores || radar.student_scores || roles.map((r) => Math.round(r.readiness_percentage ?? 0));
    const datasets = radar.datasets || [
      {
        label: "Your Readiness %",
        data: values,
        backgroundColor: "rgba(139, 92, 246, 0.25)",
        borderColor: "#8b5cf6",
        pointBackgroundColor: "#3b82f6",
        borderWidth: 2,
      },
    ];

    radarChartInstance = new window.Chart(ctx, {
      type: "radar",
      data: { labels, datasets },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          r: {
            min: 0,
            max: 100,
            angleLines: { color: theme.gridColor },
            grid: { color: theme.gridColor },
            pointLabels: { color: theme.textColor },
            ticks: { backdropColor: "transparent", color: theme.textColor },
          },
        },
        plugins: { legend: { labels: { color: theme.textColor } } },
      },
    });
  }
}

/* ==========================================================================
   B. Learning Roadmap
   ========================================================================== */
function renderRoadmapSteps(data) {
  const listEl = document.getElementById("roadmapStepsList");
  const steps = data.roadmap_steps || data.roadmap || data.steps || [];
  const totalHours = data.total_estimated_hours ?? steps.reduce((a, s) => a + (Number(s.estimated_hours) || 0), 0);
  document.getElementById("roadmapTotalHours").textContent = `${totalHours} hrs`;

  if (!steps.length) {
    renderEmptyState(listEl, {
      icon: "bi-check2-all",
      title: "No gaps remaining for this role!",
      message: "You already meet or exceed all required skills for the selected role.",
    });
    return;
  }

  listEl.innerHTML = steps
    .map((step, idx) => {
      const prereqs = step.prerequisites || [];
      const topics = step.recommended_topics || [];
      const resources = step.resources || [];
      const status = step.progress_status || "not_started";

      return `
        <div class="pp-card p-4">
          <div class="d-flex flex-wrap justify-content-between align-items-start gap-3 mb-3">
            <div>
              <div class="d-flex flex-wrap align-items-center gap-2 mb-1">
                <span class="pp-badge pp-badge-purple">Step ${idx + 1}</span>
                <h3 class="h6 fw-bold mb-0">${escapeHtml(step.skill_name)}</h3>
                ${step.importance ? `<span class="pp-badge ${step.importance === "Critical" ? "pp-badge-danger" : "pp-badge-warning"}">${escapeHtml(step.importance)}</span>` : ""}
              </div>
              <div class="small text-secondary-pp">
                Target Lv ${step.required_level ?? "—"}/5 · Current Lv ${step.student_level ?? 0}/5 · Est. ${step.estimated_hours ?? 0} hrs
              </div>
            </div>

            <select class="form-select pp-input form-select-sm w-auto" data-roadmap-status="${step.skill_id}">
              <option value="not_started" ${status === "not_started" ? "selected" : ""}>Not Started</option>
              <option value="in_progress" ${status === "in_progress" ? "selected" : ""}>In Progress</option>
              <option value="completed" ${status === "completed" ? "selected" : ""}>Completed</option>
            </select>
          </div>

          ${
            prereqs.length
              ? `<div class="mb-3 small">
                   <span class="text-muted-pp me-2">Prerequisites:</span>
                   ${prereqs.map((p) => `<span class="pp-badge pp-badge-blue me-1">${escapeHtml(typeof p === "string" ? p : p.name)}</span>`).join("")}
                 </div>`
              : ""
          }

          ${
            topics.length
              ? `<div class="mb-3 small">
                   <div class="text-muted-pp mb-1">Recommended Topics:</div>
                   <div class="d-flex flex-wrap gap-1">
                     ${topics.map((t) => `<span class="badge bg-secondary bg-opacity-25 text-body fw-normal">${escapeHtml(t)}</span>`).join("")}
                   </div>
                 </div>`
              : ""
          }

          <div>
            <div class="small text-muted-pp mb-2">Curated Learning Resources</div>
            ${
              resources.length
                ? `<div class="row g-2">
                     ${resources
                       .map(
                         (res) => `
                       <div class="col-md-6">
                         <a href="${escapeHtml(res.url)}" target="_blank" rel="noopener noreferrer" class="d-flex justify-content-between align-items-center p-2 rounded border text-body" style="border-color: var(--pp-border-subtle) !important;">
                           <div class="min-w-0 me-2">
                             <div class="small fw-semibold text-truncate">${escapeHtml(res.title)}</div>
                             <div class="text-muted-pp" style="font-size: 0.75rem;">${escapeHtml(res.resource_type)} · ${res.estimated_hours}h · ${escapeHtml(res.difficulty_level)}</div>
                           </div>
                           <i class="bi bi-box-arrow-up-right text-primary flex-shrink-0"></i>
                         </a>
                       </div>`
                       )
                       .join("")}
                   </div>`
                : `<div class="small text-secondary-pp">No resources linked yet.</div>`
            }
          </div>
        </div>
      `;
    })
    .join("");

  listEl.querySelectorAll("[data-roadmap-status]").forEach((sel) => {
    sel.addEventListener("change", async () => {
      const skillId = Number(sel.dataset.roadmapStatus);
      const status = sel.value;
      sel.disabled = true;
      try {
        await api.patch(API_ENDPOINTS.ROADMAP.PROGRESS(skillId), { status });
        showToast({ type: "success", title: "Progress Updated", message: "Roadmap milestone saved." });
      } catch (err) {
        showToast({ type: "danger", title: "Update Failed", message: err.message });
      } finally {
        sel.disabled = false;
      }
    });
  });
}

async function fetchRoadmap() {
  const roleId = document.getElementById("roadmapRoleSelect")?.value;
  const errorBox = document.getElementById("roadmapErrorBox");
  errorBox.classList.add("d-none");
  showPageLoader("Building prerequisite-ordered roadmap...");
  try {
    const res = await api.get(API_ENDPOINTS.ROADMAP.GET, roleId ? { role_id: roleId } : null);
    renderRoadmapSteps(res?.data || {});
  } catch (err) {
    document.getElementById("roadmapStepsList").innerHTML = "";
    errorBox.classList.remove("d-none");
    renderErrorState(errorBox, { title: "Unable to load roadmap", message: err.message, onRetry: fetchRoadmap });
  } finally {
    hidePageLoader();
  }
}

/* ==========================================================================
   E. Study Plan Generator
   ========================================================================== */
function renderStudyPlan(data) {
  const scheduleEl = document.getElementById("weeklyScheduleList");
  const deferredEl = document.getElementById("deferredTopicsList");

  const weeks = data.weekly_schedule || data.schedule || data.weeks || [];
  const deferred = data.deferred_skills || data.deferred_topics || [];

  if (!weeks.length) {
    renderEmptyState(scheduleEl, {
      icon: "bi-calendar2-week",
      title: "No study schedule generated yet",
      message: "Choose a target role, weeks, and weekly hours above, then click Generate Schedule.",
    });
  } else {
    scheduleEl.innerHTML = weeks
      .map(
        (wk) => `
        <div class="pp-card p-4">
          <div class="d-flex justify-content-between align-items-center mb-3">
            <h3 class="h6 fw-bold mb-0">Week ${wk.week ?? wk.week_number}</h3>
            <span class="pp-badge pp-badge-blue">${wk.allocated_hours ?? wk.total_hours ?? 0} hrs scheduled</span>
          </div>
          <div class="d-flex flex-column gap-2">
            ${(wk.topics || wk.tasks || wk.items || [])
              .map(
                (t) => `
                <label class="d-flex align-items-start gap-2 p-2 rounded border mb-0" style="border-color: var(--pp-border-subtle) !important; background-color: var(--pp-bg-input); cursor: pointer;">
                  ${
                    t.id
                      ? `<input type="checkbox" class="form-check-input mt-1" data-task-id="${t.id}" ${t.is_completed ? "checked" : ""} />`
                      : `<i class="bi bi-dot fs-5"></i>`
                  }
                  <div class="flex-grow-1 small">
                    <div class="fw-semibold">${escapeHtml(t.title || t.skill_name)}</div>
                    <div class="text-secondary-pp">${escapeHtml(t.skill_name || "")} · ${t.estimated_hours ?? 0}h</div>
                  </div>
                </label>`
              )
              .join("")}
          </div>
        </div>`
      )
      .join("");

    scheduleEl.querySelectorAll("[data-task-id]").forEach((chk) => {
      chk.addEventListener("change", async () => {
        try {
          await api.patch(API_ENDPOINTS.STUDY_PLAN.TASK_TOGGLE(chk.dataset.taskId), {
            is_completed: chk.checked,
          });
          showToast({ type: "success", title: "Study Task Updated", message: "Schedule progress saved." });
        } catch (err) {
          chk.checked = !chk.checked;
          showToast({ type: "danger", title: "Update Failed", message: err.message });
        }
      });
    });
  }

  if (!deferred.length) {
    renderEmptyState(deferredEl, {
      icon: "bi-check-circle",
      title: "Everything fits!",
      message: "All prioritized topics fit within your selected study hours.",
    });
  } else {
    deferredEl.innerHTML = deferred
      .map(
        (d) => `
        <div class="p-2 rounded border mb-2 small" style="border-color: var(--pp-border-subtle) !important;">
          <div class="fw-semibold">${escapeHtml(d.skill_name || d.title)}</div>
          <div class="text-muted-pp">${d.estimated_hours ?? 0} hrs needed · ${escapeHtml(d.reason || "Exceeds weekly capacity")}</div>
        </div>`
      )
      .join("");
  }
}

function initStudyPlanForm() {
  const form = document.getElementById("studyPlanForm");
  const btn = document.getElementById("generatePlanBtn");
  if (!form || !btn) return;

  const submitHandler = withSubmitLock(btn, async () => {
    clearFormErrors(form);
    const roleId = Number(form.role_id.value);
    const weeks = Number(form.weeks.value);
    const hours = Number(form.hours_per_week.value);

    let bad = false;
    if (!weeks || weeks < 1 || weeks > 24) {
      setFieldError(form, "weeks", "Weeks must be between 1 and 24.");
      bad = true;
    }
    if (!hours || hours < 2 || hours > 50) {
      setFieldError(form, "hours_per_week", "Hours/week must be between 2 and 50.");
      bad = true;
    }
    if (bad) return;

    setButtonLoading(btn, true, "Generating...");
    try {
      const res = await api.post(API_ENDPOINTS.STUDY_PLAN.GENERATE, {
        role_id: roleId || null,
        weeks,
        hours_per_week: hours,
      });
      renderStudyPlan(res?.data || {});
      showToast({ type: "success", title: "Study Plan Ready", message: "Weekly schedule generated." });
    } catch (err) {
      showToast({ type: "danger", title: "Generation Failed", message: err.message });
    } finally {
      setButtonLoading(btn, false);
    }
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    submitHandler();
  });
}

document.addEventListener("DOMContentLoaded", async () => {
  bindDataRoutes();
  const isRolesPage = Boolean(document.getElementById("roleRadarChart"));
  const isRoadmapPage = Boolean(document.getElementById("roadmapStepsList"));
  const isStudyPlanPage = Boolean(document.getElementById("studyPlanForm"));
  const activeKey = isRolesPage ? "roles" : isRoadmapPage ? "roadmap" : "study-plan";

  initAppShell({ role: "student", activeKey });
  showPageLoader("Loading...");

  try {
    const user = await requireAuth("student");
    if (!user) return;
    initAppShell({ role: "student", activeKey, user });

    if (isRolesPage) {
      const res = await api.get(API_ENDPOINTS.ROLES.COMPARE);
      renderRoleComparison(res?.data || {});
    } else if (isRoadmapPage) {
      const rolesRes = await api.get(API_ENDPOINTS.ROLES.LIST);
      const roles = rolesRes?.data?.role_rankings || rolesRes?.data?.roles || rolesRes?.data || [];
      const select = document.getElementById("roadmapRoleSelect");
      select.innerHTML = roles.map((r) => `<option value="${r.role_id || r.id}">${escapeHtml(r.role_title || r.title)}</option>`).join("");
      document.getElementById("loadRoadmapBtn")?.addEventListener("click", fetchRoadmap);
      await fetchRoadmap();
    } else if (isStudyPlanPage) {
      const [rolesRes, planRes] = await Promise.all([
        api.get(API_ENDPOINTS.ROLES.LIST),
        api.get(API_ENDPOINTS.STUDY_PLAN.GET).catch(() => ({ data: {} })),
      ]);
      const roles = rolesRes?.data?.role_rankings || rolesRes?.data?.roles || rolesRes?.data || [];
      document.getElementById("planTargetRole").innerHTML = roles
        .map((r) => `<option value="${r.role_id || r.id}">${escapeHtml(r.role_title || r.title)}</option>`)
        .join("");
      initStudyPlanForm();
      renderStudyPlan(planRes?.data || {});
    }
  } catch (err) {
    const errBox =
      document.getElementById("rolesErrorBox") ||
      document.getElementById("roadmapErrorBox") ||
      document.getElementById("studyPlanErrorBox");
    if (errBox) {
      errBox.classList.remove("d-none");
      renderErrorState(errBox, { title: "Unable to load module", message: err.message });
    }
  } finally {
    hidePageLoader();
  }
});
