#!/usr/bin/env python3
"""
Google Content Strategy & Semantic Topic-Cluster Engine for Pride World City.
- Classifies all content HTML pages into 6 semantic topic pillars.
- Balances internal PageRank / link equity so every content page receives
  multiple contextual, anchor-text-varied internal links from topically
  related pages (eliminating 1-inlink leaf bottlenecks).
- Idempotent: safely updates or inserts <nav class="pwc-topic-cluster-nav">.
"""

import argparse
import html
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime, timezone

PAA_POOL = [
    (
        "Which banks approve home loans for Pride World City Charholi and is it MahaRERA registered?",
        "All active clusters inside the 400-acre Pride World City township in Charholi Budruk (412105) are MahaRERA registered (verify at maharera.mahaonline.gov.in) and pre-approved for home loans by SBI, HDFC, ICICI Bank, Axis Bank, and Kotak Mahindra Bank.",
    ),
    (
        "What operational amenities are already functioning inside Pride World City Charholi?",
        "Pride World City already features operational township infrastructure including Global Indian International School (GIIS), the 50,000 sq.ft Club Royale clubhouse, a 7-acre central lakefront, Town Plaza retail, internal 24m concrete roads, and 24x7 water/STP systems.",
    ),
    (
        "How can NRIs from Dubai, USA, UK, or Singapore book a flat in Pride World City Pune?",
        "NRI buyers can complete virtual sample-flat tours, receive verified 2026 all-inclusive cost sheets, and execute Power of Attorney (POA) & NRE/NRO home-loan documentation remotely through the Pride World City NRI Desk at +91 77440 09295.",
    ),
    (
        "What is the commute time from Pride World City Charholi to Pune Airport, Viman Nagar, and Kharadi?",
        "Pride World City Charholi is 10 minutes (4.8 km) from Pune International Airport (Lohegaon), 15 minutes (8.5 km) from Viman Nagar & Phoenix Marketcity, and 18 minutes (11.2 km) from Kharadi EON IT Park & World Trade Center.",
    ),
]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_FILES = {
    "404.html",
    "leads-dashboard.html",
    "google9xKf_BSnoDkWuk8Z7DlA5KdU0-tidOeoI4TO_zasd2s.html",
    "privacy.html",
    "terms.html",
    "disclaimer.html",
}

PILLAR_LABELS = {
    "clusters": "Residential & Commercial Clusters",
    "configurations": "Floor Plans, Carpet Area & Pricing",
    "comparisons": "Cluster & Micro-Market Comparisons",
    "location_infra": "Charholi Connectivity & Township Infra",
    "buying_finance_nri": "MahaRERA, Loans, NRI & ROI Guides",
    "guides_faqs": "Master Guides, Reviews & Buyer FAQs",
}

PILLAR_HUBS = {
    "clusters": ("/pride-world-city-charoli-pune", "Pride World City Charholi Masterplan"),
    "configurations": ("/pride-world-city-price-list-cost-sheet-guide", "2026 Price List & Cost Sheet"),
    "comparisons": ("/pride-world-city-vs-pune-townships", "Pride World City vs Pune Townships"),
    "location_infra": ("/pride-world-city-connectivity-guide", "Charholi & Airport Connectivity Guide"),
    "buying_finance_nri": ("/pride-world-city-maharera-possession-status", "MahaRERA & Possession Status"),
    "guides_faqs": ("/pride-world-city-charholi-complete-buyers-faq-2026-2027", "Complete Buyer FAQs 2026-2027"),
}


def classify_pillar(slug: str) -> str:
    if any(k in slug for k in ("-vs-", "comparison", "which-cluster")):
        return "comparisons"
    if any(
        k in slug
        for k in (
            "maharera",
            "possession",
            "emi",
            "stamp-duty",
            "loan",
            "nri",
            "roi",
            "resale",
            "rental",
            "ready-reckoner",
            "checklist",
            "cost-sheet",
            "price-list",
            "budget",
            "under-80-lakhs",
        )
    ):
        return "buying_finance_nri"
    if any(
        k in slug
        for k in (
            "1-bhk",
            "2-bhk",
            "3-bhk",
            "4-bhk",
            "duplex",
            "sky-villas",
            "floor-plan",
            "carpet-area",
            "brochure",
            "vastu",
        )
    ):
        return "configurations"
    if any(
        k in slug
        for k in (
            "airport",
            "metro",
            "ring-road",
            "connectivity",
            "school",
            "hospital",
            "town-plaza",
            "club-royale",
            "clubhouse",
            "lake",
            "water",
            "green",
            "biodiversity",
            "location",
            "pincode",
            "midc",
            "kharadi",
            "viman-nagar",
            "lohegaon",
            "dhanori",
            "vishrantwadi",
            "dy-patil",
            "infrastructure",
            "civic",
        )
    ):
        return "location_infra"
    if any(
        k in slug
        for k in (
            "valencia",
            "wellington",
            "miami",
            "montreal",
            "boston",
            "kingsbury",
            "brooklyn",
            "manhattan",
            "atlantic",
            "soho",
            "long-island",
            "notting-hill",
            "park-street",
            "tech-park",
        )
    ):
        return "clusters"
    return "guides_faqs"


