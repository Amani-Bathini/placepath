/**
 * PlacePath Phase 7 Controller: Gamification, Notifications & Readiness Card
 */

import { API_ENDPOINTS, resolveRoute } from "./config.js";
import { api } from "./api.js";
import { requireAuth } from "./auth.js";
import {
  bindDataRoutes,
  escapeHtml,
  formatDate,
  hidePageLoader,
  initAppShell,
  renderEmptyState,
  renderErrorState,
  showPageLoader,
  showToast,
} from "./ui.js";

/* ==========================================================================
   1. Gamification & Visual Skill Tree
   ========================================================================== */
function renderGamification(data) {
  document.getElementById("gamificationBody").classList.remove("d-none");
  const level = data.level ?? 1;
  const xp = data.xp_points ?? 0;
  const streak = data.current_streak ?? 0;
  const nextXp = data.next_level_xp ?? level * 500;
  const pct = Math.min(100, Math.round((xp / Math.max(1, nextXp)) * 100));

  document.getElementById("gamLevel").textContent = `Level ${level}`;
  document.getElementById("gamLevelBar").style.width = `${pct}%`;
  document.getElementById("gamNextLevelText").textContent = `${xp} / ${nextXp} XP to Level ${level + 1}`;
  document.getElementById("gamXp").textContent = xp;
  document.getElementById("gamStreak").textContent = `${streak} day${streak === 1 ? "" : "s"}`;

  const badgesEl = document.getElementById("gamBadgesGrid");
  const badges = data.badges || [];
  if (!badges.length) {
    badgesEl.innerHTML = `<div class="col-12"></div>`;
    renderEmptyState(badgesEl.firstElementChild, {
      icon: "bi-award",
      title: "No badges unlocked yet",
      message: "Complete your profile, pass quizzes, and submit applications to earn badges.",
    });
  } else {
    badgesEl.innerHTML = badges
      .map(
        (b) => `
        <div class="col-sm-6 col-md-4">
          <div class="p-3 rounded border h-100 ${b.unlocked === false ? "opacity-50" : ""}" style="border-color: var(--pp-border-subtle) !important; background-color: var(--pp-bg-input);">
            <div class="d-flex align-items-center gap-2 mb-1">
              <i class="bi ${escapeHtml(b.icon || "bi-award-fill")} ${b.unlocked === false ? "text-muted-pp" : "text-warning"} fs-5"></i>
              <span class="fw-semibold small">${escapeHtml(b.name)}</span>
            </div>
            <div class="small text-secondary-pp">${escapeHtml(b.desc || b.description || "")}</div>
          </div>
        </div>`
      )
      .join("");
  }

  const treeEl = document.getElementById("gamSkillTree");
  const tiers = data.skill_tree || [];
  if (!tiers.length) {
    renderEmptyState(treeEl, {
      icon: "bi-diagram-3",
      title: "Skill tree unavailable",
      message: "Add skills or select a role roadmap to populate your prerequisite tree.",
    });
  } else {
    treeEl.innerHTML = tiers
      .map(
        (tier) => `
        <div class="pp-skill-tree-tier">
          <div class="small fw-semibold text-uppercase text-muted-pp mb-2">${escapeHtml(tier.category || tier.tier_name)}</div>
          <div class="d-flex flex-wrap gap-2">
            ${(tier.nodes || tier.skills || [])
              .map(
                (n) => `
                <span class="pp-badge ${n.is_verified ? "pp-badge-success" : n.proficiency_level > 0 ? "pp-badge-purple" : "pp-badge-blue"}">
                  ${n.is_verified ? '<i class="bi bi-patch-check-fill"></i>' : ""}
                  ${escapeHtml(n.name || n.skill_name)} (Lv ${n.proficiency_level ?? 0})
                </span>`
              )
              .join("")}
          </div>
        </div>`
      )
      .join("");
  }

  const logEl = document.getElementById("gamXpLog");
  const logs = data.activity_logs || data.xp_logs || [];
  if (!logs.length) {
    renderEmptyState(logEl, {
      icon: "bi-lightning",
      title: "No XP history yet",
      message: "Your XP milestones will be logged here.",
    });
  } else {
    logEl.innerHTML = logs
      .map(
        (l) => `
        <div class="pp-list-item d-flex justify-content-between align-items-center small">
          <div>
            <div class="fw-semibold">${escapeHtml(l.description)}</div>
            <div class="text-muted-pp">${formatDate(l.created_at)}</div>
          </div>
          <span class="pp-badge pp-badge-success">+${l.points_earned} XP</span>
        </div>`
      )
      .join("");
  }
}

/* ==========================================================================
   2. Notifications Center
   ========================================================================== */
let allNotifications = [];

