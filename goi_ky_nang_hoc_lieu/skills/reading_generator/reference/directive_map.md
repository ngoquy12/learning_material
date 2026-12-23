# Directive map and enforcement status

The previous version of this skill listed 25 numbered directives. This table maps each old number to the part of the `SKILL.md` rule block (or its notes) that now holds it, so existing references ("Directive 12", "Directive 16") can be resolved. The full old text is archived at `docs/archive/reading_generator_SKILL_before_rewrite_2026-10-27.md`.

| Old # | Old name (short) | Now |
|---|---|---|
| 1 | Fixed 5-section architecture | Size and structure |
| 2 | 15-minute micro-learning | Size and structure |
| 3 | Conversational storytelling for Section 1 | Section content (Section 1) |
| 4 | 2D flat vector image, no manual SVG | Illustrations and technical hygiene (hero image or 16:9 SVG; Sections 2-4 inline SVG or Mermaid) |
| 5 | Plain developer language, banned jargon | Language and tone |
| 6 | English identifiers | Language and tone (language convention, not always snake_case) |
| 7 | Progressive syntax sandbox per sub-section | Section content (Section 2), Notes on the rules (sandbox) |
| 8 | Human-like quality, domain agnostic | Language and tone, Language and tone, Notes on the rules (sandbox) |
| 9 | JSON payload and Jinja2 template | pipeline detail; for hand-written readings copy the approved frame (section 0) |
| 10 | Domain-adaptive component registry | Notes on the rules (sandbox) |
| 11 | Requirement box and single scenario | Section content (Section 3), One scenario |
| 12 | Vietnamese code comments | Language and tone |
| 13 | Step visualizer UX | Section content (Section 2.4), `reference/html_snippets.md` section 6 (light panel, icons instead of emoji) |
| 14 | Dark terminal output | Illustrations and technical hygiene (light page) |
| 15 | Minimal italics | Typography and callouts |
| 16 | Strict domain isolation, no hardcoded fallback | Notes on the rules (sandbox), section 0 item 4 |
| 17 | 100% live executable sandboxes | Notes on the rules (sandbox) (only where an engine exists) |
| 18 | Syntax, breakdown, example order | Section content (Section 2) |
| 19 | Vietnamese technical terminology | Language and tone |
| 20 | Clean sub-headings, no prefix fluff | Section content (Section 3) |
| 21 | 2D flat vector infographics | Illustrations and technical hygiene |
| 22 | Single unified scenario | One scenario |
| 23 | Banned AI buzzwords | Language and tone |
| 24 | Progressive difficulty | One scenario, rising difficulty |
| 25 | Session-wide domain persistence | One scenario |

## What the code really enforces

As listed by the repository at the time of writing. Verify in the named files before relying on a row.

| Rule | Enforced by |
|---|---|
| Five section ids `section-1` to `section-5`; Section 3 has a code block and at least 3 `h3` | `core/validators/reading_validator.py` |
| Emoji ban | `check_forbidden_emojis` in `agents/reviewer_agents.py`, called by the reading validator |
| Banned words and fluff (one list: `core/harness/text_rules.py`) | `visual_linter.py` on visible text (called by `reading_validator.py`, so the reviewer and the gate both reject); `html_sanitizer.py` strips them from section titles |
| Word budget: prose 1,000-1,300; error above 1,400 (first lesson 1,700) or below 600; warning below 1,000 or above 1,300. Time above 15 minutes (first lesson 16) and more than 3 sandboxes are errors | `budget_findings()` in `core/reading_budget.py`, run by `reading_validator.py` when `metadata["enforce_word_budget"]` is true |
| At most 1 simulator, exactly 2 self-test questions, the "Học cùng AI" block, the first-lesson orientation block, the "Áp dụng mục 2.x" sentences, the mistake form | `ks26_structure_errors()` in `core/validators/reading_validator.py` (for a session declared as Orientation this function only checks the simulator limit, so it does not count self-test questions; the budget still applies, and the reviewer prompt `_ux_review_criteria` still asks for the 2 self-test questions) |
| Per-section split 140/440/310/180/220 | Prompt (`section_budgets`); the gate warns when a section is more than 20 percent over (`section_budget_warnings`) |
| Extra checks (`href="#"`, button without `type`, caption, `dark:`, ALL CAPS heading or button, `[NOTE]`, unrendered placeholder) | `core/validators/reading_checks.py`: run by the reviewer path (`enforce_word_budget` implies `enforce_extra_checks`), by the gate and by `scripts/check_reading.py` |
| Real https reference link in Section 5 | `reading_validator.py` (no fallback URL is generated any more) |
| Section 2.4 marker | `visual_linter.py`; skipped for orientation, non-code subjects and pages whose Section 3 holds the simulator variant (same rule as the gate) |
| Requirement box above a sandbox | `reading_validator.py` (looks for "Yêu cầu bài toán" or the sky box classes) |
| Pyodide compatibility of Python code | `core/validators/syntax_linter.py`, only for Python courses |
| Orientation lesson has no sandbox | `reading_validator.py` |
| Non-code subjects have no source code | `reading_validator.py` |
| Unknown `tech_stack` raises instead of defaulting to Python | `resolve_domain_engine()` in `core/renderers/reading_renderer.py` |
| Runtime script isolation per stack | `templates/html/reading_master.html.j2` |
| Images stripped from Sections 2-4, inline SVG syntax guard | `_strip_stray_images()`, `_guard_inline_svgs()` in `agents/creators/reading_creator.py` |
| Italic ban and per-block sandbox decision | `convert_inline_markdown()`, `sanitize_html_tags_and_italics()`, `convert_code_to_live_sandbox()` |

Everything not in this table is guidance, not a gate: treat it as best effort and check it yourself.

## Known inconsistencies in the code (for maintainers)

- `core/pm_validators/quality_gates.py` Gate 1 looks for the legacy anchors (`problem-intro`, `data-structure`, `interactive-demo`, `summary-notes`, `self-test`) and tolerates up to two missing, while `reading_validator.py` and the templates use `section-1` to `section-5`. The two should agree on one set.
- The Pyodide compatibility check is skipped for non-Python stacks, but its stack list is a hand-written keyword list; a new stack must be added there.