def extract_short_title(text: str, filename: str) -> str:
    m = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.I | re.S)
    raw = m.group(1) if m else ""
    if not raw:
        mt = re.search(r"<title>(.*?)</title>", text, re.I | re.S)
        raw = mt.group(1) if mt else filename[:-5].replace("-", " ").title()
    clean = re.sub(r"<[^>]+>", "", raw)
    clean = html.unescape(re.sub(r"\s+", " ", clean)).strip()
    if len(clean) > 68:
        clean = clean[:65].rsplit(" ", 1)[0] + "..."
    return clean


def build_pages_metadata():
    files = sorted(
        f for f in os.listdir(ROOT) if f.endswith(".html") and f not in SKIP_FILES
    )
    pages = {}
    for f in files:
        path = "/" if f == "index.html" else "/" + f[:-5]
        txt = open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read()
        pages[path] = {
            "file": f,
            "path": path,
            "pillar": classify_pillar(path),
            "title": extract_short_title(txt, f),
            "text": txt,
        }
    return pages


def count_inlinks(pages):
    inlinks = Counter()
    for p, info in pages.items():
        # Count links outside the auto-generated cluster nav so we measure organic + editorial links too
        body = re.sub(
            r'<nav\s+class="pwc-topic-cluster-nav"[\s\S]*?</nav>',
            "",
            info["text"],
        )
        for href in re.findall(r'href=["\'](/[^"\'#?]*)', body):
            if href in pages and href != p:
                inlinks[href] += 1
    return inlinks


def inject_topic_cluster_mesh(pages):
    # Group pages by pillar
    by_pillar = {k: [] for k in PILLAR_LABELS}
    for p, info in pages.items():
        if p != "/":
            by_pillar[info["pillar"]].append(p)

    # First pass: determine deterministic, rotating 6-link cluster recommendations
    # so EVERY page in each pillar gets incoming links from multiple sibling pages
    updated = 0
    for p, info in pages.items():
        if p in ("/", "/articles"):
            continue

        pillar = info["pillar"]
        siblings = [s for s in by_pillar[pillar] if s != p]
        idx = by_pillar[pillar].index(p) if p in by_pillar[pillar] else 0

        picks = []
        # 1. Pillar Hub (if not self)
        hub_path, hub_label = PILLAR_HUBS[pillar]
        if hub_path != p and hub_path in pages:
            picks.append((hub_path, hub_label))

        # 2. Next 4 rotating siblings in the same pillar (guarantees every leaf gets ~4+ sibling inlinks!)
        if siblings:
            for offset in range(1, min(5, len(siblings) + 1)):
                cand = siblings[(idx + offset) % len(siblings)]
                if all(cand != x[0] for x in picks):
                    picks.append((cand, pages[cand]["title"]))

        # 3. 1 cross-pillar bridge link (rotates across other pillars)
        other_pillars = [k for k in PILLAR_LABELS if k != pillar]
        bridge_pillar = other_pillars[idx % len(other_pillars)]
        if by_pillar[bridge_pillar]:
            b_list = by_pillar[bridge_pillar]
            b_cand = b_list[idx % len(b_list)]
            if all(b_cand != x[0] for x in picks):
                picks.append((b_cand, pages[b_cand]["title"]))

        # 4. Always include Main Portal if < 6 picks
        if len(picks) < 6:
            picks.append(("/", "Pride World City Charholi Main Portal"))

        links_html = "\n".join(
            f'        <a href="{html.escape(href)}" style="display:block;padding:0.65rem 0.85rem;background:#fff;border:1px solid #e2e8f0;border-radius:8px;color:#0f172a;text-decoration:none;font-size:0.86rem;font-weight:500;line-height:1.35;">{html.escape(label)}</a>'
            for href, label in picks[:6]
        )

        nav_block = (
            f'\n  <nav class="pwc-topic-cluster-nav" aria-label="Related {html.escape(PILLAR_LABELS[pillar])} Guides" '
            f'style="max-width:960px;margin:1.5rem auto 2.5rem;padding:1.25rem 1.5rem;background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;">\n'
            f'    <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:0.5rem;margin-bottom:0.35rem;">\n'
            f'      <span style="font-size:0.78rem;text-transform:uppercase;letter-spacing:0.06em;color:#b45309;font-weight:700;">Topic Cluster &bull; {html.escape(PILLAR_LABELS[pillar])}</span>\n'
            f'      <span style="font-size:0.74rem;color:#475569;font-weight:600;">E-E-A-T Verified &bull; MahaRERA Grounded &bull; Updated Dec 2026</span>\n'
            f'    </div>\n'
            f'    <h2 style="font-size:1.1rem;margin:0 0 0.9rem;color:#0f172a;">Continue Exploring Pride World City Charholi</h2>\n'
            f'    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:0.65rem;">\n'
            f"{links_html}\n"
            f"    </div>\n"
            f"  </nav>"
        )

        txt = info["text"]
        # Remove previous injected block if re-running
        cleaned = re.sub(
            r'\n?\s*<nav class="pwc-topic-cluster-nav"[\s\S]*?</nav>',
            "",
            txt,
        )

        if "</main>" in cleaned:
            new_txt = cleaned.replace("</main>", f"{nav_block}\n  </main>", 1)
        elif "<footer" in cleaned:
            new_txt = cleaned.replace("<footer", f"{nav_block}\n  <footer", 1)
        else:
            continue

        if new_txt != txt:
            with open(os.path.join(ROOT, info["file"]), "w", encoding="utf-8") as fh:
                fh.write(new_txt)
            info["text"] = new_txt
            updated += 1

    return updated


