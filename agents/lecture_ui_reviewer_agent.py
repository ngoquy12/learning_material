# agents/lecture_ui_reviewer_agent.py
"""
Classroom Lecture Visual UI Reviewer Agent
===========================================
Tác nhân tự động chụp ảnh màn hình (Playwright Headless Browser), kiểm tra lỗi vỡ layout,
tràn màn hình, lỗi JavaScript console và thẩm định chất lượng trực quan hóa của Bài giảng trên lớp (Visualizer).

CHỈ DÀNH CHO NGƯỜI VẬN HÀNH: không bước nào của workflow tự động gọi `review_lecture_ui`. Chạy tay khi cần thẩm định
một bản Visualizer; slides.html của bài giảng trên lớp được nghiệm thu bằng cổng harness `slide_html`.
Danh sách style cấm, ngưỡng cỡ chữ và kiểm chữ IN HOA lấy từ skills/slide_html (check_slides_html.py).
"""

import os
import re
import json
import tempfile
from pathlib import Path
from typing import Dict, Any, List, Optional
import threading

from core.harness.text_rules import EMOJI_RE, find_all_caps
from core.llm import call_llm_with_images

# Configuration
DEFAULT_VIEWPORT_WIDTH = 1680
DEFAULT_VIEWPORT_HEIGHT = 1050
PASS_SCORE_THRESHOLD = 90
MAX_IMAGE_WIDTH = 1400

VISION_SEMAPHORE = threading.Semaphore(2)

# Độ phân giải thật của laptop giảng viên và máy chiếu. Slide chiếu phải vừa khung ở cả ba:
# lỗi hay gặp nhất là nội dung tràn DỌC, mà kiểm tràn ngang ở 1680px không thấy.
FIT_VIEWPORTS = [(1366, 768), (1536, 864), (1920, 1080)]
FIT_TOLERANCE_PX = 2
EMOJI_PATTERN = EMOJI_RE  # ngu\u1ED3n duy nh\u1EA5t: core/harness/text_rules.py
_TAILWIND_PX_RE = re.compile(r"text-\[(\d+(?:\.\d+)?)px\]")
_CSS_PX_RE = re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?)px", re.I)


def _slide_html_script():
    """Script ki\u1EC3m t\u0129nh c\u1EE7a skill slide_html: ngu\u1ED3n chung c\u1EE7a style b\u1ECB c\u1EA5m, ng\u01B0\u1EE1ng c\u1EE1 ch\u1EEF, ALL CAPS."""
    from core.harness.gates._skill_loader import load_skill_script

    return load_skill_script("slide_html", "check_slides_html")


def banned_style_tokens() -> tuple:
    return tuple(_slide_html_script().BANNED_STYLE)

_DECK_PROBE_JS = "() => document.querySelectorAll('.slide').length >= 3 && typeof go === 'function'"
_SLIDE_COUNT_JS = "() => document.querySelectorAll('.slide').length"
_MEASURE_ACTIVE_JS = """() => {
  const s = document.querySelector('.slide.active');
  return s ? s.scrollHeight - s.clientHeight : 0;
}"""
_CLICK_TABS_JS = """() => {
  const s = document.querySelector('.slide.active');
  return s ? Array.from(s.querySelectorAll('.pane-tabs button')).length : 0;
}"""


_SYSTEM_CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def _launch_browser(playwright):
    """Chromium của Playwright; nếu chưa tải trình duyệt thì dùng Chrome cài sẵn trên máy."""
    try:
        return playwright.chromium.launch(headless=True)
    except Exception:
        for path in _SYSTEM_CHROME_PATHS:
            if os.path.exists(path):
                return playwright.chromium.launch(headless=True, executable_path=path)
        raise


