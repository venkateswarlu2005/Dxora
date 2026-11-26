import asyncio
import json
from collections import OrderedDict
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup

from app.config import Settings
from app.core.exceptions import WebsiteFetchError, WebsiteTimeoutError
from app.utils.validators import resolve_public_addresses, validate_url_shape


class WebsiteExtractor:
    """Fetch a small set of HTML pages, pinning each request to a validated IP."""

    def __init__(self, settings: Settings):
        self.settings = settings

    async def fetch(self, url: str, include_internal: bool = True) -> dict:
        pages: list[dict] = []
        seen: set[str] = set()
        queue = [url]
        host0 = urlsplit(url).hostname
        while queue and len(pages) < self.settings.max_pages:
            target = queue.pop(0)
            normalized = target.split("#", 1)[0]
            if normalized in seen:
                continue
            seen.add(normalized)
            try:
                html, final_url = await self._get(target)
                page = self._extract(html, final_url)
                if page["text"]:
                    pages.append(page)
                if include_internal and len(pages) == 1:
                    for link in page["links"]:
                        parsed = urlsplit(link)
                        if parsed.hostname != host0:
                            continue
                        hint = (parsed.path + " " + parsed.query).lower()
                        if any(
                            word in hint
                            for word in ("about", "service", "solution", "product", "company")
                        ):
                            queue.append(link)
            except WebsiteTimeoutError:
                if not pages:
                    raise
            except WebsiteFetchError:
                if not pages:
                    raise
        if not pages:
            raise WebsiteFetchError()
        merged = OrderedDict()
        for page in pages:
            for paragraph in page["paragraphs"]:
                key = " ".join(paragraph.lower().split())
                if len(key) > 35:
                    merged.setdefault(key, paragraph)
        content = "\n".join(merged.values())[: self.settings.max_content_chars]
        return {
            "url": pages[0]["url"],
            "title": pages[0]["title"],
            "meta_description": pages[0]["meta_description"],
            "headings": pages[0]["headings"],
            "pages": pages,
            "content": content,
        }

    async def _get(self, initial_url: str) -> tuple[str, str]:
        current = initial_url
        for _ in range(self.settings.max_redirects + 1):
            host, port = validate_url_shape(current)
            try:
                ips = await asyncio.wait_for(
                    asyncio.to_thread(resolve_public_addresses, host, port),
                    timeout=self.settings.fetch_timeout_seconds,
                )
            except TimeoutError as exc:
                raise WebsiteTimeoutError() from exc
            selected = ips[0]
            parsed = urlsplit(current)
            # The URL host is replaced by the vetted IP, preventing a second DNS lookup.
            ip_host = f"[{selected}]" if ":" in selected else selected
            request_url = urlunsplit(
                (parsed.scheme, f"{ip_host}:{port}", parsed.path or "/", parsed.query, "")
            )
            host_header = f"[{host}]" if ":" in host else host
            default_port = 443 if parsed.scheme == "https" else 80
            headers = {
                "Host": host_header if port == default_port else f"{host_header}:{port}",
                "User-Agent": "DxoraLinkAnalysis/1.0 (+website metadata fetcher)",
                "Accept": "text/html,application/xhtml+xml;q=0.9",
            }
            extensions = {"sni_hostname": host} if parsed.scheme == "https" else {}
            timeout = httpx.Timeout(self.settings.fetch_timeout_seconds)
            try:
                async with httpx.AsyncClient(
                    timeout=timeout, follow_redirects=False, verify=True, trust_env=False
                ) as client:
                    async with client.stream(
                        "GET", request_url, headers=headers, extensions=extensions
                    ) as response:
                        if response.is_redirect:
                            location = response.headers.get("location")
                            if not location:
                                raise WebsiteFetchError()
                            current = urljoin(current, location)
                            continue
                        if response.status_code < 200 or response.status_code >= 300:
                            raise WebsiteFetchError()
                        media = response.headers.get("content-type", "").lower()
                        if "text/html" not in media and "application/xhtml+xml" not in media:
                            raise WebsiteFetchError()
                        chunks, size = [], 0
                        async for chunk in response.aiter_bytes():
                            size += len(chunk)
                            if size > self.settings.max_html_bytes:
                                raise WebsiteFetchError()
                            chunks.append(chunk)
                        return b"".join(chunks).decode(
                            response.encoding or "utf-8", errors="replace"
                        ), current
            except httpx.TimeoutException as exc:
                raise WebsiteTimeoutError() from exc
            except httpx.HTTPError as exc:
                raise WebsiteFetchError() from exc
        raise WebsiteFetchError()

    @staticmethod
    def _extract(html: str, url: str) -> dict:
        soup = BeautifulSoup(html, "html.parser")
        jsonld = []
        for block in soup.select('script[type="application/ld+json"]'):
            try:
                jsonld.append(json.loads(block.string or block.get_text()))
            except (ValueError, TypeError):
                continue
        for node in soup.select(
            "script,style,noscript,svg,iframe,form,nav,footer,header,aside,[hidden]"
        ):
            node.decompose()
        title = soup.title.get_text(" ", strip=True) if soup.title else ""
        meta = soup.find("meta", attrs={"name": "description"})
        description = meta.get("content", "").strip() if meta else ""
        headings = [
            h.get_text(" ", strip=True) for h in soup.select("h1,h2,h3") if h.get_text(strip=True)
        ][:40]
        root = soup.find("main") or soup.find("article") or soup.body or soup
        paragraphs = []
        for el in root.select("p,li,h1,h2,h3,[itemprop='description']"):
            text = " ".join(el.get_text(" ", strip=True).split())
            if len(text) >= 30:
                paragraphs.append(text)
        links = []
        for a in soup.select("a[href]"):
            href = urljoin(url, a.get("href", ""))
            if urlsplit(href).scheme in {"http", "https"}:
                links.append(href)
        return {
            "url": url,
            "title": title,
            "meta_description": description,
            "headings": headings,
            "paragraphs": list(OrderedDict.fromkeys(paragraphs)),
            "text": "\n".join(paragraphs),
            "links": list(OrderedDict.fromkeys(links))[:150],
            "structured_data": jsonld[:10],
        }
