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
    "latitude": "18.6219",
    "longitude": "73.9553",
    "category": "Real Estate Agency / Integrated Township Advisory",
    "short_desc": "400-acre integrated mega township in Charholi Budruk, Pune. 1 to 4.5 BHK homes & duplexes from ₹85 Lacs*. 10 mins to Pune Airport.",
    "long_desc": (
        "Pride World City (Charholi Budruk, Pune 412105) is a 400-acre master-planned integrated township by Pride Group, "
        "featuring 11 residential clusters (Valencia, Miami, Wellington, Montreal, Boston Central, Kingsbury, Brooklyn, Manhattan, "
        "Atlantic, Notting Hill, Long Island, SoHo), Global Indian International School (GIIS), Pride Tech Park, 7-acre central lake, "
        "and 50,000 sq.ft Club Royale. Residences start from ₹85 Lacs* onwards. MahaRERA registered."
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
- **Draft:** With Viman Nagar, Kalyani Nagar, and Koregaon Park averaging ₹12,500–₹19,500/sq.ft, [Pride World City]({BASE_URL}/) provides a 14–22 minute commute to East Pune's prime dining and commercial hubs at 35% lower capital cost. View [2 BHK Flats in Charholi]({BASE_URL}/2-bhk-flats-in-charholi-pune) and [3 BHK Luxury Flats]({BASE_URL}/3-bhk-flats-in-charholi-pune).
"""
    with open(synd_path, "w", encoding="utf-8") as fp:
        fp.write(synd_content)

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

    print(f"Generated 5 off-page assets in {OUT_DIR}/:")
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
        f"{BASE_URL}/google-shopping-feed.xml",
        f"{BASE_URL}/pride-world-city-locations.kml",
        f"{BASE_URL}/ai-facts.json",
        f"{BASE_URL}/api/facts",
        f"{BASE_URL}/api/indexing",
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
    else:
        print("Usage: python3 scripts/offpage_ai_engine.py [generate|ping|audit]")
        sys.exit(2)
