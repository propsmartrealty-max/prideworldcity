import test from "node:test";
import assert from "node:assert/strict";
import { onRequest } from "../functions/_middleware.js";

// Minimal HTMLRewriter stub for Node test environment
if (typeof globalThis.HTMLRewriter === "undefined") {
  globalThis.HTMLRewriter = class {
    on() {
      return this;
    }
    transform(res) {
      return res;
    }
  };
}

function makeCtx(url, { status = 200, contentType = "text/html; charset=utf-8", headers = {} } = {}) {
  return {
    request: new Request(url),
    async next() {
      const h = new Headers({ "content-type": contentType, ...headers });
      return new Response("<html><head></head><body><h1>Test</h1></body></html>", { status, headers: h });
    }
  };
}

test("301 redirects www to apex", async () => {
  const res = await onRequest(makeCtx("https://www.prideworld.city/valencia"));
  assert.equal(res.status, 301);
  assert.equal(res.headers.get("location"), "https://prideworld.city/valencia");
});

test("301 strips .html, trailing slash, duplicate slashes, and uppercase on page routes", async () => {
  const cases = [
    ["https://prideworld.city/valencia.html", "https://prideworld.city/valencia"],
    ["https://prideworld.city/Valencia/", "https://prideworld.city/valencia"],
    ["https://prideworld.city//valencia", "https://prideworld.city/valencia"],
    ["https://prideworld.city/index.php", "https://prideworld.city/"]
  ];
  for (const [input, expected] of cases) {
    const res = await onRequest(makeCtx(input));
    assert.equal(res.status, 301, `Expected 301 for ${input}`);
    assert.equal(res.headers.get("location"), expected);
  }
});

test("Preserves mixed-case static asset URLs without 301 lowercasing", async () => {
  const res = await onRequest(
    makeCtx("https://prideworld.city/assets/images/Miami-Final-Cam_10-Amenity-1.webp", {
      contentType: "image/webp"
    })
  );
  assert.equal(res.status, 200);
});

test("Enforces noindex, nofollow on *.pages.dev previews and 404 responses", async () => {
  const preview = await onRequest(makeCtx("https://abc.prideworldcity.pages.dev/"));
  assert.equal(preview.headers.get("x-robots-tag"), "noindex, nofollow");

  const notFound = await onRequest(makeCtx("https://prideworld.city/missing", { status: 404 }));
  assert.equal(notFound.headers.get("x-robots-tag"), "noindex, nofollow");
});

test("Enforces single clean X-Robots-Tag on robots.txt and /api/* endpoints", async () => {
  const robots = await onRequest(
    makeCtx("https://prideworld.city/robots.txt", {
      contentType: "text/plain; charset=utf-8",
      headers: { "x-robots-tag": "all, index, follow" }
    })
  );
  assert.equal(robots.headers.get("x-robots-tag"), "noindex, nofollow");

  const facts = await onRequest(
    makeCtx("https://prideworld.city/api/facts", { contentType: "application/json" })
  );
  assert.equal(facts.headers.get("x-robots-tag"), "all, index, follow");
});

test("Sets authoritative Link canonical without duplicates on 200 HTML", async () => {
  const res = await onRequest(
    makeCtx("https://prideworld.city/valencia?utm_source=google", {
      headers: { link: '</llms.txt>; rel="alternate"' }
    })
  );
  assert.equal(res.status, 200);
  const link = res.headers.get("link") || "";
  assert.ok(link.includes('<https://prideworld.city/valencia>; rel="canonical"'));
  assert.equal(link.match(/rel="sitemap"/g)?.length, 1);
  assert.equal(
    res.headers.get("x-robots-tag"),
    "all, index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1"
  );
  assert.equal(
    res.headers.get("cdn-cache-control"),
    "public, max-age=300, stale-while-revalidate=3600"
  );
});