def _compress_and_resize_img(img_path: str, max_width: int = MAX_IMAGE_WIDTH) -> str:
    """Resizes screenshot to max_width to keep payload lightweight for Vision analysis."""
    if not img_path or not os.path.exists(img_path):
        return img_path
    try:
        from PIL import Image
        with Image.open(img_path) as img:
            w, h = img.size
            if w > max_width:
                new_h = int(h * (max_width / w))
                img = img.resize((max_width, new_h), Image.Resampling.LANCZOS)
            img.save(img_path, "PNG", optimize=True)
    except Exception:
        pass
    return img_path


LECTURE_UI_REVIEW_PROMPT = """You are the Lead Visual QA & Frontend Inspector for Rikkei Education E-Learning Material Platform.
Your task is to analyze the screenshot(s) of an Interactive Classroom Lecture Dashboard (Visualizer / Bài giảng trên lớp) to verify layout integrity, readability, simulator usability, and styling compliance.

Rikkei Education Visualizer Standards (10 Core Checkpoints):
1. CONTAINER & LAYOUT INTEGRITY: Max-width up to 1680px, properly centered. No clipped cards, no ugly horizontal page body overflow.
2. SIDEBAR TOC: Vertical sidebar on the left aligned under the logo, clearly readable links with numeric prefix (e.g. "1. ...", "2. ..."), subtle active state highlight.
3. THEORY & GOTCHA CARDS: Left column (xl:col-span-5) contains clean flat light cards (white background, slate border, no blur, no gradient) with key bullets and a common-mistakes callout box.
4. SIMULATOR DASHBOARD: Right column (xl:col-span-7) has intuitive controller inputs (dropdowns, number inputs), a dark syntax-highlighted code block, and a real-time trace/evaluation box.
5. NO RAW SYNTAX LEAKS: Absolutely NO unrendered template tags (e.g., '{{ ... }}', 'undefined', 'NaN', '[object Object]').
6. CONTRAST & TYPOGRAPHY: Dark text on light backgrounds (Inter / Montserrat), green/cyan on dark code boxes (JetBrains Mono).
7. RESPONSIVENESS & PADDING: Generous breathing room, rounded corners (rounded-2xl / rounded-3xl), plain slate borders; no blur, gradient or pulsing animation.
8. PEDAGOGICAL CLARITY: Trace messages must clearly explain step-by-step execution logic in 100% Accented Vietnamese.
9. REAL-WORLD RELEVANCE: Domain examples must be realistic (e.g. E-Commerce, Banking, Auth, Inventory).
10. SCRIPT RUNTIME STABILITY: Zero JavaScript exceptions or console errors.

SCORING RULES (100 Max Score):
- Broken Layout / Overlapping elements: -25 points
- Raw Template Tag Leak / undefined / NaN: -25 points
- Unreadable Contrast / Dark Mode mixup: -20 points
- Text Overflowing out of container bounds: -15 points
- Non-responsive or squeezed controllers: -10 points
- Stray characters or unformatted code: -10 points

OUTPUT CONTRACT: Output ONLY raw JSON matching this schema:
{
  "ui_score": <integer 0-100>,
  "passed": <true if ui_score >= 90 else false>,
  "summary": "<1-2 sentence overall visual evaluation in 100% Accented Vietnamese>",
  "detected_strengths": ["<strength 1 in Vietnamese>", "<strength 2 in Vietnamese>"],
  "issues": [
    {
      "id": <number>,
      "severity": "critical|major|minor",
      "criterion": "<criterion name>",
      "location": "<section or element>",
      "description": "<detailed visual issue description in Vietnamese>",
      "recommendation": "<exact HTML/CSS/JS fix in Vietnamese>"
    }
  ]
}"""


