"""Shared offline HTML for Android assets and the existing Azure Functions app."""
import base64
import hashlib
from html import escape

CSS = """:root{color-scheme:light dark;--bg:#fff;--fg:#17233b;--muted:#52617a;--line:#dce4ef;--blue:#285fe5;--soft:#f2f6ff}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.85 system-ui,sans-serif;overflow-wrap:anywhere}main{max-width:800px;margin:auto;padding:24px 20px 56px}h1{font-size:28px;line-height:1.4;margin:8px 0 16px}h2{font-size:20px;line-height:1.5;margin:32px 0 12px}h3{font-size:17px}p,ul{margin:12px 0}a{color:var(--blue)}.eyebrow,.muted{color:var(--muted)}.eyebrow{font-size:13px;font-weight:700;letter-spacing:1px}.review{background:var(--soft);border:1px solid var(--line);border-radius:12px;padding:16px}.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:15px}th,td{padding:12px;text-align:left;vertical-align:top;border:1px solid var(--line);min-width:120px}details{padding:12px 0;border-bottom:1px solid var(--line)}summary{cursor:pointer;min-height:48px;padding:8px 0;font-weight:600}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.7 ui-monospace,monospace}footer{margin-top:40px;padding-top:16px;border-top:1px solid var(--line);font-size:14px;color:var(--muted)}@media(prefers-color-scheme:dark){:root{--bg:#111a2b;--fg:#edf2ff;--muted:#b7c5dc;--line:#34435a;--blue:#9ab8ff;--soft:#1c2b44}}"""
STYLE_HASH = base64.b64encode(hashlib.sha256(CSS.encode()).digest()).decode()
CSP = "default-src 'none'; style-src 'sha256-" + STYLE_HASH + "'; base-uri 'none'; form-action 'none'"


def page(title, body):
    return f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}"><title>{escape(title)} · 동양 캠퍼스</title>
<style>{CSS}</style></head><body><main><p class="eyebrow">DONGYANG CAMPUS</p><h1>{escape(title)}</h1>{body}
<footer>학생이 제작한 비공식 학교 정보 서비스 · 문의 <a href="mailto:djkcookie3800@gmail.com">djkcookie3800@gmail.com</a></footer>
</main></body></html>'''
