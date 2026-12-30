#!/usr/bin/env python3
"""
Pride World City — Programmatic Off-Page SEO, Citations, Blog/Vlog Syndication & AI Outreach Engine
Canonical Domain: https://prideworld.city/

Usage:
  python3 scripts/offpage_ai_engine.py generate   # Generate offpage_pack/ assets from ai-facts.json & sitemap.xml
  python3 scripts/offpage_ai_engine.py ping       # Ping IndexNow (all URLs) & WebSub RSS hub (feed.xml)
  python3 scripts/offpage_ai_engine.py audit      # Verify live syndication & citation endpoints
"""

import csv
import json
import os
import ssl
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

BASE_URL = "https://prideworld.city"
INDEXNOW_KEY = "4f8a9c2e1b7d3056a8e9f2c1b4d7a035"
OUT_DIR = "offpage_pack"

NAP = {
    "business_name": "Pride World City Advisory Desk",
    "street_address": "Pride World City, Adjacent to D.Y. Patil Knowledge City, Charholi Budruk",
    "city": "Pune",
    "state": "Maharashtra",
    "postal_code": "412105",
    "country": "IN",
    "phone": "+91 77440 09295",
    "website": "https://prideworld.city/",
    "latitude": "18.6226969",
    "longitude": "73.9159102",
    "category": "Real Estate Agency / Integrated Township Advisory",
    "short_desc": "400-acre integrated mega township in Charholi Budruk, Pune 412105. 1 to 4.5 BHK homes & duplexes from ₹45L*–₹2.15Cr*. 10 mins to Pune Airport.",
    "long_desc": (
        "Pride World City (Charholi Budruk / Charoli, Pune 412105) is a 400-acre master-planned integrated township by Pride Purple Group, "
        "featuring 12 residential & commercial clusters (Valencia, Miami, Wellington, Montreal, Boston Central, Kingsbury, Brooklyn, Manhattan, "
        "Atlantic, Notting Hill, Long Island, SoHo, Pride Tech Park), Global Indian International School (GIIS), 7-acre central lake, "
        "and 50,000 sq.ft Club Royale. Helpline: +91 77440 09295. MahaRERA registered."
    ),
}

DIRECTORIES = [
    ("Google Business Profile", "https://business.google.com/", "Primary Maps & Local 3-Pack", "High"),
    ("Bing Places for Business", "https://www.bingplaces.com/", "Microsoft Search & Copilot Local", "High"),
    ("Apple Business Connect", "https://businessconnect.apple.com/", "Apple Maps & Siri Spotlight", "High"),
    ("Justdial", "https://www.justdial.com/", "India Local Business Citation", "High"),
    ("Sulekha Property", "https://www.sulekha.com/", "India Local Services & Real Estate", "Medium-High"),
    ("IndiaMART", "https://www.indiamart.com/", "B2B & Commercial Tech Park Citation", "Medium-High"),
    ("99acres Partner Profile", "https://www.99acres.com/", "Real Estate Authority Backlink", "High"),
    ("Magicbricks Partner Profile", "https://www.magicbricks.com/", "Real Estate Authority Backlink", "High"),
    ("Housing.com Partner Profile", "https://housing.com/", "Real Estate Authority Backlink", "High"),
    ("NoBroker", "https://www.nobroker.in/", "Pune Local Listing Citation", "Medium-High"),
    ("SquareYards", "https://www.squareyards.com/", "Pune Township Advisory Citation", "Medium-High"),
    ("Wikidata Entity", "https://www.wikidata.org/", "Knowledge Graph Reconciliation", "Very High"),
    ("Crunchbase", "https://www.crunchbase.com/", "Organization Entity Authority", "High"),
    ("Clutch", "https://clutch.co/", "Business Advisory Directory", "Medium"),
    ("Foursquare", "https://foursquare.com/", "Geo-Location & Maps Data Aggregator", "High"),
    ("MapQuest", "https://www.mapquest.com/", "Geo-Location Directory", "Medium"),
    ("TradeIndia", "https://www.tradeindia.com/", "Commercial & Retail Citation", "Medium"),
    ("YellowPages India", "https://www.yellowpages.co.in/", "NAP Consistency Citation", "Medium"),
    ("PuneOnline Directory", "https://www.puneonline.in/", "Hyperlocal Pune Directory", "Medium-High"),
    ("Hotfrog India", "https://www.hotfrog.in/", "Business Citation", "Medium"),
]


