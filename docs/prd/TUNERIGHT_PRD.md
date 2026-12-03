# TÀI LIỆU ĐẶC TẢ YÊU CẦU SẢN PHẨM (PRD) — WEBSITE TUNERIGHT (FULL-STACK MVP)

**Dự án:** TuneRight — Nền tảng Trung gian Hỗ trợ Quy trình Bản quyền Âm nhạc cho F&B & Không gian Acoustic tại Việt Nam  
**Thư mục cô lập dự án:** `d:\Antigravity\Âm nhạc\tuneright\`  
**Mã tài liệu:** `TR-P1-PRD-v1.0`  
**Ngày ban hành:** 02/12/2026  
**Đơn vị soạn thảo:** Agent Pha 1 (`web-legal-prd`) — dưới sự điều phối của `web-orchestrator`  
**Tài liệu đầu vào:** `tuneright/docs/discovery/PRODUCT_DOMAIN_BRIEF.md` (`TR-P0-DOMAIN-BRIEF-v1.1`) & Quyết định chốt phạm vi của Chủ dự án (`1A – 2A – 3A – 4A – 5A`)  
**Tài liệu song hành:** `tuneright/docs/legal/TUNERIGHT_LEGAL_COMPLIANCE.md` (`TR-P1-LEGAL-v1.0`)

---

## 1. Tổng quan Sản phẩm, Mục tiêu Kinh doanh & Ràng buộc Thực tế

### 1.1. Định vị Sản phẩm & Bản sắc Thương hiệu
**TuneRight** là nền tảng dịch vụ trung gian hỗ trợ quy trình bản quyền âm nhạc dành cho **quán cà phê, trà sữa, pub/lounge và không gian biểu diễn Acoustic quy mô nhỏ đến vừa tại Việt Nam (ưu tiên thị trường TP.HCM trong giai đoạn đầu)**.

- **Slogan song ngữ:** *"Rights Made Simple, Music Made Special"* — *"Đơn giản hóa bản quyền – Thăng hoa trải nghiệm âm nhạc."*
- **Big Idea:** **"TỪ GIAI ĐIỆU ĐẾN GIÁ TRỊ KINH DOANH"**
- **5 Từ khóa cốt lõi:** *Giai điệu – Trải nghiệm – Bản quyền – Kết nối – Giá trị*.
- **Tính cách & Vai trò thương hiệu:** **Am hiểu & Tin cậy** | **Người đồng hành & Kết nối**.
- **Ngôn ngữ chính của Website:** **Tiếng Việt** (giữ nguyên câu slogan song ngữ và thuật ngữ chuyên ngành quốc tế cần thiết).

> **Lưu ý phân biệt bắt buộc:** Toàn bộ hệ thống trong tài liệu này phục vụ riêng **dự án khởi nghiệp TuneRight Việt Nam** (hỗ trợ quy trình bản quyền âm nhạc cho cơ sở F&B & đêm nhạc Acoustic tại Việt Nam). Dự án này **KHÔNG liên quan** đến dự án nước ngoài trùng tên (`tuneright.fyi` về dữ liệu huấn luyện AI).

### 1.2. Bối cảnh Nguồn lực & Triết lý Triển khai KISS
PRD được thiết kế bám sát 100% điều kiện vận hành thực tế của đội ngũ TuneRight theo kế hoạch dự án gốc:
- **Đội ngũ vận hành:** **9 thành viên**, phân nhiệm vào **6 nhóm chức năng nội bộ** (*Điều phối/Quản trị, Kinh doanh–Tư vấn, Pháp lý–Rủi ro, Tài chính–Kế toán, Chăm sóc khách hàng, Vận hành hồ sơ*).
- **Quy mô vốn thử nghiệm 6 tháng tại TP.HCM:** **18.000.000 VNĐ** (trong đó: web demo & biểu mẫu `3.500.000 VNĐ`, công cụ quản lý hồ sơ `500.000 VNĐ`, tư vấn pháp lý `4.500.000 VNĐ`).
- **Mục tiêu kinh doanh thử nghiệm:** `8 đơn hàng` trong 6 tháng đầu (doanh thu phí dịch vụ dự kiến ~`4.400.000 VNĐ`) và `20 đơn hàng` trong năm thứ nhất.
- **Triết lý kỹ thuật (KISS — Keep It Simple, Secure):**
  - Xây dựng bản **Full-stack MVP chạy thật** toàn bộ 6 phân hệ cốt lõi (Frontend, Backend API, Database, Engine nghiệp vụ lõi).
  - Các tích hợp bên ngoài cần pháp nhân/hợp đồng thương mại (*Zalo OA API, VNPay/VietQR thật, Chữ ký số CA/TSA*) được thiết kế theo chuẩn **Adapter mô phỏng** ở MVP để sẵn sàng cắm khóa thật ở Pha 2 mà không phải viết lại lõi.
  - Tổ chức mã nguồn cô lập hoàn toàn trong `d:\Antigravity\Âm nhạc\tuneright\` thành một **Git Repository độc lập** sẵn sàng đẩy lên **GitHub** và deploy lên **Vercel** (kèm chuẩn bảo mật `vercel.json`, `.gitignore` chặt, GitHub Actions CI và lộ trình Data Residency tại Việt Nam khi Go-Live thực tế).

### 1.3. Năm Quyết định Nghiệp vụ đã Chốt cho Gate 1
1. **Cổng Khách hàng (Client Portal):** Đăng nhập bằng **Email + Mật khẩu** (kiểm soát Ownership chặt chống IDOR, upload ĐKKD/Giấy ủy quyền, tự quản lý quyền dữ liệu Luật 91/2025/QH15) **kèm** tra cứu nhanh trạng thái tổng quan theo Mã hồ sơ (tuyệt đối không lộ PII/tài liệu).
2. **Thu phí dịch vụ & Hoàn/Hủy:** Lập phiếu phí dịch vụ trên web + **Adapter VietQR/VNPay mô phỏng** ở MVP (tách biệt tuyệt đối với tiền bản quyền). Chính sách hoàn phí dịch vụ theo mốc 5 bước: **Hủy trước Bước 3 hoàn 100%** · **Hủy ở Bước 3–4 hoàn 50% (hoặc đối trừ phần đã bàn giao)** · **Sau bàn giao Bước 5 không hoàn**.
3. **Phạm vi 6 Module MVP & Tham số Dự toán:** Giữ 6 module lõi chạy thật trong MVP; khởi tạo mặc định **Mức lương cơ sở `2.530.000 VNĐ/tháng`** theo **Nghị định 161/2026/NĐ-CP** (hiệu lực từ `01/07/2026`, cho Admin cập nhật phiên bản động); gói Acoustic hỗ trợ kê khai danh sách tác phẩm đơn giản (text/tệp đính kèm).
4. **Thông tin Pháp nhân & Liên hệ ở giai đoạn Staging/MVP:** Dùng thẻ giữ chỗ đánh dấu tường minh `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...]` cho Pháp nhân, MST/ĐKKD, Địa chỉ TP.HCM, Hotline, Link Zalo, Email, Tên miền (tuyệt đối không tự bịa dữ liệu giả); hoàn thiện dữ liệu thật tại Pha 6 trước khi thông báo `online.gov.vn`.
5. **Danh mục dịch vụ & Khung phí dịch vụ thử nghiệm (không bao gồm tiền bản quyền):**

| Mã gói | Tên gói dịch vụ | Mức phí dịch vụ TuneRight | Đầu ra (Deliverables) chính |
| :--- | :--- | :--- | :--- |
| `PKG_SCREENING` | **Sàng lọc nhu cầu ban đầu** | **Miễn phí** | Bản tóm tắt nhu cầu sơ bộ, phân loại tình huống sử dụng nhạc, checklist tài liệu cần chuẩn bị & gợi ý đầu mối có thẩm quyền. |
| `PKG_BGM_YEARLY` | **Hỗ trợ trường hợp sử dụng nhạc nền** | **300.000 – 500.000 VNĐ / quán / năm** | Lập hồ sơ nhu cầu, xác định đầu mối có thẩm quyền (VCPMC/RIAV/chủ thể quyền), hướng dẫn chuẩn bị giấy tờ hoặc đại diện nộp thay (CHỈ khi có Giấy ủy quyền hợp lệ), theo dõi tiến độ 5 bước & nhắc lịch gia hạn. |
| `PKG_ACOUSTIC_SHOW` | **Hỗ trợ chương trình Acoustic / đêm nhạc nhỏ** | **500.000 – 1.500.000 VNĐ / show** | Sàng lọc hình thức biểu diễn trực tiếp, hỗ trợ tổng hợp danh mục tác phẩm dự kiến trình diễn, lập checklist hồ sơ kê khai, kết nối đơn vị có thẩm quyền, theo dõi phản hồi trước/sau chương trình. |

---

## 2. Ranh giới Phạm vi: MVP (6 Module) vs Pha 2 (Mở rộng)

| Hạng mục / Tính năng | Phạm vi MVP (Đợt này) | Chuyển sang Pha 2 | Lý do phân tách |
| :--- | :---: | :---: | :--- |
| **M1:** Trang chủ định vị, Sơ đồ 5 bước, Bảng minh bạch vai trò, Khảo sát 11/2026 đúng chuẩn trích dẫn | **CÓ** | Mở rộng Case Study thật sau khi có khách hàng đồng ý | Xây dựng niềm tin & đúng giới hạn pháp lý ngay từ lần đầu truy cập. |
| **M2:** Công cụ Dự toán Chi phí Tham khảo (Phụ lục II NĐ 17/2023 + Lương cơ sở động `2.530.000 VNĐ/tháng` + tách 2 khoản + Disclaimer khóa cứng) | **CÓ** | Thêm dự toán cho khách sạn/karaoke/chuỗi lớn | Giải quyết ngay điểm nghẽn số 1 của chủ quán (8/30 chưa rõ cách tính tiền bản quyền). |
| **M3:** Biểu mẫu Sàng lọc Nhu cầu Miễn phí + Engine sinh Tóm tắt/Checklist/Đầu mối + Consent opt-in Luật 91/2025 + Nút chuyển Zalo | **CÓ** *(Zalo deep-link + Adapter thông báo mô phỏng)* | Tích hợp Zalo OA Webhook & ZNS tự động thật | Tối ưu kênh tư vấn số 1 của chủ quán (12/27 chọn Zalo) trong ngân sách thử nghiệm. |
| **M4:** Cổng Khách hàng (Email+Mật khẩu) + Tra cứu nhanh theo Mã hồ sơ + Theo dõi 5 bước + Upload an toàn ĐKKD/Giấy ủy quyền/Setlist Acoustic + Thanh toán phí dịch vụ qua Adapter VietQR/VNPay + Trung tâm Quyền Dữ liệu (DSAR) | **CÓ** *(Adapter thanh toán mô phỏng + upload biên lai)* | VNPay/VietQR Production thật, Chữ ký số CA/TSA (NĐ 23/2025), Hóa đơn điện tử tự động, Quản lý Setlist liên kết cơ sở dữ liệu tác phẩm | Đảm bảo đầy đủ luồng nghiệp vụ khép kín, bảo mật chống IDOR và tuân thủ Luật 91/2025/QH15 ngay từ MVP. |
| **M5:** Trung tâm Kiến thức, FAQ & Bộ 5 Trang Pháp lý bắt buộc theo NĐ 52/2013, 85/2021 & Luật 91/2025 | **CÓ** | Mở rộng thư viện video hướng dẫn & bản tin cập nhật luật | Điều kiện bắt buộc để sẵn sàng làm thủ tục Thông báo `online.gov.vn` ở Pha 6. |
| **M6:** Cổng Quản trị Nội bộ (6 vai trò RBAC cho 9 thành viên), Duyệt/Khóa Giấy ủy quyền, Quản lý Phiếu phí & Hoàn tiền, Cấu hình Lương cơ sở động, Xử lý DSAR & WORM Audit Log | **CÓ** | Quản trị đa chi nhánh chuỗi F&B, báo cáo BI nâng cao, di chuyển PII/Document Vault về Data Center tại Việt Nam khi Go-Live thực tế | Đảm bảo phân tách nhiệm vụ (*Least Privilege*) cho 9 thành viên và tính toàn vẹn bằng chứng pháp lý. |

---

## 3. Ma trận Vai trò Người dùng & Phân quyền Chi tiết (RBAC Matrix)

Hệ thống phân định **8 vai trò** (2 vai trò bên ngoài + 6 vai trò nội bộ tương ứng cơ cấu 9 thành viên TuneRight). Mọi quyền đều được kiểm tra bắt buộc ở tầng Server (**Zero Trust — Default Deny**).

### 3.1. Mô tả 8 Vai trò

| Mã vai trò | Nhóm | Đối tượng thực tế | Yêu cầu Xác thực |
| :--- | :--- | :--- | :--- |
| `GUEST` | Bên ngoài | Khách vãng lai / Chủ quán chưa đăng nhập | Công khai (có Rate-limit & Anti-bot) |
| `CLIENT_OWNER` | Bên ngoài | Chủ quán / Quản lý cơ sở / Ban tổ chức Acoustic | Email + Mật khẩu mạnh (khóa Ownership theo `owner_user_id`) |
| `ADMIN_COORDINATOR` | Nội bộ | Điều phối viên / Quản trị hệ thống | Email + Mật khẩu + **MFA (TOTP) BẮT BUỘC** |
| `SALES_ADVISOR` | Nội bộ | Thành viên Kinh doanh – Tư vấn | Email + Mật khẩu (khuyến nghị MFA) |
| `LEGAL_RISK` | Nội bộ | Thành viên Pháp lý – Rủi ro | Email + Mật khẩu + **MFA (TOTP) BẮT BUỘC** |
| `FINANCE_ACCOUNTING` | Nội bộ | Thành viên Tài chính – Kế toán | Email + Mật khẩu + **MFA (TOTP) BẮT BUỘC** |
| `CUSTOMER_CARE` | Nội bộ | Thành viên Chăm sóc khách hàng (CSKH) | Email + Mật khẩu (khuyến nghị MFA) |
| `CASE_OPERATOR` | Nội bộ | Thành viên Vận hành hồ sơ | Email + Mật khẩu (khuyến nghị MFA) |

### 3.2. Ma trận Phân quyền Tác vụ (Permission Matrix)

*(Ký hiệu: `C` Tạo · `R` Xem · `R*` Chỉ xem bản ghi sở hữu/được phân công · `R-Mask` Chỉ xem thông tin che mờ PII · `U` Cập nhật · `A` Phê duyệt · `—` Cấm truy cập)*

| Phân hệ / Tài nguyên | `GUEST` | `CLIENT_OWNER` | `ADMIN_COORD` | `SALES_ADV` | `LEGAL_RISK` | `FINANCE_ACC` | `CUST_CARE` | `CASE_OPS` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Trang công khai, Kiến thức, FAQ, Pháp lý | `R` | `R` | `C/R/U` | `R` | `R/A` *(nội dung pháp lý)* | `R` | `R` | `R` |
| Công cụ Dự toán Chi phí Tham khảo | `R` | `R` | `R` | `R` | `R` | `R` | `R` | `R` |
| Cấu hình Lương cơ sở & Khung phí dịch vụ | `—` | `—` | `C/R/U` | `R` | `R` | `R/U` *(khung phí)* | `R` | `R` |
| Biểu mẫu Sàng lọc Miễn phí (Lead) | `C` | `C/R*` | `R/U` *(phân công)* | `R/U` *(tư vấn)* | `R` | `—` | `R-Mask` | `R` |
| Tra cứu nhanh trạng thái theo Mã hồ sơ | `R` *(không PII)* | `R` *(không PII)* | `R` | `R` | `R` | `R` | `R` | `R` |
| Hồ sơ dịch vụ 5 bước (Case Metadata) | `—` | `R*` | `C/R/U` | `C/R*` | `R` | `R-Mask` | `R/U` *(ghi chú CSKH)* | `R*/U` *(tiến độ 5 bước)* |
| **Tài liệu mật C4** (Ảnh CCCD, ĐKKD, Giấy ủy quyền) | `—` | `C*/R*` *(Signed URL)* | `R` *(có log)* | **`—` (CẤM)** | **`R/A`** *(duyệt/từ chối/thu hồi)* | **`—` (CẤM)** | **`—` (CẤM)** | `R*` *(chỉ hồ sơ được giao sau khi duyệt)* |
| Danh sách tác phẩm Acoustic (Setlist) & Checklist | `—` | `C*/R*/U*` | `R` | `R*` | `R` | `—` | `R` | `C/R*/U*` |
| **Phiếu phí dịch vụ & Hoàn tiền** (Tách tiền bản quyền) | `—` | `R*` + Thanh toán/Tải biên lai | `R` | `C` *(đề xuất báo giá)* | `R` | **`C/R/U/A`** *(chốt thanh toán & hoàn tiền)* | `R` *(xem trạng thái)* | `R` *(xem trạng thái)* |
| Nhắc lịch gia hạn & Thông báo CSKH | `—` | `R*` | `R/U` | `R` | `—` | `R` | `C/R/U` | `R/U` |
| **Yêu cầu Quyền Dữ liệu Cá nhân (DSAR — Luật 91/2025)** | `—` | `C*/R*` *(rút đồng ý/xóa)* | `R/U/A` | **`—`** | `R/A` *(xác nhận pháp lý)* | `R` *(kiểm tra chứng từ kế toán)* | `—` | `—` |
| **Nhật ký Kiểm toán Bất biến (WORM Audit Log)** | `—` | `—` | `R` *(chỉ đọc)* | `—` | `R` *(chỉ đọc)* | `R` *(chỉ log tài chính)* | `—` | `—` |
| Quản lý tài khoản nội bộ & Gán vai trò | `—` | `—` | `C/R/U` | `—` | `—` | `—` | `—` | `—` |

> **Nguyên tắc khóa cứng đặc quyền:** Không một vai trò nào (kể cả `ADMIN_COORDINATOR`) được phép **sửa hoặc xóa** bản ghi trong `WORM Audit Log`, và không vai trò nào được phép tắt hoặc xóa bỏ các khối **Disclaimer pháp lý bắt buộc** khỏi giao diện công khai.

---

## 4. Quy trình Nghiệp vụ 5 Bước & Máy Trạng thái Hồ sơ (Case Lifecycle)

### 4.1. Sơ đồ Chuyển trạng thái Hồ sơ (State Machine)

```text
[SCREENING_SUBMITTED]  (Miễn phí: Khách gửi Form sàng lọc → sinh Bản tóm tắt + Checklist + Mã hồ sơ)
         │  (Tư vấn qua Zalo/Web & Chủ quán chốt gói dịch vụ: Nhạc nền / Acoustic)
         ▼
