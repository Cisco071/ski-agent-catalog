"""The landing page at / is how a new person finds out what the catalog is and how to
connect their AI assistant to it. These tests cover the pieces without starting a server;
tests/test_http_server.py checks the page on a running server."""
import os
import tempfile
from pathlib import Path

import pytest

from ski_catalog.catalog import Catalog, build_real

# importing server opens a catalog; keep it out of the repo
os.environ.setdefault("CATALOG_DB", str(Path(tempfile.mkdtemp()) / "catalog.db"))
import server  # noqa: E402


@pytest.fixture(scope="module")
def real_catalog(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "catalog.db"
    build_real(db_path=db)
    return Catalog(db, read_only=True)


def test_overview_counts_live_items_by_category_and_source(real_catalog):
    o = real_catalog.overview()
    assert sum(o["categories"].values()) == real_catalog.count()["in_stock"]
    assert {"evo.com", "sidelineswap.com"} <= set(o["sources"])
    assert "synthetic" not in o["sources"]
    assert o["collected_from"] <= o["collected_to"]


def test_public_url_prefers_configured_url(monkeypatch):
    monkeypatch.setenv("PUBLIC_URL", "https://ski.example.org/")
    assert server.public_base("evil.example") == "https://ski.example.org"


def test_public_url_uses_render_external_url(monkeypatch):
    monkeypatch.delenv("PUBLIC_URL", raising=False)
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://ski-catalog.onrender.com")
    assert server.public_base("whatever") == "https://ski-catalog.onrender.com"


@pytest.mark.parametrize("host, expected", [
    ("127.0.0.1:8000", "http://127.0.0.1:8000"),
    ("localhost:8000", "http://localhost:8000"),
    ("ski.example.org", "https://ski.example.org"),
    ("<script>alert(1)</script>", "http://localhost"),
    ("", "http://localhost"),
])
def test_public_url_from_host_header(monkeypatch, host, expected):
    monkeypatch.delenv("PUBLIC_URL", raising=False)
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    assert server.public_base(host) == expected


def test_landing_page_tells_a_newcomer_how_to_connect(real_catalog):
    page = server.landing_html("https://ski.example.org", real_catalog.overview(), real_catalog.count())
    assert "https://ski.example.org/mcp" in page
    assert "claude mcp add --transport http ski-catalog https://ski.example.org/mcp" in page
    assert "Add custom connector" in page            # Claude web and desktop
    assert "Streamable HTTP" in page                 # any other MCP client
    assert f"{real_catalog.count()['in_stock']} listings" in page
    assert "evo.com" in page and "sidelineswap.com" in page
    assert "read-only" in page.lower()
    assert "<script src" not in page                 # no third-party assets


def test_landing_page_escapes_what_it_shows():
    page = server.landing_html('https://x"><b>y', {"categories": {"<i>skis</i>": 1}, "sources": {"a&b": 1},
                                                    "collected_from": "2026-12-16", "collected_to": "2026-12-16"},
                               {"listings": 1, "in_stock": 1})
    assert '"><b>' not in page and "<i>skis</i>" not in page and "a&b" not in page


@pytest.mark.parametrize("prompt, filters", server.EXAMPLES, ids=[q[:30] for q, _ in server.EXAMPLES])
def test_every_example_on_the_page_finds_a_real_listing(real_catalog, prompt, filters):
    assert real_catalog.search(**filters)["results"], f"example finds nothing: {prompt}"


@pytest.mark.parametrize("day, expected", [
    ("2026-12-17", "Dec 17, 2026"),
    ("2026-01-02T10:00:00", "Jan 2, 2026"),
    (None, "date unknown"),
])
def test_last_updated_reads_naturally(day, expected):
    assert server.format_date(day) == expected


def test_page_shows_one_last_updated_date_not_collection_dates():
    page = server.landing_html("https://x.org", {"categories": {"skis": 1}, "sources": {"evo.com": 1},
                                                 "collected_from": "2026-12-16", "collected_to": "2026-12-17"},
                               {"listings": 1, "in_stock": 1})
    assert "Last updated Dec 17, 2026" in page
    assert "collected" not in page.lower() and "Dec 16" not in page


def test_connector_address_and_command_wrap_on_narrow_screens():
    # On a phone the address and the Claude Code command were cut off and scrolled sideways,
    # so a newcomer could copy half an address.
    css = server._PAGE_CSS.replace(" ", "")
    assert ".urlcode{" in css and "word-break:break-all" in css.split(".urlcode{", 1)[1].split("}", 1)[0]
    assert "white-space:pre-wrap" in css.split("pre{", 1)[1].split("}", 1)[0]
