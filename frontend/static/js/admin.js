/**
 * PlacePath Admin / Placement Officer Controller
 * Powers Dashboard, CRUD (Opportunities, Roles, Skills, Resources, Quizzes),
 * Student Management, Applicant Ranking, Cohort Heatmap, and Placement Analytics.
 */

import { API_ENDPOINTS, APP_CONSTANTS } from "./config.js";
import { api, withSubmitLock } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  bindDataRoutes,
  escapeHtml,
  formatDate,
  getApplicationStatusBadge,
  getChartThemeColors,
  hidePageLoader,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  setButtonLoading,
  showPageLoader,
  showToast,
} from "./ui.js";

let chartInstances = [];

function resetCharts() {
  chartInstances.forEach((c) => c?.destroy());
  chartInstances = [];
}

function confirmAction(title, message) {
  return new Promise((resolve) => {
    let modalEl = document.getElementById("ppAdminConfirmModal");
    if (!modalEl) {
      modalEl = document.createElement("div");
      modalEl.id = "ppAdminConfirmModal";
      modalEl.className = "modal fade";
      modalEl.tabIndex = -1;
      modalEl.innerHTML = `
        <div class="modal-dialog modal-dialog-centered modal-sm">
          <div class="modal-content" style="background-color: var(--pp-bg-elevated); border: 1px solid var(--pp-border-strong);">
            <div class="modal-body p-4 text-center">
              <div class="pp-state-icon text-danger mb-3"><i class="bi bi-exclamation-triangle"></i></div>
              <h5 id="ppConfirmTitle" class="h6 fw-bold mb-1"></h5>
              <p id="ppConfirmMsg" class="small text-secondary-pp mb-3"></p>
              <div class="d-flex justify-content-center gap-2">
                <button type="button" class="btn btn-pp-outline btn-sm" id="ppConfirmCancel">Cancel</button>
                <button type="button" class="btn btn-danger btn-sm" id="ppConfirmOk">Confirm</button>
              </div>
            </div>
          </div>
        </div>
      `;
      document.body.appendChild(modalEl);
    }

    document.getElementById("ppConfirmTitle").textContent = title;
    document.getElementById("ppConfirmMsg").textContent = message;

    const modal = window.bootstrap.Modal.getOrCreateInstance(modalEl);
    const okBtn = document.getElementById("ppConfirmOk");
    const cancelBtn = document.getElementById("ppConfirmCancel");

    const cleanup = (result) => {
      okBtn.onclick = null;
      cancelBtn.onclick = null;
      modal.hide();
      resolve(result);
    };

    okBtn.onclick = () => cleanup(true);
    cancelBtn.onclick = () => cleanup(false);
    modalEl.addEventListener("hidden.bs.modal", () => resolve(false), { once: true });
    modal.show();
  });
}

/* ==========================================================================
   1. Admin Dashboard
   ========================================================================== */
