# TÀI LIỆU THIẾT KẾ UI/UX, SITEMAP, USER FLOWS, DESIGN SYSTEM & BỘ MOCKUP TRỰC QUAN — WEBSITE TUNERIGHT (GATE 3 · PHIÊN BẢN v2.0 — MẪU 2)

**Dự án:** TuneRight — Nền tảng Trung gian Hỗ trợ Quy trình Bản quyền Âm nhạc cho F&B & Không gian Acoustic tại Việt Nam  
**Thư mục cô lập dự án:** `d:\Antigravity\Âm nhạc\tuneright\`  
**Mã tài liệu:** `TR-P3-UIUX-DS-v2.0` *(Bản v1 cũ đã sao lưu nguyên vẹn tại `tuneright/docs/design/backup/v1_pre_redesign/`)*  
**Ngày ban hành:** 03/12/2026  
**Đơn vị soạn thảo:** Agent Pha 3 (`web-uiux-designer`) — dưới sự điều phối của `web-orchestrator`  
**Tài liệu đầu vào:** `PRODUCT_DOMAIN_BRIEF.md` (`TR-P0-DOMAIN-BRIEF-v1.1`), `TUNERIGHT_PRD.md` (`TR-P1-PRD-v1.0`), `TUNERIGHT_LEGAL_COMPLIANCE.md` (`TR-P1-LEGAL-v1.0`), `TUNERIGHT_ARCHITECTURE_ERD_API.md` (`TR-P2-ARCH-ERD-API-v1.0`)  
**Phong cách Chủ dự án đã phê duyệt chính thức:** **Mẫu 2 — Hãng thu âm & Phòng trà Acoustic đương đại** *(tham chiếu tinh thần Marmoset · Soundtrack · Musicbed)*  
**Tài sản bàn giao Gate 3 v2:**
- Bản sao chính thức Logo gốc: `tuneright/docs/design/assets/tuneright-logo.jpg`
- Bộ 7 ảnh PNG Mockup v2 Retina 2x đồng bộ Mẫu 2: `tuneright/docs/design/mockups/01_home_desktop.png` → `07_triage_portal_mobile.png`
- Bản Word song song (nhúng Logo gốc & 7 ảnh Mockup v2): `tuneright/docs/design/TUNERIGHT_UIUX_DESIGN_SYSTEM.docx`

---

## 1. Định hướng Thẩm mỹ Khóa cứng (Mẫu 2) & Quy tắc Chống "AI SaaS Slop"

### 1.1. Bản sắc Thị giác Đời thực — Hãng Thu Âm & Phòng Trà Acoustic Đương Đại
TuneRight giúp các quán cà phê, pub nhỏ và phòng trà Acoustic tại Việt Nam dùng **âm nhạc thật của con người** một cách đàng hoàng, gọn gàng. Giao diện website **v2.0** được tái thiết kế hoàn toàn theo **Mẫu 2** để mang hơi thở biên tập âm nhạc thực thụ, tách biệt tuyệt đối khỏi các mẫu web AI/SaaS đại trà:
- **Tương phản phẳng, dứt khoát:** Nền trắng tinh khiết `#FFFFFF` kết hợp nền xám phòng thu `#F6F7F9` và mảng khối phẳng màu xanh đêm sâu `#0E1726` — tạo chiều sâu bằng bố cục bất đối xứng, khoảng thở rộng và lưới đường kẻ mảnh `1px #E2E6EC`.
- **Điểm nhấn tiết chế có chủ đích:** Màu xanh cobalt phẳng `#1D4ED8` cho hành động chính và màu xanh Zalo `#005CE6` cho kênh trao đổi quen thuộc nhất của chủ quán F&B.
- **Nhịp điệu âm nhạc tinh tế:** Dải thanh sóng âm tối giản vẽ bằng đường thẳng đều (SVG minimalist) trên khối phẳng xanh đêm `#0E1726`, đồng điệu tự nhiên với 4 thanh sóng âm trong **Logo gốc `tuneright-logo.jpg`**.
- **Góc bo sắc gọn đồng nhất (`4px`):** Bảng biểu, biểu mẫu, nút bấm và khối đối chiếu dùng góc `4px` phẳng gọn như ấn phẩm âm nhạc và hồ sơ tư vấn thật.

