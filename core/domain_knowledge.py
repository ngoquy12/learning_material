# core/domain_knowledge.py
"""
Dynamic Open-Ended Business Domain Registry & Architect.
Provides a rich, extensible library of 20+ relatable real-world business domains
for homework exercises (ShopeeFood, Grab, Cinema, Coffee POS, Gym, EV Charging, Clinic...)
and includes dynamic LLM fallback generation for unlimited domain expansion without hardcoding.
"""

import random
from typing import Any, Dict, List, Optional

# Expansive Registry of 20+ Relatable Real-World Industry Business Domains
BUSINESS_DOMAINS: Dict[str, Dict[str, Any]] = {
    "SHOPEE_FOOD": {
        "domain_id": "SHOPEE_FOOD",
        "name_vi": "Hệ thống Đặt đồ ăn & Giao hàng ShopeeFood",
        "description": "Quản lý đơn đặt món, tính tiền giỏ hàng, áp dụng voucher giảm giá và phí ship theo khoảng cách.",
        "relatable_context": "Ứng dụng đặt món ăn online phổ biến.",
        "entities": ["FoodItem", "FoodOrder", "Voucher", "DeliveryFee"],
        "core_rules": [
            "Đơn hàng trên 100k được giảm 15k phí giao hàng.",
            "Khung giờ cao điểm (11h-13h, 18h-20h) tính phụ phí giao hàng 10k.",
            "Tự động chặn đặt hàng nếu quán đã đóng cửa hoặc số lượng món trong kho bằng 0."
        ]
    },
    "GRAB_RIDE": {
        "domain_id": "GRAB_RIDE",
        "name_vi": "Hệ thống Đặt xe công nghệ GrabRide",
        "description": "Quản lý chuyến đi, tính cước phí di chuyển theo km, phụ phí thời tiết và mã khuyến mãi.",
        "relatable_context": "Ứng dụng gọi xe máy / ô tô công nghệ.",
        "entities": ["RideBooking", "Driver", "Passenger", "TripFare"],
        "core_rules": [
            "2 km đầu tiên tính giá cố định 12.000 VNĐ.",
            "Từ km thứ 3 trở đi tính 4.500 VNĐ/km.",
            "Trời mưa hoặc giờ cao điểm tự động nhân hệ số cước 1.2x."
        ]
    },
    "CINEMA_TICKETING": {
        "domain_id": "CINEMA_TICKETING",
        "name_vi": "Hệ thống Bán vé Phim Rạp CGV / Lotte",
        "description": "Quản lý suất chiếu, chọn vị trí ghế (Ghế thường, VIP, Couple) và tính giá vé theo độ tuổi.",
        "relatable_context": "Ứng dụng mua vé xem phim rạp.",
        "entities": ["MovieShowtime", "Seat", "TicketOrder", "AudienceCategory"],
        "core_rules": [
            "Học sinh/sinh viên được giảm 20% giá vé ngày thường.",
            "Ghế VIP tính phụ thu 15.000 VNĐ so với ghế thường.",
            "Cấm bán vé phim mác 18+ cho khán giả dưới 18 tuổi."
        ]
    },
    "COFFEE_POS": {
        "domain_id": "COFFEE_POS",
        "name_vi": "Hệ thống Quản lý Bán hàng Quán Cà phê / Trà sữa (Highlands POS)",
        "description": "Tính tiền order tại quầy, chọn size (S/M/L), chọn lượng đường/đá và topping đi kèm.",
        "relatable_context": "Phần mềm tính tiền POS tại quầy trà sữa / cà phê.",
        "entities": ["DrinkItem", "Topping", "PosReceipt", "MembershipDiscount"],
        "core_rules": [
            "Size M tăng 6.000 VNĐ, Size L tăng 10.000 VNĐ so với Size S.",
            "Mỗi loại Topping thêm tính đồng giá 8.000 VNĐ.",
            "Thành viên Vàng được giảm 10% tổng hóa đơn."
        ]
    },
    "CLINIC_APPOINTMENT": {
        "domain_id": "CLINIC_APPOINTMENT",
        "name_vi": "Hệ thống Đặt lịch Khám bệnh Phòng khám Tự động",
        "description": "Quản lý số thứ tự khám, phân bổ bác sĩ chuyên khoa và đặt lịch khám theo khung giờ.",
        "relatable_context": "Ứng dụng đặt lịch khám bệnh & lấy số thứ tự.",
        "entities": ["Patient", "Doctor", "MedicalAppointment", "QueueNumber"],
        "core_rules": [
            "Bệnh nhân có bảo hiểm y tế được miễn 80% tiền khám ban đầu.",
            "Cấp số ưu tiên cho người cao tuổi (trên 70 tuổi) và phụ nữ mang thai.",
            "Tự động chặn đăng ký nếu khung giờ của bác sĩ đã đủ 5 bệnh nhân."
        ]
    },
    "GYM_FITNESS": {
        "domain_id": "GYM_FITNESS",
        "name_vi": "Hệ thống Quản lý Hội viên Phòng Gym & Fitness",
        "description": "Quản lý gói tập (Tháng/Quý/Năm), lượt quẹt thẻ check-in và đăng ký huấn luyện viên cá nhân (PT).",
        "relatable_context": "Phần mềm quản lý phòng tập Gym / Yoga.",
        "entities": ["GymMember", "MembershipPackage", "CheckInLog", "PersonalTrainer"],
        "core_rules": [
            "Gói tập 12 tháng được tặng thêm 2 tháng sử dụng miễn phí.",
            "Cảnh báo khi hội viên quẹt thẻ hết hạn hoặc vượt quá số lượt trong ngày.",
            "Hội viên đăng ký gói VIP được miễn phí tủ đồ cá nhân và khăn tắm."
        ]
    },
    "EV_CHARGING_STATION": {
        "domain_id": "EV_CHARGING_STATION",
        "name_vi": "Hệ thống Quản lý Trạm sạc Xe điện VinFast",
        "description": "Quản lý cổng sạc (Sạc thường/Sạc nhanh), theo dõi điện năng tiêu thụ kWh và tính phí dịch vụ.",
        "relatable_context": "Ứng dụng đặt cổng sạc và thanh toán sạc xe điện.",
        "entities": ["ChargingPort", "VehicleSession", "KwhMeter", "ChargingInvoice"],
        "core_rules": [
            "Đơn giá sạc thường 3.850 VNĐ/kWh, sạc siêu nhanh 4.500 VNĐ/kWh.",
            "Phí phạt đỗ xe sau khi sạc đầy quá 30 phút là 1.000 VNĐ/phút.",
            "Tự động ngắt sạc khi pin đạt 100% hoặc nhiệt độ cổng sạc vượt 70°C."
        ]
    },
    "HOTEL_BOOKING": {
        "domain_id": "HOTEL_BOOKING",
        "name_vi": "Hệ thống Đặt phòng Khách sạn & Homestay (Agoda / Traveloka)",
        "description": "Quản lý danh sách phòng, đặt phòng theo ngày, tính phụ phí người phát sinh và dịch vụ đi kèm.",
        "relatable_context": "Ứng dụng đặt phòng du lịch.",
        "entities": ["HotelRoom", "BookingReservation", "GuestInfo", "ServiceInvoice"],
        "core_rules": [
            "Khách check-in sớm trước 12h trưa tính phụ thu 30% giá phòng.",
            "Trẻ em dưới 6 tuổi được miễn phí lưu trú cùng bố mẹ.",
            "Hủy phòng trước 3 ngày được hoàn 100% tiền cọc."
        ]
    },
    "LIBRARY_WMS": {
        "domain_id": "LIBRARY_WMS",
        "name_vi": "Hệ thống Quản lý Mượn trả Sách Thư viện Trường học",
        "description": "Theo dõi mã sách, mượn trả tài liệu, tính ngày mượn và tự động tính tiền phạt quá hạn.",
        "relatable_context": "Ứng dụng quản lý thư viện số.",
        "entities": ["BookItem", "BorrowRecord", "StudentBorrower", "OverdueFine"],
        "core_rules": [
            "Mỗi sinh viên được mượn tối đa 3 quyển sách cùng lúc trong 14 ngày.",
            "Phí phạt mượn quá hạn là 5.000 VNĐ/quyển/ngày.",
            "Khóa quyền mượn sách mới nếu sinh viên có khoản nợ phạt chưa thanh toán."
        ]
    },
    "SMART_HOME_IOT": {
        "domain_id": "SMART_HOME_IOT",
        "name_vi": "Hệ thống Giám sát & Điều khiển Nhà thông minh (Smart Home)",
        "description": "Quản lý trạng thái bật/tắt thiết bị điện, công suất tiêu thụ watt và tự động hóa theo kịch bản.",
        "relatable_context": "Ứng dụng điều khiển nhà thông minh trên điện thoại.",
        "entities": ["SmartDevice", "EnergySensor", "AutomationRule", "PowerUsageReport"],
        "core_rules": [
            "Tự động tắt điều hòa khi cảm biến báo phòng không có người sau 15 phút.",
            "Cảnh báo vượt công suất khi tổng dòng điện trong nhà vượt quá 30A.",
            "Tính toán điện năng tiêu thụ kWh hàng tháng theo bậc thang EVN."
        ]
    },
    "SAAS_SUBSCRIPTION": {
        "domain_id": "SAAS_SUBSCRIPTION",
        "name_vi": "Hệ thống Quản lý Gói Đăng ký Dịch vụ Phần mềm (Netflix / Spotify / Canva)",
        "description": "Quản lý tài khoản người dùng, gói gia hạn theo tháng/năm, và phân quyền tính năng theo hạng gói.",
        "relatable_context": "Ứng dụng đăng ký tài khoản trả phí hàng tháng.",
        "entities": ["UserAccount", "SubscriptionPlan", "BillingCycle", "FeatureAccess"],
        "core_rules": [
            "Gói Cá nhân chỉ cho phép 1 thiết bị phát tại một thời điểm.",
            "Gói Gia đình cho phép tối đa 5 tài khoản con cùng dùng chung.",
            "Tự động chuyển tài khoản về bản Miễn phí (Free) nếu gia hạn thanh toán thất bại sau 3 ngày."
        ]
    },
    "AIRLINE_CHECKIN": {
        "domain_id": "AIRLINE_CHECKIN",
        "name_vi": "Hệ thống Ban Vé & Check-in Máy bay Vietjet / Vietnam Airlines",
        "description": "Quản lý mã đặt chỗ (PNR), chọn hạng vé (Eco/Deluxe/Business) và tính phí hành lý ký gửi quá cân.",
        "relatable_context": "Ứng dụng mua vé máy bay & làm thủ tục check-in.",
        "entities": ["FlightTicket", "PassengerProfile", "BaggageInfo", "SeatSelection"],
        "core_rules": [
            "Hành lý xách tay miễn phí tối đa 7 kg.",
            "Mỗi kg hành lý ký gửi quá cước tại sân bay tính 50.000 VNĐ/kg.",
            "Hạng vé Business được miễn phí chọn trước mọi vị trí ghế ngồi."
        ]
    },
    "EVENT_TICKETING": {
        "domain_id": "EVENT_TICKETING",
        "name_vi": "Hệ thống Bán vé Sự kiện Ca nhạc & Hội thảo (Ticketbox)",
        "description": "Bán vé theo khu vực (Zone A, VIP, GA), quản lý mã QR check-in vào cổng và hạn ngạch lượt mua.",
        "relatable_context": "Ứng dụng mua vé concert ca nhạc / hội thảo.",
        "entities": ["Event", "TicketZone", "CustomerOrder", "QrCheckIn"],
        "core_rules": [
            "Mỗi tài khoản được mua tối đa 4 vé cho 1 đêm diễn.",
            "Vé mua trong đợt Early Bird được giảm 15% so với giá mở bán chính thức.",
            "Mã QR chỉ có hiệu lực quét check-in 1 lần duy nhất."
        ]
    },
    "WAREHOUSE_LOGISTICS": {
        "domain_id": "WAREHOUSE_LOGISTICS",
        "name_vi": "Hệ thống Quản lý Lưu kho Kiện hàng Warehouse",
        "description": "Quản lý nhập/xóa pallet, tải trọng ô kệ kho, kiểm định an toàn và tính phí lưu trữ.",
        "relatable_context": "Phần mềm quản lý kho bãi hàng hóa logistics.",
        "entities": ["PalletItem", "WarehouseShelf", "InboundTicket", "StorageCost"],
        "core_rules": [
            "Tải trọng tối đa mỗi kệ kho là 500 kg.",
            "Kệ kho lạnh chỉ tiếp nhận kiện hàng có nhiệt độ bảo quản từ -18°C đến 5°C.",
            "Chặn nhập kho nếu ô kệ đã lấp đầy 100% sức chứa."
        ]
    },
    "HR_ATTENDANCE": {
        "domain_id": "HR_ATTENDANCE",
        "name_vi": "Hệ thống Quản lý Chấm công & Tính lương Nhân viên (HRM)",
        "description": "Theo dõi ca làm việc, tính phút đi muộn, chấm công vân tay và tính lương thực nhận.",
        "relatable_context": "Phần mềm quản lý nhân sự & chấm công công ty.",
        "entities": ["Employee", "ShiftLog", "Timesheet", "PayrollSlip"],
        "core_rules": [
            "Đi muộn sau 15 phút bị trừ 50.000 VNĐ tiền phạt chuyên cần.",
            "Giờ làm việc ngoài giờ (OT) ngày thường tính 150% lương cơ bản.",
            "Làm việc vào ngày lễ/tết tính 300% lương cơ bản."
        ]
    }
}

