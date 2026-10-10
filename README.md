# Acute MI Defined

A clinician-facing decision-support tool that walks through the **Universal Definition of Myocardial Infarction (UDMI), Fifth edition (2026)** to classify a case as Primary MI, Secondary MI, Post Procedure Related MI, myocardial injury, or not established, with a full source-cited reasoning trail for every output.

**[Open the live app](index.html)** — single-file, runs entirely in the browser, no install required.

## What it does

1. **Clinical Presentation** — Clinical history consistent with an acute ischemic syndrome; the serial troponin *pattern* (not elevated / acute rise-fall / stable chronic elevation, since a stable elevation is chronic injury and never an acute event); a gate asking about any coronary procedure or cardiac surgery within 30 days; and ECG findings as a **multi-select**, since ischemic ST/T changes and new Q waves routinely coexist. Answering "yes" to the procedure gate branches the rest of the flow into the Post Procedure Related MI pathway instead of Clinical Context.
2. **Clinical Context** *(Primary/Secondary pathway)* — Whether an acute condition capable of driving oxygen supply–demand mismatch is present, its severity (with explicit thresholds, since a mild anemia and a haemoglobin of 5 are not the same input), and known coronary artery disease. This is the question that splits the Primary from the Secondary pathway, so it is asked deliberately rather than as a bare binary.
3. **Coronary & Anatomical Evaluation** *(Primary/Secondary pathway)* — Coronary evaluation (invasive angiography or CCTA) and anatomical evaluation (echocardiography, cardiac MRI, or nuclear) are tracked as two independent evaluations. Wall-motion findings distinguish new from old/chronic, because established scar is not evidence of an acute event; and when both a coronary lesion and a new wall-motion abnormality are present, the tool asks whether they involve the same territory — the distinction between a culprit lesion and a bystander.

   *Or, on the Post Procedure Related MI pathway (Fifth UDMI Box 5 / Figure 6):* **Procedure-Related Evaluation** — procedure type (percutaneous or surgical, for ICD-11 display only, since the criteria are identical either way); when the complication arose (immediately, or during a procedure performed for an evolving MI, versus new symptoms within 30 days of an otherwise uncomplicated procedure — Figure 6's AND-branch versus OR-branch); an alternate working-diagnosis trigger (unexplained sudden deterioration under sedation); the angiographic finding on repeat coronary evaluation; and cardiac imaging in the treated territory. This pathway does not use a biomarker threshold.
4. **Diagnostic Summary** — The classification, suggested next steps, a source-cited ICD-11 code where the Fifth UDMI provides one, and a tap-to-expand reasoning trail citing the specific UDMI box/criterion behind each line. Trail entries distinguish *met*, *not met*, *assumed*, and *not assessed*, so a criterion nobody looked for is never displayed as a criterion that was ruled out.

### What it will and won't conclude

The tool holds two lines strictly. Troponin alone is never an infarction: acute injury with no ischemic evidence from history, ECG, or imaging returns myocardial injury, on both pathways. And nothing is *excluded* on a workup that could not have excluded it — obstructive CAD and acute coronary pathology can only be scored by visualising the coronary arteries, so without a coronary study the result is "workup incomplete" rather than a falsely reassuring exclusion, and MINOCA (an angiographic diagnosis by definition) is unavailable.

Outcomes include Primary MI (Confirmed / Likely / MINOCA working diagnosis, including automatic reclassification from Secondary MI when imaging identifies an acute coronary pathology), Secondary MI (Confirmed / Likely / Considered), STEMI with non-obstructive coronaries (flagging Takotsubo, myocarditis and pericarditis as the live differential once the angiogram is clean), myocardial injury with mechanism undetermined, myocardial injury with Primary or Secondary MI excluded, and chronic myocardial injury.

Post Procedure Related MI (Fifth UDMI Box 5 / Figure 6) is fully adjudicated, not just flagged: **Confirmed** (percutaneous or surgical, with its ICD-11 code) when the timing-appropriate combination of angiographic and imaging evidence is met; **Complication without Myocardial Infarction** when a procedural complication or workup shows no supporting evidence of infarction; **Workup incomplete** when the angiography and/or imaging needed to settle it hasn't been done; and a distinct **no qualifying trigger** result when acute injury follows a procedure but Box 5's own working-diagnosis criteria (symptoms, ischemic ECG changes, new Q waves, or unexplained deterioration under sedation) are never met. This diagnosis does not rely on a cardiac biomarker threshold.

Each step includes a **Start new or edit current** link — opening a two-option choice (clear everything and start over, or keep editing what's already entered) rather than a single destructive reset — and Step 1 includes an **About** link carrying the full medical disclaimer, the source citation, the documented confidence-tier ladder, and an explicit statement of scope.

## Design principles

- **No patient-identifying information is stored or transmitted.** All state lives in the browser's `sessionStorage` for the current tab only — it survives a reload but is cleared when the tab closes, so a previous case never carries over on a shared workstation. There is no backend and nothing is sent over the network.
- **No free-text, date, or identifier fields, and no network calls.** The app's position outside HIPAA scope depends on this. Any change that adds one requires a HIPAA review first.
- **No opaque scoring.** Every classification is produced by explicit, human-readable rules tied to a specific UDMI citation — never a black-box score.
- **Decision support only.** This tool does not replace clinical judgment and is not a diagnostic device.

## Source structure

`index.html` is the single, self-contained source file — markup, styles, and logic in one document with no build step. Edit it directly; there's nothing to regenerate or keep in sync.

## Running locally

`index.html` is self-contained with no dependencies — open it directly in any modern browser, or serve the folder with any static file server:

```bash
python3 -m http.server 8000
# then visit http://localhost:8000
```

It also works as-is with GitHub Pages (Settings → Pages → deploy from the repo root).

## Validation

The `validation/` folder holds an independent test suite — a hand-derived
Python re-implementation of the Fifth UDMI classification criteria used as
ground truth, run against the app's actual live `classify()` function across
several hundred-case synthetic test passes (prevalence-weighted,
coverage-stratified, and category-boundary-targeted) spanning all thirteen of
the app's distinct outcomes, Post Procedure Related MI's four included. All
passes to date: prevalence-weighted and coverage-stratified 300/300 (100%),
category-targeted 330/330 (100%), zero mismatches, plus UI-driven spot checks
that re-run sampled cases by actually clicking through the rendered app. See
`validation/README.md` for how to run it, including after any future change
to the app's logic.

## Status

Actively evolving MVP prototype. Clinical logic is grounded in the Universal Definition of Myocardial Infarction (UDMI), Fifth edition (2026); see the in-app reasoning trail and the About screen for citations behind any given output.

## License

MIT — see [LICENSE](LICENSE).

## Disclaimer

This software is provided for decision-support and educational purposes only. It is not a medical device, has not been reviewed or cleared by any regulatory body, and must not be used as a substitute for professional clinical judgment.
