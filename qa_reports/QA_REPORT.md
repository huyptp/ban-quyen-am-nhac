# Báo cáo Kiểm thử Chất lượng Phần mềm (QA Report)

## 1. Thông tin tổng quan (Metadata)

| Hạng mục | Giá trị |
| :--- | :--- |
| **Dự án mục tiêu (Target)** | `d:\Antigravity\Âm nhạc\tuneright` (TuneRight Vietnam) |
| **Thời điểm kiểm thử (UTC)** | `2026-12-03T05:14:44Z` |
| **Đợt kiểm thử & Trọng tâm (Focus)** | **QA Round 2 Re-Verification** — Tái kiểm chứng toàn diện 15 hạng mục khắc phục từ Round 1 (Auth/MFA/CSRF, Signed Downloads, Webhooks, State Machines, Input Validation, RBAC/Session Revocation, Rate Limit/Proxy IP, Production Fail-Fast, Case Linking, Vercel/Seed, Compensating Cleanup/DSAR/WORM, CSV/DOCX/Cache, Frontend SPA, Pytest 126 tests & Ruff) |
| **Trạng thái tổng thể (Overall Status)** | `PASS_WITH_WARNINGS` *(0 Critical / 0 High / 0 Medium — đạt điều kiện kiểm thử tự động & bảo mật cốt lõi, còn 5 điểm `Low` cần hoàn thiện nhẹ)* |
| **Thống kê theo mức độ (Severity Counts)** | **Critical:** `0` · **High:** `0` · **Medium:** `0` · **Low:** `5` · **Info:** `0` *(đã gộp 2 ghi nhận `EV-R2-04` và `IF-R2-01` vào `AUTH-R2-02` do cùng nguyên nhân gốc)* |
| **Bản sao lưu báo cáo trước (Backup)** | `d:\Antigravity\Âm nhạc\tuneright\qa_reports\backup\QA_REPORT_20261203_121510.md` |

---

## 2. Tóm tắt điều hành & Tổng quan Kiến trúc (Executive Summary & Architectural Surface)

### 2.1. Kết luận điều hành

Đợt tái kiểm thử **QA Round 2** đối với dự án **TuneRight Vietnam** (`d:\Antigravity\Âm nhạc\tuneright`) đã được thực hiện độc lập trên toàn bộ 4 lớp kiến trúc (Frontend SPA + Vercel Edge, FastAPI Security & 8 Router Modules, 3 Domain Services, và 4-Store Isolated Database + Storage Backends) ở chế độ chỉ đọc mã nguồn:

- **Xác minh khắc phục Round 1:** Tất cả **14 nhóm lỗi kỹ thuật** từ Round 1 (mục 1–14 trong phạm vi tái kiểm thử) đều đã được xác nhận triển khai khắc phục đúng đắn trong mã nguồn và cấu hình.
- **Kiểm thử tự động & Phân tích tĩnh (Mục 15):** Bộ kiểm thử hợp nhất gồm **126/126 test cases** (`tests/api` + `services/*/tests`) chạy bằng `.venv\Scripts\python.exe -m pytest -q` đã **PASS 100%** (0 lỗi, 1 cảnh báo `StarletteDeprecationWarning` từ `httpx`), và công cụ phân tích tĩnh `ruff check api apps packages tests services` (bao gồm các quy tắc bảo mật Bandit `S`) đạt **All checks passed!**.
- **Rủi ro tồn đọng:** Không ghi nhận bất kỳ lỗ hổng `Critical`, `High`, hay `Medium` nào. Chỉ phát hiện **5 điểm `Low`** mang tính biên dữ liệu và hoàn thiện trải nghiệm (reset bộ đếm lockout hết hạn trong `/mfa/verify`, bắt `IntegrityError -> 409` khi admin tạo user trùng email đồng thời, bổ sung `max_length=1000` cho `scope_summary` khi upload POA, strip + `min_length=1` cho `WithdrawConsentRequest.policy_version`, và chưa có màn hình thử thách TOTP phía Client Portal nếu `CLIENT_OWNER` tự bật MFA qua API).

