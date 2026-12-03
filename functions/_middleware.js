/**
 * Cloudflare Pages Edge Middleware
 * - Enforces canonical apex domain: www.prideworld.city -> https://prideworld.city (301)
 * - Enforces HTTPS on prideworld.city (301)
 * - Normalizes trailing slashes & .html extensions in a single 301 hop (preserving query strings)
 * - Adds X-Robots-Tag: noindex, nofollow on *.pages.dev preview/staging deployments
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

    // Normalize .html and /index to clean canonical URLs in a single hop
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

  // Emit authoritative HTTP Link canonical header on 200 HTML responses (strips query params)
  const contentType = response.headers.get("content-type") || "";
  if (isApex && response.status === 200 && contentType.includes("text/html") && url.pathname !== VERIFICATION_HTML) {
    const newHeaders = new Headers(response.headers);
    const cleanPath = url.pathname === "/index.html" ? "/" : url.pathname;
    newHeaders.set("Link", `<https://prideworld.city${cleanPath}>; rel="canonical"`);
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers: newHeaders
    });
  }

  return response;
}
