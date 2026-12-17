"""MCP server that lets Claude (or any MCP-capable agent) search the secondhand ski catalog
instead of browsing the web.

Run:  python server.py        (stdio transport, for Claude Desktop / Claude Code)
"""
from __future__ import annotations

from typing import Optional

try:  # mcp >= 2.0
    from mcp.server.mcpserver import MCPServer as _Server
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server

from ski_catalog.catalog import Catalog

INSTRUCTIONS = (
    "Catalog of secondhand ski gear for sale in Northern California and Nevada. Use it before "
    "searching the web when someone wants to buy used skis, boots, bindings, snowboards, snowboard boots and bindings, helmets, "
    "goggles, poles or ski clothing. Turn the request into filters (length in cm, mondo boot size, "
    "waist width in mm, budget, minimum condition, gender). Conditions from best to worst: new, "
    "like new, excellent, good, fair, worn. Quote the listing title, price, condition and pickup "
    "location, and link the listing url. If an item has sold, offer the alternatives returned."
)

mcp = _Server("ski-agent-catalog", instructions=INSTRUCTIONS)
catalog = Catalog()


@mcp.tool()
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
    """
    return catalog.search(query=query, category=category, brand=brand, min_length_cm=min_length_cm,
                          max_length_cm=max_length_cm, boot_size_mondo=boot_size_mondo,
                          min_waist_mm=min_waist_mm, max_waist_mm=max_waist_mm, max_price=max_price,
                          min_condition=min_condition, gender=gender, include_sold=include_sold,
                          limit=limit)


@mcp.tool()
def get_listing(listing_id: str) -> dict:
    """Full details for one listing: structured fields, FAQs, pickup location and status.
    If it has sold, returns its stable category page and live alternatives instead."""
    return catalog.get(listing_id)


@mcp.tool()
def browse_category(page: str) -> dict:
    """Open a stable category page such as /c/skis/170-179cm/all-mountain or /c/ski-boots/mondo-27.
    Lists the items currently available on it."""
    return catalog.category_page(page)


@mcp.tool()
def list_category_pages() -> dict:
    """All category pages with live items, to see what the catalog covers."""
    return catalog.categories()


if __name__ == "__main__":
    mcp.run()
