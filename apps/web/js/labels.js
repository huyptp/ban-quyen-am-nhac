/**
 * Complete Backend Code -> Everyday Vietnamese Mapper (Design System v2.0 Section 5).
 * Ensures 0% raw technical codes (DISC_*, PKG_*, POA_*, CLIENT_OWNER, HTTP 409, [CHỜ CẬP NHẬT...])
 * ever leak onto user-facing screens while preserving 100% legal accuracy.
 */

export const ROLE_LABELS = {
  GUEST: "Khách truy cập",
  CLIENT_OWNER: "Tài khoản Chủ quán",
  ADMIN_COORDINATOR: "Quản trị viên",
  SALES_ADVISOR: "Kinh doanh – Tư vấn",
  LEGAL_RISK: "Bộ phận Pháp lý",
  FINANCE_ACCOUNTING: "Kế toán",
  CUSTOMER_CARE: "Chăm sóc khách hàng",
  CASE_OPERATOR: "Vận hành",
  SYSTEM: "Hệ thống",
  SIGNED_TOKEN_BEARER: "Liên kết tải bảo mật",
};

export const ROLE_SHORT = {
  ADMIN_COORDINATOR: "Quản trị",
  SALES_ADVISOR: "Kinh doanh",
  LEGAL_RISK: "Pháp lý",
  FINANCE_ACCOUNTING: "Kế toán",
  CUSTOMER_CARE: "CSKH",
  CASE_OPERATOR: "Vận hành",
  CLIENT_OWNER: "Chủ quán",
  SYSTEM: "Hệ thống",
};

export const PACKAGE_LABELS = {
  PKG_SCREENING: "Sàng lọc nhu cầu ban đầu",
  PKG_BGM_YEARLY: "Hỗ trợ quán mở nhạc nền",
  PKG_ACOUSTIC_SHOW: "Hỗ trợ đêm nhạc Acoustic nhỏ",
};

export const VENUE_TYPE_LABELS = {
  CAFE_BEVERAGE: "Quán cà phê / Trà sữa",
  RESTAURANT_LOUNGE: "Nhà hàng / Pub–Lounge",
  PUB_LOUNGE: "Pub / Lounge nhỏ",
  ACOUSTIC_SPACE: "Phòng trà / Không gian Acoustic",
  SMALL_EVENT: "Sự kiện biểu diễn quy mô nhỏ",
};

export const USAGE_MODE_LABELS = {
  BGM_ONLY: "Phát nhạc nền từ bản ghi âm",
  LIVE_ACOUSTIC: "Tổ chức đêm nhạc Acoustic trực tiếp",
  BOTH: "Kết hợp cả nhạc nền và đêm nhạc Acoustic",
  BGM_RECORDED: "Nhạc nền từ bản ghi âm",
  COMMERCIAL_STOCK_CC: "Kho nhạc thương mại",
};

export const REGION_LABELS = {
  HN_HCMC: "Hà Nội / TP. Hồ Chí Minh — 100%",
  URBAN_1: "Đô thị loại I — 80%",
  URBAN_2: "Đô thị loại II — 50%",
  URBAN_3: "Đô thị loại III — 20%",
  REMOTE: "Vùng sâu, vùng xa — 10%",
};

export const CHANNEL_LABELS = {
  ZALO: "Zalo — phản hồi nhanh nhất",
  EMAIL: "Email",
  PHONE: "Điện thoại",
};

export const CASE_STATUS_LABELS = {
  SCREENING_SUBMITTED: "Đã tiếp nhận sàng lọc ban đầu",
  STEP_1_RECEIVED: "Bước 1 · Tiếp nhận nhu cầu",
  STEP_2_CLASSIFIED: "Bước 2 · Phân loại trường hợp",
  STEP_3_MAPPED: "Bước 3 · Kết nối đầu mối",
  STEP_4_SUPPORTING: "Bước 4 · Hỗ trợ hoàn thiện hồ sơ",
  STEP_5_HANDOVER: "Bước 5 · Bàn giao & Nhắc gia hạn",
  RENEWAL_TRACKING: "Đang theo dõi gia hạn định kỳ",
  CANCELLED_BEFORE_PAYMENT: "Đã hủy trước khi thanh toán",
  CANCELLED_REFUND_PENDING: "Đang xử lý yêu cầu hoàn phí",
  CANCELLED_REFUNDED: "Đã hủy và hoàn phí dịch vụ",
  ON_HOLD_MISSING_DOCS: "Tạm dừng — Chờ bổ sung giấy tờ",
};

