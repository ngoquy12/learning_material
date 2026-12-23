"""
agents/creators/homework_creator.py
Modular Homework Creator Agent for Elearning Content Factory.
Generates role-based enterprise coding exercises adhering to:
- Rikkei Education Pedagogical Standards (Bloom Taxonomy: Basic, Advanced, Analysis, Creative).
- Type-Safe Schema Validation with Pydantic v2 (EnhancedHomeworkExerciseSchema).
- Template-driven prompt generation via Jinja2 (homework_creator.j2).
- Strict No-Emoji, 100% Accented Vietnamese Output Contract.
"""

import os
import re
import random
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from concurrent.futures import ThreadPoolExecutor

from core.llm import call_llm
from core.prompts import render_prompt
from core.course_layout import folder_name
from core.domain_adapters import get_domain_rules
from core.domain_knowledge import (
    BUSINESS_DOMAINS,
    get_domain_for_session,
    get_domain_blueprint,
    format_domain_rules_for_prompt
)
from core.schemas.course_schemas import EnhancedHomeworkExerciseSchema
from core.utils.schema_validator import validate_schema
from core.course_nature import is_non_code_subject
from core.code_style import fence_language
from core.skills import with_pipeline_rules
from core.validators.code_scope_linter import collect_function_signatures, find_signature_drift
from agents.creators.exercise_package_creator import (
    ExercisePackage,
    TEACHER_DIR,
    build_verified_package,
    level_label,
    package_supported,
    render_criteria,
    shared_base_from_package,
    write_exercise_package,
    write_manual_review_file,
)

# Bài 1..LAST_PACKAGE_EXERCISE là bài theo cấp độ; 16 là bài đặc biệt chỉ có đề và tiêu chí.
LAST_PACKAGE_EXERCISE = 15

# Bộ 15 tầng độ khó chuẩn cho 1 session, ánh xạ sang RE_Tiêu chuẩn bài tập.pdf §III.
# Tách thành hằng số cấp module (thay vì khai báo inline trong hàm) để
# core/pedagogy/bloom.py có thể audit độ phủ nhận thức (Bloom coverage) trên đúng
# nguồn thật — audit trên một bản chép tay riêng sẽ trôi khỏi danh sách này mà
# không ai biết ngay khi có người sửa tên tầng ở đây.
#
# "Mức độ 1" và "Mức độ 2" cùng map về pdf_level="co_ban": PDF gốc chỉ cấp 2 bài cho
# tầng này, nhưng chuẩn nội bộ hiện hành nhân đôi lên 6 bài (quyết định có chủ đích
# của team, khác số lượng trong PDF).
SESSION_HOMEWORK_TIERS: List[tuple] = [
    # Mức độ 1: Cơ bản 1 - Debug lỗi (Bài 1-3)
    ("Mức độ 1: Cơ bản - Debug lỗi", "co_ban"),
    ("Mức độ 1: Cơ bản - Debug lỗi", "co_ban"),
    ("Mức độ 1: Cơ bản - Debug lỗi", "co_ban"),
    # Mức độ 2: Cơ bản 2 - Kiểm thử I/O & Hoàn thiện luồng (Bài 4-6)
    ("Mức độ 2: Cơ bản - Kiểm thử I/O", "co_ban"),
    ("Mức độ 2: Cơ bản - Kiểm thử I/O", "co_ban"),
    ("Mức độ 2: Cơ bản - Kiểm thử I/O", "co_ban"),
    # Mức độ 3: Nâng cao 1 - Xây dựng tính năng mới (Bài 7-9)
    ("Mức độ 3: Nâng cao - Xây dựng tính năng mới", "chuyen_sau"),
    ("Mức độ 3: Nâng cao - Xây dựng tính năng mới", "chuyen_sau"),
    ("Mức độ 3: Nâng cao - Xây dựng tính năng mới", "chuyen_sau"),
    # Mức độ 4: Phân tích & Tối ưu - Tái cấu trúc & Trade-offs (Bài 10-12)
    ("Mức độ 4: Phân tích & Tối ưu - Tái cấu trúc", "phan_tich"),
    ("Mức độ 4: Phân tích & Tối ưu - Tái cấu trúc", "phan_tich"),
    ("Mức độ 4: Phân tích & Tối ưu - Tái cấu trúc", "phan_tich"),
    # Mức độ 5: Sáng tạo - Thiết kế Mini Module (Bài 13-15)
    ("Mức độ 5: Sáng tạo - Thiết kế Mini Module", "sang_tao"),
    ("Mức độ 5: Sáng tạo - Thiết kế Mini Module", "sang_tao"),
    ("Mức độ 5: Sáng tạo - Thiết kế Mini Module", "sang_tao"),
]

def slugify_vietnamese(text: str, max_words: int = 6) -> str:
    """Converts Vietnamese text to a clean snake_case slug."""
    if not text:
        return "bai_tap"
    vn_map = {
        'à':'a','á':'a','ả':'a','ã':'a','ạ':'a','ă':'a','ằ':'a','ắ':'a','ẳ':'a','ẵ':'a','ặ':'a','â':'a','ầ':'a','ấ':'a','ẩ':'a','ẫ':'a','ậ':'a',
        'è':'e','é':'e','ẻ':'e','ẽ':'e','ẹ':'e','ê':'e','ề':'e','ế':'e','ể':'e','ễ':'e','ệ':'e',
        'ì':'i','í':'i','ỉ':'i','ĩ':'i','ị':'i',
        'ò':'o','ó':'o','ỏ':'o','õ':'o','ọ':'o','ô':'o','ồ':'o','ố':'o','ổ':'o','ỗ':'o','ộ':'o','ơ':'o','ờ':'o','ớ':'o','ở':'o','ỡ':'o','ợ':'o',
        'ù':'u','ú':'u','ủ':'u','ũ':'u','ụ':'u','ư':'u','ừ':'u','ứ':'u','ử':'u','ữ':'u','ự':'u',
        'ỳ':'y','ý':'y','ỷ':'y','ỹ':'y','ỵ':'y',
        'đ':'d',
        'À':'a','Á':'a','Ả':'a','Ã':'a','Ạ':'a','Ă':'a','Ằ':'a','Ắ':'a','Ẳ':'a','Ẵ':'a','Ặ':'a','Â':'a','Ầ':'a','Ấ':'a','Ẩ':'a','Ẫ':'a','Ậ':'a',
        'È':'e','É':'e','Ẻ':'e','Ẽ':'e','Ẹ':'e','Ê':'e','Ề':'e','Ế':'e','Ể':'e','Ễ':'e','Ệ':'e',
        'Ì':'i','Í':'i','Ỉ':'i','Ĩ':'i','Ị':'i',
        'Ò':'o','Ó':'o','Ỏ':'o','Õ':'o','Ọ':'o','Ô':'o','Ồ':'o','Ố':'o','Ổ':'o','Ỗ':'o','Ộ':'o','Ơ':'o','Ờ':'o','Ớ':'o','Ở':'o','Ỡ':'o','Ợ':'o',
        'Ù':'u','Ú':'u','Ủ':'u','Ũ':'u','Ụ':'u','Ư':'u','Ừ':'u','Ứ':'u','Ử':'u','Ữ':'u','Ự':'u',
        'Ỳ':'y','Ý':'y','Ỷ':'y','Ỹ':'y','Ỵ':'y',
        'Đ':'d'
    }
    for k, v in vn_map.items():
        text = text.replace(k, v)
    text = re.sub(r'[^a-zA-Z0-9\s]', ' ', text).lower()
    words = text.split()[:max_words]
    slug = "_".join(words)
    return slug or "bai_tap"

def extract_exercise_slug(de_bai_content: str, fallback_domain: str = "bai_tap") -> str:
    """Extracts a descriptive slug from exercise title or context."""
    if (fallback_domain or "").strip().upper() == "NONE":
        fallback_domain = "bai_tap"  # --domain none: mã domain trung tính không được lọt vào tên thư mục
    if not de_bai_content:
        return slugify_vietnamese(fallback_domain, max_words=4)
    # 1. Try finding centered H2 title
    m = re.search(r"##\s*<center>(.*?)</center>", de_bai_content, re.IGNORECASE)
    if m:
        return slugify_vietnamese(m.group(1), max_words=5)
    # 2. Try finding H1/H2 with exercise title
    m = re.search(r"#+\s*Bài tập\s*\d*[:\-]?\s*([^\n]+)", de_bai_content, re.IGNORECASE)
    if m:
        return slugify_vietnamese(m.group(1), max_words=5)
    # 3. Try finding Section 2 Context first sentence
    m = re.search(r"###\s*2\.\s*Bối cảnh[^\n]*\n+([^\n]+)", de_bai_content, re.IGNORECASE)
    if m:
        first_sentence = m.group(1).split(".")[0]
        return slugify_vietnamese(first_sentence, max_words=5)
    return slugify_vietnamese(fallback_domain, max_words=4)

