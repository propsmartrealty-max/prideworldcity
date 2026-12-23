#!/usr/bin/env python3
"""
Google Content Strategy & Semantic Topic-Cluster Engine for Pride World City.
- Classifies all content HTML pages into 6 semantic topic pillars.
- Balances internal PageRank / link equity so every content page receives
  multiple contextual, anchor-text-varied internal links from topically
  related pages (eliminating 1-inlink leaf bottlenecks).
- Idempotent: safely updates or inserts <nav class="pwc-topic-cluster-nav">.
"""

import html
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_FILES = {
    "404.html",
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
            f'    <div style="font-size:0.78rem;text-transform:uppercase;letter-spacing:0.06em;color:#b45309;font-weight:700;margin-bottom:0.35rem;">Topic Cluster &bull; {html.escape(PILLAR_LABELS[pillar])}</div>\n'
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


def main():
    pages = build_pages_metadata()
    before_inlinks = count_inlinks(pages)
    before_min = min(before_inlinks[p] for p in pages if p != "/")
    before_low = sum(1 for p in pages if p != "/" and before_inlinks[p] < 3)

    updated = inject_topic_cluster_mesh(pages)

    # Count total inlinks including the new topic-cluster mesh
    after_inlinks = Counter()
    for p, info in pages.items():
        for href in re.findall(r'href=["\'](/[^"\'#?]*)', info["text"]):
            if href in pages and href != p:
                after_inlinks[href] += 1

    after_min = min(after_inlinks[p] for p in pages if p != "/")
    after_low = sum(1 for p in pages if p != "/" and after_inlinks[p] < 3)

    print(f"Content pages classified: {len(pages)}")
    print(f"Pages updated with Topic-Cluster Mesh: {updated}")
    print(f"Min inlinks: {before_min} -> {after_min}")
    print(f"Pages with <3 inlinks: {before_low} -> {after_low}")


if __name__ == "__main__":
    main()