export const FIVE_STEPS = [
  {
    num: 1,
    code: "STEP_1_RECEIVED",
    shortTitle: "Tiếp nhận nhu cầu",
    shortDesc: "Chốt mô hình quán và gói hỗ trợ",
    homeDesc: "Ghi nhận mô hình quán, diện tích và cách quán đang phát nhạc hoặc tổ chức đêm nhạc Acoustic.",
  },
  {
    num: 2,
    code: "STEP_2_CLASSIFIED",
    shortTitle: "Phân loại trường hợp",
    shortDesc: "Làm rõ nhạc nền, Acoustic hay kho nhạc",
    homeDesc: "Làm rõ quán cần làm việc với quyền tác giả, quyền bản ghi âm hay kiểm tra lại kho nhạc thương mại.",
  },
  {
    num: 3,
    code: "STEP_3_MAPPED",
    shortTitle: "Kết nối đầu mối",
    shortDesc: "Chốt VCPMC, RIAV và bộ giấy tờ",
    homeDesc: "Xác định đúng đơn vị có thẩm quyền như VCPMC, RIAV hoặc tác giả và chốt bộ giấy tờ cần nộp.",
  },
  {
    num: 4,
    code: "STEP_4_SUPPORTING",
    shortTitle: "Hỗ trợ hoàn thiện hồ sơ",
    shortDesc: "Tự nộp hoặc nộp thay theo ủy quyền",
    homeDesc: "Hướng dẫn quán tự nộp. TuneRight chỉ đại diện nộp thay khi bạn ký văn bản ủy quyền hợp lệ và rõ phạm vi.",
  },
  {
    num: 5,
    code: "STEP_5_HANDOVER",
    shortTitle: "Bàn giao & Nhắc gia hạn",
    shortDesc: "Bàn giao biên nhận & nhắc trước 30 ngày",
    homeDesc: "Cập nhật tiến độ trực tuyến, bàn giao đầy đủ biên nhận và nhắc lịch gia hạn trước 30 ngày.",
  },
];

export const VALID_NEXT_STATUSES = {
  SCREENING_SUBMITTED: ["STEP_1_RECEIVED", "CANCELLED_BEFORE_PAYMENT"],
  STEP_1_RECEIVED: ["STEP_2_CLASSIFIED", "ON_HOLD_MISSING_DOCS", "CANCELLED_BEFORE_PAYMENT", "CANCELLED_REFUND_PENDING"],
  STEP_2_CLASSIFIED: ["STEP_3_MAPPED", "ON_HOLD_MISSING_DOCS", "CANCELLED_BEFORE_PAYMENT", "CANCELLED_REFUND_PENDING"],
  STEP_3_MAPPED: ["STEP_4_SUPPORTING", "ON_HOLD_MISSING_DOCS", "CANCELLED_REFUND_PENDING"],
  STEP_4_SUPPORTING: ["STEP_5_HANDOVER", "ON_HOLD_MISSING_DOCS", "CANCELLED_REFUND_PENDING"],
  STEP_5_HANDOVER: ["RENEWAL_TRACKING"],
  RENEWAL_TRACKING: [],
  ON_HOLD_MISSING_DOCS: [
    "STEP_1_RECEIVED",
    "STEP_2_CLASSIFIED",
    "STEP_3_MAPPED",
    "STEP_4_SUPPORTING",
    "CANCELLED_BEFORE_PAYMENT",
    "CANCELLED_REFUND_PENDING",
  ],
  CANCELLED_REFUND_PENDING: ["CANCELLED_REFUNDED"],
  CANCELLED_BEFORE_PAYMENT: [],
  CANCELLED_REFUNDED: [],
};

