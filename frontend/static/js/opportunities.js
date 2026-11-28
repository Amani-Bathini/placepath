/**
 * PlacePath Opportunities & Opportunity Details Controller
 * Handles drive filtering, eligibility indicators, detail inspection, and applying.
 */

import { API_ENDPOINTS, APP_ROUTES } from "./config.js";
import { api, withSubmitLock } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  bindDataRoutes,
  escapeHtml,
  formatDate,
  getDaysRemaining,
  hidePageLoader,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  setButtonLoading,
  showPageLoader,
  showToast,
} from "./ui.js";

function buildDetailUrl(id) {
  return `${APP_ROUTES.STUDENT_OPPORTUNITY_DETAIL}?id=${encodeURIComponent(id)}`;
}

function buildGapUrl(id) {
  return `${APP_ROUTES.STUDENT_SKILL_GAP}?opportunity_id=${encodeURIComponent(id)}`;
}

function buildWhatIfUrl(id) {
  return `${APP_ROUTES.STUDENT_WHAT_IF}?opportunity_id=${encodeURIComponent(id)}`;
}

function renderOpportunitiesGrid(list) {
  const grid = document.getElementById("opportunitiesGrid");
  if (!grid) return;

  if (!list || !list.length) {
    grid.innerHTML = `<div class="col-12"></div>`;
    renderEmptyState(grid.firstElementChild, {
      icon: "bi-briefcase",
      title: "No opportunities matched your filters",
      message: "Try adjusting search keywords, type, or status filters.",
    });
    return;
  }

  grid.innerHTML = list
    .map((opp) => {
      const readiness = Math.round(
        opp.student_match_score ?? opp.student_readiness ?? opp.readiness_percentage ?? 0
      );
      const days = getDaysRemaining(opp.application_deadline);
      const isClosed = opp.status !== "open" || (days !== null && days < 0);
      const typeClass = opp.type === "internship" ? "pp-badge-blue" : "pp-badge-purple";
      const branches = Array.isArray(opp.allowed_branches)
        ? opp.allowed_branches.join(", ")
        : opp.allowed_branches || "All";
      const eligible = opp.is_eligible !== false;
      const alreadyApplied = Boolean(opp.already_applied);

      return `
        <div class="col-md-6 col-xl-4">
          <div class="pp-card pp-card-hover p-4 h-100 d-flex flex-column">
            <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
              <span class="pp-badge ${typeClass} text-capitalize">${escapeHtml(opp.type || "placement")}</span>
              ${
                alreadyApplied
                  ? `<span class="pp-badge pp-badge-success"><i class="bi bi-check2-circle"></i> Applied</span>`
                  : isClosed
                  ? `<span class="pp-badge pp-badge-danger">Closed</span>`
                  : eligible
                  ? `<span class="pp-badge pp-badge-success">Eligible</span>`
                  : `<span class="pp-badge pp-badge-warning">Check Criteria</span>`
              }
            </div>

            <h3 class="h6 fw-bold mb-1">${escapeHtml(opp.title)}</h3>
            <div class="small text-secondary-pp mb-3">
              <i class="bi bi-building me-1"></i>${escapeHtml(opp.company_name)} · ${escapeHtml(opp.location || "Remote")}
            </div>

            <div class="row g-2 small mb-3 text-secondary-pp">
              <div class="col-6">
                <div class="text-muted-pp" style="font-size: 0.74rem;">Package / Stipend</div>
                <div class="fw-semibold text-body">${escapeHtml(opp.stipend_or_salary || "Competitive")}</div>
              </div>
              <div class="col-6">
                <div class="text-muted-pp" style="font-size: 0.74rem;">Min CGPA</div>
                <div class="fw-semibold text-body">${opp.min_cgpa ?? "0.0"} · ${escapeHtml(branches)}</div>
              </div>
            </div>

            <div class="mb-3">
              <div class="d-flex justify-content-between small mb-1">
                <span class="text-secondary-pp">Explainable Readiness</span>
                <span class="fw-bold ${readiness >= 75 ? "text-success" : readiness >= 50 ? "text-warning" : "text-danger"}">${readiness}%</span>
              </div>
              <div class="pp-progress">
                <div class="pp-progress-bar" style="width: ${Math.min(100, Math.max(0, readiness))}%;"></div>
              </div>
            </div>

            <div class="mt-auto pt-3 border-top d-flex flex-wrap justify-content-between align-items-center gap-2" style="border-color: var(--pp-border-subtle) !important;">
              <span class="small text-muted-pp">
                <i class="bi bi-clock me-1"></i>${days !== null && days >= 0 ? `${days}d left` : formatDate(opp.application_deadline)}
              </span>
              <div class="d-flex gap-2">
                <a href="${buildGapUrl(opp.id)}" class="btn btn-pp-outline btn-sm" title="Explainable Skill-Gap">
                  <i class="bi bi-bullseye"></i>
                </a>
                <a href="${buildDetailUrl(opp.id)}" class="btn btn-pp-primary btn-sm">
                  Details
                </a>
              </div>
            </div>
          </div>
        </div>
      `;
    })
    .join("");
}

