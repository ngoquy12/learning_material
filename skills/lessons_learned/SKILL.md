---
name: lessons_learned
description: Operator-only index of the lessons-learned store. The store is split by technology (common.md plus tech/*.md); core/lessons_learned_loader.py returns the common section plus only the sections that match the course tech_stack. Not loaded whole into any prompt. Output language is accented Vietnamese.
---

# Lessons Learned - Kho kinh nghiệm phòng lỗi

Tệp này chỉ dành cho người vận hành và KHÔNG được nạp nguyên văn vào prompt. Kho kinh nghiệm được tách thành nhiều tệp để pipeline chỉ nạp phần liên quan tới môn đang chạy.

## Cấu trúc

| Tệp | Nội dung | Khi nào nạp |
|---|---|---|
| `common.md` | Quy tắc áp dụng cho mọi môn: cấu trúc bài đọc, giao diện và ký hiệu, phạm vi kiến thức, chuẩn đầu ra và quiz, môi trường, kiểm chứng trước khi giao | Luôn nạp |
| `tech/<tên>.md` | Quy tắc riêng một công nghệ (Python, C, JavaScript, Git, React, NodeJS, Docker, Web Backend) | Chỉ khi `tech_stack` của môn khớp dòng `match:` ở đầu tệp |

Mỗi tệp trong `tech/` mở đầu bằng khối frontmatter có hai khóa: `title` (tên hiển thị) và `match` (danh sách từ khóa cách nhau bằng dấu phẩy). Bộ nạp `core/lessons_learned_loader.py` tách `tech_stack` thành các từ nguyên vẹn (chữ thường, không phân biệt dấu phân cách `/`, khoảng trắng, ngoặc) rồi so từng từ với `match`; khớp nguyên từ, không khớp một phần (`c` không khớp `javascript`). Thêm công nghệ mới: thêm một tệp trong `tech/` với dòng `match:`, không sửa mã.

## Cách pipeline dùng kho này

- `agents/creators/common_utils.py` (`get_lesson_content`) luôn gọi `load_lessons_learned(tech_stack)` và đặt kết quả vào phần kinh nghiệm của prompt tạo nội dung; kết quả gồm phần chung cộng đúng các mục khớp công nghệ, không bị cắt ở 1.500 ký tự và không trộn quy tắc công nghệ khác sang môn này. Quy tắc học được lúc chạy (kho SQLite) được nối sau phần đó khi có.
- Quy tắc học được trong lúc chạy lưu ở kho SQLite của `agents/knowledge_memory_agent.py` (bản đưa vào `state["lessons_learned_prompt"]` bị giới hạn 1.500 ký tự ở `core/memory_context.py`). `agents/lessons_learned_agent.py` ghi thêm từng dòng vào `storage/lessons_learned_auto/SKILL.md`; tệp đó không bao giờ được đọc lại. Muốn đưa một luật vào kho này, người bảo trì tự chép tay vào `common.md` hoặc đúng tệp trong `tech/` và khử trùng lặp.
- Bản đầy đủ chưa gọn hóa (kèm nguồn từng bài) nằm ở `docs/archive/lessons_learned_full_2026-10-12.md`.

## Quy ước khi sửa kho

- Mỗi quy tắc là một gạch đầu dòng ngắn, cụ thể (tên hàm, tham số, con số). Không viết quy tắc đã có validator hoặc cổng bắt chắc chắn, trừ khi nó là điều kiện để sinh đúng ngay từ đầu.
- Không đưa tên môn, mã bối cảnh nghiệp vụ hay giá trị riêng một khóa học vào `common.md`.
- Không dùng emoji, thẻ ngoặc vuông viết hoa kiểu `[NOTE]`; danh sách từ cấm chỉ có một bản ở `core/harness/text_rules.py`.
- Quy tắc thụt lề và đặt tên mã phải khớp `core/code_style.py`; hàm `indent_width` là nguồn duy nhất của số khoảng trắng theo ngôn ngữ.
- Tệp test `tests/test_lessons_learned_loader.py` khóa cấu trúc này.
