"""Apply the documented treatment-development rule to the fixed school snapshot.

Run: python 12_apply_treatment_rule.py
Only PENDING decisions in PD_TREATMENT_CANDIDATE_REVIEW are considered.
Existing INCLUDE and EXCLUDE decisions are preserved; a backup precedes changes.
"""

import argparse
import hashlib
import html
import json
import re
import shutil
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd


SNAPSHOT_NAME = "parkinsons_research_20261121T200122_094848Z"
ALLOWED_PHASES = {"EARLY_PHASE1", "PHASE1", "PHASE2", "PHASE3"}
PD_PATTERN = re.compile(r"\bparkinson(?:['’]?s)?\s+disease\b", re.IGNORECASE)


def normalize(text):
    """Normalize a search copy without altering the saved registry text."""
    return html.unescape(html.unescape(text or "")).replace("\\", "").replace("’", "'").casefold()


def fingerprint(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_trial(protocol, sponsor_decisions):
    """Return failures, the disease-link evidence and active product names."""
    failures = []
    identification = protocol["identificationModule"]
    trial_id = identification["nctId"]
    design = protocol.get("designModule", {})
    description = protocol.get("descriptionModule", {})
    conditions = protocol.get("conditionsModule", {}).get("conditions", [])
    sponsor = protocol.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})

    first_posted = protocol.get("statusModule", {}).get("studyFirstPostDateStruct", {}).get("date", "")
    try:
        posted_date = date.fromisoformat(first_posted)
        if not date(2015, 1, 1) <= posted_date <= date(2024, 12, 31):
            failures.append("FIRST_POSTED_OUTSIDE_WINDOW")
    except ValueError:
        failures.append("FIRST_POSTED_NEEDS_REVIEW")

    if design.get("studyType") != "INTERVENTIONAL":
        failures.append("NOT_INTERVENTIONAL")
    phases = set(design.get("phases", []))
    if not phases or not phases.issubset(ALLOWED_PHASES):
        failures.append("PHASE_NEEDS_REVIEW")
    if design.get("designInfo", {}).get("primaryPurpose") != "TREATMENT":
        failures.append("PURPOSE_NEEDS_NARRATIVE_REVIEW")

    key = (sponsor.get("name", ""), sponsor.get("class", ""))
    manual = sponsor_decisions.get(key, "")
    commercial = manual or ("YES" if key[1] == "INDUSTRY" else "UNRESOLVED")
    if commercial != "YES":
        failures.append("COMMERCIAL_LEAD_UNRESOLVED_OR_NO")

    interventions = protocol.get("armsInterventionsModule", {}).get("interventions", [])
    active_names = [
        item.get("name", "").strip()
        for item in interventions
        if item.get("type") in {"DRUG", "BIOLOGICAL"}
        and item.get("name", "").strip()
        and not normalize(item.get("name", "")).strip().startswith(
            ("placebo", "matching placebo", "matched placebo", "vehicle")
        )
    ]
    if not active_names:
        failures.append("NO_NAMED_NONPLACEBO_DRUG_OR_BIOLOGICAL")

    condition_link = any(
        PD_PATTERN.search(normalize(value))
        or normalize(value).strip() in {"parkinson", "parkinson's", "parkinsons"}
        for value in conditions
    )
    narrative_parts = [
        ("briefTitle", identification.get("briefTitle", "")),
        ("officialTitle", identification.get("officialTitle", "")),
        ("briefSummary", description.get("briefSummary", "")),
        ("detailedDescription", description.get("detailedDescription", "")),
    ]
    link_field = ""
    link_excerpt = ""
    if condition_link:
        link_field = "conditions"
        link_excerpt = " | ".join(conditions)
    else:
        for field, text in narrative_parts:
            if PD_PATTERN.search(normalize(text)):
                link_field = field
                link_excerpt = text[:5000]
                break

    # Study-specific adjudication, not a generic search of all eligibility text.
    # The inclusion criteria explicitly admit a PD-associated cognitive cohort.
    if not link_field and trial_id == "NCT05104463":
        criteria = protocol.get("eligibilityModule", {}).get("eligibilityCriteria", "")
        inclusion_section = re.split(r"Exclusion Criteria", criteria, flags=re.IGNORECASE)[0]
        if PD_PATTERN.search(normalize(inclusion_section)):
            link_field = "inclusionCriteria_STUDY_SPECIFIC_REVIEW"
            link_excerpt = inclusion_section[:5000]

    if not link_field:
        failures.append("PARKINSON_DISEASE_LINK_NEEDS_REVIEW")
    return failures, link_field, link_excerpt, active_names


