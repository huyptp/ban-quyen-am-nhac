/**
 * Authentication & 2FA TOTP Pages:
 * - /khach-hang/dang-nhap (Client Owner Login)
 * - /khach-hang/dang-ky (Client Owner Registration with opt-in Consent & optional Case Link)
 * - /quan-tri/dang-nhap (Internal Staff Login)
 * - /quan-tri/mfa (TOTP 6-Digit Setup & Verification for Admin, Legal, Finance)
 *
 * Security: HttpOnly Cookie + in-memory CSRF token, RAM-only state, no hardcoded passwords.
 */

import { clear, el, icon } from "../dom.js";
import { ROLE_LABELS, labelOf } from "../labels.js";
import { api, ensureCsrfToken } from "../api.js";
import {
  clearLastTriagePhoneLast4,
  getState,
  isInternalRole,
  isStagingMode,
  requiresMfaVerification,
  setAuth,
} from "../state.js";
import { navigate } from "../router.js";
import {
  copyText,
  mountPublicPage,
  renderNotice,
  showToast,
} from "../components/layout.js";

export function renderClientLoginPage() {
  const { user } = getState();
  if (user && user.role === "CLIENT_OWNER") {
    navigate("/khach-hang/ho-so", { replace: true });
    return;
  }

  const errSlot = el("div", { className: "mb-4" });
  const emailInput = el("input", {
    id: "cl-email",
    type: "email",
    className: "form-input",
    placeholder: "email@quancafe.vn",
    autocomplete: "email",
    required: true,
  });
  const pwdInput = el("input", {
    id: "cl-password",
    type: "password",
    className: "form-input",
    placeholder: "Nhập mật khẩu tài khoản",
    autocomplete: "current-password",
    required: true,
  });
  const submitBtn = el("button", {
    type: "submit",
    className: "btn btn-primary btn-full btn-lg",
    text: "Đăng nhập Cổng Chủ quán",
  });
  let submitting = false;

  async function onSubmit(e) {
    e.preventDefault();
    if (submitting) return;
    clear(errSlot);

    const email = emailInput.value.trim();
    const password = pwdInput.value;
    if (!email || !password) {
      errSlot.appendChild(renderNotice("err", "Vui lòng nhập đầy đủ email và mật khẩu để đăng nhập."));
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      errSlot.appendChild(renderNotice("err", "Địa chỉ email chưa đúng định dạng. Vui lòng kiểm tra lại."));
      emailInput.focus();
      return;
    }

    submitting = true;
    submitBtn.disabled = true;
    submitBtn.textContent = "Đang xác thực...";

    try {
      const resp = await api.post("/api/v1/auth/login", {
        email,
        password,
      });
      setAuth(resp);
      showToast("Đăng nhập thành công.", "ok");
      const currentUser = getState().user;
      if (isInternalRole(resp.role)) {
        if (requiresMfaVerification(currentUser)) {
          navigate("/quan-tri/mfa");
        } else {
          navigate("/quan-tri");
        }
      } else {
        navigate("/khach-hang/ho-so");
      }
    } catch (err) {
      errSlot.appendChild(renderNotice("err", err.message || "Email hoặc mật khẩu chưa chính xác."));
    } finally {
      submitting = false;
      submitBtn.disabled = false;
      submitBtn.textContent = "Đăng nhập Cổng Chủ quán";
    }
  }

  const page = el(
    "section",
    { className: "auth-section" },
    el(
      "div",
      { className: "container auth-grid" },
      el(
        "div",
        { className: "panel" },
        el("h1", { className: "text-26", text: "Đăng nhập Cổng Chủ quán" }),
        el("p", {
          className: "text-sm text-muted mt-2 mb-6",
          text: "Theo dõi tiến độ 5 bước, tải giấy tờ trong kho mã hóa riêng tư, xem phiếu phí dịch vụ và quản lý quyền dữ liệu cá nhân.",
        }),
        errSlot,
        el(
          "form",
          { className: "flex-col gap-4", novalidate: true, on: { submit: onSubmit } },
          el(
            "div",
            { className: "form-group" },
            el("label", { for: "cl-email", className: "form-label", text: "Email đăng ký" }),
            emailInput
          ),
          el(
            "div",
            { className: "form-group" },
            el("label", { for: "cl-password", className: "form-label", text: "Mật khẩu" }),
            pwdInput
          ),
          submitBtn
        ),
        el(
          "div",
          { className: "mt-6 pt-4 border-t-line" },
          el(
            "p",
            { className: "text-sm text-muted" },
            document.createTextNode("Chưa có tài khoản Chủ quán? "),
            el("a", { href: "/khach-hang/dang-ky", className: "fw-700", text: "Tạo tài khoản mới" })
          ),
          el(
            "p",
            { className: "text-sm text-muted mt-2" },
            document.createTextNode("Chỉ cần xem nhanh bước hồ sơ mà không đăng nhập? "),
            el("a", { href: "/tra-cuu-ho-so", className: "fw-600", text: "Dùng Tra cứu nhanh" })
          )
        )
      ),
      el(
        "aside",
        { className: "panel-dark flex-col gap-4-5" },
        el("h2", { className: "text-on-dark text-20", text: "Không gian hồ sơ riêng tư của quán" }),
        el(
          "ul",
          { className: "checklist-list" },
          el(
            "li",
            { className: "checklist-item text-on-dark-soft" },
            icon("lock", 16),
            el("span", { text: "Chỉ đúng tài khoản Chủ quán mới xem được hồ sơ, danh sách bài hát và giấy tờ đã tải lên." })
          ),
          el(
            "li",
            { className: "checklist-item text-on-dark-soft" },
            icon("shieldCheck", 16),
            el("span", { text: "Phiên đăng nhập bảo vệ bằng Cookie an toàn, tự động khóa tạm 15 phút nếu nhập sai 5 lần liên tiếp." })
          ),
          el(
            "li",
            { className: "checklist-item text-on-dark-soft" },
            icon("file", 16),
            el("span", { text: "Bạn luôn có quyền đơn phương thu hồi Giấy ủy quyền bất cứ lúc nào theo Bộ luật Dân sự 2015." })
          )
        ),
        isStagingMode()
          ? el(
              "div",
              { className: "panel-dark-inset" },
              el("strong", { text: "Môi trường chạy thử" }),
              document.createTextNode(
                "Bạn có thể tạo tài khoản Chủ quán mới hoặc đăng nhập bằng tài khoản thử nghiệm được cấp (ví dụ client.demo@tuneright.local)."
              )
            )
          : null,
        el(
          "div",
          { className: "pt-3 border-t-dark" },
          el("a", {
            href: "/quan-tri/dang-nhap",
            className: "text-on-dark-link text-sm no-underline",
            text: "Nhân sự nội bộ TuneRight? Chuyển sang Cổng Quản trị →",
          })
        )
      )
    )
  );

  mountPublicPage("/khach-hang/dang-nhap", page, "Đăng nhập Cổng Chủ quán");
}

