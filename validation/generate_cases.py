"""
Generate 300 synthetic, purely categorical test "patients" spanning the input
space of the Acute Myocardial Infarction Defined app (mi-navigator.html).

No real patient data of any kind — every case is randomly assembled from the
same categorical options the app's own UI offers, respecting the same
cascading validity rules the UI enforces (e.g. atherosclerosis is only
meaningful when a coronary modality was actually done).

Output: cases.json — a list of 300 case dicts, each with a "case_id" plus the
exact field names/shape of the app's `state` object.
"""
import json
import random

from shape import (to_new_shape, sample_troponin, sample_ekg,
                   sample_rwma, sample_territory, sample_procedure)

SEED = 1788318130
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
    hist = rng.random() < 0.5
    trop = sample_troponin(rng)
    ekg = sample_ekg(rng)
    alt_condition = rng.random() < 0.4
    known_cad = (rng.random() < 0.5) if alt_condition else None

    coronary_modality = rng.choices(CORONARY_MODALITY, weights=[45, 35, 20])[0]
    if coronary_modality == "none":
        atherosclerosis = None
        pathology = "none"
    else:
        atherosclerosis = rng.choices(ATHERO_OPTIONS, weights=[35, 30, 35])[0]
        if atherosclerosis in ("nonobstructive", "obstructive"):
            # Pathology is usually "none identified" even when atherosclerosis is seen;
            # weight heavily toward none with the rest spread across specific pathologies.
            pathology = rng.choices(
                PATHOLOGY_OPTIONS,
                weights=[55, 15, 4, 8, 4, 5, 5, 4],
            )[0]
        else:
            pathology = "none"

    anatomical_modality = rng.choices(ANATOMICAL_MODALITY, weights=[45, 30, 15, 10])[0]
    rwma = sample_rwma(rng, anatomical_modality)
    recent_procedure = (rng.random() < 0.08) if trop == "acute" else None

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
    """Explicit cases chosen to hit every branch in classify(), including the
    boundary conditions that pure random sampling would rarely land on."""
    C = make_case
    cases = []

    # 1. Troponin negative, no history, no ECG findings -> "Not acute MI or injury"
    cases.append(C(False, False, "none", False, None, "none", None, "none", "none", None))
    # 2. Troponin negative but history positive -> generic "Troponin criterion not met"
    cases.append(C(True, False, "ischemia", False, None, "none", None, "none", "none", None))
    # 3. Troponin negative, ECG shows STEMI pattern (still trop-negative) -> troponin not met
    cases.append(C(False, False, "stemi", False, None, "none", None, "none", "none", None))
    # 4. Troponin positive, no history, no ECG -> "Acute myocardial injury diagnosed"
    cases.append(C(False, True, "none", False, None, "none", None, "none", "none", None))
    # 5. Same injury-only pattern but with alt condition True and no imaging -> Secondary MI considered
    cases.append(C(False, True, "none", True, False, "none", None, "none", "none", None))
    # 6. Injury-only + alt condition True + known CAD -> Secondary MI likely
    cases.append(C(False, True, "none", True, True, "none", None, "none", "none", None))
    # 7. Classic STEMI, no alt condition -> Primary MI confirmed via STEMI shortcut, no imaging needed
    cases.append(C(True, True, "stemi", False, None, "none", None, "none", "none", None))
    # 8. STEMI but alt condition also flagged True -> Secondary pathway should still fire (alt condition branch checked first)
    cases.append(C(True, True, "stemi", True, True, "none", None, "none", "none", None))
    # 9. Secondary MI pathway, imaging shows acute coronary pathology -> reclassify as Primary MI
    cases.append(C(True, True, "ischemia", True, True, "angiography", "obstructive", "atherothrombosis", "none", None))
    # 10. Secondary MI pathway, obstructive CAD without acute pathology -> Secondary MI confirmed
    cases.append(C(True, True, "ischemia", True, True, "angiography", "obstructive", "none", "none", None))
    # 11. Secondary MI pathway, non-obstructive CAD + positive RWMA -> Secondary MI confirmed (via RWMA arm)
    cases.append(C(True, True, "qwaves", True, False, "angiography", "nonobstructive", "none", "echo", True))
    # 12. Secondary MI pathway, imaging fully done but neither obstructive nor RWMA -> Secondary MI excluded
    cases.append(C(True, True, "ischemia", True, False, "ccta", "nonobstructive", "none", "echo", False))
    # 13. Secondary MI pathway, imaging fully done, no atherosclerosis, no RWMA -> Secondary MI excluded
    cases.append(C(False, True, "none", True, False, "ccta", "none", "none", "cmr", False))
    # 14. Primary MI pathway, non-STEMI ischemic ECG + RWMA positive -> Primary MI confirmed
    cases.append(C(True, True, "ischemia", False, None, "none", None, "none", "echo", True))
    # 15. Primary MI pathway, Q waves + imaging shows pathology -> Primary MI confirmed
    cases.append(C(True, True, "qwaves", False, None, "angiography", "obstructive", "atherothrombosis", "none", None))
    # 16. Primary MI pathway, imaging done (non-obstructive, no RWMA) -> MINOCA working diagnosis
    cases.append(C(True, True, "ischemia", False, None, "angiography", "nonobstructive", "none", "echo", False))
    # 17. Primary MI pathway, imaging done, no atherosclerosis at all, no RWMA -> MINOCA (non-CAD substrate path)
    cases.append(C(True, True, "ischemia", False, None, "angiography", "none", "none", "cmr", False))
    # 18. Primary MI pathway, no imaging at all, ischemic ECG present -> Primary MI likely
    cases.append(C(True, True, "qwaves", False, None, "none", None, "none", "none", None))
    # 19. Primary MI pathway, ekg none but history positive, no imaging -> Primary MI likely (history-only ischemic evidence)
    cases.append(C(True, True, "none", False, None, "none", None, "none", "none", None))
    # 20. Primary MI pathway, ekg none, history negative, no imaging -> should NOT be reachable normally without the
    #     "injury diagnosed" shortcut catching it first when altCondition is null — here altCondition is False, so
    #     it proceeds into Primary MI Likely purely on troponin.
    cases.append(C(False, True, "none", False, None, "none", None, "none", "none", None))
    # 21. Secondary MI pathway: SCAD pathology explicitly -> reclassify Primary MI regardless of "obstructive" state
    cases.append(C(True, True, "ischemia", True, False, "angiography", "nonobstructive", "scad", "none", None))
    # 22. Secondary MI pathway with vasospasm pathology on a non-obstructive segment -> reclassify Primary
    cases.append(C(False, True, "none", True, True, "ccta", "nonobstructive", "vasospasm", "none", None))
    # 23. Secondary MI, obstructive CAD, RWMA explicitly negative but obstructive true -> still Secondary Confirmed
    cases.append(C(True, True, "ischemia", True, True, "angiography", "obstructive", "none", "echo", False))
    # 24. Secondary MI, only anatomical imaging done (no coronary), RWMA positive -> Secondary confirmed
    cases.append(C(False, True, "none", True, False, "none", None, "none", "nuclear", True))
    # 25. Primary MI, only anatomical imaging done, RWMA negative -> MINOCA (anyImagingDone true, no coronary though)
    cases.append(C(True, True, "ischemia", False, None, "none", None, "none", "cmr", False))
    # 26. Secondary pathway, history positive, imaging fully done + negative -> ischemic evidence (history)
    #     already satisfied independent of imaging -> "Myocardial injury confirmed / Mechanism undetermined",
    #     NOT "Secondary MI excluded" (this is the branch added after the "excluded" wording review).
    cases.append(C(True, True, "ischemia", True, False, "ccta", "nonobstructive", "none", "echo", False))
    # 27. Secondary pathway, no history but ECG ischemic (qwaves), imaging fully done + negative ->
    #     ischemic evidence via ECG alone -> "Myocardial injury confirmed / Mechanism undetermined".
    cases.append(C(False, True, "qwaves", True, True, "angiography", "none", "none", "nuclear", False))
    # 28. Secondary pathway, STEMI ECG pattern + alt condition, imaging negative for both mechanisms ->
    #     STEMI counts as ischemic evidence too -> "Myocardial injury confirmed / Mechanism undetermined",
    #     not a plain STEMI-shortcut Primary MI call, since alt condition routes to the Secondary pathway first.
    cases.append(C(False, True, "stemi", True, False, "angiography", "none", "none", "echo", False))
    # 29. True exclusion case: no history, no ECG ischemia, alt condition present, full imaging negative ->
    #     no ischemic evidence anywhere -> should remain "Secondary MI / Excluded".
    cases.append(C(False, True, "none", True, True, "angiography", "none", "none", "nuclear", False))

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
    # re-sort by case_id for stable output order
    cases.sort(key=lambda c: c["case_id"])
    with open("cases.json", "w") as f:
        json.dump(cases, f, indent=2)
    print(f"Generated {len(cases)} cases -> cases.json")


if __name__ == "__main__":
    main()