def load_facts():
    with open("ai-facts.json", "r", encoding="utf-8") as fp:
        return json.load(fp)


def generate():
    os.makedirs(OUT_DIR, exist_ok=True)
    facts = load_facts()
    clusters = facts.get("clusters", [])
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1. Directory Citations CSV
    cit_path = os.path.join(OUT_DIR, "directory_citations.csv")
    with open(cit_path, "w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow([
            "Directory", "Submission URL", "Role", "Priority",
            "Business Name", "Address", "City", "State", "PIN", "Phone",
            "Canonical Website", "Coordinates", "Short Description", "Long Description"
        ])
        full_addr = f"{NAP['street_address']}, {NAP['city']}, {NAP['state']} {NAP['postal_code']}"
        coords = f"{NAP['latitude']}, {NAP['longitude']}"
        for d_name, d_url, d_role, d_prio in DIRECTORIES:
            writer.writerow([
                d_name, d_url, d_role, d_prio,
                NAP["business_name"], full_addr, NAP["city"], NAP["state"],
                NAP["postal_code"], NAP["phone"], NAP["website"], coords,
                NAP["short_desc"], NAP["long_desc"]
            ])

    # 2. Google Business Profile (GBP) 12-Week Posts JSON
    gbp_posts = []
    for idx, c in enumerate(clusters[:12], start=1):
        cname = c.get("name", "")
        c_url = c.get("url", BASE_URL)
        utm_url = f"{c_url}?utm_source=gbp&utm_medium=organic&utm_campaign=week_{idx:02d}_{c.get('id', 'cluster')}"
        gbp_posts.append({
            "week": idx,
            "cluster": cname,
            "cta_type": "LEARN_MORE",
            "cta_url": utm_url,
            "summary": (
                f"Explore {cname} at Pride World City, Charholi Budruk, Pune ({c.get('status', '')}). "
                f"Configurations: {', '.join(c.get('configurations', []))} ({c.get('carpetArea', '')}), "
                f"starting {c.get('priceStarting', '₹85 Lacs*')}. MahaRERA: {c.get('maharera', '')}. "
                f"Just 10 mins from Pune Airport & 18 mins from Kharadi IT Park. Book your VIP tour today!"
            ),
        })
    gbp_path = os.path.join(OUT_DIR, "gbp_posts_2026.json")
    with open(gbp_path, "w", encoding="utf-8") as fp:
        json.dump({"generatedAt": now_iso, "posts": gbp_posts}, fp, indent=2, ensure_ascii=False)

    # 3. Blog & Q&A Syndication Drafts (Markdown)
    synd_path = os.path.join(OUT_DIR, "blog_syndication_drafts.md")
    synd_content = f"""# Pride World City — White-Hat Blog & Q&A Syndication Pack (2026)

> Generated: {now_iso} | Canonical Source: {BASE_URL}/
> Syndication Rule: Always set `rel="canonical"` (on Medium/Hashnode/Substack) or include a clear source attribution link back to the target URL on `https://prideworld.city/`.

---

## 1. Medium / LinkedIn Pulse Article: Why North-East Pune (Charholi) Outperforms West Pune Value in 2026
- **Canonical Target:** {BASE_URL}/charholi-vs-kharadi-vs-baner-vs-hinjawadi-pune-real-estate
- **Body Summary:** While Baner, Balewadi, and Kharadi prices have crossed ₹10,800–₹14,500/sq.ft, Charholi Budruk's 400-acre integrated township [Pride World City]({BASE_URL}/) offers entry from ₹7,200–₹8,800/sq.ft with an operational GIIS K–12 school, 7-acre central lake, and 10-minute access to Pune International Airport. Compare full 2026 ROI and rental yield data in our [Pune Micro-Market Benchmark Guide]({BASE_URL}/pune-real-estate-market-2026-complete-guide).

---

## 2. Quora / Reddit Answer: Is Pride World City Charholi Good for IT Professionals Working in Kharadi or Viman Nagar?
- **Canonical Target:** {BASE_URL}/flats-near-kharadi-eon-it-park
- **Answer Draft:** Yes—Pride World City sits 4.8 km (10 mins) from Pune International Airport and 11 km (18 mins) from Kharadi EON IT Park & World Trade Center. With 5M+ sq.ft already delivered and 10,000+ families, it delivers 4.8%–6.0% rental yields. Explore cluster-by-cluster comparisons for [Pride Valencia]({BASE_URL}/valencia), [Pride Miami]({BASE_URL}/miami), and [Pride Wellington]({BASE_URL}/wellington), or check verified resident pros/cons on our [2026 Ground Reality Audit]({BASE_URL}/pride-world-city-reviews-owner-feedback).

---

## 3. Substack / NRI Newsletter Feature: 4 BHK Double-Height Duplex Sky Villas in Pune Under ₹2 Cr
- **Canonical Target:** {BASE_URL}/montreal
- **Feature Draft:** Buyers looking for villa-scale living without leaving Pune's airport corridor are gravitating toward [Pride Montreal]({BASE_URL}/montreal), featuring 1,850 sq.ft 4 BHK Double-Height Duplex Sky Villas (+ 210 sq.ft terrace) from ₹1.65 Cr* with touch-panel IoT automation and acoustic glass glazing (MahaRERA: `P52100077138`). Calculate exact Pune stamp duty and EMIs using the [Interactive 2026 Calculator]({BASE_URL}/pride-world-city-emi-stamp-duty-calculator).

---

## 4. PCMC & Bhosari MIDC Executive Relocation Guide
- **Canonical Target:** {BASE_URL}/flats-near-bhosari-chakan-midc-charholi
- **Draft:** Located 15 minutes from Bhosari MIDC via Alandi–Dighi Road, [Pride World City Charholi]({BASE_URL}/) offers PCMC manufacturing and EV leaders an immediate upgrade from standalone Moshi/Dudulgaon buildings into a gated 400-acre ecosystem with 70% open green space. Compare [Charholi vs Moshi PCMC]({BASE_URL}/charholi-vs-moshi-dudulgaon-real-estate) and [Ready-to-Move Zero-GST Flats]({BASE_URL}/ready-to-move-flats-in-charholi-pune).

---

## 5. Viman Nagar, Kalyani Nagar & Koregaon Park Lifestyle Alternative
- **Canonical Target:** {BASE_URL}/flats-near-viman-nagar-kalyani-nagar-koregaon-park-pune
- **Draft:** With Viman Nagar, Kalyani Nagar, and Koregaon Park averaging ₹12,500–₹19,500/sq.ft, [Pride World City]({BASE_URL}/) provides a 14–22 minute commute to East Pune's prime dining and commercial hubs at 35% lower capital cost. View [2 BHK Flats in Charholi]({BASE_URL}/2-bhk-flats-in-charholi-pune), [3 BHK Luxury Flats]({BASE_URL}/3-bhk-flats-in-charholi-pune), and [Viman Nagar & Lohegaon 2–4 BHK Duplex Guide]({BASE_URL}/pride-world-city-viman-nagar-lohegaon-2-3-4-bhk-duplex).

---

## 6. Global NRI & OCI Playbook (Dubai, UAE, USA, UK, Europe & Singapore)
- **Canonical Target:** {BASE_URL}/pride-world-city-charholi-nri-dubai-usa-uk-singapore-investment
- **Draft:** NRIs and OCIs in Dubai, Abu Dhabi, USA, UK, Europe, and Singapore can acquire MahaRERA-registered 2, 3 & 4 BHK homes in [Pride World City Charholi]({BASE_URL}/) via NRE/NRO/FCNR accounts and embassy-attested Power of Attorney (POA), backed by 4.8%–6.0% rental yields. Direct NRI Desk: +91 77440 09295.
"""
    with open(synd_path, "w", encoding="utf-8") as fp:
        fp.write(synd_content)

    # 3B. Ready-to-Paste Backlink & Directory Embeds HTML/Markdown Pack
    embeds_path = os.path.join(OUT_DIR, "backlink_embeds.html")
    embeds_html = f"""<!-- Pride World City Charholi — Verified Off-Page Anchor & Citation Snippets (123 Pages) -->
<section>
  <h2>Pride World City, Charholi Budruk, Pune (412105) — Official Resources</h2>
  <ul>
    <li><a href="{BASE_URL}/">Pride World City Charholi 400-Acre Integrated Township</a></li>
    <li><a href="{BASE_URL}/pride-world-city-valencia-charholi-pune">Pride World City Valencia (New Launch 2 &amp; 3 BHK from ₹92.49L*)</a></li>
    <li><a href="{BASE_URL}/pride-world-city-wellington-charholi-pune">Pride World City Wellington (7-Acre Lakefront 2 &amp; 3 BHK)</a></li>
    <li><a href="{BASE_URL}/pride-world-city-miami-charholi-pune">Pride World City Miami (Waterfront Art Deco 2, 3 &amp; 4.5 BHK)</a></li>
    <li><a href="{BASE_URL}/pride-world-city-montreal-charholi-pune">Pride World City Montreal (Smart Homes &amp; 4 BHK Duplexes)</a></li>
    <li><a href="{BASE_URL}/pride-world-city-boston-charholi-pune">Pride World City Boston Central (Smart 1 &amp; 2 BHK)</a></li>
    <li><a href="{BASE_URL}/pride-world-city-charholi-1-bhk-2-bhk-3-bhk-4-bhk-carpet-area-price">1, 2, 3 &amp; 4 BHK RERA Carpet Area &amp; Price List [2026]</a></li>
    <li><a href="{BASE_URL}/pride-world-city-charholi-nri-dubai-usa-uk-singapore-investment">Global NRI Investment Guide (Dubai, USA, UK, Europe &amp; Singapore)</a></li>
    <li><a href="{BASE_URL}/pride-world-city-viman-nagar-lohegaon-2-3-4-bhk-duplex">Viman Nagar &amp; Lohegaon 2, 3, 4 BHK &amp; Duplex Guide</a></li>
    <li><a href="{BASE_URL}/pride-world-city-charholi-contact-number-office-address-site-visit">Sales Office, Coordinates (18.6226969, 73.9159102) &amp; Helpline +91 77440 09295</a></li>
  </ul>
</section>
"""
    with open(embeds_path, "w", encoding="utf-8") as fp:
        fp.write(embeds_html)

    # 4. YouTube Vlog Scripts & VideoObject Metadata Pack
    vlog_path = os.path.join(OUT_DIR, "youtube_vlog_scripts.md")
    vlog_content = f"""# Pride World City — YouTube Vlog & Shorts Production Pack (2026)

> Upload to YouTube & embed URLs into `pride-world-city-sample-flat-virtual-tour.html` and `articles.html` to unlock Google Video Carousel Rich Results.

1. **Vlog 1: 400-Acre Pride World City Charholi Drone & Masterplan Tour [2026]**
   - **Description CTA:** Full 2026 Masterplan, Floor Plans & Live Pricing: {BASE_URL}/pride-world-city-master-plan-floor-plans
   - **Chapters:** 00:00 Main Gate | 00:45 7-Acre Natural Lake | 01:30 GIIS International School | 02:15 Club Royale (50,000 sq.ft) | 03:10 Pride Valencia & Miami Towers

2. **Vlog 2: Pride Valencia New Launch 2 & 3 BHK Sample Flat Walkthrough (₹92.49L*)**
   - **Description CTA:** Request Valencia Cost Sheet & East-West Plans: {BASE_URL}/valencia (MahaRERA: P52100052309)

3. **Vlog 3: Pride Montreal 4 BHK Double-Height Duplex Sky Villa Tour (₹1.65 Cr*)**
   - **Description CTA:** Explore Montreal Smart Homes & 4 BHK Duplexes: {BASE_URL}/montreal

4. **Vlog 4: Charholi vs Kharadi vs Baner vs Hinjawadi — 2026 Pune ROI Comparison**
   - **Description CTA:** Read Full 2026 Micro-Market Benchmark: {BASE_URL}/charholi-vs-kharadi-vs-baner-vs-hinjawadi-pune-real-estate

5. **Vlog 5: 10-Min Drive Test — Pride World City to Pune Airport, Viman Nagar & Kharadi**
   - **Description CTA:** Interactive Connectivity & Google Maps Guide: {BASE_URL}/pride-world-city-connectivity-guide
"""
    with open(vlog_path, "w", encoding="utf-8") as fp:
        fp.write(vlog_content)

    # 5. AI Off-Page Optimization Plan JSON
    plan = {
        "generatedAt": now_iso,
        "canonicalDomain": BASE_URL,
        "rssFeed": f"{BASE_URL}/feed.xml",
        "kmlGeoMap": f"{BASE_URL}/pride-world-city-locations.kml",
        "keywordPlannerSeedCsv": "google-keyword-planner-audit.csv",
        "weeklyPlaybook": [
            {"weeks": "1-2", "focus": "GBP Verification, NAP Sync across Top 10 Citations (Justdial, Sulekha, Bing, Apple), and GSC URL Inspection"},
            {"weeks": "3-4", "focus": "Publish 4 YouTube Vlogs + Embed VideoObject URLs on /articles and /pride-world-city-sample-flat-virtual-tour"},
            {"weeks": "5-8", "focus": "Syndicate 5 Canonical Deep-Dives on Medium, LinkedIn Pulse & Substack + 10 Quora/Reddit Value Answers"},
            {"weeks": "9-12", "focus": "Local Pune PR & NRI Finance Guest Mentions targeting /nri-real-estate-investment-pune and /valencia"},
        ],
    }
    plan_path = os.path.join(OUT_DIR, "ai_outreach_plan.json")
    with open(plan_path, "w", encoding="utf-8") as fp:
        json.dump(plan, fp, indent=2)

    # 6. 30-Day Google Content Marketing & Money-Page Distribution Blueprint
    calendar = {
        "generatedAt": now_iso,
        "canonicalDomain": BASE_URL,
        "totalPages": 163,
        "moneyPageFunnels": [
            {"intent": "2 BHK Charholi Price & Booking", "url": f"{BASE_URL}/pride-world-city-charholi-2-bhk-price-floor-plan-booking-2026", "cta": "2026 Cost Sheet & VIP Visit"},
            {"intent": "3 BHK Luxury Carpet & Plans", "url": f"{BASE_URL}/pride-world-city-charholi-3-bhk-luxury-flats-price-carpet-2026", "cta": "3 BHK Show Flat Tour"},
            {"intent": "Flagship Valencia Launch", "url": f"{BASE_URL}/valencia", "cta": "East-West Vastu Floor Plan PDF"},
            {"intent": "Sample Flat & CLP Payment Plan", "url": f"{BASE_URL}/pride-world-city-charholi-sample-flat-booking-offers-payment-plan-2026", "cta": "CLP Payment Schedule"},
            {"intent": "Ready OC 0% GST Inventory", "url": f"{BASE_URL}/pride-world-city-charholi-ready-to-move-oc-received-flats", "cta": "Zero-GST Unit Availability"},
            {"intent": "NRI FEMA & POA Guide", "url": f"{BASE_URL}/nri-pune-property-buying-checklist-fema-poa-nre-nro-2026", "cta": "NRI Video Walkthrough"},
        ],
        "weeklyDistributionCadence": {
            "monday": "Publish GBP Offer/Update post + link to a Money Page or 2/3 BHK Cost Sheet",
            "tuesday": "Syndicate 1 long-form Blog/Comparison article (Medium/LinkedIn) with canonical link",
            "wednesday": "Upload 1 YouTube Walkthrough/Short + embed VideoObject schema",
            "thursday": "Answer 2–3 Pune homebuyer questions (Quora/Reddit/Google Q&A) with verified MahaRERA data",
            "friday": "Submit 3–5 local Pune/property citations from directory_citations.csv",
            "weekend": "Run Google Search Ads on priority Charholi/Valencia keywords & monitor GSC Search Appearance",
        },
    }
    cal_path = os.path.join(OUT_DIR, "google_content_marketing_calendar_2026.json")
    with open(cal_path, "w", encoding="utf-8") as fp:
        json.dump(calendar, fp, indent=2, ensure_ascii=False)

    print(f"Generated off-page & content-marketing assets in {OUT_DIR}/:")
    for f in sorted(os.listdir(OUT_DIR)):
        print(f"  - {OUT_DIR}/{f} ({os.path.getsize(os.path.join(OUT_DIR, f))} bytes)")
    return 0


