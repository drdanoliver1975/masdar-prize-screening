"""Tiny text-to-PDF writer for the synthetic attachments (no third-party dependency).

Produces a valid, text-searchable PDF using the built-in Helvetica font, wrapped to A4 width.
"""
import textwrap


def _esc(s: str) -> str:
    s = s.encode("latin-1", "replace").decode("latin-1")
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def text_to_pdf(title: str, body: str) -> bytes:
    lines = []
    for para in body.split("\n"):
        if not para.strip():
            lines.append("")
            continue
        lines.extend(textwrap.wrap(para, width=92) or [""])
    per_page = 56
    pages = [lines[i:i + per_page] for i in range(0, max(1, len(lines)), per_page)] or [[]]

    objs = []  # (number, bytes)

    def add(b: bytes) -> int:
        objs.append(b)
        return len(objs)

    font = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    bold = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    pages_num = len(objs) + 1 + 2 * len(pages)  # reserve: content+page per page, then Pages
    page_nums = []
    for i, pl in enumerate(pages):
        ops = ["BT"]
        y = 800
        if i == 0:
            ops += [f"/F2 14 Tf 50 {y} Td ({_esc(title)}) Tj", "ET", "BT"]
            y -= 28
        ops.append(f"/F1 10 Tf 50 {y} Td 13 TL")
        for ln in pl:
            ops.append(f"({_esc(ln)}) Tj T*")
        ops.append("ET")
        ops.append(f"BT /F1 8 Tf 50 30 Td (Page {i + 1} of {len(pages)}  -  synthetic document for the prototype) Tj ET")
        stream = "\n".join(ops).encode("latin-1", "replace")
        c = add(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
        p = add(b"<< /Type /Page /Parent %d 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> /Contents %d 0 R >>"
                % (pages_num, font, bold, c))
        page_nums.append(p)
    kids = " ".join(f"{n} 0 R" for n in page_nums).encode()
    pn = add(b"<< /Type /Pages /Kids [" + kids + b"] /Count %d >>" % len(page_nums))
    assert pn == pages_num
    info = add(b"<< /Title (" + _esc(title).encode("latin-1") + b") /Producer (ZSP screening prototype) >>")
    cat = add(b"<< /Type /Catalog /Pages %d 0 R >>" % pn)

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, b in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + b + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for o in offsets:
        out += b"%010d 00000 n \n" % o
    out += b"trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, cat, info, xref)
    return bytes(out)
