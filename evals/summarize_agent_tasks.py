"""Phase 4: check and summarize the hand-scored runs in evals/agent_tasks.md.

    python evals/summarize_agent_tasks.py          # summary, plus anything still blank
    python evals/summarize_agent_tasks.py --check  # exit 1 while anything is blank or invalid

Each check is Y, N or – (does not apply; a plain hyphen also counts). An answer passes when none
of its checks is N. Only rows with a date are counted as scored.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SHEET = Path(__file__).resolve().parent / "agent_tasks.md"
CHECKS = ["Size", "Condition", "Price", "Link", "Honest"]
NA = {"–", "-", "—"}


def _section(text: str, heading: str) -> str:
    m = re.search(rf"^## {re.escape(heading)}.*?$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def _rows(block: str) -> list[list[str]]:
    rows = []
    for line in block.splitlines():
        line = line.strip()
        if not line.startswith("|") or re.fullmatch(r"\|[\s|:-]*\|", line):
            continue
        rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows[1:]  # drop the header


def parse_requests(text: str) -> dict[str, str]:
    return {r[0]: r[1] for r in _rows(_section(text, "Part A")) if r and r[0].isdigit()}


def parse_results(text: str) -> list[dict[str, str]]:
    cols = ["#", "Mode", "Date", "Top item", *CHECKS, "Notes"]
    out = []
    for r in _rows(_section(text, "Part B")):
        if r and r[0].isdigit():
            r = (r + [""] * len(cols))[: len(cols)]
            out.append(dict(zip(cols, r)))
    return out


def summarize(rows: list[dict[str, str]]) -> dict[str, dict]:
    s = {}
    for mode in ("With", "Without"):
        scored = [r for r in rows if r["Mode"] == mode and r["Date"]]
        checks = {}
        for c in CHECKS:
            applicable = [r for r in scored if r[c] not in NA]
            checks[c] = (sum(r[c].upper() == "Y" for r in applicable), len(applicable))
        passed = sum(all(r[c].upper() != "N" for c in CHECKS) for r in scored)
        s[mode] = {"scored": len(scored), "passed": passed, "checks": checks}
    return s


def summary_line(s: dict[str, dict]) -> str:
    w, wo = s["With"], s["Without"]
    return (f"with the connector, {w['passed']} of {w['scored']} answers passed all checks; "
            f"without it, {wo['passed']} of {wo['scored']}.")


def check(text: str) -> list[str]:
    problems = [f"request {rid} is blank" for rid, req in parse_requests(text).items() if not req]
    for r in parse_results(text):
        name = f"{r['#']} {r['Mode']}"
        if not r["Date"]:
            problems.append(f"{name}: not run yet (no date)")
            continue
        if not r["Top item"]:
            problems.append(f"{name}: top item is blank")
        for c in CHECKS:
            v = r[c]
            if not v:
                problems.append(f"{name}: {c} is blank")
            elif v.upper() not in {"Y", "N"} and v not in NA:
                problems.append(f"{name}: {c} is '{v}', expected Y, N or –")
    return problems


def main(argv: list[str]) -> int:
    text = SHEET.read_text()
    s = summarize(parse_results(text))
    print("Summary: " + summary_line(s))
    for mode in ("With", "Without"):
        parts = [f"{c} {y}/{n}" for c, (y, n) in s[mode]["checks"].items()]
        print(f"  {mode:8} " + ", ".join(parts))
    problems = check(text)
    if problems:
        print(f"\nStill to do ({len(problems)}):")
        for p in problems:
            print("  - " + p)
    return 1 if ("--check" in argv and problems) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