### 1.2. Sáu Điều Cấm Tuyệt đối cho Pha 4a (Anti-AI-Slop Guardrails)
1. **CẤM** gradient tím–cyan phát sáng trên nút bấm, viền khung hoặc nền (kể cả radial-gradient glow trên nền tối).
2. **CẤM** đặt pill badge / kicker / eyebrow trang trí phía trên tiêu đề `H1` — để chính `H1` mang trọng lượng biên tập.
3. **CẤM** dùng lưới 4 ô stat card bo tròn, lưới 5 ô card bước đóng hộp hoặc 3 card bảng giá đóng khung giống nhau tăm tắp — thay bằng dải sự thật kẻ vạch đứng, danh sách 5 bước kẻ dòng ngang `1px` và bảng khung phí dạng danh mục ấn phẩm.
4. **CẤM** lồng card trong card hoặc lạm dụng bóng đổ dày; **CẤM** kẻ `border-left` màu dày > `1px` trên hộp lưu ý.
5. **CẤM** dùng emoji thay icon — toàn bộ biểu tượng dùng SVG đơn nét đồng nhất (`stroke-width: 1.8px`).
6. **CẤM** để lộ mã kỹ thuật hay câu chữ mở ngoặc rườm rà ra giao diện người dùng (chi tiết ở Mục 1.3).

### 1.3. Quy chuẩn Ngôn ngữ Giao diện (Tiếng Việt Đời thường, Sạch Mã Kỹ thuật)
Theo phản hồi trực tiếp của Chủ dự án, **toàn bộ 7 màn hình v2** tuân thủ nguyên tắc **tách biệt mã hệ thống (chỉ dùng trong code/API) khỏi chữ hiển thị cho chủ quán**:
- **Xóa sạch trên UI:** Không bao giờ in ra màn hình các chuỗi kỹ thuật như `DISC_STAGING`, `DISC_ESTIMATOR`, `DISC_TRIAGE`, `DISC_POA`, `DISC_INVOICE`, `DISC_FOOTER`, `PKG_BGM_YEARLY`, `PKG_ACOUSTIC_SHOW`, `PKG_SCREENING`, `CLIENT_OWNER`, `POA_PENDING_REVIEW`, `HTTP 409`, hay chuỗi đóng khung `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...]`.
- **Bỏ kiểu mở ngoặc chằng chịt:** Diễn đạt mạch lạc bằng câu ngắn, dấu phẩy hoặc dấu gạch ngang dài (`—`), giọng điệu bình tĩnh, thân thiện như chuyên viên am hiểu trò chuyện trực tiếp với chủ quán cà phê.
- **Bảo toàn 100% sự thật pháp lý bằng lời tự nhiên:** Giữ đầy đủ tinh thần 9 quy tắc cứng & 7 tuyên bố miễn trừ của `TUNERIGHT_LEGAL_COMPLIANCE.md` (không bán nhạc, không tự cấp giấy phép, không hù dọa phạt tiền, tách bạch tiền bản quyền và phí dịch vụ, không lời chứng thực giả, trích dẫn nguồn khảo sát nội bộ tháng 11/2026 tự nhiên, nêu rõ thông tin pháp nhân & dấu Bộ Công Thương đang hoàn thiện trước ngày mở vận hành thương mại).

---

## 2. Sitemap Toàn diện & Ánh xạ Tuyến URL (`vercel.json` Alignment)

Mọi tuyến đường dẫn khớp **100%** với `tuneright/docs/architecture/TUNERIGHT_ARCHITECTURE_ERD_API.md` (Mục 3.3).

