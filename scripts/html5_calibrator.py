#!/usr/bin/env python3
"""
HTML5 & Google Search Engine Calibration Engine.
Calibrates all indexable HTML5 pages across:
- E-E-A-T & Pune/Charholi local geo metadata (<meta name="author">, geo.*)
- Semantic HTML5 freshness (<time datetime="YYYY-MM-DD">)
- JSON-LD mainEntityOfPage completeness
- Core Web Vitals image hints (decoding="async", fetchpriority="high" on primary non-lazy image)
- SERP title length optimization (<= 65 chars where needed)
"""
import datetime
import json
import pathlib
import re

SKIP_FILES = {"404.html", "leads-dashboard.html", "google9xKf_BSnoDkWuk8Z7DlA5KdU0-tidOeoI4TO_zasd2s.html"}
TODAY = datetime.date.today().isoformat()
MONTH_LABEL = datetime.date.today().strftime("%b %d, %Y")
FULL_DATE_LABEL = datetime.date.today().strftime("%B %d, %Y")

HEAD_META_BLOCK = (
    '  <meta name="author" content="Pride World City Research Desk, Charholi Budruk, Pune">\n'
    '  <meta name="geo.region" content="IN-MH">\n'
    '  <meta name="geo.placename" content="Charholi Budruk, Pune, Maharashtra">\n'
    '  <meta name="geo.position" content="18.6161;73.9135">\n'
    '  <meta name="ICBM" content="18.6161, 73.9135">\n'
)


def _inject_head_meta(txt: str) -> tuple[str, bool]:
    changed = False
    to_add = []
    checks = [
        ('name="author"', '  <meta name="author" content="Pride World City Research Desk, Charholi Budruk, Pune">'),
        ('name="geo.region"', '  <meta name="geo.region" content="IN-MH">'),
        ('name="geo.placename"', '  <meta name="geo.placename" content="Charholi Budruk, Pune, Maharashtra">'),
        ('name="geo.position"', '  <meta name="geo.position" content="18.6161;73.9135">'),
        ('name="ICBM"', '  <meta name="ICBM" content="18.6161, 73.9135">'),
    ]
    tl = txt.lower()
    for needle, line in checks:
        if needle.lower() not in tl:
            to_add.append(line)
    if to_add and "</head>" in txt:
        block = "\n".join(to_add) + "\n</head>"
        txt = txt.replace("</head>", block, 1)
        changed = True
    return txt, changed


def _inject_time_tag(txt: str) -> tuple[str, bool]:
    if "<time" in txt.lower():
        return txt, False
    # Prefer upgrading existing E-E-A-T badge inside .pwc-topic-cluster-nav
    pattern = re.compile(r"Updated\s+(?:Dec|Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov)\s+2026", re.I)
    if pattern.search(txt):
        new_txt = pattern.sub(f'Updated <time datetime="{TODAY}">{MONTH_LABEL}</time>', txt, count=1)
        return new_txt, True
    if "</main>" in txt.lower():
        badge = (
            f'  <p class="pwc-html5-freshness" style="max-width:960px;margin:0.75rem auto 1.25rem;padding:0 1rem;'
            f'font-size:0.78rem;color:#475569;text-align:right;">'
            f'E-E-A-T Verified &bull; Last Updated: <time datetime="{TODAY}">{FULL_DATE_LABEL}</time></p>\n'
        )
        new_txt = re.sub(r"([ \t]*</main>)", badge + r"\1", txt, count=1, flags=re.I)
        return new_txt, (new_txt != txt)
    return txt, False