[STEP_1_RECEIVED]      (Bước 1: Tiếp nhận chính thức — Gán chuyên viên + Tạo Phiếu phí dịch vụ)
         │  (Chủ quán xác nhận phạm vi dịch vụ & hoàn tất/thỏa thuận phí dịch vụ)
         ▼
[STEP_2_CLASSIFIED]    (Bước 2: Xác định trường hợp — Chốt phương án Nhạc nền / Live Acoustic / Kho nhạc TM)
         │  ─────────────── MỐC HOÀN PHÍ 100% KẾT THÚC TẠI ĐÂY ───────────────
         ▼
[STEP_3_MAPPED]        (Bước 3: Kết nối đầu mối — Xác định VCPMC / RIAV / Chủ thể quyền + Chốt Checklist cuối)
         │  (Chọn phương thức thực hiện Bước 4)
         ├──► Nhánh A (Tự nộp có hướng dẫn): Chủ quán tự nộp theo hướng dẫn chi tiết của TuneRight
         └──► Nhánh B (Đại diện nộp thay):  ⚠️ KHÓA CỨNG: Chỉ cho phép kích hoạt khi `poa_status = APPROVED`
         ▼                                    và `current_date <= poa_expiry_date` (Legal Risk đã duyệt)
[STEP_4_SUPPORTING]    (Bước 4: Hỗ trợ hồ sơ / Nộp hồ sơ & theo dõi phản hồi đầu mối có thẩm quyền)
         │  ─────────────── MỐC HOÀN PHÍ 50% (HOẶC ĐỐI TRỪ) TỪ BƯỚC 3 ĐẾN BƯỚC 4 ───────────────
         ▼