```mermaid
flowchart TD
    ROOT["/ — Trang chủ M1\n(Hero Trắng vs Xanh đêm, Dải sóng âm, 3 cột thực tế, 5 bước kẻ dòng, Bảng phí danh mục, Footer)"]

    ROOT --> M2["/du-toan-chi-phi — Ước tính chi phí tham khảo M2\n(Tách 2 khối Đen/Trắng cho Tiền bản quyền & Phí TuneRight + Diễn giải 4 bước)"]
    ROOT --> M3["/sang-loc — Sàng lọc miễn phí M3\n(2 ô đồng ý không đánh dấu sẵn -> Kết quả 2 lớp quyền + Zalo 0 PII)"]
    ROOT --> QL["/tra-cuu-ho-so — Tra cứu nhanh M4\n(Mã hồ sơ + 4 số cuối ĐT -> Chỉ hiện tiến độ bước, không lộ thông tin cá nhân)"]
    ROOT --> M5["/kien-thuc & /hoi-dap — Kiến thức âm nhạc & Hỏi đáp M5\n(Bài viết đời thường trung tính, Hỏi đáp + Lưu ý không thay thế luật sư)"]
    ROOT --> LEG["/phap-ly/* — 5 Trang chính sách công khai\n(Hỗ trợ in ấn sạch @media print theo NĐ 52/2013 & 85/2021)"]
    ROOT --> AUTH["/khach-hang/dang-nhap & /dang-ky\n(Email + Mật khẩu, Cookie HttpOnly)"]
    ROOT --> ADM_AUTH["/quan-tri/dang-nhap & /mfa\n(Nội bộ 6 bộ phận + Bắt buộc xác thực 2 lớp cho Quản trị, Pháp lý, Kế toán)"]

    AUTH --> CP["/khach-hang/ho-so — Cổng Chủ quán M4\n(Chỉ chủ tài khoản xem được, không lưu đệm CDN)"]
    CP --> CP_D["/khach-hang/ho-so/:caseUuid\n(Thanh 5 bước phẳng, Giấy tờ & Ủy quyền + Thu hồi, Phiếu phí tách riêng)"]
    CP --> CP_P["/khach-hang/quyen-du-lieu — Quản lý quyền dữ liệu cá nhân\n(6 nhóm quyền Luật BV DLCN 2025: Gạt tắt nhận tin, Xuất/Sửa/Xóa)"]

    ADM_AUTH --> ADM["/quan-tri — Cổng Quản trị Nội bộ M6 (Đội 9 thành viên / 6 bộ phận)"]
    ADM --> ADM1["/quan-tri/leads & /cases (Điều phối, Kinh doanh, Vận hành, CSKH)"]
    ADM --> ADM2["/quan-tri/poa (Chỉ Bộ phận Pháp lý + 2FA: 6 tiêu chí BLDS 2015)"]
    ADM --> ADM3["/quan-tri/tai-chinh (Chỉ Kế toán + 2FA: Phiếu phí & Hoàn tiền)"]
    ADM --> ADM4["/quan-tri/cau-hinh-luong (Chỉ Quản trị viên + 2FA: Mức lương cơ sở động)"]
    ADM --> ADM5["/quan-tri/dsar & /audit-logs (Nhật ký kiểm toán chỉ đọc & Chuỗi toàn vẹn)"]
```

### Bảng Ánh xạ Tuyến URL, Phân quyền & Chính sách Lưu đệm

| Tuyến URL | Phân hệ | Đối tượng truy cập | Cache Header | Nội dung pháp lý bắt buộc trên giao diện |
| :--- | :---: | :--- | :--- | :--- |
| `/` | M1 | Khách vãng lai & Chủ quán | Public (C1) | Thanh thông báo bản thử nghiệm *(khi chưa Production)*, Tuyên bố vai trò trung gian ở Footer, 5 trang chính sách |
| `/du-toan-chi-phi` | M2 | Khách vãng lai & Chủ quán | Public (API `no-store`) | Tách bạch 2 khoản Đen/Trắng, thanh khẳng định không cộng gộp, lưu ý mức tham khảo Nghị định 17/2023 |
| `/sang-loc` | M3 | Khách vãng lai & Chủ quán | `no-store` | 2 ô đồng ý dữ liệu mặc định không đánh dấu sẵn, lưu ý phạm vi bản tóm tắt, nút Zalo không gắn thông tin cá nhân |
| `/tra-cuu-ho-so` | M4 | Khách vãng lai & Chủ quán | `no-store` | Chỉ hiện mã hồ sơ, gói hỗ trợ, bước hiện tại và ngày cập nhật — tuyệt đối không hiện dữ liệu cá nhân |
| `/kien-thuc`, `/hoi-dap` | M5 | Khách vãng lai & Chủ quán | Public (C1) | Lưu ý cuối bài viết mang tính hướng dẫn quy trình, không thay thế ý kiến luật sư |
| `/phap-ly/*` (5 trang) | M5 | Khách vãng lai & Cơ quan thẩm định | Public + `@media print` | Đầy đủ 5 trang theo NĐ 52/2013 & Luật BV DLCN 2025, có nút in sạch sẽ |
| `/khach-hang/*` | M4 | Chủ quán đã đăng nhập | `no-store, private` | Lưu ý phạm vi ủy quyền BLDS 2015, nút Thu hồi ủy quyền, lưu ý phiếu phí không gồm tiền bản quyền, 6 quyền dữ liệu |
| `/quan-tri/*` | M6 | 6 bộ phận nội bộ *(2FA cho 3 bộ phận)* | `no-store, private` | Khóa cứng nộp thay khi chưa đủ 6 tiêu chí, nhật ký kiểm toán chỉ đọc không nút sửa/xóa |

---

## 3. Năm Luồng Người dùng Cốt lõi (User Flows)

