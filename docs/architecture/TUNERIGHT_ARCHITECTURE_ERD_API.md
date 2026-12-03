# TÀI LIỆU KIẾN TRÚC HỆ THỐNG, CƠ SỞ DỮ LIỆU (ERD) & ĐẶC TẢ API CONTRACTS — WEBSITE TUNERIGHT (GATE 2)

**Dự án:** TuneRight — Nền tảng Trung gian Hỗ trợ Quy trình Bản quyền Âm nhạc cho F&B & Không gian Acoustic tại Việt Nam  
**Thư mục cô lập dự án:** `d:\Antigravity\Âm nhạc\tuneright\`  
**Mã tài liệu:** `TR-P2-ARCH-ERD-API-v1.0`  
**Ngày ban hành:** 02/12/2026  
**Đơn vị soạn thảo:** Agent Pha 2 (`web-security-architect`) — dưới sự điều phối của `web-orchestrator`  
**Tài liệu đầu vào:** `PRODUCT_DOMAIN_BRIEF.md` (`TR-P0-DOMAIN-BRIEF-v1.1`), `TUNERIGHT_PRD.md` (`TR-P1-PRD-v1.0`), `TUNERIGHT_LEGAL_COMPLIANCE.md` (`TR-P1-LEGAL-v1.0`)  
**Quyết định kiến trúc đã chốt từ Chủ dự án:** **`1A – 2A – 3A – 4A`**  
**Tài liệu song hành Gate 2:** `tuneright/docs/architecture/TUNERIGHT_THREAT_MODEL.md` (`TR-P2-THREAT-MODEL-v1.0`)

---

## 1. Tổng quan Kiến trúc, Quyết định Đã Chốt & Mục tiêu Vận hành (SLA)

### 1.1. Tóm tắt 4 Quyết định Kiến trúc (`1A – 2A – 3A – 4A`)
Toàn bộ thiết kế kiến trúc của **TuneRight Việt Nam** tuân thủ triết lý **KISS (Keep It Simple, Secure)** phù hợp nguồn lực thử nghiệm (`3.500.000 VNĐ` hạng mục web demo, đội `9 thành viên`, mục tiêu `8–20 đơn hàng` năm đầu), chạy thực tế 100% trên máy Windows hiện tại (`Git 2.55.0`, `Python 3.14.7` — **không đòi hỏi cài Node.js hay Docker**), đồng thời đóng gói chuẩn **1 Git Repository độc lập → Deploy 1 chạm lên Vercel** và sẵn sàng chuyển **Hybrid Data Residency tại Việt Nam** ở Pha 6 chỉ bằng biến môi trường `.env`.

| Quyết định | Phương án đã chốt | Giải pháp Kỹ thuật Cốt lõi |
| :---: | :--- | :--- |
| **1A** | **Python 3.14 (`FastAPI`) + Web Frontend tĩnh hiện đại** | Frontend (`HTML5 Semantic + CSS Design Tokens + Modular Vanilla ES6`) trong `apps/web/` phục vụ trực tiếp trên Vercel CDN; Backend (`FastAPI`) trong `apps/api/` + `packages/database/` + Domain Engines trong `services/` bọc qua entry `api/index.py` trong **1 Vercel Project duy nhất**. |
| **2A** | **4 Kho Dữ liệu tách biệt qua lớp Adapter** | • **Local Dev:** SQLite tách 2 tệp (`core_ops.db` + `pii_audit_vault.db`) + Local Encrypted Disk (`./.local_vault/`).<br>• **Vercel Staging:** Neon Postgres tách 4 schemas cô lập quyền (`core_ops`, `pii_vault`, `doc_meta`, `worm_audit`) + Vercel Blob Private (`access: 'private'`) + Upstash Redis.<br>• **Production VN (Pha 6):** Hybrid Data Residency — Frontend không PII trên Vercel/CDN, kết nối PostgreSQL & S3-compatible Encrypted Vault đặt tại **Viettel IDC / VNPT Cloud / FPT Cloud**. |
| **3A** | **First-Party Auth + AES-256-GCM Envelope + WORM Hash-Chain** | Mật khẩu `Argon2id` (fallback `scrypt`), Cookie `HttpOnly + Secure + SameSite=Lax`, chống CSRF, khóa tạm 15 phút sau 5 lần sai, **MFA TOTP (RFC 6238)** bắt buộc cho `ADMIN_COORDINATOR`, `LEGAL_RISK`, `FINANCE_ACCOUNTING`; mã hóa trường PII & tệp C4 bằng **AES-256-GCM Envelope Encryption** (`DEK` theo hồ sơ/tệp bọc bởi `KEK` có `key_version`) + **HMAC-SHA256 Blind Index**; nhật ký WORM khóa 2 lớp (DB `INSERT/SELECT ONLY` + `SHA-256 Hash-Chain` + HMAC server). |
| **4A** | **SLA MVP & Cặp tài liệu Gate 2** | **≤ 100 CCU đồng thời**, **Uptime ≥ 99,5%**, **RPO ≤ 24 giờ**, **RTO ≤ 4 giờ**, thời gian phản hồi Công cụ Dự toán M2 **`< 300ms`**, Core Web Vitals (`LCP < 2.5s`, `CLS < 0.1`, `INP < 200ms`). |

> **Lưu ý phân biệt sản phẩm:** Kiến trúc này phục vụ riêng **TuneRight Việt Nam** (trung gian hỗ trợ quy trình bản quyền âm nhạc F&B & Acoustic tại Việt Nam), **không liên quan** đến dự án trùng tên `tuneright.fyi`.

### 1.2. Chuẩn hóa Python Runtime & Quản lý Gói (`pyproject.toml` — Nguồn Chân lý Duy nhất)
Theo tài liệu chính thức của Vercel Python Runtime (sử dụng trình cài đặt `uv`), Vercel hỗ trợ **Python 3.12 (mặc định), 3.13 và 3.14**. Một quy tắc sống còn khi triển khai lên Vercel là **chỉ sử dụng DUY NHẤT `pyproject.toml` làm nguồn khai báo phụ thuộc** (KHÔNG tạo song song `requirements.txt` không đồng bộ, vì Vercel ưu tiên `pyproject.toml` và sẽ bỏ qua `requirements.txt` nếu cả hai cùng tồn tại).

| Nhóm Thư viện | Gói Python Chuẩn (`pyproject.toml`) | Mục đích & Lưu ý Tương thích (`Python >= 3.12` đến `3.14`) |
| :--- | :--- | :--- |
| **Web API & Validation** | `fastapi>=0.115`, `uvicorn[standard]>=0.32`, `pydantic>=2.9`, `python-multipart>=0.0.12` | ASGI Framework, OpenAPI validation, multipart file upload cho tài liệu C4. |
| **ORM & Database** | `sqlalchemy>=2.0.36`, `alembic>=1.14`, `psycopg[binary]>=3.2` | ORM hỗ trợ đồng nhất SQLite (Local) và PostgreSQL (Neon Staging / VN IDC Production). |
| **Bảo mật & Mật mã** | `argon2-cffi>=23.1`, `cryptography>=44.0`, `pyotp>=2.9` | Băm mật khẩu `Argon2id` (kèm fallback `hashlib.scrypt` chuẩn stdlib), `AES-256-GCM`, `HMAC-SHA256`, `TOTP RFC 6238`. |
| **HTTP Client & Storage** | `httpx>=0.28` | Gọi Vercel Blob REST API / Upstash Redis REST API / Cloudflare Turnstile / Viettel-VNPT S3 / Zalo OA Adapter không cần cài SDK nặng. |
| **Kiểm thử & Lint (Dev)** | `pytest>=8.3`, `pytest-asyncio>=0.24`, `ruff>=0.8` | Chạy unit/integration/security tests cục bộ và trên GitHub Actions CI. |

---

## 2. Kiến trúc Hệ thống 4 Tầng (NIST SP 800-207 Zero Trust) & Lộ trình Hybrid Data Residency

### 2.1. Sơ đồ Kiến trúc 4 Tầng (Defense-in-Depth)

```mermaid
flowchart TD
    User["Người dùng: Khách vãng lai / Chủ quán / 9 Nhân sự Nội bộ"] -->|"HTTPS TLS 1.3"| T1

    subgraph T1["Tầng 1 — Edge & Perimeter Defense (Vercel Edge Network)"]
        WAF["Vercel Firewall: Auto DDoS L3/L4/L7 + WAF Custom Rules + Rate Limit"]
        HDR["HTTP Security Headers (vercel.json): CSP, HSTS, nosniff, DENY, no-store"]
        WAF --> HDR
    end

    HDR -->|"C1 Static Assets (Cacheable)"| T2
    HDR -->|"/api/v1/* (Cache-Control: no-store)"| T3

    subgraph T2["Tầng 2 — Public Presentation Tier (Zero PII Caching)"]
        WEB["apps/web/ (HTML5 Semantic + CSS Tokens + ES6 Modules)\nLogo gốc + 6 Module MVP + 7 Disclaimer khóa cứng"]
    end

    WEB -->|"Fetch JSON + HttpOnly Cookie + X-CSRF-Token"| T3

    subgraph T3["Tầng 3 — Application & Domain Execution Tier (Vercel Python Function / Local Uvicorn)"]
        SHIM["api/index.py -> apps/api/main.py (FastAPI)"]
        GUARD["Zero Trust Guards: Session Cookie + TOTP MFA + CSRF + RBAC 8 Roles + Ownership + Anti-Bot"]
        CTRL["apps/api/routers/* (Auth, Public, Client Portal, Admin Ops, Webhooks)"]
        SVC1["services/triage_engine (Sàng lọc F&B/Acoustic)"]
        SVC2["services/cost_estimator (Phụ lục II NĐ 17/2023 + Lương CS động)"]
        SVC3["services/document_vault (Magic Bytes + AES-256-GCM + Signed URL <= 5m)"]
        ADP["External Adapters: Payment VietQR/VNPay (HMAC), Zalo OA, Turnstile, KMS"]
        SHIM --> GUARD --> CTRL
        CTRL --> SVC1
        CTRL --> SVC2
        CTRL --> SVC3
        CTRL --> ADP
    end

    subgraph T4["Tầng 4 — Isolated 4-Store Data Tier (Adapter-Abstracted)"]
        S1[("Kho 1: Core Ops DB (core_ops)\nC1/C2: Config, Leads, Cases 5 bước,\nPOA, Setlist, ServiceFeeInvoice tách Royalty")]
        S2[("Kho 2: PII & Consent Vault (pii_vault)\nC3: Users, Sessions, PII AES-256-GCM,\nHMAC Blind Index, Consent, DSAR")]
        S3[("Kho 3: Private Document Vault (doc_meta + Encrypted Blob)\nC4: CCCD, ĐKKD, Sơ đồ, POA, Biên lai\nBlock Public Access, UUID.enc")]
        S4[("Kho 4: WORM Audit Store (worm_audit)\nC3/C4: INSERT/SELECT ONLY\nSHA-256 Hash-Chain + HMAC (>= 24-36 tháng)")]
    end

    CTRL --> S1
    CTRL --> S2
    SVC3 --> S3
    CTRL --> S4
    SVC3 --> S4
