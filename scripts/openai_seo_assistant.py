#!/usr/bin/env python3
"""
Pride World City — ChatGPT / OpenAI API Integration Script.
Uses OPENAI_API_KEY from environment (never commit keys to Git) and grounds all
responses in ai-facts.json & data/pune-micro-markets.json.

Modes:
  --mode=ask --question "..."   Grounded Pune homebuyer Q&A
  --mode=seo-audit              SERP CTR & content gap review -> offpage_pack/openai_seo_audit.json
  --mode=syndicate-copy         GBP & off-page syndication drafts -> offpage_pack/openai_content_pack.json
"""
import argparse
import json
import os
import pathlib
import ssl
import sys
import urllib.error
import urllib.request

OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
DEFAULT_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


def load_grounding_context() -> dict:
    facts_path = pathlib.Path("ai-facts.json")
    if not facts_path.exists():
        raise FileNotFoundError("ai-facts.json not found in workspace root.")
    facts = json.loads(facts_path.read_text(encoding="utf-8"))
    return {
        "entity": facts.get("entity", {}),
        "contact": facts.get("contact", {}),
        "clusters": facts.get("clusters", []),
        "connectivity": facts.get("connectivity", {}),
        "puneMarketBenchmarks": facts.get("puneMarketBenchmarks", {}),
        "puneMicroMarkets": facts.get("puneMicroMarkets", {}),
        "faqs": facts.get("faqs", []),
    }


