"""Idempotent database seeder for TuneRight Vietnam (Local & Staging).

Seeds:
1. Reference legal/config data (ALWAYS idempotent across environments):
   - Base salary history: 2.340.000 VND (ND 73/2024) + active 2.530.000 VND (ND 161/2026)
   - 3 standard service packages (PKG_SCREENING, PKG_BGM_YEARLY, PKG_ACOUSTIC_SHOW)
   - 4 neutral knowledge articles + 10 FAQ items (Module M5)
   - 5 mandatory public legal pages verbatim from Gate 1 with [CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...] tags
2. Demo accounts & illustrative cases (ONLY when app_env in ("local", "staging") and auto_seed_demo=True;
   STRICTLY skipped in production):
   - 6 internal role accounts + 2nd Case Operator + 2 Client Owner accounts
   - 2 primary illustrative cases (BGM Step 3 + pending POA + sample invoice; Acoustic Step 2 + setlist)
   - 1 isolated second-client case (for IDOR verification) + 1 open screening lead
"""

from __future__ import annotations

import hashlib
import os
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from packages.database.engine import DatabaseManager
from packages.database.models_audit import AuditLogWriter
from packages.database.models_core import (
    AcousticSetlist,
    BaseSalaryConfig,
    Case,
    CaseChecklist,
    CaseStepEvent,
    KnowledgeArticle,
    LegalPage,
    PowerOfAttorney,
    ReferenceRoyaltyEstimate,
    ServiceFeeInvoice,
    ServicePackage,
    TriageLead,
)
from packages.database.models_doc import Document
from packages.database.models_pii import ConsentRecord, PiiProfile, User
from packages.shared.constants import (
    DEFAULT_SERVICE_PACKAGES,
    MFA_ENFORCED_ROLES,
    OWNER_PLACEHOLDERS,
    AuditAction,
    CaseStatus,
    ConsentPurpose,
    DocumentType,
    PoaStatus,
    Role,
)
from packages.shared.crypto import BlindIndexHasher, EnvelopeCipher, KmsAdapter, sha256_hex
from packages.shared.dto import StorageBackend

# Local dev ONLY defaults — NEVER used in staging or production without explicit env vars
DEMO_DEFAULT_PASSWORD_LOCAL = "TuneRightDemo#2026"
DEMO_DEFAULT_PASSWORD_LABEL = "DEMO_SEED_PASSWORD"
DEMO_DEFAULT_TOTP_BASE32 = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"  # 160-bit Base32 RFC 6238 test vector (local dev only)

# Fixed deterministic UUIDs for idempotent local/staging demo fixtures
_USER_IDS = {
    "admin.demo@tuneright.local": "10000000-0000-4000-8000-000000000001",
    "sales.demo@tuneright.local": "10000000-0000-4000-8000-000000000002",
    "legal.demo@tuneright.local": "10000000-0000-4000-8000-000000000003",
    "finance.demo@tuneright.local": "10000000-0000-4000-8000-000000000004",
    "cskh.demo@tuneright.local": "10000000-0000-4000-8000-000000000005",
    "ops.demo@tuneright.local": "10000000-0000-4000-8000-000000000006",
    "ops2.demo@tuneright.local": "10000000-0000-4000-8000-000000000007",
    "client.demo@tuneright.local": "10000000-0000-4000-8000-000000000101",
    "client2.demo@tuneright.local": "10000000-0000-4000-8000-000000000102",
}

DEMO_ACCOUNTS_SPEC: tuple[tuple[str, str, str], ...] = (
    ("admin.demo@tuneright.local", Role.ADMIN_COORDINATOR.value, "Điều phối viên Quản trị (Demo)"),
    ("sales.demo@tuneright.local", Role.SALES_ADVISOR.value, "Chuyên viên Kinh doanh – Tư vấn (Demo)"),
    ("legal.demo@tuneright.local", Role.LEGAL_RISK.value, "Chuyên viên Pháp lý – Rủi ro (Demo)"),
    ("finance.demo@tuneright.local", Role.FINANCE_ACCOUNTING.value, "Chuyên viên Tài chính – Kế toán (Demo)"),
    ("cskh.demo@tuneright.local", Role.CUSTOMER_CARE.value, "Chuyên viên CSKH (Demo)"),
    ("ops.demo@tuneright.local", Role.CASE_OPERATOR.value, "Chuyên viên Vận hành Hồ sơ 1 (Demo)"),
    ("ops2.demo@tuneright.local", Role.CASE_OPERATOR.value, "Chuyên viên Vận hành Hồ sơ 2 (Demo)"),
    ("client.demo@tuneright.local", Role.CLIENT_OWNER.value, "Nguyễn Minh An — Chủ quán Demo 1"),
    ("client2.demo@tuneright.local", Role.CLIENT_OWNER.value, "Trần Thảo Vy — Chủ quán Demo 2"),
)


def _hash_password_for_seed(password: str) -> str:
    """Hash password with Argon2id (fallback to stdlib scrypt if argon2 unavailable)."""
    try:
        from argon2 import PasswordHasher

        return PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1).hash(password)
    except Exception:
        salt = os.urandom(16)
        dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
        return f"scrypt$16384$8$1${salt.hex()}${dk.hex()}"


