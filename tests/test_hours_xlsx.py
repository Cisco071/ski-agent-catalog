"""docs/hours_log.xlsx is the Excel copy of the hours log for the professor. It must hold
every row of docs/hours_log.csv and total them with formulas, so it can never drift."""
import csv
import re
from datetime import date
from pathlib import Path

import pytest

openpyxl = pytest.importorskip("openpyxl")
from docs.export_hours_xlsx import PLANNED, export  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def wb(tmp_path_factory):
    out = tmp_path_factory.mktemp("x") / "hours.xlsx"
    export(out)
    return openpyxl.load_workbook(out)


def csv_rows():
    with open(ROOT / "docs" / "hours_log.csv", newline="") as f:
        return list(csv.DictReader(f))


def test_every_csv_row_is_in_the_sheet(wb):
    ws = wb["Hours log"]
    rows = csv_rows()
    for i, r in enumerate(rows, start=2):
        d = ws.cell(i, 1).value
        assert (d.date() if d else None) == (date.fromisoformat(r["Date"]) if r["Date"] else None)
        assert ws.cell(i, 2).value == r["Activity"]
        assert ws.cell(i, 3).value == r["Task"]
        assert ws.cell(i, 4).value == float(r["Hours"])
        assert (ws.cell(i, 5).value or "") == r["Notes"]
    last = len(rows) + 1
    assert ws.cell(last + 1, 4).value == f"=SUM(D2:D{last})"


def test_summary_sums_each_task_from_the_log(wb):
    ws = wb["Summary"]
    tasks = [ws.cell(r, 1).value for r in range(2, 7)]
    assert tasks == list(PLANNED)
    for r in range(2, 7):
        f = ws.cell(r, 3).value
        assert f.startswith("=SUMIFS('Hours log'!$D$2:$D$") and f"$C$2:$C$" in f and f.endswith(f",A{r})")
        assert str(len(csv_rows()) + 1) in f
    assert ws.cell(7, 2).value == "=SUM(B2:B6)" and ws.cell(7, 3).value == "=SUM(C2:C6)"


def test_planned_hours_match_the_readme():
    readme = (ROOT / "README.md").read_text()
    for task, hours in PLANNED.items():
        assert re.search(rf"^\| {re.escape(task)} \| {hours} \|", readme, re.M), task


def test_logged_total_matches_the_csv(wb):
    # Python's sum of the CSV equals what the formulas add up (same rows, all numbers).
    ws = wb["Hours log"]
    n = len(csv_rows())
    assert sum(ws.cell(i, 4).value for i in range(2, n + 2)) == sum(float(r["Hours"]) for r in csv_rows())


def test_committed_workbook_is_current(tmp_path):
    out = tmp_path / "fresh.xlsx"
    export(out)
    fresh = openpyxl.load_workbook(out)["Hours log"]
    saved = openpyxl.load_workbook(ROOT / "docs" / "hours_log.xlsx")["Hours log"]
    assert [[c.value for c in r] for r in fresh.iter_rows()] == [[c.value for c in r] for r in saved.iter_rows()], \
        "docs/hours_log.xlsx is stale: run .venv/bin/python -m docs.export_hours_xlsx"
