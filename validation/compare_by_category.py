import json
from collections import Counter, defaultdict

cases = {c["case_id"]: c for c in json.load(open("cases.json"))}
app_results = {r["case_id"]: r for r in json.load(open("app_results.json"))}


from buckets import app_bucket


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
        "recentProcedure": c.get("recentProcedure"),
        "altCondition": c["altCondition"],
        "altSeverity": c.get("altSeverity"),
        "knownCAD": c["knownCAD"],
        "coronaryModality": c["imaging"]["coronaryModality"],
        "atherosclerosis": c["imaging"]["atherosclerosis"],
        "pathology": c["imaging"]["pathology"],
        "anatomicalModality": c["imaging"]["anatomicalModality"],
        "rwma": c["imaging"]["rwma"],
        "territory": c["imaging"].get("territory"),
        "app_category": app_r["category"],
        "app_tier": app_r["tier"],
        "app_bucket": a_bucket,
        "match": match,
    })
rows.sort(key=lambda r: r["case_id"])

n = len(rows)
n_match = sum(r["match"] for r in rows)
print(f"Overall accuracy vs. pre-determined target category: {n_match}/{n} = {100*n_match/n:.2f}%")

# Derived from the case set, so a newly added outcome category is reported
# automatically instead of being silently dropped from the summary.
buckets = sorted({r["target_bucket"] for r in rows})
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
    print(f"    hist={r['history']} trop={r['troponin']} ekg={r['ekg']} proc={r.get('recentProcedure')} "
          f"alt={r['altCondition']} sev={r.get('altSeverity')} knownCAD={r['knownCAD']} "
          f"coronaryModality={r['coronaryModality']} athero={r['atherosclerosis']} pathology={r['pathology']} "
          f"anatModality={r['anatomicalModality']} rwma={r['rwma']} territory={r.get('territory')}")

json.dump(rows, open("comparison_by_category.json", "w"), indent=2)
print("\nWrote comparison_by_category.json")