export function renderClientRegisterPage({ query }) {
  const { user, lastTriageResult, lastTriagePhoneLast4 } = getState();
  if (user && user.role === "CLIENT_OWNER") {
    navigate("/khach-hang/ho-so", { replace: true });
    return;
  }

  // Only accept case_code from URL query; NEVER read phone_last4 from URL (AUTH-06)
  const preCaseCode = query.get("case_code") || lastTriageResult?.case_code || "";
  const prePhoneLast4 =
    preCaseCode && lastTriageResult?.case_code === preCaseCode ? lastTriagePhoneLast4 || "" : "";
  const errSlot = el("div", { className: "mb-4" });

  const nameInput = el("input", {
    id: "reg-name",
    type: "text",
    className: "form-input",
    placeholder: "Ví dụ: Nguyễn Minh An",
    required: true,
    maxLength: "120",
  });
  const emailInput = el("input", {
    id: "reg-email",
    type: "email",
    className: "form-input",
    placeholder: "email@quancafe.vn",
    required: true,
    maxLength: "160",
  });
  const phoneInput = el("input", {
    id: "reg-phone",
    type: "tel",
    className: "form-input mono",
    placeholder: "0909 123 456",
    maxLength: "24",
  });
  const pwdInput = el("input", {
    id: "reg-pwd",
    type: "password",
    className: "form-input",
    placeholder: "Ít nhất 10 ký tự gồm chữ hoa, chữ thường và chữ số",
    required: true,
    minLength: "10",
    maxLength: "128",
  });
  const linkCodeInput = el("input", {
    id: "reg-link-code",
    type: "text",
    className: "form-input mono",
    placeholder: "TR-202612-XXXX (tùy chọn)",
    value: preCaseCode,
    maxLength: "32",
  });
  const last4Input = el("input", {
    id: "reg-last4",
    type: "text",
    className: "form-input mono",
    placeholder: "4 số cuối điện thoại khi gửi sàng lọc",
    value: prePhoneLast4,
    maxLength: "16",
  });

  // Strictly UNCHECKED by default (PDPL Law 2025)
  const consentCb = el("input", {
    id: "reg-consent",
    type: "checkbox",
    checked: false,
  });

  const submitBtn = el("button", {
    type: "submit",
    className: "btn btn-locked btn-full btn-lg",
    disabled: true,
    text: "Tạo tài khoản — Cần đánh dấu đồng ý",
  });

  let submitting = false;

  function syncConsent() {
    submitBtn.disabled = !consentCb.checked || submitting;
    submitBtn.className = consentCb.checked
      ? "btn btn-primary btn-full btn-lg"
      : "btn btn-locked btn-full btn-lg";
    submitBtn.textContent = submitting
      ? "Đang khởi tạo tài khoản..."
      : consentCb.checked
        ? "Tạo tài khoản Chủ quán →"
        : "Tạo tài khoản — Cần đánh dấu đồng ý";
  }
  consentCb.addEventListener("change", syncConsent);

  async function onSubmit(e) {
    e.preventDefault();
    if (submitting) return;
    clear(errSlot);

    const fullName = nameInput.value.trim();
    const email = emailInput.value.trim();
    const password = pwdInput.value;

    if (!fullName) {
      errSlot.appendChild(renderNotice("err", "Vui lòng nhập họ tên chủ quán."));
      nameInput.focus();
      return;
    }
    if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      errSlot.appendChild(renderNotice("err", "Vui lòng nhập địa chỉ email hợp lệ."));
      emailInput.focus();
      return;
    }
    if (password.length < 10) {
      errSlot.appendChild(renderNotice("err", "Mật khẩu cần tối thiểu 10 ký tự gồm chữ hoa, chữ thường và chữ số."));
      pwdInput.focus();
      return;
    }
    if (!consentCb.checked) {
      errSlot.appendChild(renderNotice("err", "Vui lòng đánh dấu đồng ý Chính sách bảo vệ dữ liệu cá nhân."));
      return;
    }

    submitting = true;
    syncConsent();

    try {
      const resp = await api.post("/api/v1/auth/register", {
        full_name: fullName,
        email,
        phone: phoneInput.value.trim() || null,
        password,
        consent_account: true,
        policy_version: "v1.0",
        link_case_code: linkCodeInput.value.trim() || null,
        phone_last4: last4Input.value.trim() || null,
      });
      setAuth(resp);
      clearLastTriagePhoneLast4();
      showToast(
        resp.linked_case_code
          ? `Đã tạo tài khoản và liên kết thành công hồ sơ ${resp.linked_case_code}.`
          : "Đã tạo tài khoản Chủ quán thành công.",
        "ok"
      );
      navigate("/khach-hang/ho-so");
    } catch (err) {
      submitting = false;
      errSlot.appendChild(renderNotice("err", err.message || "Không thể tạo tài khoản. Vui lòng kiểm tra lại thông tin."));
      syncConsent();
    }
  }

  const page = el(
    "section",
    { className: "auth-section" },
    el(
      "div",
      { className: "container max-w-680" },
      el(
        "div",
        { className: "panel" },
        el("h1", { className: "text-26", text: "Tạo tài khoản Chủ quán" }),
        el("p", {
          className: "text-sm text-muted mt-2 mb-6",
          text: "Tạo tài khoản miễn phí để theo dõi quy trình 5 bước, tải lên giấy tờ được mã hóa riêng tư và quản lý đầy đủ quyền dữ liệu cá nhân.",
        }),
        errSlot,
        el(
          "form",
          { className: "flex-col gap-4", novalidate: true, on: { submit: onSubmit } },
          el(
            "div",
            { className: "form-grid-2" },
            el(
              "div",
              { className: "form-group" },
              el("label", { for: "reg-name", className: "form-label" }, "Họ tên chủ quán", el("span", { className: "form-req", text: "*" })),
              nameInput
            ),
            el(
              "div",
              { className: "form-group" },
              el("label", { for: "reg-phone", className: "form-label", text: "Số điện thoại / Zalo" }),
              phoneInput
            )
          ),
          el(
            "div",
            { className: "form-group" },
            el("label", { for: "reg-email", className: "form-label" }, "Email đăng nhập", el("span", { className: "form-req", text: "*" })),
            emailInput
          ),
          el(
            "div",
            { className: "form-group" },
            el("label", { for: "reg-pwd", className: "form-label" }, "Mật khẩu bảo mật", el("span", { className: "form-req", text: "*" })),
            pwdInput,
            el("span", {
              className: "form-hint",
              text: "Tối thiểu 10 ký tự, có ít nhất 1 chữ hoa, 1 chữ thường và 1 chữ số (khuyến khích thêm ký tự đặc biệt).",
            })
          ),
          el(
            "div",
            { className: "panel-studio p-3-5" },
            el("div", { className: "fw-700 text-sm text-night mb-2", text: "Gắn sẵn hồ sơ sàng lọc đã gửi (tùy chọn)" }),
            el(
              "div",
              { className: "form-grid-2" },
              el(
                "div",
                { className: "form-group" },
                el("label", { for: "reg-link-code", className: "form-label", text: "Mã hồ sơ TR-..." }),
                linkCodeInput
              ),
              el(
                "div",
                { className: "form-group" },
                el("label", { for: "reg-last4", className: "form-label", text: "4 số cuối điện thoại" }),
                last4Input
              )
            )
          ),
          el(
            "div",
            { className: "consent-box mt-1" },
            el(
              "div",
              { className: "consent-box-head" },
              el("span", { className: "fw-700 text-sm text-night", text: "Đồng ý tạo tài khoản & bảo vệ dữ liệu" }),
              el("span", { className: "badge badge-err", text: "Mặc định không đánh dấu sẵn" })
            ),
            el(
              "label",
              { className: "consent-check-label", for: "reg-consent" },
              consentCb,
              el(
                "span",
                {},
                el("strong", { className: "text-err", text: "Bắt buộc: " }),
                document.createTextNode("Tôi đồng ý tạo tài khoản Cổng Chủ quán và xử lý thông tin tài khoản theo "),
                el("a", { href: "/phap-ly/chinh-sach-bao-ve-du-lieu", text: "Chính sách bảo vệ dữ liệu cá nhân" }),
                document.createTextNode(" và "),
                el("a", { href: "/phap-ly/dieu-kien-giao-dich", text: "Điều kiện giao dịch chung" }),
                document.createTextNode(".")
              )
            )
          ),
          submitBtn
        ),
        el(
          "p",
          { className: "text-sm text-muted mt-4" },
          document.createTextNode("Đã có tài khoản? "),
          el("a", { href: "/khach-hang/dang-nhap", className: "fw-700", text: "Đăng nhập ngay" })
        )
      )
    )
  );

  mountPublicPage("/khach-hang/dang-ky", page, "Tạo tài khoản Chủ quán");
}

