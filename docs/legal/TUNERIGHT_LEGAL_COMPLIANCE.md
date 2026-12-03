# KHUNG TUÂN THỦ PHÁP LÝ, BỘ CHÍNH SÁCH CÔNG KHAI & CHECKLIST TIỀN GO-LIVE (`online.gov.vn`) — WEBSITE TUNERIGHT

**Dự án:** TuneRight — Nền tảng Trung gian Hỗ trợ Quy trình Bản quyền Âm nhạc cho F&B & Không gian Acoustic tại Việt Nam  
**Thư mục cô lập dự án:** `d:\Antigravity\Âm nhạc\tuneright\`  
**Mã tài liệu:** `TR-P1-LEGAL-v1.0`  
**Ngày ban hành:** 02/12/2026  
**Đơn vị soạn thảo:** Agent Pha 1 & Pha 6 (`web-legal-prd`) — dưới sự điều phối của `web-orchestrator`  
**Tài liệu đầu vào:** `tuneright/docs/discovery/PRODUCT_DOMAIN_BRIEF.md` (`TR-P0-DOMAIN-BRIEF-v1.1`) & `tuneright/docs/prd/TUNERIGHT_PRD.md` (`TR-P1-PRD-v1.0`)  
**Trạng thái dữ liệu pháp nhân:** Môi trường MVP/Staging sử dụng thẻ giữ chỗ đánh dấu tường minh `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...]` (tuyệt đối không dùng dữ liệu giả); hoàn thiện dữ liệu pháp nhân thật tại Pha 6 trước khi thực hiện thủ tục Thông báo `online.gov.vn`.

> **Lưu ý phạm vi tài liệu:** Tài liệu này xây dựng khung tuân thủ pháp lý và mẫu nội dung công khai cho hệ thống Website TuneRight dựa trên các văn bản quy phạm pháp luật Việt Nam hiện hành (đã kiểm chứng thực tế đến tháng 12/2026). Trước khi mở vận hành thương mại chính thức (Production Go-Live) và nộp hồ sơ tại cơ quan nhà nước, pháp nhân vận hành TuneRight nên để luật sư hành nghề rà soát lần cuối trên thông tin pháp nhân thực tế.

---

## 1. Ma trận Văn bản Pháp luật Việt Nam Hiện hành Áp dụng Trực tiếp (Cập nhật 2025–2026)

| STT | Văn bản Pháp luật & Hiệu lực | Điều khoản Trọng tâm Áp dụng cho TuneRight | Yêu cầu Thực thi Bắt buộc trên Website & Vận hành |
| :-: | :--- | :--- | :--- |
| 1 | **Luật Sở hữu trí tuệ số 07/2022/QH15** & **Nghị định 17/2023/NĐ-CP** *(hiệu lực từ 26/04/2023)* | • **Điều 33 Luật SHTT & Điều 34 NĐ 17/2023:** Sử dụng bản ghi âm, ghi hình đã công bố để kinh doanh thương mại không phải xin phép trước từng tác giả nhưng bắt buộc trả tiền bản quyền cho chủ sở hữu quyền tác giả & quyền liên quan.<br>• **Phụ lục II NĐ 17/2023:** Biểu mức tham khảo tiền bản quyền theo hệ số diện tích lũy tiến, trần `8 × Mức lương cơ sở / năm` và hệ số khu vực.<br>• **Điều 56 & Điều 57 Luật SHTT:** Phân tách **Tổ chức đại diện tập thể quyền** (phi lợi nhuận như VCPMC/RIAV) và **Tổ chức tư vấn, dịch vụ quyền tác giả, quyền liên quan** (có điều kiện pháp nhân & nhân sự chuyên môn). | • Công khai minh bạch TuneRight chỉ là trung gian hỗ trợ quy trình — **KHÔNG** phải tổ chức đại diện tập thể quyền, **KHÔNG** tự bán quyền/cấp phép.<br>• Công cụ dự toán chỉ mang tính tham khảo, gắn Disclaimer bắt buộc.<br>• **Lưu ý mở rộng (Điều 57 Luật SHTT):** Giai đoạn thử nghiệm chỉ cung cấp dịch vụ trung gian thông tin, sàng lọc nhu cầu, lập checklist và hỗ trợ thủ tục hành chính; khi mở rộng sang dịch vụ tư vấn/đại diện SHTT chuyên sâu có thu phí, pháp nhân cần đáp ứng đầy đủ điều kiện doanh nghiệp & nhân sự chuyên môn theo Điều 57. |
| 2 | **Nghị định 161/2026/NĐ-CP** *(ban hành 15/05/2026, hiệu lực **01/07/2026**)* | • Điều chỉnh **Mức lương cơ sở lên `2.530.000 VNĐ/tháng`** (thay thế mức `2.340.000 VNĐ/tháng` của Nghị định 73/2024/NĐ-CP áp dụng đến hết 30/06/2026). | • Tham số lương cơ sở trong Công cụ Dự toán Chi phí Tham khảo phải là cấu hình động có phiên bản & ngày hiệu lực, khởi tạo mặc định **`2.530.000 VNĐ/tháng`**. |
| 3 | **Bộ luật Dân sự 2015** *(Luật số 91/2015/QH13)* | • **Điều 138, 139:** Đại diện theo ủy quyền & hậu quả pháp lý làm phát sinh quyền, nghĩa vụ trực tiếp cho người được đại diện trong đúng phạm vi ủy quyền.<br>• **Điều 562–569:** Hợp đồng ủy quyền; **Điều 563** (thời hạn mặc định 01 năm nếu không thỏa thuận); **Điều 565** (nghĩa vụ bảo quản tài liệu, giữ bí mật thông tin); **Điều 569** (quyền đơn phương chấm dứt ủy quyền). | • Chỉ đại diện nộp hồ sơ thay chủ quán khi có **Giấy ủy quyền / Hợp đồng ủy quyền hợp lệ** đã được `LEGAL_RISK` phê duyệt.<br>• Ghi rõ phạm vi, thời hạn cụ thể, quyền thu hồi ủy quyền và **khóa cứng kỹ thuật** không cho nộp thay khi chưa có ủy quyền hợp lệ/hết hạn. |
| 4 | **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15** *(ban hành 26/06/2025, hiệu lực **01/01/2026**)* | • **Nguyên tắc đồng ý:** Sự đồng ý phải rõ ràng, cụ thể, tự nguyện, có thể in/sao chụp; **im lặng hoặc không phản hồi KHÔNG được coi là đồng ý**.<br>• **Điều 4:** 6 nhóm quyền cốt lõi của chủ thể dữ liệu (được biết; đồng ý/rút lại đồng ý; truy cập/chỉnh sửa; xóa/hạn chế/phản đối; khiếu nại/bồi thường; yêu cầu bảo vệ).<br>• **Điều 23:** Thông báo hành vi vi phạm dữ liệu cá nhân chậm nhất **72 giờ** gửi Cục An ninh mạng và phòng, chống tội phạm sử dụng công nghệ cao — Bộ Công an (**Cục A05**).<br>• **Chuyển dữ liệu ra nước ngoài:** Bắt buộc lập và gửi **Hồ sơ Đánh giá tác động chuyển dữ liệu ra nước ngoài** cho Cục A05 (trong vòng 60 ngày) nếu có chuyển PII ra khỏi lãnh thổ Việt Nam.<br>• **Chế tài:** Cấm mua bán dữ liệu (phạt tối đa **10 lần khoản thu vi phạm**); vi phạm chuyển dữ liệu xuyên biên giới phạt tới **5% doanh thu năm trước hoặc 3 tỷ VNĐ**. | • Triển khai **Consent UI opt-in** (không tick sẵn), tách mục đích tư vấn và tiếp thị; lưu **Consent Registry**.<br>• Xây dựng **Privacy Center (DSAR)** trong Cổng Khách hàng thực thi đủ 6 nhóm quyền.<br>• Tách **PII & Consent Vault** và **Private Encrypted Document Vault**, bật `Cache-Control: no-store`.<br>• Tuân thủ quy chế Staging (cấm PII thật) và Hybrid Data Residency / Hồ sơ đánh giá tác động tại Production. |
| 5 | **Nghị định 53/2022/NĐ-CP** *(Điều 26 — Hướng dẫn Luật An ninh mạng)* | • Quy định về lưu trữ dữ liệu cá nhân, dữ liệu do người sử dụng tại Việt Nam tạo ra và dữ liệu mối quan hệ tại Việt Nam **tối thiểu 24 tháng** khi có yêu cầu cơ quan chức năng. | • Lưu giữ `WORM Audit Logs` tối thiểu **24 tháng**; kiến trúc sẵn sàng đặt PII Vault & Document Vault tại Data Center Việt Nam ở giai đoạn Production. |
| 6 | **Nghị định 52/2013/NĐ-CP**, **Nghị định 85/2021/NĐ-CP** *(Điều 28–34)* & **Luật Thương mại điện tử 122/2025/QH15** *(ban hành 10/12/2025, hiệu lực **01/07/2026**)* | • TuneRight cung ứng dịch vụ hỗ trợ của chính mình trên website thuộc nhóm **Website TMĐT bán hàng / Nền tảng TMĐT kinh doanh trực tiếp** (KHÔNG phải Sàn giao dịch TMĐT).<br>• **Điều 28–34 NĐ 52/2013 & 85/2021:** Bắt buộc công khai đường dẫn trên trang chủ về Chủ sở hữu, Dịch vụ, Giá cả, Điều kiện giao dịch chung, Thanh toán, Hoàn/hủy, Bảo mật DLCN (có khả năng in ấn, lưu trữ) trước thời điểm khách hàng đặt dịch vụ.<br>• Bắt buộc thực hiện thủ tục **Thông báo** tại `online.gov.vn` trước khi vận hành đặt dịch vụ trực tuyến thương mại. | • Xuất bản đầy đủ **5 Trang Pháp lý bắt buộc** gắn cố định ở Footer mọi trang.<br>• Gắn sẵn vị trí biểu trưng `Đã Thông Báo Bộ Công Thương` ở Footer.<br>• Hoàn tất Checklist 15 mục tại Mục 6 ở Pha 6 trước Go-Live. |
| 7 | **Luật Giao dịch điện tử 20/2023/QH15**, **Nghị định 23/2025/NĐ-CP** *(hiệu lực **10/04/2025**)* & **Quy định Kế toán–Thuế** | • Công nhận giá trị pháp lý của thông điệp dữ liệu, hợp đồng điện tử, chữ ký số công cộng CA & dấu thời gian TSA (quản lý bởi **NEAC**).<br>• Tách bạch doanh thu phí dịch vụ hỗ trợ (300k–500k/năm; 500k–1,5tr/show) khỏi tiền bản quyền âm nhạc; chứng từ kế toán lưu 05–10 năm theo Luật Kế toán. | • MVP dùng xác nhận điện tử + tải bản ký tươi scan/PDF Giấy ủy quyền; thiết kế sẵn **Signature Adapter** lên CA/TSA ở Pha 2.<br>• Chỉ lập phiếu thu **phí dịch vụ hỗ trợ TuneRight**; tuyệt đối không trộn tiền bản quyền vào doanh thu TuneRight. |

---

## 2. Chín Quy tắc Cứng về Nội dung, Ma trận Disclaimer & Bộ Lọc Ngôn từ

### 2.1. Chín Quy tắc Cứng Bất di Bất dịch (Hard Compliance Rules)
Mọi màn hình, biểu mẫu, email thông báo, tin nhắn Zalo mẫu và bài viết trên website TuneRight **BẮT BUỘC** tuân thủ tuyệt đối 9 nguyên tắc sau:
1. **Minh bạch vai trò trung gian:** Luôn nêu rõ TuneRight là đơn vị trung gian hỗ trợ quy trình — **KHÔNG** phải chủ sở hữu quyền, **KHÔNG** phải tổ chức đại diện tập thể quyền (VCPMC/RIAV).
2. **Không vượt giới hạn phạm vi dịch vụ:** TuneRight **KHÔNG** tự bán quyền sử dụng âm nhạc, **KHÔNG** tự cấp giấy phép, **KHÔNG** tự quyết định mức tiền bản quyền và **KHÔNG** cam kết loại bỏ tuyệt đối mọi rủi ro pháp lý hay đảm bảo chắc chắn được cấp phép.
3. **Điều kiện đại diện nộp hồ sơ:** Chỉ đại diện nộp hồ sơ/thủ tục thay khách hàng khi có **hợp đồng dịch vụ hoặc văn bản ủy quyền hợp lệ và đúng phạm vi** theo BLDS 2015.
4. **Tách bạch dòng tiền tuyệt đối:** Tiền bản quyền âm nhạc trả cho đơn vị có thẩm quyền **KHÔNG** phải doanh thu của TuneRight và luôn hiển thị tách rời hoàn toàn khỏi phí dịch vụ hỗ trợ của TuneRight.
5. **Không hù dọa pháp lý:** Trình bày quy định trung tính, bình tĩnh, hướng đến giải pháp; cấm đe dọa phạt hành chính, đóng cửa quán hay ép mua dịch vụ.
6. **Không kết luận pháp lý tuyệt đối:** Các bài viết/checklist trên website chỉ mang tính thông tin hỗ trợ quy trình, không thay thế ý kiến tư vấn pháp lý chính thức của luật sư hay quyết định của cơ quan/tổ chức có thẩm quyền.
7. **Không tự khẳng định biểu mức cố định chưa xác minh:** Mọi con số tiền bản quyền trên website phải gắn rõ nhãn **"dự kiến tham khảo"**.
8. **Không lời chứng thực giả (No Fake Testimonials):** Tuyệt đối không tạo đánh giá/feedback giả mạo của chủ quán; mọi kịch bản ví dụ bắt buộc gắn nhãn **"Tình huống minh họa"**.
9. **Ghi nguồn minh bạch khi trích dẫn khảo sát nội bộ:** Mọi số liệu khảo sát 11/2026 hiển thị công khai bắt buộc ghi rõ: *"Nguồn: Khảo sát nội bộ của TuneRight thực hiện tháng 11/2026 (n=22 khách đến quán; n=30 chủ quán/ban tổ chức), không đại diện cho toàn thị trường."*

### 2.2. Ma trận Nội dung Disclaimer Khóa cứng theo Từng Màn hình (Dùng trực tiếp cho Pha 3 & Pha 4a)

*(Các đoạn văn bản dưới đây được khóa ở tầng hệ thống — không cho phép tắt ẩn trên giao diện người dùng).*

| Vị trí Màn hình | Mã khối | Nội dung Copywriting Khóa cứng Bắt buộc |
| :--- | :---: | :--- |
| **Footer toàn website** | `DISC_FOOTER` | *"TuneRight là nền tảng trung gian hỗ trợ quy trình bản quyền âm nhạc cho cơ sở F&B và không gian Acoustic. TuneRight không phải chủ sở hữu quyền, không phải tổ chức đại diện tập thể quyền, không tự bán quyền hay tự cấp giấy phép sử dụng âm nhạc. Mọi thông tin trên website mang tính hỗ trợ quy trình, không thay thế tư vấn pháp lý chính thức."* |
| **Kết quả Công cụ Dự toán Chi phí (M2)** | `DISC_ESTIMATOR` | *"Lưu ý quan trọng: Kết quả tiền bản quyền hiển thị ở trên chỉ là **mức dự kiến tham khảo** được tính theo khung Phụ lục II Nghị định 17/2023/NĐ-CP và mức lương cơ sở hiện hành. Mức tiền bản quyền chính thức, phạm vi quyền áp dụng (quyền tác giả, quyền liên quan) và điều kiện cấp phép phải do chủ thể quyền hoặc tổ chức đại diện tập thể quyền có thẩm quyền (như VCPMC, RIAV...) xác nhận trực tiếp theo hồ sơ thực tế của cơ sở. Khoản tiền bản quyền này hoàn toàn tách biệt với phí dịch vụ hỗ trợ quy trình của TuneRight."* |
| **Kết quả Biểu mẫu Sàng lọc (M3)** | `DISC_TRIAGE` | *"Bản tóm tắt nhu cầu và danh mục tài liệu trên đây được tạo tự động dựa trên thông tin sơ bộ Quý khách cung cấp nhằm mục đích định hướng quy trình chuẩn bị hồ sơ, không phải là kết luận pháp lý chính thức hay văn bản xác nhận cấp phép."* |
| **Màn hình Phiếu Phí Dịch vụ (M4)** | `DISC_INVOICE` | *"Khoản thanh toán này **CHỈ là phí dịch vụ hỗ trợ quy trình của TuneRight**, **KHÔNG bao gồm tiền bản quyền âm nhạc**. Tiền bản quyền âm nhạc (nếu phát sinh theo xác nhận của đơn vị có thẩm quyền) sẽ do Quý khách thanh toán trực tiếp cho chủ thể quyền hoặc tổ chức đại diện tập thể quyền."* |
| **Màn hình Tải lên Giấy Ủy quyền (M4)** | `DISC_POA` | *"TuneRight chỉ thực hiện nộp hồ sơ thay Quý khách trong đúng phạm vi, thời hạn ghi tại Giấy ủy quyền hợp lệ sau khi bộ phận Pháp lý của TuneRight xác minh. Quý khách có quyền đơn phương thu hồi ủy quyền theo quy định Bộ luật Dân sự 2015."* |
| **Chân bài viết Kiến thức & FAQ (M5)** | `DISC_ARTICLE` | *"Bài viết chỉ cung cấp thông tin tổng quan hỗ trợ quy trình tuân thủ bản quyền âm nhạc tại thời điểm biên soạn, không thay thế ý kiến tư vấn pháp lý chính thức của luật sư hay quyết định của cơ quan nhà nước/tổ chức quản lý quyền có thẩm quyền."* |
| **Banner Môi trường Staging/Demo** *(chỉ hiển thị khi `NEXT_PUBLIC_APP_ENV !== 'production'`)* | `DISC_STAGING` | *"Đang vận hành ở môi trường Thử nghiệm (Staging Demo). Vui lòng **KHÔNG tải lên ảnh CCCD thật, Giấy ĐKKD thật hoặc dữ liệu cá nhân thật**. Mọi thanh toán trên môi trường này đều là giao dịch mô phỏng."* |

### 2.3. Bộ Lọc Ngôn từ cho UI/UX & Copywriting (Pha 3 & Pha 4a)

| Nhóm nội dung | Ngôn từ ĐƯỢC KHUYẾN KHÍCH SỬ DỤNG | Ngôn từ CẤM TUYỆT ĐỐI |
| :--- | :--- | :--- |
| **Vai trò dịch vụ** | *"Hỗ trợ quy trình"*, *"Trung gian kết nối đúng đầu mối"*, *"Sàng lọc nhu cầu & chuẩn hóa hồ sơ"*, *"Đồng hành theo dõi tiến độ"* | *"Bán bản quyền âm nhạc"*, *"Cấp giấy phép phát nhạc"*, *"Đại diện chính thức của VCPMC/RIAV"*, *"Cổng cấp phép độc quyền"* |
| **Cam kết kết quả** | *"Hỗ trợ rút ngắn thời gian chuẩn bị"*, *"Minh bạch quy trình 5 bước"*, *"Giảm rủi ro thiếu sót thủ tục hồ sơ"* | *"Bao đậu 100%"*, *"Đảm bảo cấp phép chắc chắn"*, *"Miễn nhiễm mọi rủi ro pháp lý"*, *"Bảo kê bản quyền"* |
| **Chi phí** | *"Dự kiến tham khảo tiền bản quyền"*, *"Phí dịch vụ hỗ trợ quy trình TuneRight (tách biệt tiền bản quyền)"* | *"Giá trọn gói bản quyền 300k/năm"*, *"Mua bản quyền nhạc nền chỉ từ 300.000đ"*, *"Biểu phí cố định chính thức"* |
| **Giọng điệu pháp lý** | *"Chủ quán cần lưu ý tách biệt gói cá nhân và sử dụng thương mại"*, *"Hiểu đúng để vận hành quán an tâm và bền vững"* | *"Quán sẽ bị phạt hàng chục triệu nếu không mua ngay"*, *"Vi phạm nghiêm trọng, nguy cơ bị đóng cửa quán"* |
| **Ví dụ & Số liệu** | *"Tình huống minh họa"*, *"Theo khảo sát nội bộ TuneRight 11/2026 (n=22; n=30), không đại diện toàn thị trường"* | *"Khách hàng thực tế đánh giá 5 sao"* (khi chưa có thật), *"90% thị trường Việt Nam..."* |

---

## 3. Bộ Nội dung Mẫu 5 Trang Pháp lý Bắt buộc Công khai trên Footer

*(Đáp ứng Điều 28–34 Nghị định 52/2013/NĐ-CP sửa đổi bởi Nghị định 85/2021/NĐ-CP, Luật TMĐT 122/2025/QH15 và Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15. Mọi trang đều hiển thị Phiên bản `v1.0` và có nút In ấn/Lưu trữ PDF).*

---

### Trang 1 (`/phap-ly/gioi-han-vai-tro`): Tuyên bố Minh bạch Vai trò Trung gian & Phân định Trách nhiệm

1. **Bản chất hoạt động của TuneRight:**
   TuneRight là nền tảng dịch vụ trung gian hỗ trợ quy trình bản quyền âm nhạc cho cơ sở kinh doanh dịch vụ ăn uống (cà phê, trà sữa, pub/lounge, nhà hàng) và không gian biểu diễn Acoustic nhỏ đến vừa tại Việt Nam. TuneRight hỗ trợ chủ cơ sở hiểu rõ nhu cầu sử dụng nhạc, chuẩn bị danh mục tài liệu, dự toán chi phí mang tính tham khảo và kết nối đúng chủ thể quyền hoặc tổ chức đại diện tập thể quyền có thẩm quyền.
2. **Những việc TuneRight KHÔNG thực hiện:**
   - KHÔNG phải là chủ sở hữu quyền tác giả, quyền liên quan đối với bất kỳ tác phẩm âm nhạc hay bản ghi âm nào.
   - KHÔNG phải là tổ chức đại diện tập thể quyền tác giả, quyền liên quan (như VCPMC, RIAV...).
   - KHÔNG tự bán quyền sử dụng âm nhạc, KHÔNG tự cấp giấy phép sử dụng âm nhạc và KHÔNG ấn định mức tiền bản quyền chính thức.
   - KHÔNG thu hộ tiền bản quyền âm nhạc vào tài khoản doanh thu của TuneRight (khách hàng thanh toán tiền bản quyền trực tiếp cho chủ thể quyền hoặc tổ chức quản lý quyền theo thỏa thuận/thông báo chính thức của đơn vị đó).
   - KHÔNG cam kết đảm bảo chắc chắn kết quả cấp phép hay thay thế ý kiến tư vấn pháp lý chính thức của luật sư/cơ quan nhà nước.
3. **Bảng Phân định Trách nhiệm Minh bạch:**

| Hạng mục công việc | TuneRight thực hiện | Chủ thể quyền / Tổ chức có thẩm quyền (VCPMC, RIAV...) | Chủ quán / Ban tổ chức Acoustic |
| :--- | :--- | :--- | :--- |
| Sàng lọc nhu cầu & lập checklist hồ sơ ban đầu | **Thực hiện (Miễn phí)** | Không trực tiếp tham gia | Cung cấp thông tin trung thực về cơ sở & cách dùng nhạc |
| Tính mức tiền bản quyền chính thức & ra thông báo phí | Chỉ cung cấp **công cụ dự toán tham khảo** | **Quyết định & xác nhận chính thức** | Kiểm tra, xác nhận phạm vi sử dụng với đơn vị có thẩm quyền |
| Ký kết thỏa thuận / Cấp giấy phép sử dụng âm nhạc | Hỗ trợ hướng dẫn hồ sơ; **chỉ nộp thay khi có Giấy ủy quyền hợp lệ** | **Thẩm định & cấp phép / xác nhận quyền sử dụng** | Ký kết trực tiếp hoặc ủy quyền hợp lệ bằng văn bản |
| Thanh toán tiền bản quyền âm nhạc | **Không thu vào doanh thu TuneRight** | Tiếp nhận tiền bản quyền theo quy định | **Thanh toán trực tiếp** cho đơn vị có thẩm quyền |
| Phí dịch vụ hỗ trợ quy trình (300k–500k/năm; 500k–1,5tr/show) | Thu phí dịch vụ minh bạch kèm biên nhận | Không liên quan | Thanh toán phí dịch vụ hỗ trợ theo thỏa thuận với TuneRight |

---

### Trang 2 (`/phap-ly/dieu-kien-giao-dich`): Điều kiện Giao dịch Chung

1. **Phạm vi áp dụng:** Điều kiện Giao dịch Chung này điều chỉnh quan hệ cung ứng dịch vụ hỗ trợ quy trình giữa `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên pháp nhân/chủ sở hữu TuneRight]` ("TuneRight") và khách hàng ("Chủ quán / Ban tổ chức") khi sử dụng website `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên miền chính thức]`.
2. **Quy trình đặt và cung ứng dịch vụ 5 bước:**
   - *Bước 1 (Tiếp nhận):* Khách hàng gửi Biểu mẫu sàng lọc miễn phí, nhận Bản tóm tắt sơ bộ; hai bên trao đổi làm rõ nhu cầu và xác nhận chọn gói dịch vụ trả phí (Nhạc nền hoặc Acoustic) cùng phiếu phí dịch vụ.
   - *Bước 2 (Xác định trường hợp):* TuneRight rà soát loại hình sử dụng nhạc (bản ghi âm nền, biểu diễn trực tiếp, kho nhạc thương mại) và chốt phương án xử lý hồ sơ.
   - *Bước 3 (Kết nối đầu mối):* TuneRight xác định danh sách đầu mối có thẩm quyền tương ứng và ban hành checklist hồ sơ chính thức.
   - *Bước 4 (Hỗ trợ hồ sơ):* TuneRight hướng dẫn khách hàng hoàn thiện và tự nộp hồ sơ; trường hợp khách hàng đề nghị TuneRight đại diện nộp thay, hai bên bắt buộc xác lập **Giấy ủy quyền / Hợp đồng ủy quyền hợp lệ** theo Bộ luật Dân sự 2015.
   - *Bước 5 (Theo dõi, Bàn giao & Đồng hành):* TuneRight cập nhật tiến độ trên Cổng Khách hàng, bàn giao phản hồi/biên nhận từ đơn vị có thẩm quyền và kích hoạt lịch nhắc gia hạn (nếu áp dụng).
3. **Phạm vi địa lý cung cấp dịch vụ:** Giai đoạn đầu tập trung hỗ trợ trực tiếp và trực tuyến cho các cơ sở tại **TP. Hồ Chí Minh**, đồng thời hỗ trợ sàng lọc và hướng dẫn hồ sơ trực tuyến cho cơ sở tại các tỉnh/thành phố khác trên toàn quốc.
4. **Quyền và nghĩa vụ của Khách hàng:**
   - Cung cấp chính xác, đầy đủ và hợp pháp các thông tin về diện tích, loại hình kinh doanh, nguồn phát nhạc, danh mục bài hát biểu diễn và giấy tờ pháp lý cơ sở.
   - Tự chịu trách nhiệm đối với tính trung thực của tài liệu cung cấp và việc thanh toán trực tiếp tiền bản quyền cho đơn vị có thẩm quyền đúng thời hạn.
   - Được theo dõi minh bạch tiến độ 5 bước, yêu cầu giải thích rõ từng hạng mục hồ sơ và thực thi đầy đủ các quyền bảo vệ dữ liệu cá nhân theo Luật 91/2025/QH15.
5. **Giới hạn trách nhiệm & Bất khả kháng:**
   - TuneRight chịu trách nhiệm đối với chất lượng, tiến độ và tính bảo mật của các hạng mục hỗ trợ quy trình trong phạm vi dịch vụ đã cam kết. Mức bồi thường tối đa (nếu phát sinh lỗi trực tiếp từ phía TuneRight, trừ trường hợp cố ý vi phạm pháp luật) không vượt quá **100% giá trị phí dịch vụ hỗ trợ** mà khách hàng đã thanh toán cho hồ sơ đó.
   - TuneRight không chịu trách nhiệm đối với thời gian xử lý nội bộ của cơ quan nhà nước/tổ chức quản lý quyền, thay đổi chính sách biểu mức của cơ quan có thẩm quyền, hoặc việc khách hàng cung cấp thông tin không trung thực hay tự ý phát nhạc vượt phạm vi đã kê khai.
6. **Tiếp nhận khiếu nại & Giải quyết tranh chấp:**
   - Mọi khiếu nại được gửi qua email `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Email hỗ trợ]` hoặc hotline `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số Hotline]`. TuneRight xác nhận tiếp nhận trong vòng **02 ngày làm việc** và phản hồi phương án giải quyết trong vòng **07 ngày làm việc**.
   - Tranh chấp phát sinh ưu tiên giải quyết bằng thương lượng, hòa giải; trường hợp không đạt thỏa thuận, một trong hai bên có quyền đưa vụ việc ra Tòa án nhân dân có thẩm quyền tại TP. Hồ Chí Minh giải quyết theo pháp luật Việt Nam.

---

### Trang 3 (`/phap-ly/chinh-sach-phi-va-hoan-tien`): Chính sách Phí Dịch vụ, Thanh toán & Hoàn/Hủy

1. **Nguyên tắc tách bạch tài chính bắt buộc:**
   - Toàn bộ mức phí công bố dưới đây **CHỈ là phí dịch vụ hỗ trợ quy trình của TuneRight**, **KHÔNG bao gồm tiền bản quyền âm nhạc**.
   - Các mức phí dịch vụ nêu rõ tình trạng thuế giá trị gia tăng (GTGT): `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Ghi rõ "đã bao gồm" hoặc "chưa bao gồm" thuế GTGT theo phương pháp tính thuế của pháp nhân đăng ký]`.
2. **Bảng Khung Phí Dịch vụ Thử nghiệm:**
   - **Sàng lọc nhu cầu ban đầu:** `0 VNĐ` (Miễn phí).
   - **Hỗ trợ trường hợp sử dụng nhạc nền:** `300.000 – 500.000 VNĐ / quán / năm` (mức cụ thể xác nhận trên Phiếu phí dịch vụ theo quy mô và độ phức tạp hồ sơ trước khi khách hàng thanh toán).
   - **Hỗ trợ chương trình Acoustic / đêm nhạc nhỏ:** `500.000 – 1.500.000 VNĐ / show` (tùy quy mô chương trình và số lượng tác phẩm kê khai).
3. **Phương thức thanh toán phí dịch vụ:**
   - Khách hàng chỉ thanh toán phí dịch vụ sau khi nhận được Phiếu phí dịch vụ điện tử có mã hồ sơ trên Cổng Khách hàng.
   - Hình thức chấp nhận: Chuyển khoản ngân hàng theo mã VietQR / Cổng thanh toán tích hợp (VNPay/VietQR) vào tài khoản chính thức của chủ sở hữu website: `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên chủ tài khoản, Số tài khoản, Ngân hàng]` *(lưu ý: ở bản Staging Demo, mọi nút thanh toán chỉ là Adapter mô phỏng, không trừ tiền thật)*.
   - Biên nhận phí dịch vụ điện tử được phát hành ngay sau khi thanh toán được xác nhận thành công.
4. **Chính sách Hủy dịch vụ & Hoàn phí dịch vụ theo Mốc 5 Bước:**

| Thời điểm khách hàng yêu cầu hủy dịch vụ | Tỷ lệ hoàn phí dịch vụ TuneRight | Cơ chế xử lý & Thời hạn hoàn tiền |
| :--- | :---: | :--- |
| **Trước khi hồ sơ chuyển sang Bước 3** *(chưa lập hồ sơ chính thức & chưa kết nối đầu mối có thẩm quyền)* | **Hoàn 100%** phí dịch vụ đã thanh toán | Hoàn chuyển khoản về đúng tài khoản đã thanh toán trong vòng **05–07 ngày làm việc** (khách hàng chịu phí chuyển khoản ngân hàng nếu có). |
| **Trong quá trình thực hiện Bước 3 hoặc Bước 4** *(đã lập hồ sơ, đối chiếu danh mục hoặc đã liên hệ đầu mối có thẩm quyền)* | **Hoàn 50%** phí dịch vụ *(hoặc đối trừ theo hạng mục công việc thực tế đã bàn giao với bảng kê rõ ràng)* | Bộ phận Tài chính xác nhận biên bản đối chiếu khối lượng đã bàn giao và hoàn phần chênh lệch trong vòng **05–07 ngày làm việc**. |
| **Sau khi đã hoàn tất bàn giao Bước 5** | **Không áp dụng hoàn phí (0%)** | Dịch vụ hỗ trợ quy trình đã hoàn thành đầy đủ nghĩa vụ bàn giao theo thỏa thuận. |

   - **Trường hợp đặc biệt:** Nếu hồ sơ bị tạm dừng hoặc không thể tiếp tục do lỗi hoàn toàn từ phía TuneRight, TuneRight hoàn **100%** phí dịch vụ đã thu cho hồ sơ đó. Trường hợp đơn vị có thẩm quyền yêu cầu bổ sung hoặc từ chối do điều kiện khách quan của cơ sở / thông tin chủ quán cung cấp không chính xác, phí dịch vụ cho các bước đã thực hiện sẽ được tính theo mốc thực tế nêu trên và minh bạch ngay từ đầu.

---

### Trang 4 (`/phap-ly/chinh-sach-bao-ve-du-lieu`): Chính sách Bảo vệ Dữ liệu Cá nhân (Tuân thủ Luật 91/2025/QH15)

*Chính sách này được ban hành và áp dụng theo **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15** (hiệu lực từ 01/01/2026) và **Nghị định 53/2022/NĐ-CP**.*

1. **Bên Kiểm soát & Xử lý Dữ liệu Cá nhân:**
   - Đơn vị vận hành: `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên pháp nhân/chủ sở hữu TuneRight]`.
   - Địa chỉ: `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Địa chỉ trụ sở tại TP.HCM]`.
   - Đầu mối phụ trách Bảo vệ Dữ liệu Cá nhân (DPO / Người phụ trách): `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Họ tên / Bộ phận Pháp lý – Rủi ro, Email bảo vệ DLCN, Số điện thoại]`.
2. **Loại Dữ liệu Cá nhân được Thu thập:**
   - **Dữ liệu cá nhân cơ bản:** Họ tên chủ quán/người liên hệ, số điện thoại/Zalo, địa chỉ email, tên và địa chỉ cơ sở kinh doanh, thông tin đăng nhập tài khoản, lịch sử đồng ý (Consent) và nhật ký truy cập kỹ thuật (địa chỉ IP, loại trình duyệt).
   - **Dữ liệu cá nhân nhạy cảm & tài liệu pháp lý (chỉ thu thập khi khách hàng tự nguyện tải lên để làm hồ sơ Bước 4 hoặc thanh toán):** Bản chụp Giấy ĐKKD/Hộ kinh doanh, thông tin định danh trên CCCD/Giấy ủy quyền có chữ ký, biên lai chuyển khoản phí dịch vụ.
3. **Mục đích Xử lý Dữ liệu:**
   - Sàng lọc nhu cầu sử dụng âm nhạc, xuất bản tóm tắt sơ bộ và checklist hồ sơ;
   - Liên hệ tư vấn qua Zalo/Email/Điện thoại theo đúng kênh khách hàng lựa chọn;
   - Lập, rà soát và (khi có Giấy ủy quyền hợp lệ) nộp hồ sơ thủ tục đến đúng tổ chức đại diện tập thể quyền/chủ thể quyền có thẩm quyền;
   - Phát hành phiếu phí dịch vụ, biên nhận, nhắc lịch gia hạn và giải quyết khiếu nại;
   - Thực hiện nghĩa vụ lưu trữ nhật ký theo quy định pháp luật an ninh mạng và kế toán.
   - **Cam kết tuyệt đối:** TuneRight **KHÔNG** mua bán, cho thuê hoặc chia sẻ dữ liệu cá nhân của khách hàng cho bên thứ ba vì mục đích thương mại dưới mọi hình thức.
4. **Nguyên tắc Sự đồng ý (Consent):**
   - Mọi hoạt động thu thập và xử lý dữ liệu đều dựa trên sự đồng ý **tự nguyện, rõ ràng, cụ thể** (tick chọn chủ động trên giao diện — **KHÔNG** dùng ô chọn sẵn). Theo Luật 91/2025/QH15, **sự im lặng hoặc không phản hồi của Quý khách KHÔNG được coi là sự đồng ý**.
   - Sự đồng ý cho mục đích *tư vấn & thực hiện dịch vụ* được tách biệt hoàn toàn với sự đồng ý *nhận bản tin cập nhật*. Quý khách có quyền rút lại sự đồng ý bất cứ lúc nào.
5. **Tổ chức, Cá nhân được Tiếp cận Dữ liệu:**
   - Nhân sự nội bộ TuneRight theo phân quyền chặt chẽ (*Least Privilege* — chỉ bộ phận Pháp lý/Vận hành được phân công mới tiếp cận tài liệu ủy quyền; nhân sự Kinh doanh/CSKH không được phép xem ảnh CCCD hay Giấy ủy quyền);
   - Chủ thể quyền hoặc tổ chức đại diện tập thể quyền có thẩm quyền (VCPMC, RIAV...) **CHỈ KHI** khách hàng yêu cầu kết nối hoặc đã ký Giấy ủy quyền hợp lệ;
   - Nhà cung cấp hạ tầng máy chủ, lưu trữ mã hóa, cổng thanh toán có hợp đồng bảo mật ràng buộc; cơ quan nhà nước có thẩm quyền khi có yêu cầu hợp pháp bằng văn bản.
6. **Biện pháp Bảo vệ Kỹ thuật & Chuyển Dữ liệu Xuyên biên giới:**
   - Mã hóa dữ liệu đường truyền (TLS 1.3) và lưu trữ tách kho mã hóa (AES-256), khóa công khai truy cập tài liệu (chỉ cấp liên kết tải ngắn hạn ≤ 5 phút), xác thực đa yếu tố (MFA) cho nhân sự nhạy cảm, tắt bộ nhớ đệm CDN (`Cache-Control: no-store`) cho toàn bộ dữ liệu cá nhân.
   - **Lưu ý hạ tầng Cloud/Vercel:** Trong giai đoạn vận hành thực tế (Production), TuneRight ưu tiên lưu trữ kho PII và tài liệu hồ sơ tại Trung tâm dữ liệu đặt tại Việt Nam để đáp ứng Nghị định 53/2022/NĐ-CP. Trường hợp bất kỳ thành phần xử lý dữ liệu cá nhân nào có chuyển dữ liệu ra ngoài lãnh thổ Việt Nam, TuneRight cam kết thông báo rõ ràng, xin sự đồng ý tường minh của Quý khách và hoàn tất **Hồ sơ Đánh giá tác động chuyển dữ liệu cá nhân ra nước ngoài** gửi Cục A05 (Bộ Công an) đúng thời hạn luật định theo Luật 91/2025/QH15.
7. **Thời hạn Lưu giữ Dữ liệu:**
   - Tài liệu hồ sơ nhạy cảm (CCCD, Giấy ĐKKD, Giấy ủy quyền): lưu tối đa **12 tháng** sau khi hoàn tất Bước 5 hoặc hết hạn ủy quyền (trừ trường hợp khách hàng gia hạn dịch vụ).
   - Nhật ký hệ thống & dữ liệu giao dịch theo Điều 26 Nghị định 53/2022/NĐ-CP: lưu tối thiểu **24 tháng**.
   - Chứng từ phí dịch vụ kế toán: lưu **05–10 năm** theo quy định Luật Kế toán Việt Nam.
8. **Sáu Nhóm Quyền của Chủ thể Dữ liệu (Điều 4 Luật 91/2025/QH15) & Cách Thực thi:**
   Quý khách có đầy đủ 6 nhóm quyền: *(1) Quyền được biết*, *(2) Quyền đồng ý, không đồng ý hoặc rút lại sự đồng ý*, *(3) Quyền truy cập để xem và chỉnh sửa dữ liệu*, *(4) Quyền yêu cầu cung cấp, xóa, hạn chế hoặc phản đối xử lý dữ liệu*, *(5) Quyền khiếu nại, tố cáo, khởi kiện và yêu cầu bồi thường thiệt hại*, và *(6) Quyền yêu cầu cơ quan có thẩm quyền áp dụng biện pháp bảo vệ*.
   - **Cách thực thi:** Truy cập trực tiếp mục **Trung tâm Quyền Dữ liệu (`/khach-hang/quyen-du-lieu`)** sau khi đăng nhập hoặc gửi yêu cầu tới Email bảo vệ DLCN nêu tại Mục 1. TuneRight phản hồi và xử lý đúng thời hạn luật định (thông thường trong vòng **72 giờ** làm việc).
9. **Thông báo Sự cố Vi phạm Dữ liệu Cá nhân (Điều 23 Luật 91/2025/QH15):**
   Khi phát hiện sự cố rò rỉ hoặc vi phạm dữ liệu cá nhân có khả năng gây tổn hại quyền, lợi ích hợp pháp của chủ thể dữ liệu, TuneRight cam kết thông báo bằng văn bản cho cơ quan chuyên trách bảo vệ dữ liệu cá nhân (**Cục A05 — Bộ Công an**) trong thời hạn **chậm nhất 72 giờ** kể từ thời điểm phát hiện, đồng thời thông báo kịp thời tới khách hàng bị ảnh hưởng và triển khai biện pháp khắc phục ngay lập tức.

---

### Trang 5 (`/phap-ly/thong-tin-chu-so-huu`): Thông tin Chủ sở hữu Website & Kênh Tiếp nhận Liên hệ

*(Công bố theo Điều 29 Nghị định 52/2013/NĐ-CP. Các trường có thẻ `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE]` bắt buộc điền thông tin pháp nhân thật ở Pha 6 trước khi thông báo `online.gov.vn`).*

- **Tên đơn vị sở hữu Website:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên đầy đủ Công ty / Hộ kinh doanh vận hành TuneRight]`
- **Giấy chứng nhận ĐKKD / Mã số doanh nghiệp / MST:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số GCN ĐKKD/MST, Ngày cấp, Nơi cấp (Sở KH&ĐT TP.HCM / UBND Quận...)]`
- **Người đại diện theo pháp luật / Người chịu trách nhiệm nội dung:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Họ và tên]`
- **Địa chỉ trụ sở chính:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số nhà, Đường, Phường/Xã, Quận/Huyện, TP. Hồ Chí Minh]`
- **Hotline hỗ trợ khách hàng:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số điện thoại chính thức]`
- **Kênh Zalo Tư vấn chính thức:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Đường dẫn Zalo OA / Zalo tư vấn]`
- **Email liên hệ & tiếp nhận khiếu nại:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Email hỗ trợ chính thức]`
- **Email đầu mối Bảo vệ Dữ liệu Cá nhân:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Email DPO / Pháp lý]`
- **Tên miền Website chính thức:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — https://tuneright.vn hoặc tên miền xác nhận]`
- **Tình trạng Thông báo Bộ Công Thương:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Gắn Logo & Liên kết xác nhận Đã Thông Báo tại online.gov.vn sau Pha 6]`

---

## 4. Quy trình Xác lập, Xác minh & Mẫu Khung Văn bản Ủy quyền Hợp lệ (BLDS 2015)

### 4.1. Căn cứ Pháp lý
Theo **Điều 138, 139** (Đại diện theo ủy quyền) và **Điều 562, 563, 565, 566, 569** (Hợp đồng ủy quyền) của **Bộ luật Dân sự 2015**, TuneRight chỉ được đại diện nộp hồ sơ/làm việc với tổ chức đại diện tập thể quyền hoặc chủ thể quyền thay Chủ quán khi văn bản ủy quyền xác lập đúng hình thức, rõ phạm vi và còn thời hạn.

### 4.2. Bảy Yếu tố Bắt buộc của Mẫu Khung Giấy Ủy quyền TuneRight (Cho Khách hàng tải tại Bước 4)
1. **Thông tin định danh đầy đủ của Bên Ủy quyền (Chủ quán / Đại diện pháp luật cơ sở):** Họ tên, số CCCD/Hộ chiếu (hoặc tên Doanh nghiệp/Hộ kinh doanh, MST/ĐKKD, địa chỉ cơ sở, người đại diện ký tên).
2. **Thông tin định danh của Bên Được ủy quyền:** `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên pháp nhân TuneRight / Cá nhân được phân công thuộc TuneRight kèm số CCCD]`.
3. **Phạm vi ủy quyền cụ thể (Liệt kê đóng — Không ủy quyền chung chung):**
   - Thay mặt Bên Ủy quyền nộp hồ sơ đề nghị xác nhận/thỏa thuận quyền sử dụng âm nhạc (Nhạc nền hoặc Chương trình Acoustic ngày `...`) tại `[VCPMC / RIAV / Chủ thể quyền cụ thể]`;
   - Bổ sung tài liệu kỹ thuật, nhận thông báo, biên nhận và kết quả xử lý hồ sơ;
   - **Tích chọn tách bạch (Bắt buộc đánh dấu rõ):** `[ ]` *KHÔNG bao gồm* quyền ký thay hợp đồng bản quyền / nộp tiền bản quyền hộ *(mặc định khuyến nghị: Chủ quán trực tiếp ký và chuyển khoản tiền bản quyền)* HOẶC `[ ]` *CÓ bao gồm* phạm vi cụ thể ghi rõ theo thỏa thuận riêng.
4. **Thời hạn ủy quyền cụ thể:** Ghi rõ từ ngày `dd/mm/yyyy` đến ngày `dd/mm/yyyy` (tối đa không quá `90 ngày` cho một đợt nộp hồ sơ hoặc `01 năm` cho gói theo dõi năm — tránh để trống thời hạn dẫn tới mặc định 01 năm theo Điều 563 BLDS 2015).
5. **Nghĩa vụ bảo quản tài liệu & giữ bí mật (Điều 565 BLDS 2015):** Bên Được ủy quyền có nghĩa vụ bảo quản tài liệu gốc/bản sao, giữ bí mật thông tin cơ sở, báo cáo tiến độ trung thực và bàn giao lại toàn bộ kết quả thu được.
6. **Quyền đơn phương chấm dứt & thu hồi ủy quyền (Điều 569 BLDS 2015):** Bên Ủy quyền có quyền đơn phương thu hồi ủy quyền bằng thông báo trên Cổng Khách hàng hoặc văn bản gửi TuneRight; ngay khi nhận thông báo, TuneRight dừng mọi thao tác đại diện và thông báo cho bên thứ ba liên quan.
7. **Cam kết tính trung thực & Chữ ký xác nhận:** Bên Ủy quyền cam kết tính chính xác của hồ sơ gốc; có chữ ký tươi (và con dấu nếu là doanh nghiệp) của hai bên (Pha 2 nâng cấp hỗ trợ thêm **Chữ ký số công cộng CA + Dấu thời gian TSA** theo Luật GDĐT 20/2023/QH15 & Nghị định 23/2025/NĐ-CP).

### 4.3. Checklist 6 Tiêu chí Bắt buộc cho Vai trò `LEGAL_RISK` Thẩm định Trước khi Mở Khóa Nộp Thay
Trước khi chuyển trạng thái sang `POA_APPROVED` trên Admin Portal (M6), nhân sự `LEGAL_RISK` bắt buộc kiểm tra và tích xác nhận đủ 6 tiêu chí sau (hệ thống ghi Audit Log toàn bộ):
1. `[ ]` Đúng người có thẩm quyền ký ủy quyền (Chủ hộ kinh doanh / Người đại diện theo pháp luật khớp với Giấy ĐKKD đính kèm).
2. `[ ]` Thông tin định danh hai bên rõ ràng, không mờ nhòe, không chỉnh sửa cắt ghép.
3. `[ ]` Phạm vi ủy quyền cụ thể, khớp đúng loại hồ sơ (`PKG_BGM_YEARLY` hoặc `PKG_ACOUSTIC_SHOW`) và đầu mối dự kiến nộp.
4. `[ ]` Thời hạn ủy quyền ghi rõ ngày bắt đầu và ngày kết thúc (`valid_until > current_date`).
5. `[ ]` Không chứa điều khoản gài gắm TuneRight thu hộ tiền bản quyền trái nguyên tắc tách bạch dòng tiền.
6. `[ ]` Bản tải lên có đầy đủ chữ ký (và con dấu nếu là doanh nghiệp), ngày tháng ký rõ ràng.

---

## 5. Quy chế Tuân thủ Data Residency khi Triển khai trên Hạ tầng Vercel / Cloud

Vì hạ tầng **Vercel** vận hành Edge/Serverless tại máy chủ nước ngoài, việc tuân thủ **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** và **Điều 26 Nghị định 53/2022/NĐ-CP** bắt buộc tách bạch hai chế độ vận hành:

| Tiêu chí | Chế độ 1: MVP / Staging Demo trên Vercel *(Đợt này)* | Chế độ 2: Vận hành Thực tế — Production tại Việt Nam *(Pha 6 / Go-Live)* |
| :--- | :--- | :--- |
| **Dữ liệu cho phép nhập** | **CHỈ dữ liệu kiểm thử giả lập (`Seed / Mock Data`)**. CẤM nhập CCCD thật, ĐKKD thật, SĐT/Email khách hàng thật. | Dữ liệu khách hàng thật kèm đầy đủ bản ghi Consent opt-in. |
| **Cảnh báo trên giao diện** | Bắt buộc hiển thị thanh Banner `DISC_STAGING` cảnh báo môi trường thử nghiệm. | Gỡ bỏ Banner Staging; gắn Logo & liên kết `Đã Thông Báo Bộ Công Thương`. |
| **Lưu trữ PII & Document Vault** | Cơ sở dữ liệu Staging cách ly, bật mã hóa & `Cache-Control: no-store` để kiểm thử luồng bảo mật. | **Phương án A (Khuyến nghị — Hybrid Data Residency):** Giữ giao diện Frontend (`apps/web`) trên Vercel/CDN (không cache PII), kết nối API tới **PII & Consent Vault + Private Document Vault + WORM Audit Store đặt tại Data Center tại Việt Nam** (Viettel IDC, VNPT Cloud, FPT Cloud) để đáp ứng trọn vẹn Điều 26 NĐ 53/2022.<br>**Phương án B (Nếu có luồng PII đi qua Cloud nước ngoài):** Bắt buộc lập và nộp **Hồ sơ Đánh giá tác động chuyển dữ liệu cá nhân ra nước ngoài** cho **Cục A05 (Bộ Công an)** trong thời hạn 60 ngày theo Luật 91/2025/QH15 + thông báo rõ và xin Consent tường minh của chủ quán. |
| **Bảo vệ chống rò rỉ trên GitHub** | `.gitignore` chặn tuyệt đối `.env*`, tệp upload, tệp DB cục bộ; CI chạy quét secret trước mọi commit/PR. | Quản lý toàn bộ khóa mã hóa & API keys qua Vercel/Cloud Secret Manager có cơ chế xoay vòng định kỳ. |

---

## 6. Checklist Chuẩn bị Hồ sơ Thông báo Website TMĐT trên `online.gov.vn` (Cầu nối Pha 6 — Gate 6)

### 6.1. Phân loại Thủ tục Pháp lý Chính xác
Website TuneRight do chính chủ sở hữu thiết lập để giới thiệu và cung ứng **dịch vụ hỗ trợ quy trình của chính TuneRight** (không cho bên thứ ba mở gian hàng tự bán). Do đó, theo **Nghị định 52/2013/NĐ-CP**, **Nghị định 85/2021/NĐ-CP** và **Luật Thương mại điện tử 122/2025/QH15** (hiệu lực `01/07/2026`), TuneRight thuộc diện **Website TMĐT bán hàng / cung ứng dịch vụ trực tiếp** → thực hiện thủ tục **THÔNG BÁO** tại `online.gov.vn` (KHÔNG phải thủ tục *Đăng ký Sàn giao dịch TMĐT*).

*(Lưu ý: Nếu ở giai đoạn thử nghiệm ban đầu website chỉ thuần túy giới thiệu thông tin & Công cụ dự toán tham khảo mà CHƯA mở chức năng đặt mua/thanh toán dịch vụ trực tuyến, thì chưa bắt buộc thông báo; ngay khi mở đặt dịch vụ trực tuyến cho khách hàng thật, bắt buộc hoàn tất Thông báo `online.gov.vn`).*

### 6.2. Checklist 15 Hạng mục Bắt buộc Hoàn tất Trước Go-Live (Pha 6)

| STT | Nhóm hạng mục | Nội dung cần hoàn thiện trước Go-Live | Trạng thái Pha 1 |
| :-: | :--- | :--- | :---: |
| **01** | Pháp nhân | Thành lập Doanh nghiệp hoặc Đăng ký Hộ kinh doanh hợp pháp tại TP.HCM (ngành nghề phù hợp dịch vụ hỗ trợ hành chính/văn phòng; đối chiếu Điều 57 Luật SHTT nếu mở rộng tư vấn/đại diện SHTT chuyên sâu). | `[ ] Chờ Pha 6` |
| **02** | Tài khoản `online.gov.vn` | Đăng ký tài khoản Thương nhân/Tổ chức/Cá nhân trên Cổng `online.gov.vn` và chờ xác nhận (thường ~3 ngày làm việc). | `[ ] Chờ Pha 6` |
| **03** | Hồ sơ pháp lý tải lên BCT | Chuẩn bị bản scan màu Giấy chứng nhận ĐKKD / Đăng ký Hộ kinh doanh (hoặc MST cá nhân + CCCD người đại diện) và Giấy tờ sở hữu tên miền chính thức. | `[ ] Chờ Pha 6` |
| **04** | Thay thế toàn bộ Placeholder | Điền 100% thông tin thật thay cho toàn bộ thẻ `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...]` (xem bảng đối soát Mục 6.3 bên dưới). | `[ ] Chờ Pha 6` |
| **05** | Điều 29 NĐ 52/2013 | Kiểm tra hiển thị đủ Tên, Địa chỉ trụ sở, Số/Ngày/Nơi cấp ĐKKD/MST, Hotline/Email trên Footer Trang chủ. | `[x] Đã thiết kế khung` |
| **06** | Điều 30–31 NĐ 52/2013 | Công bố rõ đặc tính 3 gói dịch vụ, mức phí dịch vụ (đã/chưa gồm thuế GTGT) và tuyên bố tách bạch tiền bản quyền. | `[x] Đã đặc tả` |
| **07** | Điều 32–34 NĐ 52/2013 & 85/2021 | Kiểm tra đường dẫn hoạt động trên Trang chủ tới 5 Trang Pháp lý bắt buộc (Điều kiện giao dịch, Thanh toán, Hoàn/hủy theo mốc 5 bước, Bảo mật DLCN, Chủ sở hữu) có khả năng lưu trữ & in ấn. | `[x] Đã soạn mẫu` |
| **08** | Nộp hồ sơ Thông báo BCT | Khai báo chức năng **"Thông báo website TMĐT bán hàng"** trên `online.gov.vn`, đính kèm đầy đủ chính sách & giấy tờ; theo dõi chỉnh sửa (nếu có) đến khi được duyệt. | `[ ] Chờ Pha 6` |
| **09** | Gắn Logo Đã Thông Báo | Nhận mã nhúng/Logo `Đã Thông Báo Bộ Công Thương` và gắn vào đúng vị trí dự trù ở Footer, trỏ link xác thực trực tiếp về `online.gov.vn`. | `[ ] Chờ Pha 6` |
| **10** | Luật BV DLCN 91/2025 | Bổ nhiệm nhân sự/bộ phận phụ trách Bảo vệ DLCN (DPO); kiểm thử toàn bộ Consent UI opt-in & luồng xử lý DSAR (6 nhóm quyền Điều 4). | `[x] Đã đặc tả kỹ thuật` |
| **11** | Đánh giá tác động DLCN | Lập Hồ sơ Đánh giá tác động xử lý dữ liệu cá nhân (và Hồ sơ Đánh giá tác động chuyển dữ liệu ra nước ngoài gửi Cục A05 trong 60 ngày nếu có bất kỳ luồng PII nào đi qua hạ tầng ngoài Việt Nam). | `[ ] Chờ Pha 6` |
| **12** | Hạ tầng & NĐ 53/2022 | Kích hoạt kết nối kho PII/Document Vault & WORM Audit Store (lưu ≥ 24 tháng) tại Data Center Việt Nam (Hybrid Data Residency) và tắt hoàn toàn Banner Staging. | `[ ] Chờ Pha 6` |
| **13** | Quy trình Sự cố 72h | Diễn tập nội bộ quy trình phát hiện, cô lập và thông báo sự cố vi phạm DLCN tới Cục A05 trong vòng **72 giờ** theo Điều 23 Luật 91/2025/QH15. | `[ ] Chờ Pha 6` |
| **14** | Tài khoản ngân hàng & Hóa đơn | Chốt tài khoản ngân hàng nhận phí dịch vụ chính thức trùng khớp chủ sở hữu website; cấu hình hóa đơn/biên nhận phí dịch vụ hợp lệ. | `[ ] Chờ Pha 6` |
| **15** | Thẩm định Luật sư lần cuối | Rà soát lần cuối Mẫu Giấy Ủy quyền, Điều kiện Giao dịch Chung và 9 Quy tắc Nội dung với luật sư trên pháp nhân thực tế trước ngày Go-Live. | `[ ] Chờ Pha 6` |

### 6.3. Bảng Theo dõi Toàn bộ Thẻ Placeholder Bắt buộc Điền Thật trước Go-Live (Chốt theo Quyết định 4A)

| Mã thẻ giữ chỗ | Ý nghĩa trường thông tin | Vị trí xuất hiện trên Website |
| :--- | :--- | :--- |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên pháp nhân/chủ sở hữu TuneRight]` | Tên đầy đủ Doanh nghiệp / Hộ kinh doanh | Footer, 5 Trang Pháp lý, Mẫu Giấy Ủy quyền, Biên nhận |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số GCN ĐKKD/MST, Ngày cấp, Nơi cấp]` | Giấy phép kinh doanh / Mã số thuế | Footer, Trang Thông tin Chủ sở hữu, Hồ sơ `online.gov.vn` |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Người đại diện pháp luật]` | Họ tên người đại diện / chịu trách nhiệm website | Trang Thông tin Chủ sở hữu, Mẫu Giấy Ủy quyền |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Địa chỉ trụ sở tại TP.HCM]` | Địa chỉ trụ sở chính thức | Footer, Trang Chủ sở hữu, Chính sách Bảo vệ DLCN |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Số Hotline chính thức]` | Số điện thoại hỗ trợ & tiếp nhận khiếu nại | Footer, Trang Chủ sở hữu, Điều kiện Giao dịch |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Link Zalo OA/Tư vấn]` | Đường dẫn kênh Zalo tư vấn chính thức | Nút CTA Zalo (Trang chủ, Kết quả M3, Footer) |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Email hỗ trợ chính thức]` | Email CSKH & tiếp nhận khiếu nại | Footer, Điều kiện Giao dịch, Trang Chủ sở hữu |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Email DPO / Pháp lý]` | Email tiếp nhận yêu cầu bảo vệ DLCN (DSAR) | Chính sách Bảo vệ DLCN, Privacy Center M4 |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tên miền chính thức]` | Domain chạy Production (VD: `https://tuneright.vn`) | Điều kiện Giao dịch, Hồ sơ `online.gov.vn` |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tài khoản ngân hàng nhận phí dịch vụ]` | Tên TK, Số TK, Ngân hàng trùng khớp chủ sở hữu | Chính sách Phí & Hoàn tiền, Màn hình thanh toán M4 |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Tình trạng thuế GTGT]` | Ghi rõ "đã bao gồm" hay "chưa bao gồm" VAT | Chính sách Phí & Hoàn tiền, Phiếu phí dịch vụ M4 |
| `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE — Logo Đã Thông Báo BCT]` | Biểu trưng + link xác thực từ `online.gov.vn` | Footer toàn website, Trang Chủ sở hữu |

