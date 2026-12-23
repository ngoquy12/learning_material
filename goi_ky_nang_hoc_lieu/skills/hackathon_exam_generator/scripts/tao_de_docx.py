# Dựng đề thi / đáp án .docx theo khuôn Rikkei (chuẩn IT108) từ một tệp nguồn văn bản đơn giản.
# Cách dùng: python tao_de_docx.py <nguon.txt> <ra.docx> [--mau mau_trong.docx] [--pdf]
# Khuôn mẫu giữ header có logo, khổ A4, lề 2,54 cm; thân đề được dựng lại từ nguồn.
#
# Cú pháp nguồn (mỗi khối cách nhau một dòng trống):
#   %% DÒNG TIÊU ĐỀ           căn giữa, đậm 18pt (đầu đề)
#   ^^ dòng                   căn giữa, đậm 13pt
#   # 1. Bối cảnh             tiêu đề mục 14pt đậm
#   ## 4.1. Tên mục           tiêu đề con 13pt đậm
#   - ý                       gạch đầu dòng "•"; "  - ý" là gạch cấp 2
#   ``` ... ```               khung mã Consolas 9,5pt nền F2F2F2 (dòng sau ``` có thể ghi nhãn)
#   | a | b |                 bảng; hàng đầu là tiêu đề nền 8EAADB; "<br>" xuống dòng trong ô; "\|" là ký tự | trong ô
#   <!-- cot: 600,2000,... --> độ rộng cột (twip) cho bảng ngay sau, tổng 9000
#   >> ghi chú                chữ 11pt nghiêng
#   ---pagebreak---           ngắt trang
#   dòng thường               đoạn văn 13pt căn đều
# Trong dòng: **đậm**, *nghiêng*, `mã`.
import os
import re
import shutil
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape

TNR = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>'
CON = '<w:rFonts w:ascii="Consolas" w:hAnsi="Consolas" w:cs="Consolas" w:eastAsia="Consolas"/>'


B_ON, B_OFF = "<w:b/>", '<w:b w:val="0"/>'
I_ON, I_OFF = "<w:i/>", '<w:i w:val="0"/>'


def rpr(font=TNR, b=False, i=False, sz=26):
    return ("<w:rPr>" + font + (B_ON if b else B_OFF) + (I_ON if i else I_OFF)
            + '<w:color w:val="000000"/><w:sz w:val="' + str(sz) + '"/></w:rPr>')


def t(text):
    sp = ' xml:space="preserve"' if text != text.strip() or "  " in text else ""
    return f"<w:t{sp}>{escape(text)}</w:t>"


def runs(text, sz=26, b=False, i=False):
    """Tách **đậm**, *nghiêng*, `mã` thành các run."""
    out = []
    for phan in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)", text):
        if not phan:
            continue
        if phan.startswith("**"):
            out.append(f"<w:r>{rpr(b=True, i=i, sz=sz)}{t(phan[2:-2])}</w:r>")
        elif phan.startswith("`"):
            out.append(f"<w:r>{rpr(font=CON, b=b, sz=sz - 2)}{t(phan[1:-1])}</w:r>")
        elif phan.startswith("*") and len(phan) > 2:
            out.append(f"<w:r>{rpr(b=b, i=True, sz=sz)}{t(phan[1:-1])}</w:r>")
        else:
            out.append(f"<w:r>{rpr(b=b, i=i, sz=sz)}{t(phan)}</w:r>")
    return "".join(out)


def para(noi_dung, before=0, after=80, jc=None, keep=False, ind=None, tabs=None, line=276):
    ppr = "<w:pPr>"
    if keep:
        ppr += "<w:keepNext/>"
    if tabs:
        ppr += f'<w:tabs><w:tab w:pos="{tabs}" w:val="left"/></w:tabs>'
    ppr += f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/>'
    if ind:
        ppr += ind
    if jc:
        ppr += f'<w:jc w:val="{jc}"/>'
    ppr += "</w:pPr>"
    return f"<w:p>{ppr}{noi_dung}</w:p>"


def bullet(text, cap=1, sz=26):
    left = 360 * cap
    ind = f'<w:ind w:left="{left}" w:hanging="360"/>'
    dau = "•" if cap == 1 else "–"
    noi = f"<w:r>{rpr(sz=sz)}<w:t>{dau}</w:t><w:tab/></w:r>" + runs(text, sz=sz)
    return para(noi, after=60, ind=ind, tabs=left)


BORDERS = ('<w:tblBorders>' + "".join(
    f'<w:{k} w:val="single" w:sz="4" w:color="000000"/>'
    for k in ("top", "left", "bottom", "right", "insideH", "insideV")) + '</w:tblBorders>')


def code_box(lines):
    ps = "".join(
        para(f"<w:r>{rpr(font=CON, sz=19)}{t(l if l else ' ')}</w:r>", after=0, line=240) for l in lines)
    return ('<w:tbl><w:tblPr>' + BORDERS + '<w:tblW w:w="9000" w:type="dxa"/><w:tblLayout w:type="fixed"/>'
            '</w:tblPr><w:tblGrid><w:gridCol w:w="9000"/></w:tblGrid><w:tr><w:trPr><w:cantSplit/></w:trPr>'
            '<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="9000"/><w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/>'
            f'</w:tcPr>{ps}</w:tc></w:tr></w:tbl>' + para("", after=60))


