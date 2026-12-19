#!/usr/bin/env python3
"""
Full-Portal Gemini-Powered Google SEO & E-E-A-T Calibration Auditor.
Reads GEMINI_API_KEY from environment (never commit keys to Git).
1. Scans all 123+ HTML5 pages locally for title/meta/H1/canonical/JSON-LD/breadcrumb/llms readiness.
2. Sends portal-wide metrics + top flagship & any flagged pages to Gemini API for SEO hardening review.
"""
import html as html_mod
import json
import os
import pathlib
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

MODELS = [
    "gemini-2.5-flash",
    "gemini-flash-lite-latest",
    "gemini-flash-latest",
    "gemini-2.5-pro",
]

SKIP_FILES = {"404.html", "google9xKf_BSnoDkWuk8Z7DlA5KdU0-tidOeoI4TO_zasd2s.html"}


def extract_page_summary(path: pathlib.Path) -> dict:
    txt = path.read_text(encoding="utf-8")
    t_m = re.search(r"<title>(.*?)</title>", txt, re.S)
    d_m = re.search(r'<meta\s+name="description"\s+content="(.*?)"', txt, re.S | re.I)
    h1_m = re.search(r"<h1\b[^>]*>(.*?)</h1>", txt, re.S | re.I)
    title = html_mod.unescape(t_m.group(1).strip()) if t_m else ""
    desc = html_mod.unescape(d_m.group(1).strip()) if d_m else ""
    return {
        "file": path.name,
        "title_len": len(title),
        "desc_len": len(desc),
        "has_h1": bool(h1_m),
        "has_canonical": 'rel="canonical"' in txt,
        "has_jsonld": "application/ld+json" in txt,
        "has_breadcrumb": 'aria-label="Breadcrumb"' in txt or "BreadcrumbList" in txt,
        "has_llms": "llms.txt" in txt and "ai-facts.json" in txt,
        "title": title,
    }


def call_gemini(api_key: str, prompt: str) -> tuple[str, str]:
    ctx = ssl.create_default_context()
    payload = json.dumps({
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1, "maxOutputTokens": 512},
    }).encode("utf-8")

    last_err = ""
    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(api_key)}"
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
                data = json.loads(r.read().decode("utf-8"))
                parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts).strip()
                if text:
                    return model, text
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}: {e.read().decode('utf-8', errors='replace')[:180]}"
            continue
        except (urllib.error.URLError, TimeoutError) as e:
            last_err = str(e)
            continue
    return "unavailable", f"Gemini SEO audit skipped ({last_err or 'models busy'})."


def main() -> int:
    pages = [
        extract_page_summary(p)
        for p in sorted(pathlib.Path(".").glob("*.html"))
        if p.name not in SKIP_FILES
    ]
    flagged = [
        p for p in pages
        if not (p["has_h1"] and p["has_canonical"] and p["has_jsonld"] and p["has_breadcrumb"] and p["has_llms"])
        or p["title_len"] > 65
        or p["desc_len"] > 165
    ]
    print(f"Scanned {len(pages)} HTML5 pages: flagged={len(flagged)}")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY not set; skipping Gemini API SEO review.")
        return 0

    sample = flagged[:5] if flagged else pages[:5]
    prompt = (
        f"You are a Google Search Quality & Technical SEO Auditor for Pride World City, Charholi Budruk, Pune (412105). "
        f"We scanned all {len(pages)} HTML5 pages on https://prideworld.city/ (flagged={len(flagged)}). "
        f"Audit these pages for Pride World City keyword dominance (Valencia, Wellington, Miami, Montreal, Boston, Kingsbury, Brooklyn, Manhattan, Atlantic, SOHO, 1-4 BHK, Duplex, Viman Nagar, Lohegaon Airport, Kharadi EON IT Park, NRI Dubai/USA/UK/SG) "
        f"and give 5 concise bullet points on Google SERP #1 readiness, E-E-A-T, and Indexing API priority:\n"
        + json.dumps(sample, indent=2)
    )
    model, report = call_gemini(api_key, prompt)
    output = f"### Gemini SEO & Indexing Audit (`{model}`)\n- Scanned: **{len(pages)}** HTML5 pages (`flagged={len(flagged)}`)\n\n{report}\n"
    print(output)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write("\n" + output + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