def main(project_folder):
    processed = project_folder / "data" / "processed" / SNAPSHOT_NAME
    review = project_folder / "data" / "review" / SNAPSHOT_NAME
    raw_file = project_folder / "data" / "raw" / SNAPSHOT_NAME / "all_studies.json"
    pack_file = processed / "clinical_review_pack.csv"
    sponsor_file = review / "sponsor_commercial_review.csv"
    decisions_file = review / "clinical_eligibility_decisions.csv"
    options = dict(sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)

    pack = pd.read_csv(pack_file, **options).set_index("nct_id")
    decisions = pd.read_csv(decisions_file, **options).set_index("nct_id")
    if not pack.index.is_unique:
        raise RuntimeError("Duplicate trial IDs in the clinical review pack need review.")
    if not decisions.index.is_unique:
        raise RuntimeError("Duplicate trial IDs in the clinical decision register need review.")
    sponsors = pd.read_csv(sponsor_file, **options)
    if sponsors.duplicated(["lead_sponsor", "sponsor_class"]).any():
        raise RuntimeError("Duplicate sponsor decision keys need review.")
    if not set(sponsors["commercial_decision"]) <= {"", "YES", "NO", "UNSURE"}:
        raise RuntimeError("A sponsor decision has an unrecognized value.")
    if not set(decisions["clinical_decision"]) <= {"INCLUDE", "EXCLUDE", "PENDING"}:
        raise RuntimeError("A clinical decision has an unrecognized value.")
    if not set(pack.index) <= set(decisions.index):
        raise RuntimeError("Run 11_record_clinical_decisions.py to register missing IDs first.")

    sponsor_decisions = {
        (row["lead_sponsor"], row["sponsor_class"]): row["commercial_decision"]
        for _, row in sponsors.iterrows()
    }
    studies = json.loads(raw_file.read_text(encoding="utf-8"))["studies"]
    protocols = {s["protocolSection"]["identificationModule"]["nctId"]: s["protocolSection"] for s in studies}
    if len(protocols) != len(studies):
        raise RuntimeError("The raw snapshot contains duplicate IDs.")

    candidate_ids = pack.index[pack["review_group"] == "PD_TREATMENT_CANDIDATE_REVIEW"]
    pending_ids = [trial_id for trial_id in candidate_ids if decisions.at[trial_id, "clinical_decision"] == "PENDING"]
    before_hash = fingerprint(decisions_file)
    recorded_at = datetime.now(timezone.utc)
    changed_ids = []
    unresolved = []

    for trial_id in pending_ids:
        if trial_id not in protocols:
            raise RuntimeError("A candidate trial is missing from the raw snapshot.")
        protocol = protocols[trial_id]
        failures, link_field, link_excerpt, active_names = verify_trial(protocol, sponsor_decisions)
        if failures:
            unresolved.append({"nct_id": trial_id, "failed_checks": failures})
            continue

        study_specific = link_field == "inclusionCriteria_STUDY_SPECIFIC_REVIEW"
        reason = "PD_COHORT_IN_INCLUSION_CRITERIA" if study_specific else "PD_DRUG_DEVELOPMENT_RULE_V1"
        note = (
            "Registered interventional phase 1-3/early-phase-1 treatment-development study; "
            "first posted within 2015-2024; commercial lead resolved; named non-placebo drug "
            "or biological entry; explicit Parkinson disease link in " + link_field + ". "
            "Scope includes safety, pharmacokinetics, bioavailability, bioequivalence, "
            "and treatment of Parkinson-related symptoms or complications."
        )
        if study_specific:
            note += " Inclusion criteria admit a Parkinson-associated cognitive cohort as well as an Alzheimer cohort; retained as a mixed-disease study."
        evidence = (
            "PD linkage field: " + link_field + "\n" + link_excerpt
            + "\nActive drug/biological entries: " + " | ".join(active_names)
            + "\nBrief summary: " + protocol.get("descriptionModule", {}).get("briefSummary", "")
        )
        updates = {
            "clinical_decision": "INCLUDE",
            "reason_code": reason,
            "decision_notes": note,
            "decision_method": "LLM_ASSISTED_STUDY_SPECIFIC_INCLUSION_REVIEW" if study_specific else "STRUCTURED_ELIGIBILITY_RULE_V1",
            "recorded_at_utc": recorded_at.isoformat(),
            "source_excerpt": evidence[:12000],
            "source_excerpt_truncated": str(len(evidence) > 12000),
        }
        for column, value in updates.items():
            decisions.at[trial_id, column] = value
        changed_ids.append(trial_id)

    if changed_ids:
        backup_folder = review / "backups"
        backup_folder.mkdir(parents=True, exist_ok=True)
        stamp = recorded_at.strftime("%Y%m%dT%H%M%S_%fZ")
        backup_file = backup_folder / f"clinical_decisions_before_rule12_{stamp}.csv"
        shutil.copy2(decisions_file, backup_file)
        decisions.reset_index().to_csv(decisions_file, sep=";", index=False, encoding="utf-8-sig")
        log = {
            "rule": "PD_TREATMENT_DEVELOPMENT_V1",
            "recorded_at_utc": recorded_at.isoformat(),
            "snapshot": SNAPSHOT_NAME,
            "changed_ids": changed_ids,
            "unresolved_checks": unresolved,
            "decisions_before_sha256": before_hash,
            "decisions_after_sha256": fingerprint(decisions_file),
            "raw_snapshot_sha256": fingerprint(raw_file),
            "review_pack_sha256": fingerprint(pack_file),
            "sponsor_decisions_sha256": fingerprint(sponsor_file),
            "backup_file": str(backup_file),
        }
        (review / f"treatment_rule12_log_{stamp}.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
        print("Backup saved to:", backup_file)

    print("TREATMENT RULE APPLIED")
    print("Treatment-group records:", len(candidate_ids))
    print("New INCLUDE decisions:", len(changed_ids))
    print("Candidates left pending by this rule:", len(unresolved))
    print()
    print(decisions["clinical_decision"].value_counts().to_string())
    print()
    pending_in_pack = decisions.loc[pack.index, "clinical_decision"] == "PENDING"
    print("Remaining pending records by review group:")
    print(pack.loc[pending_in_pack, "review_group"].value_counts().to_string())
    print()
    print("Saved decision register:", decisions_file)
    print("Existing non-pending decisions were preserved.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parent)
    main(parser.parse_args().project.resolve())