def ping():
    ctx = ssl._create_unverified_context()
    # 1. IndexNow batch
    sm_root = ET.fromstring(open("sitemap.xml", encoding="utf-8").read())
    urls = [
        el.text
        for el in sm_root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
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
    with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
        print(f"IndexNow ping ({len(urls)} URLs) -> HTTP {r.status}")

    # 2. WebSub / PubSubHubbub RSS Hub ping for feed.xml
    hub_data = urllib.parse.urlencode({
        "hub.mode": "publish",
        "hub.url": f"{BASE_URL}/feed.xml",
    }).encode("utf-8")
    hub_req = urllib.request.Request(
        "https://pubsubhubbub.appspot.com/",
        data=hub_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with urllib.request.urlopen(hub_req, context=ctx, timeout=20) as r:
        print(f"WebSub RSS Hub ping (feed.xml) -> HTTP {r.status}")
    return 0


def syndicate():
    generate()
    ping()
    ctx = ssl._create_unverified_context()

    # 3. Ping Cloudflare Edge /api/indexing dispatcher
    try:
        cf_headers = {"Content-Type": "application/json", "Origin": BASE_URL}
        idx_secret = os.environ.get("INDEXING_SECRET", "").strip()
        if idx_secret:
            cf_headers["Authorization"] = f"Bearer {idx_secret}"
        cf_req = urllib.request.Request(
            f"{BASE_URL}/api/indexing",
            data=b"{}",
            headers=cf_headers,
            method="POST",
        )
        with urllib.request.urlopen(cf_req, context=ctx, timeout=15) as r:
            print(f"Cloudflare /api/indexing -> HTTP {r.status}: {r.read().decode()[:160]}")
    except Exception as e:
        print(f"Cloudflare /api/indexing skipped: {e}")

    # 4. Ping-O-Matic XML-RPC RSS Syndication Ping
    xmlrpc = (
        '<?xml version="1.0"?>'
        "<methodCall><methodName>weblogUpdates.extendedPing</methodName><params>"
        "<param><value>Pride World City Charholi Pune</value></param>"
        f"<param><value>{BASE_URL}/</value></param>"
        f"<param><value>{BASE_URL}/feed.xml</value></param>"
        "</params></methodCall>"
    ).encode("utf-8")
    try:
        p_req = urllib.request.Request(
            "https://rpc.pingomatic.com/",
            data=xmlrpc,
            headers={"Content-Type": "text/xml"},
            method="POST",
        )
        with urllib.request.urlopen(p_req, context=ctx, timeout=15) as r:
            print(f"Ping-O-Matic XML-RPC -> HTTP {r.status}")
    except Exception as e:
        print(f"Ping-O-Matic skipped: {e}")
    return 0


def audit():
    ctx = ssl._create_unverified_context()
    endpoints = [
        f"{BASE_URL}/",
        f"{BASE_URL}/articles",
        f"{BASE_URL}/pride-world-city-sample-flat-virtual-tour",
        f"{BASE_URL}/feed.xml",
        f"{BASE_URL}/feed.json",
        f"{BASE_URL}/sitemap_index.xml",
        f"{BASE_URL}/sitemap.xml",
        f"{BASE_URL}/image-sitemap.xml",
        f"{BASE_URL}/news-sitemap.xml",
        f"{BASE_URL}/video-sitemap.xml",
        f"{BASE_URL}/google-shopping-feed.xml",
        f"{BASE_URL}/pride-world-city-locations.kml",
        f"{BASE_URL}/ai-facts.json",
        f"{BASE_URL}/api/facts",
        f"{BASE_URL}/api/indexing",
        f"{BASE_URL}/api/health",
        f"{BASE_URL}/llms.txt",
        f"{BASE_URL}/llms-full.txt",
        f"{BASE_URL}/ai.txt",
        f"{BASE_URL}/openapi.json",
        f"{BASE_URL}/.well-known/ai-plugin.json",
    ]
    for ep in endpoints:
        req = urllib.request.Request(ep, headers={"User-Agent": "Googlebot/2.1"})
        with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
            print(f"{ep} -> HTTP {r.status} ({len(r.read())} bytes)")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "generate"
    if cmd == "generate":
        sys.exit(generate())
    elif cmd == "ping":
        sys.exit(ping())
    elif cmd == "audit":
        sys.exit(audit())
    elif cmd == "syndicate":
        sys.exit(syndicate())
    else:
        print("Usage: python3 scripts/offpage_ai_engine.py [generate|ping|audit|syndicate]")
        sys.exit(2)