def table(rows, widths=None):
    n = len(rows[0])
    if not widths:
        widths = [9000 // n] * n
    assert len(widths) == n, (widths, rows[0])
    grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    out = ['<w:tbl><w:tblPr><w:tblLayout w:type="fixed"/>' + BORDERS +
           '<w:tblW w:w="9000" w:type="dxa"/></w:tblPr>' + f"<w:tblGrid>{grid}</w:tblGrid>"]
    for ri, row in enumerate(rows):
        assert len(row) == n, row
        out.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>" if ri else "<w:tr><w:trPr><w:tblHeader/></w:trPr>")
        for ci, cell in enumerate(row):
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="8EAADB"/>' if ri == 0 else ""
            ps = []
            for dong in cell.split("<br>"):
                dong = dong.strip()
                canh = "center" if ri == 0 or re.fullmatch(r"[\d.,]+", dong) else None
                if dong.startswith("• "):
                    ps.append(para(f"<w:r>{rpr(sz=21)}<w:t>•</w:t><w:tab/></w:r>" + runs(dong[2:], sz=21),
                                   before=20, after=20, line=240, tabs=220,
                                   ind='<w:ind w:left="220" w:hanging="220"/>'))
                else:
                    ps.append(para(runs(dong, sz=21, b=(ri == 0)), before=20, after=20, line=240, jc=canh))
            out.append(f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{widths[ci]}"/>{shd}</w:tcPr>{"".join(ps)}</w:tc>')
        out.append("</w:tr>")
    out.append("</w:tbl>")
    return "".join(out) + para("", after=60)


def build_body(src):
    lines = src.split("\n")
    out, i, widths = [], 0, None
    while i < len(lines):
        l = lines[i]
        s = l.strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            j = i + 1
            buf = []
            while not lines[j].strip().startswith("```"):
                buf.append(lines[j].rstrip())
                j += 1
            out.append(code_box(buf))
            i = j + 1
            continue
        if s.startswith("<!-- cot:"):
            widths = [int(x) for x in s[9:-3].split(",")]
            i += 1
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                r = lines[i].strip()
                if not re.match(r"^\|[\s:|-]+\|$", r):
                    rows.append([c.strip().replace("\x00", "|") for c in r.replace("\\|", "\x00")[1:-1].split("|")])
                i += 1
            out.append(table(rows, widths))
            widths = None
            continue
        if s == "---pagebreak---":
            out.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        elif s.startswith("%% "):
            out.append(para(runs(s[3:], sz=36, b=True), after=40, jc="center"))
        elif s.startswith("^^ "):
            out.append(para(runs(s[3:], sz=26, b=True), after=80, jc="center"))
        elif s.startswith("## "):
            out.append(para(runs(s[3:], sz=26, b=True), before=120, after=60, keep=True))
        elif s.startswith("# "):
            out.append(para(runs(s[2:], sz=28, b=True), before=160, after=80, keep=True))
        elif l.startswith("  - "):
            out.append(bullet(s[2:], cap=2))
        elif s.startswith("- "):
            out.append(bullet(s[2:]))
        elif s.startswith(">> "):
            out.append(para(runs(s[3:], sz=22, i=True), after=80, jc="both"))
        else:
            out.append(para(runs(s), after=80, jc="both"))
        i += 1
    return "".join(out)


def main():
    args = sys.argv[1:]
    mau = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "mau_trong.docx")
    if "--mau" in args:
        k = args.index("--mau")
        mau = args[k + 1]
        del args[k:k + 2]
    pdf = "--pdf" in args
    if pdf:
        args.remove("--pdf")
    nguon, ra = args
    with open(nguon, encoding="utf-8") as f:
        body = build_body(f.read())
    with zipfile.ZipFile(mau) as z:
        doc = z.read("word/document.xml").decode("utf-8")
        m = re.search(r"<w:body>(.*)(<w:sectPr.*</w:sectPr>)</w:body>", doc, flags=re.S)
        doc = doc[:m.start(1)] + body + m.group(2) + doc[m.end(2):]
        tmp = tempfile.mktemp(suffix=".docx")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
            for item in z.infolist():
                data = doc.encode("utf-8") if item.filename == "word/document.xml" else z.read(item.filename)
                zo.writestr(item, data)
    shutil.move(tmp, ra)
    print("Đã ghi", ra)
    if pdf:
        xuat_pdf(ra)


def xuat_pdf(docx):
    """Xuất PDF bằng LibreOffice từ bản sao đã bỏ font nhúng (font nhúng làm LibreOffice hiển thị nghiêng)."""
    import subprocess
    thu_muc = tempfile.mkdtemp()
    ban_sao = os.path.join(thu_muc, os.path.basename(docx))
    with zipfile.ZipFile(docx) as z, zipfile.ZipFile(ban_sao, "w", zipfile.ZIP_DEFLATED) as zo:
        for item in z.infolist():
            if item.filename.startswith("word/fonts/") or item.filename == "word/_rels/fontTable.xml.rels":
                continue
            data = z.read(item.filename)
            if item.filename == "word/fontTable.xml":
                data = re.sub(rb"<w:embed\w+ [^>]*/>", b"", data)
            if item.filename == "word/settings.xml":
                data = re.sub(rb"<w:embedTrueTypeFonts[^>]*/>|<w:saveSubsetFonts[^>]*/>", b"", data)
            zo.writestr(item, data)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", thu_muc, ban_sao],
                   capture_output=True, timeout=180)
    pdf = os.path.splitext(ban_sao)[0] + ".pdf"
    dich = os.path.splitext(docx)[0] + ".pdf"
    shutil.move(pdf, dich)
    print("Đã ghi", dich)


if __name__ == "__main__":
    main()
