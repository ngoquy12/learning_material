"""
core/pm_ks26_importer.py
Nhập PM thô của khung KS26 (workbook nhiều sheet) vào đúng template PM của agent.

Toàn bộ quy trình là XÁC ĐỊNH (không gọi LLM): đọc sheet chi tiết của môn, đọc sheet
"Theo dõi giảm tải", điền các cột còn thiếu (đã học / cấm / kết quả mong đợi) rồi
dùng lại hàm xuất sẵn có của agent. Không gắn cứng tên môn hay công nghệ nào.
"""

import os
import re
from typing import Any, Dict, List, Optional, Tuple

import openpyxl

from agents.pm_generator_agent import export_pm_to_excel, export_pm_to_markdown
from cli.curriculum_parser import parse_all_sessions, parse_program_structure_from_ptit

TEMPLATE_PATH = "templates/documents/PM_Template_Standard.xlsx"
MAX_SCOPE_CHARS = 600
_REDUCTION_KEY = "giảm tải"


# --------------------------------------------------------------------------- #
# Tiện ích đọc ô
# --------------------------------------------------------------------------- #
def _txt(value: Any) -> str:
    """Chuẩn hóa giá trị ô thành chuỗi (số nguyên không có đuôi .0)."""
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _find_header(ws, wanted: Tuple[str, ...], max_rows: int = 10):
    """Tìm dòng tiêu đề chứa tất cả tên cột trong `wanted`; trả (số_dòng, {tên: chỉ_số})."""
    for r_idx, row in enumerate(ws.iter_rows(min_row=1, max_row=max_rows, values_only=True), start=1):
        names = {_txt(c).lower(): i for i, c in enumerate(row) if _txt(c)}
        if all(w in names for w in wanted):
            return r_idx, names
    return None, {}


# --------------------------------------------------------------------------- #
# Tìm sheet
# --------------------------------------------------------------------------- #
def find_module_sheet(wb, course_id: str):
    """Trả về sheet chi tiết của môn `course_id` (không phải sheet theo dõi giảm tải)."""
    cid = course_id.strip().lower()
    for ws in wb.worksheets:
        if ws.title.strip().lower().startswith(cid) and _REDUCTION_KEY not in ws.title.lower():
            return ws
    marker = f"[module {cid}]"
    for ws in wb.worksheets:
        first = _txt(ws.cell(row=1, column=1).value).lower()
        if first.startswith(marker) and _REDUCTION_KEY not in ws.title.lower():
            return ws
    raise ValueError(
        f"Không tìm thấy sheet chi tiết của môn {course_id} trong tệp Excel "
        f"(cần sheet có tên bắt đầu bằng '{course_id}' hoặc ô đầu '[MODULE {course_id}]')."
    )


def _find_reduction_sheet(wb, course_id: str):
    cid = course_id.strip().lower()
    for ws in wb.worksheets:
        t = ws.title.strip().lower()
        if t.startswith(cid) and _REDUCTION_KEY in t:
            return ws
    return None


# --------------------------------------------------------------------------- #
# Đọc sheet môn
# --------------------------------------------------------------------------- #
def _stt_numbers(stt: str) -> List[int]:
    return [int(n) for n in re.findall(r"\d+", stt)]


def parse_module_sheet(ws) -> List[Dict[str, Any]]:
    """Đọc sheet chi tiết môn thành danh sách session theo schema `pm_data` của agent."""
    h_row, cols = _find_header(ws, ("stt", "hình thức học"))
    if not h_row:
        raise ValueError(
            f"Sheet '{ws.title}' không có dòng tiêu đề 'STT | Hình thức học | ...' trong 10 dòng đầu."
        )

    def col(name: str) -> Optional[int]:
        return cols.get(name)

    c_stt, c_ht = col("stt"), col("hình thức học")
    c_title, c_les = col("nội dung"), col("lesson")
    c_ltitle, c_detail, c_note = col("tiêu đề bài học"), col("nội dung chi tiết"), col("note")

    def cell(row, idx):
        return _txt(row[idx]) if idx is not None and idx < len(row) else ""

    sessions: List[Dict[str, Any]] = []
    current = None
    for row in ws.iter_rows(min_row=h_row + 1, values_only=True):
        if not any(c is not None and _txt(c) for c in row):
            continue
        stt = cell(row, c_stt)
        if stt:
            nums = _stt_numbers(stt)
            if not nums:
                continue
            hinh_thuc = cell(row, c_ht)
            title = cell(row, c_title)
            if len(nums) > 1:
                title = f"{title} (Session {nums[0]}-{nums[-1]})"
            current = {
                "session_num": nums[0],
                "session_count": len(nums),
                "hinh_thuc": hinh_thuc,
                "title": title,
                "content_scope": cell(row, c_note),
                "expected_outcome": "",
                "forbidden_scope": "",
                "allowed_scope": "",
                "lessons": [],
            }
            sessions.append(current)
        lesson_no = cell(row, c_les)
        if current is not None and lesson_no:
            detail = cell(row, c_detail)
            l_title = cell(row, c_ltitle) or detail.split(":", 1)[0].strip()
            if not (l_title or detail):
                continue
            nums = _stt_numbers(lesson_no)
            current["lessons"].append({
                "lesson_num": nums[0] if nums else len(current["lessons"]) + 1,
                "title": l_title,
                "content_scope": detail,
                "expected_outcome": "",
                "forbidden_scope": "",
                "allowed_scope": "",
            })
    if not sessions:
        raise ValueError(f"Sheet '{ws.title}' không có session nào để nhập.")
    return sessions


