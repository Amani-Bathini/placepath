/**
 * PlacePath Student Profile & Skills Controller
 * Manages academic/personal profile editing, completion checklist, and skills CRUD.
 */

import { API_ENDPOINTS, APP_CONSTANTS, APP_ROUTES } from "./config.js";
import { api, withSubmitLock } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  applyBackendErrors,
  clearFormErrors,
  escapeHtml,
  hidePageLoader,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  setButtonLoading,
  setFieldError,
  showPageLoader,
  showToast,
} from "./ui.js";

let profileState = null;
let skillCatalog = [];
let pendingDeleteSkillId = null;

function bindRoutes() {
  document.querySelectorAll("[data-route]").forEach((el) => {
    const key = el.getAttribute("data-route");
    if (APP_ROUTES[key]) el.setAttribute("href", APP_ROUTES[key]);
  });
}

function populateDepartments(currentDept = "") {
  const select = document.getElementById("profDepartment");
  if (!select) return;
  const knownMap = new Map(
    APP_CONSTANTS.BRANCH_OPTIONS.map((b) =>
      typeof b === "string" ? [b, b] : [b.value, b.label]
    )
  );
  if (currentDept && !knownMap.has(currentDept)) {
    knownMap.set(currentDept, currentDept);
  }
  select.innerHTML = `<option value="">Select department...</option>`;
  knownMap.forEach((label, value) => {
    const opt = document.createElement("option");
    opt.value = value;
    opt.textContent = label;
    if (value === currentDept) opt.selected = true;
    select.appendChild(opt);
  });
}

function renderProfileSummary(profile) {
  const name = profile.full_name || "Student";
  const initials = name
    .split(/\s+/)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("");

  document.getElementById("profileCardAvatar").textContent = initials || "ST";
  document.getElementById("profileCardName").textContent = name;
  document.getElementById("profileCardMeta").textContent =
    `${profile.roll_number || "—"} · ${profile.department || "—"} (${profile.graduation_year || "—"})`;
  document.getElementById("profileCardHeadline").textContent =
    profile.headline || "Add a career headline to summarize your target roles.";

  document.getElementById("statLevel").textContent = `Lv ${profile.level ?? 1}`;
  document.getElementById("statXp").textContent = profile.xp_points ?? 0;
  document.getElementById("statStreak").textContent = `${profile.current_streak ?? 0}d`;
  document.getElementById("resumeFilenameLabel").textContent =
    profile.resume_filename || "No resume uploaded";

  const pct = Math.round(profile.profile_completed_pct ?? 0);
  document.getElementById("profilePctBadge").textContent = `${pct}%`;
  document.getElementById("profilePctBar").style.width = `${Math.min(100, Math.max(0, pct))}%`;

  const skills = profile.skills || [];
  const hasVerified = skills.some((s) => s.is_verified);
  const checklist = [
    { label: "Academic details & CGPA", done: Boolean(profile.department && profile.cgpa > 0) },
    { label: "Headline & bio added", done: Boolean(profile.headline && profile.bio) },
    { label: "Phone contact verified", done: Boolean(profile.phone) },
    { label: "Resume PDF uploaded", done: Boolean(profile.resume_filename) },
    { label: "At least 3 skills added", done: skills.length >= 3 },
    { label: "At least 1 quiz-verified skill", done: hasVerified },
  ];

  document.getElementById("profileChecklist").innerHTML = checklist
    .map(
      (item) => `
      <li class="d-flex align-items-center gap-2 ${item.done ? "text-secondary-pp" : "text-muted-pp"}">
        <i class="bi ${item.done ? "bi-check-circle-fill text-success" : "bi-circle"}"></i>
        <span>${escapeHtml(item.label)}</span>
      </li>`
    )
    .join("");
}

function populateProfileForm(profile) {
  populateDepartments(profile.department || "");
  document.getElementById("profFullName").value = profile.full_name || "";
  document.getElementById("profRoll").value = profile.roll_number || "";
  document.getElementById("profGradYear").value = profile.graduation_year || "";
  document.getElementById("profCgpa").value = profile.cgpa ?? "";
  document.getElementById("profPhone").value = profile.phone || "";
  document.getElementById("profHeadline").value = profile.headline || "";
  document.getElementById("profBio").value = profile.bio || "";
}