import hashlib
import re

def get_available_domain_ids() -> List[str]:
    """Returns list of all available domain identifiers."""
    return list(BUSINESS_DOMAINS.keys())

# Domain "trung tính": dùng khi chạy với `--domain none`. Môn không hợp với một bối cảnh
# doanh nghiệp cố định (ví dụ cần ví dụ đời thường riêng cho từng lesson) thì không bị ép
# vào một domain xoay vòng theo số session.
NEUTRAL_DOMAIN_ID = "NONE"
NEUTRAL_DOMAIN: Dict[str, Any] = {
    "domain_id": NEUTRAL_DOMAIN_ID,
    "name_vi": "Ví dụ đời thường theo nội dung từng lesson",
    "description": "Không gán bối cảnh doanh nghiệp cố định; mỗi lesson tự chọn ví dụ đời thường khớp nội dung của nó.",
    "relatable_context": "Ví dụ đời thường, gần gũi, bám đúng ví dụ/mô tả của lesson trong PM.",
    "entities": [],
    "core_rules": [],
}

# Chế độ chọn domain của lần chạy: "auto" (xoay vòng theo số session như trước),
# "none" (domain trung tính) hoặc một mã trong BUSINESS_DOMAINS (ép cho mọi session).
# Pipeline chỉ dùng thread (không tiến trình con) nên một biến cấp module là đủ.
_DOMAIN_MODE = "auto"