def _build_knowledge_articles() -> list[dict[str, Any]]:
    return [
        {
            "slug": "spotify-youtube-ca-nhan-vs-phat-nhac-thuong-mai",
            "article_type": "ARTICLE",
            "topic": "Spotify/YouTube cá nhân vs thương mại",
            "title_vi": "Gói Spotify / YouTube cá nhân có dùng để phát nhạc tại quán cà phê không?",
            "summary_vi": (
                "Giải thích trung tính sự khác biệt giữa quyền nghe cá nhân và khai thác thương mại "
                "tại cơ sở F&B theo Điều 33 Luật Sở hữu trí tuệ 07/2022/QH15 và Điều 34 Nghị định 17/2023/NĐ-CP."
            ),
            "content_md": """## 1. Vì sao nhiều chủ quán dễ nhầm lẫn?

Nhiều chủ quán cà phê, trà sữa đã trả phí hằng tháng cho **Spotify Premium**, **YouTube Premium** hoặc **Apple Music** nên cho rằng mình đã hoàn tất nghĩa vụ bản quyền âm nhạc khi mở loa phục vụ khách tại quán.

## 2. Bản chất pháp lý (trung tính & rõ ràng)

- **Điều khoản nền tảng:** Các gói cá nhân/gia đình trên Spotify, YouTube, Apple Music chỉ cấp quyền nghe cho mục đích cá nhân, phi thương mại.
- **Quy định tại Việt Nam:** Theo **Khoản 1, 2 Điều 33 Luật Sở hữu trí tuệ 07/2022/QH15** và **Điều 34 Nghị định 17/2023/NĐ-CP**, việc sử dụng bản ghi âm, ghi hình đã công bố nhằm mục đích kinh doanh, thương mại tại cơ sở dịch vụ (quán cà phê, nhà hàng, pub/lounge) **không phải xin phép trước từng tác giả**, nhưng **cần thực hiện nghĩa vụ trả tiền bản quyền** cho chủ sở hữu quyền tác giả và chủ sở hữu quyền liên quan.

## 3. Ba lựa chọn hợp pháp chủ quán có thể cân nhắc

1. **Làm thủ tục trả tiền bản quyền nhạc nền** với các đơn vị có thẩm quyền tương ứng (VCPMC cho quyền tác giả; RIAV/hãng thu âm cho quyền liên quan đối với bản ghi âm thương mại).
2. **Sử dụng kho nhạc thương mại (Business Music)** có chứng nhận giải tỏa quyền rõ ràng cho không gian kinh doanh.
3. **Sử dụng tác phẩm Creative Commons cho phép thương mại** (tránh các giấy phép gắn ký hiệu `CC-NC` — phi thương mại).

*Mục tiêu là giúp chủ quán hiểu đúng để chủ động chọn phương án phù hợp ngân sách, vận hành quán an tâm và bền vững.*""",
            "display_order": 1,
        },
        {
            "slug": "hai-lop-quyen-tac-gia-va-quyen-lien-quan-tai-viet-nam",
            "article_type": "ARTICLE",
            "topic": "Hai lớp quyền Tác giả & Liên quan",
            "title_vi": "Hiểu đúng hai lớp quyền độc lập: Quyền tác giả (VCPMC) và Quyền liên quan (RIAV)",
            "summary_vi": (
                "Phân biệt rõ Quyền tác giả (nhạc và lời) với Quyền liên quan (bản ghi âm, người biểu diễn) "
                "để xác định đúng đầu mối có thẩm quyền ngay từ đầu."
            ),
            "content_md": """## 1. Một bài hát phát qua loa tại quán gồm hai lớp quyền độc lập

Theo **Luật Sở hữu trí tuệ Việt Nam**, khi một quán phát bản ghi âm bài hát phục vụ khách, có hai nhóm quyền riêng biệt cần lưu ý:

### Lớp 1: Quyền tác giả (phần nhạc và lời bài hát)
- Thuộc về nhạc sĩ sáng tác, người viết lời hoặc tổ chức/cá nhân được chuyển giao quyền.
- Tổ chức đại diện tập thể quyền phổ biến tại Việt Nam là **VCPMC** (*Trung tâm Bảo vệ Quyền tác giả Âm nhạc Việt Nam*) đối với các tác giả đã ủy thác.

### Lớp 2: Quyền liên quan (bản ghi âm, ghi hình & người biểu diễn)
- Thuộc về nhà sản xuất bản ghi âm (hãng thu âm) và ca sĩ/nghệ sĩ biểu diễn bản thu đó.
- Đầu mối phổ biến là **RIAV** (*Hiệp hội Công nghiệp Ghi âm Việt Nam*) hoặc trực tiếp hãng thu âm/chủ sở hữu bản ghi.

## 2. Vai trò của TuneRight là gì?

TuneRight **không phải** VCPMC hay RIAV và **không tự cấp phép**. TuneRight hỗ trợ chủ quán sàng lọc thực trạng sử dụng nhạc, lập bảng kê rõ ràng hai lớp quyền, chuẩn hóa checklist tài liệu và kết nối đúng đầu mối có thẩm quyền tương ứng.""",
            "display_order": 2,
        },
        {
            "slug": "huong-dan-chuan-bi-ho-so-nhac-nen-theo-nghi-dinh-17-2023",
            "article_type": "ARTICLE",
            "topic": "Nhạc nền quán cà phê",
            "title_vi": "Cách đọc khung tham khảo Phụ lục II Nghị định 17/2023/NĐ-CP và chuẩn bị hồ sơ nhạc nền",
            "summary_vi": (
                "Hướng dẫn từng bước cách áp dụng hệ số diện tích lũy tiến, trần 8 lần mức lương cơ sở "
                "(2.530.000 VNĐ/tháng theo Nghị định 161/2026/NĐ-CP) và hệ số khu vực địa lý."
            ),
            "content_md": """## 1. Cấu trúc công thức tham khảo theo Phụ lục II Nghị định 17/2023/NĐ-CP

Công thức dự kiến tham khảo hằng năm cho cơ sở kinh doanh sử dụng bản ghi âm nền:

`Tiền bản quyền tham khảo (năm) = min(Hệ số diện tích lũy tiến, 8,0) × Mức lương cơ sở × Hệ số khu vực`

- **Mức lương cơ sở hiện hành (từ 01/07/2026):** `2.530.000 VNĐ/tháng` theo **Nghị định 161/2026/NĐ-CP**.
- **Quán cà phê, trà sữa, giải khát:** đến 15 m² hệ số `0,35`; từ >15 m² đến 50 m² cộng `0,04/m²`; trên 50 m² cộng `0,02/m²`.
- **Nhà hàng, pub/lounge:** đến 50 m² hệ số `2,00`; từ >50 m² đến 100 m² cộng `0,05/m²`; trên 100 m² cộng `0,03/m²`.
- **Trần pháp định:** tối đa không vượt quá `8 × Mức lương cơ sở / năm`.
- **Hệ số khu vực:** Hà Nội / TP.HCM `100%`, Đô thị loại I `80%`, Đô thị loại II `50%`, Đô thị loại III `20%`, Vùng sâu vùng xa `10%`.

## 2. Tình huống minh họa (không thay thế thông báo chính thức)

- *Tình huống minh họa:* Một quán cà phê diện tích `40 m²` tại TP.HCM có hệ số diện tích `0,35 + 25 × 0,04 = 1,35`. Với mức lương cơ sở `2.530.000 VNĐ/tháng`, mức dự kiến tham khảo là `3.415.500 VNĐ/năm`.
- Mức chính thức và phạm vi quyền áp dụng phải do chủ thể quyền hoặc tổ chức đại diện tập thể quyền xác nhận trực tiếp theo hồ sơ thực tế.""",
            "display_order": 3,
        },
        {
            "slug": "to-chuc-dem-nhac-acoustic-can-chuan-bi-gi",
            "article_type": "ARTICLE",
            "topic": "Live Acoustic",
            "title_vi": "Tổ chức đêm nhạc Acoustic / Live Music tại quán nhỏ: Checklist hồ sơ & Quy trình 5 bước",
            "summary_vi": (
                "Điểm khác biệt khi tổ chức biểu diễn trực tiếp so với nhạc nền và danh mục tác phẩm (Setlist) "
                "cần chuẩn bị trước ngày diễn."
            ),
            "content_md": """## 1. Điểm khác biệt của biểu diễn trực tiếp (Live Acoustic)

Khác với việc phát bản ghi âm nhạc nền tính theo khung diện tích, **biểu diễn tác phẩm âm nhạc trực tiếp trước công chúng** là quyền tài sản độc quyền của chủ sở hữu quyền tác giả. Chi phí bản quyền dự kiến phụ thuộc vào danh mục tác phẩm trình diễn, thời lượng, sức chứa/quy mô và hình thức bán vé/phụ thu (nếu có).

## 2. Checklist tài liệu quán & ban tổ chức nên chuẩn bị sớm

1. Thông tin cơ sở tổ chức (Giấy ĐKKD / Hộ kinh doanh, địa điểm, sức chứa dự kiến).
2. **Danh mục tác phẩm dự kiến trình diễn (Setlist):** tên bài hát, tên tác giả/nhạc sĩ, thời lượng dự kiến, ngày giờ biểu diễn.
3. Thông tin tần suất tổ chức (đêm đơn lẻ hay định kỳ hằng tuần/tháng).
4. Văn bản ủy quyền hợp lệ theo **Bộ luật Dân sự 2015** *(chỉ cần nếu chủ quán muốn TuneRight đại diện nộp hồ sơ thay thay vì tự nộp theo hướng dẫn)*.

## 3. Quy trình hỗ trợ 5 bước tại TuneRight

Bước 1: Tiếp nhận → Bước 2: Xác định trường hợp → Bước 3: Kết nối đầu mối → Bước 4: Hỗ trợ hồ sơ → Bước 5: Theo dõi, bàn giao phản hồi & đồng hành.""",
            "display_order": 4,
        },
    ]


