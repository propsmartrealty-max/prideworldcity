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

    // Normalize .html to clean canonical URLs in a single hop
    if (pathname.endsWith(".html") && pathname !== VERIFICATION_HTML) {
      pathname = pathname === "/index.html" ? "/" : pathname.slice(0, -5);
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

  return response;
}
