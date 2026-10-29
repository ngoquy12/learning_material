"""Kiểm ảnh minh họa bài đọc bằng model đọc ảnh, và sinh lại ảnh đến khi đạt.

Ảnh đạt khi là một cảnh (người, nơi chốn, đồ vật trong tình huống thật), không có chữ, số, mã, biểu đồ hay sơ đồ: chữ trong ảnh
do model sinh ra hay sai (nhãn đường cong, mã gõ sai). Không thuộc harness vì phải gọi model; bộ sinh bài đọc và
`scripts/regen_scene_images.py` dùng module này.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Callable, Dict, Optional

MAX_IMAGE_ATTEMPTS = 3
NO_TEXT_SUFFIX = ("Absolutely no text, no letters, no numbers, no code, no charts, no graphs, no diagrams, no formulas and no labels "
                  "anywhere in the image; show only the people, places and objects of the scene.")
_SYSTEM = "You inspect an illustration for a lesson. Answer with ONE JSON object only."
_USER = ('Return {"has_text": true/false (any letters, words, numbers or code visible), "has_chart_or_diagram": true/false '
         '(charts, graphs, flow diagrams, code editors, infographics), "is_scene": true/false (people, places or objects in a real '
         'situation), "is_dramatic": true/false (smoke, fire, explosions, broken or crashing machines, alarm signs), '
         '"description": "one short sentence"}')

Inspector = Callable[[Path], Optional[dict]]


def _default_inspector(path: Path) -> Optional[dict]:
    from core.llm import call_llm_with_images

    raw = call_llm_with_images(_SYSTEM, _USER, [str(path)], agent_name="Image_Gate")
    m = re.search(r"\{.*\}", raw or "", re.DOTALL)
    try:
        return json.loads(m.group(0)) if m else None
    except ValueError:
        return None


def image_problems(report: Optional[dict]) -> list:
    """Lý do ảnh không đạt; rỗng nếu đạt. Không đọc được kết quả kiểm thì coi là chưa kiểm (không chặn)."""
    if not report:
        return []
    problems = []
    if report.get("has_text"):
        problems.append("ảnh có chữ, số hoặc mã")
    if report.get("has_chart_or_diagram"):
        problems.append("ảnh là biểu đồ, sơ đồ hoặc giao diện mã")
    if report.get("is_dramatic"):
        problems.append("ảnh kịch tính hóa sự cố (khói, cháy nổ, máy hỏng); vẽ tình huống đời thường bình tĩnh")
    if report.get("is_scene") is False:
        problems.append("ảnh không phải một cảnh có người, nơi chốn, đồ vật")
    return problems


def scene_prompt(scene: str) -> str:
    return (f"Clean 2D flat vector illustration, 16:9 widescreen, soft professional palette navy slate emerald, minimalist. "
            f"Everyday scene: {scene.strip()} {NO_TEXT_SUFFIX}")


def generate_checked_image(scene: str, target: Path, generate: Optional[Callable[[str, Path], bool]] = None,
                           inspect: Optional[Inspector] = None, attempts: int = MAX_IMAGE_ATTEMPTS) -> Dict[str, object]:
    """Sinh ảnh cảnh `scene` vào `target`, kiểm, sinh lại tối đa `attempts` lần. Ảnh cũ chỉ bị thay khi có ảnh mới đạt.

    Trả {"ok": bool, "attempts": n, "problems": [...]}."""
    if generate is None:
        from agents.creators.common_utils import generate_image_api as generate
    inspect = inspect or _default_inspector
    target = Path(target)
    problems: list = []
    for attempt in range(1, attempts + 1):
        tmp = target.with_name(target.stem + "_candidate.png")
        prompt = scene_prompt(scene) + ("" if attempt == 1 else " The previous image was rejected because: "
                                        + "; ".join(problems) + ". Draw only the real-world scene.")
        if not generate(prompt, tmp) or not tmp.exists():
            problems = ["không sinh được ảnh"]
            continue
        problems = image_problems(inspect(tmp))
        if not problems:
            tmp.replace(target)
            return {"ok": True, "attempts": attempt, "problems": []}
        tmp.unlink(missing_ok=True)
    return {"ok": False, "attempts": attempts, "problems": problems}
