"""Serve the real app locally with synthetic school responses and no upstream requests."""

from datetime import date, timedelta
from html import escape
from pathlib import Path
import re
import runpy
import sys
from urllib.parse import urlsplit
from unittest.mock import patch

SERVER = Path(__file__).resolve().parents[1] / "server"
FIXTURES = SERVER / "tests" / "fixtures"
sys.path.insert(0, str(SERVER))

import school


def fixture(name):
    return (FIXTURES / f"{name}.html").read_text(encoding="utf-8")


def sample_pdf():
    """Create a single readable PDF page from original text."""
    message = b"BT /F1 20 Tf 52 740 Td (Campus demo - sample application) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(message), message),
    ]
    parts = [b"%PDF-1.4\n"]
    offsets = []
    for number, obj in enumerate(objects, 1):
        offsets.append(sum(map(len, parts)))
        parts.append(b"%d 0 obj\n%s\nendobj\n" % (number, obj))
    start = sum(map(len, parts))
    parts.extend((b"xref\n0 6\n0000000000 65535 f \n",
                  b"".join(b"%010d 00000 n \n" % offset for offset in offsets),
                  b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % start))
    return b"".join(parts)


def fake_fetch(url, params=None, binary=False, referer=None):
    path = urlsplit(url).path
    params = params or {}
    if path == "/diet/dmu/13/view.do":
        monday = date.fromisoformat(params["monday"].replace(".", "-"))
        sample_dates = iter((monday + timedelta(days=i)).strftime("%Y.%m.%d") for i in range(5))
        return re.sub(r"2026\.12\.\d{2}", lambda _: next(sample_dates), fixture("menu"))
    if path.endswith(("artclList.do", "list.do")):
        department = path.startswith("/combBbs/")
        html = fixture("dept" if department else "school")
        page = params["page"]
        if page > (2 if department else 3):
            raise school.SchoolError("마지막 페이지를 초과했습니다.", 404)
        if page > 1:
            html = html.replace('class="_curPage">1<', f'class="_curPage">{page}<')
            html = re.sub(r"\b900\d{3}\b", lambda m: str(int(m[0]) + page * 1000), html)
            html = html.replace("[예시]", f"[예시] {page}페이지 ·")
        return html
    if binary and re.fullmatch(r"/bbs/demo/900/90100[1-3]/download\.do", path):
        return sample_pdf(), {"Content-Type": "application/pdf"}
    if re.fullmatch(r"/(?:bbs/demo/900/90\d{4}/artclView|combBbs/demo/84/901/90\d{4}/view)\.do", path):
        if path.endswith("/900003/artclView.do") or path.endswith("/900002/artclView.do"):
            return fixture("detail")
        title = "가상 학과 소식" if path.startswith("/combBbs/") else "가상 대학 공지"
        return (f'<h1 class="view-sj">[예시] {escape(title)}</h1>'
                '<div class="view-con"><p>화면 검증에 사용하는 가상 본문입니다.</p></div>')
    raise school.SchoolError("해당 가상 데이터를 찾을 수 없습니다.", 404)


if __name__ == "__main__":
    with patch.object(school, "fetch", fake_fetch):
        runpy.run_path(str(SERVER / "service.py"), run_name="__main__")
