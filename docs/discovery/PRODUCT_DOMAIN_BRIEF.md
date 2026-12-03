# HỒ SƠ NGHIÊN CỨU SẢN PHẨM & KIẾN THỨC CHUYÊN NGÀNH (GATE 0)
**Dự án:** TuneRight — Nền tảng Trung gian Hỗ trợ Quy trình Cấp phép Quyền Sử dụng Âm nhạc cho F&B & Không gian Acoustic tại Việt Nam  
**Thư mục cô lập dự án:** `d:\Antigravity\Âm nhạc\tuneright\`  
**Mã tài liệu:** `TR-P0-DOMAIN-BRIEF-v1.1`  
**Ngày lập:** 02/12/2026  
**Đơn vị thực hiện:** Agent Pha 0 (`web-product-researcher`) — dưới sự điều phối của `web-orchestrator`  
**Trạng thái:** Hoàn thiện trình duyệt Gate 0 (đã đối chiếu 100% tài liệu gốc người dùng cung cấp, kiểm chứng pháp lý Việt Nam 2025–2026 và bổ sung chuẩn đóng gói GitHub + Deploy Vercel)

---

## 1. Tóm tắt Điều hành & Định vị Cốt lõi

### 1.1. Định nghĩa Sản phẩm
**TuneRight** là dịch vụ trung gian hỗ trợ quy trình cấp phép quyền sử dụng âm nhạc dành cho **quán cà phê, trà sữa, pub/lounge, không gian acoustic quy mô nhỏ đến vừa (ưu tiên thị trường TP.HCM)**, với lộ trình mở rộng sang ban tổ chức sự kiện nhỏ, chuỗi F&B và các tỉnh/thành phố khác.

- **Slogan:** *"Rights Made Simple, Music Made Special"* — *"Đơn giản hóa bản quyền – Thăng hoa trải nghiệm âm nhạc."*
- **Big Idea:** **"TỪ GIAI ĐIỆU ĐẾN GIÁ TRỊ KINH DOANH"**
- **5 Từ khóa cốt lõi (Key Words):** *Giai điệu – Trải nghiệm – Bản quyền – Kết nối – Giá trị*.
- **Tính cách thương hiệu:** **Am hiểu & Tin cậy** | **Vai trò:** **Người đồng hành & Kết nối** | **Hình ảnh:** Hiện đại, chuyên nghiệp, dễ tiếp cận, đáng tin cậy.

> **⚠️ Lưu ý phân biệt quan trọng cho toàn bộ Đội Agent Pha 1–6:**  
> Dự án **TuneRight** trong workspace này là **dự án khởi nghiệp Việt Nam độc lập** phục vụ quy trình bản quyền âm nhạc cho cơ sở F&B & đêm nhạc Acoustic tại Việt Nam (theo 2 tài liệu PDF gốc & Logo do chủ dự án cung cấp). Dự án này **KHÔNG liên quan** đến dự án nước ngoài trùng tên (`tuneright.fyi` — nền tảng cấp phép dữ liệu huấn luyện AI). Toàn bộ PRD, Kiến trúc, UI/UX, Mã nguồn và Kiểm thử phải bám sát **100% mô hình TuneRight Việt Nam** trong hồ sơ này và lưu gọn toàn bộ trong thư mục riêng **`d:\Antigravity\Âm nhạc\tuneright\`**.

### 1.2. Nguồn lực Thực tế, Phạm vi MVP & Đóng gói GitHub / Vercel
Theo tài liệu kế hoạch dự án gốc và xác nhận của người dùng:
- **Đội ngũ vận hành:** **9 thành viên** phân nhiệm theo 6 chức năng (*Điều phối/Quản trị, Kinh doanh–Tư vấn, Pháp lý–Rủi ro, Tài chính–Kế toán, Chăm sóc khách hàng, Vận hành hồ sơ*).
- **Quy mô vốn thử nghiệm 6 tháng tại TP.HCM:** **18.000.000 VNĐ** (phân bổ: web demo & biểu mẫu `3.500.000 VNĐ`, công cụ quản lý hồ sơ `500.000 VNĐ`, tư vấn pháp lý `4.500.000 VNĐ`; mục tiêu 6 tháng đầu: `8 đơn hàng` ~ `4.400.000 VNĐ`, năm 1: `20 đơn hàng`).
- **Mục tiêu xây dựng website đợt này:** **Full-stack MVP chạy thực tế cục bộ / Staging** theo triết lý **KISS (gọn nhẹ, tối ưu chi phí vận hành, bảo mật chặt chẽ)** — chạy thật toàn bộ giao diện Web, Backend API, Cơ sở dữ liệu và Engine nghiệp vụ lõi; các kết nối bên ngoài cần pháp nhân/API thương mại (*Zalo OA Webhook, cổng thanh toán VNPay/VietQR, eKYC/Chữ ký số*) được xây theo kiến trúc **Adapter mô phỏng chuẩn giao diện** để dễ dàng cắm khóa thật khi triển khai Production.
- **Yêu cầu đóng gói GitHub & Triển khai Vercel (bắt buộc xuyên suốt Pha 2–5):**
  - **Cô lập dự án & GitHub Repository:** Toàn bộ mã nguồn, tài liệu và cấu hình TuneRight nằm độc lập trong `d:\Antigravity\Âm nhạc\tuneright\` để khởi tạo thành một **Git repository độc lập** sẵn sàng đẩy lên GitHub, kèm `.gitignore` chặt (tuyệt đối chặn `.env*`, khóa bí mật, tệp upload/PII, dữ liệu DB cục bộ), `.env.example` đầy đủ chú thích và **GitHub Actions CI** (tự động kiểm tra lint, typecheck, unit/integration test và build).
  - **Tương thích Deploy Vercel:** Cấu trúc dự án tương thích trực tiếp **Vercel GitHub Integration**, bao gồm tệp `vercel.json` cấu hình đầy đủ **Security Headers** (`Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `X-Frame-Options: DENY`, `Strict-Transport-Security`, `Permissions-Policy`), quản lý biến môi trường an toàn qua Vercel Environment Variables và tối ưu cho mô hình serverless/edge.
- **Ngôn ngữ giao diện chính:** **Tiếng Việt** (khớp 100% tài liệu nội bộ gốc, giữ nguyên slogan song ngữ *"Rights Made Simple, Music Made Special"*).

---

## 2. Nhận diện Thương hiệu & Tài nguyên Đầu vào (Cho Pha 3 — UI/UX)