[STEP_5_HANDOVER]      (Bước 5: Bàn giao kết quả, biên nhận/phản hồi từ đơn vị có thẩm quyền & thiết lập lịch nhắc gia hạn)
         │  ─────────────── SAU BƯỚC 5: KHÔNG HOÀN PHÍ DỊCH VỤ ───────────────
         ▼
[RENEWAL_TRACKING]     (Đồng hành sau bàn giao: Nhắc lịch gia hạn trước 30 ngày & hỗ trợ khi đổi mô hình quán)

* Trạng thái ngoại lệ: [CANCELLED_BEFORE_PAYMENT] | [CANCELLED_REFUND_PENDING] | [CANCELLED_REFUNDED] | [ON_HOLD_MISSING_DOCS]
```

### 4.2. Quy tắc Nghiệp vụ Bắt buộc (Business Guardrails)
1. **Guardrail 1 — Khóa đại diện nộp thay (BLDS 2015):** Hệ thống **BẮT BUỘC CHẶN** thao tác chuyển hồ sơ sang trạng thái đại diện nộp hồ sơ thay chủ quán (`is_representative_submission = true`) nếu hồ sơ chưa có bản ghi `PowerOfAttorney` ở trạng thái `APPROVED` do `LEGAL_RISK` phê duyệt, hoặc Giấy ủy quyền đã hết hạn / đã bị chủ quán thu hồi.
2. **Guardrail 2 — Tách bạch tài chính tuyệt đối:** Thực thể `ServiceFeeInvoice` (Phiếu phí dịch vụ của TuneRight: 300k–500k hoặc 500k–1,5tr) phải độc lập hoàn toàn với thực thể `ReferenceRoyaltyEstimate` (Dự toán tham khảo tiền bản quyền nộp cho đơn vị có thẩm quyền). Hệ thống **cấm cộng gộp** 2 khoản này thành một nút "Thanh toán trọn gói".
3. **Guardrail 3 — Mốc hoàn phí dịch vụ:** Khi phát sinh yêu cầu hủy dịch vụ:
   - Trước khi chuyển sang `STEP_3_MAPPED`: Hệ thống tự động gợi ý mức hoàn **100%** phí dịch vụ đã thanh toán.
   - Đang ở `STEP_3_MAPPED` hoặc `STEP_4_SUPPORTING`: Hệ thống gợi ý mức hoàn **50%** (hoặc nhập số tiền đối trừ theo hạng mục đã bàn giao có xác nhận của `FINANCE_ACCOUNTING` + lý do bắt buộc ghi vào Audit Log).
   - Đã chuyển sang `STEP_5_HANDOVER`: Hệ thống hiển thị trạng thái **Không áp dụng hoàn phí** theo chính sách công khai.
4. **Guardrail 4 — Chu kỳ nhắc gia hạn:** Với gói `PKG_BGM_YEARLY`, khi hoàn tất Bước 5, hệ thống tự động tạo mốc nhắc lịch gia hạn trước **30 ngày** và **7 ngày** kể từ ngày hết hạn ghi nhận trên giấy tờ/thỏa thuận của cơ sở.

---

## 5. Đặc tả Chi tiết 6 Module MVP — User Stories & Tiêu chí Nghiệm thu (Acceptance Criteria)

### Module M1: Trang chủ Định vị, Minh bạch Vai trò & Dữ liệu Khảo sát

- **US-M1.01 (Khách vãng lai hiểu đúng vai trò TuneRight trong 30 giây):**
  Là một chủ quán cà phê tại TP.HCM, tôi muốn thấy rõ TuneRight làm gì và KHÔNG làm gì ngay trên Trang chủ để yên tâm rằng đây là dịch vụ hỗ trợ quy trình minh bạch, không phải bên bán quyền giả mạo hay hù dọa phạt tiền.
  - **Acceptance Criteria:**
    - **Given** người dùng truy cập trang chủ `/` trên Desktop hoặc Mobile;
    - **When** trang tải hoàn tất;
    - **Then** giao diện hiển thị đúng Logo gốc TuneRight, Slogan song ngữ *"Rights Made Simple, Music Made Special"*, nút CTA chính dẫn đến **Dự toán chi phí tham khảo** và **Sàng lọc nhu cầu miễn phí**, sơ đồ trực quan **Quy trình 5 bước**, và **Bảng phân định vai trò 2 cột** (*"TuneRight hỗ trợ gì"* vs *"Chủ thể quyền / Tổ chức có thẩm quyền thực hiện gì"*);
    - **And** mọi khối trích dẫn số liệu khảo sát 11/2026 (`90% khách thích có nhạc nền`, `83,3% ở lại lâu hơn/quay lại`, `55,6% chủ quán đang bỏ qua thủ tục`, `12/27 chọn Zalo`) bắt buộc hiển thị chú thích nguồn nguyên văn: *"Nguồn: Khảo sát nội bộ của TuneRight thực hiện tháng 11/2026 (n=22 khách đến quán; n=30 chủ quán/ban tổ chức), không đại diện cho toàn thị trường"*;
    - **And** bất kỳ tình huống ví dụ nào đều gắn nhãn *"Tình huống minh họa"*; **không** tồn tại đánh giá/testimonial bịa đặt;
    - **And** Footer hiển thị đầy đủ 5 liên kết trang pháp lý bắt buộc, tuyên bố miễn trừ vai trò trung gian, vị trí chờ gắn Logo `Đã Thông Báo Bộ Công Thương` và khối thông tin chủ sở hữu dùng thẻ giữ chỗ tường minh `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...]`.

---

### Module M2: Công cụ Dự toán Chi phí Tham khảo (Reference Cost Estimator)

- **US-M2.01 (Dự toán chi phí tham khảo cho Nhạc nền theo Phụ lục II NĐ 17/2023/NĐ-CP):**
  Là một chủ quán cà phê hoặc nhà hàng, tôi muốn nhập loại hình cơ sở, khu vực địa lý và diện tích (m²) để biết mức dự kiến tham khảo tiền bản quyền hằng năm tách biệt hoàn toàn với phí dịch vụ hỗ trợ của TuneRight.
  - **Quy tắc tính toán bắt buộc (Domain Engine Spec cho Pha 4c):**
    - Đọc tham số `base_salary` hiện hành từ bảng cấu hình quản trị có phiên bản (`base_salary_configs`):
      - Bản ghi khởi tạo mặc định (Seed Data): `2.530.000 VNĐ/tháng`, căn cứ **Nghị định 161/2026/NĐ-CP**, hiệu lực từ `01/07/2026`.
      - Hỗ trợ lưu lịch sử tham số cũ (ví dụ `2.340.000 VNĐ/tháng` theo NĐ 73/2024/NĐ-CP đến `30/06/2026`) để đối chiếu kiểm toán.
    - Công thức gốc: `Tiền bản quyền tham khảo (năm) = min(Hệ số diện tích lũy tiến, 8.0) × Mức lương cơ sở × Hệ số khu vực`.
    - **Bảng Hệ số diện tích lũy tiến (Phụ lục II Nghị định 17/2023/NĐ-CP):**
      - *Quán cà phê, trà sữa, giải khát (`CAFE_BEVERAGE`):*
        - `0 < S ≤ 15 m²`: `coeff = 0.35`
        - `15 < S ≤ 50 m²`: `coeff = 0.35 + (S - 15) × 0.04`
        - `S > 50 m²`: `coeff = 0.35 + 35 × 0.04 + (S - 50) × 0.02 = 1.75 + (S - 50) × 0.02`
      - *Nhà hàng, pub/lounge phục vụ ăn uống, phòng hội thảo (`RESTAURANT_LOUNGE`):*
        - `0 < S ≤ 50 m²`: `coeff = 2.00`
        - `50 < S ≤ 100 m²`: `coeff = 2.00 + (S - 50) × 0.05`
        - `S > 100 m²`: `coeff = 2.00 + 50 × 0.05 + (S - 100) × 0.03 = 4.50 + (S - 100) × 0.03`
      - **Trần pháp định:** `capped_coeff = min(coeff, 8.0)` *(tối đa `8 × Mức lương cơ sở / năm` = `20.240.000 VNĐ/năm` ở mức lương cơ sở `2.530.000 VNĐ` tại HN/TP.HCM)*.
    - **Bảng Hệ số khu vực địa lý:**
      - `HN_HCMC` (Hà Nội, TP. Hồ Chí Minh): `1.00` (`100%`)
      - `URBAN_1` (Đô thị loại I): `0.80` (`80%`)
      - `URBAN_2` (Đô thị loại II): `0.50` (`50%`)
      - `URBAN_3` (Đô thị loại III): `0.20` (`20%`)
      - `REMOTE` (Vùng sâu, vùng xa, đặc biệt khó khăn): `0.10` (`10%`)
  - **Bộ Test Case Số học Chuẩn (cho Pha 4c & QA Pha 5 — với `base_salary = 2.530.000 VNĐ`):**
    1. Quán cà phê `12 m²`, TP.HCM (`100%`): `coeff = 0.35` → Tiền bản quyền tham khảo = **`885.500 VNĐ/năm`** | Phí dịch vụ TuneRight = **`300.000 – 500.000 VNĐ/quán/năm`**.
    2. Quán cà phê `40 m²`, TP.HCM (`100%`): `coeff = 0.35 + 25×0.04 = 1.35` → Tiền bản quyền tham khảo = **`3.415.500 VNĐ/năm`**.
    3. Quán cà phê `80 m²`, Đô thị loại I (`80%`): `coeff = 1.75 + 30×0.02 = 2.35` → `2.35 × 2.530.000 × 0.80` = **`4.756.400 VNĐ/năm`**.
    4. Nhà hàng `400 m²`, TP.HCM (`100%`): `coeff thô = 4.50 + 300×0.03 = 13.50` → **Áp trần `8.00`** → `8.00 × 2.530.000 × 1.00` = **`20.240.000 VNĐ/năm`** (kèm ghi chú đã chạm ngưỡng trần pháp định `8 × Mức lương cơ sở`).
  - **Acceptance Criteria:**
    - **Given** người dùng mở trang `/du-toan-chi-phi`;
    - **When** người dùng chọn loại hình cơ sở, khu vực, diện tích hợp lệ (`1 ≤ S ≤ 10.000 m²`) và nhấn *"Xem dự toán tham khảo"*;
    - **Then** hệ thống hiển thị **2 thẻ riêng biệt rõ ràng**:
      - *Thẻ 1:* **Dự kiến tham khảo tiền bản quyền âm nhạc** (nộp trực tiếp cho tổ chức đại diện tập thể quyền / chủ thể quyền có thẩm quyền — kèm diễn giải từng bước công thức, mức lương cơ sở & số hiệu Nghị định đang áp dụng);
      - *Thẻ 2:* **Dự kiến phí dịch vụ hỗ trợ quy trình của TuneRight** (`300.000 – 500.000 VNĐ/quán/năm`);
    - **And** KHÔNG hiển thị dòng "Tổng thanh toán cho TuneRight" cộng gộp 2 khoản;
    - **And** luôn hiển thị **Khối Tuyên bố Miễn trừ khóa cứng** nêu rõ kết quả chỉ mang tính tham khảo theo Phụ lục II NĐ 17/2023/NĐ-CP và mức chính thức phải do đơn vị có thẩm quyền (VCPMC, RIAV hoặc chủ thể quyền) xác nhận theo hồ sơ thực tế;
    - **And** cung cấp nút chuyển tiếp *"Gửi sàng lọc miễn phí với thông số này"* mang sẵn thông số cơ sở (loại hình, khu vực, diện tích) sang Module M3.

- **US-M2.02 (Dự toán cho Chương trình Acoustic / Biểu diễn trực tiếp):**
  Là ban tổ chức đêm nhạc Acoustic, tôi muốn biết khung chi phí dự kiến cho đêm nhạc trực tiếp.
  - **Acceptance Criteria:**
    - **When** người dùng chọn hình thức *"Tổ chức đêm nhạc Acoustic / Biểu diễn trực tiếp"* (đơn lẻ hoặc kết hợp nhạc nền);
    - **Then** hệ thống hiển thị rõ rằng tiền bản quyền biểu diễn trực tiếp **không áp dụng cố định theo bảng diện tích nhạc nền** mà phụ thuộc danh mục tác phẩm trình diễn, thời lượng, quy mô sức chứa/giá vé (nếu có) và phải xác nhận trực tiếp với VCPMC/tác giả;
    - **And** hiển thị tách biệt khung phí dịch vụ hỗ trợ của TuneRight là **`500.000 – 1.500.000 VNĐ/show`** kèm nút chuyển sang Biểu mẫu Sàng lọc Miễn phí.

---

### Module M3: Biểu mẫu Sàng lọc Nhu cầu Miễn phí & Kết nối Tư vấn Zalo

- **US-M3.01 (Gửi biểu mẫu sàng lọc và nhận ngay Bản tóm tắt + Checklist + Gợi ý đầu mối):**
  Là một chủ quán, tôi muốn điền nhanh thông tin sử dụng nhạc của quán trong 2 phút để nhận ngay bản tóm tắt nhu cầu sơ bộ, checklist giấy tờ cần chuẩn bị và chuyển nhanh sang Zalo trao đổi với đội ngũ TuneRight.
  - **Trường thông tin đầu vào chuẩn hóa:**
    - *Thông tin cơ sở:* Tên quán/cơ sở, Loại hình (`Quán cà phê/trà sữa`, `Pub/Lounge`, `Nhà hàng`, `Không gian Acoustic`, `Sự kiện nhỏ`), Khu vực/Quận tại TP.HCM hoặc Tỉnh/Thành, Diện tích ước tính (m²).
    - *Thực trạng sử dụng nhạc:* Hình thức sử dụng (chọn nhiều: `Nhạc nền từ bản ghi âm/YouTube/Spotify`, `Live Acoustic / Biểu diễn trực tiếp`, `Đang dùng kho nhạc thương mại/CC muốn rà soát`), Nguồn phát hiện tại, Tần suất tổ chức đêm nhạc (nếu có), Nhu cầu hỗ trợ mong muốn (`Tự nộp có hướng dẫn` hay `Tìm hiểu ủy quyền nộp thay`).
    - *Thông tin liên hệ:* Họ tên người liên hệ, SĐT/Zalo, Email, Kênh liên hệ ưu tiên (mặc định gợi ý `Zalo`).
    - *Mục xác nhận sự đồng ý (Consent UI — Luật 91/2025/QH15):*
      - Checkbox 1 (**Bắt buộc, KHÔNG tick sẵn**): *"Tôi đã đọc và đồng ý để TuneRight xử lý thông tin liên hệ và thông tin cơ sở nhằm mục đích sàng lọc nhu cầu, lập bản tóm tắt sơ bộ và liên hệ tư vấn theo [Chính sách Bảo vệ Dữ liệu Cá nhân]."*
      - Checkbox 2 (**Tùy chọn, KHÔNG tick sẵn**): *"Tôi đồng ý nhận bản tin cập nhật quy định bản quyền âm nhạc & nhắc lịch hữu ích từ TuneRight qua Email/Zalo (có thể rút lại bất cứ lúc nào)."*
  - **Acceptance Criteria:**
    - **Given** khách hàng điền đủ trường bắt buộc, vượt qua kiểm tra chống bot (Honeypot/Turnstile) và chủ động tick Checkbox 1;
    - **When** khách nhấn *"Nhận bản tóm tắt miễn phí"*;
    - **Then** hệ thống lưu bản ghi Lead (tách PII vào PII Vault), ghi nhận bản ghi **Consent Registry** (`policy_version`, `purpose_code`, `consent_given_at`, `ip_hash`, `user_agent`), sinh **Mã hồ sơ duy nhất** (`TR-YYYYMM-XXXX`), và hiển thị tức thì trang Kết quả Sàng lọc gồm:
      1. **Bản tóm tắt nhu cầu sơ bộ** (phân tách rõ các lớp quyền liên quan: *Quyền tác giả* vs *Quyền liên quan* — ví dụ cảnh báo trung tính nếu đang phát Spotify/YouTube gói cá nhân);
      2. **Checklist tài liệu cần chuẩn bị** phù hợp từng trường hợp (Giấy ĐKKD/Hộ kinh doanh, thông tin mặt bằng, danh mục tác phẩm nếu có Live Acoustic);
      3. **Gợi ý đầu mối có thẩm quyền tham khảo** (*VCPMC* cho quyền tác giả/biểu diễn; *RIAV / hãng thu âm* cho bản ghi âm thương mại; hoặc xác minh giấy phép kho nhạc thương mại);
      4. **Gói dịch vụ đề xuất của TuneRight** (Miễn phí / Nhạc nền 300k–500k / Acoustic 500k–1,5tr — kèm Disclaimer tách biệt tiền bản quyền);
      5. **Nút CTA "Tư vấn nhanh qua Zalo"**: mở liên kết Zalo (dùng Placeholder `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Link Zalo OA/Tư vấn]` ở Staging kèm chức năng *Sao chép nhanh tin nhắn chứa Mã hồ sơ* — **tuyệt đối không gắn SĐT/Email/PII nhạy cảm vào tham số URL**);
      6. **Nút "Tạo tài khoản Chủ quán để lưu & theo dõi tiến độ 5 bước"** gắn liền `Mã hồ sơ` vừa tạo vào tài khoản mới sau khi xác thực Email.
    - **And** nếu người dùng **chưa tick Checkbox 1**, nút gửi bị vô hiệu hóa / trả lỗi validation rõ ràng (đảm bảo nguyên tắc *Im lặng không phải là đồng ý* của Luật 91/2025/QH15).

---

### Module M4: Cổng Khách hàng (Client Case Portal) & Tra cứu Nhanh Trạng thái

- **US-M4.01 (Tra cứu nhanh trạng thái không cần đăng nhập — Zero PII Leak):**
  Là một chủ quán bận rộn, tôi muốn nhập nhanh Mã hồ sơ để xem hồ sơ của mình đang ở bước nào trong 5 bước mà không cần nhớ mật khẩu ngay lập tức.
  - **Acceptance Criteria:**
    - **Given** người dùng mở trang `/tra-cuu-ho-so`;
    - **When** nhập `Mã hồ sơ` (`TR-YYYYMM-XXXX`) và `4 ký tự cuối SĐT` (hoặc Email đăng ký), vượt qua rate-limit;
    - **Then** hệ thống **CHỈ hiển thị**: Mã hồ sơ, Tên gói dịch vụ, Thanh tiến độ 5 bước (Bước hiện tại & ngày cập nhật gần nhất) và Trạng thái tổng quát (ví dụ: *"Đang thực hiện Bước 3: Kết nối đầu mối"*);
    - **And** **TUYỆT ĐỐI KHÔNG** trả về trong JSON API hay trên HTML bất kỳ dữ liệu cá nhân/nhạy cảm nào (không họ tên, không SĐT, không email, không địa chỉ quán, không tên file đính kèm, không chi tiết tài chính);
    - **And** hiển thị nút *"Đăng nhập Cổng Khách hàng để xem tài liệu & chi tiết hồ sơ"*.

- **US-M4.02 (Đăng ký / Đăng nhập Cổng Khách hàng & Chống IDOR tuyệt đối):**
  Là một chủ quán đã sử dụng dịch vụ, tôi muốn đăng nhập bằng Email và Mật khẩu để xem toàn bộ hồ sơ của quán mình, tải checklist, tải lên giấy tờ pháp lý và không ai khác xem được hồ sơ của tôi.
  - **Acceptance Criteria:**
    - **Given** tài khoản `CLIENT_OWNER` đăng nhập thành công (session lưu cookie `HttpOnly`, `Secure`, `SameSite=Lax`, mật khẩu băm `Argon2id` hoặc `bcrypt`, có khóa tạm chống brute-force);
    - **When** chủ quán truy cập danh sách hồ sơ `/khach-hang/ho-so` hoặc chi tiết `/khach-hang/ho-so/:caseUuid`;
    - **Then** Server chỉ trả về các hồ sơ có `owner_user_id === currentUser.id`; mọi nỗ lực đổi `caseUuid` hoặc `documentUuid` sang hồ sơ của chủ quán khác đều bị trả về HTTP `403 Forbidden` hoặc `404 Not Found` và ghi nhận sự kiện cảnh báo vào Audit Log;
    - **And** toàn bộ phản hồi API của Cổng Khách hàng đều gắn header `Cache-Control: no-store, private`.

- **US-M4.03 (Tải lên an toàn Giấy ĐKKD, Giấy ủy quyền & Danh mục tác phẩm Acoustic):**
  Là chủ quán, tôi muốn tải lên bản chụp Giấy ĐKKD, Sơ đồ mặt bằng, Giấy ủy quyền đã ký (nếu nhờ nộp thay) hoặc danh mục bài hát đêm nhạc Acoustic một cách an toàn và thấy rõ trạng thái pháp lý đã duyệt hay cần bổ sung.
  - **Acceptance Criteria:**
    - **Given** chủ quán đang ở trong chi tiết hồ sơ thuộc sở hữu của mình;
    - **When** chủ quán chọn loại tài liệu (`BUSINESS_LICENSE`, `FLOOR_PLAN`, `POWER_OF_ATTORNEY`, `ACOUSTIC_SETLIST`, `PAYMENT_RECEIPT`) và tải lên tệp;
    - **Then** hệ thống kiểm tra **Allow-list định dạng** (`.pdf`, `.jpg`, `.jpeg`, `.png`, `.docx`, `.csv`), xác thực cả **MIME type lẫn Magic Bytes** thực tế của tệp, chặn tệp > `10 MB`, đổi tên tệp sang `UUID`, mã hóa lưu vào **Private Document Vault** (không truy cập công khai);
    - **And** nếu chủ quán chọn loại `ACOUSTIC_SETLIST`, cho phép nhập trực tiếp danh sách bài hát dạng form text đơn giản *(Tên bài hát – Tác giả – Dự kiến thời lượng/ngày diễn)* **hoặc** tải lên tệp `.pdf/.docx/.csv`;
    - **And** nếu chủ quán tải `POWER_OF_ATTORNEY` (Giấy ủy quyền), hiển thị trước **Tuyên bố phạm vi ủy quyền theo BLDS 2015**, tải mẫu khung Giấy ủy quyền, và sau khi tải lên hệ thống gắn trạng thái `POA_PENDING_REVIEW` chờ `LEGAL_RISK` thẩm định;
    - **And** chủ quán chỉ tải về tệp đã gửi thông qua **Signed URL có thời hạn ngắn (≤ 5 phút)** với header `Content-Disposition: attachment` và `X-Content-Type-Options: nosniff`.

- **US-M4.04 (Thanh toán Phiếu Phí Dịch vụ TuneRight qua Adapter VietQR/VNPay mô phỏng & Yêu cầu Hoàn phí):**
  Là chủ quán, tôi muốn xem phiếu phí dịch vụ TuneRight minh bạch (tách rời tiền bản quyền), thanh toán thuận tiện qua VietQR/VNPay (Adapter mô phỏng ở MVP) hoặc tải lên ảnh biên lai, và gửi yêu cầu hủy/hoàn phí minh bạch theo mốc 5 bước nếu thay đổi kế hoạch.
  - **Acceptance Criteria:**
    - **Given** hồ sơ đã được chốt gói dịch vụ và tạo `ServiceFeeInvoice` (`status = UNPAID`);
    - **When** chủ quán mở tab *Phí dịch vụ*;
    - **Then** giao diện hiển thị rõ: Mô tả hạng mục dịch vụ TuneRight, Số tiền phí dịch vụ, **Hộp cảnh báo màu nổi tách bạch**: *"Khoản phí này CHỈ là phí dịch vụ hỗ trợ quy trình của TuneRight, KHÔNG bao gồm tiền bản quyền âm nhạc nộp cho VCPMC/RIAV hoặc chủ thể quyền"*;
    - **And** hỗ trợ 2 phương thức thanh toán ở MVP: *(i)* Nút thanh toán qua **Adapter VietQR/VNPay mô phỏng** (chuyển sang giao diện mô phỏng cổng thanh toán, phát webhook có chữ ký HMAC + idempotency key để cập nhật trạng thái `PAID`), và *(ii)* Hiển thị thông tin chuyển khoản (Placeholder staging) + upload ảnh biên lai chuyển khoản chờ `FINANCE_ACCOUNTING` xác nhận;
    - **And** chủ quán có thể nhấn *"Yêu cầu hủy dịch vụ / hoàn phí"* khi hồ sơ chưa hoàn tất Bước 5 → hệ thống hiển thị rõ mức hoàn dự kiến theo mốc hiện tại (**100%** trước Bước 3; **50%** hoặc đối trừ tại Bước 3–4) trước khi gửi yêu cầu đến `FINANCE_ACCOUNTING`.

- **US-M4.05 (Trung tâm Quyền Dữ liệu Cá nhân — Privacy Center theo Điều 4 Luật 91/2025/QH15):**
  Là chủ thể dữ liệu, tôi muốn tự xem các dữ liệu cá nhân mình đã cung cấp, lịch sử đồng ý (Consent), rút lại sự đồng ý nhận tin hoặc gửi yêu cầu chỉnh sửa/xóa dữ liệu cá nhân.
  - **Acceptance Criteria:**
    - **Given** chủ quán truy cập `/khach-hang/quyen-du-lieu`;
    - **When** trang tải;
    - **Then** hiển thị danh sách nhóm dữ liệu cá nhân đang lưu trữ, danh sách Consent đang hiệu lực (kèm ngày giờ đồng ý & phiên bản chính sách) và nút gạt **Rút lại sự đồng ý** cho mục đích nhận tin tiếp thị (có hiệu lực ngay lập tức);
    - **And** cung cấp nút gửi yêu cầu **Chỉnh sửa / Hạn chế xử lý / Xóa dữ liệu cá nhân** (tạo phiếu `DSAR_REQUEST` gắn hạn xử lý và thông báo rõ trường hợp dữ liệu phải giữ theo nghĩa vụ pháp lý về chứng từ kế toán hoặc lưu trữ nhật ký theo NĐ 53/2022 sẽ được tách/ẩn danh đúng luật).

---

### Module M5: Trung tâm Kiến thức, FAQ & Bộ 5 Trang Pháp lý Bắt buộc

- **US-M5.01 (Đọc bài viết hướng dẫn trung tính & tra cứu FAQ):**
  Là chủ quán chưa hiểu rõ về bản quyền âm nhạc, tôi muốn đọc các bài viết giải thích ngắn gọn, dễ hiểu và không hù dọa.
  - **Acceptance Criteria:**
    - **Given** người dùng truy cập `/kien-thuc` hoặc `/hoi-dap`;
    - **When** tìm kiếm hoặc lọc theo chủ đề (*Nhạc nền quán cà phê*, *Live Acoustic*, *Spotify/YouTube cá nhân vs thương mại*, *Hai lớp quyền Tác giả & Liên quan*, *Quy trình 5 bước*);
    - **Then** hiển thị tối thiểu 4 bài viết nền tảng mẫu và bộ FAQ ≥ 10 câu hỏi trọng tâm (khớp kiến thức đã kiểm chứng trong `PRODUCT_DOMAIN_BRIEF.md`);
    - **And** cuối mỗi bài viết tự động đính kèm **Disclaimer khóa cứng**: *"Nội dung mang tính thông tin hỗ trợ quy trình, không thay thế ý kiến tư vấn pháp lý chính thức của luật sư hay quyết định của cơ quan/tổ chức quản lý quyền có thẩm quyền."*

- **US-M5.02 (Truy cập đầy đủ 5 Trang Pháp lý bắt buộc từ Footer):**
  Là người dùng hoặc cán bộ thẩm định hồ sơ `online.gov.vn`, tôi muốn mở, đọc và in được đầy đủ 5 trang chính sách bắt buộc từ mọi trang trên website.
  - **Acceptance Criteria:**
    - **Given** bất kỳ trang công khai nào trên website;
    - **Then** Footer luôn chứa liên kết hoạt động tới 5 trang: `/phap-ly/gioi-han-vai-tro`, `/phap-ly/dieu-kien-giao-dich`, `/phap-ly/chinh-sach-phi-va-hoan-tien`, `/phap-ly/chinh-sach-bao-ve-du-lieu`, `/phap-ly/thong-tin-chu-so-huu`;
    - **And** nội dung khớp 100% khung pháp lý tại `TUNERIGHT_LEGAL_COMPLIANCE.md` (có đánh số phiên bản & ngày hiệu lực, hỗ trợ in trình duyệt sạch đẹp theo Điều 28 NĐ 52/2013/NĐ-CP).

---

### Module M6: Cổng Quản trị Nội bộ (Internal Ops Portal cho 9 Thành viên)

- **US-M6.01 (Quản lý Lead sàng lọc, Chuyển đổi Hồ sơ & Phân công Nhân sự):**
  Là `ADMIN_COORDINATOR` hoặc `SALES_ADVISOR`, tôi muốn xem danh sách yêu cầu sàng lọc miễn phí mới gửi, ghi nhận nhật ký tư vấn Zalo, chuyển đổi Lead thành Hồ sơ dịch vụ 5 bước và phân công cho `CASE_OPERATOR`.
  - **Acceptance Criteria:**
    - **Given** nhân sự đăng nhập `/quan-tri` với vai trò hợp lệ;
    - **When** xem danh sách Lead mới → mở chi tiết (chỉ thấy dữ liệu đúng quyền RBAC) → tạo Hồ sơ dịch vụ chính thức gắn gói `PKG_BGM_YEARLY` hoặc `PKG_ACOUSTIC_SHOW` và phân công `CASE_OPERATOR`;
    - **Then** hệ thống tạo Hồ sơ ở `STEP_1_RECEIVED`, gửi thông báo đến Chủ quán (qua Portal/Email Adapter) và ghi đầy đủ vào `WORM Audit Log`.

- **US-M6.02 (Phê duyệt / Khóa Giấy ủy quyền — Vai trò `LEGAL_RISK` với MFA bắt buộc):**
  Là thành viên `LEGAL_RISK`, tôi muốn thẩm định Giấy ủy quyền khách hàng tải lên theo checklist 6 tiêu chí BLDS 2015, nhập ngày hiệu lực/ngày hết hạn/phạm vi ủy quyền rồi phê duyệt hoặc yêu cầu bổ sung.
  - **Acceptance Criteria:**
    - **Given** `LEGAL_RISK` đã xác thực MFA (TOTP) thành công;
    - **When** mở tài liệu `POWER_OF_ATTORNEY` đang `POA_PENDING_REVIEW` (tải qua Signed URL ngắn hạn, mọi lượt mở tệp đều tự động ghi Audit Log);
    - **Then** có thể đánh dấu 6 tiêu chí kiểm tra BLDS 2015, nhập `valid_from`, `valid_until`, `scope_summary` và chọn **Phê duyệt (`POA_APPROVED`)**, **Yêu cầu bổ sung (`POA_REVISION_REQUIRED`)** hoặc **Thu hồi (`POA_REVOKED`)**;
    - **And** nếu chưa có `POA_APPROVED` còn hạn, hệ thống **khóa cứng** nút *"Xác nhận đại diện nộp hồ sơ thay chủ quán"* ở màn hình của `CASE_OPERATOR`.

- **US-M6.03 (Quản lý Phiếu Phí Dịch vụ & Xử lý Hoàn tiền — Vai trò `FINANCE_ACCOUNTING` với MFA):**
  Là `FINANCE_ACCOUNTING`, tôi muốn tạo/xác nhận phiếu thu phí dịch vụ TuneRight, đối soát biên lai hoặc giao dịch từ Adapter VietQR/VNPay và duyệt hoàn phí theo mốc 5 bước.
  - **Acceptance Criteria:**
    - **Given** `FINANCE_ACCOUNTING` đã xác thực MFA;
    - **When** duyệt biên lai chuyển khoản hoặc xử lý yêu cầu hoàn tiền;
    - **Then** trạng thái phiếu thu cập nhật chính xác (`PAID` / `REFUNDED_100` / `REFUNDED_PARTIAL` / `REJECTED`), sinh mã biên nhận phí dịch vụ ghi rõ *"Phí dịch vụ hỗ trợ quy trình TuneRight — Không bao gồm tiền bản quyền âm nhạc"*, và ghi Audit Log không thể sửa xóa;
    - **And** `FINANCE_ACCOUNTING` **không thể** truy cập xem/tải tệp ảnh CCCD hoặc Giấy ủy quyền của khách hàng.

- **US-M6.04 (Cấu hình Phiên bản Mức Lương cơ sở, Xử lý DSAR & Kiểm tra WORM Audit Log — `ADMIN_COORDINATOR` với MFA):**
  Là `ADMIN_COORDINATOR`, tôi muốn cập nhật Mức lương cơ sở mới khi Chính phủ ban hành Nghị định mới mà không cần sửa code, theo dõi xử lý yêu cầu xóa/rút đồng ý dữ liệu (DSAR) và tra cứu nhật ký kiểm toán.
  - **Acceptance Criteria:**
    - **Given** `ADMIN_COORDINATOR` đã xác thực MFA;
    - **When** thêm phiên bản `base_salary` mới (gồm: Số tiền, Số hiệu Nghị định, Ngày hiệu lực);
    - **Then** Công cụ Dự toán M2 lập tức sử dụng phiên bản mới kể từ ngày hiệu lực và vẫn lưu giữ phiên bản cũ (`2.530.000 VNĐ` — NĐ 161/2026/NĐ-CP) trong lịch sử;
    - **And** khi xử lý phiếu `DSAR_REQUEST` (sau khi có xác nhận của `LEGAL_RISK`), hệ thống thực hiện xóa/ẩn danh PII đúng quy định, đồng thời bảo toàn tính toàn vẹn chứng từ kế toán & Audit Log;
    - **And** màn hình Audit Log chỉ hỗ trợ xem, lọc theo `actor`, `action`, `case_id`, `date_range` và xuất báo cáo có kiểm soát — **tuyệt đối không có nút Sửa/Xóa**.

---

## 6. Bảng Phân loại Dữ liệu (Data Classification Matrix)

Tuân thủ **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** (hiệu lực `01/01/2026`) và **Nghị định 53/2022/NĐ-CP** (Điều 26), toàn bộ dữ liệu trong website TuneRight được phân làm **4 cấp độ bảo mật**:
- **C1 — Công khai (`Public`):** Không chứa PII; cho phép cache CDN/Edge.
- **C2 — Nội bộ (`Internal`):** Dữ liệu vận hành không định danh trực tiếp cá nhân; chỉ truy cập nội bộ có xác thực.
- **C3 — Dữ liệu cá nhân cơ bản (`Basic PII` theo Luật 91/2025):** Định danh cá nhân/liên hệ chủ quán; bắt buộc mã hóa, phân quyền chặt, `Cache-Control: no-store`.
- **C4 — Dữ liệu cá nhân nhạy cảm & Pháp lý mật (`Sensitive PII & Legal Confidential` theo Luật 91/2025):** Ảnh/số CCCD, Giấy ủy quyền có chữ ký/con dấu, hồ sơ pháp lý cơ sở, chứng từ tài chính định danh; lưu kho mã hóa tách biệt, MFA nội bộ, Signed URL ngắn hạn, log mọi lượt xem.

| Nhóm dữ liệu cụ thể | Cấp độ | Phân loại Luật 91/2025 | Kho lưu trữ đích (Đầu vào Pha 2) | Bảo vệ & Caching | Quyền truy cập | Thời hạn lưu giữ (Retention) & Xử lý xóa/ẩn danh |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- |
| Nội dung trang chủ, Kiến thức, FAQ, Chính sách pháp lý, Hệ số Phụ lục II NĐ 17/2023, Mức lương cơ sở | **C1** | Không phải DLCN | Core Ops DB / Static CDN | HTTPS TLS 1.3; cho phép cache CDN | Tất cả (`GUEST`+) | Lưu giữ suốt vòng đời hệ thống (có lịch sử phiên bản tham số). |
| Mã hồ sơ, Trạng thái 5 bước tổng quan, Loại gói, Checklist tiêu chuẩn, Setlist bài hát không chứa PII | **C2** | Không phải DLCN | Core Ops DB | TLS 1.3; `Cache-Control: private, no-cache` | Chủ sở hữu (`R*`) + Nội bộ theo RBAC | 5 năm sau khi đóng hồ sơ để đối chiếu vận hành/gia hạn. |
| Thông tin liên hệ Chủ quán (Họ tên, SĐT/Zalo, Email, Tên/Địa chỉ quán), Tài khoản đăng nhập (`CLIENT_OWNER`, Nhân sự nội bộ) | **C3** | **DLCN cơ bản** | **PII & Consent Vault** (tách khỏi Core DB) | TLS 1.3 + Mã hóa At-Rest (AES-256) + Mật khẩu băm Argon2id/bcrypt; **`Cache-Control: no-store`** | Chủ sở hữu (`R*/U*`); Nội bộ đúng RBAC (một số vai trò `R-Mask`) | Lưu trong thời gian cung cấp dịch vụ + tối thiểu **24 tháng** dữ liệu/log theo NĐ 53/2022 khi thuộc diện lưu trữ; **xóa/ẩn danh trong 72h–đúng hạn** khi chủ thể yêu cầu DSAR & hết nghĩa vụ pháp lý. |
| **Bản ghi Đồng ý (Consent Registry):** mục đích, phiên bản chính sách, dấu thời gian, IP hash, User-Agent, lịch sử rút đồng ý | **C3** | **DLCN cơ bản** (Bằng chứng tuân thủ) | **PII & Consent Vault** (Append-Only) | TLS 1.3 + AES-256; không cho sửa đè; `no-store` | Chủ sở hữu (`R*`); `ADMIN_COORD`, `LEGAL_RISK` | Tối thiểu **36 tháng** sau khi rút đồng ý hoặc chấm dứt dịch vụ để chứng minh tuân thủ Luật 91/2025. |
| **Ảnh/Tệp CCCD, Giấy ĐKKD/Hộ kinh doanh, Sơ đồ mặt bằng, Giấy ủy quyền có chữ ký/con dấu** | **C4** | **DLCN nhạy cảm / Pháp lý mật** | **Private Encrypted Document Vault** (Block Public Access) | AES-256 + Kiểm tra Magic Bytes + Đổi tên UUID + **Signed URL ≤ 5 phút** + `Content-Disposition: attachment` + **`Cache-Control: no-store`** | Chủ sở hữu (`C*/R*`); **`LEGAL_RISK` (MFA)**; `ADMIN_COORD` (MFA); `CASE_OPS` (chỉ hồ sơ được giao sau duyệt). **CẤM `SALES`, `FINANCE`, `CSKH`** | Lưu tối đa **12 tháng** sau khi hoàn tất Bước 5 hoặc hết hạn ủy quyền (trừ khi chủ quán gia hạn hoặc pháp luật yêu cầu khác); xóa an toàn ngay khi hoàn thành yêu cầu xóa DSAR hợp lệ (đối với hồ sơ không còn tranh chấp). |
| **Phiếu phí dịch vụ TuneRight, Biên lai chuyển khoản, Dữ liệu hoàn tiền** | **C4** | **DLCN nhạy cảm (tài chính)** | Core Finance Table + Private Document Vault (biên lai) | TLS 1.3 + AES-256; HMAC Webhook verification; `no-store` | Chủ sở hữu (`R*`); **`FINANCE_ACCOUNTING` (MFA)**; `ADMIN_COORD` (MFA) | **05 đến 10 năm** theo Luật Kế toán Việt Nam (khi chủ thể yêu cầu xóa DSAR, hệ thống ẩn danh thông tin không bắt buộc và giữ nguyên chứng từ kế toán luật định kèm giải trình rõ cho khách hàng). |
| **Nhật ký Kiểm toán Bất biến (WORM Audit Logs):** `actor_id`, `role`, `action`, `resource_id`, `timestamp`, `ip_address` | **C3/C4** | Dữ liệu nhật ký hệ thống | **WORM Audit Store** (Append-Only) | Chỉ ghi thêm, không sửa/xóa; sao lưu định kỳ; `no-store` | Chỉ đọc: `ADMIN_COORD`, `LEGAL_RISK`, `FINANCE_ACCOUNTING` (log tài chính) | **Tối thiểu 24 tháng** bắt buộc theo Điều 26 **Nghị định 53/2022/NĐ-CP** (khuyến nghị 36 tháng cho log ủy quyền & tài chính). |

> **Quy tắc cứng cho Môi trường Staging/Demo trên Vercel:** Toàn bộ dữ liệu chạy trên bản Demo/Staging công khai chỉ được phép sử dụng dữ liệu thử nghiệm giả lập (`Seed / Mock Data`), **tuyệt đối không nhập dữ liệu C3/C4 thật (ảnh CCCD thật, Giấy ĐKKD thật, SĐT thật của khách hàng)** cho tới khi hoàn tất cấu hình Data Residency tại Việt Nam hoặc nộp Hồ sơ Đánh giá tác động chuyển dữ liệu ra nước ngoài theo Luật 91/2025/QH15 ở Pha 6.

---

## 7. Yêu cầu Phi chức năng (Non-Functional Requirements — NFR)

### 7.1. Yêu cầu Bảo mật (Chuẩn OWASP ASVS Level 2–3)
1. **Xác thực & Phiên làm việc:** Mật khẩu tối thiểu 10 ký tự (chữ hoa, chữ thường, số), băm bằng `Argon2id` (hoặc `bcrypt` cost ≥ 12). Phiên đăng nhập sử dụng Cookie `HttpOnly`, `Secure`, `SameSite=Lax` (tuyệt đối **không lưu JWT/Session Token trong `localStorage` hoặc `sessionStorage`**). Bắt buộc **MFA (TOTP)** cho `ADMIN_COORDINATOR`, `LEGAL_RISK`, `FINANCE_ACCOUNTING`. Khóa tài khoản tạm thời sau 5 lần đăng nhập sai liên tiếp.
2. **Kiểm soát Truy cập & Chống IDOR/BOLA:** Mọi ID tài nguyên công khai qua URL/API dùng `UUIDv4/v7` (không dùng số nguyên tự tăng đoán được). Mọi API đọc/ghi/tải tệp đều phải xác thực **RBAC + Ownership** tại tầng Server.
3. **Phòng thủ Biểu mẫu Công khai & Tải tệp:** Áp dụng Rate Limiting theo IP/phiên (Vercel Firewall/Middleware) và lớp chống bot (Cloudflare Turnstile hoặc Honeypot) cho Form Sàng lọc M3, Công cụ Dự toán M2 và Tra cứu nhanh M4. Kiểm tra Allow-list đầu vào, chống XSS/SQLi/CSRF, xác thực MIME + Magic Bytes cho mọi tệp upload (chặn tuyệt đối `.svg`, `.html`, `.js`, `.exe`, `.php`, `.sh`).
4. **Tính toàn vẹn Tích hợp & Kiểm toán:** Mọi Webhook của Adapter Thanh toán (`VietQR/VNPay`) và Thông báo (`Zalo`) bắt buộc xác thực chữ ký **HMAC-SHA256** và chống xử lý lặp (**Idempotency Key**). Ghi nhận `WORM Audit Log` cho mọi hành động nhạy cảm: đăng nhập/thất bại, xem/tải tài liệu C4, duyệt/thu hồi Giấy ủy quyền, chuyển trạng thái hồ sơ, xác nhận/hoàn phí dịch vụ, sửa Mức lương cơ sở, xử lý DSAR.
5. **Security Headers bắt buộc (`vercel.json` & Middleware):** Cấu hình đầy đủ `Content-Security-Policy` (nghiêm ngặt, không `unsafe-eval`), `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, và `Cache-Control: no-store` cho toàn bộ API trả về C3/C4.

