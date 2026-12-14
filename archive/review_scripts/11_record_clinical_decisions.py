"""Record the first clinical eligibility decisions for the fixed school snapshot.

Run: python 11_record_clinical_decisions.py
Existing decisions are preserved. New rows receive documented initial decisions.
The decision register is separate from the generated screening reports.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


SNAPSHOT_NAME = "parkinsons_research_20261121T200122_094848Z"

# These individual records were checked against their saved descriptions.
# Format: trial ID: (clinical decision, reason code, explanation).
STUDY_DECISIONS = {
    "NCT05636852": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Altropane dosing is evaluated for imaging suspected Parkinson's disease, not as a Parkinson's treatment."),
    "NCT04265209": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Compares PET and SPECT radiopharmaceutical performance for differential diagnosis."),
    "NCT05009199": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Evaluates caffeine receptor binding and PET tracer characteristics in at-risk participants; the protocol does not test a Parkinson's treatment regimen."),
    "NCT04906590": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Companion PPMI study measures tau deposition using a PET imaging agent."),
    "NCT03555292": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Investigates amyloid burden and cognitive impairment using a PET tracer."),
    "NCT02599753": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Investigates brain structure and monoaminergic function using MRI and PET imaging."),
    "NCT04193527": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Evaluates diagnostic efficacy of DaTSCAN SPECT imaging."),
    "NCT05395624": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "18F-OP-801 is being developed as a PET biomarker for neuroinflammation."),
    "NCT03826134": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Evaluates usefulness of a radioactive PET ligand for measuring mGlu4 receptor binding."),
    "NCT06445465": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Characterizes a PET radioligand for imaging alpha-synuclein pathology, including test/retest imaging."),
    "NCT05542576": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Evaluates an investigational retinal imaging tracer rather than a disease treatment."),
    "NCT03587649": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Evaluates a PET imaging marker for synaptic density loss."),
    "NCT03510572": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Evaluates a tau-targeted PET radioligand in tauopathies and healthy volunteers."),
    "NCT03903549": ("EXCLUDE", "IMAGING_NOT_TREATMENT", "Investigates tracer dosimetry, brain uptake and kinetics for imaging."),
    "NCT06538298": ("EXCLUDE", "NO_DRUG_OR_BIOLOGICAL_TREATMENT", "The intervention is an exercise and gamification program, including non-contact boxing."),
    "NCT05837130": ("EXCLUDE", "NO_DRUG_OR_BIOLOGICAL_TREATMENT", "The description explicitly states that no investigational product or study drug is administered; blood and optional CSF are collected for ex-vivo work."),
    "NCT04116216": ("EXCLUDE", "NO_DRUG_OR_BIOLOGICAL_TREATMENT", "The intervention is repetitive transcranial magnetic stimulation with physical therapy, not a drug or biological treatment."),
    "NCT04912115": ("INCLUDE", "PD_TREATMENT_IN_DESCRIPTION", "The summary and detailed description explicitly evaluate ketamine for levodopa-induced dyskinesia in people with Parkinson's disease. Initial phase, date and commercial-lead checks pass."),
    "NCT06088784": ("INCLUDE", "PD_DRUG_DEVELOPMENT_IN_DESCRIPTION", "The summary explicitly links ATH-399A safety, tolerability and pharmacokinetics in healthy adults to developing Parkinson's treatments. Included under the development-inclusive scope; initial date, phase and commercial-lead checks pass."),
}


def initial_decision(row, protocol, recorded_at):
    trial_id = row["nct_id"]
    description = protocol.get("descriptionModule", {})
    conditions = protocol.get("conditionsModule", {}).get("conditions", [])
    decision = "PENDING"
    reason = ""
    notes = ""
    method = "NOT_YET_REVIEWED"

    # Reproducible rule for explicit oncology records without a Parkinson word
    # in their condition labels, titles or descriptions. The source is retained.
    if (
        row["review_group"] == "UNRELATED_ONCOLOGY_REVIEW"
        and row["unrelated_oncology_signal"] == "True"
        and row["parkinson_word_anywhere_in_review_text"] == "False"
    ):
        decision = "EXCLUDE"
        reason = "UNRELATED_ONCOLOGY"
        notes = (
            "Oncology condition/title in the saved record, with no Parkinson "
            "word in the condition labels, titles or descriptions. "
            "Outside the prespecified Parkinson treatment-development scope."
        )
        method = "RULE_BASED_ONCOLOGY_SCREEN_V1"

    if trial_id in STUDY_DECISIONS:
        decision, reason, notes = STUDY_DECISIONS[trial_id]
        method = "LLM_ASSISTED_SAVED_NARRATIVE_REVIEW_V1"

    if decision == "INCLUDE" and row["commercial_status_after_review"] != "YES":
        raise RuntimeError("An INCLUDE example needs a resolved commercial lead.")

    evidence = "Conditions: " + " | ".join(conditions)
    evidence += "\nBrief summary: " + description.get("briefSummary", "")
    return {
        "nct_id": trial_id,
        "title": row["title"],
        "lead_sponsor": row["lead_sponsor"],
        "clinical_decision": decision,
        "reason_code": reason,
        "decision_notes": notes,
        "decision_method": method,
        "recorded_at_utc": recorded_at if decision != "PENDING" else "",
        "source_snapshot": SNAPSHOT_NAME,
        "source_record_id": trial_id,
        "registry_url": "https://clinicaltrials.gov/study/" + trial_id,
        "source_excerpt": evidence[:12000],
        "source_excerpt_truncated": len(evidence) > 12000,
    }


def main(project_folder):
    processed = project_folder / "data" / "processed" / SNAPSHOT_NAME
    review_folder = project_folder / "data" / "review" / SNAPSHOT_NAME
    raw_file = project_folder / "data" / "raw" / SNAPSHOT_NAME / "all_studies.json"
    options = dict(sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    pack = pd.read_csv(processed / "clinical_review_pack.csv", **options)
    if pack["nct_id"].duplicated().any():
        raise RuntimeError("The review pack contains duplicate trial IDs.")

    studies = json.loads(raw_file.read_text(encoding="utf-8"))["studies"]
    by_id = {
        study["protocolSection"]["identificationModule"]["nctId"]:
        study["protocolSection"]
        for study in studies
    }
    if not set(pack["nct_id"]) <= set(by_id):
        raise RuntimeError("Some review-pack trials are absent from the raw snapshot.")

    review_folder.mkdir(parents=True, exist_ok=True)
    decisions_file = review_folder / "clinical_eligibility_decisions.csv"
    recorded_at = datetime.now(timezone.utc).isoformat()

    if decisions_file.exists():
        existing = pd.read_csv(decisions_file, **options)
        if existing["nct_id"].duplicated().any():
            raise RuntimeError("The existing decision register has duplicate IDs.")
        if not set(existing["clinical_decision"]) <= {"INCLUDE", "EXCLUDE", "PENDING"}:
            raise RuntimeError("Use INCLUDE, EXCLUDE or PENDING in clinical_decision.")
        existing_ids = set(existing["nct_id"])
        new_pack = pack.loc[~pack["nct_id"].isin(existing_ids)]
        print("Existing decisions preserved.")
    else:
        existing = None
        new_pack = pack

    new_rows = [
        initial_decision(row, by_id[row["nct_id"]], recorded_at)
        for _, row in new_pack.iterrows()
    ]
    if new_rows:
        new_decisions = pd.DataFrame(new_rows)
        decisions = new_decisions if existing is None else pd.concat(
            [existing, new_decisions], ignore_index=True
        )
        decisions.to_csv(decisions_file, sep=";", index=False, encoding="utf-8-sig")
    else:
        decisions = existing

    print("CLINICAL DECISION REGISTER READY")
    print("Trial records in register:", len(decisions))
    print("New records added:", len(new_rows))
    print()
    print(decisions["clinical_decision"].value_counts().to_string())
    print()
    print("Recorded exclusion reasons:")
    print(decisions.loc[
        decisions["clinical_decision"] == "EXCLUDE", "reason_code"
    ].value_counts().to_string())
    print()
    print("Saved to:", decisions_file)
    print("PENDING is unresolved. It must not be silently treated as EXCLUDE.")
    print("The final sponsor dataset still requires completed eligibility and identity checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parent)
    main(parser.parse_args().project.resolve())
