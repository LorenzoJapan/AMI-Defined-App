"""
300 cases whose ground-truth category is fixed BY CONSTRUCTION -- 75 cases
each, independently engineered to satisfy the exact clinical constraints for
Primary MI, Secondary MI, Secondary MI excluded, and Myocardial injury with
mechanism undetermined -- rather than sampled randomly and classified after
the fact. Every input combination that isn't load-bearing for the target
category (ECG pattern, which modality was used, which specific pathology,
known-CAD, etc.) is still varied for realism and coverage.

The constraints below are derived directly from the Fifth UDMI Box 3/4
criteria (the same reasoning in oracle.py, restated here as generation rules
rather than a classifier) -- independent of the app's own code. All fields
require the troponin injury criterion to be met (every case here is
troponin-positive), since none of these four target categories are reachable
without it.

No real patient data of any kind.
"""
import json
import random

SEED = 1788318929
rng = random.Random(SEED)

EKG_NON_STEMI = ["ischemia", "qwaves", "none"]
PATHOLOGY_VALUES = [
    "atherothrombosis", "scad", "vasospasm", "embolism",
    "restenosis_gt30", "stent_thrombosis_gt30", "graft_failure_gt30",
]


def base(hist, ekg, alt, known_cad, coronary_modality, atherosclerosis, pathology,
         anatomical_modality, rwma):
    return {
        "criteria": {"history": hist, "troponin": True},
        "ekg": ekg,
        "altCondition": alt,
        "knownCAD": known_cad,
        "imaging": {
            "coronaryModality": coronary_modality,
            "atherosclerosis": atherosclerosis,
            "pathology": pathology,
            "anatomicalModality": anatomical_modality,
            "rwma": rwma,
        },
    }


# ---- Coronary-evaluation building blocks (pathology_found / obstructive as noted) ----
def coronary_with_pathology():
    """pathology_found = True (any coronary modality, any atherosclerosis grade that admits a pathology finding)."""
    modality = rng.choice(["angiography", "ccta"])
    athero = rng.choice(["nonobstructive", "obstructive"])
    pathology = rng.choice(PATHOLOGY_VALUES)
    return modality, athero, pathology

def coronary_obstructive_no_pathology():
    """obstructive = True, pathology_found = False."""
    modality = rng.choice(["angiography", "ccta"])
    return modality, "obstructive", "none"

def coronary_nonobstructive_no_pathology():
    """obstructive = False, pathology_found = False (substrate seen but not flow-limiting)."""
    modality = rng.choice(["angiography", "ccta"])
    return modality, "nonobstructive", "none"

def coronary_clean_done():
    """Coronary study done, no atherosclerosis at all -- pathology_found = False, obstructive = False."""
    modality = rng.choice(["angiography", "ccta"])
    return modality, "none", "none"

def coronary_not_done():
    return "none", None, "none"


# ---- Anatomical-evaluation building blocks ----
def anatomical_rwma_positive():
    return rng.choice(["echo", "cmr", "nuclear"]), True

def anatomical_rwma_negative():
    return rng.choice(["echo", "cmr", "nuclear"]), False

def anatomical_not_done():
    return "none", None


def any_imaging_done(coronary_modality, anatomical_modality):
    return coronary_modality != "none" or anatomical_modality != "none"


cases = []

# ======================================================================
# CATEGORY A: PRIMARY MI (75 cases) -- altCondition = False, troponin+
# ======================================================================
# A1 (19): STEMI shortcut -- diagnostic on the ECG pattern alone, imaging
#          irrelevant to the category (though it does change the tier text).
for _ in range(19):
    hist = rng.random() < 0.5
    cm, ath, path = rng.choice([coronary_with_pathology, coronary_obstructive_no_pathology,
                                 coronary_nonobstructive_no_pathology, coronary_clean_done,
                                 coronary_not_done])()
    am, rwma = rng.choice([anatomical_rwma_positive, anatomical_rwma_negative, anatomical_not_done])()
    cases.append(("primary_mi", base(hist, "stemi", False, None, cm, ath, path, am, rwma)))

# A2 (19): Confirmed via imaging -- an acute coronary pathology identified,
#          OR new RWMA/viability loss, on a non-STEMI ECG.
for _ in range(19):
    hist = rng.random() < 0.5
    ekg = rng.choice(EKG_NON_STEMI)
    if rng.random() < 0.5:
        cm, ath, path = coronary_with_pathology()
        am, rwma = rng.choice([anatomical_rwma_positive, anatomical_rwma_negative, anatomical_not_done])()
    else:
        cm, ath, path = rng.choice([coronary_obstructive_no_pathology, coronary_nonobstructive_no_pathology,
                                     coronary_clean_done, coronary_not_done])()
        am, rwma = anatomical_rwma_positive()
    cases.append(("primary_mi", base(hist, ekg, False, None, cm, ath, path, am, rwma)))