# Tiền tố thư mục bài: dạng của mẫu Claude `<N>_<cấp>_<k>_` (`1_co_ban_1_...`, `3_nang_cao_1_...`) và của spec
# docs/specs/2026-10-28-pipeline-claude-standard.md. Cổng `exercise` và reviewer chỉ cần số đứng đầu (`^\d+_`).
LEVEL_PREFIXES = {
    1: "1_co_ban_1",
    2: "2_co_ban_2",
    3: "3_co_ban_3",
    4: "4_co_ban_4",
    5: "5_co_ban_5",
    6: "6_co_ban_6",
    7: "7_nang_cao_1",
    8: "8_nang_cao_2",
    9: "9_nang_cao_3",
    10: "10_phan_tich_1",
    11: "11_phan_tich_2",
    12: "12_phan_tich_3",
    13: "13_sang_tao_1",
    14: "14_sang_tao_2",
    15: "15_sang_tao_3",
    16: "16_tong_hop_demo_giang_vien_tren_lop"
}

# Số bài trong một nhóm phụ thuộc khi sinh bộ bài tập (khớp 3 bài mỗi tầng Bloom của SESSION_HOMEWORK_TIERS).
GENERATION_GROUP_SIZE = 3
CONTRACT_FILE = "HOP_DONG_CHUNG.md"
INCLASS_SKILL = "session_inclass_exercise_generator"
INCLASS_FOLDER = "16_tong_hop_demo_giang_vien_tren_lop"


