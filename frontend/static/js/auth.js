/**
 * PlacePath Authentication & Public Page Controllers
 * Handles Login, Student Registration, Session Verification, and Password UX.
 */

import { API_ENDPOINTS, APP_CONSTANTS, APP_ROUTES, resolveRoute } from "./config.js";
import { api, ensureCsrfToken, withSubmitLock } from "./api.js";
import {
  applyBackendErrors,
  clearFormErrors,
  initThemeToggle,
  setButtonLoading,
  setFieldError,
  showFormAlert,
  showToast,
} from "./ui.js";

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function setupPasswordToggles() {
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      const icon = btn.querySelector("i");
      if (!input) return;
      const isPassword = input.type === "password";
      input.type = isPassword ? "text" : "password";
      if (icon) {
        icon.className = isPassword ? "bi bi-eye-slash" : "bi bi-eye";
      }
    });
  });
}

function evaluatePasswordStrength(password) {
  let score = 0;
  if (password.length >= 8) score += 1;
  if (/[A-Z]/.test(password) && /[a-z]/.test(password)) score += 1;
  if (/\d/.test(password)) score += 1;
  if (/[^A-Za-z0-9]/.test(password)) score += 1;

  const levels = [
    { width: "0%", color: "transparent", label: "Enter at least 8 characters" },
    { width: "25%", color: "#ef4444", label: "Weak password" },
    { width: "50%", color: "#f59e0b", label: "Fair password" },
    { width: "75%", color: "#3b82f6", label: "Good password" },
    { width: "100%", color: "#10b981", label: "Strong password" },
  ];
  return levels[score];
}

function initLandingRouteLinks() {
  document.querySelectorAll("[data-route]").forEach((el) => {
    const key = el.getAttribute("data-route");
    if (APP_ROUTES[key]) {
      el.setAttribute("href", APP_ROUTES[key]);
    }
  });
}

function populateRegistrationDropdowns() {
  const branchSelect = document.getElementById("regBranch");
  if (branchSelect) {
    APP_CONSTANTS.BRANCH_OPTIONS.forEach((branch) => {
      const opt = document.createElement("option");
      opt.value = typeof branch === "string" ? branch : branch.value;
      opt.textContent = typeof branch === "string" ? branch : branch.label;
      branchSelect.appendChild(opt);
    });
  }

  const yearSelect = document.getElementById("regGradYear");
  if (yearSelect) {
    const currentYear = new Date().getFullYear();
    for (let y = currentYear - 1; y <= currentYear + 5; y += 1) {
      const opt = document.createElement("option");
      opt.value = String(y);
      opt.textContent = String(y);
      if (y === currentYear + 1) opt.selected = true;
      yearSelect.appendChild(opt);
    }
  }
}

function initLoginForm() {
  const form = document.getElementById("loginForm");
  if (!form) return;

  const notice = window.sessionStorage.getItem("pp_auth_notice");
  if (notice) {
    showFormAlert("loginAlert", notice, "danger");
    window.sessionStorage.removeItem("pp_auth_notice");
  }

  const submitBtn = document.getElementById("loginSubmitBtn");

  const handleSubmit = withSubmitLock(submitBtn, async () => {
    clearFormErrors(form, "loginAlert");

    const email = form.email.value.trim();
    const password = form.password.value;
    const rememberMe = Boolean(form.remember_me?.checked);

    let hasError = false;
    if (!email || !EMAIL_REGEX.test(email)) {
      setFieldError(form, "email", "Please enter a valid institutional or personal email.");
      hasError = true;
    }
    if (!password) {
      setFieldError(form, "password", "Password is required.");
      hasError = true;
    }
    if (hasError) return;

    setButtonLoading(submitBtn, true, "Signing in...");
    try {
      const res = await api.post(
        API_ENDPOINTS.AUTH.LOGIN,
        { email, password, remember_me: rememberMe },
        { redirectOn401: false }
      );

      const user = res?.data?.user;
      const fallbackTarget =
        user?.role === "admin"
          ? APP_ROUTES.ADMIN_DASHBOARD
          : APP_ROUTES.STUDENT_DASHBOARD;
      const destination = resolveRoute(res?.data?.redirect_to || fallbackTarget);

      showToast({
        type: "success",
        title: "Welcome back",
        message: `Signed in as ${user?.full_name || email}. Redirecting...`,
      });

      window.setTimeout(() => {
        window.location.href = destination;
      }, 450);
    } catch (err) {
      applyBackendErrors(form, err, "loginAlert");
    } finally {
      setButtonLoading(submitBtn, false);
    }
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    handleSubmit();
  });
}

