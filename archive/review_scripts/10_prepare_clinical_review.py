"""Prepare review reports from the saved snapshot; do not select a final sample.

Run from PowerShell: python 10_prepare_clinical_review.py
The optional --project argument is useful when checking a copy of the project.
Generated CSV files are reports. Store final eligibility decisions separately.
"""

import argparse
import hashlib
import html
import json
import re
from pathlib import Path

import pandas as pd


SNAPSHOT_NAME = "parkinsons_research_20261121T200122_094848Z"


def search_text(text):
    """Make a temporary searchable copy; retain the original text in reports."""
    text = html.unescape(html.unescape(text or ""))
    return text.replace("\\", "").replace("’", "'").casefold()


def file_hash(path):
    """Record an input fingerprint without loading the file a second time."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def describe_study(study):
    """Extract narrative evidence and review flags from one registry record."""
    protocol = study["protocolSection"]
    identification = protocol["identificationModule"]
    description = protocol.get("descriptionModule", {})
    design = protocol.get("designModule", {})
    conditions = protocol.get("conditionsModule", {}).get("conditions", [])
    title = identification.get("briefTitle", "")
    official_title = identification.get("officialTitle", "")
    brief = description.get("briefSummary", "")
    detail = description.get("detailedDescription", "")
    interventions = protocol.get("armsInterventionsModule", {}).get(
        "interventions", []
    )

    # These are text signals for review, not clinical eligibility decisions.
    condition_text = search_text(" | ".join(conditions))
    title_text = search_text(title + " " + official_title)
    narrative = search_text(brief + " " + detail)
    all_text = condition_text + " " + title_text + " " + narrative
    pd_signal = "parkinson" in all_text
    purpose = design.get("designInfo", {}).get("primaryPurpose", "")

    oncology_pattern = (
        r"cancer|carcinoma|neoplasm|neoplasia|melanoma|lymphoma|"
        r"tumou?r|glioblastoma|mesothelioma|sarcoma|myeloma|\bdlbcl\b"
    )
    unrelated_oncology = (
        not pd_signal
        and bool(re.search(oncology_pattern, condition_text + " " + title_text))
    )
    imaging_signal = purpose == "DIAGNOSTIC" or bool(
        re.search(r"radiotracer|radioligand|imaging marker|retinal tracer", title_text)
    )
    types = {item.get("type", "") for item in interventions}
    drug_type_unresolved = not bool(types & {"DRUG", "BIOLOGICAL"})

    # Show context around a Parkinson mention in the narrative, when present.
    match = re.search("parkinson", brief + " " + detail, flags=re.IGNORECASE)
    context = ""
    if match:
        original = brief + " " + detail
        context = original[max(0, match.start() - 180):match.end() + 500]

    return {
        "nct_id": identification["nctId"],
        "official_title": official_title,
        "primary_purpose_from_snapshot": purpose,
        "brief_summary_excerpt": brief[:12000],
        "detailed_description_excerpt": detail[:8000],
        "description_excerpt_truncated": len(brief) > 12000 or len(detail) > 8000,
        "parkinson_narrative_context": context,
        "parkinson_word_in_conditions": "parkinson" in condition_text,
        "parkinson_word_in_title": "parkinson" in title_text,
        "parkinson_word_in_description": "parkinson" in narrative,
        "parkinson_word_anywhere_in_review_text": pd_signal,
        "unrelated_oncology_signal": unrelated_oncology,
        "imaging_research_signal": imaging_signal,
        "intervention_type_needs_review": drug_type_unresolved,
        "intervention_details_json": json.dumps(interventions, ensure_ascii=False),
        "registry_url": "https://clinicaltrials.gov/study/" + identification["nctId"],
    }


def triage_group(row):
    """Choose one navigation group; preserve the separate flags as well."""
    if row["commercial_status_after_review"] == "NO":
        return "NONCOMMERCIAL_LEAD"
    if row["unrelated_oncology_signal"]:
        return "UNRELATED_ONCOLOGY_REVIEW"
    if row["imaging_research_signal"]:
        return "IMAGING_PURPOSE_REVIEW"
    if not row["parkinson_word_anywhere_in_review_text"]:
        return "INDICATION_LINK_REVIEW"
    if row["intervention_type_needs_review"]:
        return "INTERVENTION_CLASSIFICATION_REVIEW"
    if row["commercial_status_after_review"] == "UNRESOLVED":
        return "SPONSOR_IDENTITY_REVIEW"
    if row["primary_purpose_from_snapshot"] != "TREATMENT":
        return "DEVELOPMENT_PURPOSE_REVIEW"
    return "PD_TREATMENT_CANDIDATE_REVIEW"


def main(project_folder):
    processed = project_folder / "data" / "processed" / SNAPSHOT_NAME
    raw_file = project_folder / "data" / "raw" / SNAPSHOT_NAME / "all_studies.json"
    audit_file = processed / "trial_screening_audit.csv"
    sponsor_file = (
        project_folder / "data" / "review" / SNAPSHOT_NAME
        / "sponsor_commercial_review.csv"
    )
    csv_options = dict(sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    audit = pd.read_csv(audit_file, **csv_options)
    sponsors = pd.read_csv(sponsor_file, **csv_options)
    studies = json.loads(raw_file.read_text(encoding="utf-8"))["studies"]

    raw_ids = [s["protocolSection"]["identificationModule"]["nctId"] for s in studies]
    if len(raw_ids) != len(set(raw_ids)) or audit["nct_id"].duplicated().any():
        raise RuntimeError("Duplicate trial identifiers need review.")
    if set(audit["nct_id"]) != set(raw_ids):
        raise RuntimeError("The screening audit and raw snapshot contain different trials.")
    allowed_decisions = {"", "YES", "NO", "UNSURE"}
    if not set(sponsors["commercial_decision"]) <= allowed_decisions:
        raise RuntimeError("Sponsor decisions must be blank, YES, NO or UNSURE.")

    candidates = audit.loc[
        audit["screen_status"] != "DOES_NOT_PASS_INITIAL_SCREEN"
    ].copy()
    candidate_ids = set(candidates["nct_id"])
    narratives = pd.DataFrame([
        describe_study(study) for study in studies
        if study["protocolSection"]["identificationModule"]["nctId"] in candidate_ids
    ])
    combined = candidates.merge(narratives, on="nct_id", how="left", validate="one_to_one")
    sponsor_columns = [
        "lead_sponsor", "sponsor_class", "commercial_decision",
        "organization_type", "evidence_url", "decision_notes",
    ]
    combined = combined.merge(
        sponsors[sponsor_columns],
        on=["lead_sponsor", "sponsor_class"],
        how="left",
        validate="many_to_one",
    )

    combined["commercial_status_after_review"] = "UNRESOLVED"
    combined.loc[
        combined["check_commercial_lead"] == "True", "commercial_status_after_review"
    ] = "YES"
    combined.loc[
        combined["check_commercial_lead"] == "False", "commercial_status_after_review"
    ] = "NO"
    for decision in ["YES", "NO", "UNSURE"]:
        combined.loc[
            combined["commercial_decision"] == decision,
            "commercial_status_after_review",
        ] = "UNRESOLVED" if decision == "UNSURE" else decision

    combined["review_group"] = combined.apply(triage_group, axis=1)
    # No INCLUDE/EXCLUDE outcome is generated. These are review reports.
    pack = combined.loc[combined["commercial_status_after_review"] != "NO"].copy()
    counts = pack["review_group"].value_counts().sort_index()
    write_options = dict(sep=";", index=False, encoding="utf-8-sig")
    combined.to_csv(processed / "clinical_review_audit.csv", **write_options)
    pack.to_csv(processed / "clinical_review_pack.csv", **write_options)
    summary = {
        "snapshot": SNAPSHOT_NAME,
        "raw_records": len(studies),
        "initial_review_candidates": len(candidates),
        "documented_sponsor_decisions_loaded": int(sponsors["commercial_decision"].ne("").sum()),
        "noncommercial_lead_records_set_aside": int(len(combined) - len(pack)),
        "records_in_focused_review_pack": len(pack),
        "review_groups": {key: int(value) for key, value in counts.items()},
        "input_sha256": {str(path): file_hash(path) for path in [raw_file, audit_file, sponsor_file]},
        "final_eligibility_determined": False,
    }
    (processed / "clinical_review_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print("CLINICAL REVIEW PACK PREPARED")
    print("Raw records checked:", len(studies))
    print("Initial review candidates:", len(candidates))
    print("Documented sponsor decisions loaded:", summary["documented_sponsor_decisions_loaded"])
    print("Noncommercial lead records set aside:", len(combined) - len(pack))
    print("Records in focused review pack:", len(pack))
    print()
    print(counts.to_string())
    print()
    print("Saved to:", processed / "clinical_review_pack.csv")
    print("These groups guide review; they are not final eligibility decisions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parent)
    main(parser.parse_args().project.resolve())