def _build_faq_items() -> list[dict[str, Any]]:
    faqs = [
        (
            "faq-01-tuneright-co-phai-vcpmc-khong",
            "Quy trình 5 bước",
            "TuneRight có phải là VCPMC, RIAV hay đơn vị tự cấp phép bản quyền âm nhạc không?",
            "Không. TuneRight là nền tảng trung gian hỗ trợ quy trình bản quyền âm nhạc (sàng lọc nhu cầu, chuẩn hóa hồ sơ, dự toán tham khảo và kết nối đúng đầu mối). TuneRight KHÔNG phải chủ sở hữu quyền, KHÔNG phải tổ chức đại diện tập thể quyền và KHÔNG tự bán quyền hay tự cấp giấy phép.",
        ),
        (
            "faq-02-phi-dich-vu-co-gom-tien-ban-quyen-khong",
            "Nhạc nền quán cà phê",
            "Phí dịch vụ 300.000 – 500.000 VNĐ/năm của TuneRight đã bao gồm tiền bản quyền âm nhạc chưa?",
            "Chưa và hoàn toàn tách biệt. Mức 300.000 – 500.000 VNĐ/quán/năm (nhạc nền) hoặc 500.000 – 1.500.000 VNĐ/show (Acoustic) CHỈ là phí dịch vụ hỗ trợ quy trình của TuneRight. Tiền bản quyền âm nhạc (nếu phát sinh) được chủ quán thanh toán trực tiếp cho VCPMC, RIAV hoặc chủ thể quyền theo thông báo chính thức của đơn vị đó.",
        ),
        (
            "faq-03-spotify-premium-co-mo-o-quan-duoc-khong",
            "Spotify/YouTube cá nhân vs thương mại",
            "Quán đã mua gói Spotify Premium hoặc YouTube Premium thì có cần quan tâm bản quyền âm nhạc nữa không?",
            "Có. Các gói Premium cá nhân của Spotify hay YouTube chỉ phục vụ nhu cầu nghe cá nhân/gia đình, không cấp quyền phát nhạc thương mại tại cơ sở kinh doanh. Chủ quán nên tìm hiểu nghĩa vụ bản quyền theo Điều 33 Luật SHTT hoặc chuyển sang kho nhạc thương mại có chứng nhận giải tỏa quyền hợp lệ.",
        ),
        (
            "faq-04-du-toan-chi-phi-co-phai-gia-chinh-thuc-khong",
            "Nhạc nền quán cà phê",
            "Con số trên Công cụ Dự toán Chi phí của TuneRight có phải mức thu chính thức không?",
            "Không. Kết quả chỉ là mức dự kiến tham khảo tính theo Phụ lục II Nghị định 17/2023/NĐ-CP và mức lương cơ sở hiện hành (2.530.000 VNĐ/tháng theo Nghị định 161/2026/NĐ-CP). Mức tiền bản quyền chính thức phải do đơn vị có thẩm quyền xác nhận trực tiếp theo hồ sơ thực tế của cơ sở.",
        ),
        (
            "faq-05-khi-nao-can-giay-uy-quyen",
            "Quy trình 5 bước",
            "Chủ quán có bắt buộc phải ký Giấy ủy quyền cho TuneRight không?",
            "Không bắt buộc. Ở Bước 4, chủ quán hoàn toàn có thể chọn phương án Tự nộp hồ sơ có hướng dẫn chi tiết từ TuneRight. Giấy ủy quyền hợp lệ theo Bộ luật Dân sự 2015 chỉ cần thiết khi chủ quán chủ động yêu cầu TuneRight đại diện nộp hồ sơ thay, và chủ quán luôn có quyền thu hồi ủy quyền bất cứ lúc nào (Điều 569 BLDS 2015).",
        ),
        (
            "faq-06-nhac-nen-va-live-acoustic-khac-nhau-gi",
            "Live Acoustic",
            "Quán vừa mở nhạc nền hằng ngày vừa tổ chức đêm nhạc Acoustic cuối tuần thì xử lý thế nào?",
            "Hai hình thức này được phân tách rõ ràng: nhạc nền liên quan đến bản ghi âm công bố (quyền tác giả + quyền liên quan theo khung diện tích), trong khi đêm nhạc Acoustic liên quan đến quyền biểu diễn tác phẩm trực tiếp trước công chúng (cần kê khai danh sách tác phẩm Setlist, thời lượng, tần suất). Bạn có thể chọn đồng thời cả hai trong Biểu mẫu sàng lọc miễn phí để nhận checklist đầy đủ.",
        ),
        (
            "faq-07-nhac-no-copyright-youtube-co-an-toan-khong",
            "Spotify/YouTube cá nhân vs thương mại",
            "Phát các playlist gắn tiêu đề 'No Copyright' trên YouTube có chắc chắn miễn phí bản quyền cho quán không?",
            "Không phải lúc nào cũng vậy. Nhiều video ghi 'No Copyright' chỉ miễn bản quyền cho người làm video phi thương mại hoặc dùng giấy phép Creative Commons có điều khoản CC-NC (Non-Commercial — không dùng cho mục đích thương mại). Chủ quán nên kiểm tra rõ điều khoản thương mại hoặc chứng nhận của kho nhạc trước khi sử dụng.",
        ),
        (
            "faq-08-chinh-sach-hoan-phi-dich-vu-nhu-the-nao",
            "Quy trình 5 bước",
            "Nếu chủ quán thay đổi kế hoạch giữa chừng thì phí dịch vụ TuneRight có được hoàn lại không?",
            "Có, theo chính sách minh bạch 3 mốc: hủy trước khi hồ sơ chuyển sang Bước 3 được hoàn 100% phí dịch vụ; hủy trong Bước 3 hoặc Bước 4 được hoàn 50% (hoặc đối trừ phần đã bàn giao có bảng kê rõ); sau khi hoàn tất bàn giao Bước 5 không áp dụng hoàn phí.",
        ),
        (
            "faq-09-du-lieu-giay-to-quan-duoc-bao-ve-ra-sao",
            "Hai lớp quyền Tác giả & Liên quan",
            "Thông tin liên hệ, Giấy ĐKKD và Giấy ủy quyền tải lên TuneRight được bảo mật thế nào?",
            "Toàn bộ dữ liệu cá nhân và tài liệu pháp lý được tách kho lưu trữ mã hóa AES-256-GCM, không truy cập công khai, chỉ cấp liên kết tải ngắn hạn tối đa 5 phút cho đúng chủ quán và nhân sự Pháp lý/Vận hành được phân công (nhân sự Kinh doanh, Tài chính và CSKH bị chặn truy cập tài liệu CCCD/ĐKKD/POA). Chủ quán có đầy đủ 6 nhóm quyền dữ liệu cá nhân theo Luật 91/2025/QH15 tại Trung tâm Quyền Dữ liệu.",
        ),
        (
            "faq-10-tra-cuu-ho-so-khong-can-dang-nhap-co-lo-thong-tin-khong",
            "Quy trình 5 bước",
            "Trang Tra cứu nhanh hồ sơ theo mã TR-YYYYMM-XXXX có làm lộ thông tin quán không?",
            "Không. Tra cứu nhanh yêu cầu khớp Mã hồ sơ và 4 số cuối SĐT (hoặc email) được kiểm tra qua chỉ mục băm bảo mật, và chỉ trả về 5 thông tin trạng thái tổng quan (mã hồ sơ, tên gói, bước hiện tại, nhãn tiến độ, ngày cập nhật) — tuyệt đối không hiển thị họ tên, SĐT, email, địa chỉ, số tiền hay tên tệp đính kèm.",
        ),
    ]
    return [
        {
            "slug": slug,
            "article_type": "FAQ",
            "topic": topic,
            "title_vi": question,
            "summary_vi": answer,
            "content_md": answer,
            "display_order": idx + 1,
        }
        for idx, (slug, topic, question, answer) in enumerate(faqs)
    ]