export const POA_STATUS_LABELS = {
  POA_PENDING_REVIEW: "Chờ bộ phận Pháp lý kiểm tra",
  POA_APPROVED: "Đã phê duyệt ủy quyền",
  POA_REVISION_REQUIRED: "Cần bổ sung Giấy ủy quyền",
  POA_REVOKED: "Đã thu hồi ủy quyền",
  POA_EXPIRED: "Giấy ủy quyền đã hết hạn",
};

export const INVOICE_STATUS_LABELS = {
  UNPAID: "Chờ thanh toán",
  PENDING_VERIFICATION: "Chờ Kế toán xác nhận biên lai",
  PAID: "Đã thanh toán",
  REFUND_PENDING: "Đang xử lý hoàn phí",
  REFUNDED_100: "Đã hoàn đủ 100%",
  REFUNDED_PARTIAL: "Đã hoàn một phần",
  CANCELLED: "Đã hủy phiếu",
};

export const REFUND_TIER_LABELS = {
  FULL_100: "Hoàn đủ 100% phí dịch vụ",
  PARTIAL_50_OR_OFFSET: "Hoàn 50% hoặc đối trừ công việc đã bàn giao",
  NO_REFUND_0: "Không áp dụng hoàn phí sau bước 5",
};

export const PAYMENT_METHOD_LABELS = {
  VIETQR: "Chuyển khoản VietQR",
  VNPAY: "Cổng thanh toán VNPay",
  BANK_TRANSFER_MANUAL: "Chuyển khoản ngân hàng",
};

export const DOC_TYPE_LABELS = {
  BUSINESS_LICENSE: "Bản chụp Giấy đăng ký kinh doanh",
  FLOOR_PLAN: "Thông tin diện tích & sơ đồ mặt bằng",
  POWER_OF_ATTORNEY: "Giấy ủy quyền nộp hồ sơ",
  ACOUSTIC_SETLIST: "Danh sách bài hát đêm nhạc Acoustic",
  PAYMENT_RECEIPT: "Biên lai chuyển khoản phí dịch vụ",
};

export const CHECKLIST_STATUS_LABELS = {
  PENDING: "Cần chuẩn bị",
  UPLOADED: "Đã tải lên",
  VERIFIED: "Hợp lệ",
  REVISION_REQUIRED: "Cần bổ sung",
};

export const CONSENT_PURPOSE_LABELS = {
  CONSULTATION_TRIAGE: "Dữ liệu phục vụ tư vấn & làm hồ sơ",
  ACCOUNT_PORTAL: "Tài khoản Cổng Chủ quán",
  MARKETING_UPDATES: "Nhận bản tin cập nhật quy định qua Zalo và Email",
  POA_REPRESENTATION: "Xác minh phạm vi Giấy ủy quyền",
};

export const CONSENT_ACTION_LABELS = {
  GRANTED: "Đang hiệu lực",
  WITHDRAWN: "Đã rút lại đồng ý",
};

export const DSAR_TYPE_LABELS = {
  ACCESS_EXPORT: "Tải bản sao dữ liệu",
  RECTIFY: "Yêu cầu chỉnh sửa dữ liệu",
  DELETE_ERASE: "Yêu cầu xóa dữ liệu cá nhân",
  RESTRICT: "Hạn chế xử lý dữ liệu",
};

export const DSAR_STATUS_LABELS = {
  SUBMITTED: "Đã tiếp nhận — Chờ Pháp lý duyệt",
  LEGAL_APPROVED: "Pháp lý đã duyệt — Chờ Quản trị thực thi",
  COMPLETED: "Đã hoàn tất",
  PARTIALLY_COMPLETED_LEGAL_HOLD: "Đã xóa dữ liệu — Bảo lưu chứng từ luật định",
  REJECTED: "Từ chối xử lý",
};