def set_domain_mode(mode: Any) -> str:
    """Đặt chế độ domain cho lần chạy (gọi một lần từ cờ `--domain`). Trả chế độ đã chuẩn hóa."""
    global _DOMAIN_MODE
    raw = str(mode or "").strip()
    if not raw or raw.lower() == "auto":
        normalized = "auto"
    elif raw.lower() == "none":
        normalized = "none"
    elif raw.upper() in BUSINESS_DOMAINS:
        normalized = raw.upper()
    else:
        raise ValueError(
            f"Giá trị --domain không hợp lệ: '{raw}'. Dùng 'auto', 'none' hoặc một mã domain: "
            + ", ".join(BUSINESS_DOMAINS.keys())
        )
    _DOMAIN_MODE = normalized
    return normalized


def get_domain_mode() -> str:
    """Chế độ domain hiện tại: 'auto', 'none' hoặc mã domain bị ép."""
    return _DOMAIN_MODE


def neutral_domain_blueprint() -> Dict[str, Any]:
    """Bản sao blueprint trung tính (bản sao để nơi gọi sửa không làm bẩn bản gốc)."""
    return {**NEUTRAL_DOMAIN, "entities": [], "core_rules": []}


def is_neutral_domain(domain: Any) -> bool:
    """True nếu `domain` (mã, tên hiển thị hoặc blueprint) là domain trung tính."""
    if isinstance(domain, dict):
        domain = domain.get("domain_id", "")
    text = str(domain or "").strip()
    return bool(text) and (text.upper() == NEUTRAL_DOMAIN_ID or text == NEUTRAL_DOMAIN["name_vi"])


