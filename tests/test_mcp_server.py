"""Starts server.py as a real MCP server over stdio, the same way Claude Desktop does,
and calls its tools through an MCP client."""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent


def _payload(result):
    if getattr(result, "structuredContent", None):
        return result.structuredContent
    return json.loads(result.content[0].text)


async def _run():
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "server.py")], cwd=str(ROOT))
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = {t.name for t in (await session.list_tools()).tools}
            search = _payload(await session.call_tool(
                "search_catalog", {"category": "ski boots", "boot_size_mondo": 27.5}))
            sold = _payload(await session.call_tool("get_listing", {"listing_id": "L023"}))
            return tools, search, sold


def test_server_exposes_tools_over_mcp():
    tools, search, sold = asyncio.run(_run())
    assert {"search_catalog", "get_listing", "browse_category", "list_category_pages"} <= tools
    assert [r["id"] for r in search["results"]] == ["L008"]
    assert sold["redirect_to"] == "/c/helmets"
