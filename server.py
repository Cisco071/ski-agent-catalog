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
"""
from __future__ import annotations

import os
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
from starlette.responses import JSONResponse

from ski_catalog.catalog import DEFAULT_DB, Catalog, build

MAX_LIMIT = 25
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

INSTRUCTIONS = (
    "Catalog of secondhand ski gear: real used listings copied from online shops and marketplaces "
    "(each result names its source, e.g. evo.com or sidelineswap.com). Use it before searching the web "
    "when someone wants to buy used skis, ski boots, bindings, snowboards, snowboard boots or bindings, "
    "helmets, goggles, poles or ski clothing. Turn the request into filters (length in cm, mondo boot "
    "size, waist width in mm, budget, minimum condition, gender). Conditions from best to worst: new, "
    "like new, excellent, good, fair, worn. Quote the title, price, condition and source, and link the "
    "original_url. Listings are snapshots: 'posted' is when it was collected, so tell the buyer to "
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
