/**
 * Cloudflare Pages Function: GET /api/health
 * Enterprise Infrastructure & Telemetry Endpoint for prideworld.city
 */

const HEALTH_HEADERS = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "private, no-store, max-age=0",
  "X-Robots-Tag": "noindex, nofollow",
  "X-Content-Type-Options": "nosniff",
};

export async function onRequestGet(context) {
  const { request, env } = context;
  const cf = request.cf || {};
  const reqUrl = new URL(request.url);

  let sitemapCount = 0;
  if (env && env.ASSETS && typeof env.ASSETS.fetch === "function") {
    const smRes = await env.ASSETS.fetch(new Request(new URL("/sitemap.xml", reqUrl.origin)));
    if (smRes.ok) {
      const xml = await smRes.text();
      const matches = xml.match(/<loc>/g);
      sitemapCount = matches ? matches.length : 0;
    }
  }

  return new Response(
    JSON.stringify({
      ok: true,
      service: "Pride World City Enterprise Edge Infrastructure",
      domain: "https://prideworld.city",
      timestamp: new Date().toISOString(),
      edge: {
        colo: cf.colo || "Edge",
        httpProtocol: cf.httpProtocol || "HTTP/2",
        tlsVersion: cf.tlsVersion || "TLSv1.3",
        htmlRewriter: true,
      },
      capabilities: {
        geminiAdvisor: Boolean(env && env.GEMINI_API_KEY),
        openaiFailover: Boolean(env && env.OPENAI_API_KEY),
        edgeIndexingDispatcher: Boolean(env && env.INDEXING_SECRET),
        emailSending: Boolean(env && env.MAILER),
        d1LeadsDb: Boolean(env && env.DB),
        kvLeadsStore: Boolean(env && env.LEADS_KV),
        factsApi: true,
        leadApi: true,
        geoApi: true,
        puneMicroMarkets: 75,
      },
      sitemaps: {
        indexedUrls: sitemapCount,
        index: "https://prideworld.city/sitemap_index.xml",
      },
    }),
    { status: 200, headers: HEALTH_HEADERS }
  );
}
