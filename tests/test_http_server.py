"""Starts server.py in Streamable HTTP mode (TRANSPORT=http), the way a hosted connector runs,
and talks to it with the MCP client over HTTP. Also unit-tests the per-IP rate limiter."""
import asyncio
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

from ski_catalog.catalog import build

ROOT = Path(__file__).resolve().parent.parent

try:  # mcp >= 2.0
    from mcp.client.streamable_http import streamable_http_client as _http_client
except ImportError:  # mcp 1.x
    from mcp.client.streamable_http import streamablehttp_client as _http_client
from mcp import ClientSession


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "catalog.db"
    build(db_path=db)
    port = _free_port()
    env = {**os.environ, "TRANSPORT": "http", "PORT": str(port), "HOST": "127.0.0.1", "CATALOG_DB": str(db)}
    proc = subprocess.Popen([sys.executable, str(ROOT / "server.py")], cwd=ROOT, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(base + "/health", timeout=0.5)
            break
        except OSError:
            if proc.poll() is not None:
                raise RuntimeError(proc.stdout.read().decode())
            time.sleep(0.1)
    yield base
    proc.terminate()
    proc.wait(timeout=10)


def test_landing_page_served_at_root(server):
    with urllib.request.urlopen(server + "/", timeout=5) as r:
        assert r.status == 200
        assert r.headers["Content-Type"].startswith("text/html")
        page = r.read().decode()
    assert f"{server}/mcp" in page
    assert "claude mcp add" in page


def _payload(result):
    if getattr(result, "structuredContent", None) or getattr(result, "structured_content", None):
        return getattr(result, "structuredContent", None) or result.structured_content
    return json.loads(result.content[0].text)


def _is_error(result):
    return bool(getattr(result, "isError", None) or getattr(result, "is_error", None))


def _hint(tool):
    a = tool.annotations
    return getattr(a, "readOnlyHint", None) if hasattr(a, "readOnlyHint") else a.read_only_hint


async def _session_run(url):
    async with _http_client(url) as streams:
        read, write = streams[0], streams[1]
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            search = await session.call_tool("search_catalog", {"category": "ski boots", "boot_size_mondo": 27.5})
            big = await session.call_tool("search_catalog", {"limit": 500})
            bad = await session.call_tool("search_catalog", {"min_condition": "mint"})
            return tools, search, big, bad


def test_health_reports_listing_count(server):
    body = json.loads(urllib.request.urlopen(server + "/health").read())
    assert body == {"status": "ok", "listings": 30, "in_stock": 28}


def test_mcp_over_streamable_http(server):
    tools, search, big, bad = asyncio.run(_session_run(server + "/mcp"))
    names = {t.name for t in tools}
    assert names == {"search_catalog", "get_listing", "browse_category", "list_category_pages"}
    assert all(_hint(t) is True for t in tools), "every tool must be annotated read-only"
    assert [r["id"] for r in _payload(search)["results"]] == ["L008"]
    assert _payload(big)["count"] == 25, "limit is clamped to 25"
    assert _is_error(bad) and "min_condition" in bad.content[0].text and "like new" in bad.content[0].text


# --- rate limiter (unit test, no network) -------------------------------------------------

def _load_server_module(monkeypatch, tmp_path):
    db = tmp_path / "catalog.db"
    build(db_path=db)
    monkeypatch.setenv("CATALOG_DB", str(db))
    import importlib.util
    spec = importlib.util.spec_from_file_location("ski_server", ROOT / "server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _call(app, path="/mcp", client=("1.2.3.4", 1), headers=()):
    sent = []

    async def receive():
        return {"type": "http.request", "body": b""}

    async def send(msg):
        sent.append(msg)

    scope = {"type": "http", "path": path, "method": "POST", "client": client, "headers": list(headers)}
    asyncio.run(app(scope, receive, send))
    return next(m["status"] for m in sent if m["type"] == "http.response.start")


async def _ok_app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


def test_rate_limit_per_ip(monkeypatch, tmp_path):
    srv = _load_server_module(monkeypatch, tmp_path)
    app = srv.RateLimit(_ok_app, per_minute=3)
    assert [_call(app) for _ in range(4)] == [200, 200, 200, 429]
    assert _call(app, client=("5.6.7.8", 1)) == 200, "other IPs are not affected"
    assert _call(app, path="/health") == 200, "health checks are never limited"


def test_rate_limit_ignores_spoofable_x_forwarded_for(monkeypatch, tmp_path):
    # Render's proxy appends to X-Forwarded-For, so its first entry is whatever the caller sent.
    srv = _load_server_module(monkeypatch, tmp_path)
    app = srv.RateLimit(_ok_app, per_minute=1, client_ip_header="cf-connecting-ip")
    assert _call(app, headers=[(b"x-forwarded-for", b"1.1.1.1")]) == 200
    assert _call(app, headers=[(b"x-forwarded-for", b"2.2.2.2")]) == 429, "a new spoofed XFF must not reset the limit"


def test_rate_limit_uses_the_named_proxy_header(monkeypatch, tmp_path):
    srv = _load_server_module(monkeypatch, tmp_path)
    app = srv.RateLimit(_ok_app, per_minute=1, client_ip_header="cf-connecting-ip")
    cf = lambda ip: [(b"cf-connecting-ip", ip)]
    assert [_call(app, headers=cf(b"9.9.9.9")) for _ in range(2)] == [200, 429]
    assert _call(app, headers=cf(b"8.8.8.8")) == 200, "each real client gets its own limit"
    plain = srv.RateLimit(_ok_app, per_minute=1)
    assert _call(plain, headers=cf(b"9.9.9.9")) == 200
    assert _call(plain, headers=cf(b"8.8.8.8")) == 429, "without the setting, the header is ignored"
