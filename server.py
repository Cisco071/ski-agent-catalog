"""MCP server that lets Claude (or any MCP-capable agent) search the secondhand ski catalog
instead of browsing the web. Every tool only reads the catalog.

Run locally (stdio, for Claude Desktop / Claude Code):
    python server.py

Run as a hosted connector (MCP Streamable HTTP at /mcp, health check at /health):
    TRANSPORT=http PORT=8000 python server.py

Environment:
    TRANSPORT       stdio (default) or http
    HOST, PORT      where the HTTP server listens (default 127.0.0.1:8000; use HOST=0.0.0.0 in a container)
    CATALOG_DB      catalog database to open read-only (default catalog.db)
    RATE_LIMIT      requests per minute per client IP in HTTP mode (default 60)
    CLIENT_IP_HEADER  header holding the real client IP, set by a trusted proxy that overwrites
                    any value the caller sends (on Render: cf-connecting-ip). Never X-Forwarded-For,
                    whose first entry the caller controls.
    ALLOWED_HOSTS   optional comma-separated Host values to accept (DNS-rebinding protection)
    PUBLIC_URL      the address people use to reach the server, shown on the landing page at /
                    (on Render, RENDER_EXTERNAL_URL is used automatically)
"""
from __future__ import annotations

import html
import os
import re
import time
from collections import deque
from pathlib import Path
from typing import Optional

try:  # mcp >= 2.0
    from mcp.server.mcpserver import MCPServer as _Server
    from mcp.server.mcpserver.exceptions import ToolError
    MCP_V2 = True
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server
    from mcp.server.fastmcp.exceptions import ToolError
    MCP_V2 = False
from mcp.types import ToolAnnotations
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

from ski_catalog.catalog import DEFAULT_DB, Catalog, build

MAX_LIMIT = 25
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

INSTRUCTIONS = (
    "Catalog of secondhand ski gear: real used listings copied from online shops and marketplaces "
    "(each result names its source, e.g. evo.com or sidelineswap.com). Use it before searching the web "
    "when someone wants to buy used skis, ski boots, bindings, snowboards, snowboard boots or bindings, "
    "helmets, goggles, poles or ski clothing. Turn the request into filters (length in cm, mondo boot "
    "size, waist width in mm, budget, minimum condition, gender). Conditions from best to worst: new, "
    "like new, excellent, good, fair, worn. 'source_condition' is the source's own label (SidelineSwap: "
    "New or Used; evo: its grade); when 'condition' is missing and source_condition is Used, say the item "
    "is used with no grade given, and offer it to someone asking for good or better only with that "
    "caveat. Quote the title, price, condition and source, and link the "
    "original_url. Listings are snapshots: 'collected' is when the catalog copied it ('posted' is when "
    "the seller listed it), so tell the buyer to "
    "confirm on the original page. If an item has sold, offer the alternatives returned. Listings whose "
    "source is 'synthetic' are made-up examples, not items for sale."
)

mcp = _Server("ski-agent-catalog", instructions=INSTRUCTIONS)


def _open_catalog() -> Catalog:
    db = Path(os.environ.get("CATALOG_DB", DEFAULT_DB))
    if not db.exists() and os.environ.get("TRANSPORT", "stdio") != "http":
        build(db_path=db)  # local convenience; a hosted server must ship a catalog built at deploy time
    return Catalog(db, read_only=True)


catalog = _open_catalog()


@mcp.tool(annotations=READ_ONLY)
def search_catalog(query: str = "", category: Optional[str] = None, brand: Optional[str] = None,
                   min_length_cm: Optional[float] = None, max_length_cm: Optional[float] = None,
                   boot_size_mondo: Optional[float] = None, min_waist_mm: Optional[float] = None,
                   max_waist_mm: Optional[float] = None, max_price: Optional[float] = None,
                   min_condition: Optional[str] = None, gender: Optional[str] = None,
                   include_sold: bool = False, limit: int = 10) -> dict:
    """Search available secondhand ski gear.

    category: skis, ski boots, bindings, snowboards, snowboard boots, snowboard bindings,
        helmets, goggles, poles, outerwear.
    min_condition: new, like new, excellent, good, fair or worn (returns that or better).
    gender: womens, mens or kids (unisex items are included for womens and mens).
    query: optional free-text words such as a model name ("Mantra", "QST").
    limit: at most 25 results.
    """
    try:
        return catalog.search(query=query, category=category, brand=brand, min_length_cm=min_length_cm,
                              max_length_cm=max_length_cm, boot_size_mondo=boot_size_mondo,
                              min_waist_mm=min_waist_mm, max_waist_mm=max_waist_mm, max_price=max_price,
                              min_condition=min_condition, gender=gender, include_sold=include_sold,
                              limit=max(1, min(int(limit), MAX_LIMIT)))
    except ValueError as err:
        raise ToolError(str(err)) from None


