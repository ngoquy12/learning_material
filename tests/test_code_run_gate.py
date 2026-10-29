"""core/harness/code_run.py và output_blocks: chạy mã lab so với kết quả mong đợi; khối kết quả không thành sandbox."""
from core.harness.code_run import lab_checks, lab_run_findings, normalize_output, reading_compile_findings
from core.renderers.reading.output_blocks import protect_output_blocks

LAB = """## Lab 1 - Đếm

```python
def count(items):
    return len(items)

print(count([1, 2, 3]))
```

Kết quả mong đợi:
```
3
```

```python
print(count([]))
print(f"Thời gian: {0.000123:.6f} giây")
```

Kết quả mong đợi:
```
1
Thời gian: 0.000999 giây
```

## Lab 2 - Khung

```python
def todo():
    # TODO: học viên viết
    raise NotImplementedError
```

Kết quả mong đợi:
```
42
```
"""


def test_tach_cap_ma_va_ket_qua():
    checks = lab_checks(LAB)
    assert [c.lab for c in checks] == ["Lab 1 - Đếm", "Lab 1 - Đếm", "Lab 2 - Khung"]
    assert checks[0].expected == "3"


def test_chay_cong_don_va_bao_dung_khoi_sai():
    errors = lab_run_findings(LAB)
    assert len(errors) == 1 and "mong đợi `1` nhưng chạy ra `0`" in errors[0]  # số thập phân được chuẩn hóa, khối TODO bỏ qua


def test_chuan_hoa_so_thap_phan_va_dia_chi():
    assert normalize_output("t=0.123s at 0x7fa1\n\n") == normalize_output("t=9.876s at 0x0001")


def test_khoi_ket_qua_khong_thanh_sandbox_va_cong_bai_doc():
    html = ('<p>KẾT QUẢ THỰC THI (CONSOLE OUTPUT):</p><pre><code class="language-python">Điểm cao nhất: 9.0\nSố bài: 3</code></pre>'
            '<pre><code class="language-python">print("xin chào")</code></pre>')
    assert len(reading_compile_findings(html)) == 1
    fixed = protect_output_blocks(html)
    assert fixed.count("<pre") == 1 and 'data-output-block="1"' in fixed and "Điểm cao nhất: 9.0" in fixed
    assert reading_compile_findings(fixed) == []
    # khối mã thật (biên dịch được) giữ nguyên dù đứng sau nhãn kết quả
    code_after_label = '<p>Kết quả:</p><pre><code class="language-python">x = 1\nprint(x)</code></pre>'
    assert protect_output_blocks(code_after_label) == code_after_label


def test_sua_bai_doc_da_dung_doi_the_sandbox_ket_qua():
    from core.renderers.reading.output_blocks import SANDBOX_CARD, unsandbox_output_cards

    card = lambda code: (SANDBOX_CARD + '<div class="relative"><pre><code id="code-sb-1" class="language-python">' + code
                         + '</code></pre></div><div><pre id="output-sb-1"></pre></div></div>')
    html = "<p>KẾT QUẢ THỰC THI:</p>" + card("Điểm cao nhất: 9.0") + "<p>Mã:</p>" + card("print(1)")
    new, changed = unsandbox_output_cards(html)
    assert changed == 1 and new.count(SANDBOX_CARD) == 1 and "Điểm cao nhất: 9.0" in new and new.endswith("</div></div>")
