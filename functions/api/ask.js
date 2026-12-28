/**
 * Cloudflare Pages Function: /api/ask
 * Peak Gemini AI Advisory Endpoint for Pride World City, Charholi Pune:
 * - Multi-model resilient fallback (gemini-2.5-flash -> gemini-flash-lite-latest -> gemini-flash-latest -> gemini-2.5-pro)
 * - Structured JSON Schema output (answer + followUpQuestions)
 * - Multi-turn conversation history support
 * - Grounded in /ai-facts.json with clickable matchedLinks
 */

const JSON_HEADERS = {
  "Content-Type": "application/json; charset=utf-8",
  "Cache-Control": "private, no-store, max-age=0",
  "X-Robots-Tag": "noindex, nofollow",
  "X-Content-Type-Options": "nosniff",
};

const MODELS = [
  "gemini-2.5-flash",
  "gemini-flash-lite-latest",
  "gemini-flash-latest",
  "gemini-2.5-pro",
];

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
      service: "Pride World City Peak Dual-AI Advisory Endpoint (Gemini + ChatGPT Failover)",
      configured: Boolean(env && (env.GEMINI_API_KEY || env.OPENAI_API_KEY)),
      geminiConfigured: Boolean(env && env.GEMINI_API_KEY),
      openaiConfigured: Boolean(env && env.OPENAI_API_KEY),
      capabilities: [
        "google-search-grounding",
        "structured-json-schema",
        "multi-turn-history",
        "multi-model-fallback",
        "openai-chatgpt-failover",
        "ai-facts-grounding",
        "75-pune-micro-markets",
        "edge-cache-1h",
        "per-ip-rate-guard",
      ],
      models: [...MODELS, "gpt-4o-mini"],
      groundedMicroMarkets: 75,
      edgeCache: true,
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
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
    },
  });
}

