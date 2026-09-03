# Acute MI Defined

A clinician-facing decision-support tool that walks through the **Universal Definition of Myocardial Infarction (UDMI), Fifth edition (2026)** to classify a case as Primary MI, Secondary MI, Post Procedure Related MI, myocardial injury, or not established, with a full source-cited reasoning trail for every output.

**[Open the live app](index.html)** — single-file, runs entirely in the browser, no install required.

## What it does

1. **Clinical Presentation** — Clinical history consistent with an acute ischemic syndrome; the serial troponin *pattern* (not elevated / acute rise-fall / stable chronic elevation, since a stable elevation is chronic injury and never an acute event); a gate asking about any coronary procedure or cardiac surgery within 30 days; and ECG findings as a **multi-select**, since ischemic ST/T changes and new Q waves routinely coexist.
2. **Clinical Context** — Whether an acute condition capable of driving oxygen supply–demand mismatch is present, its severity (with explicit thresholds, since a mild anemia and a haemoglobin of 5 are not the same input), and known coronary artery disease. This is the question that splits the Primary from the Secondary pathway, so it is asked deliberately rather than as a bare binary.
3. **Coronary & Anatomical Evaluation** — Coronary evaluation (invasive angiography or CCTA) and anatomical evaluation (echocardiography, cardiac MRI, or nuclear) are tracked as two independent evaluations. Wall-motion findings distinguish new from old/chronic, because established scar is not evidence of an acute event; and when both a coronary lesion and a new wall-motion abnormality are present, the tool asks whether they involve the same territory — the distinction between a culprit lesion and a bystander.
4. **Diagnostic Summary** — The classification, suggested next steps, and a tap-to-expand reasoning trail citing the specific UDMI box/criterion behind each line. Trail entries distinguish *met*, *not met*, *assumed*, and *not assessed*, so a criterion nobody looked for is never displayed as a criterion that was ruled out.

### What it will and won't conclude

The tool holds two lines strictly. Troponin alone is never an infarction: acute injury with no ischemic evidence from history, ECG, or imaging returns myocardial injury, on both pathways. And nothing is *excluded* on a workup that could not have excluded it — obstructive CAD and acute coronary pathology can only be scored by visualising the coronary arteries, so without a coronary study the result is "workup incomplete" rather than a falsely reassuring exclusion, and MINOCA (an angiographic diagnosis by definition) is unavailable.

Outcomes include Primary MI (Confirmed / Likely / MINOCA working diagnosis, including automatic reclassification from Secondary MI when imaging identifies an acute coronary pathology), Secondary MI (Confirmed / Likely / Considered), STEMI with non-obstructive coronaries (flagging Takotsubo, myocarditis and pericarditis as the live differential once the angiogram is clean), myocardial injury with mechanism undetermined, myocardial injury with Primary or Secondary MI excluded, chronic myocardial injury, and Post Procedure Related MI, which is detected and routed out of scope rather than silently forced into a Primary or Secondary MI verdict.

Each step includes a **Start new or edit current** link — opening a two-option choice (clear everything and start over, or keep editing what's already entered) rather than a single destructive reset — and Step 1 includes an **About** link carrying the full medical disclaimer, the source citation, the documented confidence-tier ladder, and an explicit statement of scope.

## Design principles

- **No patient-identifying information is stored or transmitted.** All state lives in the browser's `localStorage` on the device it's used on; there is no backend and nothing is sent over the network.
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
coverage-stratified, and category-boundary-targeted) spanning all ten of the
app's distinct outcomes. All passes to date: 300/300 (100%) agreement, zero
mismatches, plus UI-driven spot checks that re-run sampled cases by actually
clicking through the rendered app. See `validation/README.md` for
how to run it, including after any future change to the app's logic.

## Status

Actively evolving MVP prototype. Clinical logic is grounded in the Universal Definition of Myocardial Infarction (UDMI), Fifth edition (2026); see the in-app reasoning trail and the About screen for citations behind any given output.

## License

MIT — see [LICENSE](LICENSE).

## Disclaimer

This software is provided for decision-support and educational purposes only. It is not a medical device, has not been reviewed or cleared by any regulatory body, and must not be used as a substitute for professional clinical judgment.
