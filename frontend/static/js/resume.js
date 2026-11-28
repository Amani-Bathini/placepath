/**
 * PlacePath Resume Upload & Skill Parser Controller
 */

import { API_ENDPOINTS, APP_ROUTES } from "./config.js";
import { api, withSubmitLock } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  bindDataRoutes,
  escapeHtml,
  hidePageLoader,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  setButtonLoading,
  showPageLoader,
  showToast,
} from "./ui.js";

let parsedSkills = [];

function renderDetectedSkills(data) {
  const container = document.getElementById("detectedSkillsBody");
  parsedSkills = data.parsed?.detected_skills || data.detected_skills || [];
  const filename = data.resume_filename || data.filename || "your resume";

  if (!parsedSkills.length) {
    renderEmptyState(container, {
      icon: "bi-file-earmark-search",
      title: "No catalog skills matched",
      message: "Try uploading a more detailed PDF resume or add skills manually in Profile & Skills.",
    });
    return;
  }

  container.innerHTML = `
    <div class="pp-alert pp-alert-success small mb-3">
      <i class="bi bi-check-circle-fill mt-1"></i>
      <div>Detected <strong>${parsedSkills.length}</strong> skill(s) from <strong>${escapeHtml(filename)}</strong>. Review and confirm below to save them to your profile.</div>
    </div>

    <div class="d-flex flex-column gap-2 mb-3">
      ${parsedSkills
        .map(
          (s, idx) => `
          <div class="p-2 px-3 rounded border d-flex flex-wrap justify-content-between align-items-center gap-2" style="border-color: var(--pp-border-subtle) !important; background-color: var(--pp-bg-input);">
            <label class="d-flex align-items-center gap-2 mb-0" style="cursor: pointer;">
              <input type="checkbox" class="form-check-input mt-0" data-resume-check="${idx}" checked />
              <span class="fw-semibold small">${escapeHtml(s.skill_name || s.name)}</span>
              <span class="pp-badge pp-badge-blue">${escapeHtml(s.category || "Skill")}</span>
            </label>
            <select class="form-select pp-input form-select-sm w-auto" data-resume-lvl="${idx}">
              ${[1, 2, 3, 4, 5]
                .map(
                  (lvl) =>
                    `<option value="${lvl}" ${lvl === (s.suggested_level || 2) ? "selected" : ""}>Level ${lvl}/5</option>`
                )
                .join("")}
            </select>
          </div>`
        )
        .join("")}
    </div>

    <button id="confirmParsedSkillsBtn" type="button" class="btn btn-pp-primary w-100">
      <i class="bi bi-check2-all me-1"></i> Confirm &amp; Save Selected Skills
    </button>
  `;

  const confirmBtn = document.getElementById("confirmParsedSkillsBtn");
  confirmBtn?.addEventListener(
    "click",
    withSubmitLock(confirmBtn, async () => {
      const selected = [];
      parsedSkills.forEach((s, idx) => {
        const checked = container.querySelector(`[data-resume-check="${idx}"]`)?.checked;
        if (checked) {
          const level = Number(container.querySelector(`[data-resume-lvl="${idx}"]`)?.value || 2);
          selected.push({ skill_id: s.skill_id || s.id, proficiency_level: level });
        }
      });

      if (!selected.length) {
        showToast({ type: "warning", title: "Nothing Selected", message: "Select at least one skill to save." });
        return;
      }

      setButtonLoading(confirmBtn, true, "Saving skills...");
      try {
        await api.post(API_ENDPOINTS.RESUME.CONFIRM, { skills: selected });
        showToast({
          type: "success",
          title: "Skills Saved",
          message: `${selected.length} resume-parsed skill(s) added to your profile.`,
        });
        window.setTimeout(() => {
          window.location.href = APP_ROUTES.STUDENT_PROFILE;
        }, 650);
      } catch (err) {
        showToast({ type: "danger", title: "Save Failed", message: err.message });
        setButtonLoading(confirmBtn, false);
      }
    })
  );
}

function initResumeUploader() {
  const dropzone = document.getElementById("resumeDropzone");
  const fileInput = document.getElementById("resumeFileInput");
  const nameLabel = document.getElementById("selectedResumeName");
  const form = document.getElementById("resumeUploadForm");
  const uploadBtn = document.getElementById("uploadResumeBtn");

  const updateSelectedFile = (file) => {
    if (!file) return;
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
      showToast({ type: "danger", title: "Invalid File", message: "Please select a valid PDF (.pdf) resume." });
      fileInput.value = "";
      return;
    }
    if (file.size > 16 * 1024 * 1024) {
      showToast({ type: "danger", title: "File Too Large", message: "Maximum allowed size is 16 MB." });
      fileInput.value = "";
      return;
    }
    nameLabel.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
  };

  fileInput?.addEventListener("change", () => updateSelectedFile(fileInput.files[0]));

  ["dragenter", "dragover"].forEach((evt) => {
    dropzone?.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });
  });
  ["dragleave", "drop"].forEach((evt) => {
    dropzone?.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
    });
  });
  dropzone?.addEventListener("drop", (e) => {
    const file = e.dataTransfer?.files?.[0];
    if (file && fileInput) {
      const dt = new DataTransfer();
      dt.items.add(file);
      fileInput.files = dt.files;
      updateSelectedFile(file);
    }
  });

  form?.addEventListener(
    "submit",
    withSubmitLock(uploadBtn, async (e) => {
      e.preventDefault();
      const file = fileInput?.files?.[0];
      if (!file) {
        showToast({ type: "warning", title: "No File Selected", message: "Select a PDF resume first." });
        return;
      }

      const formData = new FormData();
      formData.append("resume", file);

      setButtonLoading(uploadBtn, true, "Parsing PDF...");
      try {
        const res = await api.post(API_ENDPOINTS.RESUME.UPLOAD, formData);
        renderDetectedSkills(res?.data || {});
        showToast({ type: "success", title: "Resume Parsed", message: "Review detected skills and confirm." });
      } catch (err) {
        showToast({ type: "danger", title: "Upload Failed", message: err.message });
      } finally {
        setButtonLoading(uploadBtn, false);
      }
    })
  );
}

document.addEventListener("DOMContentLoaded", async () => {
  bindDataRoutes();
  initAppShell({ role: "student", activeKey: "resume" });
  renderEmptyState(document.getElementById("detectedSkillsBody"), {
    icon: "bi-file-earmark-arrow-up",
    title: "Awaiting PDF upload",
    message: "Upload your resume on the left to inspect automatically detected skills.",
  });
  initResumeUploader();

  showPageLoader("Checking session...");
  try {
    const user = await requireAuth("student");
    if (user) initAppShell({ role: "student", activeKey: "resume", user });
  } catch (err) {
    const errBox = document.getElementById("resumeErrorBox");
    errBox.classList.remove("d-none");
    renderErrorState(errBox, { title: "Session or API Error", message: err.message });
  } finally {
    hidePageLoader();
  }
});
