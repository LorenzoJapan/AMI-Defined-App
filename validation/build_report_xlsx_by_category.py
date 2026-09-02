import json
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

rows = json.load(open("comparison_by_category.json"))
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

ws.column_dimensions["A"].width = 36
for col in "BCDE":
    ws.column_dimensions[col].width = 20

set_cell(ws, "A1", "Acute Myocardial Infarction Defined — Category-Targeted 300-Case Validation", Font(name=FONT, size=14, bold=True))
set_cell(ws, "A2", "300 cases independently engineered (75 each) to be Primary MI, Secondary MI, Secondary MI excluded, or Myocardial injury (mechanism undetermined) by construction — not sampled and classified after the fact. Synthetic, purely categorical — no real patient data. Generated 2026-09-02.", Font(name=FONT, size=9, italic=True, color="666666"))

n = len(rows)
n_match = sum(r["match"] for r in rows)
set_cell(ws, "A4", "Overall accuracy vs. pre-determined target category", BOLD)
set_cell(ws, "B4", f"{n_match}/{n}", BOLD)
set_cell(ws, "C4", f"{100*n_match/n:.1f}%", Font(name=FONT, size=10, bold=True, color="1F7A3D"))

label = {
    "primary_mi": "Primary MI",
    "secondary_mi": "Secondary MI",
    "secondary_mi_excluded": "Secondary MI excluded",
    "myocardial_injury_undetermined": "Injury, mechanism undet.",
}
buckets = list(label.keys())

set_cell(ws, "A6", "Accuracy by target category", BOLD)
r0 = 7
set_cell(ws, f"A{r0}", "Target category", True, HEADER_FILL, Alignment(horizontal="center"))
ws[f"A{r0}"].font = HEADER_FONT
set_cell(ws, f"B{r0}", "Cases", True, HEADER_FILL, Alignment(horizontal="center")); ws[f"B{r0}"].font = HEADER_FONT
set_cell(ws, f"C{r0}", "App agreement", True, HEADER_FILL, Alignment(horizontal="center")); ws[f"C{r0}"].font = HEADER_FONT
for i, b in enumerate(buckets):
    sub = [r for r in rows if r["target_bucket"] == b]
    ok = sum(r["match"] for r in sub)
    rr = r0 + 1 + i
    set_cell(ws, f"A{rr}", label[b])
    set_cell(ws, f"B{rr}", len(sub), align=Alignment(horizontal="center"))
    set_cell(ws, f"C{rr}", f"{ok}/{len(sub)} ({100*ok/len(sub):.0f}%)", fill=GREEN_FILL if ok==len(sub) else RED_FILL, align=Alignment(horizontal="center"))

conf_start = r0 + len(buckets) + 3
set_cell(ws, f"A{conf_start-1}", "Confusion matrix — rows: target category, columns: app output", BOLD)
set_cell(ws, f"A{conf_start}", "Target \\ App", True, HEADER_FILL, Alignment(horizontal="center")); ws[f"A{conf_start}"].font = HEADER_FONT
for j, b in enumerate(buckets):
    c = set_cell(ws, f"{get_column_letter(2+j)}{conf_start}", label[b], HEADER_FONT, HEADER_FILL, Alignment(horizontal="center"))
from collections import Counter, defaultdict
conf = defaultdict(Counter)
for r in rows:
    conf[r["target_bucket"]][r["app_bucket"]] += 1
for i, tb in enumerate(buckets):
    rr = conf_start + 1 + i
    set_cell(ws, f"A{rr}", label[tb], BOLD)
    for j, ab in enumerate(buckets):
        val = conf[tb][ab]
        fill = GREEN_FILL if tb == ab and val > 0 else (RED_FILL if val > 0 and tb != ab else None)
        set_cell(ws, f"{get_column_letter(2+j)}{rr}", val, BASE_FONT, fill, Alignment(horizontal="center"))

notes_row = conf_start + len(buckets) + 3
set_cell(ws, f"A{notes_row}", "How each target category was engineered", BOLD)
notes = [
    "Primary MI (75) — troponin+, no competing acute condition; split across the STEMI shortcut, imaging-confirmed (pathology or RWMA found), MINOCA (imaging done, nothing found), and clinical-grounds-only (no imaging) sub-cases.",
    "Secondary MI (75) — troponin+, a competing acute condition present, no acute coronary pathology found; split across imaging-confirmed (obstructive CAD and/or RWMA found) and clinical-impression-only (no imaging yet) sub-cases.",
    "Secondary MI excluded (75) — troponin+, acute condition present, full imaging performed and negative for both mechanisms, AND no ischemic evidence from history or ECG either.",
    "Myocardial injury, mechanism undetermined (75) — identical negative imaging workup to the excluded set above, but history and/or ECG already established ischemic evidence independent of imaging.",
]
for i, note in enumerate(notes):
    set_cell(ws, f"A{notes_row+1+i}", "• " + note, Font(name=FONT, size=9, color="444444"))

# ---------- Sheet 2: All 300 cases ----------
ws2 = wb.create_sheet("300 Cases")
headers = [
    "Case #", "Target category", "History+", "Troponin+", "ECG", "Alt condition", "Known CAD",
    "Coronary modality", "Atherosclerosis", "Acute pathology", "Anatomical modality", "RWMA+",
    "App category", "App tier", "Match?",
]
widths = [8, 24, 9, 10, 10, 11, 10, 16, 15, 20, 17, 8, 26, 20, 8]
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
        r["case_id"], label[r["target_bucket"]], yn(r["history"]), yn(r["troponin"]), r["ekg"], yn(r["altCondition"]), yn(r["knownCAD"]),
        r["coronaryModality"], r["atherosclerosis"] or "", r["pathology"], r["anatomicalModality"], yn(r["rwma"]),
        r["app_category"], r["app_tier"], "Match" if r["match"] else "MISMATCH",
    ]
    for j, v in enumerate(vals, start=1):
        c = ws2.cell(row=i, column=j, value=v)
        c.font = BASE_FONT
        c.border = BORDER
        c.alignment = Alignment(horizontal="center" if j not in (2, 13) else "left")
    fill = GREEN_FILL if r["match"] else RED_FILL
    ws2.cell(row=i, column=15).fill = fill

ws2.freeze_panes = "A2"
ws2.auto_filter.ref = f"A1:O{len(rows)+1}"

wb.save("AMI_Defined_300case_validation_by_category.xlsx")
print("Wrote AMI_Defined_300case_validation_by_category.xlsx")