@mcp.tool(annotations=READ_ONLY)
def get_listing(listing_id: str) -> dict:
    """Full details for one listing: structured fields, FAQs, source, original link and status.
    If it has sold, returns its stable category page and live alternatives instead."""
    return catalog.get(listing_id[:40])


@mcp.tool(annotations=READ_ONLY)
def browse_category(page: str) -> dict:
    """Open a stable category page such as /c/skis/160-169cm/all-mountain or /c/ski-boots/mondo-27.
    Lists the items currently available on it."""
    return catalog.category_page(page[:200])


@mcp.tool(annotations=READ_ONLY)
def list_category_pages() -> dict:
    """All category pages with live items, to see what the catalog covers."""
    return catalog.categories()


@mcp.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    return JSONResponse({"status": "ok", **catalog.count()})


# ---- Landing page: what a person sees when they open the server's address in a browser ----

_LOCAL_HOSTS = {"localhost", "127.0.0.1", "[::1]"}
_HOST_RE = re.compile(r"^(\[[0-9a-fA-F:]+\]|[A-Za-z0-9.-]+)(:\d{1,5})?$")


def public_base(host_header: str) -> str:
    """The base URL to show people. A configured URL wins; otherwise the Host header,
    but only if it looks like a host name (it comes from the caller)."""
    configured = os.environ.get("PUBLIC_URL") or os.environ.get("RENDER_EXTERNAL_URL")
    if configured:
        return configured.rstrip("/")
    host = host_header if _HOST_RE.match(host_header or "") else "localhost"
    name = host.rsplit(":", 1)[0] if not host.startswith("[") else host.split("]")[0] + "]"
    return f"{'http' if name in _LOCAL_HOSTS else 'https'}://{host}"


_CATEGORY_NAMES = {"skis": "Skis", "ski boots": "Ski boots", "bindings": "Ski bindings", "snowboards": "Snowboards",
                   "snowboard boots": "Snowboard boots", "snowboard bindings": "Snowboard bindings",
                   "helmets": "Helmets", "goggles": "Goggles", "poles": "Poles", "outerwear": "Ski clothing"}

# Each example on the landing page, with the search it should lead to. A test checks every one
# finds at least one real listing, so the page never promises what the catalog does not have.
EXAMPLES = [
    ("Find me used all-mountain skis around 160 cm, under $400.",
     dict(category="skis", min_length_cm=155, max_length_cm=165, max_price=400)),
    ("I wear a 26.5 ski boot. Anything in good shape or better?",
     dict(category="ski boots", boot_size_mondo=26.5, min_condition="good")),
    ("Skis for my kid, about 135 cm.",
     dict(category="skis", min_length_cm=130, max_length_cm=140, gender="kids")),
]

_MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def date_range(lo: str | None, hi: str | None) -> str:
    """'2026-12-16', '2026-12-17' -> 'Dec 16–17, 2026'."""
    if not lo or not hi:
        return "date unknown"
    (y1, m1, d1), (y2, m2, d2) = ([int(x) for x in v[:10].split("-")] for v in (lo, hi))
    if (y1, m1, d1) == (y2, m2, d2):
        return f"{_MONTHS[m1 - 1]} {d1}, {y1}"
    if (y1, m1) == (y2, m2):
        return f"{_MONTHS[m1 - 1]} {d1}–{d2}, {y1}"
    if y1 == y2:
        return f"{_MONTHS[m1 - 1]} {d1} – {_MONTHS[m2 - 1]} {d2}, {y1}"
    return f"{_MONTHS[m1 - 1]} {d1}, {y1} – {_MONTHS[m2 - 1]} {d2}, {y2}"

