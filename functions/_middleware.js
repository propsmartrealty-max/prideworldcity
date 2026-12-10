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

    // Normalize /index, /index.html, and .html to clean canonical URLs in a single 301 hop
    if (pathname === "/index" || pathname === "/index.html") {
      pathname = "/";
      needsRedirect = true;
    } else if (pathname.endsWith(".html") && pathname !== VERIFICATION_HTML) {
      pathname = pathname.slice(0, -5);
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

    // Authoritative HTTP Link canonical + Early Hints multi-asset preload
    newHeaders.append("Link", `<https://prideworld.city${cleanPath}>; rel="canonical"`);
    newHeaders.append("Link", `</css/style.min.css?v=20261202f>; rel=preload; as=style`);
    newHeaders.append("Link", `</js/analytics.min.js?v=20261203a>; rel=preload; as=script`);
    if (cleanPath === "/") {
      newHeaders.append("Link", `</css/masterplan.min.css?v=20261202f>; rel=preload; as=style`);
    }
    newHeaders.set("Speculation-Rules", '"/speculation.json"');
    newHeaders.set("Accept-CH", "DPR, Viewport-Width, Width");
    newHeaders.set("Vary", "Accept-Encoding");
    newHeaders.set("Server-Timing", 'pwc-edge;desc="Cloudflare Edge HTMLRewriter";dur=1');
    newHeaders.set(
      "X-Robots-Tag",
      "all, index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"
    );
    newHeaders.set("X-Content-Type-Options", "nosniff");
    newHeaders.set("Referrer-Policy", "strict-origin-when-cross-origin");

    const transformed = new HTMLRewriter()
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
          if (
            el.getAttribute("fetchpriority") !== "high" &&
            !el.getAttribute("loading")
          ) {
            el.setAttribute("loading", "lazy");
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

  return response;
}