### 3.1. Chủ quán: Trang chủ → Ước tính chi phí → Sàng lọc miễn phí → Nhắn Zalo
```mermaid
flowchart LR
    A["Trang chủ / (M1)\nXem ngay ví dụ quán 40 m²"] --> B["/du-toan-chi-phi (M2)\nChọn Loại quán, Khu vực, m²"]
    B --> C["Nhận 2 khối tách bạch\nTiền bản quyền tham khảo (Đen)\nPhí TuneRight (Trắng)"]
    C -->|"Mang sẵn thông số sang sàng lọc"| D["/sang-loc (M3)\nĐiền nguồn nhạc & liên hệ"]
    D --> E{"Đã chủ động đánh dấu\nô đồng ý bắt buộc?"}
    E -->|"Chưa"| E1["Nút gửi khóa — nhắc quy định\nkhông đánh dấu không coi là đồng ý"]
    E1 --> D
    E -->|"Đã chọn"| F["Gửi hồ sơ -> Sinh Mã TR-YYYYMM-XXXX\nTóm tắt 2 lớp quyền & 4 giấy tờ"]
    F --> G["Mở Zalo kèm tin nhắn mẫu\nchỉ chứa Mã hồ sơ"]
    F --> H["Tạo tài khoản Chủ quán\ntheo dõi tiến độ 5 bước"]
```

### 3.2. Chủ quán: Tra cứu nhanh vs Cổng Chủ quán 5 bước, Ủy quyền & Phiếu phí
```mermaid
flowchart TD
    S["Chủ quán có Mã hồ sơ"] --> B1{"Cách theo dõi"}
    B1 -->|"Xem nhanh"| Q1["/tra-cuu-ho-so\nNhập Mã hồ sơ + 4 số cuối điện thoại"]
    Q1 --> Q2["Chỉ hiện Bước X/5 & Ngày cập nhật\nKhông hiện tên, SĐT hay giấy tờ"]
    B1 -->|"Xem đầy đủ"| L1["Đăng nhập Email & Mật khẩu\nVào /khach-hang/ho-so/:uuid"]
    L1 --> D1["Tải lên ĐKKD, Danh sách bài hát,\nhoặc Giấy ủy quyền (<= 10 MB)"]
    D1 --> D2["Giấy ủy quyền -> Chờ Pháp lý kiểm tra\nLuôn có nút Thu hồi ủy quyền"]
    L1 --> P1["Phiếu phí dịch vụ TuneRight\nTách riêng tiền bản quyền"]
    P1 --> P2["Quét VietQR thử nghiệm / Tải biên lai\nYêu cầu hoàn phí: 100% / 50% / 0%"]
```

### 3.3. Chủ quán: Tự quản lý quyền dữ liệu cá nhân (Luật 2025)
```mermaid
flowchart LR
    U["Mở mục Quyền dữ liệu cá nhân"] --> V["Xem nhóm dữ liệu đang lưu\nvà ngày đã đồng ý"]
    V --> W["Gạt tắt nhận bản tin Zalo/Email\nHiệu lực ngay lập tức"]
    V --> X["Gửi yêu cầu Tải bản sao /\nChỉnh sửa / Xóa dữ liệu"]
    X --> Y["Phản hồi trong 72 giờ\nBảo toàn chứng từ luật định theo dạng ẩn danh"]
```

### 3.4. Đội 9 thành viên Nội bộ: Xác thực 2 lớp, Duyệt Giấy ủy quyền 6 tiêu chí & Nhật ký kiểm toán
```mermaid
flowchart TD
    I1["Nhân sự đăng nhập /quan-tri"] --> I2{"Thuộc Quản trị, Pháp lý\nhoặc Kế toán?"}
    I2 -->|"Có"| I3["Bắt buộc nhập mã xác thực 2 lớp\ntrước khi vào làm việc"]
    I2 -->|"Không"| I4["Vào đúng phạm vi bộ phận\nChặn xem bản chụp CCCD & Ủy quyền"]
    I3 --> I5["Bộ phận Pháp lý mở Giấy ủy quyền\nMở tệp tạm 5 phút (tự ghi Nhật ký)"]
    I5 --> I6["Kiểm đủ 6 tiêu chí Bộ luật Dân sự 2015\nvà kiểm không gài thu hộ tiền bản quyền"]
    I6 --> I7{"Đủ 6/6 tiêu chí?"}
    I7 -->|"Chưa đủ"| I8["Nút Phê duyệt khóa\nVận hành bị chặn nộp thay"]
    I7 -->|"Đủ 6/6"| I9["Phê duyệt -> Mở khóa nộp thay\nGhi nhận vào Nhật ký chỉ đọc"]
```

---

## 4. Hệ thống Design System & CSS Design Tokens v2 (Mẫu 2 — Bàn giao Pha 4a)

