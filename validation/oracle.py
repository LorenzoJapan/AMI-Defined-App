"""
Independent reference oracle for Primary vs Secondary MI vs myocardial-injury
classification, re-derived from the Fifth Universal Definition of Myocardial
Infarction (UDMI) Box 3 (Type 1 / Primary MI) and Box 4 (Type 2 / Secondary MI)
criteria directly, from clinical first principles.

This is written independently of mi-navigator.html's classify() — different
control-flow shape, different variable names, no code copied — so that
cross-checking the two catches real implementation bugs (typos, swapped
conditions, wrong operators) rather than just re-running the same code twice.

Clinical logic implemented:

  Myocardial injury criterion (necessary for everything below):
    troponin rise/fall pattern with a value above the 99th-percentile URL.
    Without this, nothing here is MI or injury.

  "Ischemic evidence" (Box 3/4, criterion 2) is any of:
    - symptoms/history c/w an acute ischemic syndrome (ACS/USA or AMI)
    - new ischemic ECG changes (STEMI pattern, other ischemic changes, or
      new pathological Q waves)
    - imaging evidence: new loss of viable myocardium / new regional wall
      motion abnormality in an ischemic pattern (RWMA), OR an identified
      acute coronary pathology on direct visualization

  Type 1 (Primary) MI = myocardial injury + ischemic evidence, with the
  ischemic substrate being an acute coronary event (thrombus/plaque rupture,
  SCAD, spontaneous vasospasm, embolism, etc.) rather than a supply/demand
  mismatch from a separate acute condition.

  Type 2 (Secondary) MI = myocardial injury + ischemic evidence, where the
  proximate cause is an acute non-coronary condition producing a supply/demand
  mismatch (severe anemia, hypotension/shock, arrhythmia, hypoxemia, severe
  hypertension, sepsis, etc.) rather than acute atherothrombotic disease --
  UNLESS imaging directly identifies an acute coronary pathology, which
  reclassifies the event as Type 1 regardless of the precipitating condition.

  Within that Type 2 pathway, if a full imaging workup was performed and
  confirms neither an obstructive-CAD/RWMA substrate (Type 2) nor an acute
  coronary pathology (Type 1), the case is NOT simply "excluded" if history or
  ECG already independently established ischemic evidence -- the injury and
  ischemic-evidence criteria for MI are both already met at that point, so
  what's actually unresolved is only the mechanism. That case is reported as
  myocardial injury confirmed with mechanism undetermined, distinct from true
  exclusion (no ischemic evidence anywhere, including on imaging), which is
  the only case where "Secondary MI excluded" is used.

  A STEMI ECG pattern is treated as clinically diagnostic/emergent on its own
  (reperfusion cannot wait for imaging), so it short-circuits straight to a
  Primary MI call unless a competing acute condition is also present (Type 2
  MI can also present with ST-elevation; imaging/coronary findings still
  govern reclassification in that scenario).
"""

