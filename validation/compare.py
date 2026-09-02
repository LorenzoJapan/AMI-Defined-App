import json
from oracle import classify_oracle

cases = json.load(open("cases.json"))
app_results = {r["case_id"]: r for r in json.load(open("app_results.json"))}


from buckets import app_bucket


rows = []
for c in cases:
    cid = c["case_id"]
    oracle_r = classify_oracle(c)
    app_r = app_results[cid]
    a_bucket = app_bucket(app_r["category"], app_r["tier"])
    o_bucket = oracle_r["bucket"]
    match = (a_bucket == o_bucket)
    rows.append({
        "case_id": cid,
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
        "oracle_category": oracle_r["category"],
        "oracle_bucket": o_bucket,
        "app_category": app_r["category"],
        "app_tier": app_r["tier"],
        "app_bucket": a_bucket,
        "match": match,
    })

n = len(rows)
n_match = sum(r["match"] for r in rows)
print(f"Overall exact-bucket accuracy: {n_match}/{n} = {100*n_match/n:.2f}%")

# Confusion matrix
from collections import Counter, defaultdict
buckets = sorted(set(r["oracle_bucket"] for r in rows) | set(r["app_bucket"] for r in rows))
conf = defaultdict(Counter)
for r in rows:
    conf[r["oracle_bucket"]][r["app_bucket"]] += 1

print("\nConfusion matrix (rows=oracle truth, cols=app output):")
header = "%-24s" % "" + "".join("%-22s" % b for b in buckets)
print(header)
for ob in buckets:
    line = "%-24s" % ob
    for ab in buckets:
        line += "%-22s" % conf[ob][ab]
    print(line)

mismatches = [r for r in rows if not r["match"]]
print(f"\n{len(mismatches)} mismatches:")
for r in mismatches:
    print(f"  case {r['case_id']}: oracle={r['oracle_bucket']} ({r['oracle_category']}) vs app={r['app_bucket']} ({r['app_category']} / {r['app_tier']})")
    print(f"    hist={r['history']} trop={r['troponin']} ekg={r['ekg']} alt={r['altCondition']} knownCAD={r['knownCAD']} "
          f"coronaryModality={r['coronaryModality']} athero={r['atherosclerosis']} pathology={r['pathology']} "
          f"anatModality={r['anatomicalModality']} rwma={r['rwma']}")

json.dump(rows, open("comparison.json", "w"), indent=2)
print("\nWrote comparison.json")
