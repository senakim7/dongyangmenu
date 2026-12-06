"""School adapters shared by Azure Functions and the local development server."""
from collections import OrderedDict
from datetime import date, datetime, timedelta, timezone
from pathlib import PurePosixPath
import re
from threading import RLock
import time
from urllib.parse import quote, urljoin, urlsplit

import requests
from bs4 import BeautifulSoup, Comment

import limits

ORIGIN = "https://www.dongyang.ac.kr"
HOSTS = {"www.dongyang.ac.kr", "dongyang.ac.kr", "www.dmu.ac.kr", "m.dongyang.ac.kr", "m.dmu.ac.kr"}
DEPARTMENTS = {
    "ME": ("기계공학과", "104"), "ME_DES": ("기계설계공학과", "102"),
    "AUTO": ("자동화공학과", "98"), "ROBOT": ("로봇소프트웨어공학과", "100"),
    "ELEC": ("전기공학과", "96"), "SEMI": ("반도체전자공학과", "92"),
    "INFO": ("정보통신공학과", "90"), "FIRE": ("소방안전관리학과", "88"),
    "WEB": ("웹응용소프트웨어공학과", "86"), "CSE": ("컴퓨터소프트웨어공학과", "84"),
    "AI": ("인공지능소프트웨어학과", "82"), "CHEM": ("생명화학공학과", "80"),
    "BIO": ("바이오융합공학과", "78"), "ARCH": ("건축과", "76"),
    "IND": ("실내건축디자인과", "54"), "VIS": ("시각디자인과", "70"),
    "ARVR": ("ARVR콘텐츠디자인과", "70"), "BIZ": ("경영학과", "68"),
    "TAX": ("세무회계학과", "66"), "MKT": ("유통마케팅학과", "64"),
    "HOTEL": ("호텔관광학과", "62"), "MIS": ("경영정보학과", "58"),
    "BIG": ("빅데이터경영과", "60"), "FREE": ("자유전공학과", "57"),
}
ARTICLE = re.compile(r"/(?:bbs/[A-Za-z0-9_]+/\d+/\d+/artclView|combBbs/[A-Za-z0-9_]+/\d+/(?:\d+/)?\d+/view)\.do")
DOWNLOAD = re.compile(r"/bbs/[A-Za-z0-9_]+/\d+/(\d+)/download\.do")
MAX_FILE = 25 * 1024 * 1024


class SchoolError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.status = status


def stamp():
    return datetime.now(timezone.utc).isoformat()


class BoundedCache:
    """Process-local TTL + LRU. The lock also coalesces concurrent school requests."""
    def __init__(self, capacity=128):
        self.entries = OrderedDict()
        self.lock = RLock()
        self.capacity = capacity

    def get(self, key, ttl, loader):
        with self.lock:
            entry = self.entries.get(key)
            if entry and time.monotonic() - entry[0] < ttl:
                self.entries.move_to_end(key)
                return entry[1]
            value = loader()
            self.entries[key] = (time.monotonic(), value)
            self.entries.move_to_end(key)
            while len(self.entries) > self.capacity:
                self.entries.popitem(last=False)
            return value


cache = BoundedCache()


def school_url(value):
    try:
        parsed = urlsplit(value)
        valid = (parsed.scheme == "https" and parsed.hostname in HOSTS
                 and parsed.port in (None, 443) and not parsed.username and not parsed.password)
    except ValueError:
        valid = False
    if not valid:
        raise SchoolError("허용되지 않은 학교 주소입니다.", 400)
    return value


def article_url(value):
    path = urlsplit(value).path if value.startswith("https://") else value
    if not ARTICLE.fullmatch(path):
        raise SchoolError("유효하지 않은 게시글 주소입니다.", 400)
    if value.startswith("https://"):
        school_url(value)
    return ORIGIN + path


