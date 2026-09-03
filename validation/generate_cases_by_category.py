"""
300 cases whose ground-truth category is fixed BY CONSTRUCTION -- each block
independently engineered to satisfy the exact clinical constraints for one
outcome, rather than sampled randomly and classified after the fact. Every
input that isn't load-bearing for the target category (which ECG findings,
which modality, which specific pathology, known-CAD, severity, etc.) is still
varied for realism and coverage.

The constraints below are derived directly from the Fifth UDMI Box 3/4
criteria (the same reasoning as oracle.py, restated here as generation rules
rather than as a classifier) -- independent of the app's own code.

Outcome space covered (330 total):
    primary_mi                          60
    secondary_mi                        48
    secondary_mi_excluded               36
    myocardial_injury_undetermined      36
    myocardial_injury_primary_excluded  24
    workup_incomplete                   24
    myocardial_injury                   24
    chronic_injury                      18
    procedure_related                   18
    procedure_excluded                  12
    procedure_workup_incomplete         12
    procedure_no_trigger                 6
    stemi_nonobstructive                12

Post Procedure Related MI (Fifth UDMI Box 5 / Figure 6) is its own four-way
outcome space, not a single bucket: confirmed, a complication without MI,
workup incomplete, or no qualifying working-diagnosis trigger at all -- see
block I below.

No real patient data of any kind.
"""
import json
import random
from collections import Counter
from oracle import classify_oracle

SEED = 1788371500
rng = random.Random(SEED)

PATHOLOGY_VALUES = [
    "atherothrombosis", "scad", "vasospasm", "embolism",
    "restenosis_gt30", "stent_thrombosis_gt30", "graft_failure_gt30",
]


def base(hist, trop, ekg, recent_procedure, alt, alt_severity, known_cad,
         coronary_modality, atherosclerosis, pathology,
         anatomical_modality, rwma, territory=None, procedure=None):
    return {
        "criteria": {"history": hist, "troponin": trop},
        "ekg": ekg,
        "recentProcedure": recent_procedure,
        "altCondition": alt,
        "altSeverity": alt_severity,
        "knownCAD": known_cad,
        "imaging": {
            "coronaryModality": coronary_modality,
            "atherosclerosis": atherosclerosis,
            "pathology": pathology,
            "anatomicalModality": anatomical_modality,
            "rwma": rwma,
            "territory": territory,
        },
        "procedure": procedure or {"type": None, "setting": None,
                                    "sedationDeterioration": None, "angio": None, "rwma": None},
    }


# ---- ECG building blocks (multi-select: a list of findings) ----
def ekg_none():
    return []

def ekg_ischemic_no_stemi():
    """Non-empty, no STEMI -- ischemic evidence present."""
    return rng.choice([["ischemia"], ["qwaves"], ["ischemia", "qwaves"]])

def ekg_with_stemi():
    extra = rng.choice([[], ["ischemia"], ["qwaves"], ["ischemia", "qwaves"]])
    return ["stemi"] + extra

def ekg_any():
    return rng.choice([ekg_none(), ekg_ischemic_no_stemi(), ekg_with_stemi()])


# ---- Coronary-evaluation building blocks ----
def coronary_with_pathology():
    """pathology_found = True."""
    return rng.choice(["angiography", "ccta"]), rng.choice(["nonobstructive", "obstructive"]), rng.choice(PATHOLOGY_VALUES)

def coronary_obstructive_no_pathology():
    return rng.choice(["angiography", "ccta"]), "obstructive", "none"

def coronary_nonobstructive_no_pathology():
    return rng.choice(["angiography", "ccta"]), "nonobstructive", "none"

def coronary_clean_done():
    return rng.choice(["angiography", "ccta"]), "none", "none"

def coronary_negative_done():
    """Coronary study performed, nothing qualifying found."""
    return rng.choice([coronary_clean_done, coronary_nonobstructive_no_pathology])()