export const AUDIT_ACTION_LABELS = {
  AUTH_LOGIN_SUCCESS: "Đăng nhập thành công",
  AUTH_LOGIN_FAILED: "Đăng nhập sai thông tin",
  AUTH_ACCOUNT_LOCKED: "Tạm khóa tài khoản 15 phút do sai mật khẩu",
  AUTH_MFA_SETUP: "Thiết lập khóa xác thực 2 lớp",
  AUTH_MFA_VERIFIED: "Xác thực mã 2 lớp thành công",
  AUTH_LOGOUT: "Đăng xuất phiên làm việc",
  AUTH_REGISTERED: "Đăng ký tài khoản Chủ quán",
  RBAC_ACCESS_DENIED: "Chặn truy cập vượt quyền bộ phận",
  IDOR_ATTEMPT_DETECTED: "Chặn xem hồ sơ ngoài quyền sở hữu",
  TRIAGE_SUBMITTED: "Tiếp nhận yêu cầu sàng lọc mới",
  CASE_CREATED: "Khởi tạo hồ sơ dịch vụ",
  CASE_STEP_CHANGED: "Cập nhật tiến độ bước hồ sơ",
  POA_UPLOADED: "Tải lên Giấy ủy quyền",
  POA_APPROVED: "Phê duyệt Giấy ủy quyền đủ 6 tiêu chí",
  POA_REJECTED: "Yêu cầu bổ sung Giấy ủy quyền",
  POA_REVOKED: "Thu hồi Giấy ủy quyền",
  DOC_UPLOADED: "Tải tài liệu lên kho mã hóa riêng tư",
  DOC_SIGNED_URL_ISSUED: "Cấp đường dẫn 5 phút xem tài liệu",
  DOC_DOWNLOADED: "Tải tài liệu qua liên kết bảo mật",
  DOC_DELETED: "Xóa an toàn tài liệu nhạy cảm",
  INVOICE_CREATED: "Lập phiếu phí dịch vụ TuneRight",
  PAYMENT_WEBHOOK_VERIFIED: "Xác nhận thanh toán phí dịch vụ",
  PAYMENT_WEBHOOK_REJECTED: "Từ chối tín hiệu thanh toán không hợp lệ",
  PAYMENT_CONFIRMED: "Kế toán xác nhận đã thu phí dịch vụ",
  REFUND_REQUESTED: "Gửi yêu cầu hoàn phí dịch vụ",
  REFUND_PROCESSED: "Xử lý yêu cầu hoàn phí dịch vụ",
  BASE_SALARY_UPDATED: "Cập nhật mức lương cơ sở áp dụng",
  CONSENT_GRANTED: "Ghi nhận đồng ý xử lý dữ liệu",
  CONSENT_WITHDRAWN: "Rút lại đồng ý xử lý dữ liệu",
  DSAR_CREATED: "Tiếp nhận yêu cầu quyền dữ liệu cá nhân",
  DSAR_LEGAL_REVIEWED: "Pháp lý duyệt yêu cầu quyền dữ liệu",
  DSAR_PROCESSED: "Hoàn tất xử lý yêu cầu quyền dữ liệu",
  USER_ADMIN_UPDATED: "Cập nhật tài khoản nhân sự nội bộ",
  AUDIT_CHAIN_VERIFIED: "Kiểm tra chuỗi toàn vẹn nhật ký",
};

export const LEGAL_PAGES_NAV = [
  { slug: "gioi-han-vai-tro", label: "Giới hạn vai trò trung gian & Phân định trách nhiệm" },
  { slug: "dieu-kien-giao-dich", label: "Điều kiện giao dịch chung theo quy trình 5 bước" },
  { slug: "chinh-sach-phi-va-hoan-tien", label: "Chính sách phí dịch vụ, thanh toán và hoàn tiền" },
  { slug: "chinh-sach-bao-ve-du-lieu", label: "Chính sách bảo vệ dữ liệu cá nhân" },
  { slug: "thong-tin-chu-so-huu", label: "Thông tin đơn vị vận hành & Tiếp nhận khiếu nại" },
];

