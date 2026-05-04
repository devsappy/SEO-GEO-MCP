"""Site auditor for SEO + GEO signals.

Fetches a URL plus its robots.txt, /llms.txt, and sitemap, then extracts
objective signals (schema, E-E-A-T, AI crawler access, technical SEO)
and computes 0-100 scores per pillar plus a composite.

The output is intended for an LLM to interpret into findings + recommendations.
"""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

AI_BOTS = [
    "GPTBot",
    "ChatGPT-User",
    "OAI-SearchBot",
    "ClaudeBot",
    "Claude-Web",
    "anthropic-ai",
    "PerplexityBot",
    "Perplexity-User",
    "Google-Extended",
    "Applebot-Extended",
    "Bytespider",
    "CCBot",
    "cohere-ai",
    "Diffbot",
    "Amazonbot",
    "Meta-ExternalAgent",
    "FacebookBot",
]

USER_AGENT = "SEO-GEO-MCP/0.1 (+audit)"
TIMEOUT = httpx.Timeout(20.0, connect=10.0)


async def audit_site(url: str) -> dict:
    """Run a comprehensive SEO + GEO audit on a single URL.

    Returns a dict with keys: url, base_url, fetched_at, page, http,
    robots_txt, llms_txt, sitemap, scores.
    """
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed = urlparse(url)
    base = f"{parsed.scheme}://{parsed.netloc}"

    async with httpx.AsyncClient(
        headers={"User-Agent": USER_AGENT},
        timeout=TIMEOUT,
        follow_redirects=True,
    ) as client:
        page, robots, llms, sitemap = await asyncio.gather(
            _fetch(client, url),
            _fetch(client, urljoin(base, "/robots.txt")),
            _fetch(client, urljoin(base, "/llms.txt")),
            _fetch(client, urljoin(base, "/sitemap.xml")),
            return_exceptions=True,
        )

    result: dict = {
        "url": url,
        "base_url": base,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }

    if isinstance(page, dict) and page.get("ok"):
        result["page"] = _analyze_page(page["text"], url)
        result["http"] = {
            "status": page["status"],
            "final_url": page["url"],
            "headers": _security_headers(page["headers"]),
            "elapsed_ms": page["elapsed_ms"],
        }
    else:
        err = page.get("error") if isinstance(page, dict) else str(page)
        result["page"] = {"error": err}
        result["http"] = {"error": err}

    result["robots_txt"] = _analyze_robots(robots)
    result["llms_txt"] = _analyze_llms(llms)
    result["sitemap"] = _analyze_sitemap(sitemap)
    result["scores"] = _compute_scores(result)

    return result


async def _fetch(client: httpx.AsyncClient, url: str) -> dict:
    try:
        resp = await client.get(url)
        return {
            "ok": True,
            "url": str(resp.url),
            "status": resp.status_code,
            "headers": dict(resp.headers),
            "text": resp.text if resp.status_code < 400 else "",
            "elapsed_ms": int(resp.elapsed.total_seconds() * 1000),
        }
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}


def _analyze_page(html: str, url: str) -> dict:
    soup = BeautifulSoup(html, "lxml")

    title = soup.title.string.strip() if soup.title and soup.title.string else None
    meta_desc = _meta(soup, "description")
    canonical = _link(soup, "canonical")
    meta_robots = _meta(soup, "robots")
    viewport = _meta(soup, "viewport")
    og_title = _og(soup, "og:title")
    og_desc = _og(soup, "og:description")
    lang = soup.html.get("lang") if soup.html else None

    headings = {
        f"h{i}": [h.get_text(strip=True) for h in soup.find_all(f"h{i}")]
        for i in range(1, 4)
    }

    schemas = []
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string
        if not raw:
            continue
        try:
            data = json.loads(raw)
            schemas.append(_summarize_schema(data))
        except (json.JSONDecodeError, TypeError):
            schemas.append({"error": "invalid JSON-LD"})

    text = soup.get_text(separator=" ", strip=True)
    word_count = len(text.split())

    eeat = {
        "author_meta": _meta(soup, "author"),
        "byline_present": bool(
            soup.find(class_=["author", "byline", "post-author"])
            or soup.find(attrs={"rel": "author"})
        ),
        "published_date": _meta(soup, "article:published_time")
        or _time_attr(soup, "datePublished")
        or _time_attr(soup, "published"),
        "modified_date": _meta(soup, "article:modified_time")
        or _time_attr(soup, "dateModified")
        or _time_attr(soup, "modified"),
        "outbound_links": _count_outbound(soup, url),
    }

    return {
        "title": title,
        "title_length": len(title) if title else 0,
        "meta_description": meta_desc,
        "meta_description_length": len(meta_desc) if meta_desc else 0,
        "canonical": canonical,
        "meta_robots": meta_robots,
        "viewport": viewport,
        "lang": lang,
        "og_title": og_title,
        "og_description": og_desc,
        "headings": headings,
        "h1_count": len(headings.get("h1", [])),
        "schema_jsonld": schemas,
        "schema_count": len(schemas),
        "word_count": word_count,
        "eeat": eeat,
    }


def _summarize_schema(data) -> dict:
    if isinstance(data, list):
        return {"types": [_get_type(d) for d in data]}
    if isinstance(data, dict):
        return {
            "type": _get_type(data),
            "has_sameAs": "sameAs" in data,
            "has_author": "author" in data,
            "has_publisher": "publisher" in data,
        }
    return {}


def _get_type(d):
    if isinstance(d, dict):
        return d.get("@type")
    return None