def coronary_not_done():
    return "none", None, "none"


# ---- Anatomical-evaluation building blocks ----
def anatomical_rwma_new():
    return rng.choice(["echo", "cmr", "nuclear"]), "new"

def anatomical_rwma_negative():
    """Study performed; either nothing, or an old/chronic abnormality that does not count."""
    return rng.choice(["echo", "cmr", "nuclear"]), rng.choice(["no", "chronic"])

def anatomical_not_done():
    return "none", None


def severity():
    return rng.choice(["mild", "significant"])

def territory_for(athero, rwma):
    """The app only asks about concordance when there is a lesion AND a new RWMA."""
    if rwma == "new" and athero in ("obstructive", "nonobstructive"):
        return rng.choice([None, "unknown", "concordant", "discordant"])
    return None


# ---- Post Procedure Related MI building blocks (Fifth UDMI Box 5 / Figure 6) ----
ANGIO_DELAYED_VALUES = ["restenosis_recoil", "stent_thrombosis", "graft_failure"]
ANGIO_IMMEDIATE_VALUES = ["side_branch_dissection_etc", "stent_thrombosis", "graft_failure"]

def proc_trigger():
    """At least one Box 5 working-diagnosis trigger -- history, ECG, or
    unexplained sedation deterioration -- varied across the three. Returns
    (hist, ekg, sedation_flag)."""
    choice = rng.choice(["hist", "ekg", "sedation"])
    if choice == "hist":
        return True, ekg_none(), False
    if choice == "ekg":
        return False, ekg_ischemic_no_stemi(), False
    return False, ekg_none(), True

def proc_type():
    return rng.choice(["percutaneous", "surgical"])


cases = []

# ======================================================================
# A. PRIMARY MI (60) -- alt=False, acute troponin, no recent procedure
# ======================================================================
# A1 (12): pre-catheterization STEMI -- diagnostic on the ECG alone.
for _ in range(12):
    am, rwma = rng.choice([anatomical_rwma_new, anatomical_rwma_negative, anatomical_not_done])()
    cases.append(("primary_mi", base(rng.random() < 0.5, "acute", ekg_with_stemi(), False, False, None, None,
                                     "none", None, "none", am, rwma)))

# A2 (12): acute coronary pathology identified on coronary evaluation.
for _ in range(12):
    cm, ath, path = coronary_with_pathology()
    am, rwma = rng.choice([anatomical_rwma_new, anatomical_rwma_negative, anatomical_not_done])()
    cases.append(("primary_mi", base(rng.random() < 0.5, "acute", ekg_any(), False, False, None, None,
                                     cm, ath, path, am, rwma, territory_for(ath, rwma))))

# A3 (12): new RWMA / viability loss (no acute pathology).
for _ in range(12):
    cm, ath, path = rng.choice([coronary_negative_done, coronary_not_done])()
    am, rwma = anatomical_rwma_new()
    ekg = rng.choice([ekg_none(), ekg_ischemic_no_stemi()])   # STEMI handled in A1/J
    cases.append(("primary_mi", base(rng.random() < 0.5, "acute", ekg, False, False, None, None,
                                     cm, ath, path, am, rwma, territory_for(ath, rwma))))

# A4 (12): obstructive CAD without a separately identified acute pathology.
for _ in range(12):
    cm, ath, path = coronary_obstructive_no_pathology()
    am, rwma = rng.choice([anatomical_rwma_negative, anatomical_not_done])()
    cases.append(("primary_mi", base(rng.random() < 0.5, "acute", rng.choice([ekg_none(), ekg_ischemic_no_stemi()]),
                                     False, False, None, None, cm, ath, path, am, rwma)))

