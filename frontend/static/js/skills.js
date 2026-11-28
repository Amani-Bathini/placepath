/**
 * PlacePath Explainable Skill-Gap Analysis & What-If Simulator Controller
 * Strictly consumes backend Skill-Engine results without client-side score invention.
 */

import { API_ENDPOINTS, APP_ROUTES } from "./config.js";
import { api, withSubmitLock } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  bindDataRoutes,
  escapeHtml,
  getChartThemeColors,
  hidePageLoader,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  setButtonLoading,
  showPageLoader,
  showToast,
} from "./ui.js";

let gapBarChart = null;
let gapDistChart = null;
let simChart = null;
let cachedOpportunities = [];
let cachedRoles = [];
let cachedSkillsCatalog = [];
let simulatedQueue = []; // [{ skill_id, skill_name, proficiency_level, is_verified }]

/* ==========================================================================
   Skill-Gap Analysis Page
   ========================================================================== */
function populateGapTargets() {
  const type = document.getElementById("gapTargetType")?.value || "opportunity";
  const select = document.getElementById("gapTargetSelect");
  if (!select) return;

  const items = type === "role" ? cachedRoles : cachedOpportunities;
  select.innerHTML = "";
  if (!items.length) {
    select.innerHTML = `<option value="">No ${type === "role" ? "roles" : "opportunities"} available</option>`;
    return;
  }

  items.forEach((item) => {
    const opt = document.createElement("option");
    opt.value = String(item.role_id || item.id);
    const title = item.role_title || item.title;
    opt.textContent =
      type === "role"
        ? `${title} (${item.category || "Role"})`
        : `${title} — ${item.company_name}`;
    select.appendChild(opt);
  });
}