### 2.2. Bảng đối chiếu xác minh 15 hạng mục Round 1 → Round 2

| STT | Hạng mục tái kiểm thử (QA Focus Area) | Trạng thái | Tóm tắt bằng chứng kiểm chứng (Pha 1–4) |
| :-: | :--- | :---: | :--- |
| **1** | **EV-01 / AUTH-01 / IF-01:** MFA TOTP setup chặn session đã enroll chưa verify; dùng `pending_mfa_secret_enc`; CSRF bắt buộc trên `/mfa/setup` & `/mfa/verify`; `auth.js` gửi CSRF & không reset MFA đang hoạt động | **PASS** | Đã xác nhận trong `apps/api/routers/auth.py`, `apps/api/security/totp.py`, `apps/api/security/deps.py`, `apps/web/js/pages/auth.js` (`rotate_session_for_mfa()`, chống replay nguyên tử, chặn session đã enroll chưa verify với mã `403`). |
| **2** | **EV-02 / IF-04 / AUTH-07:** Header `Content-Disposition` chuẩn RFC 5987 Unicode cho tên file tiếng Việt; signed download token dùng 1 lần nguyên tử; kiểm tra session/active user + ghi `ip_hash` vào audit | **PASS** | Đã xác nhận trong `apps/api/routers/client_portal.py` (`download_signed_document`): cập nhật `WHERE used_at IS NULL` nguyên tử, kiểm tra lại `is_active`, RBAC/POA tại thời điểm tải, giới hạn TTL `<= 300s`, ghi `ip_hash` vào WORM audit. |
| **3** | **EV-03 / IF-03:** Webhook thanh toán schema Pydantic chặt (`StrictInt`), giới hạn body 64KB, kiểm tra `status == PAID`, xử lý race `IntegrityError`, trả `409` khi hóa đơn đã hoàn tiền/hủy | **PASS** | Đã xác nhận trong `apps/api/routers/webhooks.py` và `apps/api/adapters/payment_adapter.py`: xác thực HMAC-SHA256, giới hạn streaming 64KB, schema chặt, chặn trạng thái không thể thanh toán (`409`), bắt `IntegrityError`. |
| **4** | **EV-04 / IF-06 / EV-12:** State machine chặt chẽ cho Invoice / Refund / POA / DSAR / `ON_HOLD`; từ chối hoàn tiền khôi phục đúng trạng thái hồ sơ | **PASS** | Đã xác nhận trong `apps/api/routers/admin_ops.py`, `apps/api/routers/client_portal.py`, `packages/shared/constants.py`: kiểm soát chuyển trạng thái hợp lệ, khôi phục trạng thái case khi refund bị từ chối, 2 chữ ký DSAR (`LEGAL_RISK` → `ADMIN_COORDINATOR`). |
| **5** | **EV-05 / EV-08 / EV-11:** Cắt khoảng trắng (whitespace trimming), kiểm tra chặt email / số điện thoại / giới hạn ngày thực tế (`2000–2100` / `2020–2100`) | **PASS** | Đã xác nhận trên `auth.py`, `triage.py`, `estimator.py`, `admin_ops.py` *(còn 2 điểm biên nhỏ `EV-R2-02` và `EV-R2-03` ở mức `Low`)*. |
| **6** | **EV-06 / AUTH-02 / IF-02 / AUTH-08 / AUTH-09:** Nâng/đổi role thu hồi toàn bộ session; đăng nhập mật khẩu luôn giữ `mfa_verified=False`; tôn trọng MFA tự nguyện | **PASS** | `admin_update_internal_user` thu hồi session ngay khi đổi role hoặc vô hiệu hóa tài khoản; `login()` luôn đặt `mfa_verified=False`; `require_authenticated()` kiểm tra cả `mfa_enforced` lẫn `mfa_enabled` *(còn ghi nhận UI client `AUTH-R2-02` mức `Low`)*. |
| **7** | **EV-07 / AUTH-04 / IF-08:** Chỉ lấy IP từ trusted proxy (chống giả mạo XFF bên trái), `RateLimiter` có giới hạn bộ nhớ (`MAX_BUCKETS=10_000`) + Upstash Redis, khóa TOTP 5 lần sai | **PASS** | `get_client_ip` và `RateLimiter` (`apps/api/security/rate_limit.py`) hoạt động đúng; khóa TOTP 5 lần sai/15 phút kèm thu hồi pre-MFA session *(còn 1 điểm biên hết hạn khóa `AUTH-R2-01` mức `Low`)*. |
| **8** | **AUTH-05:** Chặn `pay-simulate` ở môi trường `production` (fail-fast) và không cho phép secret tĩnh ở `staging`/`production` | **PASS** | `apps/api/config.py` kiểm tra startup invariants fail-fast cho `staging`/`production`; `pay-simulate` trả `403` trên production. |
| **9** | **RBAC-01:** Cô lập theo chiều ngang (horizontal isolation) trên admin leads / cases / finance | **PASS** | `apps/api/security/rbac.py` & `admin_ops.py` lọc theo phân công cho `CASE_OPERATOR`/`SALES_ADVISOR`, ẩn setlist/checklist và lọc `FINANCE_AUDIT_ACTIONS` cho `FINANCE_ACCOUNTING`, che PII theo ma trận C4. |
| **10** | **AUTH-06:** Liên kết hồ sơ bằng `email_hmac + phone_last4_hmac` và không truyền `phone_last4` qua URL | **PASS** | `POST /api/v1/cases/quick-lookup` và quy trình đăng ký dùng dual-HMAC check, phương thức `POST` không lộ `phone_last4` trên URL query. |
| **11** | **IF-05 / EV-09:** Seed dữ liệu qua `StorageBackend`; cấu hình `vercel.json` rewrite chính xác `/khach-hang` & `/quan-tri` cùng header edge `no-store` | **PASS** | `packages/database/seed.py` tiêm `StorageBackend` (chỉ chạy `local`/`staging`); `vercel.json` khớp chính xác `/khach-hang` và `/quan-tri` với header bảo mật và `Cache-Control: no-store`. |
| **12** | **IF-07 / AUTH-10 / IF-09:** Dọn dẹp bù trừ (compensating cleanup) khi lỗi; DSAR xóa thu hồi session & ẩn danh email; chuỗi băm WORM gồm `case_id + ip_hash` | **PASS** | Đã xác nhận trong `client_portal.py`, `admin_ops.py`, `packages/database/models_audit.py` (`AuditLogWriter` + trigger PostgreSQL chặn `UPDATE`/`DELETE`). |
| **13** | **EV-13 / IF-10:** Chặn công thức CSV (`;`, NBSP, đa dòng), kiểm tra zip-bomb DOCX theo luồng khi giả mạo `Content-Length`, cache `VercelBlob` có giới hạn | **PASS** | Đã xác nhận trong `services/document_vault/vault.py` và `services/document_vault/storage.py` (streaming size check + bounded LRU cache). |
| **14** | **EV-10 / EV-14 / EV-15 / IF-11 / IF-12:** Widget Turnstile, sửa vòng lặp markdown tuyến tính, bắt `URIError` trong router, đầy đủ trường VietQR, truy vấn Finance có giới hạn | **PASS** | Đã xác nhận trong `apps/web/js/pages/triage.js`, `markdown.js`, `router.js`, `client_portal.js`, `admin_ops.js`. |
| **15** | Chạy toàn bộ `pytest` (126 tests: `tests/api` + `services`) & `ruff check` bằng `tuneright/.venv/Scripts/python.exe` | **PASS** | `pytest -q`: **126 passed** (26.04s, exit 0); `ruff check`: **All checks passed!** (exit 0). |

