/**
 * Pure In-Memory Client State Store (RAM-only — never persists tokens or PII in browser Web Storage).
 * Keeps session metadata, in-memory CSRF token, and public bootstrap config safely in RAM.
 */

const INTERNAL_ROLE_SET = new Set([
  "ADMIN_COORDINATOR",
  "SALES_ADVISOR",
  "LEGAL_RISK",
  "FINANCE_ACCOUNTING",
  "CUSTOMER_CARE",
  "CASE_OPERATOR",
]);

const state = {
  bootstrap: null,
  user: null,
  csrfToken: null,
  mfaSetupRequired: false,
  lastTriageResult: null,
  lastTriagePhoneLast4: "",
};

const listeners = new Set();

export function getState() {
  return state;
}

export function setBootstrap(data) {
  state.bootstrap = data;
  notify();
}

export function setAuth(authPayload) {
  if (!authPayload) {
    state.user = null;
    state.csrfToken = null;
    state.mfaSetupRequired = false;
  } else {
    const mfaEnforced = Boolean(authPayload.mfa_enforced ?? authPayload.mfa_required);
    const mfaEnabled =
      authPayload.mfa_enabled !== undefined
        ? Boolean(authPayload.mfa_enabled)
        : Boolean(authPayload.mfa_required && !authPayload.mfa_setup_required);
    const mfaVerified = Boolean(authPayload.mfa_verified);

    state.user = {
      user_id: authPayload.user_id,
      role: authPayload.role,
      email_masked: authPayload.email_masked || "",
      mfa_verified: mfaVerified,
      mfa_enforced: mfaEnforced,
      mfa_enabled: mfaEnabled,
    };
    if (authPayload.csrf_token) {
      state.csrfToken = authPayload.csrf_token;
    }
    state.mfaSetupRequired = Boolean(
      authPayload.mfa_setup_required ?? (mfaEnforced && !mfaEnabled)
    );
  }
  notify();
}

export function requiresMfaVerification(user) {
  if (!user) return false;
  return Boolean((user.mfa_enforced || user.mfa_enabled) && !user.mfa_verified);
}

export function setLastTriage(result, phoneLast4 = "") {
  state.lastTriageResult = result;
  state.lastTriagePhoneLast4 = phoneLast4;
}

export function clearLastTriagePhoneLast4() {
  state.lastTriagePhoneLast4 = "";
}

export function isInternalRole(role) {
  return INTERNAL_ROLE_SET.has(role);
}

export function isStagingMode() {
  if (!state.bootstrap) return true;
  return Boolean(state.bootstrap.staging_banner_enabled);
}

export function getActiveBaseSalary() {
  return (
    state.bootstrap?.active_base_salary || {
      amount_vnd: 2530000,
      decree_ref: "Nghị định 161/2026/NĐ-CP",
      effective_from: "2026-07-01",
    }
  );
}

export function subscribe(fn) {
  listeners.add(fn);
  return () => listeners.delete(fn);
}

function notify() {
  for (const fn of listeners) {
    try {
      fn(state);
    } catch {
      // Keep UI resilient
    }
  }
}