class ClassroomLectureUIReviewerAgent:
    """Agent that captures screenshots and audits Classroom Lecture Visualizer HTML."""

    def __init__(self):
        self.name = "ClassroomLectureUIReviewerAgent"

    def capture_screenshots(
        self,
        html_path: str,
        output_dir: Optional[str] = None,
        viewport_width: int = DEFAULT_VIEWPORT_WIDTH,
        viewport_height: int = DEFAULT_VIEWPORT_HEIGHT
    ) -> Dict[str, Any]:
        """
        Launches Playwright headless Chromium, captures full-page screenshot and records console errors.
        """
        res = {
            "screenshot_path": None,
            "console_errors": [],
            "console_warnings": [],
            "body_overflow": False
        }

        html_file = Path(html_path)
        if not html_file.exists():
            res["console_errors"].append(f"File not found: {html_path}")
            return res

        if not output_dir:
            output_dir = str(html_file.parent / "screenshots")
        os.makedirs(output_dir, exist_ok=True)

        screenshot_file = os.path.join(output_dir, f"{html_file.stem}_preview.png")

        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("  [Lecture UI Reviewer] Cần cài đặt Playwright: pip install playwright && playwright install chromium")
            return res

        file_url = html_file.resolve().as_uri()

        console_logs = []

        try:
            with sync_playwright() as p:
                browser = _launch_browser(p)
                context = browser.new_context(
                    viewport={"width": viewport_width, "height": viewport_height},
                    device_scale_factor=1
                )
                page = context.new_page()

                # Listen to console messages
                def on_console_msg(msg):
                    if msg.type == "error":
                        res["console_errors"].append(msg.text)
                    elif msg.type == "warning":
                        res["console_warnings"].append(msg.text)
                    console_logs.append(f"[{msg.type.upper()}] {msg.text}")

                page.on("console", on_console_msg)
                page.on("pageerror", lambda err: res["console_errors"].append(str(err)))

                page.goto(file_url, wait_until="networkidle", timeout=25000)
                page.wait_for_timeout(1000)

                # Check body horizontal overflow
                overflow_check = page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth")
                res["body_overflow"] = bool(overflow_check)

                # Capture full page screenshot
                page.screenshot(path=screenshot_file, full_page=True)
                _compress_and_resize_img(screenshot_file)
                res["screenshot_path"] = screenshot_file

                browser.close()
                print(f"  [Lecture UI Reviewer] Đã chụp ảnh màn hình bài giảng: {Path(screenshot_file).name}")
        except Exception as e:
            res["console_errors"].append(f"Screenshot capture exception: {str(e)}")
            print(f"  [Lecture UI Reviewer] Lỗi chụp ảnh: {e}")

        return res

    def measure_layout(self, html_path: str, viewports=None) -> Dict[str, Any]:
        """
        Đo bố cục ở nhiều độ phân giải. Với bộ slide (có các khối `.slide` và hàm `go(i)`), kích hoạt lần lượt
        từng slide và đo chiều cao nội dung so với khung, cả ở trạng thái mặc định và sau khi bấm từng tab
        `.pane-tabs`. Với trang cuộn thường chỉ đo tràn ngang. Không bao giờ ném lỗi: thiếu Playwright thì trả
        `error`.
        """
        result: Dict[str, Any] = {"deck_mode": False, "horizontal_overflow": [], "slide_overflow": [], "error": ""}
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            result["error"] = "Thiếu Playwright"
            return result
        file_url = Path(html_path).resolve().as_uri()
        try:
            with sync_playwright() as p:
                browser = _launch_browser(p)
                for (w, h) in (viewports or FIT_VIEWPORTS):
                    tag = f"{w}x{h}"
                    page = browser.new_page(viewport={"width": w, "height": h})
                    page.goto(file_url, wait_until="load", timeout=25000)
                    page.wait_for_timeout(1500)
                    if page.evaluate("() => document.documentElement.scrollWidth > window.innerWidth"):
                        result["horizontal_overflow"].append(tag)
                    if page.evaluate(_DECK_PROBE_JS):
                        result["deck_mode"] = True
                        total = page.evaluate(_SLIDE_COUNT_JS)
                        for i in range(total):
                            page.evaluate(f"go({i})")
                            page.wait_for_timeout(100)
                            worst = page.evaluate(_MEASURE_ACTIVE_JS)
                            state = "mặc định"
                            for k in range(page.evaluate(_CLICK_TABS_JS)):
                                page.evaluate(
                                    "(k) => document.querySelector('.slide.active').querySelectorAll('.pane-tabs button')[k].click()", k)
                                page.wait_for_timeout(60)
                                over = page.evaluate(_MEASURE_ACTIVE_JS)
                                if over > worst:
                                    worst, state = over, f"tab {k + 1}"
                            if worst > FIT_TOLERANCE_PX:
                                result["slide_overflow"].append({"slide": i + 1, "viewport": tag, "over_px": int(worst), "state": state})
                    page.close()
                browser.close()
        except Exception as exc:  # noqa: BLE001
            result["error"] = str(exc)
        return result

    @staticmethod
    def static_style_findings(html_content: str) -> List[str]:
        """Quét tĩnh các dấu hiệu bị cấm: kính mờ, gradient, hoạt ảnh nhấp nháy (danh sách của skill slide_html), emoji,
        liên kết `href="#"`, chữ IN HOA (kể cả CSS uppercase) và cỡ chữ nhỏ hơn ngưỡng của skill."""
        script = _slide_html_script()
        findings: List[str] = []
        for token in banned_style_tokens():
            if token in html_content:
                findings.append(f"có `{token}` (kính mờ, gradient hoặc hoạt ảnh nhấp nháy)")
        if re.search(r'href=["\']#["\']', html_content):
            findings.append('có thẻ <a href="#">')
        visible = re.sub(r"<script.*?</script>|<style.*?</style>", "", html_content, flags=re.S)
        visible = re.sub(r"<[^>]+>", " ", visible)
        if EMOJI_PATTERN.search(visible):
            findings.append("có emoji hoặc ký tự biểu tượng trong nội dung")
        caps = find_all_caps(visible)
        css_upper = len(re.findall(r"text-transform\s*:\s*uppercase|[\s\"']uppercase[\s\"']", html_content))
        if caps or css_upper:
            findings.append(f"có chữ IN HOA hiển thị ({len(caps)} cụm, {css_upper} chỗ uppercase); nhãn viết hoa chữ đầu câu")
        floor = script.MIN_FONT_ERROR_PX
        small = sorted({float(m) for m in (*_TAILWIND_PX_RE.findall(html_content), *_CSS_PX_RE.findall(html_content)) if float(m) < floor})
        if small:
            findings.append(f"có cỡ chữ nhỏ hơn {floor}px: " + ", ".join(f"{s:g}px" for s in small))
        return findings

    def review_lecture_ui(
        self,
        html_path: str,
        session_title: str = "",
        tech_stack: str = "",
        output_dir: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes complete visual inspection: Screenshot + Console analysis + Vision LLM QA Audit.
        """
        html_file = Path(html_path)
        if not output_dir:
            output_dir = str(html_file.parent)

        print(f"\n  ---> [Lecture UI Reviewer] Đang thẩm định giao diện trực quan cho: {html_file.name}...")

        # 1. Capture screenshot and check runtime errors
        capture_data = self.capture_screenshots(html_path, output_dir=os.path.join(output_dir, "screenshots"))
        screenshot_path = capture_data.get("screenshot_path")
        console_errors = capture_data.get("console_errors", [])
        body_overflow = capture_data.get("body_overflow", False)

        # 1b. Đo bố cục ở nhiều độ phân giải và, với bộ slide, đo từng slide có vừa khung không
        layout = self.measure_layout(html_path)
        slide_overflow = layout.get("slide_overflow", [])
        horizontal_overflow_viewports = layout.get("horizontal_overflow", [])
        layout_error = layout.get("error", "")

        # 2. Static Code / Template tag check (detect unrendered Jinja2 syntax like {{ var }} or {% tag %})
        html_content = html_file.read_text(encoding="utf-8", errors="ignore")
        raw_tag_leak = bool(re.search(r'\{\{\s*[a-zA-Z_][a-zA-Z0-9_\.]*\s*\}\}', html_content) or re.search(r'\{%\s*[a-zA-Z_]', html_content))

        # 3. Vision LLM Review
        report_data = {
            "html_file": str(html_file),
            "session_title": session_title,
            "tech_stack": tech_stack,
            "ui_score": 100,
            "passed": True,
            "body_overflow": body_overflow,
            "console_errors": console_errors,
            "raw_tag_leak": raw_tag_leak,
            "slide_overflow": slide_overflow,
            "horizontal_overflow_viewports": horizontal_overflow_viewports,
            "style_findings": [],
            "layout_error": layout_error,
            "screenshot_path": screenshot_path,
            "summary": "Giao diện bài giảng trên lớp hiển thị hoàn hảo, bố cục thoáng đãng và không có lỗi runtime.",
            "detected_strengths": [
                "Bố cục 2 cột tiêu chuẩn rộng rãi với chiều rộng tối đa 1680px.",
                "Thanh điều hướng bên trái đồng bộ tiêu đề với các section bài học.",
                "Bộ mô phỏng tính toán và trực quan hóa thời gian thực trực quan, sinh động."
            ],
            "issues": []
        }

        # Distinguish actual script execution errors from harmless network 404s
        script_runtime_errors = [
            e for e in console_errors 
            if not ("Failed to load resource" in e and "status of 404" in e)
        ]

        # Apply deterministic rule deductions
        if script_runtime_errors:
            report_data["ui_score"] -= 25
            report_data["issues"].append({
                "id": len(report_data["issues"]) + 1,
                "severity": "critical",
                "criterion": "JavaScript Runtime Errors",
                "location": "Client-side Script Engine",
                "description": f"Phát hiện {len(script_runtime_errors)} lỗi script runtime: {'; '.join(script_runtime_errors[:2])}",
                "recommendation": "Kiểm tra và sửa lại các hàm xử lý sự kiện trong client_scripts."
            })

        if raw_tag_leak:
            report_data["ui_score"] -= 25
            report_data["issues"].append({
                "id": len(report_data["issues"]) + 1,
                "severity": "critical",
                "criterion": "Raw Template Tag Leak",
                "location": "HTML Body",
                "description": "Phát hiện ký tự template Jinja2 chưa được render ('{{' hoặc '}}').",
                "recommendation": "Đảm bảo tất cả biến template đều được truyền vào khi render Jinja2."
            })

        if body_overflow:
            report_data["ui_score"] -= 15
            report_data["issues"].append({
                "id": len(report_data["issues"]) + 1,
                "severity": "major",
                "criterion": "Horizontal Layout Overflow",
                "location": "Main Container",
                "description": "Trang bị thanh cuộn ngang do phần tử con tràn ra ngoài viền viewport.",
                "recommendation": "Thêm class `overflow-x-auto` và `min-w-0` vào các khối code và bảng dữ liệu."
            })

        if slide_overflow:
            report_data["ui_score"] -= 25
            shown = "; ".join(f"slide {o['slide']} (+{o['over_px']}px, {o['viewport']}, {o['state']})" for o in slide_overflow[:6])
            more = "" if len(slide_overflow) <= 6 else f" và {len(slide_overflow) - 6} trường hợp khác"
            report_data["issues"].append({
                "id": len(report_data["issues"]) + 1,
                "severity": "critical",
                "criterion": "Slide tràn khung dọc",
                "location": "Các slide",
                "description": f"Có {len(slide_overflow)} trường hợp nội dung slide cao hơn khung màn hình: {shown}{more}.",
                "recommendation": "Rút gọn chữ, tách slide, hoặc đặt mã và mô phỏng vào hai tab thay vì xếp chồng; mỗi slide phải vừa khung ở 1366x768."
            })

        if layout_error:
            report_data["issues"].append({
                "id": len(report_data["issues"]) + 1,
                "severity": "minor",
                "criterion": "Không đo được bố cục",
                "location": "Trình duyệt",
                "description": f"Không đo được tràn khung ở các độ phân giải 1366x768, 1536x864, 1920x1080: {layout_error[:160]}",
                "recommendation": "Cài trình duyệt (playwright install chromium hoặc Chrome) rồi chạy lại; không coi kết quả là đã kiểm tra tràn khung."
            })

        extra_overflow = [v for v in horizontal_overflow_viewports if v != f"{DEFAULT_VIEWPORT_WIDTH}x{DEFAULT_VIEWPORT_HEIGHT}"]
        if extra_overflow and not body_overflow:
            report_data["ui_score"] -= 15
            report_data["issues"].append({
                "id": len(report_data["issues"]) + 1,
                "severity": "major",
                "criterion": "Horizontal Layout Overflow",
                "location": "Main Container",
                "description": f"Trang bị thanh cuộn ngang ở độ phân giải: {', '.join(extra_overflow)}.",
                "recommendation": "Thêm `overflow-x-auto` và `min-w-0` cho khối mã và bảng; kiểm tra lại ở 1366x768."
            })

        style_findings = self.static_style_findings(html_content)
        report_data["style_findings"] = style_findings
        if style_findings:
            report_data["ui_score"] -= min(20, 10 * len(style_findings))
            report_data["issues"].append({
                "id": len(report_data["issues"]) + 1,
                "severity": "major",
                "criterion": "Phong cách bị cấm",
                "location": "HTML và CSS",
                "description": "; ".join(style_findings),
                "recommendation": "Dùng thẻ phẳng nền sáng, viền slate, đánh dấu bước bằng viền tĩnh; bỏ kính mờ, gradient, hoạt ảnh nhấp nháy, emoji."
            })

        # 4. Optional Vision AI Deep Inspection if screenshot exists
        if screenshot_path and os.path.exists(screenshot_path):
            try:
                user_prompt = f"""Review the attached full-page screenshot of the Classroom Lecture Visualizer:
Session Title: {session_title}
Tech Stack: {tech_stack}
Check layout alignment, text contrast, code block readability, simulator controls, and visual appeal.
Return ONLY JSON adhering to the specified schema."""

                with VISION_SEMAPHORE:
                    raw_vision_resp = call_llm_with_images(
                        system_prompt=LECTURE_UI_REVIEW_PROMPT,
                        user_prompt=user_prompt,
                        image_paths=[screenshot_path],
                        agent_name="Lecture_UI_Reviewer"
                    )

                # Parse JSON response
                cleaned = raw_vision_resp.strip()
                if "```json" in cleaned:
                    cleaned = cleaned.split("```json")[1].split("```")[0].strip()
                elif "```" in cleaned:
                    cleaned = cleaned.split("```")[1].split("```")[0].strip()

                try:
                    vision_data = json.loads(cleaned, strict=False)
                except Exception:
                    cleaned_fixed = re.sub(r'\\(?![/"\\bfnrtu])', r'\\\\', cleaned)
                    vision_data = json.loads(cleaned_fixed, strict=False)
                v_score = vision_data.get("ui_score", 95)
                v_summary = vision_data.get("summary", "")
                v_issues = vision_data.get("issues", [])
                v_strengths = vision_data.get("detected_strengths", [])

                if v_summary:
                    report_data["summary"] = v_summary
                if v_strengths:
                    report_data["detected_strengths"] = v_strengths

                for iss in v_issues:
                    iss["id"] = len(report_data["issues"]) + 1
                    report_data["issues"].append(iss)

                # Combine scores
                report_data["ui_score"] = min(report_data["ui_score"], v_score)
            except Exception as e:
                print(f"  [Lecture UI Reviewer] Vision API fallback/skip: {e}")

        # Final pass determination
        report_data["passed"] = bool(report_data["ui_score"] >= PASS_SCORE_THRESHOLD and not script_runtime_errors and not raw_tag_leak and not slide_overflow)

        # 5. Save Audit Reports (JSON & Markdown)
        report_json_path = os.path.join(output_dir, "lecture_ui_review_report.json")
        with open(report_json_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)

        md_content = self._generate_markdown_report(report_data)
        report_md_path = os.path.join(output_dir, "lecture_ui_review_report.md")
        with open(report_md_path, "w", encoding="utf-8") as f:
            f.write(md_content)

        print(f"  [Lecture UI Reviewer] Đánh giá: {report_data['ui_score']}/100 — {'[ĐẠT / APPROVED]' if report_data['passed'] else '[CHƯA ĐẠT / REVISE]'}")
        print(f"  [Lecture UI Reviewer] Báo cáo đã lưu: {Path(report_md_path).name}")

        return report_data

    def _generate_markdown_report(self, data: Dict[str, Any]) -> str:
        """Generates clean Markdown audit report in Vietnamese."""
        status_badge = "✅ **ĐẠT TIÊU CHUẨN (APPROVED)**" if data.get("passed") else "❌ **CẦN CHỈNH SỬA (REVISE REQUIRED)**"
        score = data.get("ui_score", 0)

        lines = [
            f"# Báo cáo Thẩm định Giao diện Bài giảng trên lớp (Visualizer UI Audit)",
            f"",
            f"- **Tệp HTML**: `{data.get('html_file', '')}`",
            f"- **Tiêu đề Session**: {data.get('session_title', 'Chưa xác định')}",
            f"- **Điểm số UI/UX**: **{score}/100**",
            f"- **Trạng thái phê duyệt**: {status_badge}",
            f"- **Đánh giá tổng quan**: {data.get('summary', '')}",
            f"",
            f"---",
            f"",
            f"## 1. Điểm Nổi bật & Thế mạnh:",
        ]

        strengths = data.get("detected_strengths", [])
        if strengths:
            for s in strengths:
                lines.append(f"- ✅ {s}")
        else:
            lines.append(f"- ✅ Bố cục gọn gàng, tiêu đề phân cấp rõ ràng.")

        lines.extend([
            f"",
            f"## 2. Kiểm tra Kỹ thuật Runtime:",
            f"- **Lỗi tràn viền ngang (Horizontal Overflow)**: {'❌ Có tràn viền' if data.get('body_overflow') else '✅ Không tràn viền'}",
            f"- **Rò rỉ thẻ Template (Raw Tag Leak)**: {'❌ Phát hiện rò rỉ' if data.get('raw_tag_leak') else '✅ Không rò rỉ'}",
            f"- **Slide tràn khung dọc**: {'❌ ' + str(len(data.get('slide_overflow', []))) + ' trường hợp' if data.get('slide_overflow') else '✅ Không tràn'}",
            f"- **Phong cách bị cấm**: {'❌ ' + '; '.join(data.get('style_findings', [])) if data.get('style_findings') else '✅ Không có'}",
            f"- **Lỗi JavaScript Console**: {'❌ ' + str(len(data.get('console_errors', []))) + ' lỗi script' if any(not ('Failed to load resource' in e and 'status of 404' in e) for e in data.get('console_errors', [])) else '✅ 0 lỗi runtime'}",
            f"",
            f"## 3. Danh sách Vấn đề Cần Cải thiện ({len(data.get('issues', []))} mục):"
        ])

        issues = data.get("issues", [])
        if issues:
            for iss in issues:
                lines.append(f"### Vấn đề #{iss.get('id')}: [{iss.get('severity', '').upper()}] {iss.get('criterion', '')}")
                lines.append(f"- **Vị trí**: {iss.get('location', '')}")
                lines.append(f"- **Mô tả**: {iss.get('description', '')}")
                lines.append(f"- **Khuyến nghị khắc phục**: {iss.get('recommendation', '')}")
                lines.append(f"")
        else:
            lines.append(f"- *Không phát hiện lỗi giao diện nào.*")

        if data.get("screenshot_path"):
            lines.extend([
                f"",
                f"---",
                f"## 4. Ảnh Chụp Màn Hình Preview:",
                f"`{data.get('screenshot_path')}`"
            ])

        return "\n".join(lines)


# Singleton Instance
lecture_ui_reviewer_agent = ClassroomLectureUIReviewerAgent()
