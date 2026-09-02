"""
Independent reference oracle for Primary vs Secondary MI vs myocardial-injury
classification, re-derived from the Fifth Universal Definition of Myocardial
Infarction (UDMI) Box 3 (Type 1 / Primary MI) and Box 4 (Type 2 / Secondary MI)
criteria directly, from clinical first principles.

This is written independently of index.html's classify() -- different
control-flow shape, different variable names, no code copied -- so that
cross-checking the two catches real implementation bugs (typos, swapped
conditions, wrong operators) rather than just re-running the same code twice.

Clinical logic implemented
--------------------------

ACUTE MYOCARDIAL INJURY (necessary for everything below): troponin above the
99th-percentile URL *with a rise and/or fall*. A stable elevation with no
rise/fall is CHRONIC injury -- the acute criterion is never met, so no MI of
any type can be established from it.

PROCEDURE-RELATED (Types 4a/4b/4c/5): acute injury within 30 days of a coronary
procedure or cardiac surgery is adjudicated against the procedure-related
criteria, which carry their own biomarker thresholds. This tool covers Types 1
and 2 only, so such cases are flagged and routed out rather than being forced
into a Type 1/2 verdict.

ISCHEMIC EVIDENCE (Box 3/4, criterion 2) is any of:
  - symptoms/history c/w an acute ischemic syndrome (ACS/USA or AMI)
  - new ischemic ECG changes (STEMI pattern, other ischemic changes, or new
    pathological Q waves) -- captured as a multi-select, since these coexist
  - imaging evidence: a NEW (not chronic/old) regional wall motion abnormality
    or loss of viable myocardium; obstructive CAD; or an identified acute
    coronary pathology on direct visualization

Troponin alone is NEVER sufficient. Acute injury with no ischemic evidence of
any kind is myocardial injury, not infarction -- on both pathways.

WORKUP ADEQUACY: obstructive CAD and acute coronary pathology can only be
scored by direct visualization of the coronary arteries. Without a coronary
study, neither can be ruled out, so no "excluded" verdict and no MINOCA call
is available -- MINOCA is by definition an angiographic diagnosis. Those cases
return "workup incomplete" instead of a falsely closing answer.

TYPE 1 (Primary): acute injury + ischemic evidence, with the substrate being an
acute coronary event rather than supply/demand mismatch from a separate acute
condition. A pre-catheterization STEMI pattern short-circuits to Primary MI
(reperfusion cannot wait for imaging); once the coronaries have actually been
visualized and are non-obstructive, the angiogram governs and the case becomes
MINOCA / STEMI-mimic territory instead.

TYPE 2 (Secondary): acute injury + ischemic evidence, where an acute
non-coronary condition produces the supply/demand mismatch -- UNLESS imaging
identifies an acute coronary pathology, which reclassifies to Type 1.

TERRITORY CONCORDANCE: when a coronary lesion and a new wall-motion
abnormality lie in different territories, the lesion may be a bystander rather
than the culprit, which downgrades a "confirmed" verdict to "likely".
"""