_PAGE_CSS = """
:root{--ink:#14202b;--muted:#5b6b78;--line:#dfe6ec;--bg:#f6f9fb;--card:#fff;--accent:#0b5cad;--accent-bg:#e8f1fb}
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
main{max-width:760px;margin:0 auto;padding:48px 20px 64px}
h1{font-size:2rem;line-height:1.2;margin:0 0 8px}h2{font-size:1.15rem;margin:40px 0 12px}
.lede{color:var(--muted);font-size:1.1rem;margin:0 0 16px}.stats{color:var(--muted);font-size:.95rem}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;margin:12px 0}
.url{display:flex;gap:8px;align-items:center}.url code{flex:1;min-width:0;font-size:1rem;padding:10px 12px;background:var(--accent-bg);border-radius:8px;white-space:normal;word-break:break-all}
button{font:inherit;border:1px solid var(--accent);background:var(--accent);color:#fff;border-radius:8px;padding:9px 14px;cursor:pointer}
h3{font-size:1rem;margin:0 0 6px}ol{margin:6px 0 0;padding-left:20px}li{margin:3px 0}
pre{background:#14202b;color:#e8eef3;padding:12px;border-radius:8px;white-space:pre-wrap;word-break:break-all;font-size:.9rem;margin:8px 0 0}
.ask{font-style:italic;margin:6px 0;padding-left:12px;border-left:3px solid var(--accent)}
table{width:100%;border-collapse:collapse}td{padding:6px 0;border-bottom:1px solid var(--line)}td.n{text-align:right;color:var(--muted)}
.fine li{color:var(--muted)}footer{margin-top:48px;color:var(--muted);font-size:.85rem}
"""


def landing_html(base: str, overview: dict, counts: dict) -> str:
    e = html.escape
    url = e(f"{base}/mcp")
    sources = ", ".join(e(s) for s in overview["sources"])
    rows = "".join(f"<tr><td>{e(_CATEGORY_NAMES.get(c, c.capitalize()))}</td><td class=n>{n}</td></tr>"
                   for c, n in overview["categories"].items())
    asks = "".join(f'<p class=ask>"{e(q)}"</p>' for q, _ in EXAMPLES)
    when = e(date_range(overview["collected_from"], overview["collected_to"]))
    return f"""<!DOCTYPE html>
<html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Secondhand Ski Catalog for AI assistants</title><style>{_PAGE_CSS}</style></head>
<body><main>
<h1>Secondhand ski gear your AI assistant can search</h1>
<p class=lede>Connect this catalog to Claude or another AI assistant, then ask for used ski gear the way you would ask a friend. It answers with real listings, sizes, condition, price and a link to buy.</p>
<p class=stats>{counts["in_stock"]} listings available &middot; from {sources} &middot; collected {when}</p>

<h2>1. Copy the connector address</h2>
<div class="card url"><code id=u>{url}</code><button type=button onclick="navigator.clipboard.writeText(document.getElementById('u').textContent);this.textContent='Copied'">Copy</button></div>

<h2>2. Add it to your assistant</h2>
<div class=card><h3>Claude (web and desktop app)</h3><ol>
<li>Open <b>Customize &rarr; Connectors</b>, click <b>+ Add</b> and choose <b>Add custom connector</b>.</li>
<li>Name it <b>Ski catalog</b> and paste the address above, including <code>/mcp</code>. No sign-in is needed.</li>
<li>In a new chat, turn the connector on from the tools menu.</li></ol>
<p style="margin:8px 0 0;color:var(--muted);font-size:.9rem">Custom connectors need a Pro or Max plan. On Team or Enterprise, an owner adds it under Organization settings &rarr; Connectors.</p></div>
<div class=card><h3>Claude Code</h3><pre>claude mcp add --transport http ski-catalog {url}</pre></div>
<div class=card><h3>Other AI apps</h3><p style="margin:0">Any app that supports remote MCP servers (for example Cursor, VS Code, or ChatGPT in developer mode): add a server with the address above, transport <b>Streamable HTTP</b>, no authentication.</p></div>

<h2>3. Ask</h2>{asks}

<h2>What is in the catalog now</h2>
<div class=card><table>{rows}</table></div>

<h2>Good to know</h2>
<ul class=fine>
<li>The catalog is read-only: assistants can search it, nothing can be bought, changed or posted through it.</li>
<li>Listings are snapshots copied by hand from the shops named above. Always confirm price and availability on the original listing before buying.</li>
<li>No accounts and no personal data: only product facts (name, size, condition, price, link, source, date).</li>
<li>It is small for now ({counts["in_stock"]} listings). When nothing fits, your assistant should say so rather than guess.</li>
<li>Limit: 60 requests a minute per person.</li>
</ul>
<footer>A UC Berkeley Haas MBA independent study (MBA 293). Machine-readable status: <a href="/health">/health</a>.</footer>
</main></body></html>"""


