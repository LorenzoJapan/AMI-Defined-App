// Drives the REAL rendered UI (clicks, selects) for a sample of cases -- not
// direct state injection -- to confirm the on-screen Result matches what the
// direct classify() harness reported. Uses the untouched, shipped app file.
//
// Usage: node spotcheck_ui.js [cases.json] [comparison.json]
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const CASES_PATH = process.argv[2] || 'cases.json';
const COMPARISON_PATH = process.argv[3] || 'comparison.json';
const APP_PATH = path.join(__dirname, '..', 'index.html');
const cases = JSON.parse(fs.readFileSync(CASES_PATH, 'utf8'));
const compById = {};
for (const r of JSON.parse(fs.readFileSync(COMPARISON_PATH, 'utf8'))) compById[r.case_id] = r;
const ids = JSON.parse(fs.readFileSync('spotcheck_ids.json', 'utf8'));

async function runCase(page, c) {
  await page.evaluate(() => sessionStorage.clear());
  await page.reload();

  // --- Step 1: Diagnosis ---
  await page.click(`[data-hist="${c.criteria.history ? 'yes' : 'no'}"]`);
  await page.click(`[data-trop="${c.criteria.troponin}"]`);
  await page.waitForTimeout(30);
  if (c.criteria.troponin === 'acute') {
    await page.click(`[data-proc="${c.recentProcedure ? 'yes' : 'no'}"]`);
  }
  // ECG is multi-select: an empty list is the "None" toggle.
  if (!c.ekg || c.ekg.length === 0) {
    await page.click('[data-ekg="none"]');
  } else {
    for (const f of c.ekg) await page.click(`[data-ekg="${f}"]`);
  }
  await page.waitForTimeout(30);
  await page.click('#findings-continue');
  await page.waitForTimeout(80);

  // --- Step 2 (procedure branch): Post Procedure Related MI evaluation ---
  if (c.recentProcedure === true) {
    const proc = c.procedure || {};
    if (proc.type) await page.click(`[data-ptype="${proc.type}"]`);
    if (proc.setting) await page.click(`[data-pset="${proc.setting}"]`);
    await page.waitForTimeout(30);
    await page.click(`[data-psed="${proc.sedationDeterioration ? 'yes' : 'no'}"]`);
    await page.waitForTimeout(30);
    await page.selectOption('#proc-angio', proc.angio || 'not_done');
    await page.waitForTimeout(30);
    await page.click(`[data-prwma="${proc.rwma || 'not_done'}"]`);
    await page.waitForTimeout(30);
    await page.click('#procedure-continue');
    await page.waitForTimeout(120);

    const pCategory = await page.textContent('#result-category');
    const pTier = await page.textContent('#result-tier');
    return { category: pCategory.trim(), tier: pTier.trim() };
  }

  // --- Step 2: Clinical Context ---
  await page.click(`[data-alt="${c.altCondition ? 'yes' : 'no'}"]`);
  await page.waitForTimeout(30);
  if (c.altCondition) {
    await page.click(`[data-sev="${c.altSeverity || 'significant'}"]`);
    await page.click(`[data-cad="${c.knownCAD ? 'yes' : 'no'}"]`);
  }
  await page.waitForTimeout(30);
  await page.click('#context-continue');
  await page.waitForTimeout(80);

  if (c.imaging.coronaryModality !== 'none') {
    await page.selectOption('#img-coronary-modality', c.imaging.coronaryModality);
    await page.waitForTimeout(30);
    await page.click(`[data-athero="${c.imaging.atherosclerosis}"]`);
    await page.waitForTimeout(30);
    if (c.imaging.atherosclerosis === 'obstructive' || c.imaging.atherosclerosis === 'nonobstructive') {
      await page.selectOption('#img-acute-pathology', c.imaging.pathology);
    }
  }
  if (c.imaging.anatomicalModality !== 'none') {
    await page.selectOption('#img-anatomical-modality', c.imaging.anatomicalModality);
    await page.waitForTimeout(30);
    await page.click(`[data-rwma="${c.imaging.rwma || 'no'}"]`);
    await page.waitForTimeout(30);
    // Territory concordance only appears when there is a lesion AND a new RWMA.
    if (c.imaging.territory) {
      const visible = await page.isVisible('#territory-card');
      if (visible) await page.click(`[data-terr="${c.imaging.territory}"]`);
    }
  }
  await page.waitForTimeout(30);
  await page.click('#img-continue');
  await page.waitForTimeout(120);

  const category = await page.textContent('#result-category');
  const tier = await page.textContent('#result-tier');
  return { category: category.trim(), tier: tier.trim() };
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + APP_PATH);

  let allOk = true;
  for (const id of ids) {
    const c = cases.find(cc => cc.case_id === id);
    const ui = await runCase(page, c);
    const expected = compById[id];
    const ok = ui.category === expected.app_category && ui.tier === expected.app_tier;
    if (!ok) allOk = false;
    console.log(`case ${id}: UI="${ui.category} / ${ui.tier}"  direct="${expected.app_category} / ${expected.app_tier}"  ${ok ? 'MATCH' : 'MISMATCH <<<<'}`);
  }
  console.log(allOk ? '\nAll spot-checked UI results match direct-injection results.' : '\nSOME MISMATCHES FOUND.');
  await browser.close();
})();