def _meta(soup, name: str):
    tag = soup.find("meta", attrs={"name": name}) or soup.find(
        "meta", attrs={"property": name}
    )
    if tag and tag.get("content"):
        return tag["content"].strip()
    return None


def _og(soup, prop: str):
    tag = soup.find("meta", attrs={"property": prop})
    if tag and tag.get("content"):
        return tag["content"].strip()
    return None


def _link(soup, rel: str):
    tag = soup.find("link", rel=rel)
    return tag.get("href") if tag else None


def _time_attr(soup, kind: str):
    tag = soup.find("time", attrs={"itemprop": kind}) or soup.find(
        "time", attrs={"class": kind}
    )
    return tag.get("datetime") if tag else None


def _count_outbound(soup, page_url: str) -> int:
    host = urlparse(page_url).netloc
    count = 0
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("http"):
            link_host = urlparse(href).netloc
            if link_host and link_host != host:
                count += 1
    return count


def _analyze_robots(result) -> dict:
    if not isinstance(result, dict) or not result.get("ok"):
        return {"present": False}
    text = result.get("text", "")
    if not text or result.get("status", 404) >= 400:
        return {"present": False, "status": result.get("status")}

    bot_status: dict = {}
    current_agents: list = []
    last_was_rule = False

    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            current_agents = []
            last_was_rule = False
            continue
        if ":" not in line:
            continue
        directive, value = (p.strip() for p in line.split(":", 1))
        d_lower = directive.lower()
        if d_lower == "user-agent":
            if last_was_rule:
                current_agents = []
                last_was_rule = False
            current_agents.append(value)
        elif d_lower in ("disallow", "allow") and current_agents:
            last_was_rule = True
            for ua in current_agents:
                bot_status.setdefault(ua, {"allow": [], "disallow": []})
                bot_status[ua][d_lower].append(value)

    wildcard = bot_status.get("*", {})
    ai_access: dict = {}
    for bot in AI_BOTS:
        rules = bot_status.get(bot)
        if rules:
            blocked = "/" in rules.get("disallow", [])
            ai_access[bot] = "blocked" if blocked else "allowed"
        elif "/" in wildcard.get("disallow", []):
            ai_access[bot] = "blocked (wildcard)"
        else:
            ai_access[bot] = "allowed"

    return {
        "present": True,
        "ai_crawler_access": ai_access,
        "blocked_count": sum(1 for v in ai_access.values() if "blocked" in v),
        "size_bytes": len(text),
    }


def _analyze_llms(result) -> dict:
    if not isinstance(result, dict) or not result.get("ok"):
        return {"present": False}
    if result.get("status", 404) >= 400:
        return {"present": False, "status": result.get("status")}
    text = result.get("text", "")
    head = text.lstrip().lower()[:300]
    if not text or "<html" in head or "<!doctype" in head:
        return {"present": False, "note": "URL returned non-llms.txt content"}

    return {
        "present": True,
        "size_bytes": len(text),
        "line_count": len(text.splitlines()),
        "starts_with_h1": text.lstrip().startswith("# "),
    }


def _analyze_sitemap(result) -> dict:
    if not isinstance(result, dict) or not result.get("ok"):
        return {"present": False}
    if result.get("status", 404) >= 400:
        return {"present": False, "status": result.get("status")}
    text = result.get("text", "")
    return {
        "present": True,
        "url_count": text.count("<loc>"),
        "is_index": "<sitemapindex" in text,
    }


def _security_headers(headers: dict) -> dict:
    h = {k.lower(): v for k, v in headers.items()}
    return {
        "strict_transport_security": h.get("strict-transport-security"),
        "content_security_policy": bool(h.get("content-security-policy")),
        "x_robots_tag": h.get("x-robots-tag"),
        "x_frame_options": h.get("x-frame-options"),
    }


def _compute_scores(result: dict) -> dict:
    page = result.get("page", {})
    robots = result.get("robots_txt", {})
    llms = result.get("llms_txt", {})

    if robots.get("present"):
        access = robots.get("ai_crawler_access", {})
        allowed = sum(1 for v in access.values() if v == "allowed")
        crawler_score = int(100 * allowed / max(len(access), 1))
    else:
        crawler_score = 70

    schema_count = page.get("schema_count", 0)
    schema_score = min(100, schema_count * 25)

    if llms.get("present") and llms.get("starts_with_h1"):
        llms_score = 100
    elif llms.get("present"):
        llms_score = 50
    else:
        llms_score = 0

    eeat = page.get("eeat", {})
    eeat_signals = sum(
        [
            bool(eeat.get("author_meta") or eeat.get("byline_present")),
            bool(eeat.get("published_date")),
            bool(eeat.get("modified_date")),
            eeat.get("outbound_links", 0) >= 3,
        ]
    )
    eeat_score = int(100 * eeat_signals / 4)

    tech_signals = sum(
        [
            bool(page.get("canonical")),
            bool(page.get("viewport")),
            page.get("h1_count") == 1,
            bool(page.get("title")) and 30 <= page.get("title_length", 0) <= 65,
            bool(page.get("meta_description"))
            and 50 <= page.get("meta_description_length", 0) <= 160,
        ]
    )
    tech_score = int(100 * tech_signals / 5)

    composite = int(
        (crawler_score + schema_score + llms_score + eeat_score + tech_score) / 5
    )

    return {
        "composite": composite,
        "ai_crawler_access": crawler_score,
        "schema_markup": schema_score,
        "llms_txt": llms_score,
        "eeat": eeat_score,
        "technical_seo": tech_score,
    }
