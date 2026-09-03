import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

rows = json.load(open("comparison.json"))
rows.sort(key=lambda r: r["case_id"])

FONT = "Arial"
HEADER_FILL = PatternFill("solid", fgColor="1F3A3D")
HEADER_FONT = Font(name=FONT, size=10, bold=True, color="FFFFFF")
BASE_FONT = Font(name=FONT, size=10)
BOLD = Font(name=FONT, size=10, bold=True)
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
GREEN_FILL = PatternFill("solid", fgColor="E4F6E8")
RED_FILL = PatternFill("solid", fgColor="FBE4E4")

wb = Workbook()

# ---------- Sheet 1: Summary ----------
ws = wb.active
ws.title = "Summary"
ws.sheet_view.showGridLines = False

def set_cell(ws, coord, value, font=BASE_FONT, fill=None, align=None):
    c = ws[coord]
    c.value = value
    c.font = font
    if fill:
        c.fill = fill
    if align:
        c.alignment = align
    return c

ws.column_dimensions["A"].width = 34
for col in "BCDEFGH":
    ws.column_dimensions[col].width = 19

set_cell(ws, "A1", "Acute Myocardial Infarction Defined — Coverage-Stratified 300-Case Validation", Font(name=FONT, size=14, bold=True))
set_cell(ws, "A2", "Independent draw, deliberately stratified across obstructive/non-obstructive CAD, every acute-pathology finding, alt-condition present/absent, and RWMA present/absent. Synthetic, purely categorical — no real patient data. Generated 2026-09-02.", Font(name=FONT, size=9, italic=True, color="666666"))

n = len(rows)
n_match = sum(r["match"] for r in rows)
set_cell(ws, "A4", "Overall accuracy vs. independent reference oracle", BOLD)
set_cell(ws, "B4", f"{n_match}/{n}", BOLD)
set_cell(ws, "C4", f"{100*n_match/n:.1f}%", Font(name=FONT, size=10, bold=True, color="1F7A3D"))

set_cell(ws, "A6", "Confusion matrix — rows: oracle truth, columns: app output", BOLD)
buckets = ["not_mi_or_injury", "primary_mi", "secondary_mi", "secondary_mi_excluded", "myocardial_injury_undetermined", "myocardial_injury", "incomplete"]
label = {
    "not_mi_or_injury": "Not MI / injury",
    "primary_mi": "Primary MI",
    "secondary_mi": "Secondary MI",
    "secondary_mi_excluded": "Secondary MI excl.",
    "myocardial_injury_undetermined": "Injury, mechanism undet.",
    "myocardial_injury": "Injury only (cause TBD)",
    "incomplete": "Incomplete",
}
from collections import Counter, defaultdict
conf = defaultdict(Counter)
oracle_totals = Counter()
for r in rows:
    conf[r["oracle_bucket"]][r["app_bucket"]] += 1
    oracle_totals[r["oracle_bucket"]] += 1
present_buckets = [b for b in buckets if oracle_totals[b] > 0 or any(conf[o][b] for o in buckets)]

start_row = 7
set_cell(ws, f"A{start_row}", "Oracle \\ App", BOLD, HEADER_FILL, Alignment(horizontal="center"))
ws[f"A{start_row}"].font = HEADER_FONT
for j, b in enumerate(present_buckets):
    cell = set_cell(ws, f"{get_column_letter(2+j)}{start_row}", label[b], HEADER_FONT, HEADER_FILL, Alignment(horizontal="center"))
for i, ob in enumerate(present_buckets):
    r_ = start_row + 1 + i
    set_cell(ws, f"A{r_}", label[ob], BOLD)
    for j, ab in enumerate(present_buckets):
        val = conf[ob][ab]
        fill = GREEN_FILL if ob == ab and val > 0 else (RED_FILL if val > 0 and ob != ab else None)
        set_cell(ws, f"{get_column_letter(2+j)}{r_}", val, BASE_FONT, fill, Alignment(horizontal="center"))

mismatch_row = start_row + len(present_buckets) + 3
n_mismatch = n - n_match
set_cell(ws, f"A{mismatch_row}", "Mismatches found", BOLD)
set_cell(ws, f"B{mismatch_row}", n_mismatch, BOLD, RED_FILL if n_mismatch else GREEN_FILL)

set_cell(ws, f"A{mismatch_row+2}", "Category key", BOLD)
notes = [
    "Not MI / injury — troponin doesn't meet the injury criterion, or (also) no clinical/ECG evidence of ischemia at all.",
    "Primary MI — Primary MI: myocardial injury plus ischemic evidence attributable to an acute coronary event (incl. Reclassified and MINOCA-working-diagnosis calls).",
    "Secondary MI — Secondary MI: myocardial injury plus ischemic evidence attributable to a supply/demand-mismatch condition rather than acute coronary disease.",
    "Secondary MI excl. — a qualifying acute condition was present but NO ischemic evidence was ever established (not by history/ECG, and imaging found nothing either) — Secondary MI is genuinely ruled out on this data.",
    "Injury, mechanism undet. — troponin + history/ECG already meet the MI criteria independent of imaging, but imaging didn't confirm a Primary MI or Secondary MI substrate. NEW as of this revision: previously misclassified as 'Secondary MI excluded' when it isn't a true exclusion — see the app-change note below.",
    "Injury only (cause TBD) — troponin criterion met with no clinical/ECG/imaging evidence of ischemia yet and the driver question not yet answered (transient state, not expected among completed assessments).",
]
for i, note in enumerate(notes):
    set_cell(ws, f"A{mismatch_row+3+i}", "• " + note, Font(name=FONT, size=9, color="444444"))

# ---------- Sheet 2: All 300 cases ----------
ws2 = wb.create_sheet("300 Cases")
headers = [
    "Case #", "History+", "Troponin+", "ECG", "Alt condition", "Known CAD",
    "Coronary modality", "Atherosclerosis", "Acute pathology", "Anatomical modality", "RWMA+",
    "Oracle verdict", "App category", "App tier", "Match?",
]
widths = [8, 9, 10, 10, 11, 10, 16, 15, 20, 17, 8, 22, 24, 20, 8]
for j, (h, w) in enumerate(zip(headers, widths), start=1):
    col = get_column_letter(j)
    ws2.column_dimensions[col].width = w
    c = ws2.cell(row=1, column=j, value=h)
    c.font = HEADER_FONT
    c.fill = HEADER_FILL
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

def yn(v):
    if v is None:
        return ""
    return "Yes" if v else "No"

for i, r in enumerate(rows, start=2):
    vals = [
        r["case_id"], yn(r["history"]), yn(r["troponin"]), r["ekg"], yn(r["altCondition"]), yn(r["knownCAD"]),
        r["coronaryModality"], r["atherosclerosis"] or "", r["pathology"], r["anatomicalModality"], yn(r["rwma"]),
        r["oracle_category"], r["app_category"], r["app_tier"], "Match" if r["match"] else "MISMATCH",
    ]
    for j, v in enumerate(vals, start=1):
        c = ws2.cell(row=i, column=j, value=v)
        c.font = BASE_FONT
        c.border = BORDER
        c.alignment = Alignment(horizontal="center" if j != 12 and j != 13 else "left")
    fill = GREEN_FILL if r["match"] else RED_FILL
    ws2.cell(row=i, column=15).fill = fill

ws2.freeze_panes = "A2"
ws2.auto_filter.ref = f"A1:O{len(rows)+1}"

import sys
outname = sys.argv[1] if len(sys.argv) > 1 else "AMI_Defined_300case_validation.xlsx"
wb.save(outname)
print(f"Wrote {outname}")