def read_reduction_tracking(wb, course_id: str) -> List[Dict[str, str]]:
    """Đọc sheet 'Theo dõi giảm tải' của môn; không có sheet thì trả []."""
    ws = _find_reduction_sheet(wb, course_id)
    if ws is None:
        return []
    h_row, cols = _find_header(ws, ("kiến thức", "hướng xử lý"))
    if not h_row:
        return []
    keys = {"topic": "kiến thức", "direction": "hướng xử lý", "moved_to": "chuyển đến",
            "importance": "mức quan trọng", "status": "trạng thái", "note": "ghi chú"}
    out = []
    for row in ws.iter_rows(min_row=h_row + 1, values_only=True):
        rec = {k: (_txt(row[cols[n]]) if n in cols and cols[n] < len(row) else "")
               for k, n in keys.items()}
        if rec["topic"]:
            out.append(rec)
    return out


# --------------------------------------------------------------------------- #
# Điền phạm vi
# --------------------------------------------------------------------------- #
def _cut(text: str, limit: int) -> str:
    """Cắt `text` về tối đa `limit` ký tự, ưu tiên ranh giới ',', ';' hoặc khoảng trắng."""
    if len(text) <= limit:
        return text
    head = text[:limit]
    pos = max(head.rfind(","), head.rfind(";"), head.rfind(" "))
    return (head[:pos] if pos > 0 else head).rstrip(" ,;") + "..."


def _join_capped(prefix: str, items: List[str], limit: int = MAX_SCOPE_CHARS) -> str:
    """Ghép các mục bằng '; ' và cắt ở ranh giới mục nếu vượt `limit`."""
    out = prefix
    for i, item in enumerate(items):
        cand = out + ("; " if i else "") + item
        if len(cand) > limit:
            if i == 0:
                return _cut(cand, limit)
            return out + "..."
        out = cand
    return out


def _allowed(prior: str, learned: List[str]) -> str:
    """'ĐÃ HỌC: ...' giữ kiến thức nền ở đầu và các mục GẦN NHẤT nếu phải rút gọn."""
    prefix = "ĐÃ HỌC: "
    head = [prior] if prior else []
    if not head and not learned:
        return prefix + "Chưa có."
    budget = MAX_SCOPE_CHARS - len(prefix) - sum(len(h) + 2 for h in head) - 5
    kept: List[str] = []
    used = 0
    for item in reversed(learned):
        used += len(item) + 2
        if used > budget:
            break
        kept.append(item)
    kept.reverse()
    dropped = len(kept) < len(learned)
    return _join_capped(prefix, head + (["..."] if dropped and kept else []) + kept)


def _is_theory(sess: Dict[str, Any]) -> bool:
    return bool(sess.get("lessons")) or "lý thuyết" in str(sess.get("hinh_thuc", "")).lower()


def fill_scopes(sessions: List[Dict[str, Any]], prior_knowledge: str,
                reductions: List[Dict[str, str]]) -> None:
    """Điền xác định các cột còn thiếu: ĐÃ HỌC, CẤM, kết quả mong đợi (sửa tại chỗ)."""
    prior = (prior_knowledge or "").strip().rstrip(".;")
    moved = []
    for r in reductions or []:
        d = r.get("direction", "").strip().lower()
        if d in ("chuyển môn khác", "bỏ"):
            item = r["topic"]
            if re.search(r"\w", r.get("moved_to", "")):
                item += f" (chuyển sang {r['moved_to']})"
            moved.append(item)

    theory_idx = [i for i, s in enumerate(sessions) if _is_theory(s)]

    for i, sess in enumerate(sessions):
        before = [sessions[j]["title"] for j in theory_idx if j < i]
        later = [sessions[j]["title"] for j in theory_idx if j > i]
        forbidden = _join_capped("CẤM: ", moved + later) if (moved or later) else "CẤM: Không có."
        title = sess.get("title", "")

        if not sess.get("allowed_scope"):
            sess["allowed_scope"] = _allowed(prior, before)
        if not sess.get("forbidden_scope"):
            sess["forbidden_scope"] = forbidden
        if not sess.get("expected_outcome"):
            sess["expected_outcome"] = (
                f"Giải thích và áp dụng được: {title}" if _is_theory(sess)
                else f"Hoàn thành sản phẩm của buổi: {title}"
            )

        prev_titles: List[str] = []
        for les in sess.get("lessons", []):
            if not les.get("allowed_scope"):
                les["allowed_scope"] = _allowed(prior, before + prev_titles)
            if not les.get("forbidden_scope"):
                les["forbidden_scope"] = forbidden
            if not les.get("expected_outcome"):
                les["expected_outcome"] = f"Giải thích và áp dụng được: {les['title']}"
            prev_titles.append(les["title"])