def fetch(url, params=None, binary=False, referer=None):
    # Each call has its own cookie jar; no authenticated cookies or shared user sessions.
    with requests.Session() as session:
        session.headers.update({"User-Agent": "DongyangMenu/2.0 (student information reader)", "Referer": referer or ORIGIN})
        # Count EVERY actual attempt, including retries and redirect hops.
        # Adapter-level automatic retries would hide additional school requests.
        for _ in range(4):
            school_url(url)
            for attempt in range(2):
                if attempt:
                    time.sleep(0.3)
                try:
                    with limits.upstream_request():
                        with session.get(url, params=params, timeout=(5, 15), allow_redirects=False, stream=True) as response:
                            if response.status_code in (301, 302, 303, 307, 308):
                                url = urljoin(response.url, response.headers.get("Location", ""))
                                school_url(url)  # Validate EVERY redirect before opening it.
                                params = None
                                break
                            if response.status_code in (401, 403):
                                raise SchoolError("학교 로그인이 필요하거나 접근이 제한된 자료입니다.", 403)
                            # Respect the school's own throttle; do not retry its 429.
                            if response.status_code == 429:
                                try:
                                    wait = max(1, min(3600, int(response.headers.get("Retry-After", "60"))))
                                except ValueError:
                                    wait = 60
                                limits.upstream_budget.pause(wait)
                                raise limits.RateLimited("학교 서버의 요청 한도에 도달했습니다. 잠시 후 다시 시도해 주세요.", wait)
                            if response.status_code in (502, 503, 504) and attempt == 0:
                                continue
                            response.raise_for_status()
                            limit = MAX_FILE if binary else 3 * 1024 * 1024
                            if int(response.headers.get("Content-Length", "0")) > limit:
                                raise SchoolError("파일이 너무 큽니다. 원본 게시글에서 다운로드해 주세요.", 413)
                            chunks, size = [], 0
                            for chunk in response.iter_content(64 * 1024):
                                size += len(chunk)
                                if size > limit:
                                    raise SchoolError("허용된 응답 크기를 초과했습니다.", 413)
                                chunks.append(chunk)
                            body = b"".join(chunks)
                            if binary:
                                return body, dict(response.headers)
                            return body.decode("utf-8", errors="replace")
                except requests.RequestException as exc:
                    if attempt == 1 or isinstance(exc, requests.HTTPError):
                        raise SchoolError("학교 서버에 연결하지 못했습니다. 잠시 후 새로고침해 주세요.") from exc
        raise SchoolError("학교 서버의 리다이렉트가 너무 많습니다.")


def text(node, default=""):
    return node.get_text(" ", strip=True) if node else default


def parse_notices(html, page, query=""):
    soup = BeautifulSoup(html, "html.parser")
    table = soup.select_one("table tbody")
    current = soup.select_one("._curPage")
    total = soup.select_one("._totPage")
    if not table or not current or not total:
        raise SchoolError("학교 공지 목록의 구조가 변경되어 불러올 수 없습니다.")
    total_pages = int(text(total))
    actual_page = int(text(current))
    if page > max(total_pages, 1):
        raise SchoolError("마지막 페이지를 초과했습니다.", 404)
    if actual_page != page:
        raise SchoolError("학교 서버가 요청한 페이지를 반환하지 않았습니다.")
    by_id = {}
    for row in table.select("tr"):
        subject = row.select_one(".td-subject")
        anchor = subject.select_one("a") if subject else None
        if not anchor:
            continue
        href = anchor.get("href", "")
        script = href + anchor.get("onclick", "")
        match = re.search(r"jf_combBbs_view\(\s*'([^']+)'\s*,\s*'(\d+)'\s*,\s*'(\d+)'\s*,\s*'(\d+)'\s*\)", script)
        link = (f"{ORIGIN}/combBbs/{'/'.join(match.groups())}/view.do" if match else urljoin(ORIGIN, href))
        try:
            link = article_url(link)
        except SchoolError:
            continue
        identity = re.search(r"/(\d+)/(?:artclView|view)\.do$", link).group(1)
        pinned = "공지" in text(row.select_one(".td-num")) or "notice" in row.get("class", [])
        title = text(subject.select_one("strong") or anchor)
        item = {"id": identity, "title": title, "author": text(row.select_one(".td-write")),
                "date": text(row.select_one(".td-date")), "link": link, "is_pinned": pinned}
        if identity not in by_id or pinned:
            by_id[identity] = item
    # Search source sometimes includes unrelated pinned posts. Keep title search exact.
    items = [i for i in by_id.values() if not query or query.casefold() in i["title"].casefold()]
    items.sort(key=lambda i: (i["is_pinned"], i["date"], int(i["id"])), reverse=True)
    count_node = soup.select_one(".util-search strong")
    count = int(text(count_node).replace(",", "")) if count_node and re.fullmatch(r"[\d,]+", text(count_node)) else None
    return {"items": items, "page": page, "total_pages": max(total_pages, 1), "total_count": count,
            "has_previous": page > 1, "has_next": page < total_pages, "query": query, "updated_at": stamp()}