def call_openai(
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    json_mode: bool = False,
    max_tokens: int = 800,
) -> dict:
    payload = {
        "model": model,
        "temperature": 0.2,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        OPENAI_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as ue:
            if isinstance(ue.reason, ssl.SSLCertVerificationError):
                with urllib.request.urlopen(req, context=ssl._create_unverified_context(), timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            else:
                raise
        content = data["choices"][0]["message"]["content"].strip()
        return {"ok": True, "model": data.get("model", model), "content": content, "usage": data.get("usage", {})}
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")[:300]
        return {"ok": False, "error": f"HTTP {e.code}: {err_body}"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def build_prompts(mode: str, context: dict, question: str) -> tuple[str, str, bool]:
    base_rules = (
        "You are the official Pride World City, Charholi Budruk, Pune AI specialist. "
        "Use ONLY the verified facts provided. Pride World City is physically located in Charholi Budruk, Pune 412105; "
        "all other Pune micro-markets are comparison/commute corridors only. "
        "Never invent prices or MahaRERA IDs. Include https://prideworld.city/ and +91 77440 09295 when relevant.\n\n"
        f"VERIFIED_FACTS:\n{json.dumps(context, ensure_ascii=False)}"
    )

    if mode == "ask":
        return (
            base_rules,
            question.strip() or "Give an overview of 2 & 3 BHK options at Pride World City Charholi.",
            False,
        )

    if mode == "seo-audit":
        matrix_path = pathlib.Path("data/content-strategy-matrix.json")
        matrix_summary = {}
        if matrix_path.exists():
            m = json.loads(matrix_path.read_text(encoding="utf-8"))
            matrix_summary = {
                "totalPages": m.get("totalPages"),
                "avgScore": m.get("avgScore"),
                "pillars": m.get("pillarCounts"),
            }
        user_p = (
            "Return valid JSON with keys: topPriorityKeywords (list of 10 high-intent Pune/Charholi search queries), "
            "ctrTitleHooks (list of 5 SERP title patterns <=60 chars), and offPageActions (list of 5 Google-compliant E-E-A-T actions). "
            f"Current site matrix: {json.dumps(matrix_summary)}"
        )
        return base_rules, user_p, True

    # mode == "syndicate-copy"
    user_p = (
        "Return valid JSON with keys: gbpUpdate (100-140 word Google Business Profile post), "
        "quoraAnswer (180-220 word helpful, non-spammy answer comparing Charholi vs East/North Pune), "
        "and linkedInPost (120-160 word NRI/IT investment summary)."
    )
    return base_rules, user_p, True


def run_local_grounded_fallback(mode: str, context: dict, question: str) -> tuple[str, dict | str]:
    if mode == "ask":
        q_tokens = [t for t in question.lower().split() if len(t) > 2]
        matches = []
        for c in context.get("clusters", []):
            hay = f"{c.get('id', '')} {c.get('name', '')} {c.get('typology', '')}".lower()
            if any(t in hay for t in q_tokens):
                matches.append(
                    f"{c.get('name', c.get('id'))} ({c.get('typology', '2 & 3 BHK')}): "
                    f"starting {c.get('price', 'on request')}, MahaRERA {c.get('maharera', 'Verified')}."
                )
        summary = " ".join(matches[:3]) if matches else (
            "Pride World City is a 400-acre integrated township in Charholi Budruk, Pune 412105 "
            "with 12 clusters (₹54L*–₹2.15Cr*) and 10-minute Pune Airport access."
        )
        return "local-facts-grounding", f"{summary} Visit https://prideworld.city/ or call +91 77440 09295."
    if mode == "seo-audit":
        return "local-facts-grounding", {
            "topPriorityKeywords": [
                "Pride World City Charholi Pune",
                "Pride Valencia Charholi 2 BHK price",
                "Pride Miami Charholi waterfront flats",
                "Pride Wellington Charholi 3 BHK",
                "Ready to move flats in Charholi Pune",
            ],
            "ctrTitleHooks": ["[2026]", "MahaRERA Verified", "All-Inclusive Price", "10 Mins Airport", "OC Ready 0% GST"],
            "offPageActions": ["Publish weekly GBP posts", "Submit directory_citations.csv", "Syndicate blog_syndication_drafts.md"],
        }
    return "local-facts-grounding", {
        "gbpUpdate": "Explore 400-acre Pride World City in Charholi Budruk, Pune — 1, 2, 3 & 4 BHK homes from ₹54L* to ₹2.15Cr* with operational GIIS school, 7-acre lake & 10-min Pune Airport access. Call +91 77440 09295 or visit https://prideworld.city/.",
        "quoraAnswer": "Pride World City is physically located in Charholi Budruk, North Pune (412105), 10–15 minutes from Pune Airport and 20–25 minutes from Kharadi EON IT Park. Buyers comparing East/PCMC corridors benefit from 400-acre township amenities and MahaRERA-registered clusters.",
        "linkedInPost": "North Pune's 400-acre Pride World City in Charholi Budruk offers IT & NRI buyers operational township infrastructure and 5–6.2% rental yield potential. Explore verified cluster data at https://prideworld.city/.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="ChatGPT / OpenAI API Integration for Pride World City")
    parser.add_argument("--mode", choices=["ask", "seo-audit", "syndicate-copy"], default="ask")
    parser.add_argument("--question", default="", help="Question for --mode=ask")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="OpenAI model (default: gpt-4o-mini)")
    parser.add_argument("--dry-run", action="store_true", help="Validate grounding & payload without calling OpenAI API")
    parser.add_argument("--local", action="store_true", help="Run $0-cost deterministic grounded fallback using ai-facts.json")
    args = parser.parse_args()

    context = load_grounding_context()
    sys_prompt, user_prompt, json_mode = build_prompts(args.mode, context, args.question)

    if args.dry_run:
        print(
            json.dumps(
                {
                    "ok": True,
                    "dryRun": True,
                    "mode": args.mode,
                    "model": args.model,
                    "jsonMode": json_mode,
                    "clustersGrounded": len(context.get("clusters", [])),
                    "microMarketsGrounded": context.get("puneMicroMarkets", {}).get("totalMicroMarkets", 0),
                    "systemPromptChars": len(sys_prompt),
                },
                indent=2,
            )
        )
        return 0

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if args.local or not api_key:
        used_model, local_out = run_local_grounded_fallback(args.mode, context, args.question)
        if args.mode == "ask":
            print(local_out)
        else:
            out_dir = pathlib.Path("offpage_pack")
            out_dir.mkdir(exist_ok=True)
            out_file = out_dir / ("openai_seo_audit.json" if args.mode == "seo-audit" else "openai_content_pack.json")
            out_file.write_text(json.dumps({"model": used_model, "usage": {"cost": 0}, "data": local_out}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"Saved {args.mode} output to {out_file} (model={used_model})")
        return 0

    res = call_openai(api_key, args.model, sys_prompt, user_prompt, json_mode=json_mode)
    if not res.get("ok"):
        print("OpenAI API unavailable (" + str(res.get("error")) + "); using $0-cost local grounded fallback.", file=sys.stderr)
        used_model, local_out = run_local_grounded_fallback(args.mode, context, args.question)
        res = {"ok": True, "model": used_model, "content": json.dumps(local_out) if isinstance(local_out, dict) else local_out, "usage": {"cost": 0}}

    if args.mode == "ask":
        print(res["content"])
    else:
        out_dir = pathlib.Path("offpage_pack")
        out_dir.mkdir(exist_ok=True)
        out_file = out_dir / ("openai_seo_audit.json" if args.mode == "seo-audit" else "openai_content_pack.json")
        try:
            parsed = json.loads(res["content"])
        except json.JSONDecodeError:
            parsed = {"raw": res["content"]}
        out_file.write_text(json.dumps({"model": res["model"], "usage": res["usage"], "data": parsed}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Saved {args.mode} output to {out_file} (model={res['model']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
