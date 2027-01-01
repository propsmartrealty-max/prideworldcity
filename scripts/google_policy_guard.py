#!/usr/bin/env python3
"""
10-Year Google Search Policy, Anti-Spam, E-E-A-T & Core Web Vitals Guardrail.
Checks all HTML5 pages against Google Search Essentials & Spam Policies:
- No duplicate <title>, <meta name="description">, or <h1>
- No thin content (< 300 words on non-legal pages)
- No hidden keyword-stuffing blocks
- Mandatory E-E-A-T & Consent links (/privacy, /terms, /disclaimer)
- Valid canonical & JSON-LD
- Optional live PageSpeed Insights (Mobile CWV) check via --psi
"""
import argparse
import html as html_mod
import json
import pathlib
import re
import ssl
import sys
import urllib.request
from collections import Counter

SKIP_FILES = {"404.html", "leads-dashboard.html", "google9xKf_BSnoDkWuk8Z7DlA5KdU0-tidOeoI4TO_zasd2s.html"}
LEGAL_FILES = {"privacy.html", "terms.html", "disclaimer.html"}


def audit_repo() -> int:
    root = pathlib.Path(".")
    files = [f for f in sorted(root.glob("*.html")) if f.name not in SKIP_FILES]
    titles = Counter()
    descs = Counter()
    h1s = Counter()
    errors = []

    for f in files:
        txt = f.read_text(encoding="utf-8")
        tm = re.search(r"<title>(.*?)</title>", txt, re.S)
        dm = re.search(r'<meta\s+name="description"\s+content="(.*?)"', txt, re.S | re.I)
        hm = re.search(r"<h1\b[^>]*>(.*?)</h1>", txt, re.S | re.I)

        t = html_mod.unescape(tm.group(1).strip()) if tm else ""
        d = html_mod.unescape(dm.group(1).strip()) if dm else ""
        h1 = html_mod.unescape(re.sub(r"<[^>]+>", "", hm.group(1)).strip()) if hm else ""

        if t:
            titles[t] += 1
        if d:
            descs[d] += 1
        if h1:
            h1s[h1] += 1

        if f.name not in LEGAL_FILES:
            main_m = re.search(r"<main\b[^>]*>(.*?)</main>", txt, re.S | re.I)
            body = main_m.group(1) if main_m else txt
            words = len(re.sub(r"<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>|<[^>]+>", " ", body, flags=re.S | re.I).split())
            if words < 300:
                errors.append(f"{f.name}: thin content ({words} words < 300)")

        for req_link in ("/privacy", "/terms", "/disclaimer"):
            if req_link not in txt:
                errors.append(f"{f.name}: missing E-E-A-T/consent link {req_link}")

        if 'rel="canonical"' not in txt:
            errors.append(f"{f.name}: missing canonical")

        # HTML5 & Google Search Calibration gates
        tl = txt.lower()
        if not tl.lstrip().startswith("<!doctype html>"):
            errors.append(f"{f.name}: missing HTML5 doctype")
        for landmark in ("<main", "<header", "<nav", "<footer"):
            if landmark not in tl:
                errors.append(f"{f.name}: missing HTML5 landmark {landmark}>")
        for meta_req in ('name="viewport"', 'name="author"', 'name="geo.region"', "max-image-preview:large"):
            if meta_req.lower() not in tl:
                errors.append(f"{f.name}: missing Google/HTML5 meta signal {meta_req}")
        if "<time" not in tl:
            errors.append(f"{f.name}: missing HTML5 <time datetime> freshness tag")
        if "application/ld+json" not in tl:
            errors.append(f"{f.name}: missing JSON-LD structured data")
        if "&amp;amp;" in txt:
            errors.append(f"{f.name}: double-escaped &amp;amp; entity")
        if d.endswith("..."):
            errors.append(f"{f.name}: truncated meta description ending in ...")

        # Flag suspicious hidden text > 150 chars (exclude interactive FAQ accordions & modals)
        for hm_div in re.finditer(r'(<div\b[^>]*style=["\'][^"\']*display\s*:\s*none[^"\']*["\'][^>]*>)(.*?)</div>', txt, re.S | re.I):
            open_tag, inner_raw = hm_div.group(1), hm_div.group(2)
            if "faq-answer-panel" in open_tag or "vip-step" in open_tag or "modal" in open_tag.lower():
                continue
            inner_txt = re.sub(r"<[^>]+>", "", inner_raw).strip()
            if len(inner_txt) > 150:
                errors.append(f"{f.name}: large hidden text block ({len(inner_txt)} chars)")

    for label, ctr in [("title", titles), ("description", descs), ("h1", h1s)]:
        for val, cnt in ctr.items():
            if cnt > 1:
                errors.append(f"Duplicate {label} ({cnt}x): {val[:70]}")

    print(f"Google Policy Guard: audited {len(files)} HTML5 pages -> errors={len(errors)}")
    for e in errors[:20]:
        print("  ERROR:", e)
    return 1 if errors else 0


def check_psi(url: str = "https://prideworld.city/") -> None:
    ctx = ssl._create_unverified_context()
    api = f"https://www.googleapis.com/pagespeedonline/v5/runPagespeed?url={url}&strategy=mobile&category=performance&category=accessibility&category=seo"
    try:
        with urllib.request.urlopen(urllib.request.Request(api), context=ctx, timeout=45) as r:
            data = json.loads(r.read().decode("utf-8"))
            cats = data.get("lighthouseResult", {}).get("categories", {})
            scores = {k: round((v.get("score") or 0) * 100) for k, v in cats.items()}
            cls_val = data.get("lighthouseResult", {}).get("audits", {}).get("cumulative-layout-shift", {}).get("displayValue")
            lcp_val = data.get("lighthouseResult", {}).get("audits", {}).get("largest-contentful-paint", {}).get("displayValue")
            print(f"PageSpeed Mobile CWV ({url}): scores={scores}, LCP={lcp_val}, CLS={cls_val}")
    except Exception as e:
        print(f"PageSpeed Insights check skipped ({e})")


def main() -> int:
    parser = argparse.ArgumentParser(description="10-Year Google Policy & Anti-Spam Guard")
    parser.add_argument("--psi", action="store_true", help="Run live PageSpeed Insights mobile CWV check")
    args = parser.parse_args()

    rc = audit_repo()
    if args.psi:
        check_psi()
    return rc


if __name__ == "__main__":
    sys.exit(main())