def notices(kind="school", dept="", page=1, query=""):
    if kind not in ("school", "department") or not 1 <= page <= 10000 or len(query) > 100:
        raise SchoolError("게시판, 페이지 또는 검색어를 확인해 주세요.", 400)
    if kind == "department":
        if dept not in DEPARTMENTS:
            raise SchoolError("학과를 선택해 주세요.", 400)
        url = f"{ORIGIN}/combBbs/dmu/{DEPARTMENTS[dept][1]}/list.do"
        params = {"page": page, "findType": "sj", "findWord": query}
    else:
        dept = ""  # Ignore irrelevant department values in the school cache key.
        url = f"{ORIGIN}/bbs/dmu/677/artclList.do"
        params = {"page": page, "srchColumn": "sj", "srchWrd": query}
    return cache.get(("list", kind, dept, page, query), 120, lambda: parse_notices(fetch(url, params), page, query))


ALLOWED_TAGS = set("p div span br hr h1 h2 h3 h4 h5 h6 strong b em i u s sup sub ul ol li dl dt dd blockquote pre code table thead tbody tfoot tr th td caption colgroup col img a figure figcaption".split())


def sanitize_html(html, base):
    soup = BeautifulSoup(html, "html.parser")
    for comment in soup.find_all(string=lambda s: isinstance(s, Comment)):
        comment.extract()
    for node in list(soup.find_all(True)):
        if node.name in {"script", "style", "iframe", "object", "embed", "svg", "math", "form", "input", "button", "link", "meta", "base"}:
            node.decompose()
    for node in list(soup.find_all(True)):
        if node.name not in ALLOWED_TAGS:
            node.unwrap()
            continue
        original = dict(node.attrs)
        node.attrs = {}
        for attr in ("colspan", "rowspan", "scope", "alt", "title", "start"):
            if attr in original:
                value = str(original[attr])[:500]
                if attr in ("colspan", "rowspan", "start") and not value.isdigit():
                    continue
                node[attr] = value
        if node.name in ("a", "img"):
            attr = "href" if node.name == "a" else "src"
            url = urljoin(base, str(original.get(attr, "")).strip())
            parsed = urlsplit(url)
            safe = parsed.scheme in ("https", "mailto", "tel") if node.name == "a" else parsed.scheme == "https" and parsed.hostname in HOSTS
            if safe:
                node[attr] = url
                if node.name == "a":
                    node["rel"] = "noopener noreferrer"
                    node["target"] = "_blank"
                else:
                    node["loading"] = "lazy"
            elif node.name == "img":
                node.decompose()
    for table in list(soup.find_all("table")):
        wrapper = soup.new_tag("div", attrs={"class": "table-scroll", "tabindex": "0", "role": "region", "aria-label": "표: 좌우로 스크롤할 수 있습니다"})
        table.wrap(wrapper)
    return str(soup)


def parse_detail(html, source):
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one(".view-con")
    if content is None:
        raise SchoolError("본문을 확인할 수 없습니다. 원본 게시글에서 로그인 여부를 확인해 주세요.", 502)
    title = soup.select_one(".view-sj, .view-title")
    if title:
        for extra in title.select(".sumUrl, script"):
            extra.decompose()
    attachments = []
    for anchor in soup.select(".view-file a[href]"):
        url = urljoin(source, anchor["href"])
        match = DOWNLOAD.fullmatch(urlsplit(url).path)
        if not match:
            continue
        school_url(url)
        name = text(anchor)
        attachments.append({"id": match.group(1), "name": name,
                            "type": PurePosixPath(name).suffix[1:].upper() or "FILE",
                            "size": None, "source_url": url})
    return {"title": text(title), "date": text(soup.select_one(".write dd")),
            "author": text(soup.select_one(".writer dd")), "source_url": source,
            "html": sanitize_html(str(content), source), "attachments": attachments, "updated_at": stamp()}


