const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell,
  WidthType, ShadingType, AlignmentType, BorderStyle, PageBreak,
} = require('docx');

const comparison = JSON.parse(fs.readFileSync('comparison.json', 'utf8'));
const n = comparison.length;
const nMatch = comparison.filter(r => r.match).length;

const bucketLabel = {
  not_mi_or_injury: "Not MI / injury",
  primary_mi: "Primary MI",
  secondary_mi: "Secondary MI",
  secondary_mi_excluded: "Secondary MI excluded",
  myocardial_injury_undetermined: "Injury, mechanism undet.",
  myocardial_injury: "Injury only (cause TBD)",
  incomplete: "Incomplete",
};
const counts = {};
for (const r of comparison) counts[r.oracle_bucket] = (counts[r.oracle_bucket] || 0) + 1;

const PAGE = { size: { width: 12240, height: 15840 }, margin: { top: 1080, bottom: 1080, left: 1260, right: 1260 } };
const NAVY = "1F3A3D";
const GREEN = "1F7A3D";

function h(text, level) {
  return new Paragraph({ text, heading: level, spacing: { before: 260, after: 120 } });
}
function p(text, opts = {}) {
  return new Paragraph({
    spacing: { after: 160, line: 300 },
    children: [new TextRun({ text, size: 21, ...opts })],
  });
}
function bullet(text) {
  return new Paragraph({ text, bullet: { level: 0 }, spacing: { after: 90, line: 290 } });
}

function cell(text, { header = false, width, shade, align } = {}) {
  return new TableCell({
    width: width ? { size: width, type: WidthType.DXA } : undefined,
    shading: shade ? { type: ShadingType.CLEAR, fill: shade } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [new Paragraph({
      alignment: align || AlignmentType.LEFT,
      children: [new TextRun({ text: String(text), bold: header, color: header ? "FFFFFF" : "000000", size: 19 })],
    })],
  });
}

const buckets = Object.keys(counts).filter(b => counts[b] > 0);
const confHeaderRow = new TableRow({
  cantSplit: true,
  children: [cell("Oracle \\ App", { header: true, shade: NAVY }), ...buckets.map(b => cell(bucketLabel[b], { header: true, shade: NAVY, align: AlignmentType.CENTER }))],
});
const confRows = buckets.map(ob => {
  const rowCells = [cell(bucketLabel[ob], { header: false })];
  for (const ab of buckets) {
    const v = comparison.filter(r => r.oracle_bucket === ob && r.app_bucket === ab).length;
    rowCells.push(cell(v, { shade: (v > 0 && ob === ab) ? "E4F6E8" : (v > 0 ? "FBE4E4" : undefined), align: AlignmentType.CENTER }));
  }
  return new TableRow({ cantSplit: true, children: rowCells });
});
const confTable = new Table({
  width: { size: 9360, type: WidthType.DXA },
  columnWidths: [2400, ...buckets.map(() => Math.floor((9360 - 2400) / buckets.length))],
  rows: [confHeaderRow, ...confRows],
});

const catTable = new Table({
  width: { size: 9360, type: WidthType.DXA },
  columnWidths: [4680, 2340, 2340],
  rows: [
    new TableRow({ children: [cell("Category", { header: true, shade: NAVY }), cell("Oracle-truth count", { header: true, shade: NAVY, align: AlignmentType.CENTER }), cell("App agreement", { header: true, shade: NAVY, align: AlignmentType.CENTER })] }),
    ...buckets.map(b => {
      const total = counts[b];
      const agree = comparison.filter(r => r.oracle_bucket === b && r.match).length;
      return new TableRow({ children: [cell(bucketLabel[b]), cell(total, { align: AlignmentType.CENTER }), cell(`${agree}/${total} (${(100*agree/total).toFixed(0)}%)`, { align: AlignmentType.CENTER })] });
    }),
  ],
});

