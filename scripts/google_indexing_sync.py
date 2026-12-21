#!/usr/bin/env python3
"""
Enterprise Google Search Console & Web Indexing API Sync.
- Reads service account credentials from GOOGLE_INDEXING_SA_JSON (JSON string)
  or GOOGLE_APPLICATION_CREDENTIALS (file path). Never commit keys to Git.
- Submits & verifies sitemaps on both sc-domain:prideworld.city and https://prideworld.city/.
- Publishes URLs sorted by sitemap <priority> descending (or git-changed URLs first)
  with exponential backoff retries on transient 5xx/429 responses.
- Supports --mode=all|changed|status and --limit=N.
"""
import argparse
import base64
import json
import os
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

SITES = [
    "https://prideworld.city/",
    "sc-domain:prideworld.city",
]
PRIMARY_SITE = "https://prideworld.city/"
SITEMAPS = [
    "https://prideworld.city/sitemap_index.xml",
    "https://prideworld.city/sitemap.xml",
    "https://prideworld.city/image-sitemap.xml",
    "https://prideworld.city/news-sitemap.xml",
    "https://prideworld.city/video-sitemap.xml",
    "https://prideworld.city/feed.xml",
]
SM_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def load_service_account() -> dict | None:
    raw = os.environ.get("GOOGLE_INDEXING_SA_JSON", "").strip()
    if raw:
        return json.loads(raw)
    cred_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "").strip()
    if cred_path and os.path.exists(cred_path):
        with open(cred_path, encoding="utf-8") as fh:
            return json.load(fh)
    return None