async function initAdminDashboard() {
  const res = await api.get(API_ENDPOINTS.ADMIN.METRICS);
  const data = res?.data || {};
  resetCharts();
  const theme = getChartThemeColors();

  document.getElementById("admKpiStudents").textContent = data.total_students ?? 0;
  document.getElementById("admKpiOpportunities").textContent = data.total_opportunities ?? 0;
  document.getElementById("admKpiApplications").textContent = data.total_applications ?? 0;
  document.getElementById("admKpiPlacementRate").textContent = `${Math.round(data.placement_rate_pct ?? 0)}%`;

  const statusDist = data.status_distribution || {};
  const statusCtx = document.getElementById("admStatusChart")?.getContext("2d");
  if (statusCtx && Object.keys(statusDist).length) {
    chartInstances.push(
      new window.Chart(statusCtx, {
        type: "doughnut",
        data: {
          labels: Object.keys(statusDist),
          datasets: [
            {
              data: Object.values(statusDist),
              backgroundColor: ["#3b82f6", "#8b5cf6", "#10b981", "#f59e0b", "#22c55e", "#ef4444"],
              borderColor: theme.surfaceColor,
              borderWidth: 3,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "64%",
          plugins: { legend: { position: "bottom", labels: { color: theme.textColor } } },
        },
      })
    );
  }

  const demand = data.top_demanded_skills || data.skill_demand || [];
  const demandCtx = document.getElementById("admSkillDemandChart")?.getContext("2d");
  if (demandCtx && demand.length) {
    chartInstances.push(
      new window.Chart(demandCtx, {
        type: "bar",
        data: {
          labels: demand.map((s) => s.skill_name || s.name),
          datasets: [
            {
              label: "Drives Requiring Skill",
              data: demand.map((s) => s.required_in_drives ?? s.demand_count ?? s.count ?? 0),
              backgroundColor: "rgba(139, 92, 246, 0.85)",
              borderRadius: 6,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { beginAtZero: true, ticks: { color: theme.textColor }, grid: { color: theme.gridColor } },
            x: { ticks: { color: theme.textColor }, grid: { display: false } },
          },
          plugins: { legend: { display: false } },
        },
      })
    );
  }

  const companiesEl = document.getElementById("admTopCompaniesList");
  const companies = data.top_hiring_companies || [];
  if (!companies.length) {
    renderEmptyState(companiesEl, {
      icon: "bi-building",
      title: "No hiring company activity yet",
      message: "Top hiring companies appear once drives and applications accumulate.",
    });
  } else {
    companiesEl.innerHTML = companies
      .map(
        (c) => `
        <div class="pp-list-item d-flex justify-content-between align-items-center">
          <div>
            <div class="fw-semibold small">${escapeHtml(c.company || c.company_name)}</div>
            <div class="small text-muted-pp">${c.applications_count ?? 0} applicants</div>
          </div>
          <span class="pp-badge pp-badge-blue">${c.applications_count ?? 0} apps</span>
        </div>`
      )
      .join("");
  }
}

/* ==========================================================================
   2. Manage Opportunities CRUD
   ========================================================================== */
async function initAdminOpportunities() {
  const tbody = document.getElementById("adminOpportunitiesBody");
  const modalEl = document.getElementById("oppCrudModal");
  const form = document.getElementById("oppCrudForm");
  const saveBtn = document.getElementById("saveOppBtn");
  let list = [];

  const load = async () => {
    const [oppRes, rolesRes] = await Promise.all([
      api.get(API_ENDPOINTS.ADMIN.OPPORTUNITIES),
      api.get(API_ENDPOINTS.ADMIN.ROLES).catch(() => ({ data: [] })),
    ]);
    list = oppRes?.data?.opportunities || oppRes?.data || [];
    const roles = rolesRes?.data?.roles || rolesRes?.data || [];
    const roleSelect = document.getElementById("oppJobRoleSelect");
    roleSelect.innerHTML = `<option value="">None / Custom</option>`;
    roles.forEach((r) => {
      roleSelect.innerHTML += `<option value="${r.id}">${escapeHtml(r.title)}</option>`;
    });

    if (!list.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center text-secondary-pp py-4">No opportunities created yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = list
      .map(
        (o) => `
        <tr>
          <td>
            <div class="fw-semibold">${escapeHtml(o.title)}</div>
            <div class="small text-muted-pp">${escapeHtml(o.company_name)} · ${escapeHtml(o.location)}</div>
          </td>
          <td class="text-capitalize">${escapeHtml(o.type)}</td>
          <td>${o.min_cgpa}</td>
          <td>${formatDate(o.application_deadline)}</td>
          <td><span class="pp-badge ${o.status === "open" ? "pp-badge-success" : "pp-badge-danger"}">${escapeHtml(o.status)}</span></td>
          <td class="text-end">
            <button class="btn btn-pp-outline btn-sm me-1" data-edit-opp="${o.id}">Edit</button>
            <button class="btn btn-pp-icon btn-sm text-danger" data-del-opp="${o.id}"><i class="bi bi-trash3"></i></button>
          </td>
        </tr>`
      )
      .join("");

    tbody.querySelectorAll("[data-edit-opp]").forEach((b) => {
      b.addEventListener("click", () => {
        const opp = list.find((x) => x.id === Number(b.dataset.editOpp));
        if (!opp) return;
        document.getElementById("oppModalTitle").textContent = "Edit Opportunity";
        form.id.value = opp.id;
        form.title.value = opp.title || "";
        form.company_name.value = opp.company_name || "";
        form.type.value = opp.type || "placement";
        form.location.value = opp.location || "";
        form.stipend_or_salary.value = opp.stipend_or_salary || "";
        form.min_cgpa.value = opp.min_cgpa ?? 7.0;
        form.allowed_branches.value = Array.isArray(opp.allowed_branches)
          ? opp.allowed_branches.join(",")
          : opp.allowed_branches || "";
        form.graduation_years.value = Array.isArray(opp.graduation_years)
          ? opp.graduation_years.join(",")
          : opp.graduation_years || "";
        form.application_deadline.value = (opp.application_deadline || "").slice(0, 10);
        form.status.value = opp.status || "open";
        form.job_role_id.value = opp.job_role_id || "";
        form.description.value = opp.description || "";
        window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
      });
    });

    tbody.querySelectorAll("[data-del-opp]").forEach((b) => {
      b.addEventListener("click", async () => {
        const ok = await confirmAction("Delete Opportunity?", "This removes the drive and its skill mappings.");
        if (!ok) return;
        try {
          await api.delete(API_ENDPOINTS.ADMIN.OPPORTUNITY_DETAIL(b.dataset.delOpp));
          showToast({ type: "success", title: "Deleted", message: "Opportunity removed." });
          await load();
        } catch (err) {
          showToast({ type: "danger", title: "Delete Failed", message: err.message });
        }
      });
    });
  };

  document.getElementById("newOpportunityBtn").addEventListener("click", () => {
    form.reset();
    form.id.value = "";
    document.getElementById("oppModalTitle").textContent = "Post Opportunity";
    window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
  });

  form.addEventListener(
    "submit",
    withSubmitLock(saveBtn, async (e) => {
      e.preventDefault();
      const id = form.id.value;
      const payload = {
        title: form.title.value.trim(),
        company_name: form.company_name.value.trim(),
        type: form.type.value,
        location: form.location.value.trim(),
        stipend_or_salary: form.stipend_or_salary.value.trim(),
        min_cgpa: Number(form.min_cgpa.value),
        allowed_branches: form.allowed_branches.value.trim(),
        graduation_years: form.graduation_years.value.trim(),
        application_deadline: form.application_deadline.value,
        status: form.status.value,
        job_role_id: form.job_role_id.value ? Number(form.job_role_id.value) : null,
        description: form.description.value.trim(),
      };
      setButtonLoading(saveBtn, true, "Saving...");
      try {
        if (id) await api.put(API_ENDPOINTS.ADMIN.OPPORTUNITY_DETAIL(id), payload);
        else await api.post(API_ENDPOINTS.ADMIN.OPPORTUNITIES, payload);
        window.bootstrap.Modal.getInstance(modalEl)?.hide();
        showToast({ type: "success", title: "Saved", message: "Opportunity saved successfully." });
        await load();
      } catch (err) {
        showToast({ type: "danger", title: "Save Failed", message: err.message });
      } finally {
        setButtonLoading(saveBtn, false);
      }
    })
  );

  await load();
}

/* ==========================================================================
   3. Manage Job Roles CRUD
   ========================================================================== */
async function initAdminRoles() {
  const tbody = document.getElementById("adminRolesBody");
  const modalEl = document.getElementById("roleCrudModal");
  const form = document.getElementById("roleCrudForm");
  const saveBtn = document.getElementById("saveRoleBtn");
  let list = [];

  const load = async () => {
    const res = await api.get(API_ENDPOINTS.ADMIN.ROLES);
    list = res?.data?.roles || res?.data || [];
    if (!list.length) {
      tbody.innerHTML = `<tr><td colspan="5" class="text-center text-secondary-pp py-4">No job roles defined.</td></tr>`;
      return;
    }
    tbody.innerHTML = list
      .map(
        (r) => `
        <tr>
          <td class="fw-semibold">${escapeHtml(r.title)}</td>
          <td><span class="pp-badge pp-badge-blue">${escapeHtml(r.category)}</span></td>
          <td>${escapeHtml(r.avg_base_salary || "—")}</td>
          <td>${r.required_skills?.length ?? r.skill_count ?? 0} skills</td>
          <td class="text-end">
            <button class="btn btn-pp-outline btn-sm me-1" data-edit-role="${r.id}">Edit</button>
            <button class="btn btn-pp-icon btn-sm text-danger" data-del-role="${r.id}"><i class="bi bi-trash3"></i></button>
          </td>
        </tr>`
      )
      .join("");

    tbody.querySelectorAll("[data-edit-role]").forEach((b) => {
      b.addEventListener("click", () => {
        const role = list.find((x) => x.id === Number(b.dataset.editRole));
        if (!role) return;
        document.getElementById("roleModalTitle").textContent = "Edit Job Role";
        form.id.value = role.id;
        form.title.value = role.title || "";
        form.category.value = role.category || "";
        form.avg_base_salary.value = role.avg_base_salary || "";
        form.description.value = role.description || "";
        window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
      });
    });

    tbody.querySelectorAll("[data-del-role]").forEach((b) => {
      b.addEventListener("click", async () => {
        if (!(await confirmAction("Delete Job Role?", "Remove this job role blueprint?"))) return;
        try {
          await api.delete(API_ENDPOINTS.ADMIN.ROLE_DETAIL(b.dataset.delRole));
          showToast({ type: "success", title: "Deleted", message: "Job role deleted." });
          await load();
        } catch (err) {
          showToast({ type: "danger", title: "Delete Failed", message: err.message });
        }
      });
    });
  };

  document.getElementById("newRoleBtn").addEventListener("click", () => {
    form.reset();
    form.id.value = "";
    document.getElementById("roleModalTitle").textContent = "Create Job Role";
    window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
  });

  form.addEventListener(
    "submit",
    withSubmitLock(saveBtn, async (e) => {
      e.preventDefault();
      const id = form.id.value;
      const payload = {
        title: form.title.value.trim(),
        category: form.category.value.trim(),
        avg_base_salary: form.avg_base_salary.value.trim(),
        description: form.description.value.trim(),
      };
      setButtonLoading(saveBtn, true, "Saving...");
      try {
        if (id) await api.put(API_ENDPOINTS.ADMIN.ROLE_DETAIL(id), payload);
        else await api.post(API_ENDPOINTS.ADMIN.ROLES, payload);
        window.bootstrap.Modal.getInstance(modalEl)?.hide();
        showToast({ type: "success", title: "Saved", message: "Job role saved." });
        await load();
      } catch (err) {
        showToast({ type: "danger", title: "Save Failed", message: err.message });
      } finally {
        setButtonLoading(saveBtn, false);
      }
    })
  );

  await load();
}

/* ==========================================================================
   4. Manage Skills & Prerequisites
   ========================================================================== */
async function initAdminSkills() {
  const tbody = document.getElementById("adminSkillsBody");
  const prereqList = document.getElementById("adminPrereqList");
  const modalEl = document.getElementById("skillCrudModal");
  const form = document.getElementById("skillCrudForm");
  const prereqForm = document.getElementById("prereqForm");
  const saveBtn = document.getElementById("saveSkillBtn");
  let skills = [];

  const load = async () => {
    const skillsRes = await api.get(API_ENDPOINTS.ADMIN.SKILLS);
    skills = skillsRes?.data?.skills || skillsRes?.data || [];
    const selectedTarget =
      Number(document.getElementById("prereqTargetSelect").value) || skills[0]?.id;
    const prereqRes = selectedTarget
      ? await api.get(API_ENDPOINTS.ADMIN.PREREQUISITES(selectedTarget)).catch(() => ({ data: [] }))
      : { data: [] };
    const prereqs = prereqRes?.data?.prerequisites || prereqRes?.data || [];

    const optionsHtml = skills.map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`).join("");
    document.getElementById("prereqTargetSelect").innerHTML = optionsHtml;
    if (selectedTarget) document.getElementById("prereqTargetSelect").value = String(selectedTarget);
    document.getElementById("prereqParentSelect").innerHTML = optionsHtml;

    tbody.innerHTML = skills.length
      ? skills
          .map(
            (s) => `
          <tr>
            <td class="fw-semibold">${escapeHtml(s.name)}</td>
            <td><span class="pp-badge pp-badge-purple">${escapeHtml(s.category)}</span></td>
            <td class="text-end">
              <button class="btn btn-pp-outline btn-sm me-1" data-edit-skill="${s.id}">Edit</button>
              <button class="btn btn-pp-icon btn-sm text-danger" data-del-skill="${s.id}"><i class="bi bi-trash3"></i></button>
            </td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="3" class="text-center text-secondary-pp py-4">No skills found.</td></tr>`;

    if (!prereqs.length) {
      renderEmptyState(prereqList, { icon: "bi-diagram-2", title: "No prerequisites", message: "Link skills above." });
    } else {
      prereqList.innerHTML = prereqs
        .map(
          (p) => `
          <div class="pp-list-item d-flex justify-content-between align-items-center small">
            <span><strong>${escapeHtml(p.prerequisite_skill_name)}</strong> &rarr; ${escapeHtml(p.skill_name)}</span>
            <button class="btn btn-sm text-danger p-0" data-del-prereq="${p.id}"><i class="bi bi-x-lg"></i></button>
          </div>`
        )
        .join("");

      prereqList.querySelectorAll("[data-del-prereq]").forEach((b) => {
        b.addEventListener("click", async () => {
          try {
            const targetId = Number(document.getElementById("prereqTargetSelect").value);
            await api.delete(API_ENDPOINTS.ADMIN.PREREQUISITE_DETAIL(targetId, b.dataset.delPrereq));
            await load();
          } catch (err) {
            showToast({ type: "danger", title: "Error", message: err.message });
          }
        });
      });
    }

    tbody.querySelectorAll("[data-edit-skill]").forEach((b) => {
      b.addEventListener("click", () => {
        const s = skills.find((x) => x.id === Number(b.dataset.editSkill));
        if (!s) return;
        document.getElementById("skillModalTitle").textContent = "Edit Skill";
        form.id.value = s.id;
        form.name.value = s.name;
        form.category.value = s.category;
        form.description.value = s.description || "";
        window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
      });
    });

    tbody.querySelectorAll("[data-del-skill]").forEach((b) => {
      b.addEventListener("click", async () => {
        if (!(await confirmAction("Delete Skill?", "Remove this skill from the catalog?"))) return;
        try {
          await api.delete(API_ENDPOINTS.ADMIN.SKILL_DETAIL(b.dataset.delSkill));
          await load();
        } catch (err) {
          showToast({ type: "danger", title: "Delete Failed", message: err.message });
        }
      });
    });
  };

  document.getElementById("newSkillBtn").addEventListener("click", () => {
    form.reset();
    form.id.value = "";
    document.getElementById("skillModalTitle").textContent = "Add Skill";
    window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
  });

  form.addEventListener(
    "submit",
    withSubmitLock(saveBtn, async (e) => {
      e.preventDefault();
      const id = form.id.value;
      const payload = {
        name: form.name.value.trim(),
        category: form.category.value,
        description: form.description.value.trim(),
      };
      setButtonLoading(saveBtn, true, "Saving...");
      try {
        if (id) await api.put(API_ENDPOINTS.ADMIN.SKILL_DETAIL(id), payload);
        else await api.post(API_ENDPOINTS.ADMIN.SKILLS, payload);
        window.bootstrap.Modal.getInstance(modalEl)?.hide();
        showToast({ type: "success", title: "Saved", message: "Skill saved." });
        await load();
      } catch (err) {
        showToast({ type: "danger", title: "Save Failed", message: err.message });
      } finally {
        setButtonLoading(saveBtn, false);
      }
    })
  );

  const addPrereqBtn = document.getElementById("addPrereqBtn");
  prereqForm.addEventListener(
    "submit",
    withSubmitLock(addPrereqBtn, async (e) => {
      e.preventDefault();
      const skillId = Number(prereqForm.skill_id.value);
      const prereqId = Number(prereqForm.prerequisite_skill_id.value);
      if (skillId === prereqId) {
        showToast({ type: "warning", title: "Invalid Edge", message: "A skill cannot depend on itself." });
        return;
      }
      setButtonLoading(addPrereqBtn, true, "Linking...");
      try {
        await api.post(API_ENDPOINTS.ADMIN.PREREQUISITES(skillId), { prerequisite_skill_id: prereqId });
        showToast({ type: "success", title: "Linked", message: "Prerequisite added." });
        await load();
      } catch (err) {
        showToast({ type: "danger", title: "Error", message: err.message });
      } finally {
        setButtonLoading(addPrereqBtn, false);
      }
    })
  );

  await load();
}

/* ==========================================================================
   5. Manage Learning Resources & Quizzes CRUD
   ========================================================================== */
async function initAdminResources() {
  const tbody = document.getElementById("adminResourcesBody");
  const modalEl = document.getElementById("resourceCrudModal");
  const form = document.getElementById("resourceCrudForm");
  const saveBtn = document.getElementById("saveResourceBtn");
  let list = [];

  const load = async () => {
    const [resData, skillsRes] = await Promise.all([
      api.get(API_ENDPOINTS.ADMIN.RESOURCES),
      api.get(API_ENDPOINTS.SKILLS.CATALOG),
    ]);
    list = resData?.data?.resources || resData?.data || [];
    const skills = skillsRes?.data?.skills || skillsRes?.data || [];
    document.getElementById("resSkillSelect").innerHTML = skills
      .map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`)
      .join("");

    tbody.innerHTML = list.length
      ? list
          .map(
            (r) => `
          <tr>
            <td><a href="${escapeHtml(r.url)}" target="_blank" rel="noopener noreferrer" class="fw-semibold">${escapeHtml(r.title)}</a></td>
            <td>${escapeHtml(r.skill_name)}</td>
            <td><span class="pp-badge pp-badge-blue">${escapeHtml(r.resource_type)}</span> · ${escapeHtml(r.difficulty_level)}</td>
            <td>${r.estimated_hours}h</td>
            <td class="text-end">
              <button class="btn btn-pp-outline btn-sm me-1" data-edit-res="${r.id}">Edit</button>
              <button class="btn btn-pp-icon btn-sm text-danger" data-del-res="${r.id}"><i class="bi bi-trash3"></i></button>
            </td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="text-center text-secondary-pp py-4">No resources added yet.</td></tr>`;

    tbody.querySelectorAll("[data-edit-res]").forEach((b) => {
      b.addEventListener("click", () => {
        const r = list.find((x) => x.id === Number(b.dataset.editRes));
        if (!r) return;
        document.getElementById("resourceModalTitle").textContent = "Edit Learning Resource";
        form.id.value = r.id;
        form.skill_id.value = r.skill_id;
        form.title.value = r.title;
        form.url.value = r.url;
        form.resource_type.value = r.resource_type;
        form.difficulty_level.value = r.difficulty_level;
        form.estimated_hours.value = r.estimated_hours;
        window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
      });
    });

    tbody.querySelectorAll("[data-del-res]").forEach((b) => {
      b.addEventListener("click", async () => {
        if (!(await confirmAction("Delete Resource?", "Remove this learning resource?"))) return;
        await api.delete(API_ENDPOINTS.ADMIN.RESOURCE_DETAIL(b.dataset.delRes));
        await load();
      });
    });
  };

  document.getElementById("newResourceBtn").addEventListener("click", () => {
    form.reset();
    form.id.value = "";
    document.getElementById("resourceModalTitle").textContent = "Add Learning Resource";
    window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
  });

  form.addEventListener(
    "submit",
    withSubmitLock(saveBtn, async (e) => {
      e.preventDefault();
      const id = form.id.value;
      const payload = {
        skill_id: Number(form.skill_id.value),
        title: form.title.value.trim(),
        url: form.url.value.trim(),
        resource_type: form.resource_type.value,
        difficulty_level: form.difficulty_level.value,
        estimated_hours: Number(form.estimated_hours.value),
      };
      setButtonLoading(saveBtn, true, "Saving...");
      try {
        if (id) await api.put(API_ENDPOINTS.ADMIN.RESOURCE_DETAIL(id), payload);
        else await api.post(API_ENDPOINTS.ADMIN.RESOURCES, payload);
        window.bootstrap.Modal.getInstance(modalEl)?.hide();
        showToast({ type: "success", title: "Saved", message: "Resource saved." });
        await load();
      } catch (err) {
        showToast({ type: "danger", title: "Save Failed", message: err.message });
      } finally {
        setButtonLoading(saveBtn, false);
      }
    })
  );

  await load();
}

async function initAdminQuizzes() {
  const tbody = document.getElementById("adminQuizzesBody");
  const modalEl = document.getElementById("quizCrudModal");
  const form = document.getElementById("quizCrudForm");
  const saveBtn = document.getElementById("saveQuizBtn");
  let list = [];

  const load = async () => {
    const [qRes, skillsRes] = await Promise.all([
      api.get(API_ENDPOINTS.ADMIN.QUIZZES),
      api.get(API_ENDPOINTS.SKILLS.CATALOG),
    ]);
    list = qRes?.data?.questions || qRes?.data || [];
    const skills = skillsRes?.data?.skills || skillsRes?.data || [];
    document.getElementById("quizSkillSelect").innerHTML = skills
      .map((s) => `<option value="${s.id}">${escapeHtml(s.name)}</option>`)
      .join("");

    tbody.innerHTML = list.length
      ? list
          .map(
            (q) => `
          <tr>
            <td><span class="pp-badge pp-badge-purple">${escapeHtml(q.skill_name)}</span></td>
            <td class="small">${escapeHtml(q.question_text)}</td>
            <td><strong>${escapeHtml(q.correct_option)}</strong></td>
            <td class="text-capitalize">${escapeHtml(q.difficulty)}</td>
            <td class="text-end">
              <button class="btn btn-pp-outline btn-sm me-1" data-edit-q="${q.id}">Edit</button>
              <button class="btn btn-pp-icon btn-sm text-danger" data-del-q="${q.id}"><i class="bi bi-trash3"></i></button>
            </td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="text-center text-secondary-pp py-4">No quiz questions found.</td></tr>`;

    tbody.querySelectorAll("[data-edit-q]").forEach((b) => {
      b.addEventListener("click", () => {
        const q = list.find((x) => x.id === Number(b.dataset.editQ));
        if (!q) return;
        document.getElementById("quizModalTitle").textContent = "Edit Question";
        form.id.value = q.id;
        form.skill_id.value = q.skill_id;
        form.difficulty.value = q.difficulty || "medium";
        form.correct_option.value = q.correct_option || "A";
        form.question_text.value = q.question_text || "";
        form.option_a.value = q.options?.A || q.option_a || "";
        form.option_b.value = q.options?.B || q.option_b || "";
        form.option_c.value = q.options?.C || q.option_c || "";
        form.option_d.value = q.options?.D || q.option_d || "";
        form.explanation.value = q.explanation || "";
        window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
      });
    });

    tbody.querySelectorAll("[data-del-q]").forEach((b) => {
      b.addEventListener("click", async () => {
        if (!(await confirmAction("Delete Question?", "Remove this quiz question?"))) return;
        await api.delete(API_ENDPOINTS.ADMIN.QUIZ_DETAIL(b.dataset.delQ));
        await load();
      });
    });
  };

  document.getElementById("newQuizBtn").addEventListener("click", () => {
    form.reset();
    form.id.value = "";
    document.getElementById("quizModalTitle").textContent = "Add Quiz Question";
    window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
  });

  form.addEventListener(
    "submit",
    withSubmitLock(saveBtn, async (e) => {
      e.preventDefault();
      const id = form.id.value;
      const payload = {
        skill_id: Number(form.skill_id.value),
        difficulty: form.difficulty.value,
        correct_option: form.correct_option.value,
        question_text: form.question_text.value.trim(),
        option_a: form.option_a.value.trim(),
        option_b: form.option_b.value.trim(),
        option_c: form.option_c.value.trim(),
        option_d: form.option_d.value.trim(),
        explanation: form.explanation.value.trim(),
      };
      setButtonLoading(saveBtn, true, "Saving...");
      try {
        if (id) await api.put(API_ENDPOINTS.ADMIN.QUIZ_DETAIL(id), payload);
        else await api.post(API_ENDPOINTS.ADMIN.QUIZZES, payload);
        window.bootstrap.Modal.getInstance(modalEl)?.hide();
        showToast({ type: "success", title: "Saved", message: "Quiz question saved." });
        await load();
      } catch (err) {
        showToast({ type: "danger", title: "Save Failed", message: err.message });
      } finally {
        setButtonLoading(saveBtn, false);
      }
    })
  );

  await load();
}

/* ==========================================================================
   6. Student Management & Applicant Ranking
   ========================================================================== */
async function initAdminStudents() {
  const tbody = document.getElementById("adminStudentsBody");
  let all = [];

  const render = () => {
    const q = (document.getElementById("studentFilterSearch").value || "").toLowerCase();
    const dept = document.getElementById("studentFilterDept").value;
    const filtered = all.filter((s) => {
      const textMatch =
        !q ||
        (s.full_name || "").toLowerCase().includes(q) ||
        (s.roll_number || "").toLowerCase().includes(q);
      const deptMatch = !dept || s.department === dept;
      return textMatch && deptMatch;
    });

    tbody.innerHTML = filtered.length
      ? filtered
          .map(
            (s) => `
          <tr>
            <td>
              <div class="fw-semibold">${escapeHtml(s.full_name)}</div>
              <div class="small text-muted-pp">${escapeHtml(s.roll_number)} · ${escapeHtml(s.email || "")}</div>
            </td>
            <td>${escapeHtml(s.department)} · ${s.graduation_year}</td>
            <td>${s.cgpa}</td>
            <td>${Math.round(s.profile_completed_pct ?? 0)}%</td>
            <td>Lv ${s.level ?? 1} · ${s.xp_points ?? 0} XP</td>
            <td><span class="pp-badge ${s.is_active !== false ? "pp-badge-success" : "pp-badge-danger"}">${s.is_active !== false ? "Active" : "Inactive"}</span></td>
            <td class="text-end">
              <button class="btn btn-pp-outline btn-sm" data-toggle-student="${s.user_id || s.id}" data-next="${s.is_active === false}">
                ${s.is_active !== false ? "Deactivate" : "Activate"}
              </button>
            </td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="7" class="text-center text-secondary-pp py-4">No students match filter.</td></tr>`;

    tbody.querySelectorAll("[data-toggle-student]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        try {
          await api.patch(API_ENDPOINTS.ADMIN.STUDENT_STATUS(btn.dataset.toggleStudent), {
            is_active: btn.dataset.next === "true",
          });
          await load();
        } catch (err) {
          showToast({ type: "danger", title: "Update Failed", message: err.message });
        }
      });
    });
  };

  const load = async () => {
    const res = await api.get(API_ENDPOINTS.ADMIN.STUDENTS);
    all = res?.data?.students || res?.data || [];
    render();
  };

  document.getElementById("studentFilterSearch").addEventListener("input", render);
  document.getElementById("studentFilterDept").addEventListener("change", render);
  await load();
}

async function initAdminApplicants() {
  const oppSelect = document.getElementById("applicantOppSelect");
  const tbody = document.getElementById("adminApplicantsBody");
  const oppRes = await api.get(API_ENDPOINTS.ADMIN.OPPORTUNITIES);
  const opps = oppRes?.data?.opportunities || oppRes?.data || [];

  oppSelect.innerHTML = opps
    .map((o) => `<option value="${o.id}">${escapeHtml(o.title)} — ${escapeHtml(o.company_name)}</option>`)
    .join("");

  const loadApplicants = async () => {
    const oppId = oppSelect.value;
    if (!oppId) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center text-secondary-pp py-4">No opportunities available.</td></tr>`;
      return;
    }
    const res = await api.get(API_ENDPOINTS.ADMIN.APPLICANTS(oppId));
    const list = res?.data?.applicants || res?.data || [];

    tbody.innerHTML = list.length
      ? list
          .map(
            (a, idx) => `
          <tr>
            <td><span class="pp-badge pp-badge-purple">#${idx + 1}</span></td>
            <td>
              <div class="fw-semibold">${escapeHtml(a.student_name)}</div>
              <div class="small text-muted-pp">${escapeHtml(a.roll_number)} · ${escapeHtml(a.department)}</div>
            </td>
            <td>${a.cgpa ?? "—"}</td>
            <td><strong class="text-gradient">${Math.round(a.readiness_score ?? a.match_score_at_apply ?? 0)}%</strong></td>
            <td>${getApplicationStatusBadge(a.current_status)}</td>
            <td class="text-end">
              <select class="form-select pp-input form-select-sm d-inline-block w-auto" data-app-status="${a.application_id || a.id}">
                ${APP_CONSTANTS.APPLICATION_STAGES.map(
                  (st) => `<option value="${st}" ${st === a.current_status ? "selected" : ""}>${st}</option>`
                ).join("")}
              </select>
            </td>
          </tr>`
          )
          .join("")
      : `<tr><td colspan="6" class="text-center text-secondary-pp py-4">No applicants for this drive yet.</td></tr>`;

    tbody.querySelectorAll("[data-app-status]").forEach((sel) => {
      sel.addEventListener("change", async () => {
        sel.disabled = true;
        try {
          await api.patch(API_ENDPOINTS.ADMIN.APPLICATION_STATUS(sel.dataset.appStatus), {
            status: sel.value,
          });
          showToast({ type: "success", title: "Status Updated", message: `Moved applicant to ${sel.value}.` });
          await loadApplicants();
        } catch (err) {
          showToast({ type: "danger", title: "Update Failed", message: err.message });
        } finally {
          sel.disabled = false;
        }
      });
    });
  };

  document.getElementById("loadApplicantsBtn").addEventListener("click", loadApplicants);
  if (oppSelect.value) await loadApplicants();
}

/* ==========================================================================
   7. Cohort Heatmap & Placement Analytics
   ========================================================================== */
async function initAdminHeatmap() {
  const res = await api.get(API_ENDPOINTS.ADMIN.HEATMAP);
  const data = res?.data || {};
  const depts = data.departments || [];
  const matrix = data.heatmap_matrix || [];

  const head = document.getElementById("heatmapHead");
  const body = document.getElementById("heatmapBody");

  head.innerHTML = `
    <tr>
      <th>Skill</th>
      ${depts.map((d) => `<th class="text-center">${escapeHtml(d)} Deficit</th>`).join("")}
    </tr>
  `;

  body.innerHTML = matrix.length
    ? matrix
        .map(
          (row) => `
        <tr>
          <td class="fw-semibold">${escapeHtml(row.skill_name || row.skill)}</td>
          ${depts
            .map((d) => {
              const val = Math.round(row[`${d}_deficit_pct`] ?? row.deficits?.[d] ?? 0);
              const cls =
                val > 60
                  ? "bg-danger bg-opacity-25 text-danger"
                  : val > 25
                  ? "bg-warning bg-opacity-25 text-warning"
                  : "bg-success bg-opacity-25 text-success";
              return `<td><div class="pp-heatmap-cell ${cls}">${val}%</div></td>`;
            })
            .join("")}
        </tr>`
        )
        .join("")
    : `<tr><td colspan="${depts.length + 1}" class="text-center text-secondary-pp py-4">No heatmap data available.</td></tr>`;

  const theme = getChartThemeColors();
  const ctx = document.getElementById("heatmapBarChart")?.getContext("2d");
  if (ctx && matrix.length) {
    resetCharts();
    chartInstances.push(
      new window.Chart(ctx, {
        type: "bar",
        data: {
          labels: matrix.map((r) => r.skill_name || r.skill),
          datasets: depts.map((d, i) => ({
            label: `${d} Deficit %`,
            data: matrix.map((r) => Math.round(r[`${d}_deficit_pct`] ?? r.deficits?.[d] ?? 0)),
            backgroundColor: ["#8b5cf6", "#3b82f6", "#06b6d4", "#f59e0b"][i % 4],
            borderRadius: 4,
          })),
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            y: { min: 0, max: 100, ticks: { color: theme.textColor }, grid: { color: theme.gridColor } },
            x: { ticks: { color: theme.textColor }, grid: { display: false } },
          },
          plugins: { legend: { labels: { color: theme.textColor } } },
        },
      })
    );
  }
}