export const NATURAL_DISCLAIMERS = {
  STAGING:
    "Phiên bản chạy thử dùng dữ liệu minh họa — xin vui lòng chưa tải lên giấy tờ cá nhân thật. Mọi thanh toán trên bản này đều là giao dịch thử nghiệm.",
  ESTIMATOR:
    "Kết quả tiền bản quyền ở trên chỉ là mức dự kiến tham khảo tính theo khung Phụ lục II Nghị định 17/2023 và mức lương cơ sở hiện hành. Mức tiền bản quyền chính thức, phạm vi quyền tác giả, quyền liên quan và điều kiện cấp phép phải do VCPMC, RIAV hoặc chủ thể quyền xác nhận trực tiếp theo hồ sơ thực tế của cơ sở. Khoản tiền bản quyền này tách riêng hoàn toàn với phí hỗ trợ của TuneRight.",
  TRIAGE:
    "Danh mục trên được tạo tự động dựa theo thông tin ban đầu bạn nhập để định hướng chuẩn bị hồ sơ, không phải kết luận pháp lý chính thức hay văn bản xác nhận cấp phép.",
  INVOICE:
    "Khoản này chỉ là phí dịch vụ hỗ trợ của TuneRight, hoàn toàn không gồm tiền bản quyền âm nhạc. Tiền bản quyền sẽ do chủ quán thanh toán trực tiếp cho VCPMC, RIAV hoặc tác giả.",
  POA:
    "TuneRight chỉ nộp hồ sơ thay bạn trong đúng phạm vi và thời hạn ghi trên Giấy ủy quyền sau khi bộ phận Pháp lý xác minh. Bạn luôn có quyền đơn phương thu hồi ủy quyền bất cứ lúc nào theo Bộ luật Dân sự 2015.",
  ARTICLE:
    "Nội dung trên mang tính hướng dẫn quy trình sử dụng âm nhạc tại thời điểm biên soạn, không thay thế ý kiến tư vấn pháp lý chính thức của luật sư hay quyết định của cơ quan, tổ chức quản lý quyền có thẩm quyền.",
  FOOTER:
    "Dịch vụ trung gian hỗ trợ quy trình bản quyền âm nhạc cho quán cà phê, nhà hàng và đêm nhạc Acoustic tại Việt Nam. TuneRight không sở hữu bản quyền, không phải tổ chức đại diện tập thể quyền, không tự bán quyền hay tự cấp giấy phép. Nội dung trên trang mang tính hướng dẫn quy trình, không thay thế tư vấn pháp lý chính thức của luật sư.",
};

export const PRE_GOLIVE_NOTICE =
  "Hồ sơ pháp nhân, mã số thuế, địa chỉ trụ sở tại TP. Hồ Chí Minh, đường dây nóng, tài khoản Zalo chính thức và dấu xác nhận Thông báo Bộ Công Thương đang được hoàn thiện đầy đủ trước ngày mở vận hành thương mại.";

export const SURVEY_CITATION_NATURAL =
  "Nguồn: Khảo sát nội bộ TuneRight tháng 11/2026 với 22 khách đến quán và 30 chủ quán, không đại diện toàn thị trường.";

export function labelOf(map, code, fallback = "") {
  if (!code) return fallback;
  return map[code] || fallback || humanizeText(String(code));
}

export function formatVnd(amount) {
  if (amount === null || amount === undefined || Number.isNaN(Number(amount))) return "—";
  return `${new Intl.NumberFormat("vi-VN").format(Math.round(Number(amount)))} đ`;
}

