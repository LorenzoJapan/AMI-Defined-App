// Runs a set of synthetic cases through the REAL app logic: builds a
// throwaway test copy of ../index.html with one small debug hook added (the
// app wraps everything in an IIFE, so `state`/`classify()` aren't reachable
// from outside by default), loads it in a headless browser, then for each
// case injects the state object directly (bypassing UI clicks for speed) and
// invokes the page's actual in-context classify() function, capturing its
// verdict. No app logic is altered -- only a debug entry point is appended,
// and only to the throwaway copy; ../index.html itself is never touched.
//
// Usage: node run_app.js [cases.json] [app_results.json]
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const CASES_PATH = process.argv[2] || 'cases.json';
const OUT_PATH = process.argv[3] || 'app_results.json';
const APP_PATH = path.join(__dirname, '..', 'index.html');
const HOOK_PATH = path.join(__dirname, '.mi-navigator-test.html'); // gitignored, throwaway

const HOOK = `
window.__runOracleCase = function(caseData){
  state.criteria.history = caseData.criteria.history;
  state.criteria.troponin = caseData.criteria.troponin;
  state.ekg = caseData.ekg;
  state.recentProcedure = caseData.recentProcedure;
  state.altCondition = caseData.altCondition;
  state.altSeverity = caseData.altSeverity;
  state.knownCAD = caseData.knownCAD;
  state.imaging.coronaryModality = caseData.imaging.coronaryModality;
  state.imaging.atherosclerosis = caseData.imaging.atherosclerosis;
  state.imaging.pathology = caseData.imaging.pathology;
  state.imaging.anatomicalModality = caseData.imaging.anatomicalModality;
  state.imaging.rwma = caseData.imaging.rwma;
  state.imaging.territory = caseData.imaging.territory;
  var proc = caseData.procedure || {};
  state.procedure.type = proc.type != null ? proc.type : null;
  state.procedure.setting = proc.setting != null ? proc.setting : null;
  state.procedure.sedationDeterioration = proc.sedationDeterioration != null ? proc.sedationDeterioration : null;
  state.procedure.angio = proc.angio != null ? proc.angio : null;
  state.procedure.rwma = proc.rwma != null ? proc.rwma : null;
  var r = classify();
  return { category: r.category, tier: r.tier, tone: r.tone, tierClass: r.tierClass, code: r.code };
};
`;

function buildHookFile() {
  const html = fs.readFileSync(APP_PATH, 'utf8');
  const marker = '})();\n</script>';
  if (html.split(marker).length - 1 !== 1) {
    throw new Error('Expected exactly one closing "})();\\n</script>" in index.html -- app structure may have changed.');
  }
  fs.writeFileSync(HOOK_PATH, html.replace(marker, HOOK + marker));
}

(async () => {
  const cases = JSON.parse(fs.readFileSync(CASES_PATH, 'utf8'));
  buildHookFile();

  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + HOOK_PATH);
  await page.evaluate(() => sessionStorage.clear());
  await page.reload();

  const results = [];
  for (const c of cases) {
    const verdict = await page.evaluate((caseData) => window.__runOracleCase(caseData), c);
    results.push(Object.assign({ case_id: c.case_id }, verdict));
  }

  fs.writeFileSync(OUT_PATH, JSON.stringify(results, null, 2));
  console.log(`Ran ${results.length} cases through the live app -> ${OUT_PATH}`);
  await browser.close();
  fs.unlinkSync(HOOK_PATH);
})();