| Hạng mục | Thông tin chính thức từ tài liệu gốc (11/2026) | Ghi chú triển khai cho Pha 3 & Pha 4a |
| :--- | :--- | :--- |
| **Tệp Logo gốc** | `C:/Users/dinhq/.gemini/antigravity/brain/4c1d15f7-517d-431c-94dd-3bfa8426a371/.user_uploaded/media_1796193116005_4dc6af24.jpg` | Sử dụng đúng tệp ảnh logo gốc của người dùng (sao chép vào tài sản tĩnh của `tuneright/apps/web/` ở Pha 4a), không tự bịa biến thể sai bố cục. |
| **Cấu trúc biểu tượng Logo** | Tam giác bo góc (nút Play) viền **gradient Cyan → Xanh dương → Tím**; chữ **TR** cách điệu màu trắng (trên nền tối) / xanh navy (trên nền trắng); dải thanh sóng âm bên trái chữ T (*4 thanh bo tròn trên ảnh logo gốc; tài liệu mô tả 3 thanh âm thanh*); ký hiệu **©** ở góc trên bên phải. | Chuẩn bị 2 biến thể hiển thị trên nền tối và nền sáng khớp tài liệu thương hiệu. |
| **Bảng màu chủ đạo** | **Xanh Navy đậm** (nền bìa/heading/header), **Gradient Cyan – Blue – Purple** (nút CTA chính, viền nhấn thương hiệu), **Nền trắng / xanh nhạt / tím nhạt** (nền nội dung, thẻ thông tin). | Đảm bảo độ tương phản chữ/nền đạt tối thiểu **WCAG 2.1 AA**. |
| **Giọng điệu nội dung (Tone of Voice)** | Am hiểu, thân thiện, bình tĩnh, minh bạch, đồng hành cùng chủ quán nhỏ. | **Cấm** giọng điệu hù dọa phạt tiền, ép mua dịch vụ hay khẳng định pháp lý tuyệt đối. |

---

## 3. Mô hình Kinh doanh Hybrid, Phân khúc Khách hàng & Dữ liệu Khảo sát Nội bộ

### 3.1. Mô hình Vận hành Hybrid (2 Giai đoạn)
1. **Giai đoạn đầu (Cốt lõi MVP):** Trung gian hỗ trợ thông tin, sàng lọc nhu cầu sử dụng nhạc của cơ sở, lập checklist hồ sơ cần chuẩn bị, xác định và kết nối đúng chủ thể quyền / tổ chức đại diện có thẩm quyền, đồng hành theo dõi tiến trình xử lý.
2. **Giai đoạn mở rộng có điều kiện:** Đại diện nộp hồ sơ / thực hiện thủ tục thay khách hàng **CHỈ KHI có hợp đồng hoặc văn bản ủy quyền hợp lệ và đúng phạm vi** theo quy định pháp luật dân sự.

### 3.2. Phân khúc Khách hàng & Dữ liệu Khảo sát Nội bộ TuneRight (11/2026)

> **Quy tắc trích dẫn bắt buộc trên Website & Tài liệu:** Mọi số liệu khảo sát dưới đây khi hiển thị công khai **phải ghi rõ nguồn là "Khảo sát nội bộ của TuneRight thực hiện tháng 11/2026 (n=22 khách đến quán; n=30 chủ quán/ban tổ chức), không đại diện cho toàn thị trường"**.

1. **Khách hàng trả phí trực tiếp (Trọng tâm MVP):** Chủ / quản lý quán cà phê, trà sữa, pub/lounge quy mô nhỏ đến vừa, ưu tiên địa bàn TP.HCM (**70% mẫu = 21/30**; TP.HCM chiếm **56,7% = 17/30**).
   - **Thực trạng rủi ro:** **55,6% (15/27)** hiện đang bỏ qua thủ tục bản quyền âm nhạc và chấp nhận rủi ro.
   - **Điểm nghẽn (Pain Points):** **8/30** gặp khó do quy định phức tạp/thiếu hướng dẫn rõ ràng; **8/30** chưa nắm được cách tính tiền bản quyền; **7/30** khó xác định đúng đầu mối liên hệ và cập nhật quy định mới.
   - **Nhu cầu hỗ trợ (n=27):** **17/27** muốn có hướng dẫn thủ tục rõ ràng; **16/27** muốn tiết kiệm thời gian; **15/27** quan tâm chi phí hợp lý.
   - **Tiêu chí lựa chọn dịch vụ (n=27):** **18/27** ưu tiên chi phí hợp lý; **17/27** ưu tiên sự uy tín & tin cậy.
   - **Kênh tư vấn ưu tiên nhất:** **Zalo (12/27 người)**, bên cạnh Facebook Fanpage, điện thoại trực tiếp và các cộng đồng F&B.
2. **Nhóm thụ hưởng gián tiếp (Khách đến quán — minh chứng giá trị kinh doanh của âm nhạc):**
   - **90% (18/20)** khách thích không gian quán có nhạc nền (trong đó **50%** thích nhạc không lời nhẹ nhàng; **38,9%** thích nhạc có lời thịnh hành).
   - **83,3% (15/18)** cho biết sẽ ngồi lâu hơn hoặc quay lại nếu âm nhạc của quán phong phú và liền mạch.
3. **Nhóm mở rộng (Pha sau):** Ban tổ chức sự kiện nhỏ, không gian biểu diễn acoustic định kỳ, chuỗi F&B và mở rộng ngoài TP.HCM.

### 3.3. Danh mục Dịch vụ & Khung Phí Thử nghiệm

> **Nguyên tắc tách bạch tài chính bắt buộc:** Các mức phí dưới đây **chỉ là phí dịch vụ hỗ trợ quy trình của TuneRight**, **KHÔNG bao gồm tiền bản quyền âm nhạc** mà khách hàng phải thanh toán trực tiếp cho chủ thể quyền hoặc tổ chức đại diện tập thể quyền.

| STT | Gói dịch vụ dự kiến thử nghiệm | Mức phí dịch vụ TuneRight | Đầu ra (Deliverables) |
| :-: | :--- | :--- | :--- |
| 1 | **Sàng lọc nhu cầu ban đầu** | **Miễn phí** | Tiếp nhận loại hình cơ sở, diện tích/không gian, nguồn nhạc đang dùng, hình thức sử dụng → xuất **Bản tóm tắt nhu cầu sơ bộ** & checklist xác minh. |
| 2 | **Hỗ trợ trường hợp sử dụng nhạc nền** | **300.000 – 500.000 VNĐ / quán / năm** | Lập hồ sơ nhu cầu, xác định đầu mối có thẩm quyền, hướng dẫn chuẩn bị giấy tờ (hoặc đại diện nộp khi có giấy ủy quyền hợp lệ), theo dõi tiến độ & nhắc lịch gia hạn. |
| 3 | **Hỗ trợ chương trình Acoustic / đêm nhạc nhỏ** | **500.000 – 1.500.000 VNĐ / show** | Sàng lọc danh mục biểu diễn trực tiếp, lập checklist kê khai tác phẩm/tần suất, kết nối đúng đơn vị có thẩm quyền, theo dõi phản hồi trước/sau sự kiện. |

