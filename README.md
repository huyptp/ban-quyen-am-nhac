# TuneRight Việt Nam — Website Hỗ trợ Quy trình Bản quyền Âm nhạc cho Quán Cà phê & Không gian Acoustic

**Slogan:** *Rights Made Simple, Music Made Special — Đơn giản hóa bản quyền, thăng hoa trải nghiệm âm nhạc.*

TuneRight là nền tảng trung gian hỗ trợ chủ quán cà phê, trà sữa, pub/lounge và không gian biểu diễn Acoustic quy mô nhỏ–vừa tại Việt Nam tìm hiểu quy trình, ước tính trước chi phí bản quyền tham khảo, lập danh mục giấy tờ, kết nối đúng đơn vị quản lý quyền như VCPMC, RIAV hoặc tác giả và theo dõi tiến độ hồ sơ trực tuyến.

> **Lưu ý vai trò:** TuneRight không sở hữu bản quyền, không bán nhạc, không tự cấp giấy phép và không thu hộ tiền bản quyền vào doanh thu. Khoản tiền bản quyền do chủ quán thanh toán trực tiếp cho tổ chức quản lý quyền có thẩm quyền.

---

## 1. Tính năng chính trong phiên bản hiện tại

1. **Trang chủ & Minh bạch vai trò:** Giới thiệu mô hình hỗ trợ 5 bước, bảng phân định rõ phần việc của TuneRight với tổ chức quản lý quyền, bảng khung phí dịch vụ tách riêng tiền bản quyền và bộ 5 trang chính sách công khai.
2. **Ước tính chi phí bản quyền tham khảo:** Tính tự động theo Phụ lục II Nghị định 17/2023/NĐ-CP và mức lương cơ sở hiện hành **2.530.000 đ/tháng** theo Nghị định 161/2026/NĐ-CP, hiển thị tách bạch hoàn toàn tiền bản quyền tham khảo và phí hỗ trợ của TuneRight.
3. **Sàng lọc nhu cầu miễn phí:** Thu thập mô hình quán, diện tích, nguồn nhạc và 2 mục đồng ý xử lý dữ liệu cá nhân riêng biệt theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; xuất ngay bản tóm tắt 2 lớp quyền, danh mục giấy tờ và nút chuyển nhanh sang tư vấn Zalo không gắn thông tin cá nhân trên đường dẫn.
4. **Cổng Chủ quán & Tra cứu tiến độ:** Tra cứu nhanh 5 bước bằng mã hồ sơ không lộ thông tin cá nhân; đăng nhập để tải giấy tờ mã hóa riêng tư, quản lý danh sách bài hát Acoustic, theo dõi hoặc thu hồi giấy ủy quyền theo Bộ luật Dân sự 2015, xem phiếu phí dịch vụ tách biệt và tự quản lý quyền dữ liệu cá nhân.
5. **Cổng Quản trị Nội bộ cho 9 thành viên:** Phân quyền 6 bộ phận, bắt buộc xác thực 2 lớp bằng ứng dụng TOTP cho Quản trị, Pháp lý và Kế toán; thẩm định giấy ủy quyền đủ 6 tiêu chí khóa cứng nút nộp thay; quản trị mức lương cơ sở theo phiên bản và nhật ký kiểm toán chỉ đọc có chuỗi băm xác thực toàn vẹn.

---

## 2. Chạy website trực tiếp trên máy tính Windows

Yêu cầu: Python 3.12 trở lên (máy hiện đang có môi trường ảo dựng sẵn tại `.venv`).

```powershell
# 1. Di chuyển vào thư mục dự án TuneRight
cd "d:\Antigravity\Âm nhạc\tuneright"

# 2. (Nếu cài mới trên máy khác) Tạo môi trường ảo và cài thư viện từ pyproject.toml
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 3. Khởi chạy website tại http://127.0.0.1:8000
.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --reload --host 127.0.0.1 --port 8000
```

