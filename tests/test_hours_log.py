"""The hours log (docs/hours_log.csv) is the record; the README's hours
report must agree with it, and every row must have its hours filled in."""
import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS = [
    "Project selection and problem definition",
    "Research and project design",
    "Implementation",
    "Testing, evaluation and iteration",
    "Documentation, hour log and submission",
]


def _rows():
    with open(ROOT / "docs" / "hours_log.csv", newline="") as f:
        return list(csv.DictReader(f))


def _fmt(x):
    return f"{x:g}"


def test_every_row_has_hours_and_a_known_task():
    for row in _rows():
        assert row["Hours"].strip(), f"no hours: {row['Activity'][:60]}"
        float(row["Hours"])
        assert row["Task"] in TASKS, row["Task"]
        assert "add your hours" not in row["Notes"].lower()


def test_readme_totals_match_the_log():
    by_task = defaultdict(float)
    for row in _rows():
        by_task[row["Task"]] += float(row["Hours"])
    total = sum(by_task.values())
    readme = (ROOT / "README.md").read_text()

    assert f"**{_fmt(total)} hours are logged so far**" in readme
    assert f"| | **Logged so far** | | **{_fmt(total)}** |" in readme
    for task in TASKS:
        assert re.search(
            rf"^\| {re.escape(task)} \| \d+ \| {re.escape(_fmt(by_task[task]))} \|$",
            readme, re.M), f"README plan-vs-logged row wrong for {task}"
    assert re.search(rf"^\| \*\*Total\*\* \| \*\*45\*\* \| \*\*{re.escape(_fmt(total))}\*\* \|", readme, re.M)


def test_readme_table_lists_every_log_row():
    readme = (ROOT / "README.md").read_text()
    start = readme.index("## 6. Hours report")
    section = readme[start:readme.index("**Plan vs logged**", start)]
    table_rows = [l for l in section.splitlines()
                  if l.startswith("| ") and not l.startswith("| Date") and "Logged so far" not in l]
    assert len(table_rows) == len(_rows())