def _build_legal_pages() -> list[dict[str, Any]]:
    ph = OWNER_PLACEHOLDERS
    effective = date(2026, 12, 2)
    return [
        {
            "slug": "gioi-han-vai-tro",
            "title_vi": "Tuyên bố Minh bạch Vai trò Trung gian & Phân định Trách nhiệm",
            "version": "v1.0",
            "effective_date": effective,
            "content_md": """# Tuyên bố Minh bạch Vai trò Trung gian & Phân định Trách nhiệm

## 1. Bản chất hoạt động của TuneRight
TuneRight là nền tảng dịch vụ trung gian hỗ trợ quy trình bản quyền âm nhạc cho cơ sở kinh doanh dịch vụ ăn uống (cà phê, trà sữa, pub/lounge, nhà hàng) và không gian biểu diễn Acoustic nhỏ đến vừa tại Việt Nam. TuneRight hỗ trợ chủ cơ sở hiểu rõ nhu cầu sử dụng nhạc, chuẩn bị danh mục tài liệu, dự toán chi phí mang tính tham khảo và kết nối đúng chủ thể quyền hoặc tổ chức đại diện tập thể quyền có thẩm quyền.

## 2. Những việc TuneRight KHÔNG thực hiện
- **KHÔNG** phải là chủ sở hữu quyền tác giả, quyền liên quan đối với bất kỳ tác phẩm âm nhạc hay bản ghi âm nào.
- **KHÔNG** phải là tổ chức đại diện tập thể quyền tác giả, quyền liên quan (như VCPMC, RIAV...).
- **KHÔNG** tự bán quyền sử dụng âm nhạc, **KHÔNG** tự cấp giấy phép sử dụng âm nhạc và **KHÔNG** ấn định mức tiền bản quyền chính thức.
- **KHÔNG** thu hộ tiền bản quyền âm nhạc vào tài khoản doanh thu của TuneRight (khách hàng thanh toán tiền bản quyền trực tiếp cho chủ thể quyền hoặc tổ chức quản lý quyền theo thỏa thuận/thông báo chính thức của đơn vị đó).
- **KHÔNG** cam kết đảm bảo chắc chắn kết quả cấp phép hay thay thế ý kiến tư vấn pháp lý chính thức của luật sư/cơ quan nhà nước.

## 3. Bảng Phân định Trách nhiệm Minh bạch

| Hạng mục công việc | TuneRight thực hiện | Chủ thể quyền / Tổ chức có thẩm quyền (VCPMC, RIAV...) | Chủ quán / Ban tổ chức Acoustic |
| :--- | :--- | :--- | :--- |
| Sàng lọc nhu cầu & lập checklist hồ sơ ban đầu | **Thực hiện (Miễn phí)** | Không trực tiếp tham gia | Cung cấp thông tin trung thực về cơ sở & cách dùng nhạc |
| Tính mức tiền bản quyền chính thức & ra thông báo phí | Chỉ cung cấp **công cụ dự toán tham khảo** | **Quyết định & xác nhận chính thức** | Kiểm tra, xác nhận phạm vi sử dụng với đơn vị có thẩm quyền |
| Ký kết thỏa thuận / Cấp giấy phép sử dụng âm nhạc | Hỗ trợ hướng dẫn hồ sơ; **chỉ nộp thay khi có Giấy ủy quyền hợp lệ** | **Thẩm định & cấp phép / xác nhận quyền sử dụng** | Ký kết trực tiếp hoặc ủy quyền hợp lệ bằng văn bản |
| Thanh toán tiền bản quyền âm nhạc | **Không thu vào doanh thu TuneRight** | Tiếp nhận tiền bản quyền theo quy định | **Thanh toán trực tiếp** cho đơn vị có thẩm quyền |
| Phí dịch vụ hỗ trợ quy trình (300k–500k/năm; 500k–1,5tr/show) | Thu phí dịch vụ minh bạch kèm biên nhận | Không liên quan | Thanh toán phí dịch vụ hỗ trợ theo thỏa thuận với TuneRight |""",
        },
        {
            "slug": "dieu-kien-giao-dich",
            "title_vi": "Điều kiện Giao dịch Chung",
            "version": "v1.0",
            "effective_date": effective,
            "content_md": f"""# Điều kiện Giao dịch Chung

## 1. Phạm vi áp dụng
Điều kiện Giao dịch Chung này điều chỉnh quan hệ cung ứng dịch vụ hỗ trợ quy trình giữa `{ph["legal_entity_name"]}` ("TuneRight") và khách hàng ("Chủ quán / Ban tổ chức") khi sử dụng website `{ph["official_domain"]}`.

## 2. Quy trình đặt và cung ứng dịch vụ 5 bước
- **Bước 1 (Tiếp nhận):** Khách hàng gửi Biểu mẫu sàng lọc miễn phí, nhận Bản tóm tắt sơ bộ; hai bên trao đổi làm rõ nhu cầu và xác nhận chọn gói dịch vụ trả phí (Nhạc nền hoặc Acoustic) cùng phiếu phí dịch vụ.
- **Bước 2 (Xác định trường hợp):** TuneRight rà soát loại hình sử dụng nhạc (bản ghi âm nền, biểu diễn trực tiếp, kho nhạc thương mại) và chốt phương án xử lý hồ sơ.
- **Bước 3 (Kết nối đầu mối):** TuneRight xác định danh sách đầu mối có thẩm quyền tương ứng và ban hành checklist hồ sơ chính thức.
- **Bước 4 (Hỗ trợ hồ sơ):** TuneRight hướng dẫn khách hàng hoàn thiện và tự nộp hồ sơ; trường hợp khách hàng đề nghị TuneRight đại diện nộp thay, hai bên bắt buộc xác lập **Giấy ủy quyền / Hợp đồng ủy quyền hợp lệ** theo Bộ luật Dân sự 2015.
- **Bước 5 (Theo dõi, Bàn giao & Đồng hành):** TuneRight cập nhật tiến độ trên Cổng Khách hàng, bàn giao phản hồi/biên nhận từ đơn vị có thẩm quyền và kích hoạt lịch nhắc gia hạn (nếu áp dụng).

## 3. Phạm vi địa lý cung cấp dịch vụ
Giai đoạn đầu tập trung hỗ trợ trực tiếp và trực tuyến cho các cơ sở tại **TP. Hồ Chí Minh**, đồng thời hỗ trợ sàng lọc và hướng dẫn hồ sơ trực tuyến cho cơ sở tại các tỉnh/thành phố khác trên toàn quốc.

## 4. Quyền và nghĩa vụ của Khách hàng
- Cung cấp chính xác, đầy đủ và hợp pháp các thông tin về diện tích, loại hình kinh doanh, nguồn phát nhạc, danh mục bài hát biểu diễn và giấy tờ pháp lý cơ sở.
- Tự chịu trách nhiệm đối với tính trung thực của tài liệu cung cấp và việc thanh toán trực tiếp tiền bản quyền cho đơn vị có thẩm quyền đúng thời hạn.
- Được theo dõi minh bạch tiến độ 5 bước, yêu cầu giải thích rõ từng hạng mục hồ sơ và thực thi đầy đủ các quyền bảo vệ dữ liệu cá nhân theo Luật 91/2025/QH15.

## 5. Giới hạn trách nhiệm & Bất khả kháng
- TuneRight chịu trách nhiệm đối với chất lượng, tiến độ và tính bảo mật của các hạng mục hỗ trợ quy trình trong phạm vi dịch vụ đã cam kết. Mức bồi thường tối đa (nếu phát sinh lỗi trực tiếp từ phía TuneRight, trừ trường hợp cố ý vi phạm pháp luật) không vượt quá **100% giá trị phí dịch vụ hỗ trợ** mà khách hàng đã thanh toán cho hồ sơ đó.
- TuneRight không chịu trách nhiệm đối với thời gian xử lý nội bộ của cơ quan nhà nước/tổ chức quản lý quyền, thay đổi chính sách biểu mức của cơ quan có thẩm quyền, hoặc việc khách hàng cung cấp thông tin không trung thực hay tự ý phát nhạc vượt phạm vi đã kê khai.

## 6. Tiếp nhận khiếu nại & Giải quyết tranh chấp
- Mọi khiếu nại được gửi qua email `{ph["support_email"]}` hoặc hotline `{ph["hotline"]}`. TuneRight xác nhận tiếp nhận trong vòng **02 ngày làm việc** và phản hồi phương án giải quyết trong vòng **07 ngày làm việc**.
- Tranh chấp phát sinh ưu tiên giải quyết bằng thương lượng, hòa giải; trường hợp không đạt thỏa thuận, một trong hai bên có quyền đưa vụ việc ra Tòa án nhân dân có thẩm quyền tại TP. Hồ Chí Minh giải quyết theo pháp luật Việt Nam.""",
        },
        {
            "slug": "chinh-sach-phi-va-hoan-tien",
            "title_vi": "Chính sách Phí Dịch vụ, Thanh toán & Hoàn/Hủy",
            "version": "v1.0",
            "effective_date": effective,
            "content_md": f"""# Chính sách Phí Dịch vụ, Thanh toán & Hoàn/Hủy

## 1. Nguyên tắc tách bạch tài chính bắt buộc
- Toàn bộ mức phí công bố dưới đây **CHỈ là phí dịch vụ hỗ trợ quy trình của TuneRight**, **KHÔNG bao gồm tiền bản quyền âm nhạc**.
- Tình trạng thuế giá trị gia tăng (GTGT): `{ph["vat_status_note"]}`.

## 2. Bảng Khung Phí Dịch vụ Thử nghiệm
- **Sàng lọc nhu cầu ban đầu:** `0 VNĐ` (Miễn phí).
- **Hỗ trợ trường hợp sử dụng nhạc nền:** `300.000 – 500.000 VNĐ / quán / năm` (mức cụ thể xác nhận trên Phiếu phí dịch vụ theo quy mô và độ phức tạp hồ sơ trước khi khách hàng thanh toán).
- **Hỗ trợ chương trình Acoustic / đêm nhạc nhỏ:** `500.000 – 1.500.000 VNĐ / show` (tùy quy mô chương trình và số lượng tác phẩm kê khai).

## 3. Phương thức thanh toán phí dịch vụ
- Khách hàng chỉ thanh toán phí dịch vụ sau khi nhận được Phiếu phí dịch vụ điện tử có mã hồ sơ trên Cổng Khách hàng.
- Hình thức chấp nhận: Chuyển khoản ngân hàng theo mã VietQR / Cổng thanh toán tích hợp (VNPay/VietQR) vào tài khoản chính thức của chủ sở hữu website: `{ph["bank_account_info"]}` *(lưu ý: ở bản Staging Demo, mọi nút thanh toán chỉ là Adapter mô phỏng, không trừ tiền thật)*.
- Biên nhận phí dịch vụ điện tử được phát hành ngay sau khi thanh toán được xác nhận thành công.

## 4. Chính sách Hủy dịch vụ & Hoàn phí dịch vụ theo Mốc 5 Bước

| Thời điểm khách hàng yêu cầu hủy dịch vụ | Tỷ lệ hoàn phí dịch vụ TuneRight | Cơ chế xử lý & Thời hạn hoàn tiền |
| :--- | :---: | :--- |
| **Trước khi hồ sơ chuyển sang Bước 3** *(chưa lập hồ sơ chính thức & chưa kết nối đầu mối có thẩm quyền)* | **Hoàn 100%** phí dịch vụ đã thanh toán | Hoàn chuyển khoản về đúng tài khoản đã thanh toán trong vòng **05–07 ngày làm việc**. |
| **Trong quá trình thực hiện Bước 3 hoặc Bước 4** *(đã lập hồ sơ, đối chiếu danh mục hoặc đã liên hệ đầu mối có thẩm quyền)* | **Hoàn 50%** phí dịch vụ *(hoặc đối trừ theo hạng mục công việc thực tế đã bàn giao)* | Bộ phận Tài chính xác nhận biên bản đối chiếu khối lượng đã bàn giao và hoàn phần chênh lệch trong vòng **05–07 ngày làm việc**. |
| **Sau khi đã hoàn tất bàn giao Bước 5** | **Không áp dụng hoàn phí (0%)** | Dịch vụ hỗ trợ quy trình đã hoàn thành đầy đủ nghĩa vụ bàn giao theo thỏa thuận. |

- **Trường hợp đặc biệt:** Nếu hồ sơ bị tạm dừng hoặc không thể tiếp tục do lỗi hoàn toàn từ phía TuneRight, TuneRight hoàn **100%** phí dịch vụ đã thu cho hồ sơ đó.""",
        },
        {
            "slug": "chinh-sach-bao-ve-du-lieu",
            "title_vi": "Chính sách Bảo vệ Dữ liệu Cá nhân (Tuân thủ Luật 91/2025/QH15)",
            "version": "v1.0",
            "effective_date": effective,
            "content_md": f"""# Chính sách Bảo vệ Dữ liệu Cá nhân

*Chính sách này được ban hành và áp dụng theo **Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15** (hiệu lực từ 01/01/2026) và **Nghị định 53/2022/NĐ-CP**.*

## 1. Bên Kiểm soát & Xử lý Dữ liệu Cá nhân
- Đơn vị vận hành: `{ph["legal_entity_name"]}`.
- Địa chỉ: `{ph["headquarters_address"]}`.
- Đầu mối phụ trách Bảo vệ Dữ liệu Cá nhân (DPO / Pháp lý): `{ph["dpo_email"]}`.

## 2. Loại Dữ liệu Cá nhân được Thu thập
- **Dữ liệu cá nhân cơ bản (C3):** Họ tên chủ quán/người liên hệ, số điện thoại/Zalo, địa chỉ email, tên và địa chỉ cơ sở kinh doanh, thông tin đăng nhập tài khoản, lịch sử đồng ý (Consent) và nhật ký truy cập kỹ thuật.
- **Dữ liệu cá nhân nhạy cảm & tài liệu pháp lý (C4 — chỉ thu thập khi khách hàng tự nguyện tải lên để làm hồ sơ Bước 4 hoặc thanh toán):** Bản chụp Giấy ĐKKD/Hộ kinh doanh, thông tin định danh trên CCCD/Giấy ủy quyền có chữ ký, biên lai chuyển khoản phí dịch vụ.

## 3. Mục đích Xử lý Dữ liệu & Cam kết Không Mua bán Dữ liệu
- Sàng lọc nhu cầu sử dụng âm nhạc, xuất bản tóm tắt sơ bộ và checklist hồ sơ;
- Liên hệ tư vấn qua Zalo/Email/Điện thoại theo đúng kênh khách hàng lựa chọn;
- Lập, rà soát và (khi có Giấy ủy quyền hợp lệ) nộp hồ sơ thủ tục đến đúng tổ chức đại diện tập thể quyền/chủ thể quyền có thẩm quyền;
- Phát hành phiếu phí dịch vụ, biên nhận, nhắc lịch gia hạn và thực hiện nghĩa vụ lưu trữ nhật ký theo pháp luật.
- **Cam kết tuyệt đối:** TuneRight **KHÔNG** mua bán, cho thuê hoặc chia sẻ dữ liệu cá nhân của khách hàng cho bên thứ ba vì mục đích thương mại dưới mọi hình thức.

## 4. Nguyên tắc Sự đồng ý (Consent Opt-in)
- Mọi hoạt động thu thập và xử lý dữ liệu đều dựa trên sự đồng ý **tự nguyện, rõ ràng, cụ thể** (tick chọn chủ động trên giao diện — **KHÔNG** dùng ô chọn sẵn). Theo Luật 91/2025/QH15, **sự im lặng hoặc không phản hồi KHÔNG được coi là sự đồng ý**.
- Sự đồng ý cho mục đích *tư vấn & thực hiện dịch vụ* được tách biệt hoàn toàn với sự đồng ý *nhận bản tin cập nhật*. Quý khách có quyền rút lại sự đồng ý bất cứ lúc nào.

## 5. Tổ chức, Cá nhân được Tiếp cận Dữ liệu
- Nhân sự nội bộ TuneRight theo phân quyền chặt chẽ (*Least Privilege* — chỉ bộ phận Pháp lý/Vận hành được phân công mới tiếp cận tài liệu ủy quyền; nhân sự Kinh doanh/CSKH/Tài chính không được phép xem ảnh CCCD hay Giấy ủy quyền);
- Chủ thể quyền hoặc tổ chức đại diện tập thể quyền có thẩm quyền (VCPMC, RIAV...) **CHỈ KHI** khách hàng yêu cầu kết nối hoặc đã ký Giấy ủy quyền hợp lệ;
- Nhà cung cấp hạ tầng có hợp đồng bảo mật ràng buộc hoặc cơ quan nhà nước có thẩm quyền khi có yêu cầu hợp pháp bằng văn bản.

## 6. Biện pháp Bảo vệ Kỹ thuật & Chuyển Dữ liệu Xuyên biên giới
- Mã hóa đường truyền (TLS 1.3) và lưu trữ tách kho mã hóa **AES-256-GCM**, khóa công khai truy cập tài liệu (chỉ cấp Signed URL sống ≤ 5 phút), xác thực đa yếu tố (MFA TOTP) cho nhân sự nhạy cảm, tắt bộ nhớ đệm CDN (`Cache-Control: no-store`) cho toàn bộ dữ liệu cá nhân.
- **Data Residency tại Việt Nam:** Ở giai đoạn vận hành thực tế (Production), TuneRight ưu tiên đặt kho PII và tài liệu hồ sơ tại Trung tâm dữ liệu tại Việt Nam (Viettel IDC / VNPT Cloud / FPT Cloud) theo Điều 26 Nghị định 53/2022/NĐ-CP; nếu có luồng chuyển dữ liệu ra nước ngoài sẽ lập và nộp Hồ sơ Đánh giá tác động gửi Cục A05 (Bộ Công an) theo đúng Luật 91/2025/QH15.

## 7. Thời hạn Lưu giữ Dữ liệu
- Tài liệu hồ sơ nhạy cảm (CCCD, Giấy ĐKKD, Giấy ủy quyền): lưu tối đa **12 tháng** sau khi hoàn tất Bước 5 hoặc hết hạn ủy quyền.
- Nhật ký hệ thống & dữ liệu giao dịch theo Điều 26 Nghị định 53/2022/NĐ-CP: lưu tối thiểu **24 tháng**.
- Chứng từ phí dịch vụ kế toán: lưu **05–10 năm** theo Luật Kế toán Việt Nam.

## 8. Sáu Nhóm Quyền của Chủ thể Dữ liệu (Điều 4 Luật 91/2025/QH15)
Quý khách có đầy đủ 6 nhóm quyền: *(1) Quyền được biết*, *(2) Quyền đồng ý, không đồng ý hoặc rút lại sự đồng ý*, *(3) Quyền truy cập để xem và chỉnh sửa dữ liệu*, *(4) Quyền yêu cầu cung cấp, xóa, hạn chế hoặc phản đối xử lý dữ liệu*, *(5) Quyền khiếu nại, tố cáo, khởi kiện và yêu cầu bồi thường thiệt hại*, và *(6) Quyền yêu cầu cơ quan có thẩm quyền áp dụng biện pháp bảo vệ*.
- **Cách thực thi:** Truy cập trực tiếp **Trung tâm Quyền Dữ liệu (`/khach-hang/quyen-du-lieu`)** sau khi đăng nhập hoặc gửi yêu cầu tới `{ph["dpo_email"]}`. Thời hạn xử lý thông thường trong vòng **72 giờ**.

## 9. Thông báo Sự cố Vi phạm Dữ liệu Cá nhân (Điều 23 Luật 91/2025/QH15)
Khi phát hiện sự cố vi phạm dữ liệu cá nhân, TuneRight cam kết thông báo cho **Cục An ninh mạng và phòng, chống tội phạm sử dụng công nghệ cao — Bộ Công an (Cục A05)** chậm nhất **72 giờ** kể từ thời điểm phát hiện và thông báo kịp thời tới khách hàng bị ảnh hưởng.""",
        },
        {
            "slug": "thong-tin-chu-so-huu",
            "title_vi": "Thông tin Chủ sở hữu Website & Kênh Tiếp nhận Liên hệ",
            "version": "v1.0",
            "effective_date": effective,
            "content_md": f"""# Thông tin Chủ sở hữu Website & Kênh Tiếp nhận Liên hệ

*(Công bố theo Điều 29 Nghị định 52/2013/NĐ-CP. Các trường có thẻ `[CHỜ CẬP NHẬT TRƯỚC GO-LIVE]` bắt buộc điền thông tin pháp nhân thật ở Pha 6 trước khi thực hiện thủ tục Thông báo `online.gov.vn`.)*

- **Tên đơn vị sở hữu Website:** `{ph["legal_entity_name"]}`
- **Giấy chứng nhận ĐKKD / Mã số doanh nghiệp / MST:** `{ph["business_registration_no"]}`
- **Người đại diện theo pháp luật / Người chịu trách nhiệm nội dung:** `{ph["legal_representative"]}`
- **Địa chỉ trụ sở chính:** `{ph["headquarters_address"]}`
- **Hotline hỗ trợ khách hàng:** `{ph["hotline"]}`
- **Kênh Zalo Tư vấn chính thức:** `{ph["zalo_url"]}`
- **Email liên hệ & tiếp nhận khiếu nại:** `{ph["support_email"]}`
- **Email đầu mối Bảo vệ Dữ liệu Cá nhân (DPO):** `{ph["dpo_email"]}`
- **Tên miền Website chính thức:** `{ph["official_domain"]}`
- **Tình trạng Thông báo Bộ Công Thương:** `{ph["moit_badge_status"]}`""",
        },
    ]


