/**
 * Secure Fetch API Client for /api/v1/*
 * - Uses HttpOnly cookie (`credentials: 'include'`)
 * - Attaches in-memory `X-CSRF-Token` header on all state-changing requests
 * - Supports AbortSignal to cancel superseded async calls cleanly
 * - Parses TuneRight standardized Error Envelope and maps to natural Vietnamese
 */

import { getState, setAuth } from "./state.js";
import { humanizeText } from "./labels.js";

export class ApiClientError extends Error {
  constructor({ status, code, message, details = [], requestId = "", aborted = false }) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.details = details;
    this.requestId = requestId;
    this.aborted = aborted;
  }
}

const FRIENDLY_ERROR_BY_CODE = {
  AUTH_REQUIRED: "Phiên làm việc đã hết hạn hoặc bạn chưa đăng nhập. Vui lòng đăng nhập lại.",
  AUTH_MFA_REQUIRED: "Tài khoản này yêu cầu xác nhận mã xác thực 2 lớp trước khi tiếp tục.",
  CSRF_INVALID: "Phiên bảo mật vừa thay đổi. Vui lòng tải lại trang và thao tác lại.",
  RATE_LIMIT_EXCEEDED: "Bạn thao tác hơi nhanh trong thời gian ngắn. Vui lòng chờ một chút rồi thử lại.",
  FILE_TOO_LARGE: "Tệp tải lên vượt quá giới hạn 10 MB. Vui lòng chọn tệp nhẹ hơn.",
};

export async function ensureCsrfToken() {
  const { csrfToken, user } = getState();
  if (csrfToken) return csrfToken;
  if (!user) return null;
  try {
    const me = await apiRequest("/api/v1/auth/me", { method: "GET" });
    if (me && me.csrf_token) {
      setAuth(me);
      return me.csrf_token;
    }
  } catch {
    return null;
  }
  return getState().csrfToken;
}

export async function apiRequest(
  path,
  { method = "GET", body = undefined, isFormData = false, signal = undefined } = {}
) {
  const upperMethod = method.toUpperCase();
  const headers = { Accept: "application/json" };
  const isMutating = upperMethod !== "GET" && upperMethod !== "HEAD" && upperMethod !== "OPTIONS";

  if (isMutating) {
    let { csrfToken } = getState();
    if (!csrfToken && path.startsWith("/api/v1/auth/mfa/")) {
      csrfToken = await ensureCsrfToken();
    }
    if (csrfToken) {
      headers["X-CSRF-Token"] = csrfToken;
    }
  }

  let fetchBody;
  if (body !== undefined) {
    if (isFormData) {
      fetchBody = body;
    } else {
      headers["Content-Type"] = "application/json";
      fetchBody = JSON.stringify(body);
    }
  }

  let resp;
  try {
    resp = await fetch(path, {
      method: upperMethod,
      credentials: "include",
      headers,
      body: fetchBody,
      signal,
    });
  } catch (err) {
    if (err && err.name === "AbortError") {
      throw new ApiClientError({
        status: 0,
        code: "ABORTED",
        message: "Yêu cầu trước đó đã được thay thế.",
        aborted: true,
      });
    }
    throw new ApiClientError({
      status: 0,
      code: "NETWORK_ERROR",
      message: "Không thể kết nối tới máy chủ TuneRight. Vui lòng kiểm tra đường truyền và thử lại.",
    });
  }

  const contentType = resp.headers.get("content-type") || "";
  let data = null;
  if (contentType.includes("application/json")) {
    try {
      data = await resp.json();
    } catch {
      data = null;
    }
  }

  if (!resp.ok) {
    const errObj = data && data.error ? data.error : {};
    const errCode = errObj.code || "REQUEST_FAILED";
    const rawMsg =
      errObj.message ||
      FRIENDLY_ERROR_BY_CODE[errCode] ||
      "Không thể xử lý yêu cầu lúc này. Vui lòng thử lại.";
    const cleanMsg = humanizeText(rawMsg);

    if (resp.status === 401 && errCode === "AUTH_REQUIRED") {
      setAuth(null);
    }

    throw new ApiClientError({
      status: resp.status,
      code: errCode,
      message: cleanMsg,
      details: Array.isArray(errObj.details) ? errObj.details : [],
      requestId: errObj.request_id || "",
    });
  }

  return data;
}

export const api = {
  get: (path, opts = {}) => apiRequest(path, { method: "GET", ...opts }),
  post: (path, body, opts = {}) => apiRequest(path, { method: "POST", body, ...opts }),
  patch: (path, body, opts = {}) => apiRequest(path, { method: "PATCH", body, ...opts }),
  upload: (path, formData, opts = {}) =>
    apiRequest(path, { method: "POST", body: formData, isFormData: true, ...opts }),
};