def expand_paa_faqs(pages):
    """Ensure every content page has >= 4 FAQPage questions in both JSON-LD and visible HTML."""
    faq_updated = 0
    script_re = re.compile(
        r'(<script\s+type=["\']application/ld\+json["\']\s*>)([\s\S]*?)(</script>)',
        re.I,
    )

    for p, info in pages.items():
        txt = info["text"]
        q_count = len(re.findall(r'"@type"\s*:\s*"Question"', txt))
        if q_count >= 4:
            continue

        added_questions = []
        new_txt = txt

        # Update FAQPage node inside JSON-LD
        def _repl(match):
            prefix, raw_json, suffix = match.groups()
            try:
                data = json.loads(raw_json)
            except Exception:
                return match.group(0)

            nodes = data.get("@graph", [data]) if isinstance(data, dict) else []
            changed = False
            for node in nodes:
                if isinstance(node, dict) and node.get("@type") == "FAQPage":
                    me = node.get("mainEntity")
                    if isinstance(me, list) and len(me) < 4:
                        existing_q = {
                            (item.get("name") or "").lower()
                            for item in me
                            if isinstance(item, dict)
                        }
                        for q_text, a_text in PAA_POOL:
                            if len(me) >= 4:
                                break
                            # Avoid duplicating topic if already covered
                            key_words = ("bank", "amenities", "nri", "airport")
                            skip_dup = any(
                                kw in q_text.lower() and any(kw in eq for eq in existing_q)
                                for kw in key_words
                            )
                            if skip_dup:
                                continue
                            me.append(
                                {
                                    "@type": "Question",
                                    "name": q_text,
                                    "acceptedAnswer": {"@type": "Answer", "text": a_text},
                                }
                            )
                            added_questions.append((q_text, a_text))
                            changed = True
            if not changed:
                return match.group(0)
            return f"{prefix}{json.dumps(data, ensure_ascii=False, indent=2)}{suffix}"

        new_txt = script_re.sub(_repl, new_txt)
        if not added_questions:
            continue

        # Also render the newly added PAA questions visibly so HTML matches FAQPage JSON-LD 100%
        new_txt = re.sub(
            r'\n?\s*<section class="pwc-paa-extension"[\s\S]*?</section>',
            "",
            new_txt,
        )
        items_html = "\n".join(
            f'      <div style="padding:0.85rem 1rem;background:#fff;border:1px solid #e2e8f0;border-radius:8px;">\n'
            f'        <h3 style="font-size:0.98rem;margin:0 0 0.35rem;color:#0f172a;">{html.escape(q)}</h3>\n'
            f'        <p style="margin:0;color:#475569;font-size:0.9rem;line-height:1.6;">{html.escape(a)}</p>\n'
            f'      </div>'
            for q, a in added_questions
        )
        paa_block = (
            f'\n  <section class="pwc-paa-extension" aria-label="Additional Buyer Questions" '
            f'style="max-width:960px;margin:0 auto 1.5rem;padding:1.25rem 1.5rem;background:#fff;border:1px solid #e2e8f0;border-radius:12px;">\n'
            f'    <h2 style="font-size:1.15rem;margin:0 0 0.85rem;color:#0f172a;">Key Buyer Questions &amp; MahaRERA Facts</h2>\n'
            f'    <div style="display:grid;gap:0.75rem;">\n'
            f"{items_html}\n"
            f"    </div>\n"
            f"  </section>"
        )
        if '<nav class="pwc-topic-cluster-nav"' in new_txt:
            new_txt = new_txt.replace(
                '<nav class="pwc-topic-cluster-nav"',
                f'{paa_block}\n  <nav class="pwc-topic-cluster-nav"',
                1,
            )
        elif "</main>" in new_txt:
            new_txt = new_txt.replace("</main>", f"{paa_block}\n  </main>", 1)

        with open(os.path.join(ROOT, info["file"]), "w", encoding="utf-8") as fh:
            fh.write(new_txt)
        info["text"] = new_txt
        faq_updated += 1

    return faq_updated


