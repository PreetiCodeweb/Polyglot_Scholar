"""Robots-aware scrape fallback for allowed landing pages."""

from __future__ import annotations

import time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests

from packages.polyglot.config import SCRAPE_USER_AGENT
from packages.polyglot.db import SessionLocal
from packages.polyglot.models import ScrapeLog

_LAST_FETCH = 0.0
MIN_INTERVAL = 1.0


def _log(url: str, allowed: bool, status: str, detail: str) -> None:
    session = SessionLocal()
    try:
        session.add(ScrapeLog(url=url[:2048], allowed=1 if allowed else 0, status=status, detail=detail[:2000]))
        session.commit()
    except Exception:
        session.rollback()
    finally:
        session.close()


def robots_allowed(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        _log(url, False, "invalid", "URL is not http(s)")
        return False
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    parser = RobotFileParser()
    try:
        parser.set_url(robots_url)
        parser.read()
        allowed = parser.can_fetch(SCRAPE_USER_AGENT, url)
    except Exception as exc:
        _log(url, False, "robots-error", str(exc))
        return False
    _log(url, allowed, "robots", "allowed" if allowed else "disallowed")
    return allowed


def _rate_limit() -> None:
    global _LAST_FETCH
    wait = MIN_INTERVAL - (time.time() - _LAST_FETCH)
    if wait > 0:
        time.sleep(wait)
    _LAST_FETCH = time.time()


def scrape_landing(url: str) -> dict:
    if not url:
        return {"ok": False, "reason": "missing-url"}
    if not robots_allowed(url):
        return {"ok": False, "reason": "robots-disallowed", "url": url, "oa_status": "unknown"}
    _rate_limit()
    try:
        response = requests.get(url, timeout=15, headers={"User-Agent": SCRAPE_USER_AGENT})
    except requests.RequestException as exc:
        _log(url, True, "fetch-error", str(exc))
        return {"ok": False, "reason": "fetch-error", "url": url}
    if response.status_code >= 400:
        _log(url, True, f"http-{response.status_code}", response.text[:200])
        return {"ok": False, "reason": f"http-{response.status_code}", "url": url}

    content_type = response.headers.get("Content-Type", "")
    if "pdf" in content_type.lower() or response.content.startswith(b"%PDF"):
        _log(url, True, "pdf", "direct-pdf")
        return {"ok": True, "url": url, "pdf_url": url, "text": "", "oa_status": "open"}

    html = response.text
    pdf_url = None
    for marker in ('href="', "href='"):
        start = 0
        while True:
            idx = html.find(marker, start)
            if idx < 0:
                break
            end = html.find(marker[-1], idx + len(marker))
            href = html[idx + len(marker) : end]
            start = end + 1
            if ".pdf" in href.lower():
                pdf_url = urljoin(url, href)
                break
        if pdf_url:
            break

    text = ""
    try:
        from lxml import html as lhtml

        tree = lhtml.fromstring(html)
        for bad in tree.xpath("//script|//style|//noscript"):
            bad.drop_tree()
        text = " ".join(tree.xpath("//p//text() | //article//text() | //h1//text() | //h2//text()"))
        text = " ".join(text.split())[:12000]
    except Exception:
        text = " ".join(html.split())[:4000]

    paywalled = any(token in html.lower() for token in ("purchase pdf", "subscribe to view", "paywall"))
    oa_status = "closed" if paywalled and not pdf_url else ("open" if pdf_url or text else "unknown")
    _log(url, True, "html", f"pdf={bool(pdf_url)} chars={len(text)} oa={oa_status}")
    return {
        "ok": bool(pdf_url or text) and oa_status != "closed",
        "url": url,
        "pdf_url": pdf_url,
        "text": text,
        "oa_status": oa_status,
        "reason": "paywalled" if oa_status == "closed" else "ok",
    }