def _forced_domain() -> Optional[Dict[str, Any]]:
    """Blueprint do chế độ ép (none / mã cụ thể); None khi chế độ là auto."""
    if _DOMAIN_MODE == "none":
        return neutral_domain_blueprint()
    if _DOMAIN_MODE in BUSINESS_DOMAINS:
        return BUSINESS_DOMAINS[_DOMAIN_MODE]
    return None


def get_domain_blueprint(domain_id: str) -> Dict[str, Any]:
    """Retrieves standard domain metadata by ID, falling back to SHOPEE_FOOD if not found."""
    clean_id = str(domain_id).upper().strip()
    if is_neutral_domain(domain_id):
        return neutral_domain_blueprint()
    if clean_id in BUSINESS_DOMAINS:
        return BUSINESS_DOMAINS[clean_id]
    forced = _forced_domain()
    if forced is not None:
        return forced

    # Random fallback if requested ID is not registered
    return random.choice(list(BUSINESS_DOMAINS.values()))

def select_random_domain() -> Dict[str, Any]:
    """Selects a random relatable enterprise business domain."""
    forced = _forced_domain()
    if forced is not None:
        return forced
    return random.choice(list(BUSINESS_DOMAINS.values()))

def get_domain_for_session(session_id: str, session_title: str = "", default_domain: str = "") -> Dict[str, Any]:
    """
    Deterministically resolves a single unified domain for a session based on session_id or title,
    ensuring 100% domain consistency across all session resources.
    """
    if is_neutral_domain(default_domain):
        return neutral_domain_blueprint()
    if default_domain and str(default_domain).upper().strip() in BUSINESS_DOMAINS:
        return BUSINESS_DOMAINS[str(default_domain).upper().strip()]
    forced = _forced_domain()
    if forced is not None:
        return forced

    # Extract session number if present
    m = re.search(r'\d+', session_id)
    if m:
        num = int(m.group(0))
        domain_keys = list(BUSINESS_DOMAINS.keys())
        chosen_key = domain_keys[(num - 1) % len(domain_keys)]
        return BUSINESS_DOMAINS[chosen_key]
    
    # Hash session_title if no number
    if session_title:
        h = int(hashlib.sha256(session_title.encode("utf-8")).hexdigest(), 16)  # hash() đổi giá trị mỗi lần chạy
        domain_keys = list(BUSINESS_DOMAINS.keys())
        return BUSINESS_DOMAINS[domain_keys[h % len(domain_keys)]]
    
    return BUSINESS_DOMAINS["SHOPEE_FOOD"]