function renderCatalogDropdown(catalog, existingSkills) {
  const select = document.getElementById("catalogSkillSelect");
  const categoryFilter = document.getElementById("skillCategoryFilter");
  const existingIds = new Set((existingSkills || []).map((s) => s.skill_id));

  select.innerHTML = `<option value="">Choose a skill...</option>`;
  const categories = new Set();

  catalog.forEach((skill) => {
    if (skill.category) categories.add(skill.category);
    const opt = document.createElement("option");
    opt.value = String(skill.id);
    const alreadyAdded = existingIds.has(skill.id);
    opt.textContent = `${skill.name} (${skill.category})${alreadyAdded ? " — already added (will update)" : ""}`;
    select.appendChild(opt);
  });

  if (categoryFilter) {
    const current = categoryFilter.value;
    categoryFilter.innerHTML = `<option value="">All Categories</option>`;
    Array.from(categories)
      .sort()
      .forEach((cat) => {
        const opt = document.createElement("option");
        opt.value = cat;
        opt.textContent = cat;
        if (cat === current) opt.selected = true;
        categoryFilter.appendChild(opt);
      });
  }
}

function renderDots(level) {
  let html = `<div class="pp-level-dots" title="Level ${level} of 5">`;
  for (let i = 1; i <= 5; i += 1) {
    html += `<span class="pp-level-dot ${i <= level ? "filled" : ""}"></span>`;
  }
  html += `</div>`;
  return html;
}

function renderSkillsTable() {
  const skills = profileState?.skills || [];
  const search = (document.getElementById("skillSearchInput")?.value || "").trim().toLowerCase();
  const category = document.getElementById("skillCategoryFilter")?.value || "";

  const filtered = skills.filter((s) => {
    const nameMatch = !search || (s.skill_name || "").toLowerCase().includes(search);
    const catMatch = !category || s.category === category;
    return nameMatch && catMatch;
  });

  const tbody = document.getElementById("studentSkillsBody");
  const tableWrap = document.getElementById("skillsTableWrap");
  const emptyBox = document.getElementById("skillsEmptyBox");

  if (!filtered.length) {
    tableWrap.classList.add("d-none");
    emptyBox.classList.remove("d-none");
    renderEmptyState(emptyBox, {
      icon: "bi-cpu",
      title: skills.length ? "No matching skills" : "No skills added yet",
      message: skills.length
        ? "Try clearing your search or category filter."
        : "Click 'Add Skill' above or upload your resume to populate your skill inventory.",
    });
    return;
  }

  tableWrap.classList.remove("d-none");
  emptyBox.classList.add("d-none");

  tbody.innerHTML = filtered
    .map((skill) => {
      const verifiedBadge = skill.is_verified
        ? `<span class="pp-badge pp-badge-success"><i class="bi bi-patch-check-fill"></i> Verified</span>`
        : `<span class="pp-badge pp-badge-warning"><i class="bi bi-shield-exclamation"></i> Unverified</span>`;

      const sourceLabel =
        skill.source === "quiz_verified"
          ? "Quiz"
          : skill.source === "resume_parsed"
          ? "Resume"
          : "Self-reported";

      return `
        <tr data-skill-id="${skill.skill_id}">
          <td>
            <div class="fw-semibold">${escapeHtml(skill.skill_name)}</div>
            <div class="small text-muted-pp">${escapeHtml(skill.category || "General")}</div>
          </td>
          <td>
            <div class="d-flex align-items-center gap-2">
              ${renderDots(skill.proficiency_level)}
              <select class="form-select pp-input form-select-sm w-auto" data-level-select="${skill.skill_id}" aria-label="Proficiency for ${escapeHtml(skill.skill_name)}">
                ${[1, 2, 3, 4, 5]
                  .map(
                    (lvl) =>
                      `<option value="${lvl}" ${lvl === skill.proficiency_level ? "selected" : ""}>${lvl}/5</option>`
                  )
                  .join("")}
              </select>
            </div>
          </td>
          <td>${verifiedBadge}</td>
          <td><span class="small text-secondary-pp">${sourceLabel}</span></td>
          <td class="text-end">
            <div class="d-inline-flex gap-1">
              ${
                !skill.is_verified
                  ? `<a href="${APP_ROUTES.STUDENT_QUIZZES}" class="btn btn-pp-outline btn-sm" title="Verify via Quiz">Verify</a>`
                  : ""
              }
              <button type="button" class="btn btn-pp-icon btn-sm text-danger" data-remove-skill="${skill.skill_id}" data-skill-name="${escapeHtml(skill.skill_name)}" title="Remove Skill">
                <i class="bi bi-trash3"></i>
              </button>
            </div>
          </td>
        </tr>
      `;
    })
    .join("");

  // Bind inline level updates
  tbody.querySelectorAll("[data-level-select]").forEach((select) => {
    select.addEventListener("change", async () => {
      const skillId = Number(select.getAttribute("data-level-select"));
      const newLevel = Number(select.value);
      select.disabled = true;
      try {
        await api.post(API_ENDPOINTS.STUDENT.SKILLS, {
          skill_id: skillId,
          proficiency_level: newLevel,
        });
        showToast({ type: "success", title: "Skill Updated", message: "Proficiency level saved." });
        await refreshProfileOnly();
      } catch (err) {
        showToast({ type: "danger", title: "Update Failed", message: err.message });
        renderSkillsTable();
      } finally {
        select.disabled = false;
      }
    });
  });

  // Bind delete trigger
  tbody.querySelectorAll("[data-remove-skill]").forEach((btn) => {
    btn.addEventListener("click", () => {
      pendingDeleteSkillId = Number(btn.getAttribute("data-remove-skill"));
      const name = btn.getAttribute("data-skill-name");
      document.getElementById("removeSkillPrompt").textContent =
        `Remove "${name}" from your skill inventory?`;
      const modal = window.bootstrap.Modal.getOrCreateInstance(
        document.getElementById("removeSkillModal")
      );
      modal.show();
    });
  });
}

