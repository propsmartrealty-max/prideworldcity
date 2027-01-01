/**
 * Cloudflare Pages Function: GET /api/leads
 * Authenticated Leads CRM Reader (D1 Database: prideworldcity-leads-db)
 * Requires Authorization: Bearer <INDEXING_SECRET> or X-Admin-Secret header.
 */

const BASE_HEADERS = {
  "Cache-Control": "private, no-store, max-age=0",
  "X-Robots-Tag": "noindex, nofollow",
  "X-Content-Type-Options": "nosniff"
};

function csvEscape(val) {
  const s = String(val ?? "");
  return `"${s.replace(/"/g, '""')}"`;
}

export async function onRequestGet(context) {
  const { request, env } = context;
  const expected = env && env.INDEXING_SECRET;
  const auth = request.headers.get("Authorization") || "";
  const token = auth.startsWith("Bearer ") ? auth.slice(7).trim() : (request.headers.get("X-Admin-Secret") || "").trim();

  if (!expected || token !== expected) {
    return new Response(JSON.stringify({ ok: false, error: "Unauthorized" }), {
      status: 401,
      headers: { ...BASE_HEADERS, "Content-Type": "application/json; charset=utf-8" }
    });
  }

  if (!env || !env.DB) {
    return new Response(JSON.stringify({ ok: false, error: "D1 database not bound" }), {
      status: 503,
      headers: { ...BASE_HEADERS, "Content-Type": "application/json; charset=utf-8" }
    });
  }

  const url = new URL(request.url);
  const limit = Math.min(Math.max(parseInt(url.searchParams.get("limit") || "100", 10) || 100, 1), 500);
  const cluster = (url.searchParams.get("cluster") || "").trim();
  const q = (url.searchParams.get("q") || "").trim();
  const format = (url.searchParams.get("format") || "json").toLowerCase();

  let sql = "SELECT id, reference_id, created_at, name, phone, email, cluster, typology, budget, preferred_date, source, country, city FROM leads";
  const where = [];
  const binds = [];

  if (cluster) {
    where.push("LOWER(cluster) = LOWER(?)");
    binds.push(cluster);
  }
  if (q) {
    where.push("(LOWER(name) LIKE LOWER(?) OR LOWER(phone) LIKE LOWER(?) OR LOWER(email) LIKE LOWER(?) OR LOWER(reference_id) LIKE LOWER(?))");
    const like = `%${q}%`;
    binds.push(like, like, like, like);
  }
  if (where.length) {
    sql += " WHERE " + where.join(" AND ");
  }
  sql += " ORDER BY id DESC LIMIT ?";
  binds.push(limit);

  const stmt = env.DB.prepare(sql).bind(...binds);
  const result = await stmt.all();
  const rows = (result && result.results) || [];

  if (format === "csv") {
    const headers = ["id", "reference_id", "created_at", "name", "phone", "email", "cluster", "typology", "budget", "preferred_date", "source", "country", "city"];
    const lines = [headers.join(",")];
    for (const r of rows) {
      lines.push(headers.map((h) => csvEscape(r[h])).join(","));
    }
    return new Response(lines.join("\n") + "\n", {
      status: 200,
      headers: {
        ...BASE_HEADERS,
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": 'attachment; filename="prideworldcity-leads.csv"'
      }
    });
  }

  return new Response(
    JSON.stringify({
      ok: true,
      count: rows.length,
      leads: rows
    }),
    {
      status: 200,
      headers: { ...BASE_HEADERS, "Content-Type": "application/json; charset=utf-8" }
    }
  );
}
