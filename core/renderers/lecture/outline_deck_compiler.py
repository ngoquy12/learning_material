"""
core/renderers/lecture/outline_deck_compiler.py
Bộ đọc outline_bai_giang.md (parse_outline_markdown), dùng cho frame_deck_compiler.
Bản dựng HTML riêng trước đây (compile_outline_to_html) đã bị xóa vì không còn nơi nào gọi.
"""

from __future__ import annotations
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

def clean_text(text: str) -> str:
    """Removes stray markdown bolding or asterisks if needed."""
    return text.strip()

def parse_outline_markdown(md_content: str) -> Dict[str, Any]:
    """Parses outline_bai_giang.md into structured slide objects."""
    lines = md_content.splitlines()
    slides = []
    
    current_slide: Optional[Dict[str, Any]] = None
    session_title = "Slide Bài Giảng"
    
    # Try finding session title in first 5 lines
    for line in lines[:5]:
        if line.startswith("# Outline Bài Giảng:"):
            session_title = line.replace("# Outline Bài Giảng:", "").strip()
            break
        elif line.startswith("# "):
            session_title = line.replace("# ", "").strip()
            break

    for line in lines:
        slide_header_match = re.match(r'^###\s+Slide\s+(\d+)\s*:\s*\[([a-zA-Z0-9_\-]+)\]\s*(.*)', line)
        if slide_header_match:
            if current_slide:
                slides.append(current_slide)
            current_slide = {
                "num": int(slide_header_match.group(1)),
                "type": slide_header_match.group(2).strip().lower(),
                "title": slide_header_match.group(3).strip(),
                "subtitle": "",
                "speaker_notes": "",
                "timing": "~2 phút",
                "raw_lines": [],
            }
            continue

        if current_slide:
            # Check speaker notes
            note_match = re.search(r'🎙️\s*\*\*Speaker Notes:\*\*\s*(.*)', line)
            if note_match:
                note_text = note_match.group(1).strip()
                timing_match = re.search(r'\[(~\d+\s*phut|~\d+\s*phút)\]', note_text, re.IGNORECASE)
                if timing_match:
                    current_slide["timing"] = timing_match.group(1).replace("phut", "phút")
                    note_text = re.sub(r'\[(~\d+\s*phut|~\d+\s*phút)\]', '', note_text).strip()
                current_slide["speaker_notes"] = note_text
                continue
            
            # Subtitle (single line italic)
            if not current_slide["subtitle"] and line.strip().startswith("*") and line.strip().endswith("*") and not line.strip().startswith("**"):
                current_slide["subtitle"] = line.strip().strip("*").strip()
                continue
            
            current_slide["raw_lines"].append(line)

    if current_slide:
        slides.append(current_slide)

    return {
        "session_title": session_title,
        "slides": slides
    }