```

### 2.2. Nguyên lý NIST SP 800-207 (Zero Trust) Áp dụng trên TuneRight
1. **Không có vùng mạng nội bộ mặc nhiên tin cậy:** Mọi yêu cầu API từ `apps/web/` hay từ nội bộ 9 nhân sự đều phải xác thực phiên (`Session Cookie` + `X-CSRF-Token`), xác thực `MFA` cho vai trò nhạy cảm và kiểm tra `RBAC + Ownership` ngay tại tầng FastAPI Dependency (`Default Deny`).
2. **Tách biệt định danh (UUID) khỏi dữ liệu định danh cá nhân (PII):** `Core Ops DB` không lưu họ tên, SĐT, email hay địa chỉ quán dạng văn bản rõ; mọi liên kết giữa `cases` và `pii_profiles` thực hiện qua `UUID` logic để cho phép tách máy chủ vật lý khi lên Production Việt Nam.
3. **Không bao giờ lưu đệm PII trên Edge CDN:** Mọi phản hồi từ `/api/v1/*` chứa dữ liệu C3/C4 và mọi đường dẫn Portal (`/khach-hang/*`, `/quan-tri/*`) bắt buộc gắn `Cache-Control: no-store, private, max-age=0` và `Pragma: no-cache`.

### 2.3. Ma trận Chuyển đổi 3 Môi trường & Lộ trình Hybrid Data Residency Việt Nam (Pha 6)

| Thành phần Hạ tầng | Môi trường 1: Local Dev (Windows — Hiện tại) | Môi trường 2: Staging Demo (Vercel — MVP) | Môi trường 3: Production Go-Live (Việt Nam — Pha 6) |
| :--- | :--- | :--- | :--- |
| **Web Frontend (`apps/web/`)** | Phục vụ qua FastAPI StaticFiles (`APP_ENV=local`, `127.0.0.1:8000`) | Vercel Edge CDN (`outputDirectory: "apps/web"`) | Vercel Edge CDN hoặc CDN tại VN (chỉ chứa tài sản tĩnh C1, 0 PII) |
| **Backend API & Services** | `py -m uvicorn apps.api.main:app --reload` | Vercel Python Serverless Function (`api/index.py`) | Container/VM FastAPI đặt tại **Viettel IDC / VNPT Cloud / FPT Cloud** (hoặc Vercel kết nối API bảo mật tới cụm VN IDC sau khi hoàn tất Hồ sơ A05) |
| **Kho 1 (`core_ops`)** | SQLite `./.local_db/core_ops.db` *(gitignored)* | Neon Postgres (schema `core_ops`, role riêng) | Managed PostgreSQL đặt tại IDC Việt Nam (schema `core_ops`) |
| **Kho 2 (`pii_vault`)** | SQLite `./.local_db/pii_audit_vault.db` *(tách tệp vật lý)* | Neon Postgres (schema `pii_vault`, role riêng) | **PostgreSQL cô lập đặt tại IDC Việt Nam** (đáp ứng Điều 26 NĐ 53/2022 & tránh chuyển DLCN xuyên biên giới Luật 91/2025) |
| **Kho 3 (Document Vault C4)** | Local Encrypted Disk `./.local_vault/` *(gitignored)* | **Vercel Blob Private Store (`access: 'private'`)** | **S3-Compatible Private Encrypted Bucket tại IDC Việt Nam** (Block Public Access + Object Lock) |
| **Kho 4 (`worm_audit`)** | SQLite `pii_audit_vault.db` (Trigger chặn `UPDATE`/`DELETE` + Hash-Chain) | Neon Postgres (schema `worm_audit`, DB role chỉ có `INSERT, SELECT` + Trigger chặn `UPDATE/DELETE` + Hash-Chain) | **PostgreSQL WORM Schema / Immutable Archive tại IDC Việt Nam** (lưu tối thiểu **24–36 tháng** theo NĐ 53/2022) |
| **Rate-Limit & Session Store** | In-Memory Sliding Window (Python dict + lock) | **Upstash Redis** (REST API via `httpx`, Free Tier) | Managed Redis tại IDC Việt Nam |
| **KMS (Quản lý khóa KEK)** | `EnvKmsAdapter` (khóa 256-bit trong `.env.local`) | `EnvKmsAdapter` (Vercel Secret Env + `key_version`) | `CloudKmsAdapter` (VN Cloud KMS / HashiCorp Vault HSM + xoay khóa định kỳ) |
| **Dữ liệu & Cảnh báo UI** | Seed / Mock Data + Banner `DISC_STAGING` | **CHỈ Seed / Mock Data (CẤM PII thật)** + Banner `DISC_STAGING` | Dữ liệu thật + tắt Banner Staging + gắn Logo `Đã Thông Báo BCT` |

### 2.4. Thiết kế Mật mã học (Cryptography, Envelope Encryption & WORM Hash-Chain — Quyết định `3A`)

#### A. Mã hóa Trường PII & Tệp C4 (AES-256-GCM Envelope Encryption)
1. **Sinh DEK (Data Encryption Key):** Mỗi hồ sơ (`pii_profiles`) và mỗi tệp tải lên (`documents`) được sinh một khóa đối xứng ngẫu nhiên 256-bit (`os.urandom(32)`).
2. **Mã hóa dữ liệu với AAD (Additional Authenticated Data):**
   - Dùng thuật toán **`AES-256-GCM`** với `nonce` ngẫu nhiên 96-bit (`os.urandom(12)`) cho từng lần mã hóa.
   - Gắn `AAD = f"{table_name}:{record_uuid}:{field_or_doc_type}"` để chống tấn công tráo đổi bản mã giữa các cột hoặc giữa các hồ sơ khác nhau (*Ciphertext Swapping Attack*).
   - Định dạng lưu trường PII: `v{key_version}:{base64url(nonce || ciphertext || tag)}`.
3. **Bọc DEK bằng KEK (Key Wrapping):**
   - `wrapped_dek = AES-256-GCM(key=KEK[key_version], nonce=12B, plaintext=DEK, aad=record_uuid)`.
   - `KmsAdapter` đọc tập khóa `TUNERIGHT_KEK_RING_JSON` (hoặc `TUNERIGHT_KEK_V1`, `TUNERIGHT_KEK_V2`...) hỗ trợ **xoay khóa không downtime (Zero-Downtime Key Rotation)**: bản ghi mới luôn mã hóa bằng `ACTIVE_KEY_VERSION`, bản ghi cũ giải mã bằng `key_version` lưu kèm trên bản ghi.
4. **Blind Index tìm kiếm không giải mã hàng loạt (`HMAC-SHA256`):**
   - `email_hmac = HMAC-SHA256(BLIND_INDEX_KEY, email.strip().lower())` → phục vụ đăng nhập & kiểm tra trùng email mà không lộ email plaintext trong index.
   - `phone_last4_hmac = HMAC-SHA256(BLIND_INDEX_KEY, f"{case_code}:{digits_only[-4:]}")` → phục vụ **Tra cứu nhanh M4** gắn khóa theo từng `case_code` (chống tấn công tương quan 4 số cuối giữa các quán khác nhau).

#### B. Nhật ký Kiểm toán Bất biến WORM (`SHA-256 Hash-Chain` + DB Lock)
Mọi bản ghi `audit_logs` được bảo vệ bởi **2 lớp độc lập**:
1. **Lớp Database:**
   - Trên PostgreSQL: DB Role ứng dụng chỉ được cấp quyền `GRANT INSERT, SELECT ON worm_audit.audit_logs` và `USAGE` trên sequence; **KHÔNG cấp `UPDATE`, `DELETE`, `TRUNCATE`**. Bổ sung trigger `BEFORE UPDATE OR DELETE` ném ngoại lệ `WORM_VIOLATION` trên cả SQLite (Local) và PostgreSQL (Staging/Production).
2. **Lớp Mật mã học (Tamper-Evident Hash-Chain):**
   - Khối khởi thủy: `GENESIS_HASH = "0" * 64`.
   - Khi ghi sự kiện thứ `N`, hệ thống lấy `prev_hash` từ bản ghi `N-1` (trong transaction có khóa tuần tự `SERIALIZABLE` / advisory lock trên Postgres hoặc `BEGIN IMMEDIATE` trên SQLite) và tính:
     ```text
     canonical_input = f"{prev_hash}|{seq_no}|{occurred_at_iso}|{actor_id or 'SYSTEM'}|{actor_role}|{action}|{resource_type}|{resource_id}|{outcome}|{canonical_json(metadata_json)}"
     entry_hash = HMAC-SHA256(AUDIT_HMAC_KEY, canonical_input.encode("utf-8")).hexdigest()
     ```
   - Endpoint `GET /api/v1/admin/audit-logs/verify-chain` (chỉ đọc cho `ADMIN_COORDINATOR` & `LEGAL_RISK`) duyệt lại toàn bộ chuỗi để chứng minh **0 bản ghi bị sửa, xóa hoặc chèn lén**.

---

## 3. Cấu trúc Git Repository Cô lập (`tuneright/`), Phân vùng 3 Agent Pha 4 & Cấu hình GitHub + Vercel

### 3.1. Cây Thư mục Chuẩn của Repo Độc lập `d:\Antigravity\Âm nhạc\tuneright\`

```text
tuneright/
├── .github/
│   └── workflows/
│       └── ci.yml                      # GitHub Actions CI: Ruff lint + Pytest + Secret scan + Contract check
├── .gitignore                          # Chặn tuyệt đối .env*, *.db, .local_vault/, __pycache__/, .venv/
├── .env.example                        # Khai báo đủ biến Config & Secret (0 giá trị thật)
├── pyproject.toml                      # Nguồn chân lý DUY NHẤT cho Python >=3.12 (Vercel uv + Local pip)
├── vercel.json                         # Routing /api/* + outputDirectory apps/web + Security Headers bắt buộc
├── README.md                           # Hướng dẫn chạy Local 1 lệnh & Deploy Vercel (Gate 5.5)
├── api/
│   └── index.py                        # Thin Vercel Python ASGI entrypoint (import app từ apps.api.main)
├── docs/                               # Hồ sơ Stage-Gate 0..3 & 6 (Read-Only đối với Pha 4)
│   ├── discovery/                      # Gate 0 (web-product-researcher)
│   ├── prd/                            # Gate 1 (web-legal-prd)
│   ├── legal/                          # Gate 1 & 6 (web-legal-prd)
│   ├── architecture/                   # Gate 2 (web-security-architect — Tài liệu này)
│   └── design/                         # Gate 3 (web-uiux-designer — Mockup First)
├── apps/
│   ├── web/                            # [PHA 4a ONLY] Static Frontend phục vụ trực tiếp trên Vercel CDN
│   │   ├── index.html                  # Shell trang chính / SPA router (Meta tags, CSP-safe, no inline script)
│   │   ├── assets/
│   │   │   └── images/
│   │   │       └── tuneright-logo.jpg  # Bản sao chính thức từ ảnh Logo gốc người dùng cung cấp
│   │   ├── css/
│   │   │   ├── tokens.css              # Design Tokens Navy / Gradient Cyan–Blue–Purple / WCAG 2.1 AA
│   │   │   ├── main.css                # Layout responsive Mobile-First & Component styles
│   │   │   └── print.css               # @media print sạch cho 5 trang Pháp lý, Tóm tắt M3 & Biên nhận M4
│   │   └── js/
│   │       ├── api-client.js           # Wrapper fetch() tự gắn X-CSRF-Token, xử lý lỗi chuẩn, không dùng localStorage lưu token
│   │       ├── disclaimers.js          # Render 7 khối Disclaimer khóa cứng (đồng bộ với /api/v1/public/bootstrap)
│   │       ├── router.js               # Client router cho toàn bộ tuyến M1..M6
│   │       └── views/                  # M1 Home, M2 Estimator, M3 Triage, M4 QuickLookup/ClientPortal/Privacy, M5 Knowledge/Legal, M6 AdminOps
│   └── api/                            # [PHA 4b ONLY] FastAPI Core Backend
│       ├── __init__.py
│       ├── main.py                     # Khởi tạo FastAPI, middleware security headers, no-store, local static mount (chỉ khi APP_ENV=local)
│       ├── config.py                   # Pydantic Settings đọc biến môi trường (phân tách Local/Staging/Prod)
│       ├── security/                   # Argon2id, Session/CSRF, TOTP MFA, RBAC 8 vai trò, Ownership, Rate-limit, Anti-bot
│       ├── routers/                    # public.py, estimator.py, triage.py, auth.py, client_portal.py, privacy.py, webhooks.py, admin_ops.py
│       └── adapters/                   # payment_adapter.py (VietQR/VNPay HMAC), zalo_adapter.py, turnstile_adapter.py, signature_adapter.py
├── packages/
│   ├── database/                       # [PHA 4b ONLY] SQLAlchemy 2.0 Models & Repositories tách 4 kho C1–C4
│   │   ├── __init__.py
│   │   ├── engine.py                   # Dual-engine factory (SQLite 2 tệp Local vs Postgres 4 schemas Staging/Prod)
│   │   ├── models_core.py              # Kho 1: core_ops
│   │   ├── models_pii.py               # Kho 2: pii_vault
│   │   ├── models_doc.py               # Kho 3: doc_meta
│   │   ├── models_audit.py             # Kho 4: worm_audit + Trigger chặn UPDATE/DELETE + Hash-Chain writer/verifier
│   │   ├── migrations/                 # Alembic migrations
│   │   └── seed.py                     # Seed dữ liệu mẫu (Lương cơ sở 2.530.000đ NĐ 161/2026, 3 gói, 4 bài viết, 10 FAQ, 5 trang pháp lý, tài khoản demo)
│   └── shared/                         # [PHA 4b khởi tạo theo Gate 1–2; Pha 4a/4c CHỈ ĐỌC]
│       ├── __init__.py
│       ├── constants.py                # 8 Roles, 11 Case Statuses, 7 Disclaimers khóa cứng, Error Codes, Retention Rules
│       ├── crypto.py                   # AES-256-GCM Envelope Encryption, KMS Adapter, HMAC Blind Index
│       └── dto.py                      # Pydantic DTOs dùng chung giữa apps/api và services/
├── services/                           # [PHA 4c ONLY] 3 Domain Engines độc lập
│   ├── __init__.py
│   ├── triage_engine/                  # Rule Engine sàng lọc nhu cầu F&B/Acoustic -> Tóm tắt + Checklist + Đầu mối
│   ├── cost_estimator/                 # Reference Cost Estimator Phụ lục II NĐ 17/2023 + 4 test case chuẩn
│   └── document_vault/                 # Magic Bytes + Allow-list + AES-256-GCM + Signed URL + Storage Adapters (Local/Vercel Blob/VN S3)
├── tests/                              # Unit & Integration Tests (Pha 4b viết cho api/db; Pha 4c viết trong services/*/tests/)
└── qa_reports/                         # [PHA 5 ONLY — qa-agent-team] Báo cáo QA Read-Only
```

### 3.2. Ma trận Phân vùng Sở hữu 0 Xung đột (Single-Owner Ownership Matrix cho Pha 4)

| Agent | Phạm vi Quyền Ghi Duy nhất | Quyền Đọc | Quy tắc Chống Xung đột |
| :--- | :--- | :--- | :--- |
| **`web-frontend-builder` (Pha 4a)** | `tuneright/apps/web/**` | `docs/**`, `packages/shared/constants.py` | **CẤM** chạm `apps/api/`, `services/`, `packages/`, `vercel.json`, `pyproject.toml`. Không viết inline `<script>` để tuân thủ CSP nghiêm ngặt. |
| **`web-backend-core` (Pha 4b)** | `tuneright/apps/api/**`, `tuneright/packages/database/**`, `tuneright/packages/shared/**`, `tuneright/api/index.py`, `tuneright/tests/api/**`, và tệp cấu hình gốc (`pyproject.toml`, `vercel.json`, `.env.example`, `.gitignore`, `.github/workflows/ci.yml`) | `docs/**`, `services/**` *(chỉ import giao diện đã khóa ở Mục 6)* | **CẤM** sửa `apps/web/**` và `services/**`. Khởi tạo `packages/shared/` bám sát 100% hằng số & DTO tại Gate 2. |
| **`web-domain-service` (Pha 4c)** | `tuneright/services/**` *(bao gồm unit tests riêng trong `services/*/tests/`)* | `docs/**`, `packages/shared/**` | **CẤM** sửa `apps/web/**`, `apps/api/**`, `packages/database/**`, `pyproject.toml`. Chỉ dùng thư viện đã chốt trong bảng Mục 1.2. |
| **`qa-agent-team` (Pha 5)** | `tuneright/qa_reports/**` | Toàn bộ repo `tuneright/` **(Chỉ đọc 100%)** | Tuyệt đối không sửa bất kỳ tệp mã nguồn nào. |

### 3.3. Đặc tả Cấu hình `vercel.json` (Chuẩn Deploy 1 Chạm & Security Headers)

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "outputDirectory": "apps/web",
  "cleanUrls": true,
  "trailingSlash": false,
  "functions": {
    "api/index.py": {
      "maxDuration": 15,
      "excludeFiles": "{docs/**,qa_reports/**,tests/**,.local_vault/**,.local_db/**,*.db,*.docx,apps/web/**}"
    }
  },
  "rewrites": [
    { "source": "/api/(.*)", "destination": "/api/index.py" },
    { "source": "/du-toan-chi-phi", "destination": "/index.html" },
    { "source": "/sang-loc", "destination": "/index.html" },
    { "source": "/tra-cuu-ho-so", "destination": "/index.html" },
    { "source": "/kien-thuc", "destination": "/index.html" },
    { "source": "/kien-thuc/(.*)", "destination": "/index.html" },
    { "source": "/hoi-dap", "destination": "/index.html" },
    { "source": "/phap-ly/(.*)", "destination": "/index.html" },
    { "source": "/khach-hang/(.*)", "destination": "/index.html" },
    { "source": "/quan-tri", "destination": "/index.html" },
    { "source": "/quan-tri/(.*)", "destination": "/index.html" }
  ],
  "headers": [
    {
      "source": "/(.*)",
      "headers": [
        {
          "key": "Content-Security-Policy",
          "value": "default-src 'self'; script-src 'self' https://challenges.cloudflare.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; connect-src 'self' https://challenges.cloudflare.com; frame-src https://challenges.cloudflare.com; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'; upgrade-insecure-requests"
        },
        { "key": "Strict-Transport-Security", "value": "max-age=63072000; includeSubDomains; preload" },
        { "key": "X-Content-Type-Options", "value": "nosniff" },
        { "key": "X-Frame-Options", "value": "DENY" },
        { "key": "Referrer-Policy", "value": "strict-origin-when-cross-origin" },
        { "key": "Permissions-Policy", "value": "camera=(), microphone=(), geolocation=(), payment=(), usb=()" }
      ]
    },
    {
      "source": "/(api|khach-hang|quan-tri)/(.*)",
      "headers": [
        { "key": "Cache-Control", "value": "no-store, private, max-age=0" },
        { "key": "Pragma", "value": "no-cache" }
      ]
    },
    {
      "source": "/assets/(.*)",
      "headers": [
        { "key": "Cache-Control", "value": "public, max-age=86400, stale-while-revalidate=604800" }
      ]
    }
  ]
}
```

> **Lưu ý về `api/index.py` & Chế độ Local Dev:**
> - `tuneright/api/index.py` chỉ gồm 5 dòng sạch: thiết lập `sys.path` trỏ về thư mục gốc repo `tuneright/` và `from apps.api.main import app` để Vercel tự nhận diện FastAPI ASGI app.
> - Trên máy Windows Local (`APP_ENV=local`), người dùng chạy duy nhất **1 lệnh**: `py -m uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000`. Khi `APP_ENV == "local"`, `apps/api/main.py` tự gắn phục vụ tệp tĩnh từ `apps/web/` và SPA fallback `/index.html` kèm đúng bộ Security Headers trên; khi `APP_ENV in ("staging", "production")`, FastAPI không mount static để Vercel CDN đảm nhận trực tiếp.

### 3.4. Danh mục Biến Môi trường Chuẩn (`.env.example` — Tương thích `vercel env`)

| Biến Môi trường | Loại trên Vercel | Bắt buộc ở | Mô tả & Quy tắc Bảo mật |
| :--- | :---: | :---: | :--- |
| `APP_ENV` | `Config` | All | `local` / `staging` / `production`. Khi `!= production` hệ thống **bắt buộc bật Banner `DISC_STAGING`**. |
| `APP_BASE_URL` | `Config` | All | URL gốc phục vụ CORS/Origin check & tạo Signed URL (Local: `http://127.0.0.1:8000`). |
| `CORE_DATABASE_URL` | `Secret` | All | Local: `sqlite:///./.local_db/core_ops.db`; Staging/Prod: `postgresql+psycopg://...` (role `core_ops`). |
| `PII_DATABASE_URL` | `Secret` | All | Local: `sqlite:///./.local_db/pii_audit_vault.db`; Staging/Prod: `postgresql+psycopg://...` (role `pii_vault` — Production đặt tại **IDC Việt Nam**). |
| `AUDIT_DATABASE_URL` | `Secret` | All | Staging/Prod: `postgresql+psycopg://...` (role `worm_audit` chỉ có `INSERT/SELECT`). Local dùng chung tệp `pii_audit_vault.db` có Trigger WORM. |
| `STORAGE_BACKEND` | `Config` | All | `local_vault` (Local) / `vercel_blob_private` (Staging) / `vn_s3_private` (Production VN IDC). |
| `BLOB_READ_WRITE_TOKEN` | `Secret` | Staging | Token Vercel Blob Private Store (hoặc OIDC `BLOB_STORE_ID`). |
| `VN_S3_ENDPOINT_URL`, `VN_S3_BUCKET`, `VN_S3_ACCESS_KEY`, `VN_S3_SECRET_KEY` | `Secret` | Prod | Kết nối S3-compatible Encrypted Bucket đặt tại Viettel IDC / VNPT Cloud / FPT Cloud. |
| `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` | `Secret` | Staging/Prod | Rate limiting phân tán & danh sách thu hồi phiên (Local tự động fallback In-Memory). |
| `KMS_PROVIDER` | `Config` | All | `env_local` (Local/Staging) / `vn_cloud_kms` (Production). |
| `TUNERIGHT_ACTIVE_KEY_VERSION` | `Config` | All | Phiên bản KEK đang kích hoạt (mặc định `1`). |
| `TUNERIGHT_KEK_V1` | `Secret` | All | Khóa KEK 256-bit (32 bytes dạng hex/base64url) bọc DEK cho PII & Document Vault. **Tuyệt đối không commit**. |
| `TUNERIGHT_BLIND_INDEX_KEY` | `Secret` | All | Khóa bí mật 256-bit riêng biệt cho HMAC-SHA256 Blind Index (`email_hmac`, `phone_last4_hmac`). |
| `TUNERIGHT_AUDIT_HMAC_KEY` | `Secret` | All | Khóa bí mật 256-bit riêng biệt cho chuỗi băm `SHA-256 Hash-Chain` của WORM Audit Logs. |
| `TUNERIGHT_SESSION_SECRET` | `Secret` | All | Khóa ký cookie phiên & token tải tệp ngắn hạn (32+ bytes). |
| `PAYMENT_ADAPTER_MODE` | `Config` | All | `simulated` (Local/Staging) / `live` (Production). |
| `PAYMENT_WEBHOOK_HMAC_SECRET` | `Secret` | All | Khóa bí mật xác thực chữ ký `X-TuneRight-Signature` cho Webhook VietQR/VNPay. |
| `ZALO_ADAPTER_MODE` | `Config` | All | `simulated` (Local/Staging) / `oa_live` (Production). |
| `TURNSTILE_ENABLED`, `TURNSTILE_SITE_KEY`, `TURNSTILE_SECRET_KEY` | `Config`/`Secret` | Staging/Prod | Mặc định `false` ở Local (dùng Honeypot + min-time + rate-limit); bật `true` khi gắn Cloudflare Turnstile thật. |

> **Quy tắc `.gitignore` & GitHub Actions CI (`.github/workflows/ci.yml`):**
> - `.gitignore` bắt buộc chặn: `.env`, `.env.*` (ngoại trừ `!.env.example`), `.local_db/`, `.local_vault/`, `*.db`, `*.sqlite*`, `*.pem`, `*.key`, `.venv/`, `__pycache__/`, `.pytest_cache/`, `.vercel/`.
> - `.github/workflows/ci.yml` chạy tự động trên mọi `push` và `pull_request`: *(1)* Quét lộ secret (regex + kiểm tra không có `.env` / `.db` trong git tree), *(2)* `ruff check .` (lint & bảo mật tĩnh Bandit rules `S`), *(3)* `pytest -q` (unit tests 3 Domain Services + integration tests API + security/IDOR/RBAC/WORM tests), *(4)* Kiểm tra hợp lệ cú pháp JSON của `vercel.json` và import sạch `api.index:app`.

---

## 4. Thiết kế Cơ sở Dữ liệu Chi tiết (ERD & 4 Kho Dữ liệu C1–C4)

### 4.1. Sơ đồ Quan hệ Thực thể (ERD — 4 Kho Tách biệt)

```mermaid
erDiagram
    %% ===== KHO 1: CORE OPS DB (core_ops — C1/C2) =====
    BASE_SALARY_CONFIGS {
        uuid id PK
        int amount_vnd
        string decree_ref
        date effective_from
        date effective_to
        boolean is_active
        uuid created_by_user_id
    }
    SERVICE_PACKAGES {
        string code PK
        string name_vi
        int fee_min_vnd
        int fee_max_vnd
        string billing_unit
        boolean is_active
    }
    TRIAGE_LEADS {
        uuid id PK
        string case_code UK
        uuid owner_user_id
        string venue_type
        string region_code
        float area_sqm
        json usage_modes_json
        string recommended_package_code FK
        string status
        uuid assigned_sales_id
        datetime created_at
    }
    CASES {
        uuid id PK
        string case_code UK
        uuid lead_id FK
        uuid owner_user_id
        string package_code FK
        string current_status
        int step_number
        boolean is_representative_submission
        uuid assigned_sales_id
        uuid assigned_operator_id
        date license_expiry_date
        datetime created_at
    }
    CASE_STEP_EVENTS {
        uuid id PK
        uuid case_id FK
        string from_status
        string to_status
        uuid actor_user_id
        string actor_role
        string public_note
        string internal_note
        datetime created_at
    }
    CASE_CHECKLISTS {
        uuid id PK
        uuid case_id FK
        string item_code
        string title_vi
        boolean is_required
        string status
        uuid linked_document_id
    }
    ACOUSTIC_SETLISTS {
        uuid id PK
        uuid case_id FK
        string song_title
        string composer_author
        int duration_seconds
        date performance_date
        uuid source_document_id
    }
    REFERENCE_ROYALTY_ESTIMATES {
        uuid id PK
        uuid lead_id FK
        uuid case_id FK
        uuid base_salary_config_id FK
        string venue_type
        string region_code
        float area_sqm
        float raw_coeff
        float capped_coeff
        float region_factor
        int estimated_annual_vnd
        string disclaimer_code
    }
    SERVICE_FEE_INVOICES {
        uuid id PK
        string invoice_code UK
        uuid case_id FK
        string package_code FK
        int amount_vnd
        string status
        string payment_method
        string idempotency_key UK
        uuid receipt_document_id
        string refund_policy_tier
        int refund_amount_vnd
        uuid approved_by_finance_id
        string disclaimer_code
    }
    PAYMENT_WEBHOOK_EVENTS {
        uuid id PK
        string provider
        string event_id UK
        string idempotency_key UK
        boolean signature_valid
        string payload_sha256
        datetime processed_at
    }
    POWER_OF_ATTORNEYS {
        uuid id PK
        uuid case_id FK
        uuid document_id
        string status
        string scope_summary
        boolean includes_royalty_payment
        date valid_from
        date valid_until
        json legal_checklist_6_json
        uuid reviewed_by_legal_id
        datetime revoked_at
    }

    %% ===== KHO 2: PII & CONSENT VAULT (pii_vault — C3) =====
    USERS {
        uuid id PK
        string email_enc
        string email_hmac UK
        string password_hash
        string role
        boolean mfa_enabled
        boolean mfa_enforced
        string mfa_secret_enc
        int failed_login_count
        datetime locked_until
    }
    USER_SESSIONS {
        uuid id PK
        uuid user_id FK
        string session_token_hash UK
        string csrf_token_hash
        boolean mfa_verified
        datetime expires_at
        datetime revoked_at
    }
    PII_PROFILES {
        uuid id PK
        uuid user_id
        uuid lead_id
        uuid case_id
        string full_name_enc
        string phone_enc
        string phone_last4_hmac
        string email_enc
        string venue_name_enc
        string venue_address_enc
        string cccd_number_enc
        int key_version
        string wrapped_dek
        datetime anonymized_at
    }
    CONSENT_RECORDS {
        uuid id PK
        uuid subject_ref_id
        uuid user_id
        uuid lead_id
        string purpose_code
        string policy_version
        string action
        string consent_text_sha256
        string ip_hash
        datetime recorded_at
    }
    DSAR_REQUESTS {
        uuid id PK
        uuid user_id FK
        string request_type
        string status
        datetime due_at
        uuid legal_reviewer_id
        uuid finance_reviewer_id
        datetime completed_at
    }

    %% ===== KHO 3: PRIVATE DOCUMENT VAULT (doc_meta — C4) =====
    DOCUMENTS {
        uuid id PK
        uuid case_id
        uuid owner_user_id
        uuid uploaded_by_user_id
        string doc_type
        string classification
        string storage_provider
        string storage_object_key
        string original_filename_enc
        string mime_type
        boolean magic_bytes_verified
        int size_bytes
        string plaintext_sha256
        int key_version
        string wrapped_dek
        datetime retention_until
        datetime deleted_at
    }
    SIGNED_DOWNLOAD_TOKENS {
        uuid id PK
        string token_hash UK
        uuid document_id FK
        uuid issued_to_user_id
        datetime expires_at
        datetime used_at
    }

    %% ===== KHO 4: WORM AUDIT STORE (worm_audit — C3/C4) =====
    AUDIT_LOGS {
        bigint seq_no PK
        uuid id UK
        datetime occurred_at
        uuid actor_id
        string actor_role
        string action
        string resource_type
        string resource_id
        uuid case_id
        string outcome
        string prev_hash
        string entry_hash
    }

    SERVICE_PACKAGES ||--o{ TRIAGE_LEADS : recommends
    SERVICE_PACKAGES ||--o{ CASES : uses
    SERVICE_PACKAGES ||--o{ SERVICE_FEE_INVOICES : bills
    TRIAGE_LEADS ||--o| CASES : converts_to
    CASES ||--o{ CASE_STEP_EVENTS : tracks
    CASES ||--o{ CASE_CHECKLISTS : contains
    CASES ||--o{ ACOUSTIC_SETLISTS : lists
    CASES ||--o{ REFERENCE_ROYALTY_ESTIMATES : estimates_separately
    BASE_SALARY_CONFIGS ||--o{ REFERENCE_ROYALTY_ESTIMATES : parameterizes
    CASES ||--o{ SERVICE_FEE_INVOICES : bills_service_fee_only
    CASES ||--o{ POWER_OF_ATTORNEYS : authorizes
    USERS ||--o{ USER_SESSIONS : holds
    USERS ||--o{ DSAR_REQUESTS : submits
    DOCUMENTS ||--o{ SIGNED_DOWNLOAD_TOKENS : issues
```

> **Lưu ý thiết kế Liên kho (Cross-Store Loose Coupling):** Không tạo khóa ngoại vật lý (SQL `FOREIGN KEY`) xuyên giữa 4 kho `core_ops`, `pii_vault`, `doc_meta`, `worm_audit`. Mọi liên kết liên kho dùng `UUID` chuẩn hóa để khi chuyển sang **Hybrid Data Residency tại Việt Nam** (Pha 6), `pii_vault` và `worm_audit` chạy trên cụm máy chủ PostgreSQL độc lập mà không cần sửa 1 dòng schema nào.

### 4.2. Đặc tả Chi tiết Các Thực thể Trọng yếu, Ràng buộc & Dữ liệu Khởi tạo (Seed Data)

#### A. Kho 1 — `core_ops` (Dữ liệu C1/C2)
1. **`base_salary_configs` (C1 — Tham số Lương cơ sở động):**
   - `amount_vnd INT NOT NULL CHECK (amount_vnd > 0)`, `decree_ref VARCHAR(120) NOT NULL`, `effective_from DATE NOT NULL`, `effective_to DATE NULL`, `is_active BOOLEAN NOT NULL`.
   - **Seed Data bắt buộc (khớp Gate 1):**
     - Bản ghi lịch sử: `2340000`, `Nghị định 73/2024/NĐ-CP`, `2024-07-01` → `2026-06-30`, `is_active = false`.
     - Bản ghi hiện hành mặc định: **`2530000`**, **`Nghị định 161/2026/NĐ-CP`**, `2026-07-01` → `NULL`, **`is_active = true`**.
2. **`service_packages` (C1 — Khung phí dịch vụ TuneRight):**
   - `PKG_SCREENING`: `0 – 0 VNĐ` (*Sàng lọc nhu cầu ban đầu — Miễn phí*).
   - `PKG_BGM_YEARLY`: `300.000 – 500.000 VNĐ / quán / năm` (*Hỗ trợ trường hợp sử dụng nhạc nền*).
   - `PKG_ACOUSTIC_SHOW`: `500.000 – 1.500.000 VNĐ / show` (*Hỗ trợ chương trình Acoustic / đêm nhạc nhỏ*).
3. **`cases` (C2 — Máy trạng thái 5 bước + 4 Guardrail cứng):**
   - `current_status` bị khóa cứng bởi `CHECK` gồm đúng 11 giá trị: `SCREENING_SUBMITTED`, `STEP_1_RECEIVED`, `STEP_2_CLASSIFIED`, `STEP_3_MAPPED`, `STEP_4_SUPPORTING`, `STEP_5_HANDOVER`, `RENEWAL_TRACKING`, `CANCELLED_BEFORE_PAYMENT`, `CANCELLED_REFUND_PENDING`, `CANCELLED_REFUNDED`, `ON_HOLD_MISSING_DOCS`.
   - **Guardrail 1 (Khóa đại diện nộp thay — BLDS 2015):** Bất kỳ thao tác đặt `is_representative_submission = true` hoặc chuyển sang nộp thay tại `STEP_4_SUPPORTING` bắt buộc truy vấn bảng `power_of_attorneys` xác nhận tồn tại bản ghi có `status = 'POA_APPROVED'`, `valid_from <= CURRENT_DATE <= valid_until` và `revoked_at IS NULL`. Thiếu điều kiện → trả `409 Conflict (POA_NOT_APPROVED / POA_EXPIRED)` và ghi Audit Log.
   - **Guardrail 4 (Nhắc gia hạn tự động):** Khi chuyển sang `STEP_5_HANDOVER` với `package_code = 'PKG_BGM_YEARLY'` và có `license_expiry_date`, hệ thống tạo 2 bản ghi nhắc lịch tại `license_expiry_date - 30 days` và `license_expiry_date - 7 days` trong bảng `renewal_reminders`.
4. **`reference_royalty_estimates` vs `service_fee_invoices` (Guardrail 2 & Guardrail 3):**
   - Tách biệt hoàn toàn thành 2 bảng độc lập. `service_fee_invoices` chỉ ghi nhận phí dịch vụ hỗ trợ của TuneRight (`amount_vnd` nằm trong khung dịch vụ), bắt buộc có `disclaimer_code = 'DISC_INVOICE'`.
   - **Guardrail 3 (Mốc hoàn phí dịch vụ):**
     - Hồ sơ chưa đạt `STEP_3_MAPPED` (`step_number < 3`) → `refund_policy_tier = 'FULL_100'`, gợi ý hoàn `100%`.
     - Hồ sơ đang ở `STEP_3_MAPPED` hoặc `STEP_4_SUPPORTING` (`step_number IN (3, 4)`) → `refund_policy_tier = 'PARTIAL_50_OR_OFFSET'`, gợi ý hoàn `50%` (hoặc số tiền đối trừ do `FINANCE_ACCOUNTING` phê duyệt kèm `refund_reason` bắt buộc).
     - Hồ sơ đã ở `STEP_5_HANDOVER` hoặc `RENEWAL_TRACKING` (`step_number >= 5`) → `refund_policy_tier = 'NO_REFUND_0'`, từ chối tạo yêu cầu hoàn phí (`409 REFUND_NOT_ELIGIBLE`).
5. **`power_of_attorneys` (C2 Metadata trỏ tài liệu C4 — BLDS 2015):**
   - `legal_checklist_6_json` lưu đầy đủ 6 khóa boolean bắt buộc: `authorized_signatory_match`, `clear_identity_unmodified`, `scope_matches_case`, `valid_dates_specified`, `no_royalty_collection_clause`, `wet_signature_and_stamp_present`. Khi `LEGAL_RISK` bấm `POA_APPROVED`, server **bắt buộc** xác minh cả 6 cờ đều `true`, `includes_royalty_payment == false` (trừ trường hợp ghi rõ thỏa thuận riêng được duyệt đặc biệt có ghi chú pháp lý) và `valid_until > CURRENT_DATE`.
6. **`knowledge_articles` & `legal_pages` (C1 — Module M5):**
   - Seed sẵn tối thiểu **4 bài viết hướng dẫn trung tính**, **10 câu hỏi FAQ** và **5 trang pháp lý bắt buộc** (`/phap-ly/gioi-han-vai-tro`, `/phap-ly/dieu-kien-giao-dich`, `/phap-ly/chinh-sach-phi-va-hoan-tien`, `/phap-ly/chinh-sach-bao-ve-du-lieu`, `/phap-ly/thong-tin-chu-so-huu`) sử dụng đúng thẻ giữ chỗ `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...]` đã khóa ở Gate 1.

#### B. Kho 2 — `pii_vault` (Dữ liệu C3 — Luật 91/2025/QH15)
1. **`users`:** `role` khóa `CHECK` đúng 7 vai trò có tài khoản (`CLIENT_OWNER`, `ADMIN_COORDINATOR`, `SALES_ADVISOR`, `LEGAL_RISK`, `FINANCE_ACCOUNTING`, `CUSTOMER_CARE`, `CASE_OPERATOR`; `GUEST` là ẩn danh không lưu DB). Tự động đặt `mfa_enforced = true` cho `ADMIN_COORDINATOR`, `LEGAL_RISK`, `FINANCE_ACCOUNTING`.
2. **`pii_profiles`:** Lưu toàn bộ PII dạng ciphertext `AES-256-GCM` kèm `wrapped_dek`, `key_version` và `phone_last4_hmac` (đánh index phục vụ Tra cứu nhanh M4). Khi thực thi xóa dữ liệu **DSAR (Điều 4 Luật 91/2025)**:
   - Xóa trắng các trường `full_name_enc`, `phone_enc`, `phone_last4_hmac`, `email_enc`, `venue_address_enc`, `cccd_number_enc`, hủy `wrapped_dek` (*Crypto-Shredding*) và ghi `anonymized_at = NOW()`.
   - Bảo toàn mã định danh kỹ thuật trên `service_fee_invoices` (nghĩa vụ lưu chứng từ kế toán 05–10 năm) và `audit_logs` (nghĩa vụ NĐ 53/2022 ≥ 24 tháng) với thông báo giải trình rõ trạng thái `PARTIALLY_COMPLETED_LEGAL_HOLD` cho chủ thể dữ liệu.
3. **`consent_records` (Append-Only):** Không bao giờ sửa đè bản ghi cũ; khi khách rút đồng ý, hệ thống **chèn bản ghi mới** có `action = 'WITHDRAWN'`, giữ nguyên lịch sử chứng cứ tối thiểu **36 tháng**.

#### C. Kho 3 — `doc_meta` & Encrypted Storage Backend (Dữ liệu C4)
- Giới hạn tuyệt đối: kích thước `<= 10 MB` (`10,485,760 bytes`), định dạng Allow-list duy nhất: `.pdf`, `.jpg`, `.jpeg`, `.png`, `.docx`, `.csv` — **cấm tuyệt đối** `.svg`, `.html`, `.htm`, `.js`, `.exe`, `.php`, `.sh`, `.bat`, `.zip` (trừ cấu trúc `.docx` được xác thực rõ nội bộ `[Content_Types].xml` + `word/document.xml`).
- `retention_until` mặc định thiết lập tự động = `ngày hoàn tất Bước 5 + 12 tháng` cho CCCD/ĐKKD/POA (khớp Gate 1).
- `signed_download_tokens`: `expires_at <= issued_at + 300 seconds` (≤ 5 phút), sinh từ 32 bytes ngẫu nhiên (`secrets.token_urlsafe(32)`), lưu DB dưới dạng `SHA-256(token)`.

#### D. Kho 4 — `worm_audit` (Append-Only Hash-Chained)
- Lưu mọi sự kiện bảo mật và nghiệp vụ trọng yếu: `AUTH_LOGIN_SUCCESS`, `AUTH_LOGIN_FAILED`, `AUTH_ACCOUNT_LOCKED`, `AUTH_MFA_VERIFIED`, `RBAC_ACCESS_DENIED`, `IDOR_ATTEMPT_DETECTED`, `TRIAGE_SUBMITTED`, `CASE_CREATED`, `CASE_STEP_CHANGED`, `POA_UPLOADED`, `POA_APPROVED`, `POA_REJECTED`, `POA_REVOKED`, `DOC_UPLOADED`, `DOC_SIGNED_URL_ISSUED`, `DOC_DOWNLOADED`, `DOC_DELETED`, `INVOICE_CREATED`, `PAYMENT_WEBHOOK_VERIFIED`, `PAYMENT_CONFIRMED`, `REFUND_PROCESSED`, `BASE_SALARY_UPDATED`, `CONSENT_GRANTED`, `CONSENT_WITHDRAWN`, `DSAR_CREATED`, `DSAR_PROCESSED`.
- **Quy tắc vệ sinh Log:** `metadata_json` **TUYỆT ĐỐI KHÔNG** chứa mật khẩu, session token, TOTP secret, nội dung tệp hay PII dạng văn bản rõ (chỉ lưu `UUID`, mã hành động, trạng thái cũ → mới và lý do nghiệp vụ).

---

## 5. Đặc tả API Contracts Chuẩn OpenAPI-Style (`/api/v1/*`)

*(Đây là hợp đồng khóa giữa Pha 4a Frontend và Pha 4b Backend. Mọi lệch tên trường hoặc mã trạng thái HTTP đều bị tính là lỗi tại Pha 5).*

### 5.1. Quy ước Chung & Bảng Mã lỗi Chuẩn hóa
- **Base URL:** Relative `/api/v1` (tự động khớp Local `http://127.0.0.1:8000/api/v1` và mọi Preview/Production URL trên Vercel).
- **Authentication & CSRF:**
  - Cookie phiên: `tr_session` (`HttpOnly`, `Secure` khi HTTPS, `SameSite=Lax`, `Path=/`, TTL `8 giờ` cho nội bộ, `24 giờ` cho chủ quán).
  - CSRF: Mọi request `POST`, `PUT`, `PATCH`, `DELETE` đã đăng nhập bắt buộc gửi header `X-CSRF-Token` (Frontend lấy từ `GET /api/v1/auth/me` trong bộ nhớ RAM — **tuyệt đối không dùng `localStorage`**).
- **Error Envelope thống nhất:**
```json
{
  "error": {
    "code": "POA_NOT_APPROVED",
    "message": "Không thể kích hoạt đại diện nộp hồ sơ khi chưa có Giấy ủy quyền hợp lệ được Bộ phận Pháp lý phê duyệt.",
    "details": [],
    "request_id": "req_01JXYZ9A2B3C4D5E"
  }
}
```
- **Bảng Mã lỗi Chuẩn:**
  - `400`: `VALIDATION_ERROR`, `CONSENT_REQUIRED`, `FILE_TYPE_NOT_ALLOWED`, `FILE_MAGIC_MISMATCH`, `BOT_CHECK_FAILED`
  - `401`: `AUTH_REQUIRED`, `AUTH_INVALID_CREDENTIALS`, `AUTH_MFA_REQUIRED`, `AUTH_MFA_INVALID`, `WEBHOOK_SIGNATURE_INVALID`
  - `403`: `RBAC_FORBIDDEN`, `OWNERSHIP_DENIED`, `CSRF_INVALID`, `DOCUMENT_CLASSIFICATION_FORBIDDEN`
  - `404`: `RESOURCE_NOT_FOUND` *(ưu tiên trả 404/403 thống nhất để chống dò IDOR)*
  - `409`: `POA_NOT_APPROVED`, `POA_EXPIRED`, `INVALID_STATE_TRANSITION`, `REFUND_NOT_ELIGIBLE`, `DUPLICATE_IDEMPOTENCY_KEY`
  - `413`: `FILE_TOO_LARGE` (> 10 MB)
  - `423`: `AUTH_ACCOUNT_LOCKED` (khóa tạm 15 phút sau 5 lần sai)
  - `429`: `RATE_LIMIT_EXCEEDED` (kèm header `Retry-After`)

### 5.2. Danh mục Endpoint Chi tiết

#### Nhóm 1 — Hệ thống, Bootstrap & Nội dung Công khai (C1)

| Method & Path | Quyền | Rate Limit | Mục đích & Hợp đồng Chính |
| :--- | :---: | :---: | :--- |
| `GET /api/health` | `GUEST` | 60/min | Trả `{ "status": "ok", "app_env": "...", "db_core": "ok", "db_pii": "ok", "storage_backend": "..." }` (0 secret). |
| `GET /api/v1/public/bootstrap` | `GUEST` | 60/min | Trả `app_env`, `staging_banner_enabled`, 7 khối `disclaimers` khóa cứng (`DISC_FOOTER`..`DISC_STAGING`), `active_base_salary` (`2530000`, NĐ 161/2026), 3 `service_packages`, `survey_citation_text`, `turnstile_enabled`, `turnstile_site_key`, `owner_placeholders`. |
| `GET /api/v1/public/knowledge?topic=&q=` | `GUEST` | 60/min | Danh sách bài viết M5 & FAQ (≥ 4 bài, ≥ 10 FAQ); mỗi item đính kèm `disclaimer_code: "DISC_ARTICLE"`. |
| `GET /api/v1/public/knowledge/{slug}` | `GUEST` | 60/min | Chi tiết bài viết kèm nội dung nguyên văn `disclaimer_text` khóa cứng. |
| `GET /api/v1/public/legal/{slug}` | `GUEST` | 60/min | Trả 1 trong 5 trang pháp lý (`gioi-han-vai-tro`, `dieu-kien-giao-dich`, `chinh-sach-phi-va-hoan-tien`, `chinh-sach-bao-ve-du-lieu`, `thong-tin-chu-so-huu`) kèm `version`, `effective_date`, `printable: true`. |

#### Nhóm 2 — Công cụ Dự toán Chi phí Tham khảo M2 (C1)

- **`POST /api/v1/estimator/calculate`** (`GUEST`, Rate limit: `60/min/IP`, SLA `< 300ms`)
  - **Request JSON:**
    ```json
    {
      "venue_type": "CAFE_BEVERAGE",
      "region_code": "HN_HCMC",
      "area_sqm": 40,
      "usage_mode": "BGM_ONLY"
    }
    ```
    *(Giá trị hợp lệ: `venue_type` ∈ `["CAFE_BEVERAGE", "RESTAURANT_LOUNGE"]`; `region_code` ∈ `["HN_HCMC", "URBAN_1", "URBAN_2", "URBAN_3", "REMOTE"]`; `1 <= area_sqm <= 10000`; `usage_mode` ∈ `["BGM_ONLY", "LIVE_ACOUSTIC", "BOTH"]`).*
  - **Response JSON (`200 OK`) — Tách bạch tuyệt đối 2 khoản (Guardrail 2, KHÔNG có `combined_total`):**
    ```json
    {
      "usage_mode": "BGM_ONLY",
      "reference_royalty": {
        "applicable": true,
        "estimated_annual_vnd": 3415500,
        "base_salary_vnd": 2530000,
        "decree_ref": "Nghị định 161/2026/NĐ-CP",
        "effective_from": "2026-07-01",
        "raw_coeff": 1.35,
        "capped_coeff": 1.35,
        "is_capped_at_8x": false,
        "region_factor": 1.0,
        "payable_to": "Tổ chức đại diện tập thể quyền (VCPMC, RIAV...) hoặc Chủ thể quyền có thẩm quyền",
        "formula_steps": [
          "15 m² đầu tiên: hệ số 0,35",
          "25 m² tiếp theo (15–40 m²): 25 × 0,04 = 1,00",
          "Tổng hệ số diện tích: 1,35 (dưới trần 8,00)",
          "Áp hệ số khu vực Hà Nội / TP.HCM (100%): 1,35 × 2.530.000 × 1,00 = 3.415.500 VNĐ/năm"
        ],
        "live_acoustic_note": null
      },
      "tuneright_service_fee": {
        "package_code": "PKG_BGM_YEARLY",
        "package_name": "Hỗ trợ trường hợp sử dụng nhạc nền",
        "fee_min_vnd": 300000,
        "fee_max_vnd": 500000,
        "billing_unit": "quán/năm",
        "excludes_royalty": true
      },
      "disclaimer": {
        "code": "DISC_ESTIMATOR",
        "locked": true,
        "text": "Lưu ý quan trọng: Kết quả tiền bản quyền hiển thị ở trên chỉ là mức dự kiến tham khảo..."
      }
    }
    ```
  - *(Khi `usage_mode == "LIVE_ACOUSTIC"`, `reference_royalty.applicable = false`, `estimated_annual_vnd = null`, điền rõ `live_acoustic_note` giải thích phụ thuộc danh mục tác phẩm/quy mô & trả `PKG_ACOUSTIC_SHOW` `500.000 – 1.500.000 VNĐ/show`).*

#### Nhóm 3 — Sàng lọc Nhu cầu Miễn phí M3 & Tra cứu Nhanh M4

- **`POST /api/v1/triage/submit`** (`GUEST`/`CLIENT_OWNER`, Rate limit: `5/10min/IP`, `Cache-Control: no-store`)
  - **Request JSON:**
    ```json
    {
      "venue_name": "Cà phê Giai Điệu Demo",
      "venue_type": "CAFE_BEVERAGE",
      "region_code": "HN_HCMC",
      "district_city": "Quận 3, TP.HCM",
      "area_sqm": 45,
      "usage_modes": ["BGM_RECORDED", "LIVE_ACOUSTIC"],
      "music_sources": ["SPOTIFY_PERSONAL", "LIVE_BAND"],
      "acoustic_frequency": "2 đêm/tháng",
      "support_preference": "GUIDED_SELF_SUBMIT",
      "contact_name": "Nguyễn Văn Demo",
      "contact_phone": "0909123456",
      "contact_email": "demo@example.vn",
      "preferred_channel": "ZALO",
      "consent_consultation": true,
      "consent_marketing": false,
      "policy_version": "v1.0",
      "bot_honeypot": "",
      "form_elapsed_ms": 14500,
      "turnstile_token": null
    }
    ```
  - **Quy tắc cứng:** Nếu `consent_consultation !== true` → `400 CONSENT_REQUIRED`. Nếu `bot_honeypot != ""` hoặc `form_elapsed_ms < 2500` → `400 BOT_CHECK_FAILED`. Tách PII mã hóa vào `pii_vault`, ghi `consent_records` (1 hoặc 2 bản ghi theo mục đích tách biệt).
  - **Response JSON (`201 Created`):** Trả `case_code` (`TR-202612-XXXX`), `triage_summary` (tách 2 lớp Quyền tác giả & Quyền liên quan + cảnh báo trung tính gói Spotify/YouTube cá nhân), `checklist` (mảng đầu mục giấy tờ), `recommended_authorities` (`VCPMC`, `RIAV`, ...), `recommended_package`, `zalo_handoff` (`{ "zalo_url_placeholder": "...", "copy_message": "Xin chào TuneRight, tôi cần tư vấn hồ sơ mã TR-202612-XXXX (Nhạc nền & Acoustic)." }` — **0 PII trong URL**), và `disclaimer: DISC_TRIAGE`.

- **`POST /api/v1/cases/quick-lookup`** (`GUEST`, Rate limit: `15/min/IP`, `Cache-Control: no-store`)
  - **Request JSON:** `{ "case_code": "TR-202612-0001", "verification_value": "3456" }` *(4 số cuối SĐT hoặc email đăng ký; kiểm tra bằng `phone_last4_hmac` hoặc `email_hmac`)*.
  - **Response JSON (`200 OK`) — ZERO PII LEAK:**
    ```json
    {
      "case_code": "TR-202612-0001",
      "package_name": "Hỗ trợ trường hợp sử dụng nhạc nền",
      "current_step_number": 3,
      "current_status": "STEP_3_MAPPED",
      "current_status_label": "Bước 3/5: Kết nối đầu mối có thẩm quyền",
      "last_updated_at": "2026-12-02T07:30:00Z",
      "login_cta_hint": "Đăng nhập Cổng Khách hàng để xem checklist chi tiết, tải tài liệu và quản lý quyền dữ liệu."
    }
    ```

#### Nhóm 4 — Xác thực, Phiên làm việc & MFA TOTP (`3A`)

| Method & Path | Quyền | Rate Limit | Hợp đồng & Bảo mật Bắt buộc |
| :--- | :---: | :---: | :--- |
| `POST /api/v1/auth/register` | `GUEST` | 5/15min/IP | Tạo `CLIENT_OWNER`. Mật khẩu ≥ 10 ký tự (chữ hoa, chữ thường, số), băm `Argon2id`. Bắt buộc `consent_account: true`. Hỗ trợ `link_case_code` + `phone_last4` để gắn hồ sơ sàng lọc vừa tạo vào tài khoản mới. |
| `POST /api/v1/auth/login` | `GUEST` | 10/min/IP | Khóa tài khoản 15 phút (`423 AUTH_ACCOUNT_LOCKED`) sau 5 lần sai liên tiếp. Nếu `mfa_enforced == true`: đặt cookie tạm `mfa_verified=false` và trả `{ "mfa_required": true, "mfa_setup_required": !user.mfa_enabled }`. |
| `POST /api/v1/auth/mfa/setup` | Auth (`mfa_verified=false`) | 5/15min | Sinh TOTP secret (Base32) mã hóa lưu `mfa_secret_enc`, trả `otpauth_uri` & `manual_secret` (chỉ hiển thị 1 lần để quét Google Authenticator/Authy). |
| `POST /api/v1/auth/mfa/verify` | Auth | 10/min/IP | Xác thực mã 6 số TOTP (window `±1` = 30s, chống dùng lại mã vừa nhập), nâng cấp session `mfa_verified = true`, xoay mới `session_token` (chống Session Fixation) và trả `csrf_token`. |
| `POST /api/v1/auth/logout` | Auth + CSRF | 30/min | Đặt `revoked_at = NOW()` trong `user_sessions` (+ Redis), xóa Cookie `tr_session`. |
| `GET /api/v1/auth/me` | Auth | 60/min | Trả `{ "user_id", "role", "email_masked", "mfa_verified", "mfa_enforced", "csrf_token" }`, `Cache-Control: no-store`. |

#### Nhóm 5 — Cổng Khách hàng M4 (`CLIENT_OWNER` — Khóa Ownership Tuyệt đối)

| Method & Path | Quyền | Rate Limit | Hợp đồng & Quy tắc Chống IDOR |
| :--- | :---: | :---: | :--- |
| `GET /api/v1/client/cases` | `CLIENT_OWNER` | 60/min | Chỉ trả danh sách hồ sơ có `owner_user_id == current_user.id`. |
| `GET /api/v1/client/cases/{case_id}` | `CLIENT_OWNER` | 60/min | Kiểm tra Ownership; trả tiến độ 5 bước, `step_events` *(chỉ `public_note`, lọc bỏ `internal_note`)*, checklist, danh sách metadata tài liệu, trạng thái POA, hóa đơn phí dịch vụ (tách biệt) và dự toán tham khảo. |
| `GET/POST /api/v1/client/cases/{case_id}/setlist` | `CLIENT_OWNER` | 30/min | Quản lý danh sách bài hát Acoustic (`song_title`, `composer_author`, `duration_seconds`, `performance_date`) cho gói `PKG_ACOUSTIC_SHOW`. |
| `POST /api/v1/client/cases/{case_id}/documents` | `CLIENT_OWNER` + CSRF | 20/hour | Multipart upload ≤ 10MB, `doc_type` ∈ `["BUSINESS_LICENSE", "FLOOR_PLAN", "POWER_OF_ATTORNEY", "ACOUSTIC_SETLIST", "PAYMENT_RECEIPT"]`. Gọi `services.document_vault` xác thực MIME + Magic Bytes + AES-256-GCM. Nếu `POWER_OF_ATTORNEY`: tự tạo bản ghi `POA_PENDING_REVIEW` (bắt buộc kèm `poa_disclaimer_accepted=true`). |
| `GET /api/v1/client/documents/{doc_id}/download-url` | `CLIENT_OWNER` | 30/min | Kiểm tra `document.owner_user_id == current_user.id`; phát hành Signed URL sống **≤ 300 giây** + ghi WORM Audit Log. |
| `GET /api/v1/documents/signed/{token}` | Token-bound | 30/min | Xác thực token hash, hạn ≤ 5 phút, giải mã stream trực tiếp về client với `Content-Disposition: attachment; filename="..."`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`. |
| `POST /api/v1/client/cases/{case_id}/poa/revoke` | `CLIENT_OWNER` + CSRF | 10/min | Thực thi Điều 569 BLDS 2015: thu hồi ngay lập tức POA (`POA_REVOKED`), tự động khóa `cases.is_representative_submission = false` và ghi WORM Audit Log. |
| `GET /api/v1/client/cases/{case_id}/invoices` | `CLIENT_OWNER` | 60/min | Chỉ trả `ServiceFeeInvoice` kèm `DISC_INVOICE` khóa cứng. |
| `POST /api/v1/client/invoices/{invoice_id}/pay-simulate` | `CLIENT_OWNER` + CSRF | 10/min | Chỉ kích hoạt khi `PAYMENT_ADAPTER_MODE == "simulated"`: tạo giao dịch VietQR/VNPay mô phỏng + ký HMAC gửi về webhook nội bộ để kiểm chứng luồng thanh toán thật. |
| `POST /api/v1/client/invoices/{invoice_id}/refund-request` | `CLIENT_OWNER` + CSRF | 5/hour | Thực thi Guardrail 3: tính sẵn tỷ lệ hoàn (`100%` nếu `step < 3`; `50%` nếu `step 3..4`; chặn `409 REFUND_NOT_ELIGIBLE` nếu `step >= 5`), tạo yêu cầu chờ `FINANCE_ACCOUNTING`. |
| `GET /api/v1/client/privacy/overview` | `CLIENT_OWNER` | 30/min | Trung tâm Quyền Dữ liệu (Điều 4 Luật 91/2025): hiển thị nhóm dữ liệu đang lưu (đã giải mã riêng cho chủ thể), lịch sử Consent và trạng thái phiếu DSAR. |
| `POST /api/v1/client/privacy/consents/withdraw` | `CLIENT_OWNER` + CSRF | 10/min | Chèn bản ghi `WITHDRAWN` cho mục đích `MARKETING_UPDATES` (có hiệu lực ngay lập tức). |
| `POST /api/v1/client/privacy/dsar` | `CLIENT_OWNER` + CSRF | 5/day | Tạo phiếu `DSAR_REQUEST` (`ACCESS_EXPORT`, `RECTIFY`, `DELETE_ERASE`, `RESTRICT`), đặt `due_at = NOW() + 72 hours`. |

#### Nhóm 6 — Payment Webhooks (HMAC-SHA256 + Anti-Replay + Idempotency)

- **`POST /api/v1/webhooks/payment/{provider}`** (`provider` ∈ `["vietqr", "vnpay"]`, Rate limit: `30/min/IP`)
  - **Headers bắt buộc:** `X-TuneRight-Signature` (`HMAC-SHA256(PAYMENT_WEBHOOK_HMAC_SECRET, f"{timestamp}.{raw_body}")`), `X-Webhook-Timestamp` (chặn sai lệch > `300 giây` chống Replay Attack), `X-Idempotency-Key`.
  - **Hành vi:** Xác thực chữ ký theo thời gian hằng (`hmac.compare_digest`). Kiểm tra `payment_webhook_events.idempotency_key` — nếu đã xử lý trả `200 OK` idempotent (không cộng tiền/ghi trùng); nếu hợp lệ cập nhật `service_fee_invoices.status = 'PAID'` và ghi WORM Audit Log.

#### Nhóm 7 — Cổng Quản trị Nội bộ M6 (6 Vai trò RBAC & MFA Guard)

| Method & Path | Vai trò & MFA Bắt buộc | Quy tắc Phân quyền & Nghiệp vụ Cứng |
| :--- | :--- | :--- |
| `GET /api/v1/admin/leads` | `ADMIN_COORD` (MFA), `SALES_ADV`, `LEGAL_RISK` (MFA), `CUST_CARE` (`R-Mask`), `CASE_OPS` | **Cấm `FINANCE_ACCOUNTING`**. Với `CUSTOMER_CARE` tự động che mờ SĐT/Email (`090***456`, `de***@example.vn`). |
| `POST /api/v1/admin/leads/{lead_id}/convert-to-case` | `ADMIN_COORD` (MFA), `SALES_ADV` | Chuyển Lead thành Case ở `STEP_1_RECEIVED`, gán gói `PKG_BGM_YEARLY` / `PKG_ACOUSTIC_SHOW` và phân công `CASE_OPERATOR`. |
| `GET /api/v1/admin/cases` & `GET /api/v1/admin/cases/{case_id}` | 6 vai trò nội bộ *(theo Ma trận Gate 1)* | `CASE_OPERATOR` chỉ xem hồ sơ được phân công (`assigned_operator_id == me`); `FINANCE_ACCOUNTING` chỉ thấy PII che mờ (`R-Mask`) và **không thấy danh sách tệp CCCD/POA**. |
| `PATCH /api/v1/admin/cases/{case_id}/step` | `ADMIN_COORD` (MFA), `CASE_OPS` *(chỉ hồ sơ được giao)* | Chuyển trạng thái theo State Machine; **Guardrail 1:** từ chối `409 POA_NOT_APPROVED` nếu đặt `is_representative_submission = true` mà chưa có `POA_APPROVED` còn hạn; **Guardrail 4:** tự sinh nhắc lịch gia hạn 30d/7d khi hoàn tất `STEP_5_HANDOVER`. |
| `GET /api/v1/admin/poa/pending` & `POST /api/v1/admin/poa/{poa_id}/review` | **CHỈ `LEGAL_RISK` (MFA BẮT BUỘC)** | Duyệt (`POA_APPROVED`) bắt buộc 6/6 tiêu chí BLDS 2015 đều `true`, `valid_from <= valid_until`, `valid_until > today`, không gài thu hộ tiền bản quyền. Hỗ trợ `POA_REVISION_REQUIRED` và `POA_REVOKED`. |
| `GET /api/v1/admin/documents/{doc_id}/download-url` | `LEGAL_RISK` (MFA), `ADMIN_COORD` (MFA), `CASE_OPS` *(chỉ hồ sơ được giao sau khi POA duyệt)* | **CHẶN TUYỆT ĐỐI (`403 DOCUMENT_CLASSIFICATION_FORBIDDEN`)** đối với `SALES_ADVISOR`, `FINANCE_ACCOUNTING`, `CUSTOMER_CARE` trên mọi tài liệu C4 (`BUSINESS_LICENSE`, `FLOOR_PLAN`, `POWER_OF_ATTORNEY`). `FINANCE_ACCOUNTING` (MFA) chỉ được tải riêng `PAYMENT_RECEIPT`. Mọi lượt phát hành URL ghi WORM Audit Log. |
| `POST /api/v1/admin/cases/{case_id}/invoices` | `FINANCE_ACC` (MFA), `SALES_ADV` *(đề xuất)* | Chỉ lập phiếu phí dịch vụ TuneRight; từ chối nếu số tiền không hợp lệ hoặc cố gắn nhãn tiền bản quyền. |
| `POST /api/v1/admin/invoices/{invoice_id}/confirm-payment` | **CHỈ `FINANCE_ACC` (MFA BẮT BUỘC)** | Duyệt biên lai chuyển khoản thủ công → `PAID`, sinh biên nhận kèm `DISC_INVOICE`. |
| `POST /api/v1/admin/invoices/{invoice_id}/process-refund` | **CHỈ `FINANCE_ACC` (MFA BẮT BUỘC)** | Xác nhận hoàn tiền (`REFUNDED_100` / `REFUNDED_PARTIAL` / `REJECTED`) theo Guardrail 3 kèm `refund_reason` bắt buộc ghi Audit Log. |
| `GET/POST /api/v1/admin/config/base-salary` | `GET`: 6 vai trò; `POST`: **CHỈ `ADMIN_COORD` (MFA)** | Thêm phiên bản Lương cơ sở mới (tự động đóng `effective_to` bản cũ, không xóa lịch sử). |
| `GET /api/v1/admin/dsar` & `POST /api/v1/admin/dsar/{dsar_id}/process` | `ADMIN_COORD` (MFA), `LEGAL_RISK` (MFA), `FINANCE_ACC` *(chỉ kiểm tra chứng từ)* | Luồng 2 chữ ký: `LEGAL_RISK` xác nhận pháp lý → `ADMIN_COORD` kích hoạt ẩn danh hóa/crypto-shred PII (`DELETE_ERASE`), bảo toàn chứng từ kế toán & Audit Log. |
| `GET /api/v1/admin/audit-logs` & `/verify-chain` | **CHỈ ĐỌC:** `ADMIN_COORD` (MFA), `LEGAL_RISK` (MFA), `FINANCE_ACC` *(lọc log tài chính, MFA)* | Lọc theo `actor_id`, `action`, `case_id`, `from`, `to`. `/verify-chain` kiểm chứng toàn vẹn chuỗi `SHA-256 Hash-Chain`. **Không có API sửa/xóa.** |
| `GET/POST/PATCH /api/v1/admin/users` | **CHỈ `ADMIN_COORD` (MFA BẮT BUỘC)** | Quản trị tài khoản 9 thành viên nội bộ, bật/tắt tài khoản, gán vai trò RBAC. |

---

## 6. Hợp đồng Giao diện Nội bộ cho 3 Domain Services (Bàn giao Trực tiếp cho Pha 4c)

Để Agent Pha 4b (`apps/api/`) và Agent Pha 4c (`services/`) lập trình song song **0 xung đột**, 3 module trong `tuneright/services/` phải xuất chính xác các giao diện Python sau (sử dụng DTO từ `packages/shared/dto.py`):

### 6.1. `services/cost_estimator/engine.py` — Reference Cost Estimator (Phụ lục II NĐ 17/2023)
- **Hàm xuất chuẩn:** `calculate_reference_cost(payload: EstimateInput, active_salary: BaseSalaryDTO) -> EstimateResult`
- **Công thức bắt buộc:**
  - `CAFE_BEVERAGE`: `S <= 15 → 0.35`; `15 < S <= 50 → 0.35 + (S - 15) * 0.04`; `S > 50 → 1.75 + (S - 50) * 0.02`.
  - `RESTAURANT_LOUNGE`: `S <= 50 → 2.00`; `50 < S <= 100 → 2.00 + (S - 50) * 0.05`; `S > 100 → 4.50 + (S - 100) * 0.03`.
  - `capped_coeff = min(raw_coeff, Decimal("8.00"))` *(dùng `decimal.Decimal` làm tròn `ROUND_HALF_UP` sang nguyên đồng VNĐ — không dùng float gây sai số thập phân!)*.
  - `estimated_annual_vnd = int((capped_coeff * Decimal(active_salary.amount_vnd) * region_factor).quantize(Decimal("1"), rounding=ROUND_HALF_UP))`.
- **4 Test Case Bắt buộc PASS (`amount_vnd = 2_530_000`):**
  1. `CAFE_BEVERAGE`, `12 m²`, `HN_HCMC` (`1.00`) → **`885_500 VNĐ/năm`**
  2. `CAFE_BEVERAGE`, `40 m²`, `HN_HCMC` (`1.00`) → **`3_415_500 VNĐ/năm`**
  3. `CAFE_BEVERAGE`, `80 m²`, `URBAN_1` (`0.80`) → **`4_756_400 VNĐ/năm`**
  4. `RESTAURANT_LOUNGE`, `400 m²`, `HN_HCMC` (`1.00`) → **`20_240_000 VNĐ/năm`** (`is_capped_at_8x = True`)

### 6.2. `services/triage_engine/rules.py` — Licensing Triage Rule Engine
- **Hàm xuất chuẩn:** `evaluate_triage(payload: TriageInput) -> TriageResult`
- **Logic phân loại bắt buộc:**
  - Nếu `music_sources` chứa `SPOTIFY_PERSONAL` / `YOUTUBE_PERSONAL` / `APPLE_MUSIC_PERSONAL`: gắn cờ giải thích trung tính về sự khác biệt giữa gói cá nhân và phát nhạc thương mại theo Điều 33 Luật SHTT & Điều 34 NĐ 17/2023 (không hù dọa phạt).
  - Nếu `usage_modes` chứa `BGM_RECORDED`: liệt kê đủ **2 lớp quyền độc lập** (*Quyền tác giả → VCPMC* và *Quyền liên quan bản ghi âm → RIAV / Nhà sản xuất bản ghi*) + checklist Giấy ĐKKD, thông tin diện tích/mặt bằng + đề xuất `PKG_BGM_YEARLY`.
  - Nếu `usage_modes` chứa `LIVE_ACOUSTIC`: thêm nhánh *Quyền biểu diễn tác phẩm trước công chúng → VCPMC / Tác giả* + checklist **Danh mục tác phẩm dự kiến trình diễn (Setlist)**, thời lượng, tần suất + đề xuất `PKG_ACOUSTIC_SHOW`.
  - Nếu `usage_modes` chứa `COMMERCIAL_STOCK_CC`: sinh checklist rà soát chứng nhận giải tỏa thương mại / điều khoản Creative Commons (cảnh báo trung tính tránh nhầm `CC-NC`).
  - Luôn gắn `disclaimer_code = "DISC_TRIAGE"` và sinh `zalo_copy_message` chỉ chứa `case_code` (không chứa SĐT/Email).

### 6.3. `services/document_vault/vault.py` — Secure Case Document Vault Engine
- **Lớp xuất chuẩn:** `DocumentVaultService(storage_backend: StorageBackend, kms: KmsAdapter)`
- **Các phương thức bắt buộc:**
  1. `validate_file(filename: str, declared_mime: str, content: bytes) -> ValidatedFileInfo`:
     - Kiểm tra kích thước `0 < len(content) <= 10_485_760`.
     - Kiểm tra đuôi tệp theo Allow-list `{".pdf", ".jpg", ".jpeg", ".png", ".docx", ".csv"}`.
     - Kiểm tra **Magic Bytes** thực tế: `%PDF-` cho PDF; `\xFF\xD8\xFF` cho JPEG; `\x89PNG\r\n\x1a\n` cho PNG; `PK\x03\x04` + tồn tại `[Content_Types].xml` và `word/document.xml` (kèm chặn Zip Bomb tỷ lệ nén > 50× hoặc tổng giải nén > 25MB) cho DOCX; UTF-8 hợp lệ không chứa byte null / công thức CSV Injection nguy hiểm chưa thoát cho CSV.
     - Trả về `plaintext_sha256` và `sanitized_extension`.
  2. `encrypt_and_store(doc_id: UUID, case_id: UUID, doc_type: str, content: bytes) -> StoredBlobMeta`:
     - Sinh `DEK` 256-bit, mã hóa `AES-256-GCM` với `AAD = f"documents:{doc_id}:{case_id}:{doc_type}"`, bọc `DEK` qua `kms.wrap_key(...)`, lưu với khóa đối tượng ngẫu nhiên `{case_id}/{doc_id}.enc` (Block Public Access) qua `StorageBackend` (`LocalDiskVaultBackend` / `VercelBlobPrivateBackend` / `VnS3PrivateBackend`).
  3. `decrypt_stream(blob_meta: StoredBlobMeta, doc_id: UUID, case_id: UUID, doc_type: str) -> bytes`:
     - Giải bọc `DEK` qua `kms.unwrap_key(...)`, xác thực thẻ GCM & AAD, kiểm khớp `plaintext_sha256` trước khi trả về router stream tải xuống.
  4. `secure_delete(storage_object_key: str) -> None`: Xóa tệp mã hóa trên storage backend khi hoàn tất DSAR hoặc hết hạn lưu giữ 12 tháng.

---

## 7. Bàn giao Đầu vào từ Gate 2 cho Các Pha Tiếp theo

1. **Cho Pha 3 (`web-uiux-designer` — Mockup First):** Toàn bộ sơ đồ tuyến URL (`/`, `/du-toan-chi-phi`, `/sang-loc`, `/tra-cuu-ho-so`, `/kien-thuc`, `/hoi-dap`, `/phap-ly/*`, `/khach-hang/*`, `/quan-tri/*`), luồng MFA TOTP cho 3 vai trò nội bộ, màn hình Privacy Center (DSAR) và vị trí khóa cứng 7 Disclaimer (`DISC_*`) đã khớp 100% API Contract.
2. **Cho Pha 4a/4b/4c:** Ma trận phân vùng sở hữu tại Mục 3.2, cấu hình `vercel.json` + `pyproject.toml` + `.env.example`, 20 bảng ERD tách 4 kho và toàn bộ đặc tả API/Python Service Signatures tại Mục 5–6 đảm bảo 3 agent lập trình song song không xung đột.
3. **Cho Pha 5 (`qa-agent-team`):** Kết hợp tài liệu này với bộ 30 ca kiểm thử bảo mật `SEC-01` → `SEC-30` trong tài liệu song hành **`TUNERIGHT_THREAT_MODEL.md`** làm tiêu chí chấm PASS/FAIL bắt buộc.