# A5 (12): clinical/ECG grounds -- no coronary study, so MINOCA is unavailable.
#          Requires some clinical or ECG evidence, and no STEMI (see A1).
for _ in range(12):
    hist = rng.random() < 0.5
    ekg = ekg_ischemic_no_stemi() if not hist else rng.choice([ekg_none(), ekg_ischemic_no_stemi()])
    am, rwma = rng.choice([anatomical_rwma_negative, anatomical_not_done])()
    cases.append(("primary_mi", base(hist, "acute", ekg, False, False, None, None,
                                     "none", None, "none", am, rwma)))

# ======================================================================
# B. SECONDARY MI (48) -- alt=True, no acute coronary pathology
# ======================================================================
# B1 (24): confirmed by obstructive CAD and/or new RWMA.
for _ in range(24):
    if rng.random() < 0.5:
        cm, ath, path = coronary_obstructive_no_pathology()
        am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative, anatomical_rwma_new])()
    else:
        cm, ath, path = rng.choice([coronary_not_done, coronary_negative_done])()
        am, rwma = anatomical_rwma_new()
    cases.append(("secondary_mi", base(rng.random() < 0.5, "acute", ekg_any(), False, True, severity(),
                                       rng.random() < 0.5, cm, ath, path, am, rwma, territory_for(ath, rwma))))

# B2 (24): clinical impression, no imaging yet -- requires ischemic evidence.
for _ in range(24):
    hist = rng.random() < 0.5
    ekg = ekg_any() if hist else rng.choice([ekg_ischemic_no_stemi(), ekg_with_stemi()])
    cases.append(("secondary_mi", base(hist, "acute", ekg, False, True, severity(), rng.random() < 0.5,
                                       "none", None, "none", "none", None)))

# ======================================================================
# C. SECONDARY MI EXCLUDED (36) -- alt=True, coronary study DONE and
#    negative, no ischemic evidence anywhere. Coronary evaluation is
#    mandatory: without it the answer is "workup incomplete" (block F).
# ======================================================================
for _ in range(36):
    cm, ath, path = coronary_negative_done()
    am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative])()
    cases.append(("secondary_mi_excluded", base(False, "acute", ekg_none(), False, True, severity(),
                                                rng.random() < 0.5, cm, ath, path, am, rwma)))

# ======================================================================
# D. MYOCARDIAL INJURY, MECHANISM UNDETERMINED (36) -- alt=True, imaging
#    done and negative, but history and/or ECG already establish ischemia.
# ======================================================================
evidence_patterns = ([("hist_only",)] * 12 + [("ekg_only",)] * 12 + [("both",)] * 12)
rng.shuffle(evidence_patterns)
for pattern in evidence_patterns:
    cm, ath, path = rng.choice([coronary_negative_done, coronary_not_done])()
    am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative])()
    if cm == "none" and am == "none":       # guarantee SOME imaging happened
        am, rwma = anatomical_rwma_negative()
    if pattern[0] == "hist_only":
        hist, ekg = True, ekg_none()
    elif pattern[0] == "ekg_only":
        hist, ekg = False, rng.choice([ekg_ischemic_no_stemi(), ekg_with_stemi()])
    else:
        hist, ekg = True, rng.choice([ekg_ischemic_no_stemi(), ekg_with_stemi()])
    cases.append(("myocardial_injury_undetermined",
                  base(hist, "acute", ekg, False, True, severity(), rng.random() < 0.5,
                       cm, ath, path, am, rwma)))

# ======================================================================
# E. MYOCARDIAL INJURY / PRIMARY MI EXCLUDED (24) -- alt=False, coronary
#    study DONE and negative, no evidence of ischemia anywhere.
# ======================================================================
for _ in range(24):
    cm, ath, path = coronary_negative_done()
    am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative])()
    cases.append(("myocardial_injury_primary_excluded",
                  base(False, "acute", ekg_none(), False, False, None, None, cm, ath, path, am, rwma)))