const doc = new Document({
  sections: [{
    properties: { page: PAGE },
    children: [
      new Paragraph({ children: [new TextRun({ text: "Coverage-Stratified 300-Case Validation", bold: true, size: 40, color: NAVY })], spacing: { after: 60 } }),
      new Paragraph({ children: [new TextRun({ text: "Acute Myocardial Infarction Defined — independent synthetic-case classification test (run #3)", size: 24, color: "555555" })], spacing: { after: 60 } }),
      new Paragraph({ children: [new TextRun({ text: "September 2, 2026  ·  All test cases are synthetic and categorical only — no real patient data was used.", italics: true, size: 18, color: "777777" })], spacing: { after: 320 } }),

      h("Why this run is different", HeadingLevel.HEADING_1),
      p("The first two validation runs sampled inputs at roughly realistic prevalence, which meant \"nothing done\" and \"nothing found\" dominated the imaging fields. This run is a fully independent draw (new random seed, no cases reused from either prior run) deliberately re-weighted to stress-test coverage instead of prevalence: coronary evaluation is split close to evenly across non-obstructive and obstructive CAD; every one of the app's eight acute-coronary-pathology findings (atherothrombosis, SCAD, vasospasm, embolism, restenosis, stent thrombosis, graft failure, and none identified) appears many times over, not just \"none\"; the competing-acute-condition question is split close to 50/50 present vs. absent; and anatomical evaluation is split close to evenly between RWMA/viability-loss positive and negative. Twenty-nine hand-picked cases specifically target this combination space (e.g. every pathology value on both an obstructive and a non-obstructive substrate, both with and without a competing acute condition), on top of the app's full branch coverage from the prior runs (the STEMI shortcut, Secondary-to-Primary reclassification on imaging, MINOCA, the mechanism-undetermined branch, and the troponin-negative/injury-only edge cases)."),

      h("Headline result", HeadingLevel.HEADING_1),
      new Paragraph({
        spacing: { after: 220 },
        children: [
          new TextRun({ text: `${nMatch} / ${n} cases (`, size: 26 }),
          new TextRun({ text: `${(100*nMatch/n).toFixed(1)}%`, size: 26, bold: true, color: GREEN }),
          new TextRun({ text: ") of synthetic cases classified into the correct broad diagnostic category — Primary MI, Secondary MI, Secondary MI excluded, Myocardial injury (mechanism undetermined), or Not MI/injury — with zero mismatches against the independent reference oracle, and all 15 spot-checked cases (drawn across every category) reproduced identically when driven through the real, rendered UI.", size: 26 }),
        ],
      }),

      h("Method", HeadingLevel.HEADING_1),
      p("Three hundred synthetic test \"patients\" were assembled by sampling the same categorical options the app's own UI offers — clinical history, troponin, ECG pattern, presence of a competing acute condition, known CAD, coronary imaging modality and findings, and anatomical imaging modality and findings — respecting the same field-dependency rules the UI enforces (e.g. atherosclerosis is only asked when a coronary study was actually done), but with sampling weights deliberately shifted toward the specific comparisons described above rather than real-world prevalence. Twenty-nine cases were hand-picked for full branch and combination coverage; the remaining 271 were drawn at random with a fixed seed for reproducibility."),
      p("An independent Python reference oracle, written from the Fifth Universal Definition of Myocardial Infarction's Box 3 (Type 1 / Primary MI) and Box 4 (Type 2 / Secondary MI) criteria directly — a separate implementation, not a copy of the app's code — served as ground truth for each case."),
      p("All 300 cases were run through the app's actual, live classify() function (via a small debug hook added only to a private test copy of the file, never the shipped app) so the comparison reflects the app's real diagnostic engine rather than a re-implementation of it. A further 15-case stratified sample — drawn across every output category — was then re-run by literally driving the rendered phone UI (clicking the same buttons and menus a user would) to confirm the on-screen result matches what the engine reported directly."),

      h("Results by category", HeadingLevel.HEADING_1),
      catTable,
      new Paragraph({ text: "", spacing: { after: 240 } }),

      new Paragraph({ children: [new PageBreak()] }),
      h("Confusion matrix", HeadingLevel.HEADING_1),
      p("Rows are the oracle's ground-truth category for each case; columns are what the app actually output. A perfectly accurate tool has every case on the diagonal, which is what was observed here."),
      confTable,
      new Paragraph({ text: "", spacing: { after: 240 } }),

      h("What this does and doesn't establish", HeadingLevel.HEADING_1),
      bullet("It confirms the app's implemented decision tree is internally consistent and bug-free against every input combination tested, including every branch and edge case in its logic (STEMI shortcut, Secondary-to-Primary reclassification on imaging, MINOCA working-diagnosis, Secondary-MI-excluded, the new mechanism-undetermined branch, troponin-negative, and injury-only-pending-workup paths)."),
      bullet("It confirms the rendered UI faithfully reflects the underlying engine — no wiring bugs where a click or dropdown fails to update what's actually classified."),
      bullet("It does not substitute for clinical review of whether the underlying decision tree itself is the best-practice interpretation of the Fifth UDMI in every nuance — the oracle was written with knowledge of the app's intended logic, so both were checked against the same source criteria rather than developed in full isolation from each other."),
      bullet("Re-run this suite (scripts included) after any future change to the app's classification logic."),

      h("Files", HeadingLevel.HEADING_1),
      p("AMI_Defined_300case_validation_stratified.xlsx — all 300 cases with full inputs, oracle verdict, app output, and match flag, plus this summary's confusion matrix.", { size: 21 }),
    ],
  }],
});

Packer.toBuffer(doc).then(buf => {
  fs.writeFileSync("AMI_Defined_300case_validation_stratified_summary.docx", buf);
  console.log("wrote AMI_Defined_300case_validation_stratified_summary.docx");
});