def classify_oracle(case):
    hist = case["criteria"]["history"]
    trop = case["criteria"]["troponin"]          # 'none' | 'acute' | 'chronic'
    ekg = case["ekg"] or []                      # list of 'stemi'|'ischemia'|'qwaves'
    recent_procedure = case.get("recentProcedure")
    alt = case["altCondition"]
    alt_severity = case.get("altSeverity")
    known_cad = case["knownCAD"]
    img = case["imaging"]

    coronary_modality = img["coronaryModality"]
    athero = img["atherosclerosis"]
    pathology = img["pathology"]
    anatomical_modality = img["anatomicalModality"]
    rwma = img["rwma"]                           # None | 'no' | 'new' | 'chronic'
    territory = img.get("territory")

    pathology_found = pathology is not None and pathology != "none"
    obstructive = athero == "obstructive"
    nonobstructive = athero == "nonobstructive"
    rwma_positive = rwma == "new"
    coronary_done = coronary_modality != "none"
    anatomical_done = anatomical_modality != "none"
    any_imaging_done = coronary_done or anatomical_done
    discordant = territory == "discordant"

    is_stemi = "stemi" in ekg
    ecg_ischemic = len(ekg) > 0

    # --- Step 1: acute injury criterion ---
    if trop == "chronic":
        return {"category": "Chronic myocardial injury", "bucket": "chronic_injury"}

    if trop != "acute":
        if (not hist) and not ecg_ischemic:
            return {"category": "Not acute MI or injury", "bucket": "not_mi_or_injury"}
        return {"category": "Troponin criterion not met", "bucket": "not_mi_or_injury"}

    # From here the ACUTE injury criterion IS met.

    # --- Step 2: procedure-related (Types 4a/4b/4c/5) routes out ---
    if recent_procedure is None:
        return {"category": "Diagnosis incomplete", "bucket": "incomplete"}
    if recent_procedure:
        return {"category": "Procedure-related MI", "bucket": "procedure_related"}

    # --- Step 3: competing-condition question not yet answered ---
    if alt is None:
        if (not hist) and not ecg_ischemic:
            return {"category": "Acute myocardial injury (cause TBD)", "bucket": "myocardial_injury"}
        return {"category": "Diagnosis incomplete", "bucket": "incomplete"}

    # --- Step 4: Type 2 (Secondary) pathway -- competing acute condition present ---
    if alt:
        if pathology_found:
            # Direct evidence of an acute coronary event overrides the
            # supply/demand framing entirely -> Type 1.
            return {"category": "Primary MI", "bucket": "primary_mi"}

        if obstructive or rwma_positive:
            if discordant:
                return {"category": "Secondary MI (bystander lesion)", "bucket": "secondary_mi"}
            return {"category": "Secondary MI", "bucket": "secondary_mi"}

        ischemic_evidence = hist or ecg_ischemic

        if any_imaging_done:
            if ischemic_evidence:
                return {
                    "category": "Myocardial injury confirmed - mechanism undetermined",
                    "bucket": "myocardial_injury_undetermined",
                }
            if not coronary_done:
                # An echo alone cannot rule out the principal Type 2 substrate.
                return {"category": "Myocardial Injury - workup incomplete", "bucket": "workup_incomplete"}
            return {"category": "Myocardial Injury - Secondary MI Excluded", "bucket": "secondary_mi_excluded"}

        # No imaging at all. Ischemic evidence is still required: troponin plus
        # an acute illness is injury attributable to that illness, not a Type 2 MI.
        if not ischemic_evidence:
            return {"category": "Acute myocardial injury diagnosed", "bucket": "myocardial_injury"}
        return {"category": "Secondary MI (impression)", "bucket": "secondary_mi"}

    # --- Step 5: Type 1 (Primary) pathway -- no competing acute condition ---
    # Pre-catheterization STEMI is emergent and diagnostic on the ECG alone.
    if is_stemi and not coronary_done:
        return {"category": "Primary MI", "bucket": "primary_mi"}

    primary_ischemic_evidence = (
        hist or ecg_ischemic or pathology_found or rwma_positive or obstructive
    )
    if not primary_ischemic_evidence:
        if coronary_done:
            return {"category": "Myocardial Injury - Primary MI Excluded",
                    "bucket": "myocardial_injury_primary_excluded"}
        if any_imaging_done:
            return {"category": "Myocardial Injury - workup incomplete", "bucket": "workup_incomplete"}
        return {"category": "Acute myocardial injury diagnosed", "bucket": "myocardial_injury"}

    if pathology_found or rwma_positive:
        if discordant and not pathology_found:
            return {"category": "Primary MI (bystander lesion)", "bucket": "primary_mi"}
        return {"category": "Primary MI", "bucket": "primary_mi"}

    if obstructive:
        # Obstructive CAD is a plausible Type 1 substrate on its own, even with
        # no separately documented acute pathology. NOT MINOCA.
        return {"category": "Primary MI - Likely (obstructive CAD)", "bucket": "primary_mi"}

    if coronary_done:
        # Coronaries actually visualized and non-obstructive -- MINOCA territory.
        if is_stemi:
            return {"category": "STEMI with non-obstructive coronaries",
                    "bucket": "stemi_nonobstructive"}
        return {"category": "Primary MI - consider MINOCA", "bucket": "primary_mi"}

    # Anatomical study only, or no imaging: MINOCA is not available without a
    # coronary study, so this stays a clinical/ECG-grounded Primary MI.
    return {"category": "Primary MI", "bucket": "primary_mi"}