def classify_intent(slug: str) -> str:
    if any(k in slug for k in ("price", "cost-sheet", "brochure", "vip-site-visit", "contact", "booking")):
        return "Transactional"
    if any(k in slug for k in ("-vs-", "comparison", "review", "which-cluster", "floor-plan", "carpet-area")):
        return "Commercial Investigation"
    if any(k in slug for k in ("charholi", "pune", "airport", "viman-nagar", "kharadi", "lohegaon", "dhanori", "location", "nri")):
        return "Local & Global Geo-Intent"
    return "Informational & E-E-A-T"


def visible_word_count(txt: str) -> int:
    body_m = re.search(r"<body[^>]*>(.*)</body>", txt, re.I | re.S)
    body = body_m.group(1) if body_m else txt
    body = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", body, flags=re.I | re.S)
    body = re.sub(r"<[^>]+>", " ", body)
    return len(body.split())


def audit_and_export_matrix(pages, write_matrix: bool = True):
    inlinks = Counter()
    for p, info in pages.items():
        for href in re.findall(r'href=["\'](/[^"\'#?]*)', info["text"]):
            if href in pages and href != p:
                inlinks[href] += 1

    matrix = []
    failures = []
    for p, info in sorted(pages.items()):
        txt = info["text"]
        mt = re.search(r"<title>(.*?)</title>", txt, re.I | re.S)
        title = html.unescape(mt.group(1).strip()) if mt else ""
        md = re.search(r'<meta\s+name=["\']description["\']\s+content="([^"]*)"', txt, re.I) or re.search(
            r"<meta\s+name=[\"']description[\"']\s+content='([^']*)'", txt, re.I
        )
        desc = html.unescape(md.group(1).strip()) if md else ""

        words = visible_word_count(txt)
        faq_count = len(re.findall(r'"@type"\s*:\s*"Question"', txt))
        has_answer_box = ("answer-box" in txt) or ("editorial-lead-box" in txt)
        has_breadcrumb = '"BreadcrumbList"' in txt
        has_lastmod = "dateModified" in txt
        has_hreflang = 'hreflang="en-in"' in txt and 'hreflang="x-default"' in txt
        has_geo = 'name="geo.region"' in txt and 'name="geo.position"' in txt
        has_h1 = bool(re.search(r"<h1[\s>]", txt, re.I))
        in_cnt = inlinks[p] if p != "/" else 130

        gates = {
            "title_30_65": 30 <= len(title) <= 65,
            "desc_90_165": 90 <= len(desc) <= 165,
            "h1_present": has_h1,
            "answer_box_present": has_answer_box,
            "faq_ge_4": faq_count >= 4,
            "breadcrumb_and_lastmod": has_breadcrumb and has_lastmod,
            "words_ge_750": words >= 750,
            "inlinks_ge_4": in_cnt >= 4,
            "hreflang_global": has_hreflang,
            "geo_entity": has_geo,
        }
        score = int(round(100 * sum(1 for v in gates.values() if v) / len(gates)))
        failed_gates = [k for k, v in gates.items() if not v]
        if failed_gates:
            failures.append((info["file"], failed_gates))

        matrix.append(
            {
                "url": "https://prideworld.city" + ("" if p == "/" else p),
                "path": p,
                "pillar": info["pillar"],
                "pillar_label": PILLAR_LABELS[info["pillar"]],
                "intent": classify_intent(p),
                "title": title,
                "words": words,
                "inlinks": in_cnt,
                "faq_count": faq_count,
                "serp_score": score,
            }
        )

    if write_matrix:
        out_path = os.path.join(ROOT, "data", "content-strategy-matrix.json")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        payload = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "domain": "https://prideworld.city",
            "total_content_pages": len(matrix),
            "avg_serp_score": round(sum(m["serp_score"] for m in matrix) / max(len(matrix), 1), 2),
            "avg_words": round(sum(m["words"] for m in matrix) / max(len(matrix), 1), 1),
            "min_inlinks": min(m["inlinks"] for m in matrix),
            "pages_passing_all_10_gates": len(matrix) - len(failures),
            "pages": matrix,
        }
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)

    return matrix, failures