def seed_reference_data(db: DatabaseManager) -> dict[str, int]:
    """Idempotently seed C1 reference config, packages, knowledge articles, FAQs, and 5 legal pages."""
    counts = {
        "base_salary_configs": 0,
        "service_packages": 0,
        "knowledge_articles": 0,
        "legal_pages": 0,
    }
    with db.core_session() as session:
        # 1. Base Salary Configs (ND 73/2024 historical + ND 161/2026 active default 2.530.000 VND)
        existing_salaries = session.execute(select(BaseSalaryConfig)).scalars().all()
        if not existing_salaries:
            session.add(
                BaseSalaryConfig(
                    id="20000000-0000-4000-8000-000000000001",
                    amount_vnd=2_340_000,
                    decree_ref="Nghị định 73/2024/NĐ-CP",
                    effective_from=date(2024, 7, 1),
                    effective_to=date(2026, 6, 30),
                    is_active=False,
                )
            )
            session.add(
                BaseSalaryConfig(
                    id="20000000-0000-4000-8000-000000000002",
                    amount_vnd=2_530_000,
                    decree_ref="Nghị định 161/2026/NĐ-CP",
                    effective_from=date(2026, 7, 1),
                    effective_to=None,
                    is_active=True,
                )
            )
            counts["base_salary_configs"] = 2

        # 2. 3 Service Packages
        for pkg_code, pkg in DEFAULT_SERVICE_PACKAGES.items():
            if session.get(ServicePackage, pkg_code) is None:
                session.add(
                    ServicePackage(
                        code=str(pkg["code"]),
                        name_vi=str(pkg["name_vi"]),
                        description_vi=str(pkg["description_vi"]),
                        fee_min_vnd=int(pkg["fee_min_vnd"]),
                        fee_max_vnd=int(pkg["fee_max_vnd"]),
                        billing_unit=str(pkg["billing_unit"]),
                        is_active=bool(pkg["is_active"]),
                    )
                )
                counts["service_packages"] += 1

        # 3. 4 Articles + 10 FAQs
        for item in _build_knowledge_articles() + _build_faq_items():
            exists = session.execute(
                select(KnowledgeArticle.id).where(KnowledgeArticle.slug == item["slug"])
            ).scalar_one_or_none()
            if exists is None:
                session.add(KnowledgeArticle(**item))
                counts["knowledge_articles"] += 1

        # 4. 5 Mandatory Legal Pages
        for page in _build_legal_pages():
            exists = session.execute(
                select(LegalPage.id).where(LegalPage.slug == page["slug"])
            ).scalar_one_or_none()
            if exists is None:
                session.add(LegalPage(**page))
                counts["legal_pages"] += 1

        try:
            session.commit()
        except IntegrityError:
            session.rollback()
    return counts