### 3.4. Quy trình Cung cấp Dịch vụ 5 Bước & Các Phân khu Tính năng Website (Từ Storyboard Trang 19 & BMC)

```text
[Bước 1: Tiếp nhận] ──▶ [Bước 2: Xác định trường hợp] ──▶ [Bước 3: Kết nối đầu mối]
 (Loại hình, m²,          (Nhạc nền / Bản ghi âm /         (Xác định chủ thể quyền /
  nguồn nhạc,              Live Acoustic / Đêm nhạc →       tổ chức đại diện có thẩm
  hình thức dùng)          Bản tóm tắt + Checklist)         quyền & bước tiếp theo)
                                                                      │
[Bước 5: Theo dõi, Bàn giao & Đồng hành] ◀── [Bước 4: Hỗ trợ hồ sơ] ◀─┘
 (Cập nhật trạng thái, bàn giao phản hồi,     (Hướng dẫn chuẩn bị hồ sơ; CHỈ đại diện
  nhắc lịch gia hạn & thay đổi mô hình)        nộp thay khi có văn bản ủy quyền hợp lệ)
```

Các phân khu tính năng cốt lõi cần có trên Website MVP:
1. **Công cụ Tra cứu Chi phí Dự kiến Tham khảo (Storyboard Trang 19):** Chủ quán nhập loại hình cơ sở, khu vực địa lý, diện tích (m²), hình thức sử dụng nhạc (nhạc nền / live acoustic) → hiển thị minh bạch **2 khoản tách biệt**: *(i) Dự kiến tham khảo tiền bản quyền theo khung quy định hiện hành (nộp cho đơn vị có thẩm quyền)* và *(ii) Dự kiến phí dịch vụ hỗ trợ TuneRight*, kèm khuyến cáo bắt buộc phải xác minh chính thức với cơ quan/tổ chức quản lý quyền.
2. **Biểu mẫu Sàng lọc Nhu cầu Miễn phí & Nút Kết nối Tư vấn Zalo:** Thu thập thông tin đầu vào chuẩn hóa, sinh ngay mã hồ sơ + bản tóm tắt nhu cầu sơ bộ, hỗ trợ chuyển nhanh sang tư vấn qua **Zalo** (kênh số 1 của chủ quán) hoặc theo dõi trực tiếp trên web.
3. **Cổng Khách hàng (Client Case Portal):** Theo dõi trạng thái hồ sơ qua đúng 5 bước, tải checklist tài liệu cần nộp, tải lên hồ sơ pháp lý/giấy ủy quyền an toàn, nhận phản hồi bàn giao và xem lịch nhắc gia hạn.
4. **Trung tâm Kiến thức & Minh bạch Pháp lý:** Sơ đồ quy trình 5 bước, **Bảng so sánh minh bạch "TuneRight hỗ trợ gì — Chủ thể có thẩm quyền thực hiện gì"**, kho bài viết giải thích dễ hiểu (ví dụ: sự khác biệt giữa tài khoản Spotify/YouTube cá nhân và phát nhạc thương mại), FAQ và Chính sách bảo vệ dữ liệu cá nhân.
5. **Cổng Quản trị Nội bộ (Internal Ops Portal cho 9 thành viên):** Quản lý yêu cầu sàng lọc, phân công chuyên viên, rà soát pháp lý–ủy quyền, quản lý tiến độ hồ sơ, quản lý bảng thu phí dịch vụ (tách khỏi tiền bản quyền) và nhật ký kiểm toán.

---

## 4. Kiến thức Chuyên ngành: Bản quyền Âm nhạc cho F&B & Acoustic tại Việt Nam

*(Toàn bộ kiến thức dưới đây đã được kiểm chứng thực tế từ các nguồn pháp lý và cơ quan/tổ chức chính thức tại Việt Nam).*

### 4.1. Hai lớp quyền độc lập & Chủ thể Quản lý Quyền tại Việt Nam
Khi một quán cà phê, nhà hàng hoặc không gian acoustic phát nhạc phục vụ khách hàng, pháp luật Sở hữu trí tuệ Việt Nam phân tách thành **2 lớp quyền độc lập** (*nguồn: Luật SHTT 07/2022/QH15, Nghị định 17/2023/NĐ-CP, VCPMC, Copyrights.vn*):