def format_domain_rules_for_prompt(domain_info: Dict[str, Any]) -> str:
    """Formats domain metadata into a concise prompt instruction block."""
    if is_neutral_domain(domain_info):
        return """
BỐI CẢNH VÍ DỤ: không dùng bối cảnh doanh nghiệp cố định cho session này.
- Mỗi ví dụ phải bám đúng ví dụ/mô tả của chính lesson này trong PM; không tự gán một hệ thống nghiệp vụ chung cho cả session.
- Dữ liệu ví dụ đơn giản, gần gũi đời thường, đủ để làm rõ đúng khái niệm đang học.
"""
    rules_text = "\n".join(f"- {rule}" for rule in domain_info.get("core_rules", []))
    entities_text = ", ".join(domain_info.get("entities", []))
    
    return f"""
ENTERPRISE DOMAIN CONTEXT: {domain_info.get('name_vi', '')} ({domain_info.get('domain_id', '')})
- Bối cảnh thực tế: {domain_info.get('relatable_context', '')}
- Mô tả nghiệp vụ: {domain_info.get('description', '')}
- Các thực thể nghiệp vụ cốt lõi: {entities_text}
- Các quy tắc nghiệp vụ thực tế áp dụng:
{rules_text}
"""


def domain_markers(domain_id: str) -> List[str]:
    """
    Các cách một bài viết thực sự nhắc tới domain: mã (dạng gạch dưới/cách/dính liền),
    từng phần tên tiếng Việt và tên thực thể nghiệp vụ.

    `chosen_domain` trong state là MÃ domain (vd SHOPEE_FOOD). Văn bản viết cho học
    viên nói "ShopeeFood" hay "đơn đặt món", không bao giờ chứa mã đó nguyên văn, nên
    kiểm tra bằng mã luôn báo trôi domain giả.
    """
    if is_neutral_domain(domain_id):
        return []  # domain trung tính không có dấu hiệu nhận diện, nên không kiểm tra
    clean_id = str(domain_id or "").upper().strip()
    markers = {clean_id.lower(), clean_id.lower().replace("_", " "), clean_id.lower().replace("_", "")}
    info = BUSINESS_DOMAINS.get(clean_id)
    if info:
        name = str(info.get("name_vi", ""))
        name = re.sub(r"^Hệ thống\s+", "", name, flags=re.IGNORECASE)
        for part in re.split(r"[/&()]", name):
            part = part.strip().lower()
            if len(part) >= 4:
                markers.add(part)
        markers.update(str(e).lower() for e in info.get("entities", []) if len(str(e)) >= 4)
    return sorted(m for m in markers if m)


def text_mentions_domain(text: str, domain_id: str) -> bool:
    """True nếu `text` nhắc tới domain theo bất kỳ cách nhận diện nào của `domain_markers`."""
    if is_neutral_domain(domain_id):
        return True  # --domain none: không có domain nào để bám, coi như đạt
    lowered = (text or "").lower()
    return any(marker in lowered for marker in domain_markers(domain_id))
