#!/usr/bin/env python3
"""
Programmatic Google SEO, Schema, Accessibility & Ecosystem Verification Suite
for https://prideworld.city/ (Pride World City, Charoli, Pune).

Usage:
  python3 scripts/seo_suite.py verify
  python3 scripts/seo_suite.py sync
  python3 scripts/seo_suite.py indexnow
"""

import datetime
import glob
import json
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET


INDEXNOW_KEY = "4f8a9c2e1b7d3056a8e9f2c1b4d7a035"
BASE_URL = "https://prideworld.city"


def verify():
    html_files = sorted(
        f for f in glob.glob("*.html") if f not in ("404.html", "leads-dashboard.html") and not f.startswith("google")
    )
    errors = []
    slugs = {"" if f == "index.html" else f[:-5] for f in html_files}

    for f in html_files:
        s = open(f, encoding="utf-8").read()
        slug = "" if f == "index.html" else f[:-5]
        expected = f"{BASE_URL}/{slug}"

        # 1. Title, og:site_name, googlebot & twitter:card
        if not re.search(r"<title>[^<]+</title>", s):
            errors.append(f"{f}: missing <title>")
        if '<meta property="og:site_name" content="Pride World City">' not in s:
            errors.append(f"{f}: missing og:site_name")
        if 'name="googlebot"' not in s:
            errors.append(f"{f}: missing googlebot meta")
        if 'name="twitter:card"' not in s:
            errors.append(f"{f}: missing twitter:card meta")
        for legal in ("/privacy", "/terms", "/disclaimer"):
            if legal not in s:
                errors.append(f"{f}: missing footer link {legal}")

        # 2. Canonical & og:url
        cm = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', s)
        og = re.search(r'<meta\s+property="og:url"\s+content="([^"]+)"', s)
        if not cm or cm.group(1) != expected:
            errors.append(f"{f}: canonical mismatch ({cm.group(1) if cm else None} != {expected})")
        if not og or og.group(1) != expected:
            errors.append(f"{f}: og:url mismatch ({og.group(1) if og else None} != {expected})")

        # 3. Landmarks (<nav> & <main>)
        if f not in ("privacy.html", "terms.html"):
            if "<nav" not in s:
                errors.append(f"{f}: missing <nav> landmark")
            if "<main" not in s:
                errors.append(f"{f}: missing <main> landmark")

        # 4. Image alt + explicit width/height
        for tag in re.findall(r"<img\b[^>]*>", s):
            if "alt=" not in tag:
                errors.append(f"{f}: <img> missing alt")
            if "width=" not in tag or "height=" not in tag:
                errors.append(f"{f}: <img> missing width/height")

        # 5. Visible Charoli entity
        body_text = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", s, flags=re.S)
        if "charoli" not in body_text.lower():
            errors.append(f"{f}: missing 'Charoli' in visible body")

        # 6. JSON-LD validity, FAQPage & SpeakableSpecification
        if '"FAQPage"' not in s and f not in ("articles.html", "privacy.html", "terms.html"):
            errors.append(f"{f}: missing FAQPage schema")
        if '"SpeakableSpecification"' not in s and f not in ("privacy.html", "terms.html"):
            errors.append(f"{f}: missing SpeakableSpecification schema")
        for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try:
                json.loads(b)
            except Exception as e:
                errors.append(f"{f}: invalid JSON-LD ({e})")

        # 7. Broken internal links
        for href in re.findall(r'href="(/[^"#?]*)"', s):
            if (
                href.startswith(("/assets/", "/css/", "/js/", "/data/", "/api/", "/.well-known/"))
                or href in ("/favicon.ico", "/feed.xml", "/opensearch.xml", "/site.webmanifest", "/sitemap.xml", "/llms.txt", "/llms-full.txt", "/ai-facts.json", "/pride-world-city-locations.kml")
            ):
                continue
            target = href.lstrip("/")
            if target not in slugs:
                errors.append(f"{f}: broken internal href {href}")

    # 8. XML & JSON feeds
    for xml_file in ("sitemap_index.xml", "sitemap.xml", "news-sitemap.xml", "image-sitemap.xml", "feed.xml", "google-shopping-feed.xml"):
        try:
            ET.fromstring(open(xml_file, encoding="utf-8").read())
        except Exception as e:
            errors.append(f"{xml_file}: invalid XML ({e})")

    for json_file in ("ai-facts.json", "openapi.json", ".well-known/ai-plugin.json", "speculation.json"):
        try:
            json.loads(open(json_file, encoding="utf-8").read())
        except Exception as e:
            errors.append(f"{json_file}: invalid JSON ({e})")

    sm_root = ET.fromstring(open("sitemap.xml", encoding="utf-8").read())
    sm_urls = {
        el.text
        for el in sm_root.findall(
            "{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
        )
    }
    for f in html_files:
        u = f"{BASE_URL}/" if f == "index.html" else f"{BASE_URL}/{f[:-5]}"
        if u not in sm_urls:
            errors.append(f"sitemap.xml missing {u}")

    print(f"Verified {len(html_files)} HTML files, {len(sm_urls)} sitemap URLs, 0=pass -> errors={len(errors)}")
    for err in errors[:25]:
        print("  ERROR:", err)
    return 1 if errors else 0


