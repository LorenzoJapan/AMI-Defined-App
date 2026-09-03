"""
Independent, coverage-stratified 300-case synthetic test set for the Acute
Myocardial Infarction Defined app -- a separate draw from the earlier two
validation runs, deliberately weighted (rather than prevalence-weighted) so
every clinically distinct imaging/etiology combination the user called out
is well represented instead of dominated by "nothing done" or "nothing
found":

  - a meaningful share of cases meeting the troponin+ischemic-evidence
    criteria for MI, alongside cases that don't (for full coverage)
  - coronary evaluation spread across non-obstructive AND obstructive CAD
    (not skewed toward "none identified")
  - a real variety of acute coronary pathology findings (atherothrombosis,
    SCAD, vasospasm, embolism, restenosis, stent thrombosis, graft failure),
    not just "none identified"
  - a roughly even split between cases with a qualifying acute condition
    present and cases without one
  - anatomical evaluation spread across RWMA/viability-loss positive and
    negative, not skewed toward "not performed"

No real patient data of any kind -- every case is a random combination of
the same categorical options the app's own UI offers.
"""
import json
import random

from shape import (to_new_shape, sample_troponin, sample_ekg,
                   sample_rwma, sample_territory, sample_procedure)

SEED = 1788318617
random.seed(SEED)

EKG_OPTIONS = ["stemi", "ischemia", "qwaves", "none"]
CORONARY_MODALITY = ["none", "angiography", "ccta"]
ATHERO_OPTIONS = ["none", "nonobstructive", "obstructive"]
PATHOLOGY_OPTIONS = [
    "none", "atherothrombosis", "scad", "vasospasm", "embolism",
    "restenosis_gt30", "stent_thrombosis_gt30", "graft_failure_gt30",
]
ANATOMICAL_MODALITY = ["none", "echo", "cmr", "nuclear"]


def random_case(rng):
    hist = rng.random() < 0.55
    # Weighted toward troponin-positive so a meaningful share of cases meet
    # the injury criterion (the population this app is actually built for),
    # while still keeping troponin-negative cases in the mix for coverage.
    trop = sample_troponin(rng)
    ekg = sample_ekg(rng)

    # Roughly even split between "acute condition present" and "not" per spec.
    alt_condition = rng.random() < 0.5
    known_cad = (rng.random() < 0.5) if alt_condition else None

    # Coronary evaluation: weight toward an actual study being done, so the
    # obstructive/non-obstructive split (the thing being stress-tested) shows
    # up often rather than being crowded out by "not performed."
    coronary_modality = rng.choices(CORONARY_MODALITY, weights=[25, 42, 33])[0]
    if coronary_modality == "none":
        atherosclerosis = None
        pathology = "none"
    else:
        # Roughly even three-way split across none / non-obstructive / obstructive.
        atherosclerosis = rng.choices(ATHERO_OPTIONS, weights=[26, 37, 37])[0]
        if atherosclerosis in ("nonobstructive", "obstructive"):
            # Spread fairly evenly across every specific pathology, including
            # "none identified" -- a real variety, not dominated by one value.
            pathology = rng.choices(
                PATHOLOGY_OPTIONS,
                weights=[24, 13, 11, 11, 11, 10, 10, 10],
            )[0]
        else:
            pathology = "none"

    # Anatomical evaluation: weight toward a study being done, and split
    # RWMA/viability-loss roughly evenly when one is.
    anatomical_modality = rng.choices(ANATOMICAL_MODALITY, weights=[28, 38, 20, 14])[0]
    rwma = sample_rwma(rng, anatomical_modality)
    # Stress the Post Procedure Related MI pathway harder than real-world
    # prevalence would suggest -- this generator is about coverage, not
    # realism, and that branch has its own sub-tree worth exercising.
    recent_procedure = (rng.random() < 0.18) if trop == "acute" else None

    return {
        "criteria": {"history": hist, "troponin": trop},
        "ekg": ekg,
        "recentProcedure": recent_procedure,
        "altCondition": alt_condition,
        "altSeverity": rng.choice(["mild", "significant"]) if alt_condition else None,
        "knownCAD": known_cad,
        "imaging": {
            "coronaryModality": coronary_modality,
            "atherosclerosis": atherosclerosis,
            "pathology": pathology,
            "anatomicalModality": anatomical_modality,
            "rwma": rwma,
            "territory": sample_territory(rng, atherosclerosis, rwma),
        },
        "procedure": sample_procedure(rng, recent_procedure),
    }