### 2.3. Sơ đồ bề mặt kiến trúc đã kiểm thử (Audited Architecture Surface)

```mermaid
flowchart TB
    subgraph ClientEdge["Lớp Giao diện & Edge (Vercel CDN / Browser)"]
        SPA["apps/web (Vanilla ES Modules SPA)"]
        Vercel["vercel.json (Rewrites, Security Headers, no-store)"]
    end

    subgraph APIGateway["Lớp API & Bảo mật Zero-Trust (apps/api)"]
        Entry["api/index.py -> apps/api/main.py"]
        Sec["Security Middleware (RateLimiter, Trusted Proxy IP, CSRF, Origin)"]
        Auth["Auth & RBAC (Argon2id, Session Cookie, PyOTP TOTP, C4 Matrix)"]
        Routers["8 Routers (public, estimator, triage, auth, client_portal, privacy, webhooks, admin_ops)"]
    end

    subgraph DomainEngines["Lớp Nghiệp vụ Chuyên biệt (services/)"]
        CE["cost_estimator (Nghị định 17/2023)"]
        TE["triage_engine (Quy tắc phân loại & checklist)"]
        DV["document_vault (CSV/DOCX/PDF Guard, AES-256-GCM, Local/VercelBlob/VN-S3)"]
    end

    subgraph DataStores["Lớp Dữ liệu Cô lập 4-Store (packages/database)"]
        Core["core_ops (Cases, Leads, Invoices, POA, Knowledge, Legal)"]
        PII["pii_vault (Users, Sessions, PiiProfile, Consents, DSAR)"]
        Doc["doc_meta (Documents, Single-Use SignedDownloadToken)"]
        WORM["worm_audit (Hash-Chained AuditLog: case_id + ip_hash)"]
    end

    SPA --> Vercel --> Entry
    Entry --> Sec --> Auth --> Routers
    Routers --> CE
    Routers --> TE
    Routers --> DV
    Routers --> Core
    Routers --> PII
    Routers --> Doc
    Routers --> WORM
```

