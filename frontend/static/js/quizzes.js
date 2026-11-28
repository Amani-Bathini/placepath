/**
 * PlacePath Skill Verification Quizzes Controller
 * Manages quiz catalog, interactive MCQ runner, progress bar, and verification grading.
 */

import { API_ENDPOINTS } from "./config.js";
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

let currentQuiz = null; // { skill_id, skill_name, questions: [...] }
let currentIndex = 0;
let selectedAnswers = {}; // { question_id: "A"|"B"|"C"|"D" }

function showView(viewId) {
  ["quizCatalogView", "quizRunnerView", "quizResultView"].forEach((id) => {
    document.getElementById(id)?.classList.toggle("d-none", id !== viewId);
  });
}

function renderQuizCatalog(skills) {
  const catalog = document.getElementById("quizCatalogView");
  showView("quizCatalogView");

  if (!skills.length) {
    catalog.innerHTML = `<div class="col-12"></div>`;
    renderEmptyState(catalog.firstElementChild, {
      icon: "bi-patch-check",
      title: "No quizzes published yet",
      message: "Skill verification quizzes added by the placement officer will appear here.",
    });
    return;
  }

  catalog.innerHTML = skills
    .map((item) => {
      const passed = Boolean(item.has_passed || item.passed || item.is_verified);
      return `
        <div class="col-md-6 col-xl-4">
          <div class="pp-card pp-card-hover p-4 h-100 d-flex flex-column">
            <div class="d-flex justify-content-between align-items-start gap-2 mb-2">
              <span class="pp-badge pp-badge-blue">${escapeHtml(item.category || "Skill")}</span>
              ${
                passed
                  ? `<span class="pp-badge pp-badge-success"><i class="bi bi-patch-check-fill"></i> Verified</span>`
                  : `<span class="pp-badge pp-badge-warning">Not Verified</span>`
              }
            </div>
            <h3 class="h6 fw-bold mb-1">${escapeHtml(item.skill_name || item.name)}</h3>
            <p class="small text-secondary-pp mb-3">
              ${item.total_questions ?? item.question_count ?? 5} questions · Pass mark 70%
              ${item.best_score !== undefined && item.best_score !== null ? ` · Best: ${Math.round(item.best_score)}%` : ""}
            </p>
            <button type="button" class="btn btn-pp-primary btn-sm mt-auto" data-start-quiz="${item.skill_id || item.id}" data-skill-name="${escapeHtml(item.skill_name || item.name)}">
              ${passed ? "Retake Assessment" : "Start Verification Quiz"}
            </button>
          </div>
        </div>
      `;
    })
    .join("");

  catalog.querySelectorAll("[data-start-quiz]").forEach((btn) => {
    btn.addEventListener("click", () =>
      startQuiz(Number(btn.dataset.startQuiz), btn.dataset.skillName)
    );
  });
}

function renderCurrentQuestion() {
  const questions = currentQuiz.questions || [];
  const q = questions[currentIndex];
  const host = document.getElementById("quizQuestionHost");
  const total = questions.length;
  const answeredCount = Object.keys(selectedAnswers).length;

  document.getElementById("quizProgressLabel").textContent = `Question ${currentIndex + 1} of ${total}`;
  document.getElementById("quizAnsweredLabel").textContent = `${answeredCount} of ${total} answered`;
  document.getElementById("quizProgressBar").style.width = `${Math.round(((currentIndex + 1) / total) * 100)}%`;

  document.getElementById("quizPrevBtn").disabled = currentIndex === 0;
  document.getElementById("quizNextBtn").classList.toggle("d-none", currentIndex === total - 1);
  document.getElementById("quizSubmitBtn").classList.toggle("d-none", currentIndex !== total - 1);

  const options = q.options || {};
  const chosen = selectedAnswers[q.id];

  host.innerHTML = `
    <div class="mb-3">
      <span class="pp-badge pp-badge-blue mb-2 text-capitalize">${escapeHtml(q.difficulty || "medium")}</span>
      <h4 class="h6 fw-semibold mb-0">${escapeHtml(q.question_text)}</h4>
    </div>
    <div class="d-flex flex-column gap-2">
      ${Object.entries(options)
        .map(
          ([letter, text]) => `
          <label class="p-3 rounded border d-flex align-items-center gap-3 mb-0 ${chosen === letter ? "border-primary" : ""}" style="border-color: ${chosen === letter ? "var(--pp-accent-purple)" : "var(--pp-border-subtle)"} !important; background-color: var(--pp-bg-input); cursor: pointer;">
            <input type="radio" class="form-check-input mt-0" name="quiz_q_${q.id}" value="${escapeHtml(letter)}" ${chosen === letter ? "checked" : ""} />
            <span class="small"><strong>${escapeHtml(letter)}.</strong> ${escapeHtml(text)}</span>
          </label>`
        )
        .join("")}
    </div>
  `;

  host.querySelectorAll(`input[name="quiz_q_${q.id}"]`).forEach((radio) => {
    radio.addEventListener("change", () => {
      selectedAnswers[q.id] = radio.value;
      renderCurrentQuestion();
    });
  });
}

async function startQuiz(skillId, skillName) {
  showPageLoader(`Loading ${skillName} quiz...`);
  try {
    const res = await api.get(API_ENDPOINTS.QUIZZES.QUESTIONS(skillId));
    const questions = res?.data?.questions || res?.data || [];
    if (!questions.length) {
      showToast({ type: "warning", title: "No Questions", message: "This skill quiz has no questions yet." });
      return;
    }
    currentQuiz = { skill_id: skillId, skill_name: skillName, questions };
    currentIndex = 0;
    selectedAnswers = {};
    document.getElementById("quizRunnerSkillBadge").textContent = skillName;
    document.getElementById("quizRunnerTitle").textContent = `${skillName} Verification Quiz`;
    showView("quizRunnerView");
    renderCurrentQuestion();
  } catch (err) {
    showToast({ type: "danger", title: "Quiz Load Failed", message: err.message });
  } finally {
    hidePageLoader();
  }
}

