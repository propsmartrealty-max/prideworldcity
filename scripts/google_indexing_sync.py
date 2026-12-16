#!/usr/bin/env python3
"""
Programmatic Google Search Console Sitemap & Indexing API Sync.
Reads service account JSON from GOOGLE_INDEXING_SA_JSON env var (never commit keys to Git).
"""
import base64
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

SITE_URL = "https://prideworld.city/"
SITEMAPS = [
    "https://prideworld.city/sitemap_index.xml",
    "https://prideworld.city/sitemap.xml",
    "https://prideworld.city/image-sitemap.xml",
    "https://prideworld.city/news-sitemap.xml",
    "https://prideworld.city/feed.xml",
]


def _b64u(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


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


def submit_sitemaps(token: str, ctx: ssl.SSLContext) -> None:
    enc_site = urllib.parse.quote(SITE_URL, safe="")
    for sm in SITEMAPS:
        enc_sm = urllib.parse.quote(sm, safe="")
        endpoint = f"https://www.googleapis.com/webmasters/v3/sites/{enc_site}/sitemaps/{enc_sm}"
        req = urllib.request.Request(
            endpoint,
            data=b"",
            headers={"Authorization": f"Bearer {token}"},
            method="PUT",
        )
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
                print(f"GSC Sitemap PUT {sm} -> HTTP {r.status}")
        except urllib.error.HTTPError as e:
            print(f"GSC Sitemap PUT {sm} -> HTTP {e.code}: {e.read().decode()}")


def publish_urls(token: str, ctx: ssl.SSLContext, limit: int = 200) -> None:
    sm_root = ET.fromstring(open("sitemap.xml", encoding="utf-8").read())
    urls = [
        el.text
        for el in sm_root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
    ][:limit]
    for url in urls:
        req = urllib.request.Request(
            "https://indexing.googleapis.com/v3/urlNotifications:publish",
            data=json.dumps({"url": url, "type": "URL_UPDATED"}).encode(),
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
                print(f"Indexing API {url} -> HTTP {r.status}")
        except urllib.error.HTTPError as e:
            print(f"Indexing API {url} -> HTTP {e.code}: {e.read().decode()}")
            if e.code in (403, 429):
                break


def main() -> int:
    raw = os.environ.get("GOOGLE_INDEXING_SA_JSON", "").strip()
    if not raw:
        print("GOOGLE_INDEXING_SA_JSON not set; skipping Google Search Console / Indexing API sync.")
        return 0
    sa = json.loads(raw)
    ctx = ssl.create_default_context()
    token = get_access_token(sa, ctx)
    submit_sitemaps(token, ctx)
    publish_urls(token, ctx)
    return 0


if __name__ == "__main__":
    sys.exit(main())
