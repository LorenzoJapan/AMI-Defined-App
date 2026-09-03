"""
State-shape helpers shared by the random-sampling generators.

The app's state grew several dimensions (troponin rise/fall vs stable, ECG as a
multi-select, a post-procedure gate, competing-condition severity, RWMA
new vs old, territory concordance). `to_new_shape` maps a case written in the
original flat shape onto the current one without changing its clinical
meaning, so the hand-picked edge cases in the generators stay valid; the
`sample_*` helpers let those generators exercise the new dimensions natively.

No real patient data of any kind.
"""

EKG_SINGLE_TO_LIST = {
    "none": [],
    "stemi": ["stemi"],
    "ischemia": ["ischemia"],
    "qwaves": ["qwaves"],
}


def to_new_shape(case):
    """Migrate a case written in the original shape onto the current one.

    troponin True/False -> 'acute'/'none'; ekg string -> list; rwma
    True/False -> 'new'/'no'. Fields the old shape had no concept of are
    filled with the value that preserves the case's original meaning: no
    recent procedure, and a competing condition graded significant (the old
    binary implied a condition capable of causing ischemia).
    """
    c = dict(case)
    crit = dict(c["criteria"])

    trop = crit.get("troponin")
    if trop is True:
        crit["troponin"] = "acute"
    elif trop is False:
        crit["troponin"] = "none"
    c["criteria"] = crit

    ekg = c.get("ekg")
    if isinstance(ekg, str):
        c["ekg"] = list(EKG_SINGLE_TO_LIST[ekg])

    if "recentProcedure" not in c:
        c["recentProcedure"] = False if crit["troponin"] == "acute" else None
    if "altSeverity" not in c:
        c["altSeverity"] = "significant" if c.get("altCondition") else None
    if "procedure" not in c:
        c["procedure"] = {"type": None, "setting": None, "sedationDeterioration": None,
                           "angio": None, "rwma": None}

    img = dict(c["imaging"])
    rwma = img.get("rwma")
    if rwma is True:
        img["rwma"] = "new"
    elif rwma is False:
        img["rwma"] = "no"
    img.setdefault("territory", None)
    c["imaging"] = img
    return c


def sample_troponin(rng, p_acute=0.60, p_chronic=0.12):
    r = rng.random()
    if r < p_acute:
        return "acute"
    if r < p_acute + p_chronic:
        return "chronic"
    return "none"


def sample_ekg(rng, p_none=0.40, p_stemi=0.15):
    """Multi-select ECG findings: ischemic changes and new Q waves can coexist."""
    if rng.random() < p_none:
        return []
    findings = []
    if rng.random() < p_stemi:
        findings.append("stemi")
    if rng.random() < 0.55:
        findings.append("ischemia")
    if rng.random() < 0.35:
        findings.append("qwaves")
    return findings or ["ischemia"]


def sample_rwma(rng, anatomical_modality, p_new=0.40, p_chronic=0.15):
    if anatomical_modality == "none":
        return None
    r = rng.random()
    if r < p_new:
        return "new"
    if r < p_new + p_chronic:
        return "chronic"
    return "no"


def sample_territory(rng, atherosclerosis, rwma):
    """Only asked when there is both a lesion and a new wall-motion abnormality."""
    if rwma == "new" and atherosclerosis in ("obstructive", "nonobstructive"):
        return rng.choice([None, "unknown", "concordant", "discordant"])
    return None


ANGIO_VALUES = ["not_done", "none", "side_branch_dissection_etc", "stent_thrombosis",
                "graft_failure", "restenosis_recoil"]


def sample_procedure(rng, recent_procedure):
    """Post Procedure Related MI sub-fields -- only meaningful when recentProcedure is True."""
    if not recent_procedure:
        return {"type": None, "setting": None, "sedationDeterioration": None,
                "angio": None, "rwma": None}
    return {
        "type": rng.choice(["percutaneous", "surgical"]),
        "setting": rng.choice(["immediate", "delayed"]),
        "sedationDeterioration": rng.choice([True, False, False, False]),
        "angio": rng.choice(ANGIO_VALUES),
        "rwma": rng.choice(["not_done", "no", "new"]),
    }