function renderGapResults(data) {
  const resultsBox = document.getElementById("skillGapResults");
  resultsBox.classList.remove("d-none");

  const pct = Number(data.readiness_percentage ?? data.match_score ?? 0);
  const breakdown = data.skills_breakdown || data.breakdown || [];
  const acquiredCount = breakdown.filter((s) => s.classification === "Acquired").length;
  const partialCount = breakdown.filter((s) => s.classification === "Partially matched").length;
  const missingCount = breakdown.filter((s) => s.classification === "Missing").length;
  const verifiedCount = breakdown.filter((s) => s.is_verified).length;

  document.getElementById("gapOverallPct").textContent = `${pct.toFixed(1)}%`;
  document.getElementById("gapOverallBar").style.width = `${Math.min(100, Math.max(0, pct))}%`;
  document.getElementById("gapStatusBadge").textContent =
    data.readiness_status || data.status || (pct >= 75 ? "Ready" : "Developing");
  document.getElementById("gapTargetHeading").textContent =
    data.opportunity_title || data.role_title || "Selected Target";

  document.getElementById("gapCountAcquired").textContent = acquiredCount;
  document.getElementById("gapCountPartial").textContent = partialCount;
  document.getElementById("gapCountMissing").textContent = missingCount;
  document.getElementById("gapCountVerified").textContent = verifiedCount;

  const tbody = document.getElementById("gapBreakdownBody");
  if (!breakdown.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="text-center text-secondary-pp py-4">No required skills mapped to this target.</td></tr>`;
  } else {
    tbody.innerHTML = breakdown
      .map((row) => {
        const clsBadge =
          row.classification === "Acquired"
            ? "pp-badge-success"
            : row.classification === "Partially matched"
            ? "pp-badge-warning"
            : "pp-badge-danger";
        const verBadge = row.is_verified
          ? `<span class="pp-badge pp-badge-success"><i class="bi bi-patch-check-fill"></i> Verified (1.0x)</span>`
          : `<span class="pp-badge pp-badge-warning">Unverified (0.8x)</span>`;

        return `
          <tr>
            <td class="fw-semibold">${escapeHtml(row.skill_name)}</td>
            <td>${row.required_level}/5</td>
            <td>${row.student_level}/5</td>
            <td>${verBadge}</td>
            <td class="fw-semibold">${Number(row.credit ?? 0).toFixed(2)}</td>
            <td>${Number(row.weighted_contribution ?? 0).toFixed(2)} / ${Number(row.weight ?? 1).toFixed(1)}</td>
            <td>
              <div class="mb-1"><span class="pp-badge ${clsBadge}">${escapeHtml(row.classification)}</span></div>
              <div class="small text-secondary-pp">${escapeHtml(row.reason || "")}</div>
            </td>
          </tr>
        `;
      })
      .join("");
  }

  renderGapCharts(breakdown, acquiredCount, partialCount, missingCount);
}

function renderGapCharts(breakdown, acquiredCount, partialCount, missingCount) {
  const theme = getChartThemeColors();

  if (gapBarChart) gapBarChart.destroy();
  if (gapDistChart) gapDistChart.destroy();

  const barCtx = document.getElementById("gapComparisonChart")?.getContext("2d");
  if (barCtx && breakdown.length) {
    gapBarChart = new window.Chart(barCtx, {
      type: "bar",
      data: {
        labels: breakdown.map((b) => b.skill_name),
        datasets: [
          {
            label: "Required Level",
            data: breakdown.map((b) => b.required_level),
            backgroundColor: "rgba(59, 130, 246, 0.55)",
            borderRadius: 5,
          },
          {
            label: "Student Level",
            data: breakdown.map((b) => b.student_level),
            backgroundColor: "rgba(139, 92, 246, 0.9)",
            borderRadius: 5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: { min: 0, max: 5, ticks: { stepSize: 1, color: theme.textColor }, grid: { color: theme.gridColor } },
          x: { ticks: { color: theme.textColor }, grid: { display: false } },
        },
        plugins: { legend: { labels: { color: theme.textColor } } },
      },
    });
  }

  const distCtx = document.getElementById("gapDistributionChart")?.getContext("2d");
  if (distCtx) {
    gapDistChart = new window.Chart(distCtx, {
      type: "doughnut",
      data: {
        labels: ["Acquired", "Partially matched", "Missing"],
        datasets: [
          {
            data: [acquiredCount, partialCount, missingCount],
            backgroundColor: ["#10b981", "#f59e0b", "#ef4444"],
            borderColor: theme.surfaceColor,
            borderWidth: 3,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "65%",
        plugins: { legend: { position: "bottom", labels: { color: theme.textColor } } },
      },
    });
  }
}

async function runGapAnalysis() {
  const type = document.getElementById("gapTargetType")?.value || "opportunity";
  const targetId = document.getElementById("gapTargetSelect")?.value;
  const errorBox = document.getElementById("skillGapErrorBox");
  errorBox.classList.add("d-none");

  if (!targetId) {
    renderErrorState(errorBox, { title: "Select a target", message: "Choose an opportunity or job role first." });
    errorBox.classList.remove("d-none");
    return;
  }

  if (type === "opportunity") {
    const link = document.getElementById("openWhatIfLink");
    if (link) link.href = `${APP_ROUTES.STUDENT_WHAT_IF}?opportunity_id=${encodeURIComponent(targetId)}`;
  }

  showPageLoader("Calculating explainable skill-gap...");
  try {
    if (type === "role") {
      const matchedRole = cachedRoles.find(
        (r) => String(r.role_id || r.id) === String(targetId)
      );
      if (matchedRole && (matchedRole.breakdown || matchedRole.skills_breakdown)) {
        renderGapResults(matchedRole);
      } else {
        const res = await api.get(API_ENDPOINTS.ROLES.COMPARE);
        const rankings = res?.data?.role_rankings || [];
        const found = rankings.find((r) => String(r.role_id || r.id) === String(targetId)) || rankings[0];
        renderGapResults(found || {});
      }
    } else {
      const res = await api.get(API_ENDPOINTS.SKILLS.GAP_OPPORTUNITY(targetId));
      renderGapResults(res?.data || {});
    }
  } catch (err) {
    document.getElementById("skillGapResults").classList.add("d-none");
    errorBox.classList.remove("d-none");
    renderErrorState(errorBox, {
      title: "Unable to analyze skill gap",
      message: err.message,
      onRetry: runGapAnalysis,
    });
  } finally {
    hidePageLoader();
  }
}

/* ==========================================================================
   What-If Simulator Page
   ========================================================================== */
function renderSimQueue() {
  const container = document.getElementById("simQueueList");
  if (!container) return;

  if (!simulatedQueue.length) {
    renderEmptyState(container, {
      icon: "bi-sliders2",
      title: "No hypothetical skills queued",
      message: "Add skills above to simulate proficiency increases and quiz verifications.",
    });
    return;
  }

  container.innerHTML = simulatedQueue
    .map(
      (item, idx) => `
      <div class="p-3 rounded border mb-2" style="border-color: var(--pp-border-subtle) !important; background-color: var(--pp-bg-input);">
        <div class="d-flex justify-content-between align-items-center mb-2">
          <span class="fw-semibold small">${escapeHtml(item.skill_name)}</span>
          <button type="button" class="btn btn-sm text-danger p-0" data-remove-sim="${idx}" aria-label="Remove">
            <i class="bi bi-x-lg"></i>
          </button>
        </div>
        <div class="d-flex align-items-center gap-3">
          <input type="range" class="form-range flex-grow-1" min="1" max="5" step="1" value="${item.proficiency_level}" data-sim-range="${idx}" />
          <span class="pp-badge pp-badge-purple" data-sim-lvl-label="${idx}">Lv ${item.proficiency_level}/5</span>
        </div>
        <div class="form-check mt-2">
          <input class="form-check-input" type="checkbox" id="simVer_${idx}" data-sim-ver="${idx}" ${item.is_verified ? "checked" : ""} />
          <label class="form-check-label small text-secondary-pp" for="simVer_${idx}">Quiz Verified (1.0x)</label>
        </div>
      </div>`
    )
    .join("");

  container.querySelectorAll("[data-remove-sim]").forEach((btn) => {
    btn.addEventListener("click", () => {
      simulatedQueue.splice(Number(btn.dataset.removeSim), 1);
      renderSimQueue();
    });
  });

  container.querySelectorAll("[data-sim-range]").forEach((slider) => {
    slider.addEventListener("input", () => {
      const idx = Number(slider.dataset.simRange);
      simulatedQueue[idx].proficiency_level = Number(slider.value);
      const lbl = container.querySelector(`[data-sim-lvl-label="${idx}"]`);
      if (lbl) lbl.textContent = `Lv ${slider.value}/5`;
    });
  });

  container.querySelectorAll("[data-sim-ver]").forEach((chk) => {
    chk.addEventListener("change", () => {
      simulatedQueue[Number(chk.dataset.simVer)].is_verified = chk.checked;
    });
  });
}

function renderSimulationResults(data) {
  const before = Number(data.baseline_readiness ?? data.current_readiness ?? 0);
  const after = Number(data.simulated_readiness ?? before);
  const delta = Number(data.readiness_delta ?? after - before);

  document.getElementById("simBeforePct").textContent = `${before.toFixed(1)}%`;
  document.getElementById("simAfterPct").textContent = `${after.toFixed(1)}%`;
  document.getElementById("simDeltaPct").textContent = `${delta >= 0 ? "+" : ""}${delta.toFixed(1)}%`;

  const expBox = document.getElementById("simExplanationBox");
  if (data.explanation) {
    expBox.innerHTML = `<i class="bi bi-lightbulb-fill mt-1"></i><div>${escapeHtml(data.explanation)}</div>`;
    expBox.classList.remove("d-none");
  } else {
    expBox.classList.add("d-none");
  }

  const theme = getChartThemeColors();
  const ctx = document.getElementById("simComparisonChart")?.getContext("2d");
  if (ctx) {
    if (simChart) simChart.destroy();
    simChart = new window.Chart(ctx, {
      type: "bar",
      data: {
        labels: ["Current Readiness", "Simulated Readiness"],
        datasets: [
          {
            label: "Readiness %",
            data: [before, after],
            backgroundColor: ["rgba(148, 163, 184, 0.55)", "rgba(16, 185, 129, 0.85)"],
            borderRadius: 8,
            barThickness: 42,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          y: { min: 0, max: 100, ticks: { color: theme.textColor }, grid: { color: theme.gridColor } },
          x: { ticks: { color: theme.textColor }, grid: { display: false } },
        },
        plugins: { legend: { display: false } },
      },
    });
  }

  const unlockedEl = document.getElementById("simUnlockedList");
  const unlocked = data.newly_eligible_opportunities || [];
  if (!unlocked.length) {
    renderEmptyState(unlockedEl, {
      icon: "bi-unlock",
      title: "No new drives unlocked yet",
      message: "Try adding critical missing skills or enabling quiz verification to cross higher readiness thresholds.",
    });
  } else {
    unlockedEl.innerHTML = unlocked
      .map(
        (u) => `
        <div class="pp-list-item d-flex justify-content-between align-items-center">
          <div>
            <div class="fw-semibold small">${escapeHtml(u.title)}</div>
            <div class="small text-secondary-pp">${escapeHtml(u.company || u.company_name || "")}</div>
          </div>
          <a href="${APP_ROUTES.STUDENT_OPPORTUNITY_DETAIL}?id=${u.opportunity_id || u.id}" class="btn btn-pp-outline btn-sm">Inspect</a>
        </div>`
      )
      .join("");
  }
}

async function runWhatIfSimulation() {
  const oppId = Number(document.getElementById("simOpportunitySelect")?.value);
  const runBtn = document.getElementById("runSimulationBtn");
  if (!oppId) {
    showToast({ type: "warning", title: "Select Opportunity", message: "Choose a target opportunity first." });
    return;
  }

  setButtonLoading(runBtn, true, "Simulating...");
  try {
    const res = await api.post(API_ENDPOINTS.ROADMAP.SIMULATE, {
      opportunity_id: oppId,
      simulated_skills: simulatedQueue.map((s) => ({
        skill_id: s.skill_id,
        proficiency_level: s.proficiency_level,
        is_verified: s.is_verified,
      })),
    });
    renderSimulationResults(res?.data || {});
  } catch (err) {
    showToast({ type: "danger", title: "Simulation Failed", message: err.message });
  } finally {
    setButtonLoading(runBtn, false);
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  bindDataRoutes();
  const isWhatIf = Boolean(document.getElementById("simOpportunitySelect"));
  initAppShell({ role: "student", activeKey: isWhatIf ? "what-if" : "skill-gap" });

  showPageLoader("Loading Skill-Gap Engine...");
  try {
    const user = await requireAuth("student");
    if (!user) return;
    initAppShell({ role: "student", activeKey: isWhatIf ? "what-if" : "skill-gap", user });

    const params = new URLSearchParams(window.location.search);
    const paramOppId = params.get("opportunity_id");
    const paramRoleId = params.get("role_id");

    if (!isWhatIf) {
      const [oppRes, roleRes] = await Promise.all([
        api.get(API_ENDPOINTS.OPPORTUNITIES.LIST),
        api.get(API_ENDPOINTS.ROLES.LIST),
      ]);
      cachedOpportunities = oppRes?.data?.opportunities || oppRes?.data || [];
      cachedRoles = roleRes?.data?.role_rankings || roleRes?.data?.roles || roleRes?.data || [];

      const typeSelect = document.getElementById("gapTargetType");
      if (paramRoleId) typeSelect.value = "role";
      populateGapTargets();

      const targetSelect = document.getElementById("gapTargetSelect");
      if (paramOppId && typeSelect.value === "opportunity") targetSelect.value = paramOppId;
      if (paramRoleId && typeSelect.value === "role") targetSelect.value = paramRoleId;

      typeSelect.addEventListener("change", populateGapTargets);
      document.getElementById("analyzeGapBtn")?.addEventListener("click", runGapAnalysis);
      if (targetSelect.value) await runGapAnalysis();
    } else {
      const [oppRes, skillRes] = await Promise.all([
        api.get(API_ENDPOINTS.OPPORTUNITIES.LIST),
        api.get(API_ENDPOINTS.SKILLS.CATALOG),
      ]);
      cachedOpportunities = oppRes?.data?.opportunities || oppRes?.data || [];
      cachedSkillsCatalog = skillRes?.data?.skills || skillRes?.data || [];

      const oppSelect = document.getElementById("simOpportunitySelect");
      oppSelect.innerHTML = cachedOpportunities
        .map((o) => `<option value="${o.id}">${escapeHtml(o.title)} — ${escapeHtml(o.company_name)}</option>`)
        .join("");
      if (paramOppId) oppSelect.value = paramOppId;

      const addSelect = document.getElementById("simAddSkillSelect");
      addSelect.innerHTML = cachedSkillsCatalog
        .map((s) => `<option value="${s.id}">${escapeHtml(s.name)} (${escapeHtml(s.category)})</option>`)
        .join("");

      renderSimQueue();
      renderEmptyState(document.getElementById("simUnlockedList"), {
        icon: "bi-play-circle",
        title: "Ready to simulate",
        message: "Queue hypothetical skills and click Run Simulation.",
      });

      document.getElementById("simAddSkillBtn")?.addEventListener("click", () => {
        const skillId = Number(addSelect.value);
        const skillObj = cachedSkillsCatalog.find((s) => s.id === skillId);
        if (!skillObj) return;
        const level = Math.min(5, Math.max(1, Number(document.getElementById("simAddLevel").value) || 3));
        const verified = Boolean(document.getElementById("simAddVerified").checked);
        const existing = simulatedQueue.find((q) => q.skill_id === skillId);
        if (existing) {
          existing.proficiency_level = level;
          existing.is_verified = verified;
        } else {
          simulatedQueue.push({
            skill_id: skillId,
            skill_name: skillObj.name,
            proficiency_level: level,
            is_verified: verified,
          });
        }
        renderSimQueue();
      });

      document.getElementById("simResetBtn")?.addEventListener("click", () => {
        simulatedQueue = [];
        renderSimQueue();
      });

      const runBtn = document.getElementById("runSimulationBtn");
      runBtn?.addEventListener("click", withSubmitLock(runBtn, runWhatIfSimulation));
      if (oppSelect.value) await runWhatIfSimulation();
    }
  } catch (err) {
    const errEl = document.getElementById("skillGapErrorBox") || document.getElementById("whatIfErrorBox");
    if (errEl) {
      errEl.classList.remove("d-none");
      renderErrorState(errEl, { title: "Unable to load Skill-Gap Engine", message: err.message });
    }
  } finally {
    hidePageLoader();
  }
});