### 4.1. Quy chuẩn Sử dụng Logo Gốc (`tuneright-logo.jpg`)
- **Tệp nguồn duy nhất:** `tuneright/docs/design/assets/tuneright-logo.jpg` (Pha 4a sao chép sang `tuneright/apps/web/assets/images/tuneright-logo.jpg`).
- **Trên Header trắng (`#FFFFFF`):** Đặt ảnh Logo gốc trong ô vuông đen sắc gọn `40×40px` (`border-radius: 4px; background: #000000;`), Mobile `32×32px`, cạnh chữ wordmark **TuneRight** đậm `#0E1726`.
- **Trên khối xanh đêm phẳng (`#0E1726` — Khối minh họa Hero, Footer, Sidebar Quản trị):** Dùng `mix-blend-mode: screen;` trực tiếp lên ảnh để nền đen hòa tan mượt vào `#0E1726`, giữ nguyên 100% tam giác nút Play gradient gốc, chữ TR trắng, 4 thanh sóng âm và ký hiệu `©`.

### 4.2. Bảng Màu Khóa cứng Mẫu 2 & Tương phản WCAG 2.1 AA

| Vai trò màu | CSS Token | Mã Hex | Ứng dụng cụ thể | Độ tương phản (≥ 4.5:1) |
| :--- | :--- | :--- | :--- | :---: |
| **Nền chính** | `--bg-white` | `#FFFFFF` | Nền trang chính, Header, bảng dữ liệu, khối phí TuneRight | `#0E1726` trên `#FFFFFF`: **17.7:1 (AAA)** |
| **Nền phòng thu nhạt** | `--bg-studio` | `#F6F7F9` | Thanh tiêu đề trang con, dải 3 cột thực tế, khung nhập thông số, khu quản trị | `#0E1726` trên `#F6F7F9`: **16.4:1 (AAA)** |
| **Khối phẳng Xanh đêm** | `--ink-night` | `#0E1726` | Khối minh họa Hero, khối Khoản 1 bản quyền M2, Bước đang xử lý M4, Sidebar M6, Footer | `#FFFFFF` trên `#0E1726`: **17.7:1 (AAA)** |
| **Chữ phụ trên nền tối** | `--ink-on-dark-muted` | `#A4B3C9` | Mô tả phụ trên nền `#0E1726` | `#A4B3C9` trên `#0E1726`: **8.3:1 (AAA)** |
| **Màu nhấn chính (Cobalt)** | `--cobalt` | `#1D4ED8` | Nút hành động chính, đường gạch chân menu active, số thứ tự 5 bước | `#FFFFFF` trên `#1D4ED8`: **6.7:1 (AA)** |
| **Kênh Tư vấn Zalo** | `--zalo` | `#005CE6` | Nút Tư vấn Zalo nổi bật trên Header, Hero, kết quả M3 và Mobile | `#FFFFFF` trên `#005CE6`: **5.4:1 (AA)** |
| **Đường kẻ cấu trúc** | `--line` | `#E2E6EC` | Đường kẻ bảng, vạch chia cột mảnh `1px` | Đạt chuẩn non-text contrast |
| **Đạt / Hoàn tất** | `--ok-bg / --ok-ink` | `#ECFDF5` / `#065F46` | Bước đã xong, tệp hợp lệ, xác thực 2 lớp, chuỗi nhật ký toàn vẹn | **7.8:1 (AAA)** |
| **Chờ / Lưu ý tham khảo** | `--warn-bg / --warn-ink` | `#FFFBEB` / `#78350F` | Chờ thanh toán, chờ Pháp lý kiểm tra, hộp lưu ý mức tham khảo | **8.5:1 (AAA)** |
| **Khóa / Cảnh báo cứng** | `--err-bg / --err-ink` | `#FEF2F2` / `#991B1B` | Khẳng định không gộp 2 khoản, nhãn chưa đánh dấu sẵn, khóa nút nộp thay, nút Thu hồi/Xóa | **7.9:1 (AAA)** |

### 4.3. Typography (Self-Host tuân thủ CSP `font-src 'self'`)
Pha 4a tự đóng gói tệp `.woff2` trong `tuneright/apps/web/assets/fonts/` để tuân thủ `vercel.json` CSP:
- **Font biên tập & giao diện (`--font-sans`):** `'Be Vietnam Pro', 'Segoe UI', system-ui, sans-serif` (trọng lượng `400, 500, 600, 700, 800`, chuẩn dấu thanh tiếng Việt).
- **Font số liệu & mã hồ sơ (`--font-mono`):** `'IBM Plex Mono', Consolas, monospace` (bật `font-variant-numeric: tabular-nums` cho mọi số tiền VNĐ, hệ số, mã `TR-202612-0042` và mã toàn vẹn nhật ký).

