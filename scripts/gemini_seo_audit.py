#!/usr/bin/env python3
"""
Full-Portal Gemini-Powered Google SEO & E-E-A-T Calibration Auditor.
Reads GEMINI_API_KEY from environment (never commit keys to Git).
1. Scans all 123+ HTML5 pages locally for title/meta/H1/canonical/JSON-LD/breadcrumb/llms readiness.
2. Sends portal-wide metrics + top flagship & any flagged pages to Gemini API for SEO hardening review.
"""
import datetime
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

SKIP_FILES = {"404.html", "leads-dashboard.html", "google9xKf_BSnoDkWuk8Z7DlA5KdU0-tidOeoI4TO_zasd2s.html"}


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
        "has_time": "<time " in txt.lower(),
        "has_geo": 'name="geo.region"' in txt.lower(),
        "has_main_entity": "mainentityofpage" in txt.lower(),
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


def fetch_gsc_top_queries(limit: int = 10) -> list[dict]:
    raw_sa = os.environ.get("GOOGLE_INDEXING_SA_JSON", "").strip()
    if not raw_sa:
        return []
    try:
        import base64, time
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding

        sa = json.loads(raw_sa)
        now = int(time.time())
        b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")
        hdr = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
        clm = b64(json.dumps({
            "iss": sa["client_email"],
            "scope": "https://www.googleapis.com/auth/webmasters.readonly",
            "aud": sa["token_uri"],
            "exp": now + 3600,
            "iat": now,
        }).encode())
        key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
        sig = b64(key.sign(f"{hdr}.{clm}".encode(), padding.PKCS1v15(), hashes.SHA256()))
        ctx = ssl.create_default_context()
        tok_req = urllib.request.Request(
            sa["token_uri"],
            data=urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer", "assertion": f"{hdr}.{clm}.{sig}"}).encode(),
            method="POST",
        )
        with urllib.request.urlopen(tok_req, context=ctx, timeout=15) as r:
            tok = json.loads(r.read().decode())["access_token"]

        end = datetime.date.today()
        start = end - datetime.timedelta(days=28)
        enc_site = urllib.parse.quote("https://prideworld.city/", safe="")
        q_req = urllib.request.Request(
            f"https://www.googleapis.com/webmasters/v3/sites/{enc_site}/searchAnalytics/query",
            data=json.dumps({
                "startDate": start.isoformat(),
                "endDate": end.isoformat(),
                "dimensions": ["query", "page"],
                "rowLimit": limit,
            }).encode(),
            headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(q_req, context=ctx, timeout=15) as r:
            return json.loads(r.read().decode()).get("rows", [])
    except Exception:
        return []


def check_edge_endpoints() -> dict:
    ctx = ssl._create_unverified_context()
    out = {}
    for ep in ("https://prideworld.city/api/health", "https://prideworld.city/api/ask"):
        try:
            req = urllib.request.Request(ep, headers={"User-Agent": "PWC-CI-HealthCheck/1.0"})
            with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
                out[ep] = json.loads(r.read().decode("utf-8"))
        except Exception as e:
            out[ep] = {"ok": False, "error": str(e)}
    return out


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

    edge_status = check_edge_endpoints()
    gsc_rows = fetch_gsc_top_queries(10)
    sample = flagged[:5] if flagged else pages[:5]
    prompt = (
        f"You are a Google Search Quality & Technical SEO Auditor for Pride World City, Charholi Budruk, Pune (412105). "
        f"We scanned all {len(pages)} HTML5 pages on https://prideworld.city/ (flagged={len(flagged)}, gsc_rows={len(gsc_rows)}). "
        f"Audit these pages (and any GSC query/CTR rows) for Pride World City keyword dominance (Valencia, Wellington, Miami, Montreal, Boston, Kingsbury, Brooklyn, Manhattan, Atlantic, SOHO, 1-4 BHK, Duplex, Viman Nagar, Lohegaon Airport, Kharadi EON IT Park, NRI Dubai/USA/UK/SG) "
        f"and give 5 concise bullet points on Google SERP #1 readiness, E-E-A-T, and CTR optimization:\n"
        + json.dumps({"pages": sample, "gsc_top_queries": gsc_rows, "edge_health": edge_status}, indent=2)
    )
    model, report = call_gemini(api_key, prompt)
    health_ok = edge_status.get("https://prideworld.city/api/health", {}).get("ok")
    ask_ok = edge_status.get("https://prideworld.city/api/ask", {}).get("configured")
    output = (
        f"### Gemini SEO & Indexing Audit (`{model}`)\n"
        f"- Scanned: **{len(pages)}** HTML5 pages (`flagged={len(flagged)}`)\n"
        f"- Cloudflare Edge `/api/health`: `ok={health_ok}` | Gemini `/api/ask`: `configured={ask_ok}`\n\n"
        f"{report}\n"
    )
    print(output)

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "").strip()
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write("\n" + output + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