async function fetchOpportunitiesList() {
  const errorBox = document.getElementById("opportunitiesErrorBox");
  const grid = document.getElementById("opportunitiesGrid");
  errorBox.classList.add("d-none");
  showPageLoader("Loading opportunities...");

  try {
    const params = {
      search: document.getElementById("oppSearch")?.value.trim(),
      type: document.getElementById("oppType")?.value,
      status: document.getElementById("oppStatus")?.value,
      min_cgpa: document.getElementById("oppMinCgpa")?.value,
    };
    const res = await api.get(API_ENDPOINTS.OPPORTUNITIES.LIST, params);
    const list = res?.data?.opportunities || res?.data || [];
    renderOpportunitiesGrid(list);
  } catch (err) {
    grid.innerHTML = "";
    errorBox.classList.remove("d-none");
    renderErrorState(errorBox, {
      title: "Unable to load opportunities",
      message: err.message,
      onRetry: fetchOpportunitiesList,
    });
  } finally {
    hidePageLoader();
  }
}

function renderOpportunityDetail(opp) {
  const container = document.getElementById("oppDetailContent");
  const matchObj = opp.student_match || {};
  const readiness = Math.round(
    matchObj.match_score ?? opp.student_match_score ?? opp.student_readiness ?? opp.readiness_percentage ?? 0
  );
  const eligibilityReasons = matchObj.eligibility_issues || opp.eligibility_reasons || [];
  const branches = Array.isArray(opp.allowed_branches)
    ? opp.allowed_branches.join(", ")
    : opp.allowed_branches || "All";
  const gradYears = Array.isArray(opp.graduation_years)
    ? opp.graduation_years.join(", ")
    : opp.graduation_years || "All";
  const requiredSkills = opp.required_skills || [];
  const alreadyApplied = Boolean(opp.already_applied);
  const isClosed = opp.status !== "open";

  container.innerHTML = `
    <div class="row g-4">
      <div class="col-lg-8">
        <div class="pp-card p-4 mb-4">
          <div class="d-flex flex-wrap justify-content-between align-items-start gap-2 mb-3">
            <div>
              <span class="pp-badge ${opp.type === "internship" ? "pp-badge-blue" : "pp-badge-purple"} text-capitalize mb-2">${escapeHtml(opp.type || "placement")}</span>
              <h2 class="h4 fw-bold mb-1">${escapeHtml(opp.title)}</h2>
              <div class="text-secondary-pp">${escapeHtml(opp.company_name)} · ${escapeHtml(opp.location || "Remote")}</div>
            </div>
            <span class="pp-badge ${isClosed ? "pp-badge-danger" : "pp-badge-success"} text-uppercase">${escapeHtml(opp.status || "open")}</span>
          </div>

          <div class="row g-3 p-3 rounded mb-4" style="background-color: var(--pp-bg-input);">
            <div class="col-6 col-md-3">
              <div class="small text-muted-pp">Compensation</div>
              <div class="fw-semibold">${escapeHtml(opp.stipend_or_salary || "Competitive")}</div>
            </div>
            <div class="col-6 col-md-3">
              <div class="small text-muted-pp">Min CGPA</div>
              <div class="fw-semibold">${opp.min_cgpa ?? 0}</div>
            </div>
            <div class="col-6 col-md-3">
              <div class="small text-muted-pp">Branches</div>
              <div class="fw-semibold">${escapeHtml(branches)}</div>
            </div>
            <div class="col-6 col-md-3">
              <div class="small text-muted-pp">Deadline</div>
              <div class="fw-semibold">${formatDate(opp.application_deadline)}</div>
            </div>
          </div>

          <h3 class="h6 fw-semibold mb-2">Role Overview &amp; Expectations</h3>
          <p class="text-secondary-pp mb-4" style="white-space: pre-line;">${escapeHtml(opp.description || "No description provided.")}</p>

          <div class="small text-muted-pp">Eligible Graduation Years: <strong>${escapeHtml(gradYears)}</strong></div>
        </div>

        <div class="pp-card">
          <div class="pp-card-header">
            <div>
              <h3 class="h6 fw-semibold mb-0">Required Skills &amp; Weights</h3>
              <div class="small text-muted-pp">Used directly by the Explainable Skill-Gap Engine</div>
            </div>
          </div>
          <div class="table-responsive">
            <table class="pp-table">
              <thead>
                <tr>
                  <th>Skill</th>
                  <th>Target Level</th>
                  <th>Importance</th>
                  <th>Weight</th>
                </tr>
              </thead>
              <tbody>
                ${
                  requiredSkills.length
                    ? requiredSkills
                        .map(
                          (s) => `
                      <tr>
                        <td class="fw-semibold">${escapeHtml(s.skill_name)}</td>
                        <td>${s.required_level}/5</td>
                        <td><span class="pp-badge ${s.importance === "Critical" ? "pp-badge-danger" : s.importance === "Important" ? "pp-badge-warning" : "pp-badge-blue"}">${escapeHtml(s.importance || "Important")}</span></td>
                        <td>${s.weight}</td>
                      </tr>`
                        )
                        .join("")
                    : `<tr><td colspan="4" class="text-center text-secondary-pp py-4">No skill weights attached to this drive.</td></tr>`
                }
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div class="col-lg-4">
        <div class="pp-card p-4 mb-4">
          <div class="small text-muted-pp text-uppercase fw-semibold mb-1">Your Current Readiness</div>
          <div class="display-5 fw-bold text-gradient mb-2">${readiness}%</div>
          <div class="pp-progress mb-3">
            <div class="pp-progress-bar" style="width: ${Math.min(100, Math.max(0, readiness))}%;"></div>
          </div>

          ${
            eligibilityReasons && eligibilityReasons.length
              ? `<div class="pp-alert pp-alert-danger mb-3 small">
                   <i class="bi bi-exclamation-triangle-fill mt-1"></i>
                   <div>${eligibilityReasons.map((r) => escapeHtml(r)).join("<br>")}</div>
                 </div>`
              : ""
          }

          <div class="d-grid gap-2">
            <button id="applyOpportunityBtn" type="button" class="btn btn-pp-primary" ${alreadyApplied || isClosed ? "disabled" : ""}>
              ${
                alreadyApplied
                  ? '<i class="bi bi-check2-circle me-1"></i> Already Applied'
                  : isClosed
                  ? "Drive Closed"
                  : '<i class="bi bi-send-check me-1"></i> Submit Application'
              }
            </button>
            <a href="${buildGapUrl(opp.id)}" class="btn btn-pp-outline">
              <i class="bi bi-bullseye me-1"></i> View Explainable Skill-Gap
            </a>
            <a href="${buildWhatIfUrl(opp.id)}" class="btn btn-pp-outline">
              <i class="bi bi-sliders2-vertical me-1"></i> Run What-If Simulator
            </a>
          </div>
        </div>
      </div>
    </div>
  `;

  const applyBtn = document.getElementById("applyOpportunityBtn");
  if (applyBtn && !applyBtn.disabled) {
    applyBtn.addEventListener(
      "click",
      withSubmitLock(applyBtn, async () => {
        setButtonLoading(applyBtn, true, "Submitting...");
        try {
          await api.post(API_ENDPOINTS.OPPORTUNITIES.APPLY(opp.id), {});
          showToast({
            type: "success",
            title: "Application Submitted",
            message: "Your readiness snapshot was captured and application is now tracked.",
          });
          await loadOpportunityDetail(opp.id);
        } catch (err) {
          showToast({ type: "danger", title: "Cannot Apply", message: err.message });
          setButtonLoading(applyBtn, false);
        }
      })
    );
  }
}