| Cấp độ chữ | Desktop (`1440px`) | Mobile (`390px`) | Weight | Line Height | Letter Spacing |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Hero H1 (Trang chủ)** | `56px` | `28px` | `800` | `1.07–1.10` | `-0.035em` |
| **Tiêu đề trang con H1** | `36px` | `22px` | `800` | `1.15` | `-0.03em` |
| **Tiêu đề mục H2** | `26px–36px` | `20px` | `800` | `1.18–1.25` | `-0.025em` |
| **Nội dung chính** | `15px–16px` | `13px–14px` | `400` | `1.62–1.68` | `0` |
| **Bảng / Biểu mẫu** | `13px–14px` | `12px–12.5px` | `500–700` | `1.50` | `0` |
| **Con số chi phí lớn** | `26px–34px` | `21px–26px` | `700` | `1.15` | `-0.02em` |

### 4.4. Tệp `tokens.css` Chuẩn Mẫu 2 cho Pha 4a (`apps/web/css/tokens.css`)

```css
:root {
  /* Palette Mẫu 2 — Hãng thu âm & Phòng trà Acoustic (Phẳng, 0 glow/gradient) */
  --bg-white: #FFFFFF;
  --bg-studio: #F6F7F9;
  --ink-night: #0E1726;
  --ink-body: #253041;
  --ink-muted: #526074;
  --ink-on-dark: #F3F6FA;
  --ink-on-dark-muted: #A4B3C9;

  --cobalt: #1D4ED8;
  --cobalt-hover: #1E40AF;
  --zalo: #005CE6;
  --zalo-hover: #004BB8;

  --line: #E2E6EC;
  --line-strong: #CBD3DF;
  --line-dark: #253349;

  /* Semantic Flat States (WCAG 2.1 AA) */
  --ok-bg: #ECFDF5;   --ok-line: #A7F3D0;   --ok-ink: #065F46;
  --warn-bg: #FFFBEB; --warn-line: #FCD34D; --warn-ink: #78350F;
  --err-bg: #FEF2F2;  --err-line: #FECACA;  --err-ink: #991B1B;
  --info-bg: #EFF6FF; --info-line: #BFDBFE; --info-ink: #1E3A8A;

  /* Typography */
  --font-sans: 'Be Vietnam Pro', 'Segoe UI', system-ui, sans-serif;
  --font-mono: 'IBM Plex Mono', Consolas, monospace;

  /* Crisp Radii & Spacing */
  --radius-sm: 3px;
  --radius-md: 4px;
  --space-2: 8px;  --space-3: 12px; --space-4: 16px;
  --space-6: 24px; --space-8: 32px; --space-12: 48px; --space-16: 64px;
  --focus-ring: 0 0 0 3px rgba(29, 78, 216, 0.25);
}
```

### 4.5. Quy chuẩn Responsive (`390px` Mobile-First) & In ấn (`@media print`)
- **Mobile (`360px – 639px`, chuẩn `390px`):** Mọi nút bấm và ô chọn đạt chiều cao chạm tay tối thiểu `44px`; Header gọn gồm Logo vuông `32px`, tên **TuneRight**, nút **Zalo** và nút menu 3 gạch; thanh tiến độ 5 bước chuyển sang dạng danh sách dọc kẻ đường mảnh dễ cuộn một tay.
- **In ấn sạch (`apps/web/css/print.css`):** Áp dụng cho 5 trang chính sách `/phap-ly/*`, Tờ kết quả sàng lọc M3 và Biên nhận phí dịch vụ M4 — ẩn thanh thông báo thử nghiệm, ẩn menu và nút bấm, giữ nền trắng chữ đen, giữ Logo TuneRight cùng nội dung tuyên bố pháp lý đầy đủ theo Điều 28 Nghị định 52/2013.

---

## 5. Bảng Ánh xạ Kỹ thuật → Ngôn ngữ Hiển thị (Cho Pha 4a Không Để Lộ Mã Hệ thống)

Backend API vẫn trả đúng các mã định danh đã chốt ở Gate 2 (`TUNERIGHT_ARCHITECTURE_ERD_API.md`), nhưng **tầng Frontend (`apps/web/`) bắt buộc ánh xạ sang ngôn ngữ tiếng Việt đời thường, sạch sẽ** theo bảng dưới đây:

