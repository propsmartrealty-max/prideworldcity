/**
 * Cloudflare Pages Function: POST /api/ask
 * Grounded Gemini AI Advisory Endpoint for Pride World City, Charholi Pune.
 * Reads GEMINI_API_KEY from Cloudflare Pages secret environment variables.
 */

const JSON_HEADERS = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "private, no-store, max-age=0",
  "X-Robots-Tag": "noindex, nofollow",
  "X-Content-Type-Options": "nosniff",
};

function isAllowedOrigin(origin) {
  if (!origin) return true;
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

export async function onRequestGet(context) {
  const { env } = context;
  return new Response(
    JSON.stringify({
      ok: true,
      service: "Pride World City Gemini AI Advisory Endpoint",
      configured: Boolean(env && env.GEMINI_API_KEY),
      models: ["gemini-2.5-flash", "gemini-flash-lite-latest", "gemini-flash-latest", "gemini-2.5-pro"],
      groundingSource: "https://prideworld.city/ai-facts.json",
    }),
    { status: 200, headers: JSON_HEADERS }
  );
}

export async function onRequestOptions(context) {
  const origin = context.request.headers.get("Origin") || "https://prideworld.city";
  return new Response(null, {
    status: 204,
    headers: {
      "Access-Control-Allow-Origin": isAllowedOrigin(origin) ? origin : "https://prideworld.city",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
    },
  });
}

export async function onRequestPost(context) {
  const { request, env } = context;
  const origin = request.headers.get("Origin") || "";
  if (origin && !isAllowedOrigin(origin)) {
    return new Response(JSON.stringify({ ok: false, error: "Forbidden origin." }), {
      status: 403,
      headers: JSON_HEADERS,
    });
  }

  const apiKey = env && env.GEMINI_API_KEY;
  if (!apiKey) {
    return new Response(JSON.stringify({ ok: false, error: "Gemini AI service not configured." }), {
      status: 503,
      headers: JSON_HEADERS,
    });
  }

  try {
    const body = await request.json();
    const question = String((body && body.question) || "").trim().slice(0, 500);
    if (question.length < 3) {
      return new Response(JSON.stringify({ ok: false, error: "Please enter a valid question." }), {
        status: 400,
        headers: JSON_HEADERS,
      });
    }

    let factsSummary = "Pride World City is a 400-acre integrated township in Charholi Budruk, Pune 412105. Helpline: +91 77440 09295.";
    let matchedUrls = [];
    if (env && env.ASSETS && typeof env.ASSETS.fetch === "function") {
      const reqUrl = new URL(request.url);
      const assetRes = await env.ASSETS.fetch(new Request(new URL("/ai-facts.json", reqUrl.origin)));
      if (assetRes.ok) {
        const facts = await assetRes.json();
        const qTokens = question.toLowerCase().split(/\s+/).filter((t) => t.length > 2);
        const urlSet = new Set();
        for (const c of facts.clusters || []) {
          if (qTokens.some((t) => `${c.id} ${c.name}`.toLowerCase().includes(t)) && c.url) urlSet.add(c.url);
        }
        for (const g of facts.guidesAndTools || []) {
          const topicsStr = Array.isArray(g.topics) ? g.topics.join(" ") : String(g.topics || "");
          if (qTokens.some((t) => `${g.title || ""} ${topicsStr}`.toLowerCase().includes(t)) && g.url) urlSet.add(g.url);
        }
        matchedUrls = Array.from(urlSet).slice(0, 4);
        factsSummary = JSON.stringify({
          entity: facts.entity,
          contact: facts.contact,
          clusters: facts.clusters,
          connectivity: facts.connectivity,
          puneMarketBenchmarks: facts.puneMarketBenchmarks,
          puneCorridorKeywords: facts.puneCorridorKeywords,
          faqs: facts.faqs || [],
          guidesAndTools: (facts.guidesAndTools || []).slice(0, 40),
        });
      }
    }

    const systemPrompt =
      "You are the official Pride World City Charholi Pune AI Advisor. " +
      "Answer concisely and accurately using ONLY the verified facts below. " +
      "Never invent prices, MahaRERA IDs, or locations. For bookings or cost sheets, mention +91 77440 09295 or https://prideworld.city/.\n\n" +
      "VERIFIED_FACTS:\n" +
      factsSummary;

    const models = [
      "gemini-2.5-flash",
      "gemini-flash-lite-latest",
      "gemini-flash-latest",
      "gemini-2.5-pro",
    ];
    let gemJson = null;
    let usedModel = null;

    for (const model of models) {
      const geminiUrl = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`;
      const gemRes = await fetch(geminiUrl, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          systemInstruction: { parts: [{ text: systemPrompt }] },
          contents: [{ role: "user", parts: [{ text: question }] }],
          generationConfig: { temperature: 0.2, maxOutputTokens: 512 },
        }),
      });
      if (gemRes.ok) {
        gemJson = await gemRes.json();
        usedModel = model;
        break;
      }
    }

    if (!gemJson) {
      return new Response(JSON.stringify({ ok: false, error: "Gemini models temporarily busy. Please try again." }), {
        status: 503,
        headers: JSON_HEADERS,
      });
    }

    const answer =
      gemJson?.candidates?.[0]?.content?.parts?.map((p) => p.text || "").join("").trim() ||
      "Please contact our advisory desk at +91 77440 09295 for details.";

    return new Response(
      JSON.stringify({
        ok: true,
        answer,
        matchedUrls,
        model: usedModel,
        source: "https://prideworld.city/ai-facts.json",
      }),
      {
        status: 200,
        headers: {
          ...JSON_HEADERS,
          ...(origin ? { "Access-Control-Allow-Origin": origin } : {}),
        },
      }
    );
  } catch {
    return new Response(JSON.stringify({ ok: false, error: "Invalid request payload." }), {
      status: 400,
      headers: JSON_HEADERS,
    });
  }
}