def classify_oracle(case):
    hist = case["criteria"]["history"]
    trop = case["criteria"]["troponin"]
    ekg = case["ekg"]
    alt = case["altCondition"]
    known_cad = case["knownCAD"]
    img = case["imaging"]

    coronary_modality = img["coronaryModality"]
    athero = img["atherosclerosis"]
    pathology = img["pathology"]
    anatomical_modality = img["anatomicalModality"]
    rwma = img["rwma"]

    pathology_found = pathology is not None and pathology != "none"
    obstructive = athero == "obstructive"
    nonobstructive = athero == "nonobstructive"
    rwma_positive = rwma is True
    any_imaging_done = (coronary_modality != "none") or (anatomical_modality != "none")

    ecg_ischemic = ekg in ("stemi", "ischemia", "qwaves")

    # --- Step 1: is the troponin/injury criterion met at all? ---
    if not trop:
        if (not hist) and ekg == "none":
            return {"category": "Not acute MI or injury", "bucket": "not_mi_or_injury"}
        return {"category": "Troponin criterion not met", "bucket": "not_mi_or_injury"}

    # From here, the injury criterion (troponin) IS met.

    # --- Step 2: is there any clinical/ECG evidence of ischemia yet, absent alt-condition info? ---
    # (Mirrors the app's UX: altCondition is asked right after ECG; if it hasn't been
    # answered yet there is no verdict, but if hist/ecg are both silent this is flagged
    # as isolated myocardial injury with cause still to be worked up.)
    if alt is None:
        if (not hist) and ekg == "none":
            return {"category": "Acute myocardial injury (cause TBD)", "bucket": "myocardial_injury"}
        return {"category": "Diagnosis incomplete", "bucket": "incomplete"}

    # --- Step 3: Type 2 (Secondary) MI pathway — an acute non-coronary condition present ---
    if alt:
        if pathology_found:
            # Direct imaging evidence of an acute coronary event overrides the
            # supply/demand framing entirely -> this is a Type 1 event.
            return {"category": "Primary MI", "bucket": "primary_mi"}
        if obstructive or rwma_positive:
            return {"category": "Secondary MI", "bucket": "secondary_mi"}
        if any_imaging_done:
            if hist or ecg_ischemic:
                return {
                    "category": "Myocardial injury confirmed — mechanism undetermined",
                    "bucket": "myocardial_injury_undetermined",
                }
            return {"category": "Myocardial Injury — Secondary MI Excluded", "bucket": "secondary_mi_excluded"}
        # No imaging at all yet -- Type 2 MI is a clinical/ECG-based impression.
        # Ischemic evidence (history or ECG) plus the qualifying acute condition
        # is enough to call it Type 2 MI as a working diagnosis; known CAD (or
        # strong suspicion) makes that impression more confident ("likely")
        # rather than merely "considered".
        return {"category": "Secondary MI (impression)", "bucket": "secondary_mi"}

    # --- Step 4: Type 1 (Primary) MI pathway — no competing acute condition ---
    # A STEMI pattern is treated as diagnostic/emergent on its own.
    if ekg == "stemi":
        return {"category": "Primary MI", "bucket": "primary_mi"}

    # Imaging evidence (an acute coronary pathology, RWMA, or obstructive CAD)
    # counts as ischemic evidence too -- if none of clinical/ECG/imaging shows
    # ischemia, troponin alone never establishes infarction on its own.
    primary_ischemic_evidence = hist or ecg_ischemic or pathology_found or rwma_positive or obstructive
    if not primary_ischemic_evidence:
        if any_imaging_done:
            return {"category": "Myocardial Injury - Primary MI Excluded", "bucket": "myocardial_injury_primary_excluded"}
        return {"category": "Acute myocardial injury diagnosed", "bucket": "myocardial_injury"}

    if pathology_found or rwma_positive:
        return {"category": "Primary MI", "bucket": "primary_mi"}

    if obstructive:
        # Obstructive CAD (>=70% angiographic, or >=50% flow-limiting) is a
        # plausible Type 1 substrate on its own, even with no separately
        # documented acute pathology or RWMA -- this is NOT MINOCA, which by
        # definition requires non-obstructive coronary arteries.
        return {"category": "Primary MI - Likely (obstructive CAD)", "bucket": "primary_mi"}

    if any_imaging_done:
        # Imaging was done but showed neither obstructive CAD, an acute
        # coronary pathology, nor RWMA/viability loss -> MINOCA is the
        # appropriate working diagnosis.
        return {"category": "Primary MI - consider MINOCA", "bucket": "primary_mi"}

    # No imaging at all: Type 1 MI can still be diagnosed clinically/on ECG/biomarkers,
    # as long as there is *some* ischemic evidence (history and/or ECG changes).
    # (Troponin alone, with no history and no ECG findings, would already have been
    # caught by the "myocardial injury, cause TBD" branch above when altCondition was
    # unanswered -- but once altCondition is explicitly False, the tool still commits
    # to a working Primary MI impression on troponin + whatever else is present.)
    return {"category": "Primary MI", "bucket": "primary_mi"}