# --------------------------------------------------------------------------- #
# Đối chiếu ngân sách
# --------------------------------------------------------------------------- #
def _budget_kind(hinh_thuc: str) -> str:
    h = hinh_thuc.strip().lower()
    if "lý thuyết" in h:
        return "theory"
    if "mini" in h:
        return "mini_project"
    if "thực hành" in h:
        return "practice_total"
    if "hackathon" in h or h.startswith("thi"):
        return "exam"
    if "project" in h or "dự án" in h:
        return "project"
    return "other"


def check_budget(sessions: List[Dict[str, Any]], hours: Dict[str, Any]) -> List[str]:
    """So số buổi của PM thô với ngân sách khung; trả danh sách cảnh báo tiếng Việt."""
    labels = {"theory": "lý thuyết", "practice_total": "thực hành", "mini_project": "mini project",
              "exam": "thi/hackathon", "project": "project"}
    counts = {k: 0 for k in labels}
    total = 0
    for s in sessions:
        n = int(s.get("session_count", 1))
        total += n
        kind = _budget_kind(str(s.get("hinh_thuc", "")))
        if kind in counts:
            counts[kind] += n
    msgs = []
    for key, label in labels.items():
        if key in hours and int(hours[key]) != counts[key]:
            msgs.append(f"CẢNH BÁO: số buổi {label} trong PM thô là {counts[key]}, "
                        f"ngân sách khung chương trình là {hours[key]}.")
    if "total" in hours and int(hours["total"]) != total:
        msgs.append(f"CẢNH BÁO: tổng số buổi trong PM thô là {total}, "
                    f"ngân sách khung chương trình là {hours['total']}.")
    return msgs


# --------------------------------------------------------------------------- #
# Cổng kiểm tra và hàm chính
# --------------------------------------------------------------------------- #
def _verify_export(xlsx_path: str, sessions: List[Dict[str, Any]]) -> None:
    got = parse_all_sessions(xlsx_path)
    if len(got) != len(sessions):
        raise ValueError(
            f"Kiểm tra sau khi xuất không khớp: tệp đọc lại có {len(got)} session, "
            f"nguồn có {len(sessions)} session."
        )
    for g, s in zip(got, sessions):
        if len(g["lessons"]) != len(s["lessons"]):
            raise ValueError(
                f"Kiểm tra sau khi xuất không khớp: {s['title']} có {len(g['lessons'])} lesson "
                f"khi đọc lại, nguồn có {len(s['lessons'])} lesson."
            )


def import_ks26_pm(excel_path: str, course_id: str, student_profile: Dict[str, Any],
                   tech_stack_display: str, output_dir: str, output_name: str) -> Tuple[str, str]:
    """Nhập PM thô KS26 của một môn, xuất Excel + Markdown theo template PM của agent."""
    info = parse_program_structure_from_ptit(excel_path, course_id)
    if not info:
        raise ValueError(f"Không tìm thấy môn {course_id} trong các sheet khung chương trình của {excel_path}.")

    wb = openpyxl.load_workbook(excel_path, data_only=True)
    sessions = parse_module_sheet(find_module_sheet(wb, course_id))
    reductions = read_reduction_tracking(wb, course_id)
    profile = student_profile or {}
    # "prior_knowledge" là kiến thức nền cho cột ĐÃ HỌC; "background" chỉ là mô tả người học nên chỉ dùng khi thiếu.
    fill_scopes(sessions, profile.get("prior_knowledge") or profile.get("background", ""), reductions)

    for msg in check_budget(sessions, info.get("hours") or {}):
        print(msg)

    os.makedirs(output_dir, exist_ok=True)
    xlsx_path = os.path.join(output_dir, f"{output_name}.xlsx")
    md_path = os.path.join(output_dir, f"{output_name}.md")

    export_pm_to_markdown(sessions, course_id, info["course_name"], info["clos"], info["plos"],
                          md_path, tech_stack=tech_stack_display)
    export_pm_to_excel(sessions, course_id, info["course_name"], xlsx_path,
                       template_path=TEMPLATE_PATH, clos=info["clos"], plos=info["plos"],
                       student_profile=student_profile, tech_stack=tech_stack_display)

    _verify_export(xlsx_path, sessions)
    return xlsx_path, md_path