async function refreshProfileOnly() {
  const res = await api.get(API_ENDPOINTS.STUDENT.PROFILE);
  profileState = res?.data || {};
  renderProfileSummary(profileState);
  populateProfileForm(profileState);
  renderCatalogDropdown(skillCatalog, profileState.skills || []);
  renderSkillsTable();
}

function initProfileForm() {
  const form = document.getElementById("profileForm");
  const saveBtn = document.getElementById("saveProfileBtn");

  const submitHandler = withSubmitLock(saveBtn, async () => {
    clearFormErrors(form, "profileFormAlert");

    const fullName = form.full_name.value.trim();
    const department = form.department.value.trim();
    const graduationYear = Number(form.graduation_year.value);
    const cgpa = Number(form.cgpa.value);
    const phone = form.phone.value.trim();
    const headline = form.headline.value.trim();
    const bio = form.bio.value.trim();

    let hasError = false;
    if (fullName.length < 2) {
      setFieldError(form, "full_name", "Full name must be at least 2 characters.");
      hasError = true;
    }
    if (!department) {
      setFieldError(form, "department", "Department is required.");
      hasError = true;
    }
    if (!graduationYear || graduationYear < 2020 || graduationYear > 2035) {
      setFieldError(form, "graduation_year", "Enter a valid graduation year.");
      hasError = true;
    }
    if (Number.isNaN(cgpa) || cgpa < 0 || cgpa > 10) {
      setFieldError(form, "cgpa", "CGPA must be between 0.0 and 10.0.");
      hasError = true;
    }
    if (hasError) return;

    setButtonLoading(saveBtn, true, "Saving...");
    try {
      await api.put(API_ENDPOINTS.STUDENT.PROFILE, {
        full_name: fullName,
        department,
        graduation_year: graduationYear,
        cgpa,
        phone: phone || null,
        headline: headline || null,
        bio: bio || null,
      });
      showToast({
        type: "success",
        title: "Profile Saved",
        message: "Your academic and personal profile has been updated.",
      });
      await refreshProfileOnly();
    } catch (err) {
      applyBackendErrors(form, err, "profileFormAlert");
    } finally {
      setButtonLoading(saveBtn, false);
    }
  });

  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    submitHandler();
  });
}

