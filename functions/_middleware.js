/**
 * Cloudflare Pages Enterprise Edge Middleware
 * - Canonical Apex Enforcement: www.prideworld.city -> https://prideworld.city (301)
 * - HTTPS Enforcement & Clean URL Normalization (/index, /index.html, .html, trailing /)
 * - Staging Guard: X-Robots-Tag: noindex, nofollow on *.pages.dev
 * - HTTP Link Canonical + 103 Early Hints Preload + Google Discover/Snippet Headers
 * - Cloudflare Edge HTMLRewriter:
 *     * Enforces rel="noopener noreferrer" on external target="_blank" links
 *     * Enforces decoding="async" on images & loading="lazy" on non-LCP images
 *     * Guarantees og:site_name="Pride World City" on production HTML responses
 */

const VERIFICATION_HTML = "/google9xKf_BSnoDkWuk8Z7DlA5KdU0-tidOeoI4TO_zasd2s.html";

export async function onRequest(context) {
  const { request } = context;
  const url = new URL(request.url);
  const host = url.hostname.toLowerCase();

  const isApex = host === "prideworld.city";
  const isWww = host === "www.prideworld.city";
  const isPagesDev = host.endsWith(".pages.dev");

  if (isApex || isWww) {
    let needsRedirect = isWww || url.protocol !== "https:";
    let pathname = url.pathname;

    // Collapse duplicate slashes (e.g., //valencia -> /valencia)
    if (pathname.includes("//")) {
      pathname = pathname.replace(/\/{2,}/g, "/");
      needsRedirect = true;
    }

    // Normalize non-root trailing slashes (skip /api/* and /.well-known/*)
    if (
      pathname.length > 1 &&
      pathname.endsWith("/") &&
      !pathname.startsWith("/api/") &&
      !pathname.startsWith("/.well-known/")
    ) {
      pathname = pathname.replace(/\/+$/, "") || "/";
      needsRedirect = true;
    }

    // Normalize /index, /index.html, /index.php, /default.html, /home, and .html to clean canonical URLs in a single 301 hop
    const lowerPath = pathname.toLowerCase();
    if (
      lowerPath === "/index" ||
      lowerPath === "/index.html" ||
      lowerPath === "/index.htm" ||
      lowerPath === "/index.php" ||
      lowerPath === "/default.html" ||
      lowerPath === "/default.htm" ||
      lowerPath === "/home"
    ) {
      pathname = "/";
      needsRedirect = true;
    } else if (pathname.endsWith(".html") && pathname !== VERIFICATION_HTML) {
      pathname = pathname.slice(0, -5);
      needsRedirect = true;
    }

    // Normalize uppercase characters on extensionless page routes (preserve static assets, APIs, .well-known, and verification file)
    const isStaticOrApi =
      pathname.startsWith("/assets/") ||
      pathname.startsWith("/css/") ||
      pathname.startsWith("/js/") ||
      pathname.startsWith("/data/") ||
      pathname.startsWith("/api/") ||
      pathname.startsWith("/.well-known/") ||
      pathname === VERIFICATION_HTML;
    if (!isStaticOrApi && /[A-Z]/.test(pathname)) {
      pathname = pathname.toLowerCase();
      needsRedirect = true;
    }

    if (needsRedirect) {
      const target = new URL(url.toString());
      target.protocol = "https:";
      target.hostname = "prideworld.city";
      target.pathname = pathname;
      return Response.redirect(target.toString(), 301);
    }
  }

  const response = await context.next();

  // Prevent Google from indexing Cloudflare Pages *.pages.dev preview/mirror URLs
  if (isPagesDev) {
    const newHeaders = new Headers(response.headers);
    newHeaders.set("X-Robots-Tag", "noindex, nofollow");
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: newHeaders
    });
  }

  const contentType = response.headers.get("content-type") || "";
  if (isApex && response.status === 404) {
    const notFoundHeaders = new Headers(response.headers);
    notFoundHeaders.set("X-Robots-Tag", "noindex, nofollow");
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: notFoundHeaders
    });
  }

  if (
    isApex &&
    response.status === 200 &&
    contentType.includes("text/html") &&
    url.pathname !== VERIFICATION_HTML
  ) {
    const cleanPath = url.pathname === "/index.html" ? "/" : url.pathname;
    const newHeaders = new Headers(response.headers);

    // Authoritative HTTP Link canonical, feeds, sitemaps, AI grounding & Early Hints preload (set replaces _headers to avoid duplicates)
    newHeaders.set(
      "Link",
      [
        `<https://prideworld.city${cleanPath}>; rel="canonical"`,
        `</sitemap_index.xml>; rel="sitemap"; type="application/xml"`,
        `</feed.xml>; rel="alternate"; type="application/rss+xml"`,
        `</feed.json>; rel="alternate"; type="application/feed+json"`,
        `</llms.txt>; rel="alternate"; type="text/plain"`,
        `</ai-facts.json>; rel="alternate"; type="application/json"`,
        `</css/style.min.css?v=20261202f>; rel=preload; as=style`,
        `</js/analytics.min.js?v=20261203a>; rel=preload; as=script`,
        ...(cleanPath === "/" ? [`</css/masterplan.min.css?v=20261202f>; rel=preload; as=style`] : [])
      ].join(", ")
    );
    newHeaders.set("Speculation-Rules", '"/speculation.json"');
    newHeaders.set("Accept-CH", "DPR, Viewport-Width, Width");
    newHeaders.set("Vary", "Accept-Encoding");
    newHeaders.set("CDN-Cache-Control", "public, max-age=300, stale-while-revalidate=3600");
    newHeaders.set("Cloudflare-CDN-Cache-Control", "public, max-age=300, stale-while-revalidate=3600");
    newHeaders.set("Server-Timing", 'pwc-edge;desc="Cloudflare Edge HTMLRewriter";dur=1');
    newHeaders.set(
      "X-Robots-Tag",
      cleanPath === "/404" || cleanPath === "/leads-dashboard"
        ? "noindex, nofollow"
        : "all, index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"
    );
    newHeaders.set("X-Content-Type-Options", "nosniff");
    newHeaders.set("Referrer-Policy", "strict-origin-when-cross-origin");

    let hasOgSiteName = false;
    let hasFontsPreconnect = false;
    const transformed = new HTMLRewriter()
      .on("html", {
        element(el) {
          el.setAttribute("data-pwc-edge", "cloudflare-htmlrewriter");
          if (!el.getAttribute("lang")) {
            el.setAttribute("lang", "en");
          }
        }
      })
      .on('meta[property="og:site_name"]', {
        element(el) {
          hasOgSiteName = true;
          if (!el.getAttribute("content")) {
            el.setAttribute("content", "Pride World City");
          }
        }
      })
      .on('link[rel="preconnect"]', {
        element(el) {
          if ((el.getAttribute("href") || "").includes("fonts.googleapis.com")) {
            hasFontsPreconnect = true;
          }
        }
      })
      .on("head", {
        element(el) {
          el.append('<meta name="pwc-edge-ssr" content="cloudflare-htmlrewriter" />', { html: true });
        },
        end(end) {
          if (!hasOgSiteName) {
            end.before('<meta property="og:site_name" content="Pride World City" />', { html: true });
          }
          if (!hasFontsPreconnect) {
            end.before('<link rel="preconnect" href="https://fonts.googleapis.com" /><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />', { html: true });
          }
        }
      })
      .on("main", {
        element(el) {
          if (!el.getAttribute("id")) {
            el.setAttribute("id", "main-content");
          }
        }
      })
      .on("#pwcGeminiAnswer", {
        element(el) {
          if (!el.getAttribute("aria-live")) {
            el.setAttribute("aria-live", "polite");
          }
        }
      })
      .on('a[target="_blank"]', {
        element(el) {
          const rel = (el.getAttribute("rel") || "").split(/\s+/).filter(Boolean);
          if (!rel.includes("noopener")) rel.push("noopener");
          if (!rel.includes("noreferrer")) rel.push("noreferrer");
          el.setAttribute("rel", rel.join(" "));
        }
      })
      .on("img", {
        element(el) {
          if (!el.getAttribute("decoding")) {
            el.setAttribute("decoding", "async");
          }
          if (el.getAttribute("fetchpriority") === "high") {
            if (!el.getAttribute("loading")) el.setAttribute("loading", "eager");
          } else if (!el.getAttribute("loading")) {
            el.setAttribute("loading", "lazy");
          }
        }
      })
      .on("iframe", {
        element(el) {
          if (!el.getAttribute("loading")) {
            el.setAttribute("loading", "lazy");
          }
        }
      })
      .on("button", {
        element(el) {
          if (!el.getAttribute("type")) {
            el.setAttribute("type", "button");
          }
        }
      })
      .transform(
        new Response(response.body, {
          status: response.status,
          statusText: response.statusText,
          headers: newHeaders
        })
      );

    return transformed;
  }

  // Enforce single clean X-Robots-Tag on robots.txt and API endpoints (prevent duplicate _headers)
  if (isApex && (url.pathname === "/robots.txt" || url.pathname.startsWith("/api/"))) {
    const cleanHeaders = new Headers(response.headers);
    cleanHeaders.set("X-Robots-Tag", url.pathname === "/api/facts" ? "all, index, follow" : "noindex, nofollow");
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: cleanHeaders
    });
  }

  // Edge-hardened headers for Googlebot / AI Fetcher Feeds & Sitemaps
  if (
    isApex &&
    response.status === 200 &&
    (url.pathname === "/feed.xml" ||
      url.pathname === "/feed.json" ||
      url.pathname === "/google-shopping-feed.xml" ||
      url.pathname === "/sitemap.xml" ||
      url.pathname === "/sitemap_index.xml" ||
      url.pathname === "/news-sitemap.xml" ||
      url.pathname === "/image-sitemap.xml" ||
      url.pathname === "/video-sitemap.xml" ||
      url.pathname === "/llms.txt" ||
      url.pathname === "/llms-full.txt" ||
      url.pathname === "/ai-facts.json")
  ) {
    const feedHeaders = new Headers(response.headers);
    feedHeaders.set("Access-Control-Allow-Origin", "*");
    feedHeaders.set("X-Content-Type-Options", "nosniff");
    feedHeaders.set("Vary", "Accept-Encoding");
    feedHeaders.set("Server-Timing", 'pwc-edge-feed;desc="Cloudflare Edge Crawler Feed";dur=1');
    if (url.pathname.endsWith("sitemap.xml") || url.pathname === "/sitemap_index.xml") {
      feedHeaders.set("X-Robots-Tag", "noindex, follow");
    } else {
      feedHeaders.set("X-Robots-Tag", "all, index, follow");
    }
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: feedHeaders
    });
  }

  return response;
}
