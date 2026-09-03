"""Shared app-output -> bucket mapping, used by both comparison scripts."""


def app_bucket(category, tier):
    """Map an app (category, tier) pair onto a coarse outcome bucket."""
    cat = category or ""
    tier = tier or ""
    if cat == "Chronic myocardial injury":
        return "chronic_injury"
    if cat.startswith("Post Procedure Related MI"):
        return "procedure_related"
    if cat == "Complication without Myocardial Infarction":
        return "procedure_excluded"
    if cat == "Possible Post Procedure Related MI" and tier == "Workup incomplete":
        return "procedure_workup_incomplete"
    if cat == "Acute myocardial injury after a cardiac procedure":
        return "procedure_no_trigger"
    if cat == "STEMI with non-obstructive coronaries":
        return "stemi_nonobstructive"
    if cat == "Myocardial Injury":
        if tier == "Secondary MI Excluded":
            return "secondary_mi_excluded"
        if tier == "Primary MI Excluded":
            return "myocardial_injury_primary_excluded"
        if tier == "Workup incomplete":
            return "workup_incomplete"
        return "other:" + cat + "/" + tier
    if "Primary MI" in cat or cat.startswith("Reclassified: Primary MI"):
        return "primary_mi"
    if cat == "Secondary MI":
        return "secondary_mi"
    if cat == "Acute myocardial injury diagnosed":
        return "myocardial_injury"
    if cat == "Myocardial injury confirmed":
        return "myocardial_injury_undetermined"
    if cat in ("Not acute myocardial infarction or injury", "Troponin criterion not met"):
        return "not_mi_or_injury"
    if cat == "Diagnosis incomplete":
        return "incomplete"
    return "other:" + cat