# A3 (19): MINOCA working diagnosis -- imaging was done but showed neither an
#          acute coronary pathology nor RWMA/viability loss. Requires SOME
#          clinical or ECG ischemic evidence -- with none at all, a negative
#          imaging workup is "Myocardial Injury / Primary MI Excluded"
#          instead (that's Category E below), not MINOCA.
for _ in range(19):
    hist = rng.random() < 0.5
    ekg = rng.choice(EKG_NON_STEMI)
    if not hist and ekg == "none":
        ekg = rng.choice(["ischemia", "qwaves"])
    cm, ath, path = rng.choice([coronary_not_done, coronary_clean_done,
                                 coronary_nonobstructive_no_pathology, coronary_obstructive_no_pathology])()
    am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative])()
    if not any_imaging_done(cm, am):  # guarantee SOME imaging was actually done
        am, rwma = anatomical_rwma_negative()
    cases.append(("primary_mi", base(hist, ekg, False, None, cm, ath, path, am, rwma)))

# A4 (18): Likely -- clinical/ECG grounds alone, no imaging performed at all.
# Requires SOME clinical or ECG evidence -- troponin with neither is
# "Acute myocardial injury diagnosed" instead (Category E below), not MI.
for _ in range(18):
    hist = rng.random() < 0.5
    ekg = rng.choice(EKG_NON_STEMI)
    if not hist and ekg == "none":
        ekg = rng.choice(["ischemia", "qwaves"])
    cases.append(("primary_mi", base(hist, ekg, False, None, "none", None, "none", "none", None)))


# ======================================================================
# CATEGORY B: SECONDARY MI (75 cases) -- altCondition = True, troponin+,
# no acute coronary pathology found (else it reclassifies to Primary MI)
# ======================================================================
# B1 (38): Confirmed -- obstructive CAD and/or new RWMA/viability loss.
for _ in range(38):
    hist = rng.random() < 0.5
    ekg = rng.choice(["stemi", "ischemia", "qwaves", "none"])
    known_cad = rng.random() < 0.5
    if rng.random() < 0.5:
        cm, ath, path = coronary_obstructive_no_pathology()
        am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative, anatomical_rwma_positive])()
    else:
        cm, ath, path = rng.choice([coronary_not_done, coronary_clean_done, coronary_nonobstructive_no_pathology])()
        am, rwma = anatomical_rwma_positive()
    cases.append(("secondary_mi", base(hist, ekg, True, known_cad, cm, ath, path, am, rwma)))

# B2 (37): Likely / Considered -- clinical impression only, no imaging done yet.
for _ in range(37):
    hist = rng.random() < 0.5
    ekg = rng.choice(["stemi", "ischemia", "qwaves", "none"])
    known_cad = rng.random() < 0.5
    cases.append(("secondary_mi", base(hist, ekg, True, known_cad, "none", None, "none", "none", None)))


# ======================================================================
# CATEGORY C: SECONDARY MI EXCLUDED (75 cases) -- altCondition = True,
# troponin+, full imaging performed and negative, AND no ischemic evidence
# from history or ECG either -- nothing anywhere supports MI.
# ======================================================================
for _ in range(75):
    known_cad = rng.random() < 0.5
    cm, ath, path = rng.choice([coronary_not_done, coronary_clean_done, coronary_nonobstructive_no_pathology])()
    am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative])()
    if not any_imaging_done(cm, am):  # guarantee a real (negative) workup happened
        am, rwma = anatomical_rwma_negative()
    cases.append(("secondary_mi_excluded", base(False, "none", True, known_cad, cm, ath, path, am, rwma)))


# ======================================================================
# CATEGORY D: MYOCARDIAL INJURY, MECHANISM UNDETERMINED (75 cases) --
# same negative imaging workup as Category C, but history and/or ECG
# already established ischemic evidence independent of imaging.
# ======================================================================
evidence_patterns = (
    [("hist_only",)] * 19 +
    [("ekg_only", "ischemia")] * 10 + [("ekg_only", "qwaves")] * 10 + [("ekg_only", "stemi")] * 9 +
    [("both", "ischemia")] * 9 + [("both", "qwaves")] * 9 + [("both", "stemi")] * 9
)
rng.shuffle(evidence_patterns)
for pattern in evidence_patterns:
    known_cad = rng.random() < 0.5
    cm, ath, path = rng.choice([coronary_not_done, coronary_clean_done, coronary_nonobstructive_no_pathology])()
    am, rwma = rng.choice([anatomical_not_done, anatomical_rwma_negative])()
    if not any_imaging_done(cm, am):
        am, rwma = anatomical_rwma_negative()
    if pattern[0] == "hist_only":
        hist, ekg = True, "none"
    elif pattern[0] == "ekg_only":
        hist, ekg = False, pattern[1]
    else:
        hist, ekg = True, pattern[1]
    cases.append(("myocardial_injury_undetermined", base(hist, ekg, True, known_cad, cm, ath, path, am, rwma)))


assert len(cases) == 300, len(cases)
rng.shuffle(cases)

out = []
for i, (target_bucket, c) in enumerate(cases, start=1):
    c["case_id"] = i
    c["target_bucket"] = target_bucket
    out.append(c)
out.sort(key=lambda c: c["case_id"])

with open("cases.json", "w") as f:
    json.dump(out, f, indent=2)

from collections import Counter
print("Generated", len(out), "cases ->", "cases.json")
print(Counter(c["target_bucket"] for c in out))
