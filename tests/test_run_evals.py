"""The frozen test set is scored only on request, only once, and a normal eval run never reads it.

Uses made-up listings and temp files only; never the real frozen test set."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("run_evals", ROOT / "evals" / "run_evals.py")
run_evals = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_evals)

LISTINGS = [{"id": "S001", "text": "Salomon QST 98 skis 171cm, like new", "price_usd": 300, "location": "x",
             "posted": "2026-12-16", "status": "available", "original_url": "https://example.com", "source": "example.com"}]
GOLD = {"_note": "n", "S001": {"brand": "Salomon", "category": "skis", "length_cm": 171, "boot_size_mondo": None,
                               "waist_mm": 98, "condition": "like new", "gender": "womens"}}


def test_scores_once_and_refuses_a_second_time(tmp_path):
    out = tmp_path / "scores.json"
    result = run_evals.score_test_set(LISTINGS, GOLD, out, commit="abc123", name="fake")
    assert (result["right"], result["total"]) == (6, 7)
    assert result["errors"] == [["S001", "gender", "unisex", "womens", LISTINGS[0]["text"]]]
    saved = json.loads(out.read_text())
    assert saved["commit"] == "abc123" and saved["right"] == 6 and saved["scored_on"]
    with pytest.raises(SystemExit, match="already scored"):
        run_evals.score_test_set(LISTINGS, GOLD, out, commit="def456", name="fake")
    assert json.loads(out.read_text())["commit"] == "abc123"


def test_a_normal_run_never_opens_the_test_set(monkeypatch, tmp_path):
    opened = []
    real_load = run_evals.load

    def spy(name):
        opened.append(name)
        return real_load(name)

    monkeypatch.setattr(run_evals, "load", spy)
    monkeypatch.setattr(run_evals, "REPORT", tmp_path / "report.md")
    monkeypatch.setattr(run_evals, "SCORES", tmp_path / "missing_scores.json")
    run_evals.main([])
    assert not any(run_evals.TEST_SET in n for n in opened)
    assert "frozen, not yet scored" in (tmp_path / "report.md").read_text()


def test_readme_held_out_score_matches_the_eval_report():
    # The README's held-out row fell behind the report after the post-Phase 4 fixes (96 vs 97/105).
    import re
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    report = (root / "evals" / "eval_report.md").read_text()
    m = re.search(r"^\| Synthetic held-out listings \|[^|]*\| \d+ \| (\d+/\d+) \| (\d+%) \|", report, re.M)
    assert m, "held-out row not found in evals/eval_report.md"
    row = next(l for l in (root / "README.md").read_text().splitlines() if l.startswith("| 15 synthetic held-out listings |"))
    assert f"{m[1]} ({m[2]})" in row.split("|")[4], row
