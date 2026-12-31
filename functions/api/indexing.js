/**
 * Cloudflare Pages Function: /api/indexing
 * Edge-Native Web Indexing & Keyword-Priority Dispatcher (IndexNow + WebSub RSS Hub)
 * Grounded in /sitemap.xml & /ai-facts.json; paired with GitHub Actions Google Indexing API Sync.
 */

const INDEXNOW_KEY = "4f8a9c2e1b7d3056a8e9f2c1b4d7a035";
const BASE_URL = "https://prideworld.city";

const JSON_HEADERS = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "private, no-store, max-age=0",
  "X-Robots-Tag": "noindex, nofollow",
  "X-Content-Type-Options": "nosniff",
};

function isAllowedOrigin(origin) {
  if (!origin) return false;
  try {
    const u = new URL(origin);
    return (
      u.hostname === "prideworld.city" ||
      u.hostname === "www.prideworld.city" ||
      u.hostname.endsWith(".prideworldcity.pages.dev")
    );
  } catch {
    return false;
  }
}

async function extractSitemapUrls(env, reqUrl) {
  if (!env || !env.ASSETS || typeof env.ASSETS.fetch !== "function") return [`${BASE_URL}/`];
  const res = await env.ASSETS.fetch(new Request(new URL("/sitemap.xml", reqUrl.origin)));
  if (!res.ok) return [`${BASE_URL}/`];
  const xml = await res.text();
  const urls = [];
  const re = /<loc>(https:\/\/prideworld\.city[^<]*)<\/loc>/g;
  let m;
  while ((m = re.exec(xml)) !== null) {
    urls.push(m[1]);
  }
  return urls.length > 0 ? urls : [`${BASE_URL}/`];
}

async function loadAiFacts(env, reqUrl) {
  if (!env || !env.ASSETS || typeof env.ASSETS.fetch !== "function") return null;
  const res = await env.ASSETS.fetch(new Request(new URL("/ai-facts.json", reqUrl.origin)));
  return res.ok ? await res.json() : null;
}

function matchKeywordUrls(facts, keyword, allUrls) {
  const tokens = String(keyword || "").toLowerCase().split(/\s+/).filter((t) => t.length > 1);
  if (!tokens.length) return [];
  const matched = new Set();

  if (facts) {
    for (const c of facts.clusters || []) {
      const hay = `${c.id} ${c.name} ${(c.configurations || []).join(" ")} ${c.tagline || ""}`.toLowerCase();
      if (tokens.some((t) => hay.includes(t)) && c.url) matched.add(c.url);
    }
    for (const corr of facts.puneCorridorKeywords || []) {
      const hay = `${(corr.keywords || []).join(" ")} ${corr.summary || ""}`.toLowerCase();
      if (tokens.some((t) => hay.includes(t)) && corr.url) matched.add(corr.url);
    }
    for (const g of facts.guidesAndTools || []) {
      const topicsStr = Array.isArray(g.topics) ? g.topics.join(" ") : String(g.topics || "");
      const hay = `${g.title || ""} ${topicsStr}`.toLowerCase();
      if (tokens.some((t) => hay.includes(t)) && g.url) matched.add(g.url);
    }
  }
  for (const u of allUrls) {
    if (tokens.some((t) => u.toLowerCase().includes(t))) matched.add(u);
  }
  return Array.from(matched).slice(0, 200);
}

export async function onRequestGet(context) {
  const { request, env } = context;
  const reqUrl = new URL(request.url);
  const [urls, facts] = await Promise.all([
    extractSitemapUrls(env, reqUrl),
    loadAiFacts(env, reqUrl),
  ]);
  return new Response(
    JSON.stringify({
      ok: true,
      service: "Cloudflare Edge Web Indexing Dispatcher",
      sitemapUrlCount: urls.length,
      keywordEcosystem: {
        clusters: (facts?.clusters || []).length,
        corridorKeywordGroups: (facts?.puneCorridorKeywords || []).length,
        guidesAndTools: (facts?.guidesAndTools || []).length,
      },
      indexNowKeyLocation: `${BASE_URL}/${INDEXNOW_KEY}.txt`,
      webSubFeed: `${BASE_URL}/feed.xml`,
      geminiEndpoint: `${BASE_URL}/api/ask`,
      factsEndpoint: `${BASE_URL}/api/facts`,
      aiSearchEngines: ["Google-Search", "Google-Extended", "Gemini", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "PerplexityBot", "Bingbot"],
      sitemaps: [
        `${BASE_URL}/sitemap_index.xml`,
        `${BASE_URL}/sitemap.xml`,
        `${BASE_URL}/image-sitemap.xml`,
        `${BASE_URL}/news-sitemap.xml`,
        `${BASE_URL}/video-sitemap.xml`,
        `${BASE_URL}/feed.xml`,
      ],
      googleIndexingSync: "GitHub Actions (.github/workflows/seo-autopilot.yml)",
    }),
    { status: 200, headers: JSON_HEADERS }
  );
}

export async function onRequestPost(context) {
  const { request, env } = context;
  const origin = request.headers.get("Origin") || "";
  const auth = request.headers.get("Authorization") || "";
  const hasSecret = Boolean(env && env.INDEXING_SECRET && auth === `Bearer ${env.INDEXING_SECRET}`);

  if (!hasSecret && !isAllowedOrigin(origin)) {
    return new Response(JSON.stringify({ ok: false, error: "Forbidden." }), {
      status: 403,
      headers: JSON_HEADERS,
    });
  }

  try {
    const reqUrl = new URL(request.url);
    const [allUrls, facts] = await Promise.all([
      extractSitemapUrls(env, reqUrl),
      loadAiFacts(env, reqUrl),
    ]);

    let customUrls = null;
    let keyword = "";
    try {
      const body = await request.json();
      if (body && Array.isArray(body.urls) && body.urls.length > 0) {
        customUrls = body.urls
          .map((u) => String(u).trim())
          .filter((u) => u.startsWith(BASE_URL))
          .slice(0, 200);
      } else if (body && body.keyword) {
        keyword = String(body.keyword).trim();
        const matched = matchKeywordUrls(facts, keyword, allUrls);
        if (matched.length > 0) customUrls = matched;
      }
    } catch {
      // Empty body defaults to full sitemap.xml
    }

    const urlList = customUrls && customUrls.length > 0 ? customUrls : allUrls;

    const [indexNowRes, webSubRes] = await Promise.all([
      fetch("https://api.indexnow.org/indexnow", {
        method: "POST",
        headers: { "Content-Type": "application/json; charset=utf-8" },
        body: JSON.stringify({
          host: "prideworld.city",
          key: INDEXNOW_KEY,
          keyLocation: `${BASE_URL}/${INDEXNOW_KEY}.txt`,
          urlList,
        }),
      }),
      fetch("https://pubsubhubbub.appspot.com/", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({
          "hub.mode": "publish",
          "hub.url": `${BASE_URL}/feed.xml`,
        }),
      }),
    ]);

    return new Response(
      JSON.stringify({
        ok: true,
        keyword: keyword || null,
        submittedUrls: urlList.length,
        indexNowStatus: indexNowRes.status,
        webSubStatus: webSubRes.status,
      }),
      { status: 200, headers: JSON_HEADERS }
    );
  } catch {
    return new Response(JSON.stringify({ ok: false, error: "Indexing dispatch failed." }), {
      status: 500,
      headers: JSON_HEADERS,
    });
  }
}
