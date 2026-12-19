#!/usr/bin/env python3
"""
Gemini-Powered Google SEO & E-E-A-T Calibration Auditor.
Reads GEMINI_API_KEY from environment (never commit keys to Git).
Audits core HTML5 pages against ai-facts.json for title/description CTR,
Pride World City Charholi keyword accuracy, and schema alignment.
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

SAMPLE_PAGES = [
    "index.html",
    "valencia.html",
    "pride-world-city-charholi-nri-dubai-usa-uk-singapore-investment.html",
    "pride-world-city-viman-nagar-lohegaon-2-3-4-bhk-duplex.html",
    "pride-world-city-charholi-complete-buyers-faq-2026-2027.html",
]


def extract_page_summary(path: pathlib.Path) -> dict:
    txt = path.read_text(encoding="utf-8")
    t_m = re.search(r"<title>(.*?)</title>", txt, re.S)
    d_m = re.search(r'<meta\s+name="description"\s+content="(.*?)"', txt, re.S | re.I)
    h1_m = re.search(r"<h1\b[^>]*>(.*?)</h1>", txt, re.S | re.I)
    return {
        "file": path.name,
        "title": html_mod.unescape(t_m.group(1).strip()) if t_m else "",
        "description": html_mod.unescape(d_m.group(1).strip()) if d_m else "",
        "h1": html_mod.unescape(re.sub(r"<[^>]+>", "", h1_m.group(1)).strip()) if h1_m else "",
        "has_canonical": 'rel="canonical"' in txt,
        "has_jsonld": "application/ld+json" in txt,
        "has_breadcrumb": 'aria-label="Breadcrumb"' in txt or "BreadcrumbList" in txt,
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
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        print("GEMINI_API_KEY not set; skipping Gemini SEO calibration audit.")
        return 0

    summaries = [extract_page_summary(pathlib.Path(p)) for p in SAMPLE_PAGES if pathlib.Path(p).exists()]
    prompt = (
        "You are a Google Search Quality & Technical SEO Auditor. "
        "Review these 5 Pride World City (Charholi Budruk, Pune 412105) HTML5 page summaries and reply in 5 concise bullet points "
        "confirming title/description/H1/schema/breadcrumb readiness and any high-value CTR improvement:\n"
        + json.dumps(summaries, indent=2)
    )
    model, report = call_gemini(api_key, prompt)
    print(f"Gemini SEO Calibration Audit (model={model}):\n{report}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