### 7.2. Yêu cầu Hiệu năng, Trải nghiệm & Khả năng Tiếp cận
- **Responsive Mobile-First:** Tối ưu thao tác trên điện thoại (đa số chủ quán F&B tra cứu và trao đổi qua Zalo di động).
- **Hiệu năng (Core Web Vitals):** `LCP < 2.5s`, `CLS < 0.1`, `INP < 200ms` trên kết nối 4G phổ thông tại Việt Nam; thời gian phản hồi Công cụ Dự toán M2 `< 300ms`.
- **Khả năng Tiếp cận (Accessibility):** Đạt tối thiểu **WCAG 2.1 AA** (tỷ lệ tương phản chữ/nền ≥ 4.5:1 trên cả nền Xanh Navy đậm lẫn nền sáng), hỗ trợ điều hướng bàn phím và nhãn form chuẩn cho trình đọc màn hình.
- **Khả năng In ấn:** Các trang Pháp lý M5, Bản tóm tắt nhu cầu M3 và Biên nhận phí dịch vụ M4 phải có kiểu trình bày in ấn (`@media print`) rõ ràng theo Điều 28 NĐ 52/2013/NĐ-CP.

### 7.3. Yêu cầu Đóng gói GitHub & Tương thích Deploy Vercel
- Toàn bộ mã nguồn, cấu hình và tài liệu nằm độc lập trong `d:\Antigravity\Âm nhạc\tuneright\`.
- Bắt buộc có `.gitignore` chặt (chặn `.env*`, tệp upload cục bộ, SQLite/DB cục bộ, khóa bí mật), `.env.example` mô tả đầy đủ từng biến môi trường (tuyệt đối không commit giá trị thật), `vercel.json` cấu hình định tuyến & Security Headers, và `.github/workflows/ci.yml` chạy tự động `lint`, `typecheck`, `unit/integration test` và `build`.
- Kiến trúc tầng lưu trữ được trừu tượng hóa qua biến môi trường để bản Staging chạy mượt trên Vercel, còn bản Production Việt Nam dễ dàng đấu nối DB/Vault đặt tại Data Center Việt Nam (Viettel IDC / VNPT Cloud / FPT Cloud) theo kiến trúc Hybrid Data Residency.

---

## 8. Bàn giao Đầu vào cho Pha 2 & Pha 3

1. **Cho Pha 2 (`web-security-architect`):**
   - Thiết kế kiến trúc 4 tầng tách kho dữ liệu khớp Bảng Phân loại Dữ liệu (Mục 6): `Core Ops DB`, `PII & Consent Vault`, `Private Encrypted Document Vault`, `WORM Audit Store`.
   - Thiết kế ERD bao phủ đầy đủ 8 vai trò RBAC, Máy trạng thái 5 bước, thực thể `PowerOfAttorney` có khóa cứng, tách biệt `ServiceFeeInvoice` khỏi `ReferenceRoyaltyEstimate`, bảng phiên bản `BaseSalaryConfig` (khởi tạo `2.530.000 VNĐ/tháng` theo NĐ 161/2026/NĐ-CP) và bảng `DsarRequest`.
   - Thiết kế API Spec + Threat Model (OWASP ASVS Level 2–3) cho toàn bộ 6 rủi ro đặc thù của TuneRight và lộ trình Hybrid Data Residency cho deploy Vercel.
2. **Cho Pha 3 (`web-uiux-designer`):**
   - Thiết kế Sitemap, User Flow & Mockup (Desktop + Mobile) bám sát Logo gốc & bảng màu Navy / Gradient Cyan–Blue–Purple, đảm bảo vị trí nổi bật không thể bỏ qua cho: *Bảng minh bạch vai trò*, *Công cụ Dự toán tách 2 khoản + Disclaimer khóa cứng*, *Consent UI opt-in không tick sẵn*, *Tra cứu nhanh không lộ PII*, *Cổng Khách hàng 5 bước + Privacy Center*, *Footer 5 trang pháp lý + thẻ Placeholder chuẩn* và *Cổng Quản trị 6 vai trò*.