def indexnow():
    sm_root = ET.fromstring(open("sitemap.xml", encoding="utf-8").read())
    urls = [
        el.text
        for el in sm_root.findall(
            "{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
        )
    ]
    payload = {
        "host": "prideworld.city",
        "key": INDEXNOW_KEY,
        "keyLocation": f"{BASE_URL}/{INDEXNOW_KEY}.txt",
        "urlList": urls,
    }
    req = urllib.request.Request(
        "https://api.indexnow.org/indexnow",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    resp = urllib.request.urlopen(req, timeout=20)
    print(f"IndexNow submitted {len(urls)} URLs -> HTTP {resp.status}")
    return 0


def sync():
    """Programmatically sync sitemap.xml, sitemap_index.xml, and news-sitemap.xml from git history & IST clock."""
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    now_ist = datetime.datetime.now(ist)
    today_date = now_ist.strftime("%Y-%m-%d")
    now_iso = now_ist.strftime("%Y-%m-%dT%H:%M:00+05:30")

    sm = open("sitemap.xml", encoding="utf-8").read()
    html_files = sorted(
        f for f in glob.glob("*.html") if f not in ("404.html", "leads-dashboard.html") and not f.startswith("google")
    )
    updated_urls = 0
    for f in html_files:
        slug = "" if f == "index.html" else f[:-5]
        try:
            res = subprocess.run(
                ["git", "log", "-1", "--format=%cs", "--", f],
                capture_output=True, text=True, check=False
            )
            mod_date = res.stdout.strip() or today_date
        except Exception:
            mod_date = today_date
        new_sm, n = re.subn(
            rf"(<loc>{re.escape(BASE_URL)}/{re.escape(slug)}</loc>\s*<lastmod>)[^<]+(</lastmod>)",
            rf"\g<1>{mod_date}\g<2>",
            sm,
        )
        if new_sm != sm:
            sm = new_sm
            updated_urls += n
    open("sitemap.xml", "w", encoding="utf-8").write(sm)

    for fn in ("sitemap_index.xml", "news-sitemap.xml"):
        txt = open(fn, encoding="utf-8").read()
        tag = "lastmod" if fn == "sitemap_index.xml" else "news:publication_date"
        txt = re.sub(rf"<{tag}>[^<]+</{tag}>", f"<{tag}>{now_iso}</{tag}>", txt)
        open(fn, "w", encoding="utf-8").write(txt)

    # Sync feed.xml (RSS 2.0) and feed.json (JSON Feed 1.1) across all indexable HTML pages
    import html as html_mod
    from email.utils import format_datetime
    rfc822_now = format_datetime(now_ist)
    feed_items = []
    rss_items = []
    for f in html_files:
        slug = "" if f == "index.html" else f[:-5]
        url = f"{BASE_URL}/{slug}"
        raw = open(f, encoding="utf-8").read()
        tm = re.search(r"<title>(.*?)</title>", raw, re.S | re.I)
        dm = re.search(r'<meta\s+name="description"\s+content="([^"]*)"', raw, re.I)
        im = re.search(r'<meta\s+property="og:image"\s+content="([^"]*)"', raw, re.I)
        title = html_mod.unescape(re.sub(r"\s+", " ", tm.group(1)).strip()) if tm else slug or "Pride World City"
        desc = html_mod.unescape(dm.group(1).strip()) if dm else title
        img = im.group(1).strip() if im else f"{BASE_URL}/assets/images/og-share.jpg"
        feed_items.append({
            "id": url,
            "url": url,
            "title": title,
            "summary": desc,
            "date_published": now_iso,
            "image": img,
            "language": "en-IN",
        })
        rss_items.append(
            "    <item>\n"
            f"      <title>{html_mod.escape(title)}</title>\n"
            f"      <link>{url}</link>\n"
            f"      <guid isPermaLink=\"true\">{url}</guid>\n"
            f"      <pubDate>{rfc822_now}</pubDate>\n"
            f"      <description>{html_mod.escape(desc)}</description>\n"
            f"      <media:content url=\"{html_mod.escape(img)}\" medium=\"image\" />\n"
            "    </item>"
        )

    rss_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:media="http://search.yahoo.com/mrss/">\n'
        "  <channel>\n"
        "    <title>Pride World City Pune — Research Guides &amp; Township Updates</title>\n"
        f"    <link>{BASE_URL}/</link>\n"
        f'    <atom:link href="{BASE_URL}/feed.xml" rel="self" type="application/rss+xml" />\n'
        "    <description>Verified research guides, cluster launches, master plans, MahaRERA updates, and Pune real estate intelligence for Pride World City, Charholi Budruk, Pune.</description>\n"
        "    <language>en-IN</language>\n"
        f"    <lastBuildDate>{rfc822_now}</lastBuildDate>\n"
        + "\n".join(rss_items) + "\n"
        "  </channel>\n"
        "</rss>\n"
    )
    open("feed.xml", "w", encoding="utf-8").write(rss_xml)

    json_feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": "Pride World City, Charholi Pune — Official Township & Real Estate Feed",
        "home_page_url": f"{BASE_URL}/",
        "feed_url": f"{BASE_URL}/feed.json",
        "description": "400-acre integrated township in Charholi Budruk, Pune 412105 — clusters, floor plans, MahaRERA status, Pune Airport/Viman Nagar/Kharadi guides & NRI resources.",
        "language": "en-IN",
        "authors": [{"name": "Pride World City Portal", "url": f"{BASE_URL}/"}],
        "items": feed_items,
    }
    open("feed.json", "w", encoding="utf-8").write(json.dumps(json_feed, indent=2, ensure_ascii=False) + "\n")

    # Sync image-sitemap.xml across all 149 indexable HTML pages (preserving existing multi-image entries and adding missing pages)
    img_url_blocks = []
    for f in html_files:
        slug = "" if f == "index.html" else f[:-5]
        url = f"{BASE_URL}/{slug}"
        raw = open(f, encoding="utf-8").read()
        tm = re.search(r"<title>(.*?)</title>", raw, re.S | re.I)
        title = html_mod.unescape(re.sub(r"\s+", " ", tm.group(1)).strip()) if tm else "Pride World City Charholi"
        found_imgs = []
        for m in re.finditer(r'(?:src|content)="(?:https://prideworld\.city)?(/assets/images/[^"?#]+)"', raw, re.I):
            img_url = f"{BASE_URL}{m.group(1)}"
            if img_url not in found_imgs:
                found_imgs.append(img_url)
        if not found_imgs:
            found_imgs = [f"{BASE_URL}/assets/images/og-share.jpg"]
        img_tags = "\n".join(
            "    <image:image>\n"
            f"      <image:loc>{html_mod.escape(iu)}</image:loc>\n"
            f"      <image:title>{html_mod.escape(title)}</image:title>\n"
            "    </image:image>"
            for iu in found_imgs[:6]
        )
        img_url_blocks.append(f"  <url>\n    <loc>{url}</loc>\n{img_tags}\n  </url>")

    img_sm = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'
        + "\n".join(img_url_blocks) + "\n"
        "</urlset>\n"
    )
    open("image-sitemap.xml", "w", encoding="utf-8").write(img_sm)

    # Sync ai-facts.json guidesAndTools across all indexable guide/article/comparison pages
    try:
        af = json.loads(open("ai-facts.json", encoding="utf-8").read())
    except FileNotFoundError:
        af = None
    if af is not None:
        cluster_urls = {c.get("url") for c in af.get("clusters", []) if c.get("url")}
        existing_guides = af.get("guidesAndTools", [])
        existing_urls = {g.get("url") for g in existing_guides if g.get("url")}
        skip_guide_files = {"index.html", "privacy.html", "terms.html", "disclaimer.html"}
        added_guides = 0
        for f in html_files:
            if f in skip_guide_files:
                continue
            url = f"{BASE_URL}/{f[:-5]}"
            if url in cluster_urls or url in existing_urls:
                continue
            raw = open(f, encoding="utf-8").read()
            tm = re.search(r"<title>(.*?)</title>", raw, re.S | re.I)
            title = html_mod.unescape(re.sub(r"\s+", " ", tm.group(1)).strip()) if tm else f[:-5].replace("-", " ").title()
            topics = f[:-5].replace("-", " ")
            existing_guides.append({"title": title, "topics": topics, "url": url})
            existing_urls.add(url)
            added_guides += 1
        if added_guides > 0:
            af["guidesAndTools"] = existing_guides
            open("ai-facts.json", "w", encoding="utf-8").write(json.dumps(af, indent=2, ensure_ascii=False) + "\n")

    print(f"Synced {len(html_files)} sitemap URLs (updated={updated_urls}), image-sitemap.xml, feed.xml, feed.json, sitemap_index.xml & news-sitemap.xml -> {now_iso}")
    return verify()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if cmd == "verify":
        sys.exit(verify())
    elif cmd == "sync":
        sys.exit(sync())
    elif cmd == "indexnow":
        sys.exit(indexnow())
    else:
        print("Unknown command:", cmd)
        sys.exit(2)