Mở trình duyệt vào `http://127.0.0.1:8000` để trải nghiệm đầy đủ giao diện và các chức năng.

### Chạy bộ kiểm tra tự động

```powershell
.\.venv\Scripts\python.exe -m ruff check api apps packages services tests
.\.venv\Scripts\python.exe -m pytest -q
```

---

## 3. Đẩy mã nguồn lên GitHub

Thư mục `tuneright/` là một kho Git độc lập đã cấu hình sẵn `.gitignore` chặn tuyệt đối tệp `.env`, cơ sở dữ liệu cục bộ `.local_db/`, kho tài liệu mã hóa `.local_vault/`, môi trường ảo `.venv/` và thư mục `backup/`.

```powershell
cd "d:\Antigravity\Âm nhạc\tuneright"
git status
git add .
git commit -m "feat: khoi tao website TuneRight MVP dat chuan QA vong 2"
git remote add origin <DUONG_DAN_REPO_GITHUB_CUA_BAN>
git push -u origin main
```

Mỗi khi bạn đẩy mã nguồn hoặc tạo Pull Request, quy trình tự động trong `.github/workflows/ci.yml` sẽ tự chạy quét lộ khóa bí mật, kiểm tra `vercel.json`, kiểm tra chuẩn mã nguồn `ruff` và chạy toàn bộ `pytest`.

---

## 4. Triển khai lên Vercel

Dự án được cấu hình sẵn trong `vercel.json`, `pyproject.toml` và `api/index.py` để triển khai trong **1 dự án Vercel duy nhất**:

1. Đăng nhập Vercel, chọn **Add New Project** → kết nối đúng kho GitHub của thư mục `tuneright/`.
2. Giữ **Root Directory** là gốc kho (`.`); Vercel sẽ tự nhận `outputDirectory: "apps/web"` cho giao diện tĩnh và `api/index.py` cho tầng máy chủ Python.
3. Khai báo đầy đủ biến môi trường **Secret** theo danh sách trong tệp `.env.example`:
   - `APP_ENV=staging` *(hoặc `production` khi đã hoàn thiện hạ tầng & pháp lý)*
   - `APP_BASE_URL` = đường dẫn tên miền Vercel của bạn
   - `CORE_DATABASE_URL`, `PII_DATABASE_URL`, `AUDIT_DATABASE_URL` *(khuyến nghị Neon Postgres tách 4 schema ở bản chạy thử; chuyển về hạ tầng đặt tại Việt Nam khi mở vận hành chính thức)*
   - `STORAGE_BACKEND=vercel_blob_private` và `BLOB_READ_WRITE_TOKEN`
   - `UPSTASH_REDIS_REST_URL` và `UPSTASH_REDIS_REST_TOKEN`
   - 5 khóa mật mã 32-byte ngẫu nhiên: `TUNERIGHT_KEK_V1`, `TUNERIGHT_BLIND_INDEX_KEY`, `TUNERIGHT_AUDIT_HMAC_KEY`, `TUNERIGHT_SESSION_SECRET`, `PAYMENT_WEBHOOK_HMAC_SECRET`
4. Nhấn **Deploy**. Mọi phản hồi từ máy chủ và cổng khách hàng/quản trị đã được gắn sẵn 6 HTTP Security Headers bảo mật và tắt bộ nhớ đệm dữ liệu cá nhân.

> **Lưu ý khi chuyển sang vận hành thương mại chính thức:** Trước khi tắt chế độ thử nghiệm để nhận dữ liệu thật của chủ quán, cần điền đầy đủ thông tin pháp nhân, hoàn tất thủ tục Thông báo Website thương mại điện tử tại `online.gov.vn` theo hướng dẫn tại `docs/legal/TUNERIGHT_LEGAL_COMPLIANCE.md` và chuyển kho dữ liệu cá nhân về máy chủ đặt tại Việt Nam theo Nghị định 53/2022/NĐ-CP và Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15.