function renderNotifications() {
  const listEl = document.getElementById("notificationsList");
  const filter = document.getElementById("notifFilterSelect")?.value || "all";
  const items = filter === "unread" ? allNotifications.filter((n) => !n.is_read) : allNotifications;

  if (!items.length) {
    renderEmptyState(listEl, {
      icon: "bi-bell-slash",
      title: filter === "unread" ? "No unread notifications" : "No notifications yet",
      message: "Deadline reminders and application updates will appear here.",
    });
    return;
  }

  listEl.innerHTML = items
    .map(
      (n) => `
      <div class="pp-list-item d-flex flex-wrap justify-content-between align-items-start gap-2">
        <div class="flex-grow-1">
          <div class="d-flex align-items-center gap-2 mb-1">
            ${!n.is_read ? '<span class="badge bg-primary rounded-pill">New</span>' : ""}
            <span class="fw-semibold small">${escapeHtml(n.title)}</span>
            <span class="pp-badge pp-badge-blue text-capitalize">${escapeHtml((n.notification_type || "alert").replaceAll("_", " "))}</span>
          </div>
          <p class="small text-secondary-pp mb-1">${escapeHtml(n.message)}</p>
          <span class="small text-muted-pp">${formatDate(n.created_at)}</span>
        </div>
        <div class="d-flex gap-2">
          ${n.action_url ? `<a href="${escapeHtml(resolveRoute(n.action_url))}" class="btn btn-pp-outline btn-sm">Open</a>` : ""}
          ${!n.is_read ? `<button type="button" class="btn btn-pp-primary btn-sm" data-read-notif="${n.id}">Mark Read</button>` : ""}
        </div>
      </div>`
    )
    .join("");

  listEl.querySelectorAll("[data-read-notif]").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        await api.patch(API_ENDPOINTS.NOTIFICATIONS.READ(btn.dataset.readNotif), {});
        const target = allNotifications.find((x) => x.id === Number(btn.dataset.readNotif));
        if (target) target.is_read = true;
        renderNotifications();
      } catch (err) {
        showToast({ type: "danger", title: "Error", message: err.message });
      }
    });
  });
}

/* ==========================================================================
   3. Readiness Card
   ========================================================================== */
function renderReadinessCard(data) {
  document.getElementById("readinessCardSheet").classList.remove("d-none");
  document.getElementById("rcStudentName").textContent = data.student_name || data.full_name || "Student";
  document.getElementById("rcStudentMeta").textContent =
    `${data.roll_number || "—"} · ${data.department || "—"} (${data.graduation_year || "—"}) · CGPA ${data.cgpa ?? "—"}`;
  document.getElementById("rcReadinessPct").textContent = `${Math.round(data.readiness_score ?? data.overall_readiness_pct ?? 0)}%`;
  document.getElementById("rcBestRole").textContent = data.best_fit_role || "Not Computed Yet";
  document.getElementById("rcLevelXp").textContent = data.verification_hash || `Lv ${data.level ?? 1} · ${data.xp_points ?? 0} XP`;
  document.getElementById("rcIssuedAt").textContent = `Generated: ${formatDate(data.generated_at || new Date().toISOString())}`;

  const verifiedEl = document.getElementById("rcVerifiedSkills");
  const verified = data.verified_skills || [];
  verifiedEl.innerHTML = verified.length
    ? verified
        .map(
          (s) =>
            `<span class="pp-badge pp-badge-success"><i class="bi bi-patch-check-fill"></i> ${escapeHtml(s.name || s.skill_name)} (Lv ${s.level ?? s.proficiency_level}/5)</span>`
        )
        .join("")
    : `<span class="small text-secondary-pp">No quiz-verified skills yet. Pass skill quizzes to earn verified credentials.</span>`;

  const qrHost = document.getElementById("rcQrContainer");
  qrHost.innerHTML = "";
  const qrPayload = data.verification_url || window.location.href;
  if (window.QRCode) {
    new window.QRCode(qrHost, {
      text: qrPayload,
      width: 96,
      height: 96,
    });
  }
}

document.addEventListener("DOMContentLoaded", async () => {
  bindDataRoutes();
  const isGamification = Boolean(document.getElementById("gamificationBody"));
  const isNotifications = Boolean(document.getElementById("notificationsList"));
  const activeKey = isGamification ? "gamification" : isNotifications ? "notifications" : "readiness-card";

  initAppShell({ role: "student", activeKey });
  showPageLoader("Loading...");

  try {
    const user = await requireAuth("student");
    if (!user) return;
    initAppShell({ role: "student", activeKey, user });

    if (isGamification) {
      const res = await api.get(API_ENDPOINTS.STUDENT.GAMIFICATION);
      renderGamification(res?.data || {});
    } else if (isNotifications) {
      const res = await api.get(API_ENDPOINTS.NOTIFICATIONS.LIST);
      allNotifications = res?.data?.notifications || res?.data || [];
      renderNotifications();

      document.getElementById("notifFilterSelect")?.addEventListener("change", renderNotifications);
      document.getElementById("markAllReadBtn")?.addEventListener("click", async () => {
        try {
          await api.patch(API_ENDPOINTS.NOTIFICATIONS.READ_ALL, {});
          allNotifications.forEach((n) => { n.is_read = true; });
          renderNotifications();
          showToast({ type: "success", title: "All Read", message: "Marked all notifications as read." });
        } catch (err) {
          showToast({ type: "danger", title: "Error", message: err.message });
        }
      });
    } else {
      const res = await api.get(API_ENDPOINTS.READINESS.CARD);
      renderReadinessCard(res?.data || {});
      document.getElementById("printReadinessBtn")?.addEventListener("click", () => window.print());
    }
  } catch (err) {
    const errBox = document.getElementById("engagementErrorBox");
    if (errBox) {
      errBox.classList.remove("d-none");
      renderErrorState(errBox, { title: "Unable to load data", message: err.message });
    }
  } finally {
    hidePageLoader();
  }
});