def detail(path):
    source = article_url(path)
    return cache.get(("detail", source), 300, lambda: parse_detail(fetch(source), source))


MIMES = {"pdf": "application/pdf", "hwp": "application/x-hwp", "hwpx": "application/vnd.hancom.hwpx",
         "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
         "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "zip": "application/zip"}


def attachment(path, file_id):
    article = detail(path)
    file = next((f for f in article["attachments"] if f["id"] == file_id), None)
    if not file:
        raise SchoolError("게시글에 연결된 첨부파일을 찾을 수 없습니다.", 404)
    body, headers = fetch(file["source_url"], binary=True, referer=article["source_url"])
    content_type = headers.get("Content-Type", headers.get("content-type", "")).lower()
    prefix = body[:512].lstrip().lower()
    if not body or "text/html" in content_type or prefix.startswith((b"<!doctype html", b"<html", b"<script")):
        raise SchoolError("학교 서버가 파일을 제공하지 않았습니다. 원본 게시글에서 접근 권한을 확인해 주세요.", 403)
    ext = file["type"].lower()
    if ext == "pdf" and not body.startswith(b"%PDF-"):
        raise SchoolError("정상적인 PDF 파일을 받지 못했습니다.")
    if ext in ("zip", "docx", "xlsx", "hwpx") and not body.startswith(b"PK"):
        raise SchoolError("정상적인 압축 문서 파일을 받지 못했습니다.")
    if ext == "hwp" and not body.startswith((bytes.fromhex("D0CF11E0A1B11AE1"), b"HWP Document File")):
        raise SchoolError("정상적인 HWP 파일을 받지 못했습니다.")
    name = re.sub(r'[\x00-\x1f\x7f/\\"]', "_", file["name"])[:180] or "attachment"
    return body, {"Content-Type": MIMES.get(ext, "application/octet-stream"),
                  "Content-Disposition": f"attachment; filename=\"attachment.{ext or 'bin'}\"; filename*=UTF-8''{quote(name, safe='')}",
                  "Content-Length": str(len(body)), "X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"}


def parse_menu(html):
    soup = BeautifulSoup(html, "html.parser")
    title = soup.find("td", class_="tit", string=lambda s: s and "한식 메뉴" in s)
    if not title:
        raise SchoolError("학교 식단표 구조가 변경되어 불러올 수 없습니다.")
    row = title.find_parent("tr").find_next_sibling("tr")
    if not row:
        raise SchoolError("식단 데이터 행을 찾을 수 없습니다.")
    dates = re.findall(r"\d{4}\.\d{2}\.\d{2}", text(soup.select_one("table thead")))
    days = ["월", "화", "수", "목", "금"]
    items = []
    for i, col in enumerate(row.find_all("td", recursive=False)[:5]):
        raw = col.get_text("\n", strip=True)
        meal = "중식" if "[점심]" in raw else "조식" if "[아침]" in raw else "석식" if "[저녁]" in raw else None
        menu = re.sub(r"\[(점심|아침|저녁)\]", "", raw).strip()
        if menu in ("", "-", "메뉴 정보 없음"):
            menu = ""
        items.append({"day": days[i], "date": dates[i].replace(".", "-") if i < len(dates) else None, "meal": meal, "menu": menu})
    return {"items": items, "updated_at": stamp(), "source_url": f"{ORIGIN}/diet/dmu/13/view.do"}


def menus(day=None):
    if day:
        try:
            selected = date.fromisoformat(day)
        except ValueError as exc:
            raise SchoolError("날짜 형식은 YYYY-MM-DD입니다.", 400) from exc
        if abs((selected - datetime.now(timezone(timedelta(hours=9))).date()).days) > 90:
            raise SchoolError("식단은 오늘 기준 90일 이내로 조회해 주세요.", 400)
    else:
        selected = datetime.now(timezone(timedelta(hours=9))).date()
    monday = selected - timedelta(days=selected.weekday())
    params = {"monday": monday.strftime("%Y.%m.%d")}
    return cache.get(("menu", monday.isoformat()), 600, lambda: parse_menu(fetch(f"{ORIGIN}/diet/dmu/13/view.do", params)))