---

## 3. Tóm tắt Thực thi Bộ Kiểm thử & Phân tích Tĩnh (Test Execution Summary)

Các lệnh kiểm thử và phân tích tĩnh được thực thi trực tiếp trong thư mục `d:\Antigravity\Âm nhạc\tuneright` bằng môi trường ảo `.venv\Scripts\python.exe` (Python 3.14.7). Lệnh `uvicorn` (dev server entrypoint từ Pha 1) được bỏ qua theo quy chuẩn chỉ chạy kiểm thử không phá hủy.

| STT | Lệnh thực thi | Phạm vi | Exit Code | Kết quả | Ghi chú quan sát |
| :-: | :--- | :--- | :-: | :---: | :--- |
| **1** | `.\\.venv\\Scripts\\python.exe -m pytest -q` | Toàn bộ `tests/api` (6 module tích hợp) + `services/*/tests` | `0` | **PASS** | `126 passed, 1 warning in 26.04s` *(Cảnh báo: `StarletteDeprecationWarning` khuyên nâng cấp `httpx2` cho `TestClient`)* |
| **2** | `.\\.venv\\Scripts\\python.exe -m ruff check api apps packages tests services` | Kiểm tra lint & bảo mật tĩnh (Bandit `S`-rules) toàn dự án | `0` | **PASS** | `All checks passed!` |

---

## 4. Chi tiết Các Phát hiện Lỗi theo Mức độ Ưu tiên (Prioritized Defect Findings)

### 4.1. Critical (Nghiêm trọng) — `0` phát hiện
*Không phát hiện lỗi mức `Critical` trong Round 2.*

### 4.2. High (Cao) — `0` phát hiện
*Không phát hiện lỗi mức `High` trong Round 2.*

