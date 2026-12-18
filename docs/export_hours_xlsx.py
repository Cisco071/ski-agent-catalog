"""Write docs/hours_log.xlsx, the Excel copy of the hours log, from docs/hours_log.csv.

The CSV stays the record; run this after every change to it:
    .venv/bin/python -m docs.export_hours_xlsx
Totals are Excel formulas, so the workbook adds up the rows itself."""
import csv
import re
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT / "docs" / "hours_log.csv"
OUT = ROOT / "docs" / "hours_log.xlsx"

# Planned hours per task from the approved study plan (README section 6, "Plan vs logged").
PLANNED = {
    "Project selection and problem definition": 4,
    "Research and project design": 6,
    "Implementation": 20,
    "Testing, evaluation and iteration": 10,
    "Documentation, hour log and submission": 5,
}

FONT = "Arial"
HEAD = Font(name=FONT, bold=True, color="FFFFFF")
HEAD_FILL = PatternFill("solid", start_color="1F3A5F")
BODY = Font(name=FONT)
BOLD = Font(name=FONT, bold=True)
NOTE = Font(name=FONT, italic=True, color="555555")
LINE = Border(top=Side(style="thin"))
HOURS = "0.00"


def _still_planned() -> list[tuple[str, str, str, float]]:
    """Rows of the README's 'Plan to finish (not yet logged)' table, if there is one."""
    readme = (ROOT / "README.md").read_text()
    if "**Plan to finish" not in readme:
        return []
    part = readme.split("**Plan to finish", 1)[1].split("\n\n", 2)[1]
    rows = []
    for line in part.splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == 4 and re.fullmatch(r"[\d.]+", cells[3]) and cells[1]:
            rows.append((cells[0], cells[1], cells[2], float(cells[3])))
    return rows


def _header(ws, names, widths):
    for i, (name, w) in enumerate(zip(names, widths), start=1):
        c = ws.cell(1, i, name)
        c.font, c.fill = HEAD, HEAD_FILL
        c.alignment = Alignment(vertical="center", wrap_text=True)
        ws.column_dimensions[c.column_letter].width = w
    ws.freeze_panes = "A2"


def export(out: Path = OUT) -> Path:
    with open(CSV, newline="") as f:
        rows = list(csv.DictReader(f))
    wb = Workbook()

    ws = wb.active
    ws.title = "Hours log"
    _header(ws, ["Date", "Activity", "Task", "Hours", "Notes"], [12, 70, 34, 9, 40])
    for i, r in enumerate(rows, start=2):
        values = [date.fromisoformat(r["Date"]) if r["Date"] else None,  # one row has only a week; see Notes
                  r["Activity"], r["Task"], float(r["Hours"]), r["Notes"] or None]
        for j, v in enumerate(values, start=1):
            c = ws.cell(i, j, v)
            c.font = BODY
            c.alignment = Alignment(vertical="top", wrap_text=j in (2, 3, 5))
        ws.cell(i, 1).number_format = "yyyy-mm-dd"
        ws.cell(i, 4).number_format = HOURS
    last = len(rows) + 1
    ws.cell(last + 1, 3, "Total logged").font = BOLD
    total = ws.cell(last + 1, 4, f"=SUM(D2:D{last})")
    total.font, total.number_format = BOLD, HOURS
    for j in range(1, 6):
        ws.cell(last + 1, j).border = LINE
    ws.cell(last + 3, 1, "Exported from docs/hours_log.csv, the record of the hours. Meetings use their calendar "
            "length; sessions with Claude Code use their timestamps; other rows were reported by Francisco "
            "(see Notes).").font = NOTE

    s = wb.create_sheet("Summary")
    _header(s, ["Task", "Planned (study plan)", "Logged", "Logged minus planned"], [42, 20, 12, 22])
    for i, (task, hours) in enumerate(PLANNED.items(), start=2):
        s.cell(i, 1, task).font = BODY
        s.cell(i, 2, hours).font = Font(name=FONT, color="0000FF")  # input from the study plan
        s.cell(i, 3, f"=SUMIFS('Hours log'!$D$2:$D${last},'Hours log'!$C$2:$C${last},A{i})")
        s.cell(i, 4, f"=C{i}-B{i}")
        for j in (2, 3, 4):
            s.cell(i, j).number_format = HOURS
        for j in (3, 4):
            s.cell(i, j).font = BODY
    s.cell(7, 1, "Total").font = BOLD
    for j, f in ((2, "=SUM(B2:B6)"), (3, "=SUM(C2:C6)"), (4, "=C7-B7")):
        c = s.cell(7, j, f)
        c.font, c.number_format = BOLD, HOURS
    for j in range(1, 5):
        s.cell(7, j).border = LINE
    s.cell(8, 1, "Required for 1 unit").font = BODY
    s.cell(8, 2, 45).font = Font(name=FONT, color="0000FF")
    s.cell(8, 2).number_format = HOURS

    planned = _still_planned()
    if planned:
        s.cell(10, 1, "Still planned, not yet logged (README, 'Plan to finish')").font = BOLD
        for k, (when, work, task, hours) in enumerate(planned, start=11):
            s.cell(k, 1, f"{when}: {work} ({task})").font = BODY
            c = s.cell(k, 2, hours)
            c.font, c.number_format = Font(name=FONT, color="0000FF"), HOURS
    s.cell(14, 1, "Blue numbers are inputs (the study plan and the 1-unit requirement); black cells are "
            "formulas over the Hours log tab.").font = NOTE

    wb.calculation.fullCalcOnLoad = True  # Excel and Numbers compute the totals on open
    wb.save(out)
    return out


if __name__ == "__main__":
    print(export())