function initRegisterForm() {
  const form = document.getElementById("registerForm");
  if (!form) return;

  populateRegistrationDropdowns();

  const passwordInput = document.getElementById("regPassword");
  const strengthFill = document.getElementById("passwordStrengthFill");
  const strengthText = document.getElementById("passwordStrengthText");

  passwordInput?.addEventListener("input", () => {
    const { width, color, label } = evaluatePasswordStrength(passwordInput.value);
    if (strengthFill) {
      strengthFill.style.width = width;
      strengthFill.style.backgroundColor = color;
    }
    if (strengthText) strengthText.textContent = label;
  });

  const submitBtn = document.getElementById("registerSubmitBtn");

  const handleSubmit = withSubmitLock(submitBtn, async () => {
    clearFormErrors(form, "registerAlert");

    const fullName = form.full_name.value.trim();
    const email = form.email.value.trim();
    const rollNumber = form.roll_number.value.trim();
    const branch = form.branch.value;
    const graduationYear = Number(form.graduation_year.value);
    const cgpaRaw = form.cgpa.value.trim();
    const cgpa = cgpaRaw === "" ? null : Number(cgpaRaw);
    const password = form.password.value;
    const confirmPassword = form.confirm_password.value;
    const agreedTerms = form.agree_terms?.checked;

    let hasError = false;
    if (fullName.length < 2) {
      setFieldError(form, "full_name", "Full name must be at least 2 characters.");
      hasError = true;
    }
    if (!EMAIL_REGEX.test(email)) {
      setFieldError(form, "email", "Enter a valid email address.");
      hasError = true;
    }
    if (rollNumber.length < 2) {
      setFieldError(form, "roll_number", "Roll number is required.");
      hasError = true;
    }
    if (!branch) {
      setFieldError(form, "branch", "Please select your branch.");
      hasError = true;
    }
    if (!graduationYear || graduationYear < 2020 || graduationYear > 2035) {
      setFieldError(form, "graduation_year", "Select a valid graduation year.");
      hasError = true;
    }
    if (cgpa !== null && (Number.isNaN(cgpa) || cgpa < 0 || cgpa > 10)) {
      setFieldError(form, "cgpa", "CGPA must be between 0.0 and 10.0.");
      hasError = true;
    }
    if (password.length < 8) {
      setFieldError(form, "password", "Password must be at least 8 characters long.");
      hasError = true;
    }
    if (password !== confirmPassword) {
      setFieldError(form, "confirm_password", "Passwords do not match.");
      hasError = true;
    }
    if (!agreedTerms) {
      setFieldError(form, "agree_terms", "You must accept the placement portal guidelines.");
      hasError = true;
    }
    if (hasError) return;

    setButtonLoading(submitBtn, true, "Creating account...");
    try {
      const res = await api.post(
        API_ENDPOINTS.AUTH.REGISTER,
        {
          full_name: fullName,
          email,
          roll_number: rollNumber,
          branch,
          graduation_year: graduationYear,
          cgpa,
          password,
        },
        { redirectOn401: false }
      );

      showToast({
        type: "success",
        title: "Account Created",
        message: "Welcome to PlacePath! Redirecting to your student dashboard...",
      });

      const destination = resolveRoute(res?.data?.redirect_to || APP_ROUTES.STUDENT_DASHBOARD);
      window.setTimeout(() => {
        window.location.href = destination;
      }, 500);
    } catch (err) {
      applyBackendErrors(form, err, "registerAlert");
    } finally {
      setButtonLoading(submitBtn, false);
    }
  });

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    handleSubmit();
  });
}

/**
 * Reusable guard for Phase 2+ Student & Admin pages.
 * Normalizes both { user: {...} } and { user_id, email, role, profile: {...} }.
 */
export async function requireAuth(expectedRole = null) {
  const res = await api.get(API_ENDPOINTS.AUTH.ME);
  const raw = res?.data?.user || res?.data;
  if (!raw || (!raw.id && !raw.user_id)) {
    window.location.href = APP_ROUTES.LOGIN;
    return null;
  }

  const profileData = raw.student_profile || raw.profile || null;
  const user = {
    id: raw.id ?? raw.user_id,
    email: raw.email,
    role: raw.role || "student",
    full_name: raw.full_name || profileData?.full_name || raw.email,
    unread_notifications: raw.unread_notifications ?? 0,
    profile: profileData,
  };

  if (expectedRole && user.role !== expectedRole) {
    window.location.href =
      user.role === "admin" ? APP_ROUTES.ADMIN_DASHBOARD : APP_ROUTES.STUDENT_DASHBOARD;
    return null;
  }
  return user;
}

/* Auto-initialize on public / auth pages */
document.addEventListener("DOMContentLoaded", () => {
  initThemeToggle();
  initLandingRouteLinks();
  setupPasswordToggles();

  if (document.getElementById("loginForm") || document.getElementById("registerForm")) {
    ensureCsrfToken();
    initLoginForm();
    initRegisterForm();
  }
});