def seed_demo_data(
    db: DatabaseManager,
    *,
    kms: KmsAdapter,
    blind_hasher: BlindIndexHasher,
    audit_writer: AuditLogWriter,
    app_env: str,
    local_vault_dir: str = "./.local_vault",
    storage_backend: StorageBackend | None = None,
    demo_password: str | None = None,
    demo_totp_secret: str | None = None,
) -> dict[str, Any]:
    """Seed illustrative demo accounts & cases ONLY in local/staging (NEVER in production).

    On internet-exposed staging, requires explicit non-default DEMO_SEED_PASSWORD and
    DEMO_MFA_BASE32_SECRET env vars (AUTH-05) and persists POA blobs via the active
    StorageBackend instead of writing directly to a read-only local disk (IF-05).
    """
    env_lower = app_env.lower()
    if env_lower == "production":
        return {"skipped": True, "reason": "demo_seed_forbidden_in_production"}

    env_pwd = (demo_password or os.getenv("DEMO_SEED_PASSWORD") or "").strip()
    env_totp = (demo_totp_secret or os.getenv("DEMO_MFA_BASE32_SECRET") or "").strip()

    if env_lower == "staging":
        if (
            not env_pwd
            or env_pwd == DEMO_DEFAULT_PASSWORD_LOCAL
            or not env_totp
            or env_totp == DEMO_DEFAULT_TOTP_BASE32
        ):
            return {"skipped": True, "reason": "staging_requires_explicit_demo_credentials"}
        pwd = env_pwd
        totp_secret = env_totp
    else:
        pwd = env_pwd or DEMO_DEFAULT_PASSWORD_LOCAL
        totp_secret = env_totp or DEMO_DEFAULT_TOTP_BASE32

    created_users = 0

    # 1. Seed Demo Users in Store 2 (pii_vault)
    with db.pii_session() as pii_sess:
        for email, role, _label in DEMO_ACCOUNTS_SPEC:
            email_hmac = blind_hasher.hash_email(email)
            existing = pii_sess.execute(
                select(User).where(User.email_hmac == email_hmac)
            ).scalar_one_or_none()
            if existing is not None:
                continue

            uid = _USER_IDS[email]
            dek = EnvelopeCipher.generate_dek()
            key_ver, wrapped_dek = kms.wrap_key(dek, uid.encode("utf-8"))
            email_enc = EnvelopeCipher.encrypt_field(
                dek, email, EnvelopeCipher.build_aad("users", uid, "email"), key_ver
            )
            mfa_enforced = role in MFA_ENFORCED_ROLES
            mfa_secret_enc: str | None = None
            mfa_enabled = False
            if mfa_enforced:
                mfa_secret_enc = EnvelopeCipher.encrypt_field(
                    dek,
                    totp_secret,
                    EnvelopeCipher.build_aad("users", uid, "mfa_secret"),
                    key_ver,
                )
                mfa_enabled = True

            pii_sess.add(
                User(
                    id=uid,
                    email_enc=email_enc,
                    email_hmac=email_hmac,
                    password_hash=_hash_password_for_seed(pwd),
                    role=role,
                    is_active=True,
                    mfa_enabled=mfa_enabled,
                    mfa_enforced=mfa_enforced,
                    mfa_secret_enc=mfa_secret_enc,
                    key_version=key_ver,
                    wrapped_dek=wrapped_dek,
                )
            )
            created_users += 1
        try:
            pii_sess.commit()
        except IntegrityError:
            pii_sess.rollback()

    # 2. Seed Illustrative Cases, POA, Invoice, Setlist, Open Lead
    case1_id = "30000000-0000-4000-8000-000000000001"
    case2_id = "30000000-0000-4000-8000-000000000002"
    case3_id = "30000000-0000-4000-8000-000000000003"
    lead1_id = "40000000-0000-4000-8000-000000000001"
    lead2_id = "40000000-0000-4000-8000-000000000002"
    lead3_id = "40000000-0000-4000-8000-000000000003"
    lead4_id = "40000000-0000-4000-8000-000000000004"
    poa1_doc_id = "50000000-0000-4000-8000-000000000001"
    poa1_id = "60000000-0000-4000-8000-000000000001"
    inv1_id = "70000000-0000-4000-8000-000000000001"

    client1_id = _USER_IDS["client.demo@tuneright.local"]
    client2_id = _USER_IDS["client2.demo@tuneright.local"]
    sales_id = _USER_IDS["sales.demo@tuneright.local"]
    ops1_id = _USER_IDS["ops.demo@tuneright.local"]
    ops2_id = _USER_IDS["ops2.demo@tuneright.local"]
    active_salary_id = "20000000-0000-4000-8000-000000000002"

    created_cases = 0
    with db.core_session() as core_sess:
        if core_sess.get(Case, case1_id) is None:
            # Leads
            core_sess.add_all(
                [
                    TriageLead(
                        id=lead1_id,
                        case_code="TR-202612-0001",
                        owner_user_id=client1_id,
                        venue_type="CAFE_BEVERAGE",
                        region_code="HN_HCMC",
                        district_city="Quận 3, TP.HCM",
                        area_sqm=40.0,
                        usage_modes_json=["BGM_RECORDED"],
                        music_sources_json=["SPOTIFY_PERSONAL"],
                        support_preference="EXPLORE_POA_REPRESENTATIVE",
                        preferred_channel="ZALO",
                        triage_summary_json={
                            "headline_vi": "Tình huống minh họa: Quán cà phê 40 m² sử dụng nhạc nền từ bản ghi âm"
                        },
                        checklist_json=[
                            {"item_code": "DOC_DKKD", "title_vi": "Bản sao Giấy ĐKKD / Hộ kinh doanh", "is_required": True},
                            {"item_code": "DOC_FLOOR", "title_vi": "Thông tin diện tích / sơ đồ mặt bằng quán", "is_required": True},
                            {"item_code": "DOC_POA", "title_vi": "Giấy ủy quyền hợp lệ theo BLDS 2015 (nếu nhờ nộp thay)", "is_required": False},
                        ],
                        recommended_authorities_json=[
                            {"code": "VCPMC", "name_vi": "VCPMC — Quyền tác giả"},
                            {"code": "RIAV", "name_vi": "RIAV / Hãng thu âm — Quyền liên quan bản ghi âm"},
                        ],
                        recommended_package_code="PKG_BGM_YEARLY",
                        status="CONVERTED_TO_CASE",
                        assigned_sales_id=sales_id,
                    ),
                    TriageLead(
                        id=lead2_id,
                        case_code="TR-202612-0002",
                        owner_user_id=client1_id,
                        venue_type="ACOUSTIC_SPACE",
                        region_code="HN_HCMC",
                        district_city="Quận Phú Nhuận, TP.HCM",
                        area_sqm=65.0,
                        usage_modes_json=["LIVE_ACOUSTIC"],
                        music_sources_json=["LIVE_BAND"],
                        acoustic_frequency="2 đêm/tháng",
                        support_preference="GUIDED_SELF_SUBMIT",
                        preferred_channel="ZALO",
                        triage_summary_json={
                            "headline_vi": "Tình huống minh họa: Không gian Acoustic nhỏ tổ chức 2 đêm/tháng"
                        },
                        checklist_json=[
                            {"item_code": "DOC_SETLIST", "title_vi": "Danh mục tác phẩm dự kiến trình diễn (Setlist)", "is_required": True},
                            {"item_code": "DOC_DKKD", "title_vi": "Giấy ĐKKD / Thông tin ban tổ chức", "is_required": True},
                        ],
                        recommended_authorities_json=[
                            {"code": "VCPMC", "name_vi": "VCPMC / Tác giả — Quyền biểu diễn trước công chúng"},
                        ],
                        recommended_package_code="PKG_ACOUSTIC_SHOW",
                        status="CONVERTED_TO_CASE",
                        assigned_sales_id=sales_id,
                    ),
                    TriageLead(
                        id=lead3_id,
                        case_code="TR-202612-0003",
                        owner_user_id=client2_id,
                        venue_type="CAFE_BEVERAGE",
                        region_code="HN_HCMC",
                        district_city="Quận 1, TP.HCM",
                        area_sqm=25.0,
                        usage_modes_json=["BGM_RECORDED"],
                        music_sources_json=["YOUTUBE_PERSONAL"],
                        support_preference="GUIDED_SELF_SUBMIT",
                        preferred_channel="ZALO",
                        triage_summary_json={
                            "headline_vi": "Tình huống minh họa: Quán trà sữa 25 m² phát nhạc nền"
                        },
                        checklist_json=[],
                        recommended_authorities_json=[],
                        recommended_package_code="PKG_BGM_YEARLY",
                        status="CONVERTED_TO_CASE",
                        assigned_sales_id=sales_id,
                    ),
                    TriageLead(
                        id=lead4_id,
                        case_code="TR-202612-0004",
                        owner_user_id=None,
                        venue_type="RESTAURANT_LOUNGE",
                        region_code="URBAN_1",
                        district_city="Quận Hải Châu, Đà Nẵng",
                        area_sqm=95.0,
                        usage_modes_json=["BGM_RECORDED", "COMMERCIAL_STOCK_CC"],
                        music_sources_json=["YOUTUBE_PERSONAL", "COMMERCIAL_STOCK"],
                        support_preference="GUIDED_SELF_SUBMIT",
                        preferred_channel="ZALO",
                        triage_summary_json={
                            "headline_vi": "Tình huống minh họa: Nhà hàng 95 m² cần rà soát nhạc nền & kho nhạc thương mại"
                        },
                        checklist_json=[
                            {"item_code": "DOC_DKKD", "title_vi": "Giấy ĐKKD cơ sở", "is_required": True},
                            {"item_code": "DOC_STOCK_CERT", "title_vi": "Chứng nhận giải tỏa thương mại của kho nhạc đang dùng", "is_required": True},
                        ],
                        recommended_authorities_json=[
                            {"code": "VCPMC", "name_vi": "VCPMC — Quyền tác giả"},
                        ],
                        recommended_package_code="PKG_BGM_YEARLY",
                        status="SCREENING_SUBMITTED",
                        assigned_sales_id=sales_id,
                    ),
                ]
            )
            core_sess.flush()

            # Cases
            core_sess.add_all(
                [
                    Case(
                        id=case1_id,
                        case_code="TR-202612-0001",
                        lead_id=lead1_id,
                        owner_user_id=client1_id,
                        package_code="PKG_BGM_YEARLY",
                        current_status=CaseStatus.STEP_3_MAPPED.value,
                        step_number=3,
                        is_representative_submission=False,
                        assigned_sales_id=sales_id,
                        assigned_operator_id=ops1_id,
                    ),
                    Case(
                        id=case2_id,
                        case_code="TR-202612-0002",
                        lead_id=lead2_id,
                        owner_user_id=client1_id,
                        package_code="PKG_ACOUSTIC_SHOW",
                        current_status=CaseStatus.STEP_2_CLASSIFIED.value,
                        step_number=2,
                        is_representative_submission=False,
                        assigned_sales_id=sales_id,
                        assigned_operator_id=ops1_id,
                    ),
                    Case(
                        id=case3_id,
                        case_code="TR-202612-0003",
                        lead_id=lead3_id,
                        owner_user_id=client2_id,
                        package_code="PKG_BGM_YEARLY",
                        current_status=CaseStatus.STEP_1_RECEIVED.value,
                        step_number=1,
                        is_representative_submission=False,
                        assigned_sales_id=sales_id,
                        assigned_operator_id=ops2_id,
                    ),
                ]
            )
            core_sess.flush()

            # Step Events (public_note vs internal_note separation)
            core_sess.add_all(
                [
                    CaseStepEvent(
                        case_id=case1_id,
                        from_status=CaseStatus.SCREENING_SUBMITTED.value,
                        to_status=CaseStatus.STEP_1_RECEIVED.value,
                        actor_user_id=sales_id,
                        actor_role=Role.SALES_ADVISOR.value,
                        public_note="Tình huống minh họa: Đã tiếp nhận chính thức hồ sơ nhạc nền 40 m².",
                        internal_note="[NỘI BỘ] Chủ quán ưu tiên trao đổi qua Zalo, cần hướng dẫn mẫu POA.",
                    ),
                    CaseStepEvent(
                        case_id=case1_id,
                        from_status=CaseStatus.STEP_1_RECEIVED.value,
                        to_status=CaseStatus.STEP_2_CLASSIFIED.value,
                        actor_user_id=ops1_id,
                        actor_role=Role.CASE_OPERATOR.value,
                        public_note="Đã phân loại trường hợp: Nhạc nền từ bản ghi âm công bố (Quyền tác giả + Quyền liên quan).",
                        internal_note="[NỘI BỘ] Đã đối chiếu diện tích 40 m² Quận 3 TP.HCM.",
                    ),
                    CaseStepEvent(
                        case_id=case1_id,
                        from_status=CaseStatus.STEP_2_CLASSIFIED.value,
                        to_status=CaseStatus.STEP_3_MAPPED.value,
                        actor_user_id=ops1_id,
                        actor_role=Role.CASE_OPERATOR.value,
                        public_note="Đã xác định đầu mối tham khảo (VCPMC & RIAV) và ban hành checklist hồ sơ cuối.",
                        internal_note="[NỘI BỘ] Đang chờ Legal Risk duyệt POA trước khi mở khóa nộp thay Bước 4.",
                    ),
                    CaseStepEvent(
                        case_id=case2_id,
                        from_status=CaseStatus.STEP_1_RECEIVED.value,
                        to_status=CaseStatus.STEP_2_CLASSIFIED.value,
                        actor_user_id=ops1_id,
                        actor_role=Role.CASE_OPERATOR.value,
                        public_note="Đã phân loại trường hợp: Đêm nhạc Live Acoustic nhỏ — cần hoàn thiện danh sách tác phẩm (Setlist).",
                        internal_note="[NỘI BỘ] Khách đã nhập 3 bài mẫu trong Setlist.",
                    ),
                ]
            )

            # Checklists
            core_sess.add_all(
                [
                    CaseChecklist(
                        case_id=case1_id,
                        item_code="DOC_DKKD",
                        title_vi="Bản chụp Giấy ĐKKD / Hộ kinh doanh (mẫu minh họa)",
                        is_required=True,
                        status="PENDING",
                    ),
                    CaseChecklist(
                        case_id=case1_id,
                        item_code="DOC_FLOOR",
                        title_vi="Thông tin diện tích mặt bằng 40 m²",
                        is_required=True,
                        status="VERIFIED",
                    ),
                    CaseChecklist(
                        case_id=case1_id,
                        item_code="DOC_POA",
                        title_vi="Giấy ủy quyền hợp lệ theo BLDS 2015 (đang chờ Pháp lý thẩm định)",
                        is_required=False,
                        status="UPLOADED",
                        linked_document_id=poa1_doc_id,
                    ),
                    CaseChecklist(
                        case_id=case2_id,
                        item_code="DOC_SETLIST",
                        title_vi="Danh mục tác phẩm dự kiến trình diễn (Setlist Acoustic)",
                        is_required=True,
                        status="UPLOADED",
                    ),
                ]
            )

            # Acoustic Setlist demo items for Case 2
            core_sess.add_all(
                [
                    AcousticSetlist(
                        case_id=case2_id,
                        song_title="Giai Điệu Mùa Thu (Tình huống minh họa)",
                        composer_author="Nhạc sĩ Minh Họa A",
                        duration_seconds=245,
                        performance_date=date(2026, 12, 20),
                    ),
                    AcousticSetlist(
                        case_id=case2_id,
                        song_title="Chiều Phố Nhỏ (Tình huống minh họa)",
                        composer_author="Nhạc sĩ Minh Họa B",
                        duration_seconds=210,
                        performance_date=date(2026, 12, 20),
                    ),
                    AcousticSetlist(
                        case_id=case2_id,
                        song_title="Cà Phê Cuối Tuần (Tình huống minh họa)",
                        composer_author="Nhạc sĩ Minh Họa C",
                        duration_seconds=230,
                        performance_date=date(2026, 12, 20),
                    ),
                ]
            )

            # Reference Royalty Estimate (separated from ServiceFeeInvoice — Guardrail 2)
            core_sess.add(
                ReferenceRoyaltyEstimate(
                    lead_id=lead1_id,
                    case_id=case1_id,
                    base_salary_config_id=active_salary_id,
                    venue_type="CAFE_BEVERAGE",
                    region_code="HN_HCMC",
                    area_sqm=40.0,
                    raw_coeff=1.35,
                    capped_coeff=1.35,
                    region_factor=1.0,
                    estimated_annual_vnd=3_415_500,
                    disclaimer_code="DISC_ESTIMATOR",
                )
            )

            # Sample Service Fee Invoice (Service Fee ONLY — 400.000 VND, UNPAID)
            core_sess.add(
                ServiceFeeInvoice(
                    id=inv1_id,
                    invoice_code="INV-TR-202612-0001",
                    case_id=case1_id,
                    package_code="PKG_BGM_YEARLY",
                    amount_vnd=400_000,
                    status="UNPAID",
                    payment_method=None,
                    disclaimer_code="DISC_INVOICE",
                )
            )

            # Pending POA for Case 1 (ready for LEGAL_RISK MFA review)
            core_sess.add(
                PowerOfAttorney(
                    id=poa1_id,
                    case_id=case1_id,
                    document_id=poa1_doc_id,
                    status=PoaStatus.POA_PENDING_REVIEW.value,
                    scope_summary=(
                        "Tình huống minh họa: Ủy quyền nộp hồ sơ đề nghị xác nhận quyền sử dụng nhạc nền "
                        "tại VCPMC/RIAV cho cơ sở 40 m² — KHÔNG bao gồm nộp tiền bản quyền hộ."
                    ),
                    includes_royalty_payment=False,
                    valid_from=date(2026, 12, 1),
                    valid_until=date(2027, 3, 1),
                )
            )
            created_cases = 3
            try:
                core_sess.commit()
            except IntegrityError:
                core_sess.rollback()

    # 3. Seed Encrypted PII Profiles & Consent Records in Store 2 (pii_vault)
    with db.pii_session() as pii_sess:
        demo_profiles = [
            (
                "80000000-0000-4000-8000-000000000001",
                client1_id,
                lead1_id,
                case1_id,
                "TR-202612-0001",
                "Nguyễn Minh An (Demo)",
                "0909003456",
                "client.demo@tuneright.local",
                "Cà phê Giai Điệu Demo — Tình huống minh họa",
                "123 Đường Demo, Quận 3, TP.HCM",
            ),
            (
                "80000000-0000-4000-8000-000000000002",
                client1_id,
                lead2_id,
                case2_id,
                "TR-202612-0002",
                "Nguyễn Minh An (Demo)",
                "0909003456",
                "client.demo@tuneright.local",
                "Acoustic Phố Nhỏ Demo — Tình huống minh họa",
                "45 Đường Demo, Quận Phú Nhuận, TP.HCM",
            ),
            (
                "80000000-0000-4000-8000-000000000003",
                client2_id,
                lead3_id,
                case3_id,
                "TR-202612-0003",
                "Trần Thảo Vy (Demo)",
                "0918007890",
                "client2.demo@tuneright.local",
                "Trà Sữa Mây Demo — Tình huống minh họa",
                "88 Đường Demo, Quận 1, TP.HCM",
            ),
            (
                "80000000-0000-4000-8000-000000000004",
                None,
                lead4_id,
                None,
                "TR-202612-0004",
                "Lê Quốc Bảo (Demo)",
                "0933001122",
                "lead4.demo@tuneright.local",
                "Nhà hàng Sông Hàn Demo — Tình huống minh họa",
                "10 Đường Demo, Quận Hải Châu, Đà Nẵng",
            ),
        ]
        for pid, uid, lid, cid, case_code, full_name, phone, email, venue_name, venue_addr in demo_profiles:
            if pii_sess.get(PiiProfile, pid) is not None:
                continue
            dek = EnvelopeCipher.generate_dek()
            key_ver, wrapped_dek = kms.wrap_key(dek, pid.encode("utf-8"))
            pii_sess.add(
                PiiProfile(
                    id=pid,
                    user_id=uid,
                    lead_id=lid,
                    case_id=cid,
                    full_name_enc=EnvelopeCipher.encrypt_field(
                        dek, full_name, EnvelopeCipher.build_aad("pii_profiles", pid, "full_name"), key_ver
                    ),
                    phone_enc=EnvelopeCipher.encrypt_field(
                        dek, phone, EnvelopeCipher.build_aad("pii_profiles", pid, "phone"), key_ver
                    ),
                    phone_last4_hmac=blind_hasher.hash_phone_last4(case_code, phone),
                    email_enc=EnvelopeCipher.encrypt_field(
                        dek, email, EnvelopeCipher.build_aad("pii_profiles", pid, "email"), key_ver
                    ),
                    email_hmac=blind_hasher.hash_email(email),
                    venue_name_enc=EnvelopeCipher.encrypt_field(
                        dek, venue_name, EnvelopeCipher.build_aad("pii_profiles", pid, "venue_name"), key_ver
                    ),
                    venue_address_enc=EnvelopeCipher.encrypt_field(
                        dek, venue_addr, EnvelopeCipher.build_aad("pii_profiles", pid, "venue_address"), key_ver
                    ),
                    key_version=key_ver,
                    wrapped_dek=wrapped_dek,
                )
            )
            # Consent records (opt-in evidence)
            pii_sess.add(
                ConsentRecord(
                    subject_ref_id=uid or pid,
                    user_id=uid,
                    lead_id=lid,
                    purpose_code=ConsentPurpose.CONSULTATION_TRIAGE.value,
                    policy_version="v1.0",
                    action="GRANTED",
                    consent_text_sha256=sha256_hex("CONSENT_CONSULTATION_v1.0"),
                    ip_hash=blind_hasher.hash_ip("127.0.0.1"),
                    user_agent="TuneRightDemoSeed/1.0",
                )
            )
            if uid == client1_id and lid == lead1_id:
                pii_sess.add(
                    ConsentRecord(
                        subject_ref_id=uid,
                        user_id=uid,
                        lead_id=lid,
                        purpose_code=ConsentPurpose.MARKETING_UPDATES.value,
                        policy_version="v1.0",
                        action="GRANTED",
                        consent_text_sha256=sha256_hex("CONSENT_MARKETING_v1.0"),
                        ip_hash=blind_hasher.hash_ip("127.0.0.1"),
                        user_agent="TuneRightDemoSeed/1.0",
                    )
                )
        try:
            pii_sess.commit()
        except IntegrityError:
            pii_sess.rollback()

    # 4. Seed Encrypted Sample POA Document in Store 3 via active StorageBackend (IF-05)
    with db.doc_session() as doc_sess:
        if doc_sess.get(Document, poa1_doc_id) is None:
            sample_pdf = (
                b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n"
                b"% TuneRight Demo Illustrative POA Document (Not Real PII)\n%%EOF\n"
            )
            plaintext_sha = sha256_hex(sample_pdf)
            dek = EnvelopeCipher.generate_dek()
            aad = f"documents:{poa1_doc_id}:{case1_id}:{DocumentType.POWER_OF_ATTORNEY.value}".encode()
            ciphertext = EnvelopeCipher.encrypt_bytes(dek, sample_pdf, aad)
            key_ver, wrapped_dek = kms.wrap_key(dek, poa1_doc_id.encode("utf-8"))
            obj_key = f"{case1_id}/{poa1_doc_id}.enc"

            if storage_backend is not None:
                storage_backend.put_bytes(obj_key, ciphertext)
                provider_name = storage_backend.provider_name
            elif env_lower == "local":
                vault_file = Path(local_vault_dir) / obj_key
                vault_file.parent.mkdir(parents=True, exist_ok=True)
                vault_file.write_bytes(ciphertext)
                provider_name = "local_vault"
            else:
                raise RuntimeError("StorageBackend is required to seed demo documents outside local dev")

            orig_name_enc = EnvelopeCipher.encrypt_field(
                dek,
                "giay-uy-quyen-minh-hoa-demo.pdf",
                EnvelopeCipher.build_aad("documents", poa1_doc_id, "original_filename"),
                key_ver,
            )
            doc_sess.add(
                Document(
                    id=poa1_doc_id,
                    case_id=case1_id,
                    owner_user_id=client1_id,
                    uploaded_by_user_id=client1_id,
                    doc_type=DocumentType.POWER_OF_ATTORNEY.value,
                    classification="C4",
                    storage_provider=provider_name,
                    storage_object_key=obj_key,
                    original_filename_enc=orig_name_enc,
                    mime_type="application/pdf",
                    magic_bytes_verified=True,
                    size_bytes=len(sample_pdf),
                    plaintext_sha256=plaintext_sha,
                    key_version=key_ver,
                    wrapped_dek=wrapped_dek,
                    retention_until=datetime.now(UTC) + timedelta(days=365),
                )
            )
            try:
                doc_sess.commit()
            except IntegrityError:
                doc_sess.rollback()

    # 5. Append genesis seed event into WORM Audit Store if empty
    if created_users > 0 or created_cases > 0:
        with db.audit_session() as audit_sess:
            audit_writer.append(
                audit_sess,
                actor_id=None,
                actor_role="SYSTEM",
                action=AuditAction.CASE_CREATED.value,
                resource_type="seed",
                resource_id="demo_seed_v1",
                outcome="SUCCESS",
                metadata={"app_env": app_env, "created_users": created_users, "created_cases": created_cases},
            )

    return {
        "skipped": False,
        "created_users": created_users,
        "created_cases": created_cases,
        "demo_accounts": [
            {"email": email, "role": role, "mfa_enforced": role in MFA_ENFORCED_ROLES}
            for email, role, _ in DEMO_ACCOUNTS_SPEC
        ],
    }


def seed_all(
    db: DatabaseManager,
    *,
    kms: KmsAdapter,
    blind_hasher: BlindIndexHasher,
    audit_writer: AuditLogWriter,
    app_env: str,
    auto_seed_demo: bool = True,
    local_vault_dir: str = "./.local_vault",
    storage_backend: StorageBackend | None = None,
) -> dict[str, Any]:
    ref_counts = seed_reference_data(db)
    demo_result: dict[str, Any] = {"skipped": True}
    if auto_seed_demo and app_env.lower() in ("local", "staging"):
        demo_result = seed_demo_data(
            db,
            kms=kms,
            blind_hasher=blind_hasher,
            audit_writer=audit_writer,
            app_env=app_env,
            local_vault_dir=local_vault_dir,
            storage_backend=storage_backend,
        )
    return {"reference": ref_counts, "demo": demo_result}