function buildDeterministicEdgeAnswer(question, factsObj, matchedLinks) {
  const qLower = String(question || "").toLowerCase();
  const qTokens = qLower.split(/\s+/).filter((t) => t.length > 2);
  const parts = [];

  if (factsObj && Array.isArray(factsObj.clusters)) {
    const matchedClusters = factsObj.clusters.filter((c) =>
      qTokens.some((t) => `${c.id || ""} ${c.name || ""} ${c.typology || ""}`.toLowerCase().includes(t))
    );
    if (matchedClusters.length > 0) {
      parts.push(
        matchedClusters
          .slice(0, 3)
          .map(
            (c) =>
              `${c.name || c.id} (${c.typology || "2 & 3 BHK"}): starting ${c.price || "on request"}, MahaRERA ${c.maharera || "Verified"}.`
          )
          .join(" ")
      );
    }
  }

  if (factsObj && Array.isArray(factsObj.faqs)) {
    const matchedFaq = factsObj.faqs.find((f) =>
      qTokens.some((t) => `${f.q || ""} ${f.question || ""}`.toLowerCase().includes(t))
    );
    if (matchedFaq) {
      parts.push(matchedFaq.a || matchedFaq.answer || "");
    }
  }

  if (parts.length === 0) {
    parts.push(
      "Pride World City is a 400-acre integrated township in Charholi Budruk, Pune 412105 featuring 12 clusters (Valencia from ₹92.49L* all-in, Miami from ₹92L*, Wellington from ₹86L*, Boston Central from ₹68L*, Brooklyn from ₹54L*, and ready OC units in Kingsbury & Manhattan), 10 mins from Pune Airport."
    );
  }
  parts.push("For verified cost sheets, MahaRERA certificates, or a VIP site visit, visit https://prideworld.city/ or call/WhatsApp +91 77440 09295.");
  return {
    answer: parts.join(" "),
    followUpQuestions: [
      "Compare Valencia, Miami & Wellington prices",
      "Which clusters are OC-received ready to move?",
      "Distance from Pune Airport & Kharadi EON IT Park",
    ],
  };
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
  const openaiKey = env && env.OPENAI_API_KEY;
  if (!apiKey && !openaiKey) {
    return new Response(JSON.stringify({ ok: false, error: "AI advisory service not configured." }), {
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

    const rawHistory = Array.isArray(body && body.history) ? body.history.slice(-4) : [];
    const contents = rawHistory
      .filter((h) => h && (h.role === "user" || h.role === "model") && typeof h.text === "string" && h.text.trim())
      .map((h) => ({ role: h.role, parts: [{ text: h.text.trim().slice(0, 600) }] }));
    contents.push({ role: "user", parts: [{ text: question }] });

    const isSingleTurn = contents.length === 1;
    const edgeCache = typeof caches !== "undefined" && caches.default ? caches.default : null;
    const normKey = question.toLowerCase().replace(/\s+/g, " ").trim();
    const cacheReq = isSingleTurn && edgeCache
      ? new Request(`https://prideworld.city/__cache/ask?q=${encodeURIComponent(normKey)}`)
      : null;

    if (cacheReq) {
      const cachedRes = await edgeCache.match(cacheReq);
      if (cachedRes) {
        const cachedPayload = await cachedRes.json().catch(() => null);
        if (cachedPayload && cachedPayload.ok) {
          return new Response(JSON.stringify({ ...cachedPayload, cached: true }), {
            status: 200,
            headers: {
              ...JSON_HEADERS,
              "X-PWC-Cache": "HIT",
              ...(origin ? { "Access-Control-Allow-Origin": origin } : {}),
            },
          });
        }
      }
    }

    // Per-IP burst rate guard (20 uncached Gemini calls / 60s / IP)
    if (edgeCache) {
      const clientIp = request.headers.get("CF-Connecting-IP") || "unknown";
      const bucket = Math.floor(Date.now() / 60000);
      const rateReq = new Request(`https://prideworld.city/__rate/ask/${encodeURIComponent(clientIp)}/${bucket}`);
      const rateHit = await edgeCache.match(rateReq);
      const count = rateHit ? Number(await rateHit.text()) || 0 : 0;
      if (count >= 20) {
        return new Response(JSON.stringify({ ok: false, error: "Too many AI requests. Please wait a minute or call +91 77440 09295." }), {
          status: 429,
          headers: { ...JSON_HEADERS, "Retry-After": "60" },
        });
      }
      context.waitUntil(
        edgeCache.put(rateReq, new Response(String(count + 1), { headers: { "Cache-Control": "public, max-age=65" } }))
      );
    }

    let factsSummary = "Pride World City is a 400-acre integrated township in Charholi Budruk, Pune 412105. Helpline: +91 77440 09295.";
    let factsData = null;
    let matchedLinks = [];
    if (env && env.ASSETS && typeof env.ASSETS.fetch === "function") {
      const reqUrl = new URL(request.url);
      const assetRes = await env.ASSETS.fetch(new Request(new URL("/ai-facts.json", reqUrl.origin)));
      if (assetRes.ok) {
        const facts = await assetRes.json();
        factsData = facts;
        const qTokens = question.toLowerCase().split(/\s+/).filter((t) => t.length > 2);
        const linkMap = new Map();
        for (const c of facts.clusters || []) {
          if (qTokens.some((t) => `${c.id} ${c.name}`.toLowerCase().includes(t)) && c.url) {
            linkMap.set(c.url, c.name || c.id);
          }
        }
        for (const g of facts.guidesAndTools || []) {
          const topicsStr = Array.isArray(g.topics) ? g.topics.join(" ") : String(g.topics || "");
          if (qTokens.some((t) => `${g.title || ""} ${topicsStr}`.toLowerCase().includes(t)) && g.url) {
            if (!linkMap.has(g.url)) linkMap.set(g.url, g.title || g.url);
          }
        }
        for (const r of (facts.puneMicroMarkets && facts.puneMicroMarkets.regions) || []) {
          const locsStr = Array.isArray(r.localities) ? r.localities.join(" ") : "";
          if (qTokens.some((t) => `${r.name || ""} ${locsStr}`.toLowerCase().includes(t)) && r.hubUrl) {
            if (!linkMap.has(r.hubUrl)) linkMap.set(r.hubUrl, `${r.name} vs Charholi Guide`);
          }
        }
        matchedLinks = Array.from(linkMap.entries())
          .slice(0, 4)
          .map(([url, title]) => ({ title, url }));

        const rankedGuides = (facts.guidesAndTools || [])
          .map((g) => {
            const topicsStr = Array.isArray(g.topics) ? g.topics.join(" ") : String(g.topics || "");
            const hay = `${g.title || ""} ${topicsStr} ${g.url || ""}`.toLowerCase();
            const score = qTokens.reduce((acc, t) => acc + (hay.includes(t) ? 1 : 0), 0);
            return { g, score };
          })
          .sort((a, b) => b.score - a.score)
          .slice(0, 30)
          .map((x) => x.g);

        factsSummary = JSON.stringify({
          entity: facts.entity,
          contact: facts.contact,
          clusters: facts.clusters,
          connectivity: facts.connectivity,
          puneMarketBenchmarks: facts.puneMarketBenchmarks,
          puneCorridorKeywords: facts.puneCorridorKeywords,
          puneMicroMarkets: facts.puneMicroMarkets || null,
          faqs: facts.faqs || [],
          guidesAndTools: rankedGuides,
        });
      }
    }

    const systemPrompt =
      "You are the official Pride World City Charholi Pune AI Advisor. " +
      "Answer concisely and accurately using ONLY the verified facts below. " +
      "Never invent prices, MahaRERA IDs, or locations. Include +91 77440 09295 or https://prideworld.city/ for bookings/cost sheets.\n\n" +
      "VERIFIED_FACTS:\n" +
      factsSummary;

    const responseSchema = {
      type: "OBJECT",
      properties: {
        answer: { type: "STRING" },
        followUpQuestions: {
          type: "ARRAY",
          items: { type: "STRING" },
        },
      },
      required: ["answer", "followUpQuestions"],
    };

    let gemJson = null;
    let usedModel = null;
    let rawText = "";
    let webCitations = [];
    let webGrounded = false;

    const wantsWebSearch = body && body.webSearch !== false;

    if (apiKey) {
      for (const model of MODELS) {
        const geminiUrl = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${encodeURIComponent(apiKey)}`;
        // 1. Prefer Google Search Grounding (live web + verified ai-facts.json) when enabled
        if (wantsWebSearch) {
          try {
            const gsRes = await fetch(geminiUrl, {
              method: "POST",
              signal: AbortSignal.timeout(8000),
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                systemInstruction: {
                  parts: [
                    {
                      text:
                        systemPrompt +
                        "\n\nYou may also use Google Search grounding for live Pune infrastructure, MahaRERA, Metro, Ring Road, or RBI home-loan updates while keeping Pride World City facts strictly grounded above.",
                    },
                  ],
                },
                contents,
                tools: [{ google_search: {} }],
                generationConfig: {
                  temperature: 0.2,
                  maxOutputTokens: 640,
                },
              }),
            });
            if (gsRes.ok) {
              gemJson = await gsRes.json();
              usedModel = model;
              rawText =
                gemJson?.candidates?.[0]?.content?.parts?.map((p) => p.text || "").join("").trim() || "";
              const chunks = gemJson?.candidates?.[0]?.groundingMetadata?.groundingChunks || [];
              webCitations = chunks
                .filter((c) => c && c.web && c.web.uri)
                .slice(0, 4)
                .map((c) => ({ title: c.web.title || c.web.uri, url: c.web.uri }));
              webGrounded = Boolean(
                webCitations.length > 0 ||
                  (gemJson?.candidates?.[0]?.groundingMetadata?.webSearchQueries || []).length > 0
              );
              if (rawText) break;
            }
          } catch (_) {
            // Fall through to structured JSON mode on same/next model
          }
        }

        // 2. Structured JSON Schema fallback
        try {
          const gemRes = await fetch(geminiUrl, {
            method: "POST",
            signal: AbortSignal.timeout(8000),
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              systemInstruction: { parts: [{ text: systemPrompt }] },
              contents,
              generationConfig: {
                temperature: 0.2,
                maxOutputTokens: 640,
                responseMimeType: "application/json",
                responseSchema,
              },
            }),
          });
          if (gemRes.ok) {
            gemJson = await gemRes.json();
            usedModel = model;
            rawText =
              gemJson?.candidates?.[0]?.content?.parts?.map((p) => p.text || "").join("").trim() || "";
            if (rawText) break;
          }
        } catch (_) {
          // Fall through to next resilient Gemini model
        }
      }
    }

    // Automatic ChatGPT (OpenAI) Failover if Gemini is unavailable or unconfigured
    if (!rawText && openaiKey) {
      const oaiMessages = [
        {
          role: "system",
          content:
            systemPrompt +
            '\n\nRespond strictly as JSON with keys: "answer" (string) and "followUpQuestions" (array of up to 3 short strings).',
        },
        ...contents.map((c) => ({
          role: c.role === "model" ? "assistant" : "user",
          content: c.parts.map((p) => p.text).join(" "),
        })),
      ];
      try {
        const oaiRes = await fetch("https://api.openai.com/v1/chat/completions", {
          method: "POST",
          signal: AbortSignal.timeout(8000),
          headers: {
            "Authorization": `Bearer ${openaiKey}`,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            model: "gpt-4o-mini",
            temperature: 0.2,
            max_tokens: 640,
            response_format: { type: "json_object" },
            messages: oaiMessages,
          }),
        });
        if (oaiRes.ok) {
          const oaiJson = await oaiRes.json();
          rawText = oaiJson?.choices?.[0]?.message?.content?.trim() || "";
          usedModel = oaiJson?.model || "gpt-4o-mini";
        }
      } catch (_) {}
    }

    if (!rawText) {
      const deterministic = buildDeterministicEdgeAnswer(question, factsData, matchedLinks);
      rawText = JSON.stringify(deterministic);
      usedModel = "edge-facts-grounding";
    }
    let answer = rawText;
    let followUpQuestions = [];
    try {
      const parsed = JSON.parse(rawText);
      if (parsed && typeof parsed.answer === "string") {
        answer = parsed.answer;
        if (Array.isArray(parsed.followUpQuestions)) {
          followUpQuestions = parsed.followUpQuestions.slice(0, 3).map((q) => String(q));
        }
      }
    } catch {
      // Fallback to rawText if plain text returned
    }

    if (!answer) {
      answer = "Please contact our advisory desk at +91 77440 09295 for details.";
    }

    const responsePayload = {
      ok: true,
      answer,
      followUpQuestions,
      matchedLinks,
      matchedUrls: matchedLinks.map((l) => l.url),
      webGrounded,
      webCitations,
      model: usedModel,
      cached: false,
      source: "https://prideworld.city/ai-facts.json",
    };

    if (cacheReq) {
      context.waitUntil(
        edgeCache.put(
          cacheReq,
          new Response(JSON.stringify(responsePayload), {
            headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=3600" },
          })
        )
      );
    }

    return new Response(JSON.stringify(responsePayload), {
      status: 200,
      headers: {
        ...JSON_HEADERS,
        "X-PWC-Cache": "MISS",
        ...(origin ? { "Access-Control-Allow-Origin": origin } : {}),
      },
    });
  } catch {
    return new Response(JSON.stringify({ ok: false, error: "Invalid request payload." }), {
      status: 400,
      headers: JSON_HEADERS,
    });
  }
}