### 4.3. Medium (Trung bình) — `0` phát hiện
*Không phát hiện lỗi mức `Medium` trong Round 2.*

### 4.4. Low (Thấp) — `5` phát hiện

> **Lưu ý gộp nhóm (Deduplication):** Các ghi nhận `EV-R2-04` (Pha 2, `Info`), `AUTH-R2-02` (Pha 3, `Low`) và `IF-R2-01` (Pha 4a, `Info`) cùng phản ánh một khoảng trống đồng bộ UI khi `CLIENT_OWNER` bật MFA tự nguyện qua API; báo cáo hợp nhất thành mục **`AUTH-R2-02`** ở mức `Low` để tránh đếm trùng và giữ nguyên đầy đủ mã tham chiếu.

---

#### [AUTH-R2-01] Không reset bộ đếm `failed_mfa_count` sau khi hết hạn khóa trong `/api/v1/auth/mfa/verify`
- **Vị trí:** `apps/api/routers/auth.py:623-636` *(và logic tăng/khóa tại lines 707-720)*
- **Bằng chứng quan sát:** Trong `verify_mfa()`, khi `user.locked_until` tồn tại và `locked_until > now`, hàm trả về `423 AUTH_ACCOUNT_LOCKED`. Tuy nhiên, khác với hàm `login()` (`apps/api/routers/auth.py:414-420`), khi `locked_until <= now` (hết thời gian khóa 15 phút), `verify_mfa()` không reset `user.failed_mfa_count = 0` và `user.locked_until = None`. Tại các dòng 707–720, nếu người dùng nhập sai TOTP trên một pre-MFA session đang mở sẵn, `failed_mfa_count` tăng từ `5` lên `6` (`>= MAX_FAILED_MFA`) và lập tức khóa tài khoản thêm 15 phút ngay ở lần thử sai đầu tiên sau khi hết khóa.
- **Tác động:** Người dùng có pre-MFA session cũ (chưa đăng nhập lại qua `login()`) khi thử lại `/api/v1/auth/mfa/verify` sau 15 phút hết khóa sẽ bị khóa lại ngay lập tức chỉ với 1 lần gõ nhầm mã 6 số thay vì có cửa sổ 5 lần thử mới.
- **Hướng dẫn khắc phục (Code-level Guidance):**
  1. Trong `verify_mfa()` (`apps/api/routers/auth.py`), ngay sau kiểm tra `locked_until > now`, bổ sung nhánh `elif user.locked_until is not None:` để đặt lại `user.failed_mfa_count = 0` và `user.locked_until = None` trước khi kiểm tra mã TOTP (đồng bộ với `login()` tại lines 414–420).
  2. Cân nhắc thu hồi toàn bộ pre-MFA session của user đó khi chạm ngưỡng `MAX_FAILED_MFA` thay vì chỉ thu hồi `old_session`.

---

#### [EV-R2-01] `admin_create_internal_user` không bắt `IntegrityError` -> `409` khi tạo trùng email đồng thời
- **Vị trí:** `apps/api/routers/admin_ops.py:2045-2073`
- **Bằng chứng quan sát:** Hàm `admin_create_internal_user` kiểm tra trùng email bằng `select(User.id).where(User.email_hmac == email_hmac)` rồi gọi `pii_sess.commit()` mà không bọc `try ... except IntegrityError`, trong khi `register_client_owner` (`apps/api/routers/auth.py:255-260`) đã bọc `IntegrityError` và nâng `ApiError(status_code=409, code=ErrorCode.VALIDATION_ERROR, ...)`.
- **Tác động:** Nếu có 2 request `POST /api/v1/admin/users` gửi đồng thời với cùng một email, request thứ hai có thể vượt qua bước pre-check và gặp lỗi `IntegrityError` chưa được xử lý tường minh, trả về mã `500 INTERNAL_SERVER_ERROR` thay vì `409 Conflict`.
- **Hướng dẫn khắc phục (Code-level Guidance):**
  - Bọc khối `pii_sess.add(...)` và `pii_sess.commit()` trong `admin_create_internal_user` bằng `try ... except IntegrityError as exc:` -> `pii_sess.rollback()` và `raise ApiError(status_code=409, code=ErrorCode.VALIDATION_ERROR, message="Email đã tồn tại trong hệ thống.") from exc` tương tự `register_client_owner`.