function renderQuizResult(data) {
  const resultEl = document.getElementById("quizResultView");
  showView("quizResultView");

  const score = Math.round(data.score_percentage ?? 0);
  const passed = Boolean(data.passed);
  const review = data.feedback || data.review || data.answers_review || [];

  resultEl.innerHTML = `
    <div class="pp-card p-4 mb-4 text-center">
      <div class="pp-state-icon ${passed ? "text-success" : "text-danger"} mb-3">
        <i class="bi ${passed ? "bi-patch-check-fill" : "bi-x-circle-fill"}"></i>
      </div>
      <h3 class="h4 fw-bold mb-1">${passed ? "Skill Verified!" : "Keep Practicing"}</h3>
      <p class="small text-secondary-pp mb-3">
        ${escapeHtml(currentQuiz?.skill_name || "Skill")} Assessment · ${data.correct_answers ?? 0}/${data.total_questions ?? 0} correct
      </p>
      <div class="display-5 fw-bold ${passed ? "text-success" : "text-warning"} mb-3">${score}%</div>
      <div class="d-flex justify-content-center gap-2 mb-3">
        <span class="pp-badge ${passed ? "pp-badge-success" : "pp-badge-danger"}">${passed ? "PASSED (>= 70%)" : "FAILED (< 70%)"}</span>
        ${passed ? `<span class="pp-badge pp-badge-purple"><i class="bi bi-award-fill"></i> Verified Skill Badge Unlocked (1.0x credit)</span>` : ""}
      </div>
      <button id="backToQuizCatalogBtn" type="button" class="btn btn-pp-primary btn-sm">Back to Quiz Catalog</button>
    </div>

    ${
      review.length
        ? `<div class="pp-card p-4">
             <h4 class="h6 fw-semibold mb-3">Answer Review &amp; Explanations</h4>
             <div class="d-flex flex-column gap-3">
               ${review
                 .map(
                   (r, i) => `
                   <div class="p-3 rounded border small" style="border-color: var(--pp-border-subtle) !important; background-color: var(--pp-bg-input);">
                     <div class="fw-semibold mb-1">${i + 1}. ${escapeHtml(r.question_text)}</div>
                     <div class="${r.is_correct ? "text-success" : "text-danger"} mb-1">
                       Your answer: ${escapeHtml(r.selected_option || "—")} · Correct: ${escapeHtml(r.correct_option)}
                     </div>
                     ${r.explanation ? `<div class="text-secondary-pp">${escapeHtml(r.explanation)}</div>` : ""}
                   </div>`
                 )
                 .join("")}
             </div>
           </div>`
        : ""
    }
  `;

  document.getElementById("backToQuizCatalogBtn")?.addEventListener("click", loadQuizCatalog);
}

async function submitQuiz() {
  const submitBtn = document.getElementById("quizSubmitBtn");
  const total = currentQuiz.questions.length;
  if (Object.keys(selectedAnswers).length < total) {
    showToast({
      type: "warning",
      title: "Unanswered Questions",
      message: "Please answer all questions before submitting.",
    });
    return;
  }

  setButtonLoading(submitBtn, true, "Grading...");
  try {
    const res = await api.post(API_ENDPOINTS.QUIZZES.SUBMIT(currentQuiz.skill_id), {
      answers: selectedAnswers,
    });
    renderQuizResult(res?.data || {});
  } catch (err) {
    showToast({ type: "danger", title: "Submit Failed", message: err.message });
  } finally {
    setButtonLoading(submitBtn, false);
  }
}

async function loadQuizCatalog() {
  const errBox = document.getElementById("quizzesErrorBox");
  errBox.classList.add("d-none");
  showPageLoader("Loading verification quizzes...");
  try {
    const res = await api.get(API_ENDPOINTS.QUIZZES.LIST);
    renderQuizCatalog(res?.data?.quizzes || res?.data || []);
  } catch (err) {
    errBox.classList.remove("d-none");
    renderErrorState(errBox, { title: "Unable to load quizzes", message: err.message, onRetry: loadQuizCatalog });
  } finally {
    hidePageLoader();
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  bindDataRoutes();
  initAppShell({ role: "student", activeKey: "quizzes" });

  document.getElementById("exitQuizBtn")?.addEventListener("click", loadQuizCatalog);
  document.getElementById("quizPrevBtn")?.addEventListener("click", () => {
    if (currentIndex > 0) {
      currentIndex -= 1;
      renderCurrentQuestion();
    }
  });
  document.getElementById("quizNextBtn")?.addEventListener("click", () => {
    if (currentIndex < (currentQuiz?.questions?.length || 1) - 1) {
      currentIndex += 1;
      renderCurrentQuestion();
    }
  });
  const submitBtn = document.getElementById("quizSubmitBtn");
  submitBtn?.addEventListener("click", withSubmitLock(submitBtn, submitQuiz));

  try {
    const user = await requireAuth("student");
    if (!user) return;
    initAppShell({ role: "student", activeKey: "quizzes", user });
    await loadQuizCatalog();
  } catch (err) {
    const errBox = document.getElementById("quizzesErrorBox");
    errBox.classList.remove("d-none");
    renderErrorState(errBox, { title: "Session or API Error", message: err.message });
  }
});