| Mã nội bộ ở Backend / API | Cách hiển thị BẮT BUỘC trên giao diện người dùng (v2) |
| :--- | :--- |
| `DISC_STAGING` | Thanh mảnh trên cùng: *"Phiên bản chạy thử dùng dữ liệu minh họa — xin vui lòng chưa tải lên giấy tờ cá nhân thật. Mọi thanh toán trên bản này đều là giao dịch thử nghiệm."* *(KHÔNG in chữ `[DISC_STAGING]`)* |
| `DISC_ESTIMATOR` | Hộp vàng nhạt phẳng dưới bảng diễn giải M2 trình bày tự nhiên về mức dự kiến tham khảo theo Phụ lục II Nghị định 17/2023 và xác nhận trực tiếp từ VCPMC/RIAV/chủ thể quyền. |
| `DISC_TRIAGE` | Khung ghi chú cuối kết quả sàng lọc M3 nêu rõ bản tóm tắt chỉ định hướng chuẩn bị hồ sơ, không phải kết luận pháp lý hay xác nhận cấp phép. |
| `DISC_INVOICE` | Hộp vàng nhạt trong Phiếu phí M4 nhấn đậm: *"Khoản này chỉ là phí dịch vụ hỗ trợ của TuneRight, hoàn toàn không gồm tiền bản quyền âm nhạc."* |
| `DISC_POA` | Khung ghi chú dưới Giấy ủy quyền M4 nêu rõ phạm vi, thời hạn và quyền đơn phương thu hồi theo Bộ luật Dân sự 2015. |
| `DISC_ARTICLE` | Khung ghi chú chân bài viết M5 & Hỏi đáp nêu rõ thông tin hướng dẫn quy trình, không thay thế tư vấn luật sư. |
| `DISC_FOOTER` | Đoạn giới thiệu vai trò trung gian tự nhiên ngay cột đầu của Footer xanh đêm `#0E1726`. |
| `PKG_SCREENING` / `PKG_BGM_YEARLY` / `PKG_ACOUSTIC_SHOW` | *Sàng lọc nhu cầu ban đầu* / *Hỗ trợ quán mở nhạc nền* / *Hỗ trợ đêm nhạc Acoustic nhỏ* |
| `POA_PENDING_REVIEW` / `POA_APPROVED` | *Chờ bộ phận Pháp lý kiểm tra* / *Đã phê duyệt ủy quyền* |
| `ADMIN_COORD` / `LEGAL_RISK` / `FINANCE_ACC` / `CASE_OPS` | *Quản trị viên* / *Bộ phận Pháp lý* / *Kế toán* / *Vận hành* |
| 12 trường pháp nhân tiền Go-Live | Diễn đạt gọn tự nhiên ở Staging: *"Hồ sơ pháp nhân, mã số thuế, địa chỉ trụ sở tại TP. Hồ Chí Minh, đường dây nóng, tài khoản Zalo chính thức và dấu xác nhận Thông báo Bộ Công Thương đang được hoàn thiện đầy đủ trước ngày mở vận hành thương mại."* (Cập nhật dữ liệu thật tại Pha 6 từ biến cấu hình `owner_placeholders`). |

---

## 6. Danh mục & Kết quả Kiểm định Trực tiếp 7 Ảnh Mockup v2 (Đồng bộ 100% Mẫu 2)