def generation_groups(total: int, group_size: int = GENERATION_GROUP_SIZE) -> List[List[int]]:
    """Thứ tự sinh bộ bài tập: bài 1 một mình (bài mở đầu), rồi các nhóm phụ thuộc cùng cỡ `group_size`.

    Các nhóm chạy song song, bài trong một nhóm chạy lần lượt để bài sau chép mã nền của bài trước.
    Ví dụ 15 bài: [[1], [2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12], [13, 14, 15]].
    """
    if total < 1:
        return []
    groups: List[List[int]] = [[1]]
    start = 2
    while start <= total:
        end = min(total, ((start - 1) // group_size + 1) * group_size)
        groups.append(list(range(start, end + 1)))
        start = end + 1
    return groups

def clean_markdown_formulas(text: str) -> str:
    """Removes broken or unnecessary formula characters in homework descriptions."""
    if not text:
        return ""
    # Normalize markdown bold / headers
    text = re.sub(r'#{4,}', '###', text)
    return text.strip()

def sanitize_homework_markdown(content: str, level_name: str = "") -> str:
    """Sanitizes markdown content according to Rikkei Education formatting standards."""
    if not content:
        return ""
    try:
        from core.markdown_sanitizer import sanitize_full_markdown
        return sanitize_full_markdown(content)
    except Exception:
        content = re.sub(r'[\U00010000-\U0010ffff\u2600-\u26ff\u2700-\u27bf]', '', content)
        content = re.sub(r'\n(#{1,4}\s+)', r'\n\n\1', content)
        return content.strip()

_NEUTRAL_CONTEXT = "bám đúng ví dụ và nội dung của buổi/lesson trong PM"


def _domain_phrase(chosen_domain: str) -> str:
    """Cụm 'trong hệ thống X'; với domain trung tính (--domain none) là 'trong bài toán gần gũi, ...'."""
    from core.domain_knowledge import is_neutral_domain

    if is_neutral_domain(chosen_domain):
        return f"trong bài toán gần gũi, {_NEUTRAL_CONTEXT}"
    return f"trong hệ thống {chosen_domain}"


def _exercise_title(idx: int, chosen_domain: str, level_name: str) -> str:
    from core.domain_knowledge import is_neutral_domain

    if is_neutral_domain(chosen_domain):
        return f"Bài tập {idx} ({level_name})"
    return f"Bài tập {idx}: {chosen_domain} ({level_name})"


def _fallback_de_bai(pdf_level: str, tech_stack: str, chosen_domain: str, idx: int, is_non_code: bool = False) -> str:
    """Đề dự phòng theo cấp độ, đúng 5 tiêu đề `### ` (chuẩn skills/exercise_generator); dùng khi phản hồi của model không đọc được."""
    # --domain none: lời văn trung tính, không nhắc doanh nghiệp/hệ thống cụ thể.
    of_system = _domain_phrase(chosen_domain)
    in_system = of_system[0].upper() + of_system[1:]
    lang = fence_language(tech_stack)
    submit = ("Đẩy toàn bộ tài liệu Markdown (.md) lên GitHub repository theo cấu trúc chuẩn."
              if is_non_code else "Đẩy toàn bộ mã nguồn lên GitHub repository theo cấu trúc chuẩn.")
    no_code = " Không viết mã lập trình trong bài này." if is_non_code else ""
    if is_non_code:
        if pdf_level == "co_ban":
            return f"""### 1. Mục tiêu bài tập
- Rèn kỹ năng đọc hiểu tài liệu đặc tả, phát hiện lỗi logic nghiệp vụ hoặc vi phạm quy chuẩn quy trình/UML.

### 2. Bối cảnh & Vấn đề
{in_system}, quy tắc đúng của quy trình/tính năng #{idx} cần được tuân thủ nghiêm ngặt. Khách hàng hoặc nhóm phát triển đang phản ánh tài liệu đặc tả/sơ đồ quy trình bị sai lệch logic và mâu thuẫn yêu cầu.

### 3. Tài liệu hiện tại
Tài liệu đặc tả hiện có mô tả luồng nghiệp vụ với các tiêu chí Acceptance Criteria bị thiếu điều kiện biên, mâu thuẫn trạng thái hoặc sơ đồ luồng vẽ sai hướng điều kiện.

### 4. Yêu cầu đầu ra
1. Chỉ ra điểm sai/vi phạm cụ thể trong tài liệu đặc tả/sơ đồ hiện tại kèm phân tích nguyên nhân.
2. Bản đặc tả tài liệu / sơ đồ luồng (Mermaid) đã được chuẩn hóa và sửa đúng 100%.

### 5. Yêu cầu nộp bài
- {submit}
"""
        if pdf_level == "chuyen_sau":
            return f"""### 1. Mục tiêu bài tập
- Dịch thuật chính xác từ ngôn ngữ nghiệp vụ sang tài liệu đặc tả kỹ thuật chuẩn hóa, tự thiết kế luồng xử lý và kiểm soát rủi ro.

### 2. Bối cảnh & Vấn đề
{in_system}, khách hàng cần xây dựng tài liệu phân tích và đặc tả cho module/tính năng mới #{idx}.

### 3. Quy tắc nghiệp vụ
- Các quy tắc hệ thống cần tuân thủ (vai trò Actor, điều kiện phân quyền, luồng phê duyệt...).
- 1-2 kịch bản dữ liệu dị biệt (dữ liệu xung đột, giao dịch treo, phiên đăng nhập hết hạn...).

### 4. Yêu cầu đầu ra
- Phân tích bài toán (Xác định Actor, Input, Output).
- Bản đặc tả quy trình nghiệp vụ / User Stories kèm Acceptance Criteria (chuẩn INVEST / Gherkin) hoặc sơ đồ Activity/Sequence Diagram (Mermaid).
- Bảng kiểm soát rủi ro và xử lý các kịch bản ngoại lệ đã nêu ở mục 3.{no_code}

### 5. Yêu cầu nộp bài
- {submit}
"""
        if pdf_level == "phan_tich":
            return f"""### 1. Mục tiêu bài tập
- Nhìn nhận bài toán phân tích thiết kế dưới nhiều góc độ tiếp cận, đánh giá đánh đổi để ra quyết định tối ưu.

### 2. Bối cảnh & Vấn đề
{in_system}, cần phân tích và đề xuất giải pháp kiến trúc/quy trình cho tính năng #{idx}.

### 3. Quy tắc nghiệp vụ
- Các điều kiện quy trình, phân quyền, phân rã chức năng cần tuân thủ.
- Các kịch bản bất thường và rủi ro vận hành cần lường trước.

### 4. Yêu cầu đầu ra
- Phân tích yêu cầu bài toán và đề xuất tối thiểu 2 phương án/mô hình tiếp cận khác nhau.
- Bảng so sánh 5 tiêu chí (tốc độ, bộ nhớ, dễ đọc, dễ bảo trì, mức phù hợp), chọn 1 phương án tối ưu kèm luận cứ.
- Sơ đồ quy trình/kiến trúc chi tiết (Mermaid/UML) và bản đặc tả xử lý kịch bản ngoại lệ.{no_code}

### 5. Yêu cầu nộp bài
- {submit}
"""
        # sang_tao
        return f"""### 1. Mục tiêu bài tập
- Làm chủ toàn diện vòng đời phân tích, mô hình hóa và thiết kế giải pháp cho một phân hệ sản phẩm lớn.

### 2. Bối cảnh & Vấn đề
Một nhu cầu lớn của khách hàng {of_system} chưa được định hình chi tiết.

### 3. Quy tắc nghiệp vụ
- Giới hạn kiến trúc, chuẩn mực mô hình hóa (UML 2.5 / Agile Framework), quy định nhất quán dữ liệu.

### 4. Yêu cầu đầu ra
- Phân rã module, luồng dữ liệu, sơ đồ Use Case / DFD / Class / Activity Diagram chi tiết bằng Mermaid.
- Bộ User Stories kèm Acceptance Criteria / DoD, xử lý toàn diện kịch bản lỗi.{no_code}

### 5. Yêu cầu nộp bài
- {submit}
"""

    if pdf_level == "co_ban":
        return f"""### 1. Mục tiêu bài tập
- Rèn kỹ năng đọc hiểu mã nguồn, dò luồng (trace code) và phát hiện lỗ hổng logic nghiệp vụ.

### 2. Bối cảnh & Vấn đề
{in_system}, quy tắc đúng của tính năng #{idx} cần được tuân thủ nghiêm ngặt. Khách hàng đang phản ánh tính năng hoạt động sai kết quả trong một số trường hợp.

### 3. Mã nguồn hiện tại
```{lang}
// Đoạn code chạy được (không lỗi cú pháp) nhưng sai logic hoặc thiếu điều kiện ràng buộc.
```

### 4. Yêu cầu đầu ra
1. Chỉ ra đoạn code sai bằng một test case cụ thể (input, kết quả sai hiện tại, kết quả đúng mong đợi).
2. Source code đã được sửa chuẩn.

### 5. Yêu cầu nộp bài
- {submit}
"""
    if pdf_level == "chuyen_sau":
        return f"""### 1. Mục tiêu bài tập
- Dịch thuật chính xác từ ngôn ngữ nghiệp vụ sang ngôn ngữ logic, tự thiết kế các bước thực hiện.

### 2. Bối cảnh & Vấn đề
{in_system}, khách hàng cần một module/tính năng mới #{idx}.

### 3. Quy tắc nghiệp vụ
- Các quy tắc hệ thống cần tuân thủ (công thức tính toán, trường hợp tính phí/giảm giá...).
- 1-2 kịch bản dữ liệu dị biệt (dữ liệu rỗng, số âm, mất kết nối giữa chừng...).

### 4. Yêu cầu đầu ra
- Báo cáo phân tích và thiết kế giải pháp: Input/Output rõ ràng, ý tưởng logic ngắn gọn, các bước xử lý tuần tự.
- Source code hoàn chỉnh khớp với thiết kế, có đoạn code cụ thể chặn/xử lý các bẫy dữ liệu đã nêu ở mục 3.

### 5. Yêu cầu nộp bài
- {submit}
"""
    if pdf_level == "phan_tich":
        return f"""### 1. Mục tiêu bài tập
- Nhìn nhận bài toán dưới nhiều góc độ kỹ thuật, biết đánh giá đánh đổi (trade-off).

### 2. Bối cảnh & Vấn đề
{in_system}, cần triển khai tính năng #{idx} nằm trong phạm vi kiến thức đã học.

### 3. Quy tắc nghiệp vụ
- Các điều kiện tính toán, phân loại hệ thống cần tuân thủ.
- Các kịch bản ngoại lệ sinh viên phải xử lý.

### 4. Yêu cầu đầu ra
- Phân tích rõ Input/Output và đề xuất tối thiểu 2 giải pháp khả thi.
- Bảng so sánh 5 tiêu chí (tốc độ, bộ nhớ, dễ đọc, dễ bảo trì, mức phù hợp), chốt 1 giải pháp phù hợp nhất.
- Thiết kế các bước (luồng logic/mã giả) và source code hoàn chỉnh, bắt mọi bẫy dữ liệu và ngoại lệ.

### 5. Yêu cầu nộp bài
- {submit}
"""
    # sang_tao
    return f"""### 1. Mục tiêu bài tập
- Làm chủ vòng đời phát triển của một tính năng/sản phẩm nhỏ: tự định nghĩa yêu cầu, thiết kế kiến trúc, hoàn thiện sản phẩm.

### 2. Bối cảnh & Vấn đề
Một nhu cầu lớn của khách hàng {of_system} chưa được định hình chi tiết.

### 3. Quy tắc nghiệp vụ
- Giới hạn công nghệ ({tech_stack}), thời gian thực thi, yêu cầu tổ chức code (Clean Code, tách hàm/class).

### 4. Yêu cầu đầu ra
- Xác định các module cần có và luồng dữ liệu (sơ đồ Mermaid).
- Source code xử lý mượt mà mọi ngoại lệ, không crash, giao tiếp thân thiện với người dùng.

### 5. Yêu cầu nộp bài
- {submit}
"""


# Mục chấm dự phòng theo cấp độ (tổng 100, kèm Bonus 10); `_fallback_tieu_chi` ghép bằng render_criteria nên cùng
# định dạng `####` + Bonus với bộ sinh gói.
_BONUS_SECTION = {"name": "Điểm cộng khuyến khích", "points": 10, "bonus": True,
                  "items": ["Bổ sung thêm trường hợp kiểm thử hoặc cải tiến vượt yêu cầu đề bài."]}

_FALLBACK_RUBRIC = {
    "co_ban": [
        ("Xác định đúng đoạn code lỗi", 30, "Chỉ ra chính xác vị trí lỗi bằng test case cụ thể."),
        ("Source code đã sửa đúng", 50, "Đạt 100% test case, không phát sinh lỗi mới."),
        ("Cấu trúc và phong cách mã nguồn", 20, "Chuẩn đặt tên, thụt lề, chú thích rõ ràng."),
    ],
    "chuyen_sau": [
        ("Báo cáo phân tích và thiết kế", 25, "Input/Output rõ ràng, thiết kế các bước hợp lý."),
        ("Xử lý logic đúng nghiệp vụ", 40, "Đạt 100% test case cơ bản và nâng cao."),
        ("Xử lý biên và bẫy dữ liệu", 20, "Kiểm soát mọi kịch bản dữ liệu dị biệt đã nêu."),
        ("Cấu trúc và phong cách mã nguồn", 15, "Chuẩn đặt tên, thụt lề, chú thích rõ ràng."),
    ],
    "phan_tich": [
        ("Đề xuất đa giải pháp", 20, "Tối thiểu 2 giải pháp khả thi, phân tích Input/Output rõ ràng."),
        ("Bảng so sánh và lựa chọn", 20, "So sánh theo 5 tiêu chí, chọn giải pháp phù hợp."),
        ("Xử lý logic đúng nghiệp vụ", 30, "Đạt 100% test case cơ bản và nâng cao."),
        ("Xử lý biên và bẫy dữ liệu", 20, "Kiểm soát mọi kịch bản dữ liệu dị biệt đã nêu."),
        ("Cấu trúc và phong cách mã nguồn", 10, "Chuẩn đặt tên, thụt lề, chú thích rõ ràng."),
    ],
    "sang_tao": [
        ("Thiết kế kiến trúc", 25, "Chia module hợp lý, luồng dữ liệu rõ ràng."),
        ("Mức độ hoàn thiện sản phẩm", 35, "Xử lý mượt mọi ngoại lệ, không crash."),
        ("Chất lượng Clean Code", 25, "Tách hàm/class hợp lý, đặt tên rõ nghĩa."),
        ("Trải nghiệm người dùng", 15, "Thông báo lỗi và kết quả thân thiện, dễ hiểu."),
    ],
}

_FALLBACK_RUBRIC_NON_CODE = {
    "co_ban": [
        ("Phát hiện đúng lỗi/vi phạm trong tài liệu hoặc sơ đồ", 30, "Chỉ ra chính xác vị trí sai logic hoặc quy chuẩn và giải thích nguyên nhân."),
        ("Bản đặc tả hoặc sơ đồ sửa đúng chuẩn", 50, "Sửa đúng 100% quy chuẩn (INVEST, UML, DoD), không phát sinh lỗi mới."),
        ("Trình bày và tính chuyên nghiệp", 20, "Định dạng rõ ràng, đúng thuật ngữ chuyên ngành."),
    ],
    "chuyen_sau": [
        ("Phân tích bài toán và yêu cầu", 25, "Xác định đúng Actor, luồng Input/Output rõ ràng."),
        ("Bản đặc tả nghiệp vụ và sơ đồ luồng", 40, "Viết User Story chuẩn INVEST/Gherkin hoặc vẽ sơ đồ chuẩn."),
        ("Kiểm soát rủi ro và kịch bản ngoại lệ", 20, "Bắt trọn các kịch bản dị biệt và xử lý an toàn."),
        ("Trình bày và tính chuyên nghiệp", 15, "Bố cục mạch lạc, thuật ngữ chuyên ngành chuẩn xác."),
    ],
    "phan_tich": [
        ("Đề xuất đa phương án", 20, "Tối thiểu 2 phương án khả thi, phân tích rõ ràng."),
        ("Ma trận so sánh và luận cứ lựa chọn", 25, "So sánh đa chiều thuyết phục, bảo vệ giải pháp chọn."),
        ("Bản đặc tả quy trình và sơ đồ chi tiết", 35, "Sơ đồ chuẩn Mermaid/UML, xử lý đầy đủ luồng nghiệp vụ."),
        ("Xử lý rủi ro và kịch bản ngoại lệ", 20, "Kiểm soát toàn diện các tình huống biên và lỗi."),
    ],
    "sang_tao": [
        ("Thiết kế kiến trúc và mô hình hóa", 30, "Chia module hợp lý, sơ đồ luồng dữ liệu/UML chuẩn hóa."),
        ("Tính hoàn thiện của tài liệu đặc tả", 35, "Đầy đủ kịch bản, quy tắc nghiệp vụ, tính khả thi cao."),
        ("Tiêu chí chất lượng và nghiệm thu", 20, "Tiêu chí DoD/AC rõ ràng, kiểm thử chấp nhận chặt chẽ."),
        ("Trình bày và tính khả thi thực tế", 15, "Bố cục logic, chuyên nghiệp, áp dụng thực tế tốt."),
    ],
}


def rubric_sections_for(rows) -> list:
    sections = [{"name": name, "points": pts, "items": [item]} for name, pts, item in rows]
    return sections + [dict(_BONUS_SECTION)]


def _fallback_tieu_chi(pdf_level: str, is_non_code: bool = False, title: str = "Bài tập", level_label: str = "") -> str:
    """Tiêu chí chấm dự phòng theo cấp độ, cùng định dạng `####` + Bonus với bộ sinh gói (render_criteria)."""
    table = _FALLBACK_RUBRIC_NON_CODE if is_non_code else _FALLBACK_RUBRIC
    rows = table.get(pdf_level) or table["chuyen_sau"]
    from agents.creators.exercise_package_creator import render_criteria

    return render_criteria({"title": title, "level_label": level_label, "rubric_sections": rubric_sections_for(rows)})


def generate_homework_exercise(
    session_id: str,
    session_title: str,
    tech_stack: str,
    previous_lessons_text: str,
    idx: int,
    level_name: str,
    chosen_domain: str,
    forbidden_scope: str = "",
    total_exercises: int = 15,
    pdf_level: str = "co_ban"
) -> Dict[str, Any]:
    """
    Generates a single homework assignment (de_bai_content and tieu_chi_content)
    using Jinja2 prompt rendering and Pydantic v2 schema validation.

    `pdf_level` selects which of the 4 exercise structures mandated by
    RE_Tiêu chuẩn bài tập.pdf §III the LLM must follow: "co_ban" (Vận dụng cơ bản —
    hiện trường giả/fix-the-bug), "chuyen_sau" (Vận dụng chuyên sâu — thiết kế từ đầu),
    "phan_tich" (đa giải pháp + so sánh), "sang_tao" (thiết kế kiến trúc mở).
    """
    from core.domain_knowledge import get_domain_blueprint
    domain_info = get_domain_blueprint(chosen_domain)
    domain_rules_text = format_domain_rules_for_prompt(domain_info)

    # 1. Render prompt from Jinja2 template
    is_non_code = is_non_code_subject(tech_stack=tech_stack, session_title=session_title)
    user_prompt = render_prompt(
        "homework_creator.j2",
        {
            "idx": idx,
            "total_exercises": total_exercises,
            "level_name": level_name,
            "pdf_level": pdf_level,
            "chosen_domain": chosen_domain,
            "session_id": session_id,
            "session_title": session_title,
            "tech_stack": tech_stack,
            "previous_lessons_text": previous_lessons_text,
            "forbidden_scope": forbidden_scope,
            "domain_rules_text": domain_rules_text,
            "is_non_code_subject": is_non_code
        }
    )

    system_prompt = (
        "You are an Expert Technical Curriculum Author at Rikkei Education. "
        "Generate realistic, production-grade homework assignments in 100% Accented Vietnamese. "
        "Strictly adhere to the required XML schema with <de_bai_content> and <tieu_chi_content>."
    )

    # 2. Call LLM
    response = call_llm(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        agent_name=f"Homework_Creator_Ex_{idx}",
        session_id=session_id
    )

    de_bai = ""
    tieu_chi = ""

    if response:
        xml_clean = response.strip()
        if xml_clean.startswith("```xml"):
            xml_clean = xml_clean[6:]
        if xml_clean.startswith("```"):
            xml_clean = xml_clean[3:]
        if xml_clean.endswith("```"):
            xml_clean = xml_clean[:-3]
        xml_clean = xml_clean.strip()

        de_bai_match = re.search(r"<de_bai_content>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</de_bai_content>", xml_clean, re.DOTALL | re.IGNORECASE)
        if de_bai_match:
            de_bai = de_bai_match.group(1).strip()

        rubric_match = re.search(r"<tieu_chi_content>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</tieu_chi_content>", xml_clean, re.DOTALL | re.IGNORECASE)
        if rubric_match:
            tieu_chi = rubric_match.group(1).strip()

    # Fallback if empty — mirrors the pdf_level-specific structure required by
    # RE_Tiêu chuẩn bài tập.pdf §III (see homework_creator.j2 for the primary LLM path).
    if not de_bai:
        de_bai = _fallback_de_bai(pdf_level, tech_stack, chosen_domain, idx, is_non_code=is_non_code)

    # Tiêu chí của model chỉ được giữ khi đúng chuẩn cổng (các mục chính cộng 100, có mục Bonus); không thì dùng bản tất định.
    if tieu_chi:
        from core.harness.gates.exercise import rubric_points

        main_points, has_bonus, readable = rubric_points(tieu_chi)
        if not (readable and has_bonus and abs(sum(main_points) - 100) < 1e-6):
            tieu_chi = ""
    if not tieu_chi:
        tieu_chi = _fallback_tieu_chi(pdf_level, is_non_code=is_non_code, title=_exercise_title(idx, chosen_domain, level_name),
                                      level_label=level_label(idx, pdf_level))

    # 3. Validate with Pydantic v2 schema
    raw_payload = {
        "idx": idx,
        "level_name": level_name,
        "chosen_domain": chosen_domain,
        "de_bai_content": sanitize_homework_markdown(de_bai, level_name),
        "tieu_chi_content": clean_markdown_formulas(tieu_chi)
    }
    is_valid, validated_obj, errs = validate_schema(EnhancedHomeworkExerciseSchema, raw_payload)

    if not is_valid or not validated_obj:
        return {
            "idx": idx,
            "level_name": level_name,
            "chosen_domain": chosen_domain,
            "de_bai_content": raw_payload["de_bai_content"],
            "tieu_chi_content": raw_payload["tieu_chi_content"],
            "title": _exercise_title(idx, chosen_domain, level_name)
        }

    return {
        "idx": validated_obj.idx,
        "level_name": validated_obj.level_name,
        "chosen_domain": validated_obj.chosen_domain,
        "de_bai_content": validated_obj.de_bai_content,
        "tieu_chi_content": validated_obj.tieu_chi_content,
        "title": _exercise_title(idx, chosen_domain, level_name)
    }


def generate_inclass_synthesis_exercise(
    session_id: str,
    session_title: str,
    tech_stack: str,
    previous_lessons_text: str = "",
    chosen_domain: str = "E-Commerce",
    forbidden_scope: str = "",
    allowed_scope: str = ""
) -> str:
    """
    Generates a standardized 30-minute in-class synthesis exercise
    following session_inclass_exercise_generator skill.
    """
    is_non_code = is_non_code_subject(tech_stack=tech_stack, session_title=session_title)
    from core.domain_knowledge import is_neutral_domain
    if is_neutral_domain(chosen_domain):
        # --domain none: không gán doanh nghiệp/hệ thống cụ thể cho bài tổng hợp.
        domain_line = f"Bối cảnh: bài toán gần gũi, {_NEUTRAL_CONTEXT}"
        problem_label = "Tên bài toán gần gũi"
        module_label = session_title
        context_phrase = f"Trong bài toán gần gũi, {_NEUTRAL_CONTEXT}"
    else:
        domain_line = f"Lĩnh vực nghiệp vụ doanh nghiệp: {chosen_domain}"
        problem_label = f"Tên bài toán nghiệp vụ {chosen_domain}"
        module_label = f"Mô-đun {chosen_domain} cho {session_title}"
        context_phrase = f"Trong hệ thống {chosen_domain}"

    if is_non_code:
        system_prompt = (
            "You are an Expert Technical Curriculum Author at Rikkei Education. "
            "Generate a standardized 30-minute In-Class Synthesis Exercise (Bài tập tổng hợp trên lớp) in 100% Accented Vietnamese. "
            "The subject belongs to System Analysis & Design / Agile Scrum. Do not use any programming code. "
            "Focus 100% on Business Requirements Specification, User Stories with INVEST & Gherkin AC, Process Diagrams (Mermaid/UML), and Evaluation Checklist. "
            "Strictly adhere to the 4-section layout: (1) Mục tiêu bài tập, (2) Mô tả bối cảnh & Yêu cầu bài toán (Actor, Input, Output), (3) Các bước thực hiện & Quy chuẩn đặc tả/sơ đồ, (4) Checklist đánh giá kết quả (Nghiệm thu). Zero text emojis."
        )
        user_prompt = f"""Tạo bài tập tổng hợp trên lớp (thời lượng 30 phút) cho buổi học:
- Khóa học/Buổi: {session_id} - {session_title}
- Công nghệ/Chuyên đề: {tech_stack} (Môn lý thuyết/quy trình/phân tích - KHÔNG CODE)
- Các nội dung trọng tâm đã học: {previous_lessons_text or 'Kiến thức cốt lõi của Session'}
- {domain_line}
- Phạm vi kiến thức bị cấm: {forbidden_scope or 'Không sử dụng kiến thức chưa học'}

Yêu cầu xuất ra định dạng Markdown chuẩn 4 phần như sau:
# Bài tập tổng hợp trên lớp: [{problem_label}]

## 1. Mục tiêu bài tập
- [2-3 gạch đầu dòng mục tiêu kỹ năng tổng hợp phân tích, đặc tả, vẽ sơ đồ]

## 2. Mô tả bối cảnh & Yêu cầu bài toán
- **Bối cảnh doanh nghiệp**: [Mô tả bối cảnh thực tế 2-3 câu]
- **Các tác nhân & Dữ liệu đầu vào (Input)**: [Xác định Actor và thông tin đầu vào]
- **Kết quả đầu ra mong đợi (Output)**: [Tài liệu đặc tả, sơ đồ Mermaid/UML, User Story]

### Bảng ví dụ kịch bản nghiệp vụ:
| Kịch bản (Scenario) | Điều kiện kích hoạt | Luồng xử lý kỳ vọng | Kết quả nghiệp vụ |
| :--- | :--- | :--- | :--- |
| **Kịch bản 1 (Luồng chính)** | Điều kiện hợp lệ | Các bước thực hiện chuẩn | Thành công |
| **Kịch bản 2 (Ngoại lệ/Rủi ro)** | Điều kiện sai/thiếu | Xử lý chặn lỗi an toàn | Cảnh báo rõ ràng |

## 3. Các bước thực hiện & Quy định kỹ thuật
- **Công cụ & Chuẩn mực**: Sử dụng Markdown, cú pháp sơ đồ Mermaid, chuẩn INVEST/Gherkin hoặc UML 2.5.
- **Yêu cầu kỹ thuật**:
  - Không viết mã lập trình trong bài này.
  - Tự chủ động mô hình hóa quy trình và thiết lập tài liệu đặc tả chặt chẽ.
  - Kiểm soát các tình huống biên và bẫy dữ liệu an toàn.

## 4. Checklist đánh giá kết quả (Nghiệm thu)
- [ ] Xây dựng hoàn chỉnh tài liệu đặc tả/sơ đồ đáp ứng đúng bối cảnh nghiệp vụ doanh nghiệp.
- [ ] Định nghĩa đầy đủ các tác nhân, kịch bản chính và kịch bản ngoại lệ.
- [ ] Sơ đồ quy trình/UML vẽ đúng chuẩn cú pháp Mermaid, trực quan và dễ hiểu.
- [ ] Tiêu chí nghiệm thu (AC/DoD) rõ ràng, có tính khả thi kiểm thử cao.
"""
    else:
        system_prompt = (
            "You are an Expert Technical Curriculum Author at Rikkei Education. "
            "Generate a standardized 30-minute In-Class Synthesis Exercise (Bài tập tổng hợp trên lớp) in 100% Accented Vietnamese. "
            "Strictly adhere to the 4-section layout: (1) Mục tiêu bài tập, (2) Mô tả bối cảnh & Yêu cầu bài toán (Input / Output kèm Bảng ví dụ minh họa), (3) Các bước thực hiện & Quy định kỹ thuật, (4) Checklist đánh giá kết quả (Nghiệm thu). "
            "Enforce Closed How - Open What & Why (specify Input/Output, NO code skeleton/spoilers). Zero text emojis."
        )
        user_prompt = f"""Tạo bài tập tổng hợp trên lớp (thời lượng 30 phút) cho buổi học:
- Khóa học/Buổi: {session_id} - {session_title}
- Công nghệ: {tech_stack}
- Các nội dung trọng tâm đã học: {previous_lessons_text or 'Kiến thức cốt lõi của Session'}
- {domain_line}
- Phạm vi kiến thức bị cấm: {forbidden_scope or 'Không sử dụng kiến thức chưa học'}

Yêu cầu xuất ra định dạng Markdown chuẩn 4 phần như sau:
# Bài tập tổng hợp trên lớp: [{problem_label}]

## 1. Mục tiêu bài tập
- [2-3 gạch đầu dòng mục tiêu kỹ năng tổng hợp]

## 2. Mô tả bối cảnh & Yêu cầu bài toán (Input / Output)
- **Bối cảnh doanh nghiệp**: [Mô tả bối cảnh thực tế 2-3 câu]
- **Dữ liệu đầu vào (Input)**: [Quy định kiểu dữ liệu, cấu trúc tham số đầu vào]
- **Kết quả đầu ra (Output)**: [Quy định rõ kết quả trả về hoặc cập nhật hiển thị]

### Bảng ví dụ minh họa Input/Output:
| Trường hợp (Case) | Dữ liệu đầu vào (Input) | Kết quả kỳ vọng (Expected Output) | Ghi chú nghiệp vụ |
| :--- | :--- | :--- | :--- |
| **Trường hợp 1 (Chuẩn)** | `...` | `...` | Luồng thành công bình thường. |
| **Trường hợp 2 (Ngoại lệ)** | `...` | `...` | Xử lý lỗi hoặc dữ liệu biên an toàn. |

## 3. Các bước thực hiện & Quy định kỹ thuật
- **Tài nguyên & Môi trường**: Thực thi trên {tech_stack}.
- **Yêu cầu kỹ thuật**:
  - Học viên tự chủ động thiết kế thuật toán và cấu trúc mã nguồn (Closed How).
  - Bắt lỗi dữ liệu biên và xử lý ngoại lệ an toàn.
  - Tuân thủ quy chuẩn đặt tên biến/hàm và Clean Code.

## 4. Checklist đánh giá kết quả (Nghiệm thu)
- [ ] Xây dựng hoàn chỉnh chương trình đáp ứng đúng bối cảnh nghiệp vụ doanh nghiệp.
- [ ] Trả về kết quả Output chính xác theo đúng bảng ví dụ minh họa.
- [ ] Bắt lỗi ngoại lệ và xử lý dữ liệu biên an toàn không gây crash chương trình.
- [ ] Mã nguồn đạt chuẩn Clean Code, đặt tên biến/hàm đúng quy chuẩn và có chú thích rõ ràng.
"""

    # Quy tắc của bài 16 (bố cục 4 mục, từ cấm, không thẻ ngoặc vuông/chữ HOA...) nằm trong skill, một nguồn duy nhất.
    if allowed_scope:
        user_prompt += f"\n- Phạm vi kiến thức được dùng (chỉ dùng những gì trong đây): {allowed_scope}"
    user_prompt = with_pipeline_rules(user_prompt, INCLASS_SKILL)
    response = call_llm(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        agent_name="InClass_Synthesis_Exercise_Agent",
        session_id=session_id
    )
    if response:
        content = response.strip()
        if content.startswith("```markdown"):
            content = content[11:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        return sanitize_homework_markdown(content)

    return f"""# Bài tập tổng hợp trên lớp: Xây dựng {module_label}

## 1. Mục tiêu bài tập
- Vận dụng tổng hợp toàn bộ kiến thức trong {session_title} để giải quyết bài toán phần mềm thực tế.
- Triển khai chức năng nghiệp vụ hoàn chỉnh trên nền tảng {tech_stack}.

## 2. Mô tả bối cảnh & Yêu cầu bài toán (Input / Output)
- **Bối cảnh doanh nghiệp**: {context_phrase}, cần xây dựng mô-đun xử lý dữ liệu tích hợp theo các bài học đã học.
- **Dữ liệu đầu vào (Input)**: Dữ liệu đối tượng và tham số đầu vào hợp lệ.
- **Kết quả đầu ra (Output)**: Kết quả tính toán hoặc cập nhật giao diện chính xác.

### Bảng ví dụ minh họa Input/Output:
| Trường hợp (Case) | Dữ liệu đầu vào (Input) | Kết quả kỳ vọng (Expected Output) | Ghi chú nghiệp vụ |
| :--- | :--- | :--- | :--- |
| **Trường hợp 1 (Chuẩn)** | Dữ liệu mẫu chuẩn | Kết quả xử lý thành công | Luồng bình thường |
| **Trường hợp 2 (Ngoại lệ)** | Dữ liệu không hợp lệ | Thông báo lỗi cụ thể | Kiểm soát ngoại lệ |

## 3. Các bước thực hiện & Quy định kỹ thuật
- **Tài nguyên & Môi trường**: Thực thi trên môi trường {tech_stack}.
- **Yêu cầu kỹ thuật**:
  - Tự chủ động xây dựng giải thuật xử lý logic theo chuẩn Clean Code.
  - Bắt lỗi dữ liệu biên an toàn.

## 4. Checklist đánh giá kết quả (Nghiệm thu)
- [ ] Hoàn thành mã nguồn đáp ứng đúng 100% yêu cầu nghiệp vụ.
- [ ] Đạt kết quả chính xác theo bảng test cases mẫu.
- [ ] Xử lý ngoại lệ an toàn không crash ứng dụng.
"""


# Mục chấm của bài 16 (tổng 100 + Bonus 10), ghép bằng render_criteria nên cùng định dạng `####` với 15 bài còn lại.
_INCLASS_RUBRIC_CODE = [
    ("Triển khai logic nghiệp vụ", 40, "Đáp ứng đúng 100% yêu cầu Input/Output theo bảng ví dụ."),
    ("Cấu trúc mã nguồn và Clean Code", 25, "Đặt tên đúng quy chuẩn, chú thích giải thích rõ ràng."),
    ("Xử lý dữ liệu biên và ngoại lệ", 25, "Kiểm soát lỗi dữ liệu đầu vào, không crash ứng dụng."),
    ("Trình bày và giải thích cách làm", 10, "Giải thích được lựa chọn cấu trúc điều khiển đã dùng."),
]
_INCLASS_RUBRIC_NON_CODE = [
    ("Phân tích và đặc tả nghiệp vụ", 40, "Đầy đủ kịch bản, Actor, Input/Output theo yêu cầu."),
    ("Sơ đồ quy trình và chuẩn hóa", 25, "Sơ đồ Mermaid/UML đúng cú pháp, trực quan."),
    ("Xử lý kịch bản ngoại lệ và rủi ro", 25, "Kiểm soát tốt các trường hợp lỗi và dữ liệu biên."),
    ("Trình bày và giải thích cách làm", 10, "Giải thích được lựa chọn mô hình hóa đã dùng."),
]


def inclass_criteria(is_non_code: bool) -> str:
    """Tiêu chí chấm bài 16: dùng render_criteria (định dạng `####` + Bonus), không còn bảng 40/30/30 cứng."""
    rows = _INCLASS_RUBRIC_NON_CODE if is_non_code else _INCLASS_RUBRIC_CODE
    return render_criteria({"title": "Bài tập tổng hợp trên lớp", "level_label": "Tổng hợp",
                            "rubric_sections": rubric_sections_for(rows)})


def _scope_line(scope: str, limit: int = 600) -> str:
    text = re.sub(r"\s+", " ", str(scope or "")).strip()
    return (text[:limit] + "...") if len(text) > limit else text


def render_suite_contract(session_id: str, session_title: str, tech_stack: str, domain_name: str,
                          allowed_scope: str, forbidden_scope: str, packages: Dict[int, ExercisePackage]) -> str:
    """`HOP_DONG_CHUNG.md`: hợp đồng chung của bộ bài tập, dựng tất định từ đáp án mẫu đã nghiệm thu (không gọi model)."""
    language = fence_language(tech_stack)
    shared: Dict[str, Dict[str, set]] = {}
    for idx in sorted(packages):
        for rel, code in packages[idx].solution_files.items():
            if not rel.endswith(".py") or re.match(r"^(tests/)?test_[^/]+\.py$", rel):
                continue
            for name, params in collect_function_signatures(code, language).items():
                shared.setdefault(name, {}).setdefault(params, set()).add(idx)
    multi = {n: v for n, v in shared.items() if len({i for ids in v.values() for i in ids}) > 1}
    lines = [
        f"# Hợp đồng chung của bộ bài tập - {session_id}: {session_title}", "",
        "Tài liệu cho giảng viên và bộ sinh. Các bài trong buổi dùng chung hàm, quy ước và phạm vi kiến thức dưới đây; "
        "bài sau chép nguyên văn mã nền của bài trước, không viết lại với chữ ký khác.", "",
        "## 1. Bối cảnh", "",
        f"- Công nghệ: {tech_stack}",
        f"- Domain nghiệp vụ thống nhất của buổi: {domain_name}", "",
        "## 2. Quy ước mã nguồn", "",
        "- Định danh (biến, hàm, lớp) viết bằng tiếng Anh; chú thích và thông báo in ra viết bằng tiếng Việt có dấu.",
        "- Thụt lề, đặt tên và nhãn khối mã theo chuẩn ngôn ngữ của môn (core/code_style.py).",
        "- Mã nền có sẵn trong starter nằm giữa hai dòng `Mã nền (có sẵn, KHÔNG sửa)` và `HẾT MÃ NỀN`; bộ kiểm phạm vi bỏ qua khối này.",
        "- Mỗi bài có bộ test pytest giống hệt nhau ở starter và đáp án mẫu.", "",
        "## 3. Phạm vi kiến thức", "",
        f"- Được dùng: {_scope_line(allowed_scope) or 'những gì đã dạy đến buổi này'}",
        f"- Chưa được dạy (cấm trong starter và đáp án): {_scope_line(forbidden_scope) or 'không khai báo'}", "",
        "## 4. Hàm dùng chung giữa các bài", "",
    ]
    if multi:
        lines += ["| Hàm | Chữ ký | Có trong bài |", "| :--- | :--- | :--- |"]
        for name in sorted(multi):
            for params, ids in sorted(multi[name].items()):
                lines.append(f"| `{name}` | `({params})` | {', '.join(str(i) for i in sorted(ids))} |")
        lines += ["", "Một hàm xuất hiện ở nhiều bài phải giữ cùng tên và cùng hình dạng tham số."]
    else:
        lines.append("Chưa có hàm nào xuất hiện ở từ 2 bài trở lên.")
    lines.append("")
    return "\n".join(lines)


def rebuild_rubric_summary(homework_dir: Union[str, Path], session_title: str) -> Optional[Path]:
    """Dựng lại `tieu_chi_danh_gia.md` từ tiêu chí của từng bài (nguồn duy nhất), để bản tổng hợp không lệch sau khi sửa một bài."""
    root = Path(homework_dir)
    folders = sorted((p for p in root.iterdir() if p.is_dir() and re.match(r"^\d+_", p.name)), key=lambda p: int(p.name.split("_")[0]))
    if not folders:
        return None
    parts = [f"# BẢNG TIÊU CHÍ ĐÁNH GIÁ TỔNG HỢP (100đ) - {session_title}\n"]
    for folder in folders:
        rubric = folder / "tieu_chi_cham_diem_ai.md"
        brief = folder / "de_bai_bai_tap.md"
        if not rubric.is_file():
            continue
        title = folder.name
        if brief.is_file():
            m = re.search(r"^##\s*<center>(.*?)</center>", brief.read_text(encoding="utf-8"), flags=re.M)
            title = m.group(1).strip() if m else title
        parts.append(f"## {title}\n\n{rubric.read_text(encoding='utf-8').strip()}\n\n---\n")
    out = root / "tieu_chi_danh_gia.md"
    out.write_text("\n".join(parts), encoding="utf-8")
    return out


def resolve_signature_drift(packages: Dict[int, ExercisePackage], language: str) -> List[str]:
    """Hai nhóm bài sinh song song định nghĩa cùng tên hàm với chữ ký khác nhau: giữ chữ ký của bài có số nhỏ nhất, đổi tên
    hàm ở các bài còn lại (tất định, không gọi model) trong starter, đáp án, đề, tiêu chí và hướng dẫn. Trả danh sách ghi chú."""
    sigs: Dict[str, Dict[str, set]] = {}
    for idx, pkg in packages.items():
        for rel, code in pkg.solution_files.items():
            if not rel.endswith(".py") or re.match(r"^(tests/)?test_[^/]+\.py$", rel):
                continue
            for name, params in collect_function_signatures(code, language).items():
                sigs.setdefault(name, {}).setdefault(params, set()).add(idx)
    taken = set(sigs)
    notes: List[str] = []
    for name, variants in sorted(sigs.items()):
        if len(variants) < 2:
            continue
        keep = min(variants, key=lambda params: min(variants[params]))
        for params, ids in sorted(variants.items()):
            if params == keep:
                continue
            first = re.sub(r"\W+", "_", params.split(",")[0].split("=")[0].split(":")[0].strip()) or "v2"
            new = f"{name}_by_{first}"
            while new in taken:
                new += "_2"
            taken.add(new)
            pattern = re.compile(rf"\b{re.escape(name)}\b")
            for idx in ids:
                pkg = packages[idx]
                pkg.starter_files = {k: pattern.sub(new, v) for k, v in pkg.starter_files.items()}
                pkg.solution_files = {k: pattern.sub(new, v) for k, v in pkg.solution_files.items()}
                pkg.brief_md, pkg.criteria_md, pkg.guide_md = (pattern.sub(new, t) for t in (pkg.brief_md, pkg.criteria_md, pkg.guide_md))
            notes.append(f"`{name}({params})` ở bài {', '.join(str(i) for i in sorted(ids))} đổi tên thành `{new}` (bài {min(variants[keep])} giữ chữ ký `({keep})`)")
    return notes


def suite_signature_issues(packages: Dict[int, ExercisePackage], language: str) -> Dict[int, List[str]]:
    """Lệch chữ ký hàm giữa các bài của bộ (find_signature_drift trên đáp án mẫu); trả {số bài: danh sách lỗi}."""
    files: Dict[str, str] = {}
    for idx in sorted(packages):
        files.update(shared_base_from_package(packages[idx]))
    issues: Dict[int, List[str]] = {}
    for drift in find_signature_drift(files, language):
        involved = sorted({int(m.group(1)) for sig_files in drift.signatures.values() for p in sig_files
                           if (m := re.match(r"^bai_(\d+)/", p))})
        targets = involved[1:] or involved  # bài đầu tiên là gốc; các bài sau mới là bài lệch
        for idx in targets:
            issues.setdefault(idx, []).append(
                f"Lệch chữ ký hàm giữa các bài ({', '.join(str(i) for i in involved)}): {drift}; "
                "chép nguyên văn chữ ký từ mã nền hoặc đặt tên khác"
            )
    return issues


def generate_session_homework_suite(
    session_id: str,
    session_title: str,
    tech_stack: str,
    previous_lessons_text: str = "",
    forbidden_scope: str = "",
    chosen_domain: Optional[str] = None,
    course_dir: Optional[Path] = None,
    session_dir_path: Optional[Union[str, Path]] = None,
    total_exercises: int = 15,
    allowed_scope: str = ""
) -> List[Dict[str, Any]]:
    """
    Generates a full suite of 15 homework assignments for a session
    strictly centered around a SINGLE UNIFIED BUSINESS DOMAIN (Session Domain Anchor)
    distributed across 5 Bloom taxonomy levels (3 exercises per level),
    plus 1 in-class synthesis exercise.

    Môn lập trình có bộ chạy test (Python/pytest): bài 1..15 là GÓI đầy đủ, sinh theo nhóm phụ thuộc
    (`generation_groups`): bài 1 trước, rồi các nhóm 3 bài chạy song song, bài trong nhóm chạy lần lượt để bài sau
    chép mã nền của bài trước. Số lần gọi model tối đa: 15 bài x 3 lần nghiệm thu = 45, cộng 1 lần cho bài 16
    (và 1 lần cho mỗi bài phải lùi về đường cũ); hợp đồng chung `HOP_DONG_CHUNG.md` và kiểm lệch chữ ký là tất định,
    không tốn thêm lần gọi. `allowed_scope`/`forbidden_scope` được truyền xuống vòng nghiệm thu để quét phạm vi mã.
    """
    domain_blueprint = get_domain_for_session(session_id, session_title, chosen_domain or "")
    unified_domain = domain_blueprint.get("domain_id", "SHOPEE_FOOD")
    unified_domain_name = domain_blueprint.get("name_vi", "Hệ thống Đặt đồ ăn ShopeeFood")

    # 15 bài phân theo 5 tầng nhận thức Bloom trên MỘT DOMAIN THỐNG NHẤT. `pdf_level`
    # ánh xạ mỗi tầng sang 1 trong 4 cấu trúc bài tập theo RE_Tiêu chuẩn bài tập.pdf §III
    # — homework_creator.j2 render layout khác nhau theo pdf_level. Danh sách tầng nằm
    # ở SESSION_HOMEWORK_TIERS (hằng số cấp module) để core/pedagogy/bloom.py audit
    # được độ phủ Bloom trên đúng nguồn thật, không phải bản chép tay dễ trôi.
    levels = [
        (level_name, unified_domain, pdf_level)
        for level_name, pdf_level in SESSION_HOMEWORK_TIERS
    ]

    exercises_data = []
    print(f"\n[Homework Creator] Bắt đầu sinh bộ {total_exercises} bài tập về nhà + 1 bài tổng hợp cho {session_id} ({tech_stack}) theo Domain thống nhất [{unified_domain_name}]...")

    # Môn lập trình có bộ chạy test (hiện: Python/pytest): bài 1..15 là GÓI đầy đủ (đề, tiêu chí, starter,
    # đáp án mẫu, hướng dẫn) đã qua cổng harness. Ngôn ngữ khác giữ nguyên đường sinh đề + tiêu chí cũ.
    use_packages = package_supported(tech_stack, session_title)
    packages: Dict[int, ExercisePackage] = {}

    def _legacy_one(i: int) -> Dict[str, Any]:
        level_name, domain, pdf_level = levels[(i - 1) % len(levels)]
        return generate_homework_exercise(
            session_id=session_id, session_title=session_title, tech_stack=tech_stack,
            previous_lessons_text=previous_lessons_text, idx=i, level_name=level_name,
            chosen_domain=domain, forbidden_scope=forbidden_scope, total_exercises=total_exercises,
            pdf_level=pdf_level
        )

    def _gen_one(i: int, shared_base: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
        if use_packages and i <= LAST_PACKAGE_EXERCISE:
            res = _gen_package(i, shared_base)
            if res is not None:
                return res
            legacy = _legacy_one(i)
            legacy["package_issues"] = ["Không sinh được gói bài tập; dùng đề cũ chỉ có đề và tiêu chí, thiếu starter, đáp án mẫu và hướng dẫn giảng viên"]
            legacy["package_warnings"] = []
            return legacy
        return _legacy_one(i)

    def _gen_package(i: int, shared_base: Optional[Dict[str, str]] = None) -> Optional[Dict[str, Any]]:
        level_name, domain, pdf_level = levels[(i - 1) % len(levels)]

        def _llm(system_prompt: str, user_prompt: str) -> str:
            return call_llm(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                agent_name=f"Exercise_Package_Ex_{i}",
                session_id=session_id
            )

        try:
            pkg = build_verified_package(
                session_id, session_title, tech_stack, previous_lessons_text, i, level_name, pdf_level,
                forbidden_scope, allowed_scope=allowed_scope, chosen_domain=domain, llm=_llm,
                shared_base=shared_base
            )
        except Exception as e:
            print(f"  ! Không sinh được gói bài tập {i}, dùng đề cũ: {e}")
            return None
        if not (pkg.brief_md and pkg.criteria_md and pkg.starter_files and pkg.solution_files):
            print(f"  ! Gói bài tập {i} không dùng được ({'; '.join(pkg.issues[:2])}), dùng đề cũ")
            return None
        packages[i] = pkg
        return {
            "idx": i,
            "level_name": level_name,
            "chosen_domain": domain,
            "de_bai_content": pkg.brief_md,
            "tieu_chi_content": pkg.criteria_md,
            "title": _exercise_title(i, domain, level_name),
            "package_issues": list(pkg.issues),
            "package_warnings": list(pkg.warnings),
        }

    def _run_group(group: List[int], seed_base: Dict[str, str]) -> List[Dict[str, Any]]:
        """Các bài của một nhóm chạy lần lượt; mỗi bài nhận mã nền của bài 1 và của các bài trước trong nhóm."""
        base = dict(seed_base)
        done: List[Dict[str, Any]] = []
        for i in group:
            try:
                res = _gen_one(i, dict(base))
            except Exception as e:
                print(f"  ! Lỗi khi sinh bài tập về nhà {i}: {e}")
                continue
            done.append(res)
            if i in packages:
                base.update(shared_base_from_package(packages[i]))
        return done

    if use_packages:
        groups = generation_groups(total_exercises)
        seed_base: Dict[str, str] = {}
        if groups:
            exercises_data.extend(_run_group(groups[0], seed_base))  # bài 1 một mình: nguồn mã nền cho cả buổi
            if 1 in packages:
                seed_base = shared_base_from_package(packages[1])
        rest = groups[1:]
        if rest:
            with ThreadPoolExecutor(max_workers=min(len(rest), 5)) as executor:
                futures = [executor.submit(_run_group, g, seed_base) for g in rest]
                for f in futures:
                    try:
                        exercises_data.extend(f.result())
                    except Exception as e:
                        print(f"  ! Lỗi khi sinh nhóm bài tập về nhà: {e}")
    else:
        # Parallel generation of homework exercises (đường cũ, không có mã nền chung)
        with ThreadPoolExecutor(max_workers=min(max(total_exercises, 1), 8)) as executor:
            futures = [executor.submit(_gen_one, i) for i in range(1, total_exercises + 1)]
            for f in futures:
                try:
                    exercises_data.append(f.result())
                except Exception as e:
                    print(f"  ! Lỗi khi sinh bài tập về nhà: {e}")

    exercises_data.sort(key=lambda x: x.get("idx", 0))

    # Lệch chữ ký hàm giữa các nhóm sinh song song: đổi tên tất định trước, phần còn lệch mới ghi vào danh sách cần duyệt tay
    if packages:
        for note in resolve_signature_drift(packages, fence_language(tech_stack)):
            print(f"  [Homework Creator] Lệch chữ ký đã tự xử lý: {note}")
        for ex in exercises_data:
            pkg = packages.get(ex.get("idx"))
            if pkg is not None:
                ex["de_bai_content"], ex["tieu_chi_content"] = pkg.brief_md, pkg.criteria_md
        by_idx = {ex["idx"]: ex for ex in exercises_data}
        for idx, msgs in suite_signature_issues(packages, fence_language(tech_stack)).items():
            if idx in by_idx:
                by_idx[idx]["package_issues"] = list(by_idx[idx].get("package_issues", [])) + msgs

    # Bài tổng hợp trên lớp (bài 16)
    inclass_ex_content = ""
    try:
        inclass_ex_content = generate_inclass_synthesis_exercise(
            session_id=session_id,
            session_title=session_title,
            tech_stack=tech_stack,
            previous_lessons_text=previous_lessons_text,
            chosen_domain=unified_domain,
            forbidden_scope=forbidden_scope,
            allowed_scope=allowed_scope
        )
    except Exception as e:
        print(f"  ! Lỗi khi sinh bài tập tổng hợp trên lớp: {e}")

    # Determine target output directory
    target_homework_dir = None
    if session_dir_path:
        target_homework_dir = Path(session_dir_path) / folder_name("homework")
    elif course_dir:
        target_homework_dir = course_dir / session_id / folder_name("homework")

    # Export to disk if destination is provided
    if target_homework_dir:
        target_homework_dir.mkdir(parents=True, exist_ok=True)

        # 1. Cleanup previous exercise folders and empty stub files
        shutil.rmtree(target_homework_dir / TEACHER_DIR, ignore_errors=True)
        for item in list(target_homework_dir.iterdir()):
            if item.is_dir() and (re.match(r"^bai_\d+$", item.name) or re.match(r"^\d+_", item.name)):
                try:
                    shutil.rmtree(item)
                except Exception:
                    pass
            elif item.is_file() and item.stat().st_size < 200:
                try:
                    item.unlink()
                except Exception:
                    pass

        # 2. Export tiered exercise subfolders with descriptive names
        valid_folder_names = []
        review_items = []
        for ex in exercises_data:
            idx = ex["idx"]
            prefix = LEVEL_PREFIXES.get(idx, f"{idx}_bai_tap")
            pkg = packages.get(idx)
            if pkg is not None:
                slug = slugify_vietnamese(pkg.title, max_words=5)
            else:
                slug = extract_exercise_slug(ex["de_bai_content"], ex.get("chosen_domain", "bai_tap"))
            exercise_folder = f"{prefix}_{slug}"
            valid_folder_names.append(exercise_folder)
            ex_folder = target_homework_dir / exercise_folder
            ex_folder.mkdir(parents=True, exist_ok=True)

            package_written = False
            if pkg is not None:
                try:
                    write_exercise_package(pkg, target_homework_dir, exercise_folder)
                    package_written = True
                except Exception as e:
                    ex["package_issues"] = list(ex.get("package_issues", [])) + [f"Không ghi được gói bài tập: {e}"]
            if ex.get("package_issues") or ex.get("package_warnings"):
                review_items.append({
                    "idx": idx, "title": ex.get("title", ""), "folder": exercise_folder,
                    "issues": ex.get("package_issues", []), "warnings": ex.get("package_warnings", []),
                })
            if package_written:
                continue

            # Write standard student assignment file
            with open(ex_folder / "de_bai_bai_tap.md", "w", encoding="utf-8") as f:
                f.write(ex["de_bai_content"])

            # Write standard grading rubric file
            with open(ex_folder / "tieu_chi_cham_diem_ai.md", "w", encoding="utf-8") as f:
                f.write(ex["tieu_chi_content"])

        if use_packages:
            write_manual_review_file(target_homework_dir, review_items)
            if packages:
                (target_homework_dir / CONTRACT_FILE).write_text(
                    render_suite_contract(session_id, session_title, tech_stack, unified_domain_name,
                                          allowed_scope, forbidden_scope, packages),
                    encoding="utf-8", newline="\n")

        # 3. Export folder 16: In-Class Synthesis Exercise
        rubric_16 = ""
        is_non_code = is_non_code_subject(tech_stack=tech_stack, session_title=session_title)
        if inclass_ex_content:
            folder_16_name = INCLASS_FOLDER
            valid_folder_names.append(folder_16_name)
            folder_16 = target_homework_dir / folder_16_name
            folder_16.mkdir(parents=True, exist_ok=True)
            with open(folder_16 / "de_bai_bai_tap.md", "w", encoding="utf-8") as f:
                f.write(inclass_ex_content)
            rubric_16 = inclass_criteria(is_non_code)
            with open(folder_16 / "tieu_chi_cham_diem_ai.md", "w", encoding="utf-8") as f:
                f.write(rubric_16)

        # 4. tieu_chi_danh_gia.md: bản tổng hợp dựng từ tiêu chí của từng bài (nguồn duy nhất, không lệch khi sửa một bài)
        rebuild_rubric_summary(target_homework_dir, session_title)

        # 5. Post-generation Review & Auto-Cleanup Pipeline
        try:
            from agents.reviewers.homework_reviewer import (
                review_session_homework,
                cleanup_redundant_homework_assets
            )
            # Rà soát và xóa sạch các file/thư mục thừa
            cleanup_redundant_homework_assets(target_homework_dir, valid_folder_names=valid_folder_names)
            # Chấm điểm và audit toàn diện
            review_res = review_session_homework(target_homework_dir, auto_cleanup=True,
                                                 expected_exercises=min(total_exercises, LAST_PACKAGE_EXERCISE))
            print(f"  ✓ [Homework Reviewer] Trạng thái: {review_res['status']} ({review_res['score']}/100đ) - {review_res['total_folders']} thư mục, {review_res['total_root_files']} files gốc.")
            if review_res.get("deleted_assets", {}).get("deleted_files") or review_res.get("deleted_assets", {}).get("deleted_folders"):
                print(f"  [Post-Audit Cleanup] Đã tự động dọn dẹp các tệp dư thừa: {review_res['deleted_assets']}")
        except Exception as e:
            print(f"  ! [Homework Reviewer] Cảnh báo kiểm định: {e}")

        print(f"  ✓ Đã lưu hoàn tất {len(exercises_data)} bài tập về nhà + 1 bài tổng hợp vào: {target_homework_dir}")

    return exercises_data