def _inject_main_entity_of_page(txt: str, canonical: str) -> tuple[str, bool]:
    if "mainentityofpage" in txt.lower() or not canonical:
        return txt, False

    def _repl(match: re.Match) -> str:
        raw = match.group(1)
        try:
            data = json.loads(raw)
        except Exception:
            return match.group(0)

        target_types = {"Article", "BlogPosting", "NewsArticle", "WebPage", "CollectionPage", "FAQPage"}
        updated = False

        def _patch_obj(obj: dict) -> bool:
            t = obj.get("@type")
            types = set(t) if isinstance(t, list) else ({t} if isinstance(t, str) else set())
            if types & target_types and "mainEntityOfPage" not in obj:
                obj["mainEntityOfPage"] = {"@type": "WebPage", "@id": canonical}
                return True
            return False

        if isinstance(data, dict):
            if "@graph" in data and isinstance(data["@graph"], list):
                for item in data["@graph"]:
                    if isinstance(item, dict) and _patch_obj(item):
                        updated = True
                        break
            else:
                updated = _patch_obj(data)

        if not updated:
            return match.group(0)
        return '<script type="application/ld+json">\n' + json.dumps(data, indent=2, ensure_ascii=False) + "\n</script>"

    new_txt, n = re.subn(
        r'<script\s+type=["\']application/ld\+json["\']\s*>(.*?)</script>',
        _repl,
        txt,
        count=1,
        flags=re.S | re.I,
    )
    return new_txt, (n > 0 and new_txt != txt)


def _calibrate_images(txt: str) -> tuple[str, bool]:
    changed = False
    first_non_lazy_done = False

    def _img_repl(m: re.Match) -> str:
        nonlocal changed, first_non_lazy_done
        tag = m.group(0)
        tl = tag.lower()
        if "data:image" in tl:
            return tag
        new_tag = tag
        if "decoding=" not in tl:
            new_tag = new_tag[:-1] + ' decoding="async">'
            changed = True
        if not first_non_lazy_done and 'loading="lazy"' not in tl:
            first_non_lazy_done = True
            if "fetchpriority=" not in tl:
                new_tag = new_tag[:-1] + ' fetchpriority="high">'
                changed = True
        return new_tag

    new_txt = re.sub(r"<img\b[^>]*>", _img_repl, txt, flags=re.I)
    return new_txt, changed


def calibrate_all() -> None:
    root = pathlib.Path(".")
    files = [f for f in sorted(root.glob("*.html")) if f.name not in SKIP_FILES]
    stats = {"head_meta": 0, "time_tag": 0, "main_entity": 0, "images": 0, "titles": 0}

    for f in files:
        txt = f.read_text(encoding="utf-8")
        orig = txt

        # Fix the single 69-char SERP title
        if f.name == "pride-world-city-charholi-schools-colleges-hospitals-it-parks-distance.html":
            old_title = "<title>Schools, Colleges, Hospitals &amp; IT Parks Near Pride World City 2026</title>"
            new_title = "<title>Schools, Colleges, Hospitals &amp; IT Parks Near Pride World City</title>"
            if old_title in txt:
                txt = txt.replace(old_title, new_title, 1)
                stats["titles"] += 1

        txt, c1 = _inject_head_meta(txt)
        if c1:
            stats["head_meta"] += 1

        txt, c2 = _inject_time_tag(txt)
        if c2:
            stats["time_tag"] += 1

        cm = re.search(r'<link\s+rel=["\']canonical["\']\s+href=["\']([^"\']+)["\']', txt, re.I)
        canonical = cm.group(1).strip() if cm else ""
        txt, c3 = _inject_main_entity_of_page(txt, canonical)
        if c3:
            stats["main_entity"] += 1

        txt, c4 = _calibrate_images(txt)
        if c4:
            stats["images"] += 1

        if txt != orig:
            f.write_text(txt, encoding="utf-8")

    print(
        f"HTML5 Calibrator: {len(files)} pages | "
        f"head_meta={stats['head_meta']} | time_tag={stats['time_tag']} | "
        f"mainEntityOfPage={stats['main_entity']} | images={stats['images']} | titles={stats['titles']}"
    )


if __name__ == "__main__":
    calibrate_all()