Toàn bộ 7 ảnh PNG độ phân giải cao **Retina 2x** lưu tại `d:\Antigravity\Âm nhạc\tuneright\docs\design\mockups\` đã được mở xem trực tiếp từng ảnh bằng mắt để kiểm chứng độ sạch lỗi, sự đồng nhất 100% với Mẫu 2 và ngôn ngữ tiếng Việt đời thường:

| STT | Tên tệp PNG (v2 — Mẫu 2) | Kích thước (2x) | Nội dung & Tiêu chí Đã Kiểm chứng Trực tiếp |
| :-: | :--- | :---: | :--- |
| **01** | `mockups/01_home_desktop.png` | `2880 × 4946 px` | **Trang chủ Mẫu 2 (Desktop 1440px):** Header trắng viền đáy 1px + Logo vuông 4px, Hero bất đối xứng Trắng vs Khối phẳng Xanh đêm `#0E1726` có dải sóng âm & ví dụ quán 40 m² tách 2 khoản, Dải thực tế 3 cột + nguồn khảo sát 11/2026 tự nhiên, 5 bước kẻ dòng ngang + Phân định trách nhiệm 2 cột, Bảng khung phí dạng danh mục ấn phẩm, Footer đủ 5 trang chính sách & vị trí dấu Bộ Công Thương. |
| **02** | `mockups/02_estimator_m2_desktop.png` | `2880 × 3229 px` | **Ước tính chi phí tham khảo M2 (Desktop 1440px):** Mức lương cơ sở `2.530.000 đ/tháng` (Nghị định 161/2026), tách 2 khối Đen (`3.415.500 đ/năm` nộp cho VCPMC/RIAV) & Trắng (`300.000 – 500.000 đ/năm` phí TuneRight), thanh khẳng định không cộng gộp, bảng diễn giải 4 bước theo Nghị định 17/2023, lưu ý tham khảo tự nhiên & nút chuyển sang Sàng lọc / Zalo. |
| **03** | `mockups/03_triage_m3_desktop.png` | `2880 × 3478 px` | **Sàng lọc miễn phí & Kết quả M3 (Desktop 1440px):** Chia 2 cột bằng đường kẻ dọc sắc gọn; Trái là Form thông tin quán kèm **2 ô đồng ý dữ liệu cá nhân mặc định không đánh dấu sẵn** & nút gửi đang khóa; Phải là Tờ kết quả mã `TR-202612-0042`, ghi chú nhẹ nhàng về Spotify/YouTube cá nhân, bảng 2 lớp quyền (VCPMC & RIAV), 4 giấy tờ cần chuẩn bị, khối mở Zalo chỉ gắn mã hồ sơ & lưu ý phạm vi bản tóm tắt. |
| **04** | `mockups/04_client_portal_m4_desktop.png` | `2880 × 2533 px` | **Cổng Chủ quán M4 (Desktop 1440px):** Thanh tiến độ 5 bước dạng lưới phẳng (Bước 3 nổi trên nền `#0E1726`), Giấy tờ & Giấy ủy quyền kèm nút **Thu hồi ủy quyền** và phạm vi BLDS 2015, Phiếu phí dịch vụ `400.000 đ` tách tiền bản quyền + VietQR thử nghiệm + chính sách hoàn phí 100%/50%/0%, khối **Tra cứu nhanh không lộ thông tin cá nhân** và **Quản lý quyền dữ liệu cá nhân** (nút gạt tắt nhận tin + tải/sửa/xóa dữ liệu). |
| **05** | `mockups/05_admin_ops_m6_desktop.png` | `2880 × 2178 px` | **Cổng Quản trị Nội bộ M6 (Desktop 1440px):** Sidebar xanh đêm phân rõ 6 bộ phận cho đội 9 thành viên, trạng thái Bộ phận Pháp lý đã xác thực 2 lớp, **6 tiêu chí thẩm định Giấy ủy quyền theo Bộ luật Dân sự 2015** & thanh đỏ trầm khóa cứng nút nộp thay, khung mở tệp mã hóa tạm 5 phút có ghi nhật ký, bảng Mức lương cơ sở động & **Nhật ký kiểm toán chỉ đọc** kèm chuỗi xác thực toàn vẹn 100%. |
| **06** | `mockups/06_home_estimator_mobile.png` | `2240 × 1794 px` | **Bản điện thoại 390px — Trang chủ & Ước tính chi phí:** Hai màn hình 390px đồng bộ tuyệt đối Mẫu 2, nút Zalo ở ngay thanh đầu trang, 2 khối chi phí Đen/Trắng tách rạch ròi, chữ tiếng Việt gọn sáng dễ đọc trên điện thoại. |
| **07** | `mockups/07_triage_portal_mobile.png` | `2240 × 1619 px` | **Bản điện thoại 390px — Sàng lọc & Tra cứu 5 bước + Zalo:** Kiểm chứng 2 ô đồng ý không đánh dấu sẵn, danh sách tiến độ 5 bước kẻ mảnh không lộ thông tin cá nhân và nút **Nhắn Zalo hỏi về hồ sơ này** nổi bật. |

---

## 7. Bàn giao Trực tiếp cho Pha 4a (`web-frontend-builder`) & Pha 5 (`qa-agent-team`)

1. **Cho Pha 4a (`web-frontend-builder` — chỉ ghi trong `tuneright/apps/web/`):**
   - Bám sát **100% Mẫu 2 (`v2.0`)**: dùng chính xác bảng màu `#FFFFFF / #F6F7F9 / #0E1726 / #1D4ED8 / #005CE6 / #E2E6EC`, góc bo `4px`, không thêm gradient tím–cyan phát sáng hay bóng đổ dày.
   - Sao chép Logo gốc từ `tuneright/docs/design/assets/tuneright-logo.jpg` sang `tuneright/apps/web/assets/images/tuneright-logo.jpg` và tự đóng gói font `Be Vietnam Pro` + `IBM Plex Mono` trong `apps/web/assets/fonts/` (tuân thủ CSP `font-src 'self'`).
   - Áp dụng nghiêm ngặt **Mục 5 (Bảng ánh xạ ngôn ngữ hiển thị)** — không để lộ mã hệ thống `DISC_*`, `PKG_*`, `POA_*`, `HTTP 409` ra màn hình người dùng.
2. **Cho Pha 5 (`qa-agent-team` — Read-Only Verification):**
   - Đối chiếu từng màn hình chạy thực tế trên trình duyệt với 7 ảnh PNG Mockup v2 tại `tuneright/docs/design/mockups/`, kiểm tra WCAG 2.1 AA, Consent mặc định không đánh dấu sẵn, Tra cứu nhanh 0 PII, tách bạch 2 khoản phí, khóa cứng nộp thay khi chưa duyệt 6 tiêu chí, Nhật ký kiểm toán không nút sửa/xóa và chế độ in `@media print` cho 5 trang chính sách.