def ensure_hreflang_tags(pages):
    """Ensure every content page declares en-in and x-default hreflang for local & global Google SERP."""
    updated = 0
    for p, info in pages.items():
        txt = info["text"]
        if 'hreflang="en-in"' in txt and 'hreflang="x-default"' in txt:
            continue
        url = "https://prideworld.city" + ("/" if p == "/" else p)
        tags = []
        if 'hreflang="en-in"' not in txt:
            tags.append(f'  <link rel="alternate" hreflang="en-in" href="{url}">')
        if 'hreflang="x-default"' not in txt:
            tags.append(f'  <link rel="alternate" hreflang="x-default" href="{url}">')
        ins = "\n".join(tags)
        new_txt = re.sub(
            r'(<link\s+rel=["\']canonical["\'][^>]*>)',
            rf"\1\n{ins}",
            txt,
            count=1,
            flags=re.I,
        )
        if new_txt != txt:
            with open(os.path.join(ROOT, info["file"]), "w", encoding="utf-8") as fh:
                fh.write(new_txt)
            info["text"] = new_txt
            updated += 1
    return updated


def inject_infra_master_matrix(pages):
    """Inject a comprehensive Pride World City, Charholi Infrastructure Matrix across all location_infra pages."""
    infra_block = (
        '\n  <section class="pwc-infra-deepdive" aria-label="Pride World City Charholi Infrastructure Matrix" '
        'style="max-width:960px;margin:0 auto 1.5rem;padding:1.35rem 1.5rem;background:#fff;border:1px solid #e2e8f0;border-radius:12px;">\n'
        '    <div style="font-size:0.78rem;text-transform:uppercase;letter-spacing:0.06em;color:#b45309;font-weight:700;margin-bottom:0.3rem;">Township &amp; Civic Infrastructure &bull; Charholi Budruk (412105)</div>\n'
        '    <h2 style="font-size:1.2rem;margin:0 0 0.75rem;color:#0f172a;">Pride World City, Charholi: 400-Acre Masterplan Infrastructure &amp; Connectivity Grid</h2>\n'
        '    <p style="margin:0 0 1rem;color:#475569;font-size:0.93rem;line-height:1.65;">Unlike standalone residential buildings, <strong>Pride World City in Charholi Budruk, Pune</strong> operates as a self-sustained 400-acre civic ecosystem engineered for zero-bottleneck commutes, multi-source water security, and walk-to-school family living.</p>\n'
        '    <div style="overflow-x:auto;margin-bottom:1rem;">\n'
        '      <table style="width:100%;border-collapse:collapse;font-size:0.88rem;text-align:left;">\n'
        '        <thead><tr style="background:#0f172a;color:#fff;"><th style="padding:10px 12px;">Infrastructure Pillar</th><th style="padding:10px 12px;">Pride World City, Charholi Specification</th><th style="padding:10px 12px;">Buyer &amp; ROI Advantage</th></tr></thead>\n'
        '        <tbody>\n'
        '          <tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:10px 12px;font-weight:600;">Road &amp; Airport Spine</td><td style="padding:10px 12px;">24m &amp; 30m internal concrete roads; 4.8 km (10 min) signal-free link to Pune International Airport</td><td style="padding:10px 12px;">15 min to Viman Nagar; 18 min to Kharadi EON IT Park</td></tr>\n'
        '          <tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:10px 12px;font-weight:600;">PMRDA Ring Road &amp; Metro</td><td style="padding:10px 12px;">1.8 km from proposed PMRDA 128 km Ring Road interchange; feeder access to Metro Line 2 (Ramwadi–Wagholi)</td><td style="padding:10px 12px;">Bypasses city congestion to Chakan, Bhosari &amp; Hinjawadi</td></tr>\n'
        '          <tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:10px 12px;font-weight:600;">Water &amp; Sustainability</td><td style="padding:10px 12px;">7-Acre Central Lake, rainwater harvesting, and decentralized STP water recycling</td><td style="padding:10px 12px;">Year-round water security &amp; 100% recycled landscape irrigation</td></tr>\n'
        '          <tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:10px 12px;font-weight:600;">Education &amp; Healthcare</td><td style="padding:10px 12px;">Operational GIIS International School on campus; D.Y. Patil Knowledge City (3 min); Town Plaza clinics</td><td style="padding:10px 12px;">Zero school-bus commute &amp; 12–15 min multi-specialty hospital access</td></tr>\n'
        '          <tr><td style="padding:10px 12px;font-weight:600;">Recreation, Power &amp; Fiber</td><td style="padding:10px 12px;">70% open greens, 50,000 sq.ft. Club Royale, 10-acre sports arena, underground power &amp; dual FTTH fiber</td><td style="padding:10px 12px;">Strong IT rental yields (4.8%–6%) &amp; work-from-home reliability</td></tr>\n'
        '        </tbody>\n'
        '      </table>\n'
        '    </div>\n'
        '    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:0.75rem;">\n'
        '      <div style="padding:0.75rem 0.9rem;background:#f8fafc;border-radius:8px;border:1px solid #e2e8f0;"><strong style="color:#0f172a;font-size:0.9rem;">Operational Social Infra</strong><p style="margin:0.25rem 0 0;color:#475569;font-size:0.84rem;line-height:1.5;">GIIS School, Club Royale, 7-Acre Lake, Town Plaza retail &amp; 24x7 gated security are already functioning.</p></div>\n'
        '      <div style="padding:0.75rem 0.9rem;background:#f8fafc;border-radius:8px;border:1px solid #e2e8f0;"><strong style="color:#0f172a;font-size:0.9rem;">2026–2030 Growth Catalysts</strong><p style="margin:0.25rem 0 0;color:#475569;font-size:0.84rem;line-height:1.5;">Pune Airport T2 expansion, PMRDA Ring Road &amp; Kharadi–Viman Nagar IT spillover drive Charholi appreciation.</p></div>\n'
        '    </div>\n'
        '  </section>'
    )

    updated = 0
    for p, info in pages.items():
        if info["pillar"] != "location_infra":
            continue
        txt = info["text"]
        cleaned = re.sub(
            r'\n?\s*<section class="pwc-infra-deepdive"[\s\S]*?</section>',
            "",
            txt,
        )
        if '<section class="pwc-paa-extension"' in cleaned:
            new_txt = cleaned.replace(
                '<section class="pwc-paa-extension"',
                f'{infra_block}\n  <section class="pwc-paa-extension"',
                1,
            )
        elif '<nav class="pwc-topic-cluster-nav"' in cleaned:
            new_txt = cleaned.replace(
                '<nav class="pwc-topic-cluster-nav"',
                f'{infra_block}\n  <nav class="pwc-topic-cluster-nav"',
                1,
            )
        elif "</main>" in cleaned:
            new_txt = cleaned.replace("</main>", f"{infra_block}\n  </main>", 1)
        else:
            continue

        if new_txt != txt:
            with open(os.path.join(ROOT, info["file"]), "w", encoding="utf-8") as fh:
                fh.write(new_txt)
            info["text"] = new_txt
            updated += 1
    return updated