export function renderAdminLoginPage() {
  const { user } = getState();
  if (user && isInternalRole(user.role)) {
    if (requiresMfaVerification(user)) {
      navigate("/quan-tri/mfa", { replace: true });
    } else {
      navigate("/quan-tri", { replace: true });
    }
    return;
  }

  const errSlot = el("div", { className: "mb-4" });
  const emailInput = el("input", {
    id: "adm-email",
    type: "email",
    className: "form-input",
    placeholder: "nhansu@tuneright.local",
    autocomplete: "email",
    required: true,
  });
  const pwdInput = el("input", {
    id: "adm-pwd",
    type: "password",
    className: "form-input",
    placeholder: "Nhập mật khẩu nội bộ",
    autocomplete: "current-password",
    required: true,
  });
  const submitBtn = el("button", {
    type: "submit",
    className: "btn btn-primary btn-full btn-lg",
    text: "Đăng nhập Cổng Nội bộ",
  });
  let submitting = false;

  async function onSubmit(e) {
    e.preventDefault();
    if (submitting) return;
    clear(errSlot);

    const email = emailInput.value.trim();
    const password = pwdInput.value;
    if (!email || !password) {
      errSlot.appendChild(renderNotice("err", "Vui lòng nhập đầy đủ email nhân sự và mật khẩu."));
      return;
    }

    submitting = true;
    submitBtn.disabled = true;
    submitBtn.textContent = "Đang xác thực nhân sự...";

    try {
      const resp = await api.post("/api/v1/auth/login", {
        email,
        password,
      });
      setAuth(resp);
      if (!isInternalRole(resp.role)) {
        showToast("Tài khoản Chủ quán được chuyển về Cổng Chủ quán.", "info");
        navigate("/khach-hang/ho-so");
        return;
      }
      if (requiresMfaVerification(getState().user)) {
        showToast("Vui lòng hoàn tất xác thực 2 lớp trước khi vào làm việc.", "info");
        navigate("/quan-tri/mfa");
      } else {
        showToast("Đăng nhập Cổng Quản trị thành công.", "ok");
        navigate("/quan-tri");
      }
    } catch (err) {
      errSlot.appendChild(renderNotice("err", err.message || "Thông tin đăng nhập nội bộ không chính xác."));
    } finally {
      submitting = false;
      submitBtn.disabled = false;
      submitBtn.textContent = "Đăng nhập Cổng Nội bộ";
    }
  }

  const page = el(
    "section",
    { className: "auth-section" },
    el(
      "div",
      { className: "container auth-grid" },
      el(
        "div",
        { className: "panel" },
        el("span", { className: "badge badge-neutral mb-3", text: "Khu vực dành riêng cho đội 9 thành viên · 6 bộ phận" }),
        el("h1", { className: "text-26", text: "Đăng nhập Cổng Quản trị Nội bộ" }),
        el("p", {
          className: "text-sm text-muted mt-2 mb-6",
          text: "Bộ phận Quản trị viên, Pháp lý và Kế toán bắt buộc nhập mã xác thực 2 lớp sau bước mật khẩu.",
        }),
        errSlot,
        el(
          "form",
          { className: "flex-col gap-4", novalidate: true, on: { submit: onSubmit } },
          el(
            "div",
            { className: "form-group" },
            el("label", { for: "adm-email", className: "form-label", text: "Email nhân sự" }),
            emailInput
          ),
          el(
            "div",
            { className: "form-group" },
            el("label", { for: "adm-pwd", className: "form-label", text: "Mật khẩu" }),
            pwdInput
          ),
          submitBtn
        )
      ),
      el(
        "aside",
        { className: "panel-dark flex-col gap-3-5" },
        el("h2", { className: "text-on-dark text-19", text: "Nguyên tắc phân quyền 6 bộ phận" }),
        el("p", {
          className: "text-sm text-on-dark-muted",
          text: "Mỗi tài khoản chỉ nhìn thấy đúng dữ liệu phục vụ công việc của mình. Toàn bộ thao tác nhạy cảm và lượt mở tệp gốc đều được ghi vào Nhật ký kiểm toán chỉ đọc.",
        }),
        el(
          "ul",
          { className: "checklist-list" },
          el("li", { className: "checklist-item text-on-dark-soft" }, icon("key", 15), el("span", { text: "Quản trị viên, Pháp lý, Kế toán: bắt buộc xác thực 2 lớp 6 chữ số." })),
          el("li", { className: "checklist-item text-on-dark-soft" }, icon("shieldCheck", 15), el("span", { text: "Chỉ Bộ phận Pháp lý có quyền thẩm định 6 tiêu chí và phê duyệt Giấy ủy quyền." })),
          el("li", { className: "checklist-item text-on-dark-soft" }, icon("lock", 15), el("span", { text: "Kinh doanh, Kế toán và CSKH bị chặn xem bản chụp CCCD và Giấy ủy quyền." }))
        ),
        isStagingMode()
          ? el(
              "div",
              { className: "panel-dark-inset" },
              el("strong", { text: "Môi trường chạy thử nội bộ" }),
              document.createTextNode(
                "Vui lòng sử dụng tài khoản nhân sự nội bộ và mã xác thực 2 lớp do Quản trị viên cấp phát."
              )
            )
          : null
      )
    )
  );

  mountPublicPage("/quan-tri/dang-nhap", page, "Đăng nhập Cổng Nội bộ");
}

