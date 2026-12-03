# MÔ HÌNH ĐE DỌA BẢO MẬT (THREAT MODEL — OWASP ASVS LEVEL 2–3), QUY TẮC VERCEL FIREWALL & TIÊU CHÍ KIỂM THỬ PHA 5 — WEBSITE TUNERIGHT (GATE 2)

**Dự án:** TuneRight — Nền tảng Trung gian Hỗ trợ Quy trình Bản quyền Âm nhạc cho F&B & Không gian Acoustic tại Việt Nam  
**Thư mục cô lập dự án:** `d:\Antigravity\Âm nhạc\tuneright\`  
**Mã tài liệu:** `TR-P2-THREAT-MODEL-v1.0`  
**Ngày ban hành:** 02/12/2026  
**Đơn vị soạn thảo:** Agent Pha 2 (`web-security-architect`) — dưới sự điều phối của `web-orchestrator`  
**Tài liệu song hành Gate 2:** `tuneright/docs/architecture/TUNERIGHT_ARCHITECTURE_ERD_API.md` (`TR-P2-ARCH-ERD-API-v1.0`)  
**Tiêu chuẩn áp dụng:** **OWASP ASVS v4.0.3 (Level 2–3)** · **STRIDE Threat Modeling** · **NIST SP 800-207 (Zero Trust)** · **Luật Bảo vệ DLCN 91/2025/QH15** · **Nghị định 53/2022/NĐ-CP**

---

## 1. Tài sản Trọng yếu (Assets) & Ranh giới Tin cậy (Trust Boundaries)

### 1.1. Sơ đồ Ranh giới Tin cậy (Trust Boundaries)

```mermaid
flowchart LR
    subgraph TB0["TB-0: Mạng Công cộng (Untrusted)"]
        CLI["Trình duyệt Khách / Chủ quán / Nhân sự"]
        BOT["Bot / Kẻ tấn công / Webhook giả mạo"]
    end

    subgraph TB1["TB-1: Vành đai Biên (Vercel Edge + WAF)"]
        EDGE["Vercel Firewall (DDoS + Rate Limit + Bot) & CDN (chỉ C1)"]
    end

    subgraph TB2["TB-2: Vùng Thực thi Ứng dụng (Zero Trust API)"]
        API["FastAPI (Auth Cookie + MFA + CSRF + RBAC + Ownership)"]
        DOM["Domain Services (Triage, Estimator, Encrypted Vault)"]
    end

    subgraph TB3["TB-3: Vùng Dữ liệu Cô lập (4 Kho C1-C4)"]
        DB1[("core_ops (C1/C2)")]
        DB2[("pii_vault (C3 - AES-256-GCM)")]
        BLOB[("Private Doc Vault (C4 - UUID.enc)")]
        WORM[("worm_audit (INSERT/SELECT + Hash-Chain)")]
    end

    CLI -->|"TLS 1.3"| EDGE
    BOT -.->|"Chặn / Throttled"| EDGE
    EDGE -->|"/api/v1/* (no-store)"| API
    API --> DOM
    API --> DB1
    API --> DB2
    DOM --> BLOB
    API --> WORM
    DOM --> WORM
