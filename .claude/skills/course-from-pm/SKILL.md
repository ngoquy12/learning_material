---
name: course-from-pm
description: "Orchestrator that turns one course PM (Excel) into KS26 learning material written by the agent itself, with no API key and without main.py. Reads the PM into course_spec.yaml, writes one sample lesson for approval, then loops over the harness task list (write, verify, independent review), resumes where the last session stopped, and learns from feedback. Use when the user hands over a PM or says 'làm học liệu từ PM', 'làm tiếp môn ...', 'soát học liệu môn ...'. Output language is 100% accented Vietnamese."
---

<!-- Wrapper sinh tự động bởi scripts/sync_agent_entrypoints.py; nguồn thật là goi_ky_nang_hoc_lieu/skills/course_from_pm/SKILL.md. -->

Đọc và làm đúng toàn bộ tệp `goi_ky_nang_hoc_lieu/skills/course_from_pm/SKILL.md` (tính từ gốc repo); đó là nguồn thật của skill này. Tài nguyên đi kèm (`reference/`, `scripts/`, `assets/`) nằm trong `goi_ky_nang_hoc_lieu/skills/course_from_pm/`; chạy mọi lệnh từ gốc repo.
