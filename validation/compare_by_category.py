import json
from collections import Counter, defaultdict

cases = {c["case_id"]: c for c in json.load(open("cases.json"))}
app_results = {r["case_id"]: r for r in json.load(open("app_results.json"))}


def app_bucket(category, tier):
    cat = category or ""
    tier = tier or ""
    if "Primary MI" in cat or cat.startswith("Reclassified: Primary MI"):
        return "primary_mi"
    if cat == "Myocardial Injury" and tier == "Secondary MI Excluded":
        return "secondary_mi_excluded"
    if cat == "Myocardial Injury" and tier == "Primary MI Excluded":
        return "myocardial_injury_primary_excluded"
    if cat == "Secondary MI":
        if tier == "Excluded":
            return "secondary_mi_excluded"
        return "secondary_mi"
    if cat == "Myocardial injury confirmed":
        return "myocardial_injury_undetermined"
    if cat == "Acute myocardial injury diagnosed":
        return "myocardial_injury"
    if cat in ("Not acute myocardial infarction or injury", "Troponin criterion not met"):
        return "not_mi_or_injury"
    if cat == "Diagnosis incomplete":
        return "incomplete"
    return "other:" + cat


rows = []
for cid, c in cases.items():
    target = c["target_bucket"]
    app_r = app_results[cid]
    a_bucket = app_bucket(app_r["category"], app_r["tier"])
    match = (a_bucket == target)
    rows.append({
        "case_id": cid,
        "target_bucket": target,
        "history": c["criteria"]["history"],
        "troponin": c["criteria"]["troponin"],
        "ekg": c["ekg"],
        "altCondition": c["altCondition"],
        "knownCAD": c["knownCAD"],
        "coronaryModality": c["imaging"]["coronaryModality"],
        "atherosclerosis": c["imaging"]["atherosclerosis"],
        "pathology": c["imaging"]["pathology"],
        "anatomicalModality": c["imaging"]["anatomicalModality"],
        "rwma": c["imaging"]["rwma"],
        "app_category": app_r["category"],
        "app_tier": app_r["tier"],
        "app_bucket": a_bucket,
        "match": match,
    })
rows.sort(key=lambda r: r["case_id"])

n = len(rows)
n_match = sum(r["match"] for r in rows)
print(f"Overall accuracy vs. pre-determined target category: {n_match}/{n} = {100*n_match/n:.2f}%")

buckets = ["primary_mi", "secondary_mi", "secondary_mi_excluded", "myocardial_injury_undetermined"]
print("\nPer-category accuracy:")
for b in buckets:
    sub = [r for r in rows if r["target_bucket"] == b]
    ok = sum(r["match"] for r in sub)
    print(f"  {b:32s} {ok}/{len(sub)}")

conf = defaultdict(Counter)
for r in rows:
    conf[r["target_bucket"]][r["app_bucket"]] += 1
all_seen = sorted(set(r["app_bucket"] for r in rows) | set(buckets))
print("\nConfusion matrix (rows=target, cols=app output):")
header = "%-32s" % "" + "".join("%-32s" % b for b in all_seen)
print(header)
for tb in buckets:
    line = "%-32s" % tb
    for ab in all_seen:
        line += "%-32s" % conf[tb][ab]
    print(line)

mismatches = [r for r in rows if not r["match"]]
print(f"\n{len(mismatches)} mismatches:")
for r in mismatches:
    print(f"  case {r['case_id']}: target={r['target_bucket']} vs app={r['app_bucket']} ({r['app_category']} / {r['app_tier']})")
    print(f"    hist={r['history']} trop={r['troponin']} ekg={r['ekg']} alt={r['altCondition']} knownCAD={r['knownCAD']} "
          f"coronaryModality={r['coronaryModality']} athero={r['atherosclerosis']} pathology={r['pathology']} "
          f"anatModality={r['anatomicalModality']} rwma={r['rwma']}")

json.dump(rows, open("comparison_by_category.json", "w"), indent=2)
print("\nWrote comparison_by_category.json")