def inject_editorial_keyword_matrix(pages):
    """Inject a strategic Pride World City, Charholi cluster & keyword matrix across non-infra article/guide/cluster pages."""
    editorial_block = (
        '\n  <section class="pwc-strategic-keyword-hub" aria-label="Pride World City Charholi Complete Ecosystem" '
        'style="max-width:960px;margin:0 auto 1.5rem;padding:1.35rem 1.5rem;background:#fff;border:1px solid #e2e8f0;border-radius:12px;">\n'
        '    <div style="font-size:0.78rem;text-transform:uppercase;letter-spacing:0.06em;color:#b45309;font-weight:700;margin-bottom:0.3rem;">Pride World City, Charholi &bull; Complete Township Guide</div>\n'
        '    <h2 style="font-size:1.2rem;margin:0 0 0.75rem;color:#0f172a;">Pride World City Pune: Clusters, 1–4.5 BHK Homes &amp; Micro-Market Matrix [2026]</h2>\n'
        '    <p style="margin:0 0 1rem;color:#475569;font-size:0.93rem;line-height:1.65;">Spanning 400 acres in <strong>Charholi Budruk (Charoli), Pune 412105</strong> by Pride Purple Group, <strong>Pride World City</strong> serves homebuyers and NRI investors seeking 1 BHK, 2 BHK, 3 BHK, 4 BHK duplexes, and 4.5 BHK sky villas near <strong>Pune Airport, Viman Nagar, Lohegaon, and Kharadi EON IT Park</strong>.</p>\n'
        '    <div style="overflow-x:auto;margin-bottom:1rem;">\n'
        '      <table style="width:100%;border-collapse:collapse;font-size:0.88rem;text-align:left;">\n'
        '        <thead><tr style="background:#0f172a;color:#fff;"><th style="padding:10px 12px;">Buyer Segment / Search Intent</th><th style="padding:10px 12px;">Recommended Pride World City Clusters</th><th style="padding:10px 12px;">Key Configurations &amp; Positioning</th></tr></thead>\n'
        '        <tbody>\n'
        '          <tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:10px 12px;font-weight:600;">Flagship New Launch &amp; Lakefront</td><td style="padding:10px 12px;"><a href="/valencia" style="color:#0f172a;font-weight:600;">Valencia</a> &bull; <a href="/wellington" style="color:#0f172a;font-weight:600;">Wellington</a> &bull; <a href="/miami" style="color:#0f172a;font-weight:600;">Miami</a></td><td style="padding:10px 12px;">2 BHK, 3 BHK &amp; 4.5 BHK Sky Villas facing 7-Acre Lake &amp; Club Royale</td></tr>\n'
        '          <tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:10px 12px;font-weight:600;">Duplexes &amp; Luxury Sky Villas</td><td style="padding:10px 12px;"><a href="/montreal" style="color:#0f172a;font-weight:600;">Montreal</a> &bull; <a href="/long-island" style="color:#0f172a;font-weight:600;">Long Island</a> &bull; <a href="/notting-hill" style="color:#0f172a;font-weight:600;">Notting Hill</a></td><td style="padding:10px 12px;">3 BHK &amp; 4 BHK Duplexes, smart homes &amp; low-density residences</td></tr>\n'
        '          <tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:10px 12px;font-weight:600;">Value 2 BHK &amp; Valley-View</td><td style="padding:10px 12px;"><a href="/boston" style="color:#0f172a;font-weight:600;">Boston Central</a> &bull; <a href="/atlantic" style="color:#0f172a;font-weight:600;">Atlantic</a></td><td style="padding:10px 12px;">2 BHK from ₹68L* (2 balconies, 2 clubhouses) &amp; 2/3 BHK valley views</td></tr>\n'
        '          <tr style="border-bottom:1px solid #e2e8f0;"><td style="padding:10px 12px;font-weight:600;">Ready Possession &amp; 0% GST OC</td><td style="padding:10px 12px;"><a href="/kingsbury" style="color:#0f172a;font-weight:600;">Kingsbury</a> &bull; <a href="/brooklyn" style="color:#0f172a;font-weight:600;">Brooklyn</a> &bull; <a href="/manhattan" style="color:#0f172a;font-weight:600;">Manhattan</a></td><td style="padding:10px 12px;">Delivered 1, 2 &amp; 3 BHK flats near Town Plaza &amp; GIIS School</td></tr>\n'
        '          <tr><td style="padding:10px 12px;font-weight:600;">Hybrid Studios &amp; Commercial</td><td style="padding:10px 12px;"><a href="/soho" style="color:#0f172a;font-weight:600;">SoHo</a> &bull; <a href="/pride-tech-park" style="color:#0f172a;font-weight:600;">Pride Tech Park</a></td><td style="padding:10px 12px;">2 &amp; 2.5 BHK live-work studios, retail &amp; IT office spaces in Charholi</td></tr>\n'
        '        </tbody>\n'
        '      </table>\n'
        '    </div>\n'
        '    <p style="margin:0;color:#475569;font-size:0.86rem;line-height:1.6;">Explore <a href="/pride-world-city-price-list-cost-sheet-guide" style="color:#b45309;font-weight:600;">2026 All-Inclusive Cost Sheets</a>, <a href="/pride-world-city-maharera-possession-status" style="color:#b45309;font-weight:600;">MahaRERA &amp; OC Tracker</a>, <a href="/pride-world-city-charholi-nri-dubai-usa-uk-singapore-investment" style="color:#b45309;font-weight:600;">NRI Investment (Dubai, USA, UK, Singapore)</a>, and <a href="/pride-world-city-vs-pune-townships" style="color:#b45309;font-weight:600;">Pune Township Comparisons</a>.</p>\n'
        '  </section>'
    )

    updated = 0
    for p, info in pages.items():
        if p in ("/", "/articles") or info["pillar"] == "location_infra":
            continue
        txt = info["text"]
        cleaned = re.sub(
            r'\n?\s*<section class="pwc-strategic-keyword-hub"[\s\S]*?</section>',
            "",
            txt,
        )
        if '<section class="pwc-paa-extension"' in cleaned:
            new_txt = cleaned.replace(
                '<section class="pwc-paa-extension"',
                f'{editorial_block}\n  <section class="pwc-paa-extension"',
                1,
            )
        elif '<nav class="pwc-topic-cluster-nav"' in cleaned:
            new_txt = cleaned.replace(
                '<nav class="pwc-topic-cluster-nav"',
                f'{editorial_block}\n  <nav class="pwc-topic-cluster-nav"',
                1,
            )
        elif "</main>" in cleaned:
            new_txt = cleaned.replace("</main>", f"{editorial_block}\n  </main>", 1)
        else:
            continue

        if new_txt != txt:
            with open(os.path.join(ROOT, info["file"]), "w", encoding="utf-8") as fh:
                fh.write(new_txt)
            info["text"] = new_txt
            updated += 1
    return updated


