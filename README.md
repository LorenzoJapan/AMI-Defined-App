# Acute MI Defined

A clinician-facing decision-support tool that walks through the **Universal Definition of Myocardial Infarction (UDMI), Fifth edition (2026)** to classify a case as Primary MI, Secondary MI, myocardial injury, or not established, with a full source-cited reasoning trail for every output.

**[Open the live app](index.html)** — single-file, runs entirely in the browser, no install required.

## What it does

1. **Diagnosis** — Four sequential questions, each answerable independently: clinical history consistent with an acute ischemic syndrome (ACS/USA or AMI), serial troponin values consistent with myocardial injury, ECG findings (STEMI / ischemia / new Q-waves / none), and whether an acute condition(s) could be contributing to myocardial demand-related ischemia (with a known-CAD follow-up when relevant). Fits on one screen with no scrolling, in every combination of answers.
2. **Coronary & Anatomical Evaluation** — Coronary evaluation (invasive angiography or CCTA — direct visualization of the coronary arteries) and anatomical evaluation (echocardiography, cardiac MRI, or nuclear imaging — wall motion and viability) are tracked as two independent evaluations, since a patient may receive one, the other, both via different tests, or neither. Within coronary evaluation, atherosclerosis grade is asked first; the acute-pathology question only appears when atherosclerosis is present.
3. **Diagnostic Summary** — The resulting classification, suggested next steps, and a tap-to-expand reasoning trail citing the specific UDMI box/criterion behind each line. Possible outcomes include Primary MI (Confirmed / Likely / working diagnosis of MINOCA, including automatic reclassification from Secondary MI when imaging identifies an acute coronary pathology), Secondary MI (Confirmed / Likely / Considered / Excluded), myocardial injury with mechanism undetermined (troponin and ischemic-evidence criteria are met, but imaging didn't confirm a Type 1 or Type 2 substrate), and not-MI/injury outcomes.

Each step includes a **Start new or edit current** link — opening a two-option choice (clear everything and start over, or keep editing what's already entered) rather than a single destructive reset — and Step 1 includes an **About** link with the full medical disclaimer and source citation.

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
coverage-stratified, and category-boundary-targeted). All passes to date:
300/300 (100%) agreement, zero mismatches. See `validation/README.md` for
how to run it, including after any future change to the app's logic.

## Status

Actively evolving MVP prototype. Clinical logic is grounded in the Universal Definition of Myocardial Infarction (UDMI), Fifth edition (2026); see the in-app reasoning trail and the About screen for citations behind any given output.

## License

MIT — see [LICENSE](LICENSE).

## Disclaimer

This software is provided for decision-support and educational purposes only. It is not a medical device, has not been reviewed or cleared by any regulatory body, and must not be used as a substitute for professional clinical judgment.
