---
name: effective_biz_generator
description: Generate self-contained, high-impact interactive HTML Visualizations & Strategic Framework Diagrams (based on plannotator/effective-html) for Business Administration, Economics, Management, and Non-IT subjects. Target output language is 100% Accented Vietnamese.
---

# Effective HTML Business & Framework Visualizer Skill — Rikkei Education Standards

> **Operator-only (tài liệu cho người vận hành).** Skill này KHÔNG được nạp vào prompt của pipeline và hiện chưa có bộ sinh nào dùng nó; `determine_visualization_strategy` chỉ trả tên skill để ghi log. Dùng khi một người vận hành tự dựng trang trực quan cho môn kinh doanh hoặc phi-IT. Mọi quy tắc chung của dự án vẫn áp dụng cho sản phẩm tạo từ skill này: chỉ Light Mode, tiêu đề dạng Sentence Case (không viết hoa toàn bộ), không emoji (xem `.agents/AGENTS.md` và `core/harness/text_rules.py`).

Adapted and standardized from the **[plannotator/effective-html](https://github.com/plannotator/effective-html)** architecture, this skill specializes in generating interactive learning materials for **Business Administration, Economics, Marketing, Finance, HR Management & Non-IT courses**.

---

## 1. "Effective HTML" Design Philosophy for Business Education
Unlike Programming (IT) courses requiring code trackers or terminal logs, Business courses demand visualization of **Conceptual Frameworks, Business Workflows, Value Chains**, and **Strategic Matrices**.

Generated HTML documents MUST adhere to the 5 core principles of `effective-html`:
1. **Full-screen High-Density Visual Stage**:
   - Central page features a high-quality interactive SVG diagram / business architecture model (`html-diagram`).
   - Nodes, paths, and strategy chips are rendered crisp and balanced, illustrating cause-and-effect relationships.
2. **Dismissible Overlay Detail Panels**:
   - Clicking any Node or step highlights related data flows and pops up a `Detail Drawer / Card Panel` detailing:
     * Definitions & Strategic Importance.
     * Key Performance Indicators (KPIs / Metrics).
     * Enterprise Case Studies / Real-world Scenarios.
   - All overlay panels MUST include a prominent close button (`[×] Close button`).
3. **Interactive Canvas Pan & Zoom**:
   - Supports 1:1 drag-to-pan in SVG canvas space and mouse wheel zooming.
   - Includes Zoom Control Panel (`[ - ] 100% [ + ] [ Reset ]`).
4. **Self-Contained Light Theme**:
   - Built-in CSS variables on `:root`; Light Mode only (no `html.dark`, no theme switcher, no dark panels).
   - Dark Mode is not allowed in learning materials.
5. **Plan & Strategy Matrix Mode (`html-plan`)**:
   - Below the visual diagram is a strategic analysis table, action checklists, and decision matrices (e.g. SWOT/TOWS, Porter's 5 Forces, Business Model Canvas).

---

## 2. Standard Layout Architecture (Effective Business Dashboard Layout)

```
+───────────────────────────────────────────────────────────────────────────────────────────────+
| [Header] Business administration program - core lesson                           | [Reset Zoom]       |
+───────────────────────────────────────────────────────────────────────────────────────────────+
| [INTERACTIVE FRAMEWORK STAGE - PAN/ZOOM SVG CANVAS]                                           |
|                                                                                               |
|      +───────────────────+             +───────────────────+             +─────────────────+  |
|      | 1. Market Research|   ────────> | 2. Strategic      |   ────────> | 3. Execution &  |  |
|      | & Analysis        |             | Planning          |             | KPI Control     |  |
|      +───────────────────+             +───────────────────+             +─────────────────+  |
|               │                                  │                                 │          |
|               ▼                                  ▼                                 ▼          |
|      [ Target Customer ]               [ Competitive Edge ]              [ Revenue Dashboard ]|
+───────────────────────────────────────────────────────────────────────────────────────────────+
| [DISMISSIBLE DETAIL DRAWER - INTERACTIVE CARD PANEL]                                  [× Close]|
| • Selected Node Title: Competitive strategy planning                                          |
| • Definition: Brand positioning & Core Unique Selling Proposition (USP)...                    |
| • Key KPIs: Market Share %, CAC, LTV...                                                       |
| • Case Study: How Apple applies product differentiation...                                    |
+───────────────────────────────────────────────────────────────────────────────────────────────+
| [STRATEGIC PLAN & IMPLEMENTATION MATRICES (`html-plan` Section)]                              |
| <details open> 1. Enterprise Case Study Analysis & Management Challenges </details>           |
| <details> 2. Strategy Selection Matrix & Implementation Roadmap </details>                    |
| <details> 3. Case Study Workshop & Discussion </details>                                      |
+───────────────────────────────────────────────────────────────────────────────────────────────+
```

---

## 3. Code Standards for HTML/CSS/JS (Effective HTML Template Rules)

1. **Brand Typography & Curated Palette**:
   - Fonts: `Inter` for body, `Montserrat` for headings.
   - Professional Palette:
     * Primary (`--primary`): Navy / Deep Slate (`#1E293B` / `#38BDF8`).
     * Accent (`--accent`): Warm Rust / Gold (`#D97757` / `#F59E0B`).
     * Background (`--bg-body`): Clean Sand (`#FAF9F5`), Light Mode only.

2. **SVG Graphics & Interactive Events**:
   - All SVG elements wrapped inside `<g id="svg-content">`.
   - Native Vanilla JS handlers for `pointerdown`, `pointermove`, `pointerup` for smooth 1:1 panning.
   - SVG nodes contain `data-node-id="node-1"` and click handlers to trigger Detail Panels.

3. **100% Self-Contained Offline Portability**:
   - All CSS and JS styles MUST be embedded inside a single HTML file for offline portability.

