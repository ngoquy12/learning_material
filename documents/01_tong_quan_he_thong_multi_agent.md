# TÀI LIỆU HƯỚNG DẪN 01: TỔNG QUAN HỆ THỐNG MULTI-AGENT HARNESS

## 1. Giới Thiệu Hệ Thống
Hệ thống **Multi-Agent Elearning Content Factory** là nền tảng tự động hóa sản xuất học liệu E-learning toàn diện chuẩn doanh nghiệp do Rikkei Education phát triển. Hệ thống tích hợp các AI Agents chuyên biệt phối hợp theo đồ thị trạng thái (**Asynchronous DAG & State Machine**) để sinh học liệu chuẩn SEO, chuẩn sư phạm và chuẩn doanh nghiệp cho mọi ngôn ngữ lập trình và công nghệ.

---

## 2. Kiến Trúc Các Agents Trong Hệ Thống

```mermaid
flowchart TD
    PM["PM Excel / Syllabus JSON"] --> A1["PM Auditor & Scope Calculator<br>(Kiểm tra & Phân định phạm vi kiến thức)"]
    A1 --> A2["Reading Generator Agent<br>(Bài đọc chuẩn 5 phần, Pyodide Wasm Sandbox)"]
    A2 --> A3["Slide Deck Generator Agent<br>(PowerPoint .pptx & Master HTML Slides)"]
    A2 --> A4["Quiz & Homework Suite Agent<br>(Quiz Excel 45 câu & 16 Thư mục bài tập Bloom)"]
    A2 --> A5["Obsidian Knowledge Graph<br>(tùy chọn cờ --obsidian)"]
    A2 --> A6["SCORM 1.2 Exporter Agent<br>(Gói ZIP LMS Moodle, Canvas)"]
    
    A2 -.-> R["Reviewer & Reflexion Loop<br>(Tự động kiểm định & sửa lỗi vi phạm)"]
    R -.-> A2
```

### Các Agent Chính Và Vai Trò:
1. **PM Auditor & Scope Calculator Agent**: Quét file chương trình khung, phân định phạm vi kiến thức động (Dynamic Scope Boundaries), ngăn chặn hiện tượng nhảy cóc kiến thức.
2. **Reading Generator Agent**: Biên soạn Bài đọc HTML (`reading.html`) theo cấu trúc 5 phần chuẩn hóa, tích hợp Pyodide Wasm Sandbox, Mermaid Flowchart 5 hình khối chuẩn và Interactive Self-Test.
3. **Slide Deck Generator Agent**: Tự động tạo Slide bài giảng PowerPoint chuyên nghiệp (`Slide_Bai_Giang.pptx`) và Slide HTML tương tác (`slides.html`) kèm dàn ý sư phạm cho giảng viên.
4. **Quiz & Homework Agent**: Sinh Quiz đầu giờ/cuối giờ (45 câu Excel `.xlsx`) và bộ 16 bài tập phân tầng theo thang nhận thức Bloom, có tiêu chí chấm điểm chi tiết 100 điểm (`tieu_chi_danh_gia.md`).
5. **Obsidian Knowledge Graph (tùy chọn `--obsidian`)**: Dựng vault đồ thị tri thức Obsidian có liên kết WikiLink giữa Session, Lesson và học liệu. Trang tổng hợp bài đọc `reading_all.html` đã bị gỡ, không còn được sinh.
6. **Master Reviewer & Reflexion Engine**: Tự động kiểm tra chất lượng (thang đo Bloom, PQM Engine, loại bỏ AI cliché) và kích hoạt vòng lặp tự sửa lỗi khi phát hiện sai phạm.
7. **SCORM 1.2 Exporter**: Đóng gói chuẩn e-learning quốc tế tương thích 100% với các nền tảng LMS doanh nghiệp.

---

## 3. Cấu Trúc Thư Mục Học Liệu Đầu Ra Chuẩn (`output/pms/`)

```
output/pms/<Tên_Khóa_Học>/
├── Session 01 - <Tên_Session>/
│   ├── Lesson 01 - <Tên_Lesson>/
│   │   ├── Bài đọc/ (reading.html)
│   │   ├── Quizz lesson/ (quiz.md, quiz.json)
│   │   ├── Câu hỏi bài đọc/ (reading_questions.md, reading_questions.json)
│   │   └── Video/ (SCRIPT.md)
│   ├── Bài thực hành/ (lab_guide.md: MỘT tệp cấp buổi, không còn bài thực hành theo từng lesson)
│   ├── Bài giảng trên lớp/ (slides.html dựng từ outline_bai_giang.md)
│   ├── Visualizer/ (index.html)
│   ├── Slide bài giảng/
│   │   ├── Slide_Bai_Giang_Session_01.pptx
│   │   ├── outline_bai_giang.md
│   │   └── slide_deck_review_report.md
│   ├── Bài tập/
│   │   ├── tieu_chi_danh_gia.md (Bảng rubric tổng hợp 100 điểm)
│   │   ├── 1_co_ban_1_.../ (de_bai_bai_tap.md, tieu_chi_cham_diem_ai.md, starter/)
│   │   ├── 2_co_ban_2_.../
│   │   ├── ... (bài 1 đến 15 theo cấp độ)
│   │   ├── 16_tong_hop_demo_giang_vien_tren_lop/ (chỉ đề và tiêu chí)
│   │   └── tai_lieu_giang_vien/ (đáp án mẫu, hướng dẫn từng bài)
│   └── Quizz session/ (bộ đầu giờ và bộ cuối giờ; buổi đầu của môn chỉ có bộ cuối giờ)
└── structure_review_report.md
```