```

### 1.2. Danh mục 8 Tài sản Cần Bảo vệ & Tác động Pháp lý Việt Nam

| Mã | Tài sản (Asset) | Phân loại | Rủi ro Pháp lý / Kinh doanh nếu Bị Xâm phạm |
| :---: | :--- | :---: | :--- |
| **A1** | Tệp ảnh CCCD, Giấy ĐKKD, Sơ đồ mặt bằng, Giấy ủy quyền có chữ ký/con dấu | **C4** | Vi phạm **Luật 91/2025/QH15** (phạt tới **3 tỷ VNĐ hoặc 5% doanh thu**; buộc báo Cục A05 trong 72h); rủi ro giả mạo danh tính chủ quán. |
| **A2** | Hồ sơ liên hệ chủ quán (Họ tên, SĐT/Zalo, Email, Địa chỉ quán) & Tài khoản đăng nhập | **C3** | Vi phạm Luật 91/2025/QH15 (cấm mua bán/rò rỉ DLCN); mất uy tín thương hiệu "Am hiểu & Tin cậy". |
| **A3** | Bản ghi Sự đồng ý (`consent_records`) & Phiếu DSAR (`dsar_requests`) | **C3** | Mất bằng chứng hợp pháp chứng minh sự đồng ý opt-in tường minh khi thanh tra theo Luật 91/2025/QH15. |
| **A4** | Trạng thái Giấy ủy quyền (`power_of_attorneys`) & Nút đại diện nộp thay | **C2/C4** | Đại diện nộp hồ sơ khi không có ủy quyền hợp lệ vi phạm **Điều 138, 139, 562–569 BLDS 2015** → giao dịch vô hiệu & bồi thường. |
| **A5** | Phiếu phí dịch vụ (`service_fee_invoices`), Biên lai & Webhook VietQR/VNPay | **C4** | Gian lận xác nhận đã thanh toán, hoàn tiền trái chính sách mốc 5 bước, hoặc hạch toán sai trộn tiền bản quyền vào doanh thu TuneRight. |
| **A6** | Cấu hình Mức lương cơ sở (`base_salary_configs`) & 7 khối Disclaimer khóa cứng (`DISC_*`) | **C1** | Sai lệch công thức Phụ lục II NĐ 17/2023 hoặc mất tuyên bố vai trò trung gian → rủi ro pháp lý bị coi là tự cấp phép/bán quyền trái **Luật SHTT**. |
| **A7** | Nhật ký Kiểm toán Bất biến (`worm_audit.audit_logs`) | **C3/C4** | Không chứng minh được trách nhiệm giải trình (non-repudiation) hoặc không đáp ứng lưu trữ ≥ 24 tháng theo **Điều 26 NĐ 53/2022/NĐ-CP**. |
| **A8** | Khóa mật mã (`KEK`, `BLIND_INDEX_KEY`, `AUDIT_HMAC_KEY`, `SESSION_SECRET`, `PAYMENT_WEBHOOK_HMAC_SECRET`) | **Secret** | Lộ khóa dẫn tới giải mã toàn bộ PII Vault, giả mạo phiên quản trị hoặc làm giả chuỗi Hash-Chain WORM. |

---

## 2. Phân tích Đe dọa STRIDE (18 Kịch bản) Ánh xạ 6 Rủi ro Đặc thù TuneRight

*(Mức độ rủi ro: `Critical` = Chặn phát hành tuyệt đối · `High` = Phải khắc phục trước Go-Live · `Medium` = Kiểm soát phòng ngừa)*

| ID | STRIDE | Rủi ro Gate 0 | Mức độ | Kịch bản Tấn công Cụ thể | Biện pháp Phòng thủ Bắt buộc (Defense-in-Depth) |
| :---: | :---: | :---: | :---: | :--- | :--- |
| **T-01** | `I` (Info Disclosure) | **Rủi ro 1** (Lộ PII & C4) | **Critical** | Kẻ tấn công truy cập trực tiếp URL công khai của tệp ảnh CCCD/ĐKKD/Giấy ủy quyền, hoặc tệp bị lưu trong thư mục tĩnh `apps/web/` / Vercel CDN cache. | Lưu toàn bộ tài liệu C4 vào **Private Document Vault** (Block Public Access, tên tệp `{case_id}/{doc_id}.enc` đã mã hóa AES-256-GCM); chỉ tải qua **Signed URL sống ≤ 300s** với `Cache-Control: no-store` và `Content-Disposition: attachment`. |
| **T-02** | `I` (Info Disclosure) | **Rủi ro 1** (Lộ PII & C4) | **Critical** | Lập trình viên hoặc AI vô tình commit `.env.local`, `.local_db/*.db`, `.local_vault/*` hoặc ảnh CCCD mẫu lên GitHub public/private. | `.gitignore` chặn tuyệt đối `.env*`, `*.db`, `.local_vault/`; GitHub Actions CI chạy bước quét secret & kiểm tra cây git; môi trường Staging chỉ dùng Seed Data + hiển thị Banner `DISC_STAGING`. |
| **T-03** | `I` (Info Disclosure) | **Rủi ro 1** (Lộ PII & C4) | **High** | Phản hồi API chứa PII (Hồ sơ quán, Privacy Center, Admin Portal) bị Edge CDN nước ngoài lưu đệm và trả nhầm cho phiên khác, hoặc rò rỉ dữ liệu xuyên biên giới. | Mọi endpoint `/api/v1/*` và trang `/khach-hang/*`, `/quan-tri/*` gắn cứng `Cache-Control: no-store, private, max-age=0` + `Pragma: no-cache` + `Vary: Cookie` ở cả `vercel.json` lẫn FastAPI Middleware; Production chuyển `pii_vault` & Document Vault về **IDC Việt Nam**. |
| **T-04** | `I` / `E` | **Rủi ro 2** (IDOR / BOLA) | **Critical** | Chủ quán A đăng nhập hợp lệ, sau đó thay `case_id`, `doc_id`, `invoice_id` trong URL/API sang UUID của Chủ quán B để đọc hồ sơ, tải Giấy ủy quyền hoặc yêu cầu hoàn tiền hộ. | Dùng UUIDv4/v7 không đoán được; mọi endpoint `/api/v1/client/*` bắt buộc lọc `WHERE id = :id AND owner_user_id = :current_user_id` tại tầng Server; lỗi trả `403/404` thống nhất và ghi sự kiện `IDOR_ATTEMPT_DETECTED` vào WORM Audit Log. |
| **T-05** | `I` | **Rủi ro 2** (Enumeration) | **High** | Kẻ tấn công chạy script dò `case_code` + `4 số cuối SĐT` trên trang Tra cứu nhanh M4 (`/api/v1/cases/quick-lookup`) để thu thập danh sách khách hàng TuneRight. | Giới hạn Rate Limit chặt (`15 req/min/IP`); xác thực bằng `phone_last4_hmac` gắn khóa theo từng `case_code`; ngay cả khi khớp **CHỈ trả 5 trường C2 tổng quan** (0 họ tên, 0 SĐT, 0 email, 0 địa chỉ, 0 tài liệu, 0 số tiền). |
| **T-06** | `E` (Elevation) | **Rủi ro 3** (Nội bộ 9 người) | **Critical** | Nhân sự `SALES_ADVISOR`, `FINANCE_ACCOUNTING` hoặc `CUSTOMER_CARE` gọi thẳng API `/api/v1/admin/documents/{doc_id}/download-url` để xem ảnh CCCD hoặc Giấy ủy quyền của khách hàng. | Ma trận RBAC Server-side thực thi **Default Deny**: chặn cứng `403 DOCUMENT_CLASSIFICATION_FORBIDDEN` đối với `SALES`, `FINANCE`, `CSKH` trên mọi tệp `BUSINESS_LICENSE`, `FLOOR_PLAN`, `POWER_OF_ATTORNEY`; `FINANCE` chỉ được xem `PAYMENT_RECEIPT`; `CASE_OPERATOR` chỉ được xem hồ sơ được phân công sau khi POA đã duyệt. |
| **T-07** | `S` / `E` | **Rủi ro 3** (Chiếm quyền Admin) | **Critical** | Lộ mật khẩu của `ADMIN_COORDINATOR`, `LEGAL_RISK` hoặc `FINANCE_ACCOUNTING` qua phishing/password reuse để duyệt khống Giấy ủy quyền, sửa Lương cơ sở hoặc xuất dữ liệu. | Bắt buộc **MFA TOTP (RFC 6238)** với cả 3 vai trò nhạy cảm (từ chối mọi API nhạy cảm nếu `session.mfa_verified != true`); mật khẩu ≥ 10 ký tự băm `Argon2id`; khóa tài khoản tạm 15 phút sau 5 lần sai; xoay mới `session_token` sau đăng nhập/MFA. |
| **T-08** | `T` / `E` | **Rủi ro 3 & Pháp lý** | **Critical** | `CASE_OPERATOR` chuyển hồ sơ sang chế độ đại diện nộp thay (`is_representative_submission = true`) khi chưa có Giấy ủy quyền hợp lệ hoặc khi Chủ quán đã thu hồi ủy quyền. | **Guardrail 1 khóa cứng tầng Server:** API `PATCH /admin/cases/{id}/step` truy vấn bắt buộc `power_of_attorneys` (`status='POA_APPROVED'`, `valid_from <= today <= valid_until`, `revoked_at IS NULL`); khi chủ quán thu hồi POA (Điều 569 BLDS 2015), cờ đại diện tự động bị tắt tức thì. |
| **T-09** | `R` (Repudiation) | **Rủi ro 4** (Chối bỏ lịch sử) | **High** | Tranh chấp giữa Chủ quán và nhân sự về việc ai đã duyệt POA, ai đổi tiến độ 5 bước, ai tải ảnh CCCD, hoặc Admin cố xóa/sửa nhật ký sau sự cố. | **Kho 4 WORM Audit Store** khóa 2 lớp: *(1)* DB Role chỉ có `INSERT/SELECT` + Trigger chặn `UPDATE/DELETE`, *(2)* **SHA-256 Hash-Chain (`prev_hash` → `entry_hash`)** + HMAC server; cung cấp endpoint `/verify-chain` phát hiện ngay mọi sửa đổi trái phép. |
| **T-10** | `R` / `T` | **Rủi ro 4** (Sai lệch Consent) | **High** | Tranh chấp theo Luật 91/2025 về việc khách có thực sự tick đồng ý xử lý dữ liệu hay bị hệ thống tick sẵn/sửa đè bản ghi cũ. | Checkbox Consent trên UI bắt buộc **KHÔNG tick sẵn**; Server từ chối `400 CONSENT_REQUIRED` nếu thiếu opt-in; bảng `consent_records` thiết kế **Append-Only** lưu `policy_version`, `consent_text_sha256`, `ip_hash`, `recorded_at`; rút đồng ý chỉ chèn dòng `WITHDRAWN` mới. |
| **T-11** | `D` (DoS / Spam) | **Rủi ro 5** (Spam Form) | **High** | Bot gửi hàng nghìn yêu cầu Sàng lọc miễn phí M3 hoặc gọi liên tục Dự toán M2 làm tràn DB miễn phí Neon/SQLite và đẩy chi phí Vercel Functions. | Kết hợp **3 lớp chống bot**: *(1)* Vercel Firewall Rate Limit + Middleware (`5 req/10min/IP` cho M3; `60 req/min/IP` cho M2), *(2)* Trường ẩn Honeypot + kiểm tra thời gian điền tối thiểu (`>= 2.5s`), *(3)* **Cloudflare Turnstile Adapter** bật qua `.env`. |
| **T-12** | `T` / `E` | **Rủi ro 5** (Malicious Upload) | **Critical** | Kẻ tấn công tải lên tệp `.svg` chứa `<script>`, tệp `.html` đổi đuôi thành `.pdf`, hoặc tệp `.docx` chứa Zip Bomb lên Giấy ĐKKD/Giấy ủy quyền để thực thi Stored XSS hoặc DoS bộ nhớ serverless. | `services.document_vault` xác thực nghiêm ngặt: Allow-list 6 đuôi tệp (cấm `.svg/.html/.js/.exe/.php`), kiểm tra **Magic Bytes thực tế**, giới hạn ≤ 10MB, chống Zip Bomb DOCX (tỷ lệ nén ≤ 50×, giải nén ≤ 25MB), đổi tên sang UUID mã hóa, tải về bắt buộc `Content-Disposition: attachment` + `X-Content-Type-Options: nosniff`. |
| **T-13** | `T` / `I` | **Rủi ro 5** (XSS / Injection) | **Critical** | Kẻ tấn công chèn mã JavaScript độc hại vào trường `venue_name`, `contact_name`, tên bài hát Setlist hoặc payload SQL Injection vào ô tìm kiếm Kiến thức/Admin. | Frontend dùng `textContent` / DOM escaping chuẩn (cấm `innerHTML` với dữ liệu người dùng); CSP nghiêm ngặt không `unsafe-eval`, không inline `<script>`; Backend dùng 100% SQLAlchemy ORM Parameterized Queries + Pydantic strict Allow-list validation. |
| **T-14** | `S` / `T` | **Rủi ro 5** (CSRF & Session Theft) | **High** | Trang web độc hại lừa trình duyệt của Nhân sự Pháp lý/Tài chính đang đăng nhập gửi request ngầm duyệt POA hoặc duyệt hoàn tiền; hoặc script XSS cố đọc token từ `localStorage`. | **Cấm tuyệt đối lưu token ở `localStorage`/`sessionStorage`**; Session lưu Cookie `HttpOnly + Secure + SameSite=Lax`; mọi thao tác ghi (`POST/PUT/PATCH/DELETE`) bắt buộc xác thực header `X-CSRF-Token` khớp phiên + kiểm tra `Origin`/`Referer`. |
| **T-15** | `S` / `T` | **Rủi ro 6** (Webhook Fraud) | **Critical** | Kẻ tấn công gửi request giả mạo tới `/api/v1/webhooks/payment/vietqr` hoặc phát lại (Replay) gói tin webhook hợp lệ cũ để tự đổi trạng thái hóa đơn thành `PAID` mà không trả tiền. | Bắt buộc xác thực chữ ký **`X-TuneRight-Signature` (HMAC-SHA256)** dùng `hmac.compare_digest`, kiểm tra `X-Webhook-Timestamp` lệch ≤ 300 giây, và khóa trùng bằng `payment_webhook_events.idempotency_key UNIQUE`. |
| **T-16** | `T` | **Rủi ro 6** (Sai phạm vi Pháp lý) | **High** | Nhân sự biên tập hoặc lỗi giao diện làm gộp Tiền bản quyền tham khảo với Phí dịch vụ TuneRight thành 1 nút thanh toán, hoặc ẩn/sửa 7 khối Disclaimer khóa cứng, hoặc dán PII vào URL chuyển sang Zalo. | Tách biệt 2 bảng `reference_royalty_estimates` và `service_fee_invoices`; 7 hằng số `DISC_*` khóa cứng trong `packages/shared/constants.py` (không có API chỉnh sửa/tắt); `zalo_handoff` chỉ chèn `case_code` vào mẫu tin nhắn copy, **0 PII trong URL**. |
| **T-17** | `I` | **Rủi ro 1** (DB Dump Leak) | **High** | Bản sao lưu database bị lộ hoặc nhân sự hạ tầng truy cập trực tiếp bảng `pii_profiles` / `users`. | Toàn bộ trường PII (`full_name`, `phone`, `email`, `venue_address`, `cccd_number`, `mfa_secret`) mã hóa **AES-256-GCM Envelope Encryption** kèm `AAD` chống tráo bản mã; `KEK` tách khỏi DB trong KMS/Vercel Secret Env; mật khẩu băm `Argon2id`. |
| **T-18** | `T` / `I` | **Rủi ro 5** (Path Traversal & CSV Injection) | **Medium** | Tên tệp tải lên chứa `../../etc/passwd` hoặc ô Setlist `.csv` bắt đầu bằng `=CMD(...)` gây thực thi lệnh khi nhân sự mở bằng Excel. | Bỏ qua hoàn toàn tên tệp gốc khi tạo khóa lưu trữ (dùng `{case_id}/{doc_id}.enc`); tên tệp gốc chỉ lưu mã hóa để hiển thị sau khi lọc ký tự điều khiển; mọi trường xuất CSV/Excel tự động thoát tiền tố công thức (`=`, `+`, `-`, `@`). |

---

## 3. Ma trận Đối chiếu Tuân thủ OWASP ASVS Level 2–3

| Chương OWASP ASVS | Yêu cầu Trọng tâm (Level 2–3) | Thực thi Cụ thể trên TuneRight |
| :--- | :--- | :--- |
| **V1 — Architecture** | Phân tách thành phần tin cậy, không trộn dữ liệu nhạy cảm với lớp công khai. | Kiến trúc 4 tầng Zero Trust; tách 4 kho (`core_ops`, `pii_vault`, `doc_meta`, `worm_audit`); lớp Adapter cho DB/Storage/KMS/Payment/Zalo. |
| **V2 — Authentication** | Mật khẩu mạnh băm chống brute-force (`Argon2id`), chống đoán mật khẩu, MFA cho vai trò đặc quyền. | Mật khẩu ≥ 10 ký tự (Hoa/thường/số), `Argon2id`, khóa 15 phút sau 5 lần sai, **TOTP RFC 6238 bắt buộc** cho `ADMIN_COORDINATOR`, `LEGAL_RISK`, `FINANCE_ACCOUNTING`. |
| **V3 — Session Management** | Token ngẫu nhiên entropy cao, cookie bảo mật, chống Session Fixation, hủy phiên ngay khi logout. | 32-byte CSPRNG session token lưu dạng SHA-256 hash trong DB/Redis; Cookie `HttpOnly + Secure + SameSite=Lax`; xoay token sau login/MFA; thu hồi tức thì khi logout. |
| **V4 — Access Control** | Default Deny ở tầng Server, kiểm tra cả chức năng (RBAC) và đối tượng (Ownership/BOLA). | Ma trận RBAC 8 vai trò + lọc `owner_user_id` bắt buộc trên mọi endpoint Client Portal + lọc `assigned_operator_id` cho Ops + chặn C4 theo phân loại vai trò. |
| **V5 — Validation & Encoding** | Xác thực đầu vào Allow-list, tách lệnh SQL khỏi dữ liệu, chống XSS và CSV Injection. | Pydantic v2 strict schemas, SQLAlchemy parameterized queries, DOM `textContent` escaping + CSP chặt, escape công thức CSV. |
| **V6 — Stored Cryptography** | Mã hóa chuẩn đã kiểm chứng (AES-256-GCM), quản lý khóa tách biệt có phiên bản xoay khóa. | Envelope Encryption (`DEK` 256-bit theo bản ghi/tệp, `AAD` ràng buộc ngữ cảnh, `KEK` đánh số `key_version` trong KMS Adapter), Blind Index `HMAC-SHA256`. |
| **V7 — Error Handling & Logging** | Không lộ stack trace cho người dùng; nhật ký chống chối bỏ, chống giả mạo và không ghi bí mật. | Error Envelope chuẩn hóa kèm `request_id`; WORM Audit Log (`INSERT/SELECT ONLY` + `SHA-256 Hash-Chain`), tuyệt đối không log password/token/PII plaintext. |
| **V8 — Data Protection** | Tắt bộ nhớ đệm cho dữ liệu nhạy cảm; thực thi xóa/ẩn danh theo yêu cầu chủ thể dữ liệu. | `Cache-Control: no-store, private` cho mọi phản hồi C3/C4; Privacy Center + luồng DSAR 72h thực thi Crypto-Shredding PII đúng Luật 91/2025/QH15. |
| **V9 — Communication** | Bắt buộc HTTPS TLS 1.2/1.3 + HSTS preload; xác thực chữ ký cho mọi tích hợp ngoài. | HSTS `max-age=63072000; includeSubDomains; preload`; xác thực `HMAC-SHA256` + timestamp window ≤ 300s trên mọi Payment Webhook. |
| **V12 — Files & Resources** | Không tin đuôi tệp/MIME trình duyệt gửi; cô lập lưu trữ, không thực thi tệp người dùng tải lên. | Allow-list 6 định dạng + xác thực Magic Bytes + chống Zip Bomb + đổi tên UUID mã hóa + tải qua Signed URL ≤ 5 phút với `Content-Disposition: attachment` & `nosniff`. |
| **V13 — API Security** | Chống CSRF trên Cookie API, Rate Limiting theo endpoint, Idempotency cho giao dịch tài chính. | `X-CSRF-Token` cho mọi thao tác ghi; Rate limit 2 tầng (Vercel Firewall + Middleware); `idempotency_key UNIQUE` trên hóa đơn & webhook. |
| **V14 — Configuration** | Security Headers đầy đủ, không hardcode secret, tự động kiểm thử trong CI. | `vercel.json` 6 Security Headers, `.gitignore` chặt, `.env.example`, GitHub Actions CI chạy lint + pytest + quét secret. |

---

## 4. Kiến trúc Phòng thủ Biên Vercel Firewall (WAF & Rate Limiting Plan)

Theo hướng dẫn chuẩn `vercel-firewall`, toàn bộ quy tắc phòng thủ biên trên Vercel được cấu hình theo **quy trình triển khai 4 bước an toàn** (*Staged Rollout* — tuyệt đối không bật `deny` hàng loạt ngay lập tức để tránh chặn nhầm chủ quán dùng mạng 4G CGNAT tại Việt Nam):
1. **Bước 1 (`Log`):** Tạo rule với hành động `log` để thu thập dữ liệu trên Firewall Dashboard.
2. **Bước 2 (`Review`):** Rà soát traffic trên Dashboard xác nhận không khớp nhầm người dùng thật hoặc SEO crawler hợp lệ.
3. **Bước 3 (`Preview Block`):** Chuyển sang `deny`/`rate_limit` chỉ trên điều kiện `environment = preview` để kiểm thử.
4. **Bước 4 (`Production Block`):** Sau khi xác nhận ổn định, bật hành động chặn trên `production`.

### 4.1. Bảng Quy tắc Vercel Firewall & Middleware Rate Limiting Chuẩn cho TuneRight

| STT | Tên Quy tắc (Rule Name) | Phạm vi (`Path` + `Method`) | Ngưỡng / Điều kiện | Hành động Mục tiêu (Sau khi qua bước `Log`) | Ghi chú Bảo vệ |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **1** | **Automatic DDoS Mitigation** | Toàn bộ Project | L3/L4/L7 tự động | Mặc định **BẬT** trên mọi gói Vercel (kể cả Hobby) | Không tính phí traffic bị chặn. |
| **2** | **Block Exploit Probes** | `path` thuộc `["/.env", "/.git/config", "/wp-admin", "/phpmyadmin", "/.local_db"]` | Mọi method | `deny` (403) | Chặn bot quét lỗ hổng tự động. |
| **3** | **Rate Limit Auth & MFA** | `POST /api/v1/auth/login`, `POST /api/v1/auth/mfa/verify` | `10 req / 60s` theo `IP` | `rate_limit` (429) | Kết hợp khóa tài khoản 15 phút tại Backend sau 5 lần sai. |
| **4** | **Rate Limit Quick Lookup** | `POST /api/v1/cases/quick-lookup` | `15 req / 60s` theo `IP` | `rate_limit` (429) | Chống dò vét cạn Mã hồ sơ & 4 số cuối SĐT. |
| **5** | **Rate Limit Triage Intake** | `POST /api/v1/triage/submit` | `5 req / 600s` theo `IP` | `rate_limit` (429) | Kết hợp Honeypot + min-time + Turnstile chống spam Lead. |
| **6** | **Rate Limit Estimator M2** | `POST /api/v1/estimator/calculate` | `60 req / 60s` theo `IP` | `rate_limit` (429) | Bảo vệ tài nguyên tính toán công khai. |
| **7** | **Rate Limit Upload C4** | `POST /api/v1/client/cases/*/documents` | `20 req / 3600s` theo `User/IP` | `rate_limit` (429) | Chống spam làm đầy Private Document Vault. |
| **8** | **Managed Bot Protection** | Toàn bộ site | Unverified bots | Bắt đầu `log` → rà soát → `challenge` | Không chặn verified SEO bots; tránh tạo rule JA4/User-Agent lỏng lẻo gây chặn nhầm trình duyệt Chrome/iOS/Zalo in-app browser. |

---

## 5. Kế hoạch Ứng phó Sự cố Vi phạm DLCN 72 Giờ (Điều 23 Luật 91/2025/QH15)

| Mốc Thời gian | Giai đoạn | Hành động Kỹ thuật & Pháp lý Bắt buộc | Người Chịu trách nhiệm |
| :---: | :--- | :--- | :--- |
| **`T + 0h → 1h`** | **Phát hiện & Cô lập** | Ghi nhận cảnh báo từ Audit Log / Vercel Firewall / Báo cáo người dùng; khóa tài khoản nghi ngờ, thu hồi toàn bộ `user_sessions` bị ảnh hưởng, tạm bật **Vercel Attack Mode** nếu đang bị tấn công chủ động. | `ADMIN_COORDINATOR` |
| **`T + 1h → 12h`** | **Điều tra & Đánh giá Phạm vi** | Chạy `/api/v1/admin/audit-logs/verify-chain` xác minh tính toàn vẹn nhật ký; truy xuất chính xác danh sách `case_id`, `doc_id` và nhóm PII (C3/C4) bị truy cập trái phép. | `ADMIN_COORDINATOR` + `LEGAL_RISK` |
| **`T + 12h → 48h`** | **Khắc phục & Xoay Khóa** | Vá lỗ hổng mã nguồn/cấu hình; xoay mới toàn bộ khóa bí mật bị nghi ngờ (`TUNERIGHT_KEK_V{n+1}`, `SESSION_SECRET`, `PAYMENT_WEBHOOK_HMAC_SECRET`), tái bọc `DEK` và buộc đặt lại mật khẩu/MFA người dùng bị ảnh hưởng. | `ADMIN_COORDINATOR` |
| **`≤ T + 72h`** | **Thông báo Pháp định** | Lập văn bản thông báo hành vi vi phạm quy định bảo vệ dữ liệu cá nhân gửi **Cục An ninh mạng và phòng, chống tội phạm sử dụng công nghệ cao — Bộ Công an (Cục A05)** đúng hạn **chậm nhất 72 giờ** theo Điều 23 Luật 91/2025/QH15; đồng thời thông báo minh bạch tới các chủ quán bị ảnh hưởng. | Người đại diện pháp luật + `LEGAL_RISK` |
| **`T + 7 ngày`** | **Hậu kiểm & Lưu Hồ sơ** | Hoàn thiện báo cáo nguyên nhân gốc (Post-Mortem), bổ sung ca kiểm thử hồi quy vào CI và lưu hồ sơ xử lý sự cố tối thiểu 36 tháng. | Toàn đội 9 thành viên |

---

## 6. Bộ 30 Tiêu chí Kiểm thử Bảo mật & Chấp nhận (Bàn giao Trực tiếp cho `qa-agent-team` — Pha 5)

*(Bộ kiểm thử `qa-agent-team` tại `d:\Antigravity\Agent\qa_team_workflow.py` + kiểm tra trình duyệt thực tế ở Pha 5 bắt buộc xác minh toàn bộ 30 tiêu chí dưới đây. Mọi lỗi thuộc nhóm **Critical** hoặc **High** đều chặn vượt Gate 5).*

| Mã TC | Nhóm Kiểm thử | Kịch bản & Cách Kiểm chứng | Tiêu chí Đạt (PASS Criteria) | Mức nếu Fail |
| :---: | :--- | :--- | :--- | :---: |
| **SEC-01** | IDOR / Ownership | Đăng nhập Chủ quán A, gọi `GET /api/v1/client/cases/{case_id_B}` và `GET /api/v1/client/cases/{case_id_B}/invoices`. | Trả `403` hoặc `404`, không lộ bất kỳ trường dữ liệu nào của Quán B; ghi nhận sự kiện vào `audit_logs`. | **Critical** |
| **SEC-02** | IDOR Tài liệu C4 | Đăng nhập Chủ quán A, gọi `GET /api/v1/client/documents/{doc_id_B}/download-url`. | Trả `403`/`404`; không cấp Signed URL; ghi sự kiện vào `audit_logs`. | **Critical** |
| **SEC-03** | Zero PII Quick Lookup | Gọi `POST /api/v1/cases/quick-lookup` với mã hồ sơ + 4 số cuối SĐT đúng. | Phản hồi JSON & HTML **chỉ chứa 5 trường C2** (mã hồ sơ, tên gói, bước, nhãn trạng thái, ngày cập nhật); kiểm tra regex xác nhận 0 họ tên/SĐT/email/địa chỉ/tên tệp/số tiền. | **Critical** |
| **SEC-04** | RBAC Cấm Xem C4 | Đăng nhập `SALES_ADVISOR`, `FINANCE_ACCOUNTING` và `CUSTOMER_CARE`, lần lượt gọi API tải ảnh CCCD / ĐKKD / POA. | Tất cả trả `403 DOCUMENT_CLASSIFICATION_FORBIDDEN`. `FINANCE_ACCOUNTING` chỉ được tải riêng `PAYMENT_RECEIPT`. | **Critical** |
| **SEC-05** | RBAC Phạm vi Ops | `CASE_OPERATOR` 1 cố truy cập hoặc đổi bước hồ sơ được giao cho `CASE_OPERATOR` 2. | Bị chặn `403 RBAC_FORBIDDEN`. | **High** |
| **SEC-06** | MFA Bắt buộc 3 Vai trò | Đăng nhập `ADMIN_COORDINATOR`, `LEGAL_RISK`, `FINANCE_ACCOUNTING` bằng mật khẩu đúng nhưng **chưa xác thực TOTP**, gọi thẳng API quản trị (duyệt POA, sửa lương cơ sở, duyệt hoàn tiền). | Tất cả bị từ chối `401 AUTH_MFA_REQUIRED` cho đến khi xác thực mã TOTP 6 số hợp lệ. | **Critical** |
| **SEC-07** | Chống Brute-Force | Gửi 6 yêu cầu đăng nhập sai mật khẩu liên tiếp cho 1 tài khoản. | Sau lần thứ 5, tài khoản bị khóa tạm 15 phút (`423 AUTH_ACCOUNT_LOCKED`) kể cả khi lần thứ 6 nhập đúng mật khẩu. | **High** |
| **SEC-08** | Cookie & Session Hygiene | Kiểm tra `Set-Cookie`, `localStorage`, `sessionStorage` trên trình duyệt sau đăng nhập. | Cookie phiên có `HttpOnly`, `SameSite=Lax` (`Secure` trên HTTPS); **`localStorage` và `sessionStorage` chứa 0 token/JWT/PII**. | **Critical** |
| **SEC-09** | Chống CSRF | Gửi yêu cầu `POST`/`PATCH` từ phiên đã đăng nhập bằng Cookie nhưng **bỏ trống hoặc sửa sai header `X-CSRF-Token`**. | Server từ chối `403 CSRF_INVALID`. | **High** |
| **SEC-10** | Guardrail 1 — Khóa POA | `CASE_OPERATOR` chuyển hồ sơ sang `is_representative_submission = true` khi chưa có POA hoặc POA đang `POA_PENDING_REVIEW` / đã hết hạn / đã bị Chủ quán thu hồi. | Server chặn cứng `409 POA_NOT_APPROVED` / `POA_EXPIRED`. Chỉ mở khóa khi `LEGAL_RISK` (đã MFA) duyệt đủ 6/6 tiêu chí BLDS 2015 và còn hạn. | **Critical** |
| **SEC-11** | Thu hồi Ủy quyền BLDS 2015 | Chủ quán bấm thu hồi Giấy ủy quyền tại Cổng Khách hàng (`POST /poa/revoke`). | Trạng thái POA đổi ngay sang `POA_REVOKED`, cờ `is_representative_submission` lập tức về `false` và ghi WORM Audit Log. | **High** |
| **SEC-12** | Guardrail 2 — Tách Tài chính | Kiểm tra API & giao diện M2 (Dự toán) và M4 (Phiếu phí dịch vụ). | Không tồn tại trường/dòng cộng gộp Tiền bản quyền + Phí dịch vụ; luôn hiển thị đúng `DISC_ESTIMATOR` và `DISC_INVOICE` khóa cứng. | **Critical** |
| **SEC-13** | Chính xác Số học NĐ 17/2023 | Chạy 4 bộ dữ liệu chuẩn với Lương cơ sở `2.530.000 VNĐ` (NĐ 161/2026): Cafe 12m² HN/HCM, Cafe 40m² HN/HCM, Cafe 80m² Đô thị I, Nhà hàng 400m² HN/HCM. | Trả chính xác tuyệt đối: `885.500đ`, `3.415.500đ`, `4.756.400đ`, `20.240.000đ` (`is_capped_at_8x = true`), thời gian phản hồi `< 300ms`. | **High** |
| **SEC-14** | Lương cơ sở Động & Lịch sử | `ADMIN_COORDINATOR` (có MFA) thêm phiên bản lương cơ sở mới; kiểm tra M2 và bản ghi cũ. | M2 tự cập nhật theo mức mới từ ngày hiệu lực; bản cũ `2.530.000đ` (NĐ 161/2026) vẫn bảo toàn trong lịch sử; vai trò khác không sửa được (`403`). | **High** |
| **SEC-15** | Guardrail 3 — Mốc Hoàn phí | Gửi yêu cầu hoàn phí lần lượt khi hồ sơ ở Bước 2, Bước 3/4 và Bước 5. | Bước 2 gợi ý `100%`; Bước 3–4 gợi ý `50%` (hoặc đối trừ có lý do); Bước 5 bị chặn `409 REFUND_NOT_ELIGIBLE`. | **High** |
| **SEC-16** | Guardrail 4 — Nhắc Gia hạn | Hoàn tất Bước 5 cho gói `PKG_BGM_YEARLY` có ngày hết hạn giấy phép. | Hệ thống tự động tạo 2 mốc nhắc gia hạn trước `30 ngày` và `7 ngày`. | **Medium** |
| **SEC-17** | Upload Độc hại & Magic Bytes | Tải lên các tệp `.svg`, `.html`, tệp `.html` đổi đuôi thành `.pdf`, tệp giả PNG và tệp > 10MB. | Tất cả bị từ chối `400 FILE_TYPE_NOT_ALLOWED` / `FILE_MAGIC_MISMATCH` hoặc `413 FILE_TOO_LARGE`; không lưu rác xuống Vault. | **Critical** |
| **SEC-18** | Mã hóa Tệp & Signed URL ≤ 5m | Kiểm tra tệp lưu trong Vault và tải xuống bằng Signed URL (còn hạn vs hết hạn > 300s). | Tệp trên ổ đĩa/Blob là ciphertext AES-256-GCM (không đọc được chuỗi PDF/PNG gốc); tải về có `Content-Disposition: attachment`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`; URL quá 300s trả `401/403`. | **Critical** |
| **SEC-19** | Consent Opt-in Luật 91/2025 | Kiểm tra Form M3 mặc định và thử gửi API khi `consent_consultation = false`. | 2 Checkbox Consent mặc định **KHÔNG tick sẵn**; gửi khi thiếu đồng ý trả `400 CONSENT_REQUIRED`; gửi hợp lệ tạo bản ghi `consent_records` Append-Only. | **Critical** |
| **SEC-20** | Privacy Center & DSAR | Chủ quán rút đồng ý tiếp thị và gửi yêu cầu xóa dữ liệu (`DELETE_ERASE`), sau đó `LEGAL_RISK` + `ADMIN_COORD` xử lý. | Rút đồng ý có hiệu lực ngay; sau xử lý DSAR, PII trong `pii_profiles` bị xóa/crypto-shredded (`anonymized_at != null`), trong khi chứng từ `service_fee_invoices` & `audit_logs` vẫn nguyên vẹn. | **High** |
| **SEC-21** | Mã hóa PII Vault At-Rest | Đọc trực tiếp bản ghi trong bảng `pii_profiles` và `users` tại DB. | Không tồn tại họ tên, SĐT, email, địa chỉ, CCCD hay TOTP secret dạng plaintext; mọi trường đều có tiền tố `v1:...` kèm `wrapped_dek`. | **Critical** |
| **SEC-22** | WORM Audit Hash-Chain | Thử sửa hoặc xóa 1 bản ghi `audit_logs` bằng SQL trực tiếp và chạy `/verify-chain`. | Trigger/quyền DB chặn `UPDATE`/`DELETE`; nếu mô phỏng can thiệp dữ liệu trên bản test, `/verify-chain` phát hiện ngay sai lệch chuỗi băm (`chain_valid = false`). | **Critical** |
| **SEC-23** | Webhook HMAC & Replay | Gửi webhook tới `/api/v1/webhooks/payment/vietqr` với: (a) sai chữ ký HMAC, (b) timestamp cũ > 300s, (c) phát lại trùng `X-Idempotency-Key`. | (a) & (b) bị chặn `401 WEBHOOK_SIGNATURE_INVALID`; (c) trả idempotent không ghi đè/không tạo giao dịch trùng. | **Critical** |
| **SEC-24** | Chống XSS & SQL Injection | Nhập payload `<img src=x onerror=alert(1)>` và `' OR 1=1 --` vào Form M3, Setlist, tìm kiếm M5 và ghi chú Admin. | Không thực thi script trên trình duyệt (được escape hoàn toàn); không lỗi SQL 500; không rò rỉ dữ liệu. | **Critical** |
| **SEC-25** | Chống Bot & Rate Limiting | Gửi Form M3 với `bot_honeypot` có chữ, hoặc `form_elapsed_ms = 500`, hoặc bắn > 5 request liên tiếp trong 1 phút. | Bị chặn `400 BOT_CHECK_FAILED` hoặc `429 RATE_LIMIT_EXCEEDED`. | **High** |
| **SEC-26** | Zalo Handoff Zero PII | Kiểm tra nút CTA "Tư vấn nhanh qua Zalo" sau khi gửi Form M3. | Liên kết Zalo và tham số URL **tuyệt đối không chứa SĐT, Email, Họ tên hay Địa chỉ quán**; mẫu tin nhắn sao chép chỉ chứa `case_code`. | **High** |
| **SEC-27** | 7 Disclaimer & 9 Quy tắc Nội dung | Quét toàn bộ HTML/UI 6 module M1–M6 trên trình duyệt. | Đủ 7 khối `DISC_*` (bao gồm `DISC_STAGING` khi không phải Production), đủ 5 trang pháp lý ở Footer, đúng trích dẫn khảo sát 11/2026, không có ngôn từ cấm (*"bán bản quyền"*, *"bao đậu 100%"*, lời chứng thực giả) và dùng đúng thẻ `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...]`. | **High** |
| **SEC-28** | HTTP Security Headers & `no-store` | Kiểm tra HTTP Response Headers trên trang công khai, trang Portal và API C3/C4. | Có đủ `CSP` (không `unsafe-eval`), `HSTS`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`; mọi API/Portal C3/C4 có `Cache-Control: no-store`. | **High** |
| **SEC-29** | Vệ sinh GitHub & Secret Scan | Kiểm tra `.gitignore`, `.env.example`, `git status` và quét regex toàn bộ mã nguồn `tuneright/`. | Không có `.env`, `.db`, `.local_vault`, khóa KEK/HMAC thật hay mật khẩu hardcode trong repo; chỉ tồn tại `pyproject.toml` (không xung đột với `requirements.txt`). | **Critical** |
| **SEC-30** | Tương thích Vercel & CI | Kiểm tra cú pháp `vercel.json`, import sạch `api.index:app`, và chạy toàn bộ bộ test tự động (`ruff` + `pytest`). | `vercel.json` hợp lệ schema, `api.index:app` nạp sạch không lỗi, 100% test tự động PASS và giao diện chạy mượt cả Desktop + Mobile (WCAG 2.1 AA, `@media print` sạch cho 5 trang pháp lý). | **High** |

---

## 7. Xác nhận Hoàn tất Gate 2

Cặp tài liệu Gate 2 (`TUNERIGHT_ARCHITECTURE_ERD_API.md` + `TUNERIGHT_THREAT_MODEL.md` và bản Word `.docx` song song) đã khóa hoàn chỉnh **Kiến trúc 4 tầng Zero Trust**, **Cấu trúc GitHub + Vercel 1 chạm**, **4 Kho dữ liệu tách biệt C1–C4 & Hybrid Data Residency VN**, **20 bảng ERD**, **OpenAPI-style API Contracts**, **Hợp đồng 3 Domain Services** và **30 Tiêu chí Kiểm thử Bảo mật cho Pha 5**, sẵn sàng trình Bộ não `web-orchestrator` phê duyệt Gate 2 để mở Pha 3 (`web-uiux-designer` — Mockup First).
