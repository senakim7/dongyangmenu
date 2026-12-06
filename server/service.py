"""HTTP routing without a cloud dependency, also used by smoke tests."""
import json
from pathlib import Path
from urllib.parse import parse_qs
import limits

from school import SchoolError, DEPARTMENTS, notices, menus, detail, attachment

WEB = Path(__file__).parent / "web"
LEGAL = Path(__file__).parent / "legal"
ASSETS = {"app.js": "text/javascript; charset=utf-8", "styles.css": "text/css; charset=utf-8"}
API_PATHS = {"/api/GetSchoolNotice", "/api/GetDeptNotice", "/api/NoticePage", "/api/GetSchoolMenu",
             "/api/MenuPage", "/api/NoticeDetail", "/api/Departments", "/api/DownloadAttachment"}
SECURITY = {"X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' https://www.dongyang.ac.kr https://www.dmu.ac.kr https://m.dongyang.ac.kr https://m.dmu.ac.kr; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}


def handle(path, params):
    headers = dict(SECURITY)
    try:
        if path in API_PATHS:
            limits.api_budget.check()
        legal_pages = {"/api/privacy": "privacy.html", "/api/licenses": "licenses.html"}
        if path.rstrip("/") in legal_pages:
            body = (LEGAL / legal_pages[path.rstrip("/")]).read_bytes()
            # The same self-contained document (including its style hash) is bundled offline in Android.
            from bs4 import BeautifulSoup
            policy = BeautifulSoup(body, "html.parser").find("meta", attrs={"http-equiv": "Content-Security-Policy"})
            headers.update({"Content-Type": "text/html; charset=utf-8", "Cache-Control": "public, max-age=300",
                            "Content-Security-Policy": policy["content"] + "; frame-ancestors 'none'"})
            return 200, headers, body
        if path in ("/", "/api/app", "/api/app/"):
            headers["Content-Type"] = "text/html; charset=utf-8"
            return 200, headers, (WEB / "index.html").read_bytes()
        if path.startswith("/api/assets/"):
            name = path.removeprefix("/api/assets/")
            if name not in ASSETS:
                raise SchoolError("파일을 찾을 수 없습니다.", 404)
            headers.update({"Content-Type": ASSETS[name], "Cache-Control": "public, max-age=300"})
            return 200, headers, (WEB / name).read_bytes()
        if path == "/api/DownloadAttachment":
            with limits.download_request():
                body, file_headers = attachment(params.get("article", ""), params.get("file_id", ""))
            headers.update(file_headers)
            return 200, headers, body
        if path in ("/api/GetSchoolNotice", "/api/GetDeptNotice", "/api/NoticePage"):
            kind = "department" if path.endswith("GetDeptNotice") else params.get("kind", "school")
            try:
                page = int(params.get("page", "1"))
            except ValueError:
                raise SchoolError("페이지는 정수여야 합니다.", 400)
            result = notices(kind, params.get("dept_code", ""), page, params.get("q", "").strip())
            # Preserve the deployed Android v1 array contract on legacy routes.
            if path != "/api/NoticePage" and "page" not in params and "q" not in params:
                result = result["items"]
        elif path in ("/api/GetSchoolMenu", "/api/MenuPage"):
            result = menus(params.get("date"))
            if path == "/api/GetSchoolMenu":
                result = result["items"]
        elif path == "/api/NoticeDetail":
            result = detail(params.get("article", ""))
        elif path == "/api/Departments":
            result = [{"code": code, "name": data[0]} for code, data in DEPARTMENTS.items()]
        else:
            raise SchoolError("요청한 기능을 찾을 수 없습니다.", 404)
        headers.update({"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-cache"})
        return 200, headers, json.dumps(result, ensure_ascii=False).encode("utf-8")
    except limits.RateLimited as exc:
        headers.update({"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store",
                        "Retry-After": str(exc.retry_after)})
        return 429, headers, json.dumps({"error": str(exc), "retry_after": exc.retry_after}, ensure_ascii=False).encode("utf-8")
    except SchoolError as exc:
        headers["Content-Type"] = "application/json; charset=utf-8"
        return exc.status, headers, json.dumps({"error": str(exc)}, ensure_ascii=False).encode("utf-8")


if __name__ == "__main__":
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            from urllib.parse import urlsplit
            url = urlsplit(self.path)
            params = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                status, headers, body = handle(url.path, params)
            except Exception:
                import logging
                logging.exception("Local request failed")
                status, headers, body = 500, {"Content-Type": "application/json"}, b'{"error":"Internal server error"}'
            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)
    print("DongyangMenu: http://127.0.0.1:8765/api/app", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