---

#### [EV-R2-02] Trường `scope_summary` trong form `upload_client_document` thiếu giới hạn `max_length=1000`
- **Vị trí:** `apps/api/routers/client_portal.py:694`
- **Bằng chứng quan sát:** Tham số `scope_summary: str | None = Form(default=None)` trong `upload_client_document` chưa khai báo `max_length=1000` (chỉ strip tại dòng 599 và lưu vào cột `Text`), trong khi `ReviewPoaRequest.scope_summary` tại `apps/api/routers/admin_ops.py:151` đã áp dụng `max_length=1000`.
- **Tác động:** Client có thể gửi chuỗi `scope_summary` quá dài khi tải lên tài liệu POA mà không bị chặn tại biên validation `400`, gây không nhất quán với schema duyệt POA của quản trị viên.
- **Hướng dẫn khắc phục (Code-level Guidance):**
  - Cập nhật khai báo tham số thành `scope_summary: str | None = Form(default=None, max_length=1000)` tại `apps/api/routers/client_portal.py:694`.

---

#### [EV-R2-03] `WithdrawConsentRequest.policy_version` chưa cắt khoảng trắng và thiếu `min_length=1`
- **Vị trí:** `apps/api/routers/privacy.py:34-36`
- **Bằng chứng quan sát:** `WithdrawConsentRequest.policy_version: str = Field(default="v1.0", max_length=20)` không có validator strip khoảng trắng và không đặt `min_length=1` (khác với `RegisterRequest` trong `apps/api/routers/auth.py:86-89` và `TriageSubmitRequest` trong `apps/api/routers/triage.py:95-106`).
- **Tác động:** Request gửi `{"policy_version": "   "}` sẽ lưu chuỗi toàn khoảng trắng vào bảng `ConsentRecord` thay vì bị từ chối với mã `400 VALIDATION_ERROR`.
- **Hướng dẫn khắc phục (Code-level Guidance):**
  - Bổ sung `@field_validator("policy_version", mode="before")` để strip chuỗi đầu vào và đặt `Field(default="v1.0", min_length=1, max_length=20)` trong `WithdrawConsentRequest`.

---

#### [AUTH-R2-02] *(Gộp EV-R2-04 & IF-R2-01)* Giao diện Client Portal chưa có màn hình xác thực MFA nếu `CLIENT_OWNER` tự bật TOTP qua API
- **Vị trí:** `apps/web/js/pages/auth.js:73-82`, `apps/web/js/pages/auth.js:566-575` *(tham chiếu backend `apps/api/routers/auth.py:476,516,529-795` và `apps/api/security/deps.py:301-314`)*
- **Bằng chứng quan sát:** Backend `require_authenticated()` (`deps.py:306-308`) và `login()` (`auth.py:476,516`) đã thực thi MFA tự nguyện cho mọi user có `mfa_enabled=True` (trả về `mfa_required=True, mfa_verified=False` và chặn API nghiệp vụ với `401 AUTH_MFA_REQUIRED`). Tuy nhiên, tại `renderClientLoginPage` (`auth.js:73-82`), mọi tài khoản không phải internal role đều được chuyển thẳng tới `/khach-hang/ho-so` mà không kiểm tra `requiresMfaVerification(currentUser)`; đồng thời `renderAdminMfaPage` (`auth.js:568`) chuyển hướng non-internal role về `/quan-tri/dang-nhap` và router SPA chưa đăng ký route `/khach-hang/mfa`. *(Hiện được giảm nhẹ vì SPA chưa mở UI tự bật MFA cho `CLIENT_OWNER`, nên chỉ phát sinh nếu bật qua API).*
- **Tác động:** Nếu một `CLIENT_OWNER` kích hoạt TOTP qua `/api/v1/auth/mfa/setup` + `/verify`, lần đăng nhập tiếp theo trên SPA `/khach-hang/dang-nhap` sẽ bị đẩy vào `/khach-hang/ho-so` và gặp lỗi `401 AUTH_MFA_REQUIRED` từ `/api/v1/client/cases` do không có giao diện nhập mã TOTP 6 số.
- **Hướng dẫn khắc phục (Code-level Guidance):**
  1. Kiểm tra `requiresMfaVerification(currentUser)` trong `renderClientLoginPage`, `renderClientPortalPage`, và `renderClientPrivacyPage`.
  2. Bổ sung route `/khach-hang/mfa` (hoặc tái sử dụng màn hình nhập TOTP dùng chung cho cả `CLIENT_OWNER` khi `user.mfa_enabled && !user.mfa_verified`) để chuyển hướng về `/khach-hang/ho-so` sau khi xác thực thành công.

