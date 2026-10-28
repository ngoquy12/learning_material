from core.renderers.lecture.outline_deck_compiler import parse_outline_markdown

OUTLINE = """# Outline Bài Giảng: Buổi thử

### Slide 1: [cover] Mở đầu
*Phụ đề ngắn*
🎙️ **Speaker Notes:** Chào lớp. [~2 phút]

### Slide 2: [content] Nội dung chính
- Ý một
- Ý hai
"""


def test_parse():
    data = parse_outline_markdown(OUTLINE)
    assert data["session_title"] == "Buổi thử"
    assert [s["num"] for s in data["slides"]] == [1, 2]
    assert data["slides"][0]["type"] == "cover"
    assert data["slides"][0]["subtitle"] == "Phụ đề ngắn"
    assert data["slides"][0]["timing"] == "~2 phút"