---

## 7. Danh mục Nguồn Pháp lý đã Kiểm chứng Thực tế (Cập nhật 12/2026)

1. **Luật Sở hữu trí tuệ số 07/2022/QH15** (Điều 33, 56, 57) & **Nghị định 17/2023/NĐ-CP** (Điều 34, Phụ lục II): `thuvienphapluat.vn`, `wikisource.org`, `vcpmc.org`, `copyrights.vn`.
2. **Nghị định 161/2026/NĐ-CP** (ban hành 15/05/2026, hiệu lực 01/07/2026 — Mức lương cơ sở `2.530.000 VNĐ/tháng`, thay thế Nghị định 73/2024/NĐ-CP): `baochinhphu.vn`, `thuvienphapluat.vn`, `tcnnld.vn`.
3. **Bộ luật Dân sự 2015** (Điều 138, 139 về Đại diện theo ủy quyền; Điều 562, 563, 565, 566, 569 về Hợp đồng ủy quyền): `thuvienphapluat.vn`, `luatminhkhue.vn`, `luatvietnam.vn`.
4. **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15** (ban hành 26/06/2025, hiệu lực 01/01/2026 — Điều 4 về 6 nhóm quyền chủ thể dữ liệu, nguyên tắc sự đồng ý tường minh, Điều 23 về thông báo vi phạm trong 72 giờ gửi Cục A05, quy định chuyển dữ liệu ra nước ngoài): `chinhphu.vn`, `thuvienphapluat.vn`, `luatvietnam.vn`, `canhsatquanlyhanhchinh.gov.vn`, `hue.gov.vn`, `hmplaw.vn`.
5. **Nghị định 53/2022/NĐ-CP** (Điều 26 — Lưu trữ dữ liệu tại Việt Nam tối thiểu 24 tháng): `vcci.com.vn`, `antoanthongtin.vn`.
6. **Nghị định 52/2013/NĐ-CP**, **Nghị định 85/2021/NĐ-CP** (Điều 28–34 về thông tin bắt buộc trên website TMĐT bán hàng) & **Luật Thương mại điện tử số 122/2025/QH15** (ban hành 10/12/2025, hiệu lực 01/07/2026 — Thủ tục thông báo website TMĐT bán hàng tại `online.gov.vn`): `chinhphu.vn`, `moit.gov.vn`, `online.gov.vn`, `dichvucong.gov.vn`, `vcci.com.vn`, `thuvienphapluat.vn`.
7. **Luật Giao dịch điện tử số 20/2023/QH15** & **Nghị định 23/2025/NĐ-CP** (hiệu lực 10/04/2025 — Chữ ký số công cộng CA, Dấu thời gian TSA, NEAC): `chinhphu.vn`, `neac.gov.vn`, `thuvienphapluat.vn`.