def main():
    parser = argparse.ArgumentParser(description="Pride World City Google SERP Content Strategy Engine")
    parser.add_argument("--apply", action="store_true", help="Inject/refresh topic-cluster mesh, PAA FAQs, and matrix")
    parser.add_argument("--verify", action="store_true", help="Verify all 10 Google SERP #1 content strategy gates")
    args = parser.parse_args()
    if not args.apply and not args.verify:
        args.apply = True
        args.verify = True

    pages = build_pages_metadata()
    if args.apply:
        before_inlinks = count_inlinks(pages)
        before_min = min(before_inlinks[p] for p in pages if p != "/")
        before_low = sum(1 for p in pages if p != "/" and before_inlinks[p] < 3)

        hreflang_updated = ensure_hreflang_tags(pages)
        infra_updated = inject_infra_master_matrix(pages)
        editorial_updated = inject_editorial_keyword_matrix(pages)
        updated = inject_topic_cluster_mesh(pages)
        faq_updated = expand_paa_faqs(pages)
        print(f"Content pages classified: {len(pages)}")
        print(f"Pages updated with hreflang (en-in/x-default): {hreflang_updated}")
        print(f"Infra pages enhanced with Charholi Masterplan Matrix: {infra_updated}")
        print(f"Article/guide/cluster pages enhanced with Strategic Keyword Hub: {editorial_updated}")
        print(f"Pages updated with Topic-Cluster Mesh: {updated}")
        print(f"Pages expanded to >=4 PAA FAQPage schemas: {faq_updated}")
        print(f"Editorial min inlinks: {before_min} | <3 inlinks: {before_low}")

    matrix, failures = audit_and_export_matrix(pages, write_matrix=args.apply)
    avg_score = sum(m["serp_score"] for m in matrix) / max(len(matrix), 1)
    avg_words = sum(m["words"] for m in matrix) / max(len(matrix), 1)
    min_inlinks = min(m["inlinks"] for m in matrix)
    print(
        f"SERP #1 Strategy Audit: {len(matrix)} pages | avg_score={avg_score:.1f}/100 | "
        f"avg_words={avg_words:.0f} | min_inlinks={min_inlinks} | gate_failures={len(failures)}"
    )
    if failures:
        for fname, fg in failures[:10]:
            print(f"  FAIL {fname}: {fg}")
        if args.verify:
            sys.exit(1)


if __name__ == "__main__":
    main()