# ======================================================================
# F. WORKUP INCOMPLETE (24) -- no ischemic evidence, an anatomical study
#    was done but the coronaries were never visualised, so neither
#    "excluded" verdict is available on either pathway.
# ======================================================================
for i in range(24):
    am, rwma = anatomical_rwma_negative()
    alt = (i % 2 == 0)
    cases.append(("workup_incomplete",
                  base(False, "acute", ekg_none(), False, alt, severity() if alt else None,
                       (rng.random() < 0.5) if alt else None, "none", None, "none", am, rwma)))

# ======================================================================
# G. ACUTE MYOCARDIAL INJURY, no ischemic evidence, no imaging at all (24)
# ======================================================================
for i in range(24):
    alt = (i % 2 == 0)
    cases.append(("myocardial_injury",
                  base(False, "acute", ekg_none(), False, alt, severity() if alt else None,
                       (rng.random() < 0.5) if alt else None, "none", None, "none", "none", None)))

# ======================================================================
# H. CHRONIC MYOCARDIAL INJURY (18) -- stable elevation, no rise/fall.
#    Short-circuits before everything else, so all other inputs vary freely.
# ======================================================================
for _ in range(18):
    cm, ath, path = rng.choice([coronary_with_pathology, coronary_obstructive_no_pathology,
                                coronary_negative_done, coronary_not_done])()
    am, rwma = rng.choice([anatomical_rwma_new, anatomical_rwma_negative, anatomical_not_done])()
    alt = rng.random() < 0.5
    cases.append(("chronic_injury",
                  base(rng.random() < 0.5, "chronic", ekg_any(), None, alt,
                       severity() if alt else None, (rng.random() < 0.5) if alt else None,
                       cm, ath, path, am, rwma, territory_for(ath, rwma))))

# ======================================================================
# I. POST PROCEDURE RELATED MI (48 total) -- acute injury within 30 days of a
#    coronary procedure or cardiac surgery, adjudicated against Fifth UDMI
#    Box 5 / Figure 6 rather than the Primary/Secondary criteria. Imaging and
#    alt-condition fields outside `procedure` are irrelevant here -- the
#    procedure gate fires before either pathway is reached -- so they're left
#    at defaults.
# ======================================================================
def proc_case(bucket, hist, ekg, sedation, procedure):
    return (bucket, base(hist, "acute", ekg, True, False, None, None,
                         "none", None, "none", "none", None, procedure=procedure))

# I1 (6): immediate/evolving-MI setting, AND-branch -- complication + new RWMA.
for _ in range(6):
    hist, ekg, sed = proc_trigger()
    cases.append(proc_case("procedure_related", hist, ekg, sed, {
        "type": proc_type(), "setting": "immediate", "sedationDeterioration": sed,
        "angio": rng.choice(ANGIO_IMMEDIATE_VALUES), "rwma": "new"}))

# I2 (6): delayed setting, OR-branch confirmed via angiography alone.
for _ in range(6):
    hist, ekg, sed = proc_trigger()
    cases.append(proc_case("procedure_related", hist, ekg, sed, {
        "type": proc_type(), "setting": "delayed", "sedationDeterioration": sed,
        "angio": rng.choice(ANGIO_DELAYED_VALUES), "rwma": rng.choice(["not_done", "no"])}))

# I3 (6): delayed setting, OR-branch confirmed via imaging alone.
for _ in range(6):
    hist, ekg, sed = proc_trigger()
    cases.append(proc_case("procedure_related", hist, ekg, sed, {
        "type": proc_type(), "setting": "delayed", "sedationDeterioration": sed,
        "angio": rng.choice(["not_done", "none"]), "rwma": "new"}))

# I4 (6): immediate setting -- complication found, but no new RWMA to
#         corroborate it -> "Complication without Myocardial Infarction".
for _ in range(6):
    hist, ekg, sed = proc_trigger()
    cases.append(proc_case("procedure_excluded", hist, ekg, sed, {
        "type": proc_type(), "setting": "immediate", "sedationDeterioration": sed,
        "angio": rng.choice(ANGIO_IMMEDIATE_VALUES), "rwma": "no"}))