def make_case(hist, trop, ekg, alt_condition, known_cad, coronary_modality,
              atherosclerosis, pathology, anatomical_modality, rwma):
    return {
        "criteria": {"history": hist, "troponin": trop},
        "ekg": ekg,
        "altCondition": alt_condition,
        "knownCAD": known_cad,
        "imaging": {
            "coronaryModality": coronary_modality,
            "atherosclerosis": atherosclerosis,
            "pathology": pathology,
            "anatomicalModality": anatomical_modality,
            "rwma": rwma,
        },
    }


def hand_picked_edge_cases():
    """Explicit cases guaranteeing every branch of classify() is exercised at
    least once, with special emphasis on the exact dimensions requested:
    obstructive vs. non-obstructive CAD, every acute-pathology value, alt
    condition present vs. absent, and RWMA/viability-loss positive vs.
    negative."""
    C = make_case
    cases = []

    # --- Baseline / non-MI states ---
    cases.append(C(False, False, "none", False, None, "none", None, "none", "none", None))          # 1. Not acute MI/injury
    cases.append(C(True, False, "ischemia", False, None, "angiography", "obstructive", "none", "none", None))  # 2. Troponin criterion not met despite obstructive CAD seen
    cases.append(C(False, True, "none", False, None, "none", None, "none", "none", None))            # 3. Injury only, no alt condition yet answered -> Primary MI Likely once alt=False

    # --- STEMI shortcut, with and without a competing acute condition ---
    cases.append(C(True, True, "stemi", False, None, "none", None, "none", "none", None))            # 4. Classic STEMI, no alt condition -> Primary MI (STEMI)
    cases.append(C(False, True, "stemi", True, False, "angiography", "none", "none", "echo", False))  # 5. STEMI + alt condition, imaging all negative -> mechanism undetermined (STEMI is ischemic evidence too)
    cases.append(C(True, True, "stemi", True, True, "angiography", "obstructive", "none", "none", None))  # 6. STEMI + alt condition + obstructive CAD -> Secondary MI confirmed

    # --- Every acute coronary pathology value, on both obstructive and non-obstructive substrate ---
    cases.append(C(True, True, "ischemia", False, None, "angiography", "obstructive", "atherothrombosis", "none", None))     # 7. Primary MI confirmed (atherothrombosis)
    cases.append(C(True, True, "ischemia", False, None, "angiography", "nonobstructive", "scad", "none", None))              # 8. Primary MI confirmed (SCAD on non-obstructive)
    cases.append(C(False, True, "qwaves", False, None, "ccta", "nonobstructive", "vasospasm", "none", None))                 # 9. Primary MI confirmed (vasospasm)
    cases.append(C(True, True, "ischemia", True, True, "angiography", "obstructive", "embolism", "none", None))              # 10. Secondary pathway + pathology found -> reclassify Primary MI (embolism)
    cases.append(C(False, True, "none", True, False, "angiography", "nonobstructive", "restenosis_gt30", "none", None))       # 11. Secondary pathway + pathology found -> reclassify Primary MI (restenosis)
    cases.append(C(True, True, "qwaves", False, None, "angiography", "obstructive", "stent_thrombosis_gt30", "none", None))  # 12. Primary MI confirmed (stent thrombosis)
    cases.append(C(True, True, "ischemia", True, True, "ccta", "obstructive", "graft_failure_gt30", "none", None))            # 13. Secondary pathway + pathology found -> reclassify Primary MI (graft failure)
    cases.append(C(True, True, "ischemia", False, None, "angiography", "obstructive", "none", "none", None))                 # 14. Obstructive CAD, no specific pathology, no RWMA checked -> Primary MI likely (no anatomical imaging done)

    # --- Obstructive vs non-obstructive CAD driving Secondary MI confirmed/excluded ---
    cases.append(C(True, True, "ischemia", True, True, "angiography", "obstructive", "none", "none", None))                 # 15. Secondary MI confirmed via obstructive CAD alone
    cases.append(C(True, True, "ischemia", True, False, "angiography", "nonobstructive", "none", "echo", True))              # 16. Secondary MI confirmed via RWMA despite non-obstructive CAD
    cases.append(C(True, True, "ischemia", True, False, "ccta", "nonobstructive", "none", "echo", False))                    # 17. Ischemic evidence present, imaging negative -> mechanism undetermined
    cases.append(C(False, True, "none", True, False, "ccta", "none", "none", "nuclear", False))                              # 18. No ischemic evidence anywhere -> true Secondary MI excluded

    # --- Anatomical evaluation: RWMA / loss of viable myocardium positive and negative ---
    cases.append(C(True, True, "ischemia", False, None, "none", None, "none", "echo", True))                                 # 19. Primary MI confirmed via RWMA alone (no coronary study)
    cases.append(C(True, True, "ischemia", False, None, "none", None, "none", "cmr", False))                                 # 20. Primary MI - consider MINOCA (anatomical done, negative, no coronary study)
    cases.append(C(True, True, "ischemia", False, None, "none", None, "none", "nuclear", True))                              # 21. Primary MI confirmed via nuclear-imaging RWMA
    cases.append(C(False, True, "qwaves", True, True, "none", None, "none", "echo", True))                                   # 22. Secondary MI confirmed via RWMA, no coronary study at all

    # --- No acute condition (Primary pathway) across the full imaging spectrum ---
    cases.append(C(True, True, "qwaves", False, None, "none", None, "none", "none", None))                                   # 23. Primary MI likely, no imaging at all
    cases.append(C(True, True, "none", False, None, "none", None, "none", "none", None))                                    # 24. Primary MI likely, history-only ischemic evidence
    cases.append(C(True, True, "ischemia", False, None, "angiography", "none", "none", "cmr", False))                        # 25. Primary MI - consider MINOCA, no atherosclerosis at all

    # --- Acute condition present (Secondary pathway) across the full spectrum, incl. "Likely"/"Considered" (no imaging yet) ---
    cases.append(C(False, True, "none", True, True, "none", None, "none", "none", None))                                    # 26. Secondary MI likely (known CAD, no imaging)
    cases.append(C(False, True, "none", True, False, "none", None, "none", "none", None))                                   # 27. Secondary MI considered (no known CAD, no imaging)
    cases.append(C(True, True, "ischemia", True, False, "angiography", "obstructive", "none", "cmr", False))                 # 28. Secondary MI confirmed, both modalities done
    cases.append(C(False, False, "stemi", False, None, "none", None, "none", "none", None))                                 # 29. Troponin negative despite STEMI ECG pattern -> troponin criterion not met

    return cases


def main():
    rng = random.Random(SEED)
    cases = hand_picked_edge_cases()
    n_random = 300 - len(cases)
    for _ in range(n_random):
        cases.append(random_case(rng))
    # Hand-picked cases are written in the original flat shape; migrate every
    # case onto the app's current state shape before emitting.
    cases = [to_new_shape(c) for c in cases]
    rng.shuffle(cases)
    for i, c in enumerate(cases, start=1):
        c["case_id"] = i
    cases.sort(key=lambda c: c["case_id"])
    with open("cases.json", "w") as f:
        json.dump(cases, f, indent=2)
    print(f"Generated {len(cases)} cases -> cases.json")


if __name__ == "__main__":
    main()