export function renderAdminMfaPage() {
  const { user, mfaSetupRequired } = getState();
  if (!user || !isInternalRole(user.role)) {
    navigate("/quan-tri/dang-nhap", { replace: true });
    return;
  }
  if (!requiresMfaVerification(user)) {
    navigate("/quan-tri", { replace: true });
    return;
  }

  // Strictly permit initial TOTP setup ONLY when backend explicitly flags mfa_setup_required && !user.mfa_enabled (EV-01 / AUTH-01)
  const allowFirstTimeSetup = Boolean(mfaSetupRequired && !user.mfa_enabled);
  let verifying = false;

  const errSlot = el("div", { className: "mb-4" });
  const setupSlot = el("div", { className: "mb-4" });

  const codeInput = el("input", {
    id: "mfa-code",
    type: "text",
    inputmode: "numeric",
    pattern: "[0-9]{6}",
    maxLength: "6",
    className: "form-input mono otp-input",
    placeholder: "000000",
    autocomplete: "one-time-code",
    required: true,
  });

  const verifyBtn = el("button", {
    type: "submit",
    className: "btn btn-primary btn-full btn-lg",
    text: "Xác nhận mã 2 lớp & Vào làm việc",
  });

  async function requestSetupSecret() {
    if (!allowFirstTimeSetup) return;
    clear(errSlot);
    clear(setupSlot);
    setupSlot.appendChild(el("p", { className: "text-sm text-muted", text: "Đang khởi tạo khóa xác thực 2 lớp lần đầu..." }));
    try {
      await ensureCsrfToken();
      const data = await api.post("/api/v1/auth/mfa/setup");
      clear(setupSlot);
      setupSlot.appendChild(
        el(
          "div",
          { className: "panel-studio flex-col gap-2-5" },
          el("div", { className: "fw-700 text-sm text-night", text: "Thiết lập ứng dụng xác thực lần đầu (Google Authenticator / Authy)" }),
          el("p", { className: "text-xs text-muted", text: data.note_vi }),
          el(
            "div",
            { className: "zalo-copy-row" },
            el("span", { className: "zalo-copy-text", text: data.manual_secret }),
            el(
              "button",
              {
                type: "button",
                className: "btn btn-sm btn-outline",
                on: {
                  click: async () => {
                    await copyText(data.manual_secret);
                    showToast("Đã chép khóa thiết lập 2 lớp.", "ok");
                  },
                },
              },
              icon("copy", 14),
              el("span", { text: "Chép khóa" })
            )
          ),
          el("div", { className: "text-xs text-muted mono break-all", text: data.otpauth_uri })
        )
      );
    } catch (err) {
      clear(setupSlot);
      errSlot.appendChild(renderNotice("err", err.message || "Không thể khởi tạo khóa xác thực 2 lớp."));
    }
  }

  async function onVerify(e) {
    e.preventDefault();
    if (verifying) return;
    clear(errSlot);

    const code = codeInput.value.trim();
    if (!/^[0-9]{6}$/.test(code)) {
      errSlot.appendChild(renderNotice("err", "Vui lòng nhập đủ 6 chữ số từ ứng dụng xác thực."));
      codeInput.focus();
      return;
    }

    verifying = true;
    verifyBtn.disabled = true;
    verifyBtn.textContent = "Đang kiểm tra mã 6 số...";
    try {
      await ensureCsrfToken();
      const resp = await api.post("/api/v1/auth/mfa/verify", {
        code,
      });
      setAuth({
        ...resp,
        mfa_enforced: user.mfa_enforced,
        mfa_enabled: true,
        mfa_setup_required: false,
      });
      showToast("Xác thực 2 lớp thành công. Phiên làm việc đã được nâng cấp bảo mật.", "ok");
      navigate("/quan-tri");
    } catch (err) {
      errSlot.appendChild(renderNotice("err", err.message || "Mã xác thực 6 số chưa đúng hoặc đã hết hạn."));
    } finally {
      verifying = false;
      verifyBtn.disabled = false;
      verifyBtn.textContent = "Xác nhận mã 2 lớp & Vào làm việc";
    }
  }

  const bottomAction = allowFirstTimeSetup
    ? el("button", {
        type: "button",
        className: "btn btn-sm btn-outline",
        text: "Tải lại khóa thiết lập lần đầu",
        on: { click: requestSetupSecret },
      })
    : el("span", {
        className: "text-xs text-muted",
        text: "Mất thiết bị xác thực? Liên hệ Quản trị viên để hỗ trợ đặt lại an toàn.",
      });

  const page = el(
    "section",
    { className: "auth-section" },
    el(
      "div",
      { className: "container max-w-540" },
      el(
        "div",
        { className: "panel" },
        el(
          "div",
          { className: "flex items-center justify-between gap-2 flex-wrap mb-3" },
          el("span", { className: "badge badge-info", text: labelOf(ROLE_LABELS, user.role) }),
          el("span", { className: "text-xs text-muted", text: user.email_masked })
        ),
        el("h1", { className: "text-24", text: "Xác thực 2 lớp bắt buộc" }),
        el("p", {
          className: "text-sm text-muted mt-2 mb-5",
          text: allowFirstTimeSetup
            ? "Quét hoặc nhập khóa thiết lập lần đầu vào ứng dụng xác thực, sau đó nhập mã 6 chữ số để hoàn tất."
            : "Tài khoản đã kích hoạt xác thực 2 lớp. Nhập mã 6 chữ số từ ứng dụng xác thực để mở khóa phiên làm việc.",
        }),
        errSlot,
        setupSlot,
        el(
          "form",
          { className: "flex-col gap-4", novalidate: true, on: { submit: onVerify } },
          el(
            "div",
            { className: "form-group" },
            el("label", { for: "mfa-code", className: "form-label", text: "Mã xác thực 6 chữ số" }),
            codeInput
          ),
          verifyBtn
        ),
        el(
          "div",
          { className: "flex items-center justify-between gap-3 flex-wrap mt-5 pt-3-5 border-t-line" },
          bottomAction,
          el("a", { href: "/", className: "text-xs text-muted", text: "Về trang chủ" })
        )
      )
    )
  );

  mountPublicPage("/quan-tri/mfa", page, "Xác thực 2 lớp nội bộ");
  if (allowFirstTimeSetup) {
    requestSetupSecret();
  }
}
