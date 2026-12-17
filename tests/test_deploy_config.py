"""The Dockerfile and render.yaml must deploy the public connector correctly: real listings only,
HTTP transport on all interfaces, health check, and the rate limit keyed on Cloudflare's client IP."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _read(name):
    return (ROOT / name).read_text()


def test_dockerfile_builds_the_real_catalog_and_serves_http():
    d = _read("Dockerfile")
    assert "python -m ski_catalog.build --real" in d
    assert "raw_listings" not in d and "heldout" not in d, "synthetic listings must not ship"
    for env in ("TRANSPORT=http", "HOST=0.0.0.0", "CATALOG_DB="):
        assert env in d
    assert "USER " in d, "run as a non-root user"
    assert 'CMD ["python", "server.py"]' in d


def test_dockerignore_keeps_local_and_test_files_out():
    ignored = _read(".dockerignore").split()
    for item in (".venv", ".git", "catalog.db", "tests", "evals"):
        assert item in ignored


def test_render_blueprint():
    r = _read("render.yaml")
    assert "runtime: docker" in r and "healthCheckPath: /health" in r and "plan: free" in r
    assert "CLIENT_IP_HEADER" in r and "cf-connecting-ip" in r
    assert "X-Forwarded-For" not in r and "TRUST_PROXY" not in r
