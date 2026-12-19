/**
 * Cloudflare Pages Function: /api/indexing
 * Edge-Native Web Indexing Dispatcher (IndexNow + WebSub RSS Hub)
 * Paired with GitHub Actions Google Search Console & Google Web Indexing API Sync.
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

export async function onRequestGet(context) {
  const { request, env } = context;
  const reqUrl = new URL(request.url);
  const urls = await extractSitemapUrls(env, reqUrl);
  return new Response(
    JSON.stringify({
      ok: true,
      service: "Cloudflare Edge Web Indexing Dispatcher",
      sitemapUrlCount: urls.length,
      indexNowKeyLocation: `${BASE_URL}/${INDEXNOW_KEY}.txt`,
      webSubFeed: `${BASE_URL}/feed.xml`,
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
    let customUrls = null;
    try {
      const body = await request.json();
      if (body && Array.isArray(body.urls) && body.urls.length > 0) {
        customUrls = body.urls
          .map((u) => String(u).trim())
          .filter((u) => u.startsWith(BASE_URL))
          .slice(0, 200);
      }
    } catch {
      // Empty body defaults to full sitemap.xml
    }

    const urlList = customUrls && customUrls.length > 0 ? customUrls : await extractSitemapUrls(env, reqUrl);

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