async function loadOpportunityDetail(oppId) {
  const errorBox = document.getElementById("oppDetailErrorBox");
  const content = document.getElementById("oppDetailContent");
  errorBox.classList.add("d-none");
  showPageLoader("Loading opportunity details...");

  try {
    const res = await api.get(API_ENDPOINTS.OPPORTUNITIES.DETAIL(oppId));
    const opp = res?.data?.opportunity || res?.data;
    if (!opp) throw new Error("Opportunity record not found.");
    renderOpportunityDetail(opp);
  } catch (err) {
    content.innerHTML = "";
    errorBox.classList.remove("d-none");
    renderErrorState(errorBox, {
      title: "Unable to load opportunity",
      message: err.message,
      onRetry: () => loadOpportunityDetail(oppId),
    });
  } finally {
    hidePageLoader();
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  bindDataRoutes();
  initAppShell({ role: "student", activeKey: "opportunities" });

  try {
    const user = await requireAuth("student");
    if (!user) return;
    initAppShell({ role: "student", activeKey: "opportunities", user });

    if (document.getElementById("opportunitiesGrid")) {
      document.getElementById("opportunityFilterForm")?.addEventListener("submit", (e) => {
        e.preventDefault();
        fetchOpportunitiesList();
      });
      document.getElementById("resetOppFiltersBtn")?.addEventListener("click", () => {
        document.getElementById("opportunityFilterForm").reset();
        fetchOpportunitiesList();
      });
      await fetchOpportunitiesList();
    } else if (document.getElementById("oppDetailContent")) {
      const id = new URLSearchParams(window.location.search).get("id");
      if (!id) {
        renderErrorState(document.getElementById("oppDetailErrorBox"), {
          title: "No opportunity selected",
          message: "Select an opportunity from the Opportunities directory.",
        });
        document.getElementById("oppDetailErrorBox").classList.remove("d-none");
        return;
      }
      await loadOpportunityDetail(id);
    }
  } catch (err) {
    const target =
      document.getElementById("opportunitiesErrorBox") ||
      document.getElementById("oppDetailErrorBox");
    if (target) {
      target.classList.remove("d-none");
      renderErrorState(target, { title: "Session or API Error", message: err.message });
    }
  }
});