async function initAdminAnalytics() {
  const res = await api.get(API_ENDPOINTS.ADMIN.ANALYTICS);
  const data = res?.data || {};
  resetCharts();
  const theme = getChartThemeColors();

  const deptStats = data.department_stats || [];
  const deptCtx = document.getElementById("analyticsDeptChart")?.getContext("2d");
  if (deptCtx && deptStats.length) {
    chartInstances.push(
      new window.Chart(deptCtx, {
        type: "bar",
        data: {
          labels: deptStats.map((d) => d.department),
          datasets: [
            {
              label: "Avg Readiness %",
              data: deptStats.map((d) => d.avg_readiness_pct ?? 0),
              backgroundColor: "rgba(139, 92, 246, 0.85)",
              borderRadius: 5,
            },
            {
              label: "Placement Rate %",
              data: deptStats.map((d) => d.placement_rate_pct ?? 0),
              backgroundColor: "rgba(16, 185, 129, 0.85)",
              borderRadius: 5,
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
          plugins: { legend: { labels: { color: theme.textColor } } },
        },
      })
    );
  }

  const funnel = data.funnel || data.status_distribution || {};
  const funnelCtx = document.getElementById("analyticsFunnelChart")?.getContext("2d");
  if (funnelCtx && Object.keys(funnel).length) {
    chartInstances.push(
      new window.Chart(funnelCtx, {
        type: "bar",
        data: {
          labels: Object.keys(funnel),
          datasets: [
            {
              label: "Applications",
              data: Object.values(funnel),
              backgroundColor: "rgba(59, 130, 246, 0.85)",
              borderRadius: 6,
            },
          ],
        },
        options: {
          indexAxis: "y",
          responsive: true,
          maintainAspectRatio: false,
          scales: {
            x: { beginAtZero: true, ticks: { color: theme.textColor }, grid: { color: theme.gridColor } },
            y: { ticks: { color: theme.textColor }, grid: { display: false } },
          },
          plugins: { legend: { display: false } },
        },
      })
    );
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  bindDataRoutes();
  const shell = document.querySelector("[data-pp-shell]");
  const activeKey = shell?.dataset.active || "admin-dashboard";
  initAppShell({ role: "admin", activeKey });
  showPageLoader("Loading admin workspace...");

  try {
    const user = await requireAuth("admin");
    if (!user) return;
    initAppShell({ role: "admin", activeKey, user });

    if (document.getElementById("adminDashboardBody")) await initAdminDashboard();
    else if (document.getElementById("adminOpportunitiesBody")) await initAdminOpportunities();
    else if (document.getElementById("adminRolesBody")) await initAdminRoles();
    else if (document.getElementById("adminSkillsBody")) await initAdminSkills();
    else if (document.getElementById("adminResourcesBody")) await initAdminResources();
    else if (document.getElementById("adminQuizzesBody")) await initAdminQuizzes();
    else if (document.getElementById("adminStudentsBody")) await initAdminStudents();
    else if (document.getElementById("adminApplicantsBody")) await initAdminApplicants();
    else if (document.getElementById("heatmapBody")) await initAdminHeatmap();
    else if (document.getElementById("analyticsDeptChart")) await initAdminAnalytics();
  } catch (err) {
    const errBox = document.getElementById("adminErrorBox");
    if (errBox) {
      errBox.classList.remove("d-none");
      renderErrorState(errBox, { title: "Unable to load Admin module", message: err.message });
    }
  } finally {
    hidePageLoader();
  }
});