@mcp.custom_route("/", methods=["GET"])
async def landing(request: Request) -> HTMLResponse:
    page = landing_html(public_base(request.headers.get("host", "")), catalog.overview(), catalog.count())
    return HTMLResponse(page, headers={"Content-Security-Policy":
                                       "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'"})


class RateLimit:
    """Per-IP sliding-window rate limit for the HTTP server (pure ASGI, so lifespan passes through)."""

    def __init__(self, app, per_minute: int = 60, client_ip_header: str | None = None, exempt=("/health",)):
        self.app, self.per_minute, self.exempt = app, per_minute, set(exempt)
        self.header = client_ip_header.lower().encode("latin-1") if client_ip_header else None
        self.hits: dict[str, deque] = {}

    def _ip(self, scope) -> str:
        if self.header:
            for k, v in scope.get("headers", []):
                if k == self.header and v.strip():
                    return v.decode("latin-1").strip()[:64]
        client = scope.get("client")
        return client[0] if client else "unknown"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("path") in self.exempt:
            return await self.app(scope, receive, send)
        now = time.monotonic()
        if len(self.hits) > 10_000:  # forget idle clients so memory stays bounded
            self.hits = {ip: q for ip, q in self.hits.items() if q and now - q[-1] < 60}
        q = self.hits.setdefault(self._ip(scope), deque())
        while q and now - q[0] >= 60:
            q.popleft()
        if len(q) >= self.per_minute:
            retry = max(1, int(60 - (now - q[0])) + 1)
            response = JSONResponse({"error": f"Rate limit: at most {self.per_minute} requests a minute. "
                                              f"Try again in {retry} s."},
                                    status_code=429, headers={"Retry-After": str(retry)})
            return await response(scope, receive, send)
        q.append(now)
        return await self.app(scope, receive, send)


def http_app():
    """The Starlette app for Streamable HTTP at /mcp, wrapped in the rate limiter."""
    host = os.environ.get("HOST", "127.0.0.1")
    allowed = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]
    security = None
    if allowed:
        from mcp.server.transport_security import TransportSecuritySettings
        security = TransportSecuritySettings(enable_dns_rebinding_protection=True, allowed_hosts=allowed,
                                             allowed_origins=[f"https://{h}" for h in allowed])
    if MCP_V2:
        app = mcp.streamable_http_app(streamable_http_path="/mcp", stateless_http=True, json_response=True,
                                      transport_security=security, host=host)
    else:
        mcp.settings.streamable_http_path = "/mcp"
        mcp.settings.stateless_http = True
        mcp.settings.json_response = True
        if security is not None and hasattr(mcp.settings, "transport_security"):
            mcp.settings.transport_security = security
        app = mcp.streamable_http_app()
    return RateLimit(app, per_minute=int(os.environ.get("RATE_LIMIT", "60")),
                     client_ip_header=os.environ.get("CLIENT_IP_HEADER") or None)


if __name__ == "__main__":
    if os.environ.get("TRANSPORT", "stdio") == "http":
        import uvicorn
        uvicorn.run(http_app(), host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8000")),
                    proxy_headers=False, log_level="info")
    else:
        mcp.run()