---

### 4.5. Info (Thông tin) — `0` phát hiện riêng
*(2 quan sát mức `Info` từ Pha 2 `EV-R2-04` và Pha 4a `IF-R2-01` đã được gộp đầy đủ vào `AUTH-R2-02` ở mục 4.4).*

---

## 5. Lộ trình Khắc phục & Bước tiếp theo (Remediation Roadmap & Next Steps)

TuneRight đã vượt qua toàn bộ các bài kiểm tra trọng yếu của **QA Round 2** với **0 lỗi Critical / High / Medium** và **126/126 test PASS**. Trước hoặc song song với bước đóng gói phát hành **Gate 5.5 (GitHub & Vercel Release Readiness)** và **Gate 6 (Legal Go-Live)**, đội ngũ phát triển nên xử lý nhanh 5 mục `Low` sau:

| Ưu tiên | Mã lỗi | Chủ sở hữu (Owner) | Hành động đề xuất |
| :-: | :--- | :--- | :--- |
| **P1** | `AUTH-R2-01` | `web-backend-core` | Reset `failed_mfa_count = 0` & `locked_until = None` khi `locked_until <= now` trong `verify_mfa()` (`apps/api/routers/auth.py:623-636`) và bổ sung unit test cho kịch bản hết hạn lockout trên session cũ. |
| **P2** | `EV-R2-01` | `web-backend-core` | Bọc `IntegrityError` -> `409 Conflict` trong `admin_create_internal_user` (`apps/api/routers/admin_ops.py:2045-2073`). |
| **P3** | `EV-R2-02` | `web-backend-core` | Thêm `max_length=1000` cho `scope_summary` trong `upload_client_document` (`apps/api/routers/client_portal.py:694`). |
| **P4** | `EV-R2-03` | `web-backend-core` | Thêm validator strip khoảng trắng và `min_length=1` cho `WithdrawConsentRequest.policy_version` (`apps/api/routers/privacy.py:34-36`). |
| **P5** | `AUTH-R2-02` *(EV-R2-04, IF-R2-01)* | `web-frontend-builder` | Bổ sung kiểm tra `requiresMfaVerification` và màn hình/route thử thách TOTP `/khach-hang/mfa` trong `apps/web/js/pages/auth.js` & `app.js` nếu dự định mở tính năng MFA tự nguyện cho `CLIENT_OWNER` trên giao diện. |
| **Verify** | — | `qa-agent-team` | Chạy lại `.venv\Scripts\python.exe -m pytest -q` và `.venv\Scripts\python.exe -m ruff check api apps packages tests services` sau khi chỉnh sửa 5 điểm `Low` trên, sau đó tiến hành **Gate 5.5** (kiểm tra secret, cấu hình biến môi trường Vercel/GitHub CI) và **Gate 6**. |
