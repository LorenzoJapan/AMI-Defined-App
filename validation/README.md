# Validation suite

Independent test scripts that check the app's classification logic
(`classify()` in `../index.html`) against a hand-derived reference
implementation of the Fifth Universal Definition of Myocardial Infarction
(UDMI), Box 3 (Primary MI) and Box 4 (Secondary MI)
criteria. Every case is synthetic and purely categorical — no real patient
data of any kind is used or required.

The suite covers the app's full outcome space — thirteen distinct verdicts,
not just the headline three. Post Procedure Related MI (Fifth UDMI Box 5 /
Figure 6) is itself a four-way outcome, not a single flagged-out bucket:

| bucket | meaning |
| --- | --- |
| `primary_mi` | Primary MI (any tier, including MINOCA working diagnosis) |
| `secondary_mi` | Secondary MI (any tier) |
| `secondary_mi_excluded` | injury present, Secondary MI excluded on an adequate workup |
| `myocardial_injury_primary_excluded` | injury present, Primary MI excluded on an adequate workup |
| `myocardial_injury_undetermined` | MI criteria met, mechanism not established |
| `myocardial_injury` | acute injury, no ischemic evidence, no imaging yet |
| `workup_incomplete` | coronaries never visualised — nothing can be excluded |
| `chronic_injury` | stable troponin elevation, no rise/fall |
| `procedure_related` | Post Procedure Related MI, confirmed (Figure 6's AND/OR criteria met) |
| `procedure_excluded` | a procedural complication or workup found, but no supporting evidence of MI |
| `procedure_workup_incomplete` | a possible Post Procedure Related MI whose angiography/imaging isn't done |
| `procedure_no_trigger` | acute injury after a procedure, but no Box 5 working-diagnosis trigger at all |
| `stemi_nonobstructive` | STEMI with a clean angiogram — MINOCA / mimic territory |

Three generators feed the same harness:

1. **Prevalence-weighted** (`generate_cases.py`) — inputs sampled at roughly
   realistic prevalence, then classified by both the app and the oracle.
2. **Coverage-stratified** (`generate_cases_stratified.py`) — sampling weights
   deliberately shifted toward variety rather than real-world prevalence,
   including a heavier weighting toward the Post Procedure Related MI branch.
3. **Category-targeted** (`generate_cases_by_category.py`) — the strictest
   pass: for each of the thirteen outcomes, the exact clinical constraints
   required to produce it are derived *first*, and cases are then engineered
   to satisfy them. Generator intent is cross-checked against `oracle.py`
   before the app is involved at all, so a disagreement between the two shows
   up as a generation-time failure rather than a silent test that proves
   nothing.

Prevalence-weighted and coverage-stratified currently pass 300/300; the
category-targeted pass covers 330 cases (13 outcomes × more than one
construction each) and also passes 330/330 — all three with zero mismatches.

## How it works

- `oracle.py` — an independent Python re-implementation of the classification
  logic, written from the Fifth UDMI criteria directly (not copied from the
  app's JavaScript), used as ground truth.
- `buckets.py` — the single shared app-output → bucket mapping, imported by
  both comparison scripts so they can never drift apart.
- `shape.py` — state-shape helpers: `to_new_shape` migrates a case written in
  the original flat shape onto the current one, and the `sample_*` helpers let
  the random generators exercise the newer dimensions (troponin rise/fall vs
  stable, multi-select ECG, the Post Procedure Related MI gate and its own
  `procedure` sub-fields, RWMA new vs old, territory concordance).
- `generate_cases*.py` — produce `cases.json`, a list of case objects shaped
  exactly like the app's internal `state` object (300 for the prevalence-
  weighted and coverage-stratified generators, 330 for the category-targeted
  one).
- `run_app.js` — runs every case through the app's **actual, live**
  `classify()` function. Since the app wraps its logic in an IIFE (nothing is
  exposed on `window`), this script builds a throwaway copy of `../index.html`
  with one small debug hook appended (`window.__runOracleCase`), loads it in
  headless Chromium via Playwright, injects each case's `state` directly, and
  reads back the verdict. The throwaway copy is deleted when the run
  finishes; `../index.html` itself is never modified. Output: `app_results.json`.
- `compare.py` / `compare_by_category.py` — join `cases.json` against
  `app_results.json` (and the oracle, for the first three runs) and print an
  accuracy summary, a confusion matrix, and any mismatches. Output:
  `comparison.json` / `comparison_by_category.json`.
- `spotcheck_ui.js` — re-runs a sample of cases by literally driving the
  rendered UI (clicking buttons, choosing dropdowns) rather than injecting
  state directly, to catch any wiring bugs where a click or dropdown fails to
  update what's actually classified.
- `build_report_xlsx*.py` / `build_report_docx*.js` — turn the comparison
  results into a spreadsheet and a short written summary.

## Running a validation pass

Requires `node` with `playwright` (headless Chromium pre-installed) and
`python3` with `openpyxl`.

```bash
cd validation

# 1. Generate a case set (pick one)
python3 generate_cases.py                 # prevalence-weighted
python3 generate_cases_stratified.py      # coverage-stratified
python3 generate_cases_by_category.py     # category-targeted (also self-checks
                                          # its own targets against oracle.py)

# 2. Run every case through the real app
node run_app.js

# 3. Compare against ground truth
python3 compare.py                 # for generate_cases.py / generate_cases_stratified.py
python3 compare_by_category.py     # for generate_cases_by_category.py

# 4. Spot-check a sample through the actual rendered UI
python3 -c "
import json, random
rows = json.load(open('comparison.json'))  # or comparison_by_category.json
random.seed(1)
by_bucket = {}
for r in rows:
    key = r.get('target_bucket', r.get('app_bucket'))
    by_bucket.setdefault(key, []).append(r)
sample = [r['case_id'] for items in by_bucket.values() for r in random.sample(items, min(3, len(items)))]
json.dump(sample, open('spotcheck_ids.json', 'w'))
"
node spotcheck_ui.js                              # comparison.json (default)
node spotcheck_ui.js cases.json comparison_by_category.json   # for generate_cases_by_category.py

# 5. Build the deliverables
python3 build_report_xlsx.py output.xlsx
node build_report_docx.js
```

`cases.json`, `app_results.json`, `comparison*.json`, and the generated
`.xlsx`/`.docx` reports are build artifacts (gitignored) — regenerate them
by re-running the steps above rather than committing them.

## Re-running after a logic change

The category-targeted pass (`generate_cases_by_category.py`) is the one to
re-run after any change to `classify()` in `../index.html` — because its
cases are engineered to sit exactly on each category's defining boundary
(obstructive vs. not, pathology-found vs. not, ischemic-evidence-present vs.
not), it's a far more sensitive check than a random sample of the same size
would be.