1. **Quyền tác giả (Author's Rights — phần nhạc và lời bài hát):** Tổ chức đại diện tập thể lớn nhất tại Việt Nam là **VCPMC** (*Trung tâm Bảo vệ Quyền tác giả Âm nhạc Việt Nam* — `vcpmc.org`), hoạt động trên cơ sở nhận ủy thác của các nhạc sĩ/tác giả thành viên.
2. **Quyền liên quan (Related Rights — bản ghi âm, ghi hình & quyền người biểu diễn):**
   - Đối với **bản ghi âm, ghi hình đã công bố**: Đại diện tiêu biểu là **RIAV** (*Hiệp hội Công nghiệp Ghi âm Việt Nam*) hoặc trực tiếp hãng thu âm/nhà sản xuất bản ghi nắm giữ quyền.
   - Đối với **biểu diễn trực tiếp (Live Acoustic)** hoặc quyền của ca sĩ/nghệ sĩ biểu diễn: Có thể liên quan tới quyền biểu diễn tác phẩm trước công chúng (VCPMC/tác giả) và các tổ chức quản lý quyền người biểu diễn (như APPA) tùy trường hợp cụ thể.

### 4.2. Các tình huống sử dụng âm nhạc phổ biến tại Quán & Bản chất Pháp lý

| Tình huống sử dụng tại quán | Bản chất pháp lý (Theo Luật SHTT & NĐ 17/2023/NĐ-CP) | Điểm chủ quán hay hiểu nhầm |
| :--- | :--- | :--- |
| **Phát nhạc nền từ YouTube, Spotify, Apple Music (gói cá nhân)** | Hành vi phát nhạc phục vụ khách hàng tại cơ sở kinh doanh là **khai thác thương mại**. Theo Khoản 1, 2 Điều 33 Luật SHTT & Điều 34 NĐ 17/2023/NĐ-CP, sử dụng bản ghi âm đã công bố để kinh doanh **không phải xin phép trước** từng tác giả nhưng **phải trả tiền bản quyền** cho chủ sở hữu quyền tác giả & quyền liên quan. | Nhiều chủ quán nghĩ mua **Spotify Premium / YouTube Premium** là đã có bản quyền mở quán; thực tế gói cá nhân chỉ cấp quyền sử dụng phi thương mại, cá nhân/gia đình (*nguồn: Tuổi Trẻ, Thanh Niên, Nhân Dân*). |
| **Tổ chức đêm nhạc Acoustic / biểu diễn trực tiếp (Live Music)** | Biểu diễn tác phẩm âm nhạc trước công chúng là quyền tài sản độc quyền của chủ sở hữu quyền tác giả. Quán/BTC cần kê khai danh mục tác phẩm dự kiến trình diễn, thời lượng và tần suất tổ chức để làm thủ tục với VCPMC hoặc trực tiếp tác giả (*nguồn: VCPMC*). | Đánh đồng phí nhạc nền hằng năm với quyền tổ chức biểu diễn live acoustic; bỏ qua việc kê khai danh sách bài hát biểu diễn. |
| **Dùng kho nhạc thương mại (Business Music) hoặc nhạc Creative Commons thương mại** | Là phương án hợp pháp thay thế nếu nền tảng/kho nhạc đã giải tỏa quyền thương mại và cấp chứng nhận sử dụng cho cơ sở kinh doanh, hoặc giấy phép Creative Commons cho phép rõ mục đích thương mại (*nguồn: Tuổi Trẻ, AudioBay*). | Dùng nhạc gắn mác "No Copyright" trên YouTube không kiểm tra điều khoản thương mại hoặc sử dụng nhầm giấy phép CC-NC (Phi thương mại). |

### 4.3. Khung Công thức Tham khảo theo Phụ lục II Nghị định 17/2023/NĐ-CP
Theo **Phụ lục II ban hành kèm Nghị định 17/2023/NĐ-CP** (*nguồn: Wikisource / Thư viện Pháp luật / VnExpress / Copyrights.vn*), biểu mức tiền bản quyền đối với cơ sở kinh doanh sử dụng bản ghi âm, ghi hình thương mại theo năm được cấu trúc như sau:

`Tiền bản quyền tham khảo (1 năm) = (Mức lương cơ sở × Hệ số diện tích lũy tiến) × Hệ số khu vực địa lý`

- **Giới hạn trần pháp định:** Tối đa không vượt quá **`8 × Mức lương cơ sở / năm`** đối với các loại hình cơ sở thông thường dưới đây.
- **Hệ số diện tích theo Phụ lục II Nghị định 17/2023/NĐ-CP:**
  - *Quán cà phê – giải khát:* Đến `15 m²` áp dụng hệ số `0,35/năm`; từ trên `15 m²` đến `50 m²` cộng dồn `0,04/m²/năm`; trên `50 m²` cộng dồn `0,02/m²/năm`.
  - *Nhà hàng, phòng hội thảo, hội nghị:* Đến `50 m²` áp dụng hệ số `2,0/năm`; từ trên `50 m²` đến `100 m²` cộng dồn `0,05/m²/năm`; trên `100 m²` cộng dồn `0,03/m²/năm`.
- **Hệ số phân loại khu vực địa lý:**
  - **Hà Nội và TP. Hồ Chí Minh:** `100%` | **Đô thị loại I:** `80%` | **Đô thị loại II:** `50%` | **Đô thị loại III:** `20%` | **Vùng sâu, vùng xa, đặc biệt khó khăn:** `10%`.
- **Yêu cầu kỹ thuật bắt buộc với Công cụ Dự toán trên Website TuneRight:**
  - Tham số *Mức lương cơ sở* phải là **cấu hình quản trị có phiên bản & ngày hiệu lực** (không hardcode cứng) để cập nhật ngay khi Chính phủ ban hành mức mới.
  - Mọi kết quả hiển thị từ công cụ tra cứu bắt buộc đi kèm **tuyên bố miễn trừ hiển thị rõ ràng**: *"Kết quả chỉ là mức dự kiến tham khảo dựa trên khung Phụ lục II Nghị định 17/2023/NĐ-CP; mức tiền bản quyền chính thức và phạm vi quyền áp dụng (VCPMC, RIAV hoặc chủ thể quyền khác) phải được đơn vị có thẩm quyền xác nhận trực tiếp theo hồ sơ thực tế của cơ sở."*

---

## 5. Khung Pháp lý Việt Nam (2025–2026), Giới hạn Bắt buộc & Lưu ý Triển khai Cloud/Vercel

### 5.1. Ranh giới Pháp lý & Nguyên tắc Nội dung Cứng (Hard Compliance Rules)
Mọi màn hình, biểu mẫu, email thông báo và tài liệu xuất ra từ website TuneRight **bắt buộc tuân thủ tuyệt đối** 9 nguyên tắc sau (trích xuất từ BMC & Kế hoạch 14 ngày gốc của TuneRight):

1. **Vai trò trung gian:** TuneRight là đơn vị hỗ trợ và kết nối quy trình — **KHÔNG phải chủ sở hữu quyền tác giả/quyền liên quan**, **KHÔNG phải tổ chức đại diện tập thể quyền**.
2. **Giới hạn phạm vi dịch vụ:** TuneRight **KHÔNG tự bán quyền sử dụng âm nhạc**, **KHÔNG tự cấp giấy phép**, **KHÔNG tự quyết định mức tiền bản quyền** và **KHÔNG cam kết loại bỏ tuyệt đối mọi rủi ro pháp lý hay đảm bảo chắc chắn được cấp phép**.
3. **Điều kiện đại diện nộp hồ sơ:** Chỉ thực hiện đại diện nộp hồ sơ/thủ tục thay khách hàng khi có **hợp đồng dịch vụ hoặc văn bản ủy quyền hợp lệ và đúng phạm vi**.
4. **Tách bạch dòng tiền:** **Tiền bản quyền âm nhạc** trả cho chủ thể quyền/tổ chức quản lý quyền **KHÔNG phải doanh thu của TuneRight** và phải hiển thị tách biệt hoàn toàn với phí dịch vụ hỗ trợ của TuneRight.
5. **Không hù dọa pháp lý:** Trình bày quy định pháp luật trung tính, khách quan, hướng dẫn giải pháp; không dùng ngôn từ đe dọa phạt tiền/đóng cửa quán.
6. **Không kết luận pháp lý tuyệt đối:** Các hướng dẫn trên website mang tính thông tin hỗ trợ quy trình, không thay thế ý kiến tư vấn pháp lý chính thức của luật sư hay quyết định của cơ quan/tổ chức có thẩm quyền.
7. **Không tự khẳng định biểu mức cố định chưa xác minh:** Mọi con số tiền bản quyền đều phải ghi nhãn *"dự kiến tham khảo"*.
8. **Không lời chứng thực giả (No Fake Testimonials):** Tuyệt đối không bịa đánh giá/feedback của chủ quán; mọi ví dụ tình huống trên website phải dán nhãn rõ *"Tình huống minh họa"*.
9. **Ghi nguồn minh bạch khi dẫn số liệu khảo sát:** Luôn ghi rõ *"Khảo sát nội bộ TuneRight 11/2026 (n=22 khách đến quán; n=30 chủ quán/BTC), không đại diện toàn thị trường"*.

### 5.2. Ma trận Văn bản Pháp luật Việt Nam Áp dụng Trực tiếp (Cập nhật 2025–2026)

| Văn bản pháp luật & Hiệu lực | Tác động trực tiếp đến Website & Vận hành TuneRight | Yêu cầu cần thiết kế từ Pha 1–4 |
| :--- | :--- | :--- |
| **Luật Sở hữu trí tuệ 07/2022/QH15** (Điều 33, 56, 57) & **Nghị định 17/2023/NĐ-CP** | Phân định rạch ròi giữa **Tổ chức đại diện tập thể quyền** (Điều 56 — phi lợi nhuận như VCPMC/RIAV), **Tổ chức tư vấn, dịch vụ quyền tác giả** (Điều 57 — đòi hỏi điều kiện pháp nhân & nhân sự chuyên môn nếu hành nghề tư vấn/đại diện SHTT chuyên sâu) và vai trò trung gian hỗ trợ quy trình của TuneRight. | Công khai **Bảng phân định trách nhiệm**; không dùng thuật ngữ gây nhầm lẫn TuneRight là CMO hay bên cấp phép; lưu ý điều kiện pháp lý Điều 57 khi mở rộng thành pháp nhân cung cấp dịch vụ đại diện SHTT. |
| **Bộ luật Dân sự 2015** (Điều 138, 139, 562–569) | Điều chỉnh bản chất pháp lý của **Hợp đồng ủy quyền / Giấy ủy quyền** khi TuneRight thực hiện bước đại diện nộp hồ sơ thay chủ quán trong đúng phạm vi, thời hạn ủy quyền. | Hệ thống phải quản lý vòng đời **Giấy ủy quyền** (phạm vi, ngày hiệu lực, ngày hết hạn, trạng thái xác minh, quyền thu hồi ủy quyền) và chặn thao tác nộp thay khi chưa có ủy quyền hợp lệ. |
| **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** *(ban hành 26/06/2025, hiệu lực **01/01/2026**)* | Website thu thập dữ liệu cá nhân của chủ quán (họ tên, SĐT/Zalo, email, địa chỉ quán, CCCD trên giấy ủy quyền, giấy ĐKKD). Cấm mặc định lấy đồng ý; cấm mua bán dữ liệu (phạt tối đa **10 lần khoản thu vi phạm**); vi phạm chuyển dữ liệu xuyên biên giới phạt tới **5% doanh thu năm trước hoặc 3 tỷ VNĐ**. | Bắt buộc **Consent UI opt-in tường minh** (không tick sẵn) tách theo mục đích; lưu **Consent Registry**; hỗ trợ quyền xem/sửa/rút đồng ý/xóa dữ liệu cá nhân; tách kho **PII Vault** mã hóa. |
| **Nghị định 53/2022/NĐ-CP** (Điều 26 — hướng dẫn Luật An ninh mạng) | Yêu cầu sẵn sàng lưu trữ dữ liệu cá nhân, dữ liệu người dùng VN tạo ra và nhật ký tại Việt Nam **tối thiểu 24 tháng** khi có yêu cầu từ cơ quan chức năng. | Thiết kế kiến trúc **tách tầng lưu trữ PII & Document Vault** để dễ trỏ về Data Center đặt tại Việt Nam khi Go-Live; đảm bảo lưu trữ Audit Log tối thiểu 24 tháng. |
| **Nghị định 52/2013/NĐ-CP**, **Nghị định 85/2021/NĐ-CP** & **Luật Thương mại điện tử 122/2025/QH15** *(hiệu lực **01/07/2026**)* | Website TuneRight cung ứng dịch vụ hỗ trợ của chính mình thuộc diện **Website TMĐT bán hàng / Nền tảng TMĐT kinh doanh trực tiếp** (KHÔNG phải Sàn giao dịch TMĐT). Nếu có chức năng đặt dịch vụ trực tuyến, bắt buộc thực hiện thủ tục **Thông báo** tại `online.gov.vn` (còn nếu chỉ giới thiệu thông tin thuần túy thì chưa bắt buộc thông báo). | Chuẩn bị sẵn đầy đủ các trang bắt buộc theo mẫu `online.gov.vn`: Thông tin chủ sở hữu, Điều kiện giao dịch chung, Chính sách thanh toán, Chính sách hoàn/hủy dịch vụ, Chính sách bảo vệ dữ liệu cá nhân & vị trí gắn Logo Đã Thông Báo BCT ở footer. |
| **Luật Giao dịch điện tử 20/2023/QH15** & **Nghị định 23/2025/NĐ-CP** *(hiệu lực **10/04/2025**)* | Công nhận giá trị pháp lý của thông điệp dữ liệu, hợp đồng điện tử và quy định về dịch vụ tin cậy (Chữ ký số công cộng CA, Dấu thời gian TSA do **NEAC** quản lý). | Thiết kế sẵn **Signature Adapter** cho hợp đồng dịch vụ/ủy quyền điện tử (MVP dùng xác nhận điện tử + bản tải lên có ký tươi/đóng dấu; Production cắm được CA/TSA chuẩn NEAC). |
| **Quy định Kế toán & Thuế đối với Phí dịch vụ** | Doanh thu của TuneRight chỉ gồm **phí dịch vụ hỗ trợ** (300k–500k/năm hoặc 500k–1,5tr/show). Khách hàng thanh toán tiền bản quyền trực tiếp cho tổ chức quản lý quyền/chủ thể quyền (không hạch toán trộn vào doanh thu TuneRight). | Hệ thống quản lý đơn hàng/thanh toán **chỉ thu phí dịch vụ hỗ trợ của TuneRight**; phiếu thu/biên nhận ghi rõ mục đích phí dịch vụ, không thu hộ trái quy định khi chưa có cơ sở ủy quyền/hợp đồng rõ ràng. |

### 5.3. Lưu ý Tuân thủ Pháp lý Việt Nam khi Triển khai trên Cloud / Vercel
Vì hạ tầng **Vercel** đặt máy chủ/edge ở nước ngoài (không có data center vật lý tại Việt Nam), kiến trúc triển khai phải tuân thủ nguyên tắc phân tách rõ theo **Luật 91/2025/QH15** và **Nghị định 53/2022/NĐ-CP**:
1. **Giai đoạn MVP / Staging Demo trên Vercel:** Phù hợp tối ưu về chi phí & tốc độ (dùng dữ liệu mẫu/kiểm thử, **KHÔNG nhập PII thật như ảnh CCCD/Giấy ĐKKD thật của khách hàng** lên môi trường demo công khai); cấu hình `Cache-Control: no-store` cho mọi API trả về dữ liệu hồ sơ/PII để không bao giờ lưu đệm PII trên Edge CDN nước ngoài.
2. **Giai đoạn Vận hành Thực tế (Production) tại Việt Nam:**
   - **Khuyến nghị kiến trúc Hybrid Data Residency:** Giữ tầng giao diện tĩnh/SSR không chứa PII (`apps/web`) trên Vercel (hoặc CDN), trong khi **Cơ sở dữ liệu PII & Consent Vault + Private Document Vault** (chứa CCCD, ĐKKD, Giấy ủy quyền) kết nối qua API bảo mật đặt tại **Cloud/Data Center ở Việt Nam** (ví dụ Viettel IDC, VNPT Cloud, FPT Cloud) để đáp ứng trọn vẹn Nghị định 53/2022/NĐ-CP (lưu trữ tại VN tối thiểu 24 tháng) và tránh rủi ro chuyển dữ liệu xuyên biên giới.
   - Trường hợp có bất kỳ luồng xử lý PII thật nào đi qua hạ tầng đặt ngoài lãnh thổ Việt Nam, pháp nhân vận hành bắt buộc phải **lập và nộp Hồ sơ Đánh giá tác động chuyển dữ liệu cá nhân ra nước ngoài** theo quy định của **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** trước khi vận hành chính thức, đồng thời thông báo rõ trong Chính sách Bảo mật & xin sự đồng ý (opt-in) tường minh của chủ quán.

---

## 6. 6 Rủi ro Bảo mật Đặc thù của TuneRight (Đầu vào Threat Model Pha 2)

| # | Rủi ro bảo mật đặc thù | Kịch bản tấn công / Sự cố thực tế | Biện pháp phòng thủ bắt buộc (Defense-in-Depth) |
| :-: | :--- | :--- | :--- |
| **1** | **Rò rỉ PII chủ quán & Tài liệu pháp lý nhạy cảm** | Lộ tệp ảnh CCCD, Giấy ĐKKD, Sơ đồ mặt bằng, Giấy ủy quyền do lưu trên thư mục public, commit nhầm lên GitHub hoặc bị cache trên CDN nước ngoài → vi phạm nghiêm trọng **Luật 91/2025/QH15** (phạt tới 3 tỷ VNĐ / 5% doanh thu). | Tách riêng **PII & Consent Vault**; lưu toàn bộ tài liệu hồ sơ trong **Private Encrypted Document Vault** (Block Public Access), tải về qua **Signed URL ngắn hạn**, đặt `Cache-Control: no-store` và chặn tuyệt đối tệp nhạy cảm trong `.gitignore` / CI secret scanning. |
| **2** | **Lỗ hổng IDOR / BOLA giữa các hồ sơ quán** | Chủ quán A thay đổi tham số `caseId` / `docId` trên URL hoặc API để xem thông tin mặt bằng, chi phí hoặc tải giấy ủy quyền của Quán B. | Dùng định danh khó đoán (UUIDv4/v7); mọi endpoint API bắt buộc kiểm tra **Ownership + RBAC ở tầng Server** (OWASP ASVS Level 2–3); viết unit/integration test chống IDOR bắt buộc. |
| **3** | **Leo thang đặc quyền & lộ dữ liệu trong đội 9 thành viên** | Nhân sự Kinh doanh/CSKH xem trái phép tệp CCCD/Giấy ủy quyền của bộ phận Pháp lý, hoặc sửa bảng kê tài chính/cấu hình công thức dự toán chi phí. | Áp dụng **RBAC chi tiết theo 6 vai trò nội bộ** (*Admin/Điều phối, Kinh doanh–Tư vấn, Pháp lý–Rủi ro, Tài chính–Kế toán, CSKH, Vận hành*) theo nguyên tắc *Least Privilege* + **MFA bắt buộc** cho Admin, Pháp lý và Tài chính. |
| **4** | **Sửa đổi trái phép / Chối bỏ lịch sử hồ sơ & ủy quyền** | Tranh chấp với khách hàng về việc đã nhận ủy quyền hay chưa, ai đã duyệt hồ sơ, hoặc ai đã đổi trạng thái tiến độ 5 bước / sửa hệ số dự toán. | Triển khai **Immutable Audit Logs (WORM / Append-Only)** ghi nhận đầy đủ `actor_id`, `role`, `action`, `resource_id`, `timestamp`, `IP/User-Agent` cho mọi thao tác xem/tải tài liệu, chuyển trạng thái hồ sơ và cập nhật biểu mức. |
| **5** | **Tấn công Spam, Injection, XSS, CSRF & Upload tệp độc hại trên Form công khai** | Bot spam hàng loạt Form sàng lọc miễn phí / Công cụ tra cứu chi phí gây tràn DB; kẻ tấn công tải lên tệp `.html`/`.svg`/`.exe` giả mạo ảnh Giấy ĐKKD/Giấy ủy quyền để thực thi Stored XSS hoặc chiếm quyền máy chủ. | Rate Limiting theo IP/phiên (Vercel Firewall/Middleware), bảo vệ chống bot (Turnstile/Honeypot); validate đầu vào theo **Allow-List**; kiểm tra **MIME type + Magic Bytes + giới hạn dung lượng**, đổi tên tệp sang UUID, đặt `Content-Disposition: attachment` & `X-Content-Type-Options: nosniff`, bật `CSP` nghiêm ngặt trong `vercel.json`. |
| **6** | **Gian lận thanh toán phí dịch vụ & Rủi ro hiển thị sai phạm vi pháp lý** | Giả mạo webhook xác nhận đã thanh toán phí dịch vụ 300k–1,5tr VNĐ; hoặc người biên tập vô tình sửa nội dung làm trộn lẫn tiền bản quyền với phí dịch vụ, gây rủi ro pháp lý cho dự án. | Xác thực chữ ký HMAC + kiểm tra idempotency ở mọi webhook thanh toán (cả ở Adapter mô phỏng); tách riêng thực thể `ServiceFeeInvoice` khỏi `ReferenceRoyaltyEstimate`; **khóa cứng các khối tuyên bố miễn trừ pháp lý (Compliance Disclaimers)** ở tầng hệ thống. |

---

## 7. Bản đồ Tùy biến Đội Agent, Kỹ năng (Skills) & Trọng tâm Kiểm thử (Pha 5)

### 7.1. Bản đồ Phân công & Nạp Kỹ năng (Pha 1 → Pha 6 — Chuẩn hóa cho `tuneright/`, GitHub & Vercel)

| Pha | Agent Chuyên trách | Phạm vi Tùy biến Riêng cho TuneRight (Trong `tuneright/`) | Skills Sẵn có trên Máy Bắt buộc Nạp |
| :-: | :--- | :--- | :--- |
| **Pha 1 & 6** | `web-legal-prd` | **Pha 1 (`tuneright/docs/prd/`, `docs/legal/`):** Chốt PRD MVP gọn nhẹ (khớp vốn 18tr & đội 9 người), Ma trận phân loại dữ liệu (PII chủ quán, ĐKKD, Giấy ủy quyền), khung pháp lý 7 văn bản VN & nội dung tuyên bố miễn trừ bắt buộc.<br>**Pha 6:** Hoàn thiện bộ hồ sơ **Thông báo Website TMĐT bán hàng** trên `online.gov.vn`, bộ chính sách công khai, đánh giá chuyển dữ liệu xuyên biên giới khi deploy Cloud/Vercel & mẫu văn bản ủy quyền chuẩn bị Go-Live. | • `.agents/skills/web-legal-prd/SKILL.md`<br>• Công cụ `search_web` kiểm chứng văn bản luật VN 2025–2026 |
| **Pha 2** | `web-security-architect` | Thiết kế kiến trúc 4 tầng gọn nhẹ (**KISS** cho MVP, tương thích **Vercel GitHub Integration** + lộ trình Data Residency tại VN theo NĐ 53/2022 & Luật 91/2025): tách **Core Ops DB**, **PII & Consent Vault**, **Private Encrypted Document Vault** và **WORM Audit Logs**; thiết kế cấu trúc Git repo độc lập `tuneright/` (`.gitignore`, `.env.example`, GitHub Actions CI, `vercel.json` Security Headers); ERD cho 5 bước hồ sơ + 6 vai trò nội bộ + Giấy ủy quyền + Biểu mức tham khảo động; API Contract & Threat Model (OWASP ASVS Level 2–3). | • `.agents/skills/web-security-architect/SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\create-a-backend\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\vercel-firewall\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\vercel-storage\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\deployments-cicd\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\env-vars\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\vercel-services\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\skills\ai-ecom-skills\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\skills\tagluxe-systems-thinking\SKILL.md` *(khuyên dùng)* |
| **Pha 3** | `web-uiux-designer` | Thiết kế Sitemap, User Flow (Chủ quán + Quản trị nội bộ 9 thành viên), Design System bám sát **Logo gốc + bảng màu Navy / Gradient Cyan–Blue–Purple / Nền sáng dễ đọc**, và xuất bộ **Mockup Desktop & Mobile** tại `tuneright/docs/design/` đặt nổi bật: *Công cụ tra cứu chi phí tham khảo tách 2 khoản*, *Form sàng lọc miễn phí + CTA Zalo*, *Bảng phân định vai trò TuneRight vs Cơ quan có thẩm quyền*, *Cổng theo dõi tiến độ 5 bước*, *Consent UI opt-in*. | • `.agents/skills/web-uiux-designer/SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\skills\impeccable\SKILL.md`<br>• *(Tùy chọn)* `C:\Users\dinhq\.gemini\config\plugins\figma\skills\figma-generate-design\SKILL.md` nếu người dùng muốn xuất Figma |
| **Pha 4a** | `web-frontend-builder` | Lập trình Frontend Tiếng Việt trong `tuneright/apps/web/` khớp 100% Mockup Gate 3 & tương thích deploy Vercel: Trang chủ + Công cụ tra cứu chi phí tham khảo tương tác, Form sàng lọc miễn phí + chuyển nhanh Zalo, Trung tâm kiến thức/FAQ/Pháp lý, Cổng khách hàng theo dõi tiến độ 5 bước & upload hồ sơ, Cổng quản trị nội bộ theo RBAC. Cấu hình `vercel.json` kèm Security Headers (`CSP`, `nosniff`, `Referrer-Policy`, `HSTS`), không lưu token nhạy cảm vào `localStorage`. | • `.agents/skills/web-frontend-builder/SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\bootstrap\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\deployments-cicd\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\env-vars\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\react-best-practices\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\client-side-security\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\modern-web-guidance-plugin\skills\modern-web-guidance\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\skills\impeccable\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\context7\skills\context7-mcp\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\chrome-devtools-plugin\skills\{a11y-debugging,debug-optimize-lcp}\SKILL.md` |
| **Pha 4b** | `web-backend-core` | Lập trình `tuneright/apps/api/` & `tuneright/packages/database/`: Auth/Session + MFA cho vai trò nội bộ nhạy cảm, RBAC 6 vai trò (đội 9 người) + Ownership guard chống IDOR cho chủ quán, PII & Consent Vault (Luật 91/2025, `Cache-Control: no-store`), quản lý vòng đời hồ sơ 5 bước & giấy ủy quyền, Adapter mô phỏng thanh toán phí dịch vụ (VNPay/VietQR) + Zalo OA Notification Adapter + WORM Audit Logs + cấu hình GitHub Actions CI & `.env.example`. | • `.agents/skills/web-backend-core/SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\auth\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\create-a-backend\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\routing-middleware\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\env-vars\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\vercel-services\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\deployments-cicd\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\skills\ai-ecom-skills\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\context7\skills\context7-mcp\SKILL.md` |
| **Pha 4c** | `web-domain-service` | Triển khai **TuneRight Licensing Triage, Cost Estimator & Secure Case Document Vault Engine** trong `tuneright/services/`: *(1) Rule Engine sàng lọc nhu cầu âm nhạc F&B/Acoustic* sinh tự động Bản tóm tắt nhu cầu + Checklist hồ sơ & gợi ý đầu mối có thẩm quyền (VCPMC / RIAV / chủ thể quyền); *(2) Reference Cost Estimator Engine* tính dự toán tham khảo động theo Phụ lục II NĐ 17/2023 (tách bạch 2 khoản phí + gắn disclaimer bắt buộc); *(3) Secure Case Document Vault* kiểm tra magic bytes/MIME, mã hóa lưu trữ tài liệu ĐKKD/Giấy ủy quyền & phát hành Signed URL ngắn hạn + đẩy sự kiện audit về `apps/api/`. | • `.agents/skills/web-domain-service/SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\vercel-storage\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\create-a-backend\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\vercel-plugin\skills\vercel-services\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\context7\skills\context7-mcp\SKILL.md` |
| **Pha 5** | **`qa-agent-team`** *(có sẵn)* | Kiểm thử chất lượng mã nguồn, bảo mật phòng thủ (Read-Only) trên `d:\Antigravity\Âm nhạc\tuneright` qua `d:\Antigravity\Agent\qa_team_workflow.py` (xuất báo cáo tại `tuneright/qa_reports/`) + kiểm tra trình duyệt thực tế cho mọi luồng nghiệp vụ, cấu hình GitHub/Vercel security headers & tuyên bố pháp lý. | • `C:\Users\dinhq\.gemini\config\skills\qa-agent-team\SKILL.md`<br>• `C:\Users\dinhq\.gemini\config\plugins\chrome-devtools-plugin\skills\chrome-devtools\SKILL.md` |

### 7.2. Đánh giá Khoảng trống Kỹ năng (Skill Gaps)
- Toàn bộ bộ Skills sẵn có trên máy (`vercel-plugin` gồm `bootstrap`, `deployments-cicd`, `env-vars`, `vercel-services`, `vercel-firewall`, `vercel-storage`, `auth`, `create-a-backend`, `react-best-practices`, `client-side-security`; cùng `impeccable`, `modern-web-guidance`, `context7-mcp`, `chrome-devtools-plugin`, `ai-ecom-skills`, `tagluxe-systems-thinking`, `qa-agent-team`) **đã đáp ứng đầy đủ** cho bản Full-stack MVP của TuneRight kèm quy trình đóng gói GitHub + Deploy Vercel.
- Không cần cài thêm Plugin ngoài ở giai đoạn MVP để giữ hệ thống gọn nhẹ; toàn bộ tri thức nghiệp vụ bản quyền F&B/Acoustic & pháp lý VN 2025–2026 đã được đóng gói trực tiếp trong hồ sơ `PRODUCT_DOMAIN_BRIEF.md` này để mọi Agent nạp ngay từ đầu mỗi pha.

### 7.3. Chuỗi tham số `focus` Đề xuất cho Bộ Kiểm thử `qa-agent-team` (Pha 5)

```text
TuneRight Vietnam F&B & Acoustic music copyright facilitation website (isolated in tuneright/): strict IDOR/ownership isolation between cafe client cases and uploaded documents, 6-role internal RBAC & MFA guards for the 9-member ops team, public intake form & file upload validation (allow-list, MIME/magic-bytes, rate-limit, CSRF/XSS), encrypted private document vault & short-lived signed URLs for business licenses and power-of-attorney files, Licensing Triage & Decree 17/2023 reference cost estimator accuracy with strict separation of TuneRight service fees vs reference royalty estimates and mandatory legal disclaimers, VN PDPL 91/2025 explicit opt-in consent & PII vault/deletion flows (including no-store cache headers for Vercel/cloud deployment), service-fee payment adapter webhook signature checks, WORM audit logs for case/authorization changes, and GitHub/Vercel deployment hygiene (.gitignore, no committed secrets, vercel.json security headers, CI pipeline)
```

---

## 8. Danh mục Nguồn Dữ liệu & Kiểm chứng Chính thức

### 8.1. Tài liệu Nội bộ Gốc do Chủ Dự án Cung cấp
1. **Hồ sơ Định vị & Nhận diện Thương hiệu TuneRight (PDF 1 — 19 trang, 11/2026):** Thương hiệu, Slogan, Big Idea, Bảng màu, Số liệu khảo sát nội bộ (`n=22` khách đến quán; `n=30` chủ quán/BTC), Storyboard tính năng Website (Trang 19).
2. **Mô hình Kinh doanh Canvas (BMC) & Kế hoạch Triển khai 14 ngày / 6 tháng (PDF 2 — 11 trang):** Mô hình Hybrid, Giới hạn pháp lý & Nguyên tắc truyền thông, Quy trình 5 bước, Khung phí thử nghiệm, Ngân sách 18 triệu VNĐ & cơ cấu 9 thành viên.
3. **Tệp Logo gốc TuneRight:** `C:/Users/dinhq/.gemini/antigravity/brain/4c1d15f7-517d-431c-94dd-3bfa8426a371/.user_uploaded/media_1796193116005_4dc6af24.jpg`.

### 8.2. Nguồn Pháp lý & Chuyên ngành Việt Nam đã Kiểm chứng Thực tế (qua `search_web`)
1. **Luật Sở hữu trí tuệ số 07/2022/QH15** (Điều 33, Điều 56 về Tổ chức đại diện tập thể quyền, Điều 57 về Tổ chức tư vấn dịch vụ quyền tác giả, quyền liên quan) & **Nghị định 17/2023/NĐ-CP** (Điều 34 và Phụ lục II biểu mức tiền bản quyền đối với quán cà phê – giải khát, nhà hàng): `thuvienphapluat.vn`, `wikisource.org`, `vcpmc.org`, `copyrights.vn`, `dangkykinhdoanh.gov.vn`.
2. **Thực tiễn sử dụng âm nhạc (Spotify/YouTube cá nhân vs khai thác thương mại, nhạc nền vs Live Acoustic, VCPMC & RIAV tại Việt Nam):** `vcpmc.org`, `tuoitre.vn`, `nhandan.vn`, `thanhnien.vn`, `vnexpress.net`, `cafef.vn`, `sggp.org.vn`.
3. **Bộ luật Dân sự 2015** (Điều 138, 139 về Đại diện theo ủy quyền; Điều 562–569 về Hợp đồng ủy quyền): `thuvienphapluat.vn`, `luatvietnam.vn`.
4. **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15** (ban hành 26/06/2025, hiệu lực 01/01/2026): `danchuphapluat.vn`, `phapluat.gov.vn`, `luatvietnam.vn`, `dentonsluatviet.com`.
5. **Nghị định 53/2022/NĐ-CP** (Điều 26 về lưu trữ dữ liệu tại Việt Nam tối thiểu 24 tháng): `vcci.com.vn`, `antoanthongtin.vn`.
6. **Nghị định 52/2013/NĐ-CP, Nghị định 85/2021/NĐ-CP & Luật Thương mại điện tử số 122/2025/QH15** (hiệu lực 01/07/2026 — phân biệt thủ tục Thông báo website TMĐT bán hàng / nền tảng TMĐT kinh doanh trực tiếp tại `online.gov.vn` với Đăng ký sàn giao dịch TMĐT): `online.gov.vn`, `moit.gov.vn`, `nghean.gov.vn`, `thuvienphapluat.vn`.
7. **Luật Giao dịch điện tử số 20/2023/QH15 & Nghị định 23/2025/NĐ-CP** (hiệu lực 10/04/2025 — chữ ký số CA, dấu thời gian TSA & quản lý của NEAC): `chinhphu.vn`, `neac.gov.vn`, `thuvienphapluat.vn`.
