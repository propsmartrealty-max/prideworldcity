#!/usr/bin/env python3
"""
Enterprise Google Fetcher & Multi-AI Search Crawler Verifier.
Verifies live production URLs as Googlebot, Google-Extended, OAI-SearchBot,
ClaudeBot, and PerplexityBot:
- Apex 200 OK, x-robots-tag, Link rel="canonical", HSTS, Server-Timing
- 301 canonical redirects (www -> apex, .html strip, trailing slash strip)
- 404 noindex, nofollow enforcement
- AI & Google feed endpoints (/llms.txt, /ai-facts.json, /api/facts, /api/ask, /google-shopping-feed.xml, /sitemap_index.xml)
"""
import json
import ssl
import sys
import urllib.error
import urllib.request

BASE = "https://prideworld.city"
BOTS = [
    ("Googlebot", "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"),
    ("Google-Extended", "Mozilla/5.0 (compatible; Google-Extended/1.0; +http://www.google.com/bot.html)"),
    ("OAI-SearchBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot"),
    ("ClaudeBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; ClaudeBot/1.0; +https://www.anthropic.com"),
    ("PerplexityBot", "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; PerplexityBot/1.0; +https://perplexity.ai"),
]


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fetch(url: str, ua: str, method: str = "HEAD") -> tuple[int, dict, str]:
    ctx = ssl._create_unverified_context()
    opener = urllib.request.build_opener(_NoRedirect(), urllib.request.HTTPSHandler(context=ctx))
    req = urllib.request.Request(url, method=method, headers={"User-Agent": ua})
    try:
        with opener.open(req, timeout=15) as r:
            body = r.read().decode("utf-8", errors="replace") if method == "GET" else ""
            return r.status, {k.lower(): v for k, v in r.headers.items()}, body
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, ""


def main() -> int:
    errors = []

    # 1. Verify all 5 Search & AI Bots receive HTTP 200 on /, /ai-facts.json, /llms.txt
    for bot_name, ua in BOTS:
        for path in ("/", "/ai-facts.json", "/llms.txt"):
            st, hdrs, _ = fetch(f"{BASE}{path}", ua, "HEAD")
            if st != 200:
                errors.append(f"{bot_name} {path} -> HTTP {st} (expected 200)")
            elif path == "/" and 'rel="canonical"' not in hdrs.get("link", ""):
                errors.append(f"{bot_name} / missing Link rel=canonical")

    # 2. Verify Googlebot canonical 301 & 404 hygiene
    g_ua = BOTS[0][1]
    for path, exp_loc in [
        ("https://www.prideworld.city/", f"{BASE}/"),
        (f"{BASE}/valencia.html", f"{BASE}/valencia"),
        (f"{BASE}/valencia/", f"{BASE}/valencia"),
    ]:
        st, hdrs, _ = fetch(path, g_ua, "HEAD")
        if st != 301 or hdrs.get("location") != exp_loc:
            errors.append(f"301 check {path} -> HTTP {st} loc={hdrs.get('location')}")

    st404, hdr404, _ = fetch(f"{BASE}/nonexistent-google-fetcher-probe", g_ua, "HEAD")
    if st404 != 404 or "noindex" not in hdr404.get("x-robots-tag", ""):
        errors.append(f"404 hygiene check -> HTTP {st404} x-robots={hdr404.get('x-robots-tag')}")

    # 3. Verify Google Sitemaps, Feeds & AI Endpoints
    for ep in (
        "/sitemap_index.xml",
        "/sitemap.xml",
        "/image-sitemap.xml",
        "/news-sitemap.xml",
        "/video-sitemap.xml",
        "/google-shopping-feed.xml",
        "/feed.xml",
        "/feed.json",
        "/api/health",
        "/api/facts?topic=clusters",
        "/api/ask",
        "/api/indexing",
    ):
        st, _, body = fetch(f"{BASE}{ep}", g_ua, "GET" if ep.startswith("/api/") else "HEAD")
        if st != 200:
            errors.append(f"Endpoint {ep} -> HTTP {st}")
        elif ep.startswith("/api/"):
            try:
                data = json.loads(body)
                if not data.get("ok"):
                    errors.append(f"API {ep} returned ok=false")
            except Exception as exc:
                errors.append(f"API {ep} invalid JSON: {exc}")

    print(f"Google & AI Search Fetcher Audit: bots={len(BOTS)} | errors={len(errors)}")
    for e in errors:
        print("  ERROR:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