function initAddSkillForm() {
  const form = document.getElementById("addSkillForm");
  const submitBtn = document.getElementById("addSkillSubmitBtn");

  const submitHandler = withSubmitLock(submitBtn, async () => {
    clearFormErrors(form, "addSkillAlert");
    const skillId = Number(form.skill_id.value);
    const proficiencyLevel = Number(form.proficiency_level.value);

    if (!skillId) {
      setFieldError(form, "skill_id", "Please choose a skill from the catalog.");
      return;
    }

    setButtonLoading(submitBtn, true, "Adding...");
    try {
      await api.post(API_ENDPOINTS.STUDENT.SKILLS, {
        skill_id: skillId,
        proficiency_level: proficiencyLevel,
      });
      const modal = window.bootstrap.Modal.getInstance(document.getElementById("addSkillModal"));
      modal?.hide();
      form.reset();
      showToast({ type: "success", title: "Skill Saved", message: "Skill inventory updated." });
      await refreshProfileOnly();
    } catch (err) {
      applyBackendErrors(form, err, "addSkillAlert");
    } finally {
      setButtonLoading(submitBtn, false);
    }
  });

  form?.addEventListener("submit", (e) => {
    e.preventDefault();
    submitHandler();
  });

  const confirmDeleteBtn = document.getElementById("confirmRemoveSkillBtn");
  confirmDeleteBtn?.addEventListener(
    "click",
    withSubmitLock(confirmDeleteBtn, async () => {
      if (!pendingDeleteSkillId) return;
      setButtonLoading(confirmDeleteBtn, true, "Removing...");
      try {
        await api.delete(API_ENDPOINTS.STUDENT.SKILL_DETAIL(pendingDeleteSkillId));
        window.bootstrap.Modal.getInstance(document.getElementById("removeSkillModal"))?.hide();
        showToast({ type: "success", title: "Skill Removed", message: "Removed from your profile." });
        await refreshProfileOnly();
      } catch (err) {
        showToast({ type: "danger", title: "Delete Failed", message: err.message });
      } finally {
        setButtonLoading(confirmDeleteBtn, false);
        pendingDeleteSkillId = null;
      }
    })
  );
}

async function loadProfilePage() {
  const errorBox = document.getElementById("profileErrorBox");
  const contentBox = document.getElementById("profileContent");

  errorBox.classList.add("d-none");
  contentBox.classList.remove("d-none");
  showPageLoader("Loading student profile...");

  try {
    const user = await requireAuth("student");
    if (!user) return;
    initAppShell({ role: "student", activeKey: "profile", user });

    const [profileRes, catalogRes] = await Promise.all([
      api.get(API_ENDPOINTS.STUDENT.PROFILE),
      api.get(API_ENDPOINTS.SKILLS.CATALOG),
    ]);

    profileState = profileRes?.data || {};
    skillCatalog = catalogRes?.data?.skills || catalogRes?.data || [];

    renderProfileSummary(profileState);
    populateProfileForm(profileState);
    renderCatalogDropdown(skillCatalog, profileState.skills || []);
    renderSkillsTable();
  } catch (err) {
    contentBox.classList.add("d-none");
    errorBox.classList.remove("d-none");
    renderErrorState(errorBox, {
      title: "Unable to load Student Profile",
      message: err.message || "Backend endpoint did not respond as expected.",
      onRetry: loadProfilePage,
    });
  } finally {
    hidePageLoader();
  }
}

document.addEventListener("DOMContentLoaded", () => {
  bindRoutes();
  initAppShell({ role: "student", activeKey: "profile" });
  initProfileForm();
  initAddSkillForm();

  document.getElementById("skillSearchInput")?.addEventListener("input", renderSkillsTable);
  document.getElementById("skillCategoryFilter")?.addEventListener("change", renderSkillsTable);

  loadProfilePage();
});