# I5 (6): both angiography and imaging done, neither shows anything -- the
#         event is unrelated to the index procedure.
for _ in range(6):
    hist, ekg, sed = proc_trigger()
    cases.append(proc_case("procedure_excluded", hist, ekg, sed, {
        "type": proc_type(), "setting": rng.choice(["immediate", "delayed"]),
        "sedationDeterioration": sed, "angio": "none", "rwma": "no"}))

# I6 (6): immediate setting, only one of angiography/imaging performed --
#         Figure 6's AND-branch can't be settled on half a workup.
for _ in range(6):
    hist, ekg, sed = proc_trigger()
    missing_angio = rng.random() < 0.5
    cases.append(proc_case("procedure_workup_incomplete", hist, ekg, sed, {
        "type": proc_type(), "setting": "immediate", "sedationDeterioration": sed,
        "angio": "not_done" if missing_angio else rng.choice(ANGIO_IMMEDIATE_VALUES + ["none"]),
        "rwma": rng.choice(["no", "new"]) if missing_angio else "not_done"}))

# I7 (6): delayed setting, neither angiography nor imaging performed at all.
for _ in range(6):
    hist, ekg, sed = proc_trigger()
    cases.append(proc_case("procedure_workup_incomplete", hist, ekg, sed, {
        "type": proc_type(), "setting": "delayed", "sedationDeterioration": sed,
        "angio": "not_done", "rwma": "not_done"}))

# I8 (6): no qualifying working-diagnosis trigger at all -- injury present,
#         but no symptoms, no ECG changes, no sedation-deterioration.
for _ in range(6):
    cases.append(proc_case("procedure_no_trigger", False, ekg_none(), False, {
        "type": proc_type(), "setting": None, "sedationDeterioration": False,
        "angio": None, "rwma": None}))

# ======================================================================
# J. STEMI WITH NON-OBSTRUCTIVE CORONARIES (12) -- the mimic pathway. The
#    pre-cath STEMI short-circuit must NOT fire once the angiogram is in.
# ======================================================================
for _ in range(12):
    cm, ath, path = coronary_negative_done()
    am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative])()
    cases.append(("stemi_nonobstructive",
                  base(rng.random() < 0.5, "acute", ekg_with_stemi(), False, False, None, None,
                       cm, ath, path, am, rwma)))


assert len(cases) == 330, len(cases)

# Self-check: does the independent oracle agree with each case's intended
# target bucket, before the app is ever touched? A disagreement here means
# the construction logic above and oracle.py's reasoning have diverged --
# fix that first, since running the app against a bad target proves nothing.
oracle_mismatches = []
for target_bucket, c in cases:
    oc = classify_oracle(c)
    if oc["bucket"] != target_bucket:
        oracle_mismatches.append((target_bucket, oc["bucket"], oc["category"], c))
if oracle_mismatches:
    print(f"ORACLE SELF-CHECK FAILED for {len(oracle_mismatches)} of {len(cases)} cases:")
    for t, ob, oc_cat, c in oracle_mismatches[:20]:
        print(f"  intended={t} oracle={ob} ({oc_cat}) -- case={json.dumps(c)}")
    raise SystemExit("Generator/oracle disagreement -- fix before running the app.")
print(f"Oracle self-check passed: all {len(cases)} cases agree with oracle.py's independent classification.")

rng.shuffle(cases)

out = []
for i, (target_bucket, c) in enumerate(cases, start=1):
    c["case_id"] = i
    c["target_bucket"] = target_bucket
    out.append(c)
out.sort(key=lambda c: c["case_id"])

with open("cases.json", "w") as f:
    json.dump(out, f, indent=2)

print("Generated", len(out), "cases ->", "cases.json")
print(Counter(c["target_bucket"] for c in out))