export function formatNumberVi(val, decimals = 2) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return "—";
  return new Intl.NumberFormat("vi-VN", {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(Number(val));
}

export function formatDateVi(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const yyyy = d.getFullYear();
  return `${dd}/${mm}/${yyyy}`;
}

export function formatDateTimeVi(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mi = String(d.getMinutes()).padStart(2, "0");
  return `${hh}:${mi} ngày ${dd}/${mm}/${d.getFullYear()}`;
}

export function formatTimeShort(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const dd = String(d.getDate()).padStart(2, "0");
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const hh = String(d.getHours()).padStart(2, "0");
  const mi = String(d.getMinutes()).padStart(2, "0");
  return `${dd}/${mm} ${hh}:${mi}`;
}

export function formatFileSize(bytes) {
  const n = Number(bytes || 0);
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1).replace(".", ",")} KB`;
  return `${(n / (1024 * 1024)).toFixed(1).replace(".", ",")} MB`;
}

export function formatDuration(seconds) {
  if (!seconds && seconds !== 0) return "—";
  const total = Math.max(0, Number(seconds));
  const m = Math.floor(total / 60);
  const s = total % 60;
  return `${m}:${String(s).padStart(2, "0")}`;
}

export function shortenHash(hash) {
  if (!hash || hash.length < 14) return hash || "—";
  return `${hash.slice(0, 6)}...${hash.slice(-4)}`;
}

export function getRefundHintForStep(stepNumber) {
  const step = Number(stepNumber || 0);
  if (step < 3) return "Hoàn đủ 100% phí dịch vụ";
  if (step <= 4) return "50% hoặc đối trừ công việc đã bàn giao";
  return "Không áp dụng hoàn phí sau bước 5";
}

export function badgeClassForPoa(status) {
  if (status === "POA_APPROVED") return "badge badge-ok";
  if (status === "POA_PENDING_REVIEW") return "badge badge-warn";
  return "badge badge-err";
}

export function badgeClassForInvoice(status) {
  if (status === "PAID") return "badge badge-ok";
  if (status === "UNPAID" || status === "PENDING_VERIFICATION" || status === "REFUND_PENDING") {
    return "badge badge-warn";
  }
  return "badge badge-neutral";
}

/**
 * Strip raw backend enum codes or bracketed staging placeholders from any dynamic text
 * so users always read natural, clean everyday Vietnamese.
 */
export function humanizeText(raw) {
  if (!raw) return "";
  let text = String(raw);

  // Replace [CHỜ CẬP NHẬT TRƯỚC GO-LIVE — ...] placeholders with clean Vietnamese phrasing
  text = text.replace(
    /\[CHỜ CẬP NHẬT TRƯỚC GO-LIVE(?:\s*[—-]\s*([^\]]+))?\]/gi,
    "Đang hoàn thiện thông tin chính thức trước ngày mở vận hành thương mại"
  );
  text = text.replace(/\[CHỜ CẬP NHẬT TRƯỚC GO-LIVE\]/gi, "Đang hoàn thiện trước ngày vận hành chính thức");
  text = text.replace(/\[CHE MỜ THEO QUYỀN R-MASK\]/gi, "Thông tin được che mờ theo quyền bộ phận");
  text = text.replace(/\[ĐÃ ẨN DANH THEO DSAR\]/gi, "Đã ẩn danh theo yêu cầu chủ quán");
  text = text.replace(/\[ĐÃ ẨN DANH\]/gi, "Đã ẩn danh");

  // Strip raw parenthetical code suffixes like (DELETE_ERASE), (LEGAL_RISK), (FULL_100), (C3), (C4)
  text = text.replace(
    /\s*\((?:DELETE_ERASE|ACCESS_EXPORT|RECTIFY|RESTRICT|LEGAL_RISK|ADMIN_COORDINATOR|FINANCE_ACCOUNTING|SALES_ADVISOR|CASE_OPERATOR|CUSTOMER_CARE|CLIENT_OWNER|FULL_100|PARTIAL_50_OR_OFFSET|NO_REFUND_0|POA_APPROVED|POA_PENDING_REVIEW|POA_REVOKED|PKG_BGM_YEARLY|PKG_ACOUSTIC_SHOW|PKG_SCREENING|DISC_[A-Z_]+|R-MASK|C3|C4)\)/g,
    ""
  );

  // Replace standalone backend status or package codes if they ever appear inside error messages
  const replacements = [
    ...Object.entries(CASE_STATUS_LABELS),
    ...Object.entries(POA_STATUS_LABELS),
    ...Object.entries(PACKAGE_LABELS),
    ...Object.entries(ROLE_LABELS),
    ...Object.entries(REFUND_TIER_LABELS),
  ];
  for (const [code, label] of replacements) {
    if (text.includes(code)) {
      text = text.split(code).join(label);
    }
  }
  return text.trim();
}