def get_access_token(sa: dict, ctx: ssl.SSLContext) -> str:
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding

    now = int(time.time())
    hdr = _b64u(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    clm = _b64u(json.dumps({
        "iss": sa["client_email"],
        "scope": "https://www.googleapis.com/auth/webmasters https://www.googleapis.com/auth/indexing",
        "aud": sa["token_uri"],
        "exp": now + 3600,
        "iat": now,
    }).encode())
    key = serialization.load_pem_private_key(sa["private_key"].encode(), password=None)
    sig = _b64u(key.sign(f"{hdr}.{clm}".encode(), padding.PKCS1v15(), hashes.SHA256()))
    body = urllib.parse.urlencode({
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": f"{hdr}.{clm}.{sig}",
    }).encode()
    req = urllib.request.Request(sa["token_uri"], data=body, method="POST")
    with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
        return json.loads(r.read().decode())["access_token"]


def _request_with_retry(
    url: str,
    method: str,
    headers: dict,
    ctx: ssl.SSLContext,
    data: bytes | None = None,
    max_retries: int = 3,
) -> tuple[int, str]:
    delay = 1.0
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
                return r.status, r.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            if e.code in (429, 500, 502, 503, 504) and attempt < max_retries:
                time.sleep(delay)
                delay *= 2
                continue
            return e.code, body
        except urllib.error.URLError as e:
            if attempt < max_retries:
                time.sleep(delay)
                delay *= 2
                continue
            return 0, str(e)
    return 0, "max retries exceeded"


def submit_and_verify_sitemaps(token: str, ctx: ssl.SSLContext) -> tuple[int, int]:
    ok = 0
    err = 0
    headers = {"Authorization": f"Bearer {token}"}
    for site in SITES:
        enc_site = urllib.parse.quote(site, safe="")
        for sm in SITEMAPS:
            enc_sm = urllib.parse.quote(sm, safe="")
            endpoint = f"https://www.googleapis.com/webmasters/v3/sites/{enc_site}/sitemaps/{enc_sm}"
            status, body = _request_with_retry(endpoint, "PUT", headers, ctx, data=b"")
            if 200 <= status < 300:
                ok += 1
                print(f"GSC Sitemap PUT [{site}] {sm} -> HTTP {status}")
            else:
                err += 1
                print(f"GSC Sitemap PUT [{site}] {sm} -> HTTP {status}: {body[:200]}")

    # Fetch sitemap health summary for primary property
    enc_primary = urllib.parse.quote(PRIMARY_SITE, safe="")
    status, body = _request_with_retry(
        f"https://www.googleapis.com/webmasters/v3/sites/{enc_primary}/sitemaps",
        "GET",
        headers,
        ctx,
    )
    if status == 200:
        data = json.loads(body)
        for item in data.get("sitemap", []):
            print(
                f"GSC Sitemap Status: {item.get('path')} | "
                f"pending={item.get('isPending')} | errors={item.get('errors')} | warnings={item.get('warnings')}"
            )
    return ok, err


def load_prioritized_urls(mode: str, limit: int) -> list[str]:
    sm_root = ET.fromstring(open("sitemap.xml", encoding="utf-8").read())
    entries: list[tuple[float, str]] = []
    for u in sm_root.findall(f"{SM_NS}url"):
        loc_el = u.find(f"{SM_NS}loc")
        pri_el = u.find(f"{SM_NS}priority")
        if loc_el is not None and loc_el.text:
            pri = float(pri_el.text) if (pri_el is not None and pri_el.text) else 0.5
            entries.append((pri, loc_el.text.strip()))

    # Sort highest priority first, preserving document order for ties
    entries.sort(key=lambda x: x[0], reverse=True)
    all_urls = [u for _, u in entries]

    if mode == "changed":
        try:
            out = subprocess.check_output(
                ["git", "diff", "--name-only", "HEAD~1", "HEAD"],
                text=True,
                stderr=subprocess.DEVNULL,
            )
            changed_urls = []
            for line in out.splitlines():
                line = line.strip()
                if not line.endswith(".html") or "/" in line:
                    continue
                if line in ("404.html", "google9xKf_BSnoDkWuk8Z7DlA5KdU0-tidOeoI4TO_zasd2s.html"):
                    continue
                slug = "" if line == "index.html" else line[:-5]
                u = f"https://prideworld.city/{slug}"
                if u in all_urls:
                    changed_urls.append(u)
            if changed_urls:
                return changed_urls[:limit]
        except Exception:
            pass

    return all_urls[:limit]


def publish_urls(token: str, ctx: ssl.SSLContext, urls: list[str], notify_type: str = "URL_UPDATED") -> tuple[int, int]:
    ok = 0
    err = 0
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    for url in urls:
        payload = json.dumps({"url": url, "type": notify_type}).encode("utf-8")
        status, body = _request_with_retry(
            "https://indexing.googleapis.com/v3/urlNotifications:publish",
            "POST",
            headers,
            ctx,
            data=payload,
        )
        if status == 200:
            ok += 1
            print(f"Indexing API [{notify_type}] {url} -> HTTP 200")
        else:
            err += 1
            print(f"Indexing API [{notify_type}] {url} -> HTTP {status}: {body[:200]}")
            if status in (403, 429):
                print("Stopping Indexing API batch due to quota/permission limit.")
                break
    return ok, err


def check_url_metadata(token: str, ctx: ssl.SSLContext, urls: list[str]) -> int:
    headers = {"Authorization": f"Bearer {token}"}
    for url in urls:
        enc = urllib.parse.quote(url, safe="")
        status, body = _request_with_retry(
            f"https://indexing.googleapis.com/v3/urlNotifications/metadata?url={enc}",
            "GET",
            headers,
            ctx,
        )
        print(f"Metadata {url} -> HTTP {status}: {body[:240]}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Google Search Console & Web Indexing API Sync")
    parser.add_argument("--mode", choices=["all", "changed", "status"], default="all")
    parser.add_argument("--type", choices=["URL_UPDATED", "URL_DELETED"], default="URL_UPDATED")
    parser.add_argument("--limit", type=int, default=200)
    args = parser.parse_args()

    sa = load_service_account()
    if not sa:
        print("GOOGLE_INDEXING_SA_JSON not set; skipping Google Search Console / Indexing API sync.")
        return 0

    ctx = ssl.create_default_context()
    token = get_access_token(sa, ctx)

    if args.mode == "status":
        urls = load_prioritized_urls("all", min(args.limit, 10))
        return check_url_metadata(token, ctx, urls)

    sm_ok, sm_err = submit_and_verify_sitemaps(token, ctx)
    urls = load_prioritized_urls(args.mode, args.limit)
    idx_ok, idx_err = publish_urls(token, ctx, urls, args.type)
    print(f"Summary: sitemaps_ok={sm_ok}, sitemaps_err={sm_err}, indexing_ok={idx_ok}, indexing_err={idx_err}")
    return 1 if (sm_ok == 0 and sm_err > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
