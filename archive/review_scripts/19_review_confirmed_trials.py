"""Record 2 clinical adjudications after the second sponsor-entity batch for the school snapshot.

Run from the project terminal: python 19_review_confirmed_trials.py
Only PENDING entries are changed. Existing INCLUDE/EXCLUDE entries are preserved.
The embedded decisions are LLM-assisted interpretations of the saved registry text,
not an independent human clinical review. See each rationale and evidence excerpt.
"""

import argparse
import calendar
import csv
import hashlib
import json
import shutil
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

SNAPSHOT_NAME = "parkinsons_research_20261121T200122_094848Z"
REVIEW_GROUP = "SPONSOR_IDENTITY_REVIEW"
ALLOWED_PHASES = {"EARLY_PHASE1", "PHASE1", "PHASE2", "PHASE3"}

# Two explicit records with reviewed treatment administration and confirmed company
# type. A commercial sponsor by itself is not an automatic inclusion rule.
ADJUDICATIONS = {'NCT06141317': {'decision': 'INCLUDE',
                 'reason_code': 'PD_BIOLOGICAL_TREATMENT_COMMERCIAL_LEAD_CONFIRMED',
                 'scope_tag': 'PD_PATIENT_CELL_TREATMENT_DEVELOPMENT',
                 'intervention_family': 'CELL_THERAPY_BIOLOGICAL',
                 'expected_product_name': 'PASC transplantation (25 million PASCs/patient)',
                 'expected_product_type': 'BIOLOGICAL',
                 'sensitivity_flags': 'CELL_THERAPY|FIRST_POSTED_AFTER_REPORTED_STUDY_START',
                 'rationale': 'The registered phase 1/2 randomized interventional study '
                              'administers adipose-derived cell treatment to Parkinson disease '
                              'participants, with saline control and therapeutic/safety '
                              'assessments. The product is registered as BIOLOGICAL and the '
                              'ClusterXStem-Costa Rica lead has a documented commercial YES '
                              'decision. First Posted is 2023-11-21, placing the registration in '
                              'the 2020-2024 period. This is after the reported actual start '
                              '(2023-06-23), and before reported actual completion (2025-09-01). '
                              'Inclusion concerns registry-study eligibility, not proof of product '
                              'properties, clinical benefit or approval. Do not merge the Costa '
                              'Rica company with its affiliates.',
                 'protocol_sha256': 'b0f759ed2869e287ce67cc99cb5828c409705a6a5fa774b307c1b034429cfabd'},
 'NCT04730245': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DRUG_REGIMEN_COMMERCIAL_LEAD_CONFIRMED',
                 'scope_tag': 'PD_MOTOR_COMPLICATION_DRUG_REGIMEN',
                 'intervention_family': 'DRUG_REGIMEN',
                 'expected_product_name': 'sodium phosphate enema, oral rifaximin and polyethylene '
                                          'glycol',
                 'expected_product_type': 'DRUG',
                 'sensitivity_flags': 'COMMERCIAL_HEALTHCARE_LEAD|PD_SYMPTOM_COMPLICATION_TREATMENT|SINGLE_GROUP_DRUG_REGIMEN|FIRST_POSTED_AFTER_ACTUAL_COMPLETION|FIRST_POSTED_AFTER_REPORTED_STUDY_START',
                 'rationale': 'The registered phase 1 interventional study administers a '
                              'sodium-phosphate enema, oral rifaximin and polyethylene-glycol '
                              'regimen to Parkinson disease participants with motor complications. '
                              'The intervention is registered as DRUG and the Torre Medica Sante '
                              'lead has a documented commercial YES decision. It is drug-regimen '
                              'development involving microbiota modification, not a '
                              'fecal-microbiota transplant study. First Posted is 2021-01-29, so '
                              'it belongs to the 2020-2024 registration period, while actual '
                              'completion is recorded as 2020-03-30. Retain the single-group and '
                              'late-registration flags; the registration is not proof of research '
                              'newly conducted in 2021.',
                 'protocol_sha256': '3a8f8138660347bf5fb7858c913153b8a0a5c6128e583ba5607ae253ceefbff1'}}


def fingerprint(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def protocol_fingerprint(protocol):
    canonical = json.dumps(protocol, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, delimiter=";")
        fields = reader.fieldnames or []
        if not set(required).issubset(fields):
            raise RuntimeError(f"Required columns are missing from {path.name}.")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise RuntimeError(f"Malformed CSV rows in {path.name} need review.")
    return rows, fields


def by_trial_id(rows, label):
    indexed = {}
    for row in rows:
        key = row["nct_id"]
        if not key or key in indexed:
            raise RuntimeError(f"Blank or duplicate trial IDs in {label} need review.")
        indexed[key] = row
    return indexed


def source_evidence(protocol):
    identification = protocol["identificationModule"]
    design = protocol.get("designModule", {})
    description = protocol.get("descriptionModule", {})
    products = protocol.get("armsInterventionsModule", {}).get("interventions", [])
    sections = [
        "Brief title: " + identification.get("briefTitle", ""),
        "Official title: " + identification.get("officialTitle", ""),
        "Registered purpose: " + design.get("designInfo", {}).get("primaryPurpose", "MISSING"),
        "Registered conditions: " + " | ".join(protocol.get("conditionsModule", {}).get("conditions", [])),
        "Study dates: " + json.dumps(protocol.get("statusModule", {}), ensure_ascii=False),
        "Design: " + json.dumps(design, ensure_ascii=False),
        "Arms: " + json.dumps(protocol.get("armsInterventionsModule", {}).get("armGroups", []), ensure_ascii=False),
        "Interventions: " + json.dumps(products, ensure_ascii=False),
        "Brief summary: " + description.get("briefSummary", ""),
        "Detailed description: " + description.get("detailedDescription", ""),
        "Outcomes: " + json.dumps(protocol.get("outcomesModule", {}), ensure_ascii=False),
    ]
    return "\n\n".join(sections)


def registration_timing(protocol):
    """Compare First Posted with bounds of an ACTUAL completion date.

    A partial completion month/year is treated as an interval, not an invented
    exact day. Estimated completion does not establish actual late registration.
    These flags do not change the First Posted period definition.
    """
    status = protocol.get("statusModule", {})
    completion = status.get("completionDateStruct", {})
    value = completion.get("date", "")
    if completion.get("type") != "ACTUAL" or not value:
        return "ACTUAL_COMPLETION_DATE_NOT_AVAILABLE"
    pieces = value.split("-")
    try:
        if len(pieces) == 3:
            earliest = latest = date.fromisoformat(value)
        elif len(pieces) == 2:
            year, month = map(int, pieces)
            earliest = date(year, month, 1)
            latest = date(year, month, calendar.monthrange(year, month)[1])
        elif len(pieces) == 1:
            earliest = date(int(value), 1, 1)
            latest = date(int(value), 12, 31)
        else:
            return "COMPLETION_DATE_NEEDS_REVIEW"
        first_posted = date.fromisoformat(status.get("studyFirstPostDateStruct", {}).get("date", ""))
    except ValueError:
        return "DATE_INFORMATION_NEEDS_REVIEW"
    if first_posted > latest:
        return "FIRST_POSTED_AFTER_ACTUAL_COMPLETION"
    if first_posted < earliest:
        return "FIRST_POSTED_BEFORE_ACTUAL_COMPLETION"
    return "FIRST_POSTED_WITHIN_COMPLETION_DATE_INTERVAL"


def main(project_folder):
    processed = project_folder / "data" / "processed" / SNAPSHOT_NAME
    review = project_folder / "data" / "review" / SNAPSHOT_NAME
    raw_file = project_folder / "data" / "raw" / SNAPSHOT_NAME / "all_studies.json"
    pack_file = processed / "clinical_review_pack.csv"
    decisions_file = review / "clinical_eligibility_decisions.csv"
    sponsor_file = review / "sponsor_commercial_review.csv"

    pack_rows, _ = read_csv(pack_file, ["nct_id", "review_group"])
    decision_rows, decision_fields = read_csv(decisions_file, ["nct_id", "clinical_decision"])
    sponsor_rows, _ = read_csv(sponsor_file, ["lead_sponsor", "sponsor_class", "commercial_decision"])
    pack = by_trial_id(pack_rows, "clinical review pack")
    decisions = by_trial_id(decision_rows, "clinical decision register")
    if not set(pack).issubset(decisions):
        raise RuntimeError("Some review-pack IDs are missing from the decision register.")
    if any(row["clinical_decision"] not in {"INCLUDE", "EXCLUDE", "PENDING"} for row in decision_rows):
        raise RuntimeError("An unrecognized clinical decision needs review.")
    group_ids = {key for key, row in pack.items() if row["review_group"] == REVIEW_GROUP}
    if not set(ADJUDICATIONS).issubset(group_ids):
        raise RuntimeError("This script expects the two reviewed IDs in the original sponsor-review group.")

    commercial = {}
    for row in sponsor_rows:
        key = (row["lead_sponsor"], row["sponsor_class"])
        if key in commercial:
            raise RuntimeError("Duplicate sponsor decision keys need review.")
        value = row["commercial_decision"]
        if value not in {"", "YES", "NO", "UNSURE"}:
            raise RuntimeError("An unrecognized sponsor decision needs review.")
        commercial[key] = value

    studies = json.loads(raw_file.read_text(encoding="utf-8"))["studies"]
    protocols = {}
    for study in studies:
        protocol = study["protocolSection"]
        key = protocol["identificationModule"]["nctId"]
        if key in protocols:
            raise RuntimeError("Duplicate trial IDs in the raw snapshot need review.")
        protocols[key] = protocol

    # Validate every reviewed source before changing any row or writing any file.
    for trial_id, adjudication in ADJUDICATIONS.items():
        if trial_id not in protocols:
            raise RuntimeError(f"{trial_id} is missing from the raw snapshot.")
        protocol = protocols[trial_id]
        if protocol_fingerprint(protocol) != adjudication["protocol_sha256"]:
            raise RuntimeError(f"{trial_id} differs from the reviewed snapshot. Re-review its source before applying this decision.")
        design = protocol.get("designModule", {})
        phases = set(design.get("phases", []))
        if design.get("studyType") != "INTERVENTIONAL" or not phases or not phases.issubset(ALLOWED_PHASES):
            raise RuntimeError(f"{trial_id} fails the study-type/phase checks.")
        posted = protocol.get("statusModule", {}).get("studyFirstPostDateStruct", {}).get("date", "")
        if not date(2015, 1, 1) <= date.fromisoformat(posted) <= date(2024, 12, 31):
            raise RuntimeError(f"{trial_id} is outside the registration window.")
        sponsor = protocol.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})
        key = (sponsor.get("name", ""), sponsor.get("class", ""))
        status = commercial.get(key, "") or ("YES" if key[1] == "INDUSTRY" else "UNRESOLVED")
        if status != "YES":
            raise RuntimeError(f"{trial_id} does not have a resolved commercial lead.")
        products = protocol.get("armsInterventionsModule", {}).get("interventions", [])
        if not any(item.get("name") == adjudication["expected_product_name"] and item.get("type") == adjudication["expected_product_type"] for item in products):
            raise RuntimeError(f"{trial_id} no longer lists the reviewed active treatment.")


    changed_ids = []
    skipped_ids = []
    counts = Counter()
    recorded_at = datetime.now(timezone.utc)
    for trial_id, adjudication in ADJUDICATIONS.items():
        row = decisions[trial_id]
        if row["clinical_decision"] != "PENDING":
            skipped_ids.append(trial_id)
            continue
        evidence = source_evidence(protocols[trial_id])
        note = adjudication["rationale"] + " Scope: clinical_eligibility_rules_v1; interpretation of the downloaded registry record."
        old_note = row.get("decision_notes", "").strip()
        if old_note:
            note = old_note + "\n\n[Study-specific review 19] " + note
        status_module = protocols[trial_id].get("statusModule", {})
        completion = status_module.get("completionDateStruct", {})
        updates = {
            "clinical_decision": adjudication["decision"],
            "reason_code": adjudication["reason_code"],
            "decision_notes": note,
            "decision_method": "LLM_ASSISTED_STUDY_SPECIFIC_CONFIRMED_TRIAL_REVIEW",
            "recorded_at_utc": recorded_at.isoformat(),
            "source_excerpt": evidence[:12000],
            "source_excerpt_truncated": str(len(evidence) > 12000),
            "clinical_scope_tag": adjudication["scope_tag"],
            "source_protocol_sha256": adjudication["protocol_sha256"],
            "adjudicated_intervention_family": adjudication["intervention_family"],
            "sensitivity_flags": adjudication["sensitivity_flags"],
            "registration_timing_flag": registration_timing(protocols[trial_id]),
            "first_posted_at_snapshot": status_module.get("studyFirstPostDateStruct", {}).get("date", ""),
            "start_date_at_snapshot": status_module.get("startDateStruct", {}).get("date", ""),
            "start_date_type_at_snapshot": status_module.get("startDateStruct", {}).get("type", ""),
            "completion_date_at_snapshot": completion.get("date", ""),
            "completion_date_type_at_snapshot": completion.get("type", ""),
        }
        row.update(updates)
        for column in updates:
            if column not in decision_fields:
                decision_fields.append(column)
        changed_ids.append(trial_id)
        counts[adjudication["decision"]] += 1

    if changed_ids:
        stamp = recorded_at.strftime("%Y%m%dT%H%M%S_%fZ")
        backup_folder = review / "backups"
        backup_folder.mkdir(parents=True, exist_ok=True)
        backup_file = backup_folder / f"clinical_decisions_before_rule19_{stamp}.csv"
        before_hash = fingerprint(decisions_file)
        input_hashes = {"raw_snapshot": fingerprint(raw_file), "review_pack": fingerprint(pack_file), "sponsor_decisions": fingerprint(sponsor_file)}
        shutil.copy2(decisions_file, backup_file)
        temporary_file = decisions_file.with_name(f"clinical_decisions_rule19_{stamp}.tmp")
        try:
            with temporary_file.open("w", encoding="utf-8-sig", newline="") as target:
                writer = csv.DictWriter(target, fieldnames=decision_fields, delimiter=";", restval="")
                writer.writeheader()
                writer.writerows(decision_rows)
            temporary_file.replace(decisions_file)
        finally:
            if temporary_file.exists():
                temporary_file.unlink()
        log = {
            "batch": "CONFIRMED_TRIAL_STUDY_SPECIFIC_REVIEW19_V1",
            "snapshot": SNAPSHOT_NAME,
            "recorded_at_utc": recorded_at.isoformat(),
            "changed_ids": changed_ids,
            "preserved_non_pending_ids": skipped_ids,
            "decisions_before_sha256": before_hash,
            "decisions_after_sha256": fingerprint(decisions_file),
            "input_sha256": input_hashes,
            "backup_file": str(backup_file),
            "adjudications": ADJUDICATIONS,
        }
        (review / f"confirmed_trials19_log_{stamp}.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Backup saved to:", backup_file)

    print("CONFIRMED-TRIAL CLINICAL REVIEW APPLIED")
    print("Study-specific records checked:", len(ADJUDICATIONS))
    print("New INCLUDE decisions:", counts["INCLUDE"])
    print("New EXCLUDE decisions:", counts["EXCLUDE"])
    print("Existing non-pending decisions preserved in this batch:", len(skipped_ids))
    print()
    totals = Counter(row["clinical_decision"] for row in decision_rows)
    for label in ("INCLUDE", "EXCLUDE", "PENDING"):
        print(f"{label:8s} {totals[label]:4d}")
    print()
    commercial_pending = []
    unresolved_sponsor_pending = []
    for trial_id, row in decisions.items():
        if row["clinical_decision"] != "PENDING" or trial_id not in pack:
            continue
        trial = pack[trial_id]
        key = (trial["lead_sponsor"], trial["sponsor_class"])
        commercial_status = commercial.get(key, "") or ("YES" if key[1] == "INDUSTRY" else "UNRESOLVED")
        if commercial_status == "YES":
            commercial_pending.append(trial_id)
        else:
            unresolved_sponsor_pending.append(trial_id)
    print("Commercial-trial clinical review still unresolved:", len(commercial_pending))
    print("Pending trials needing more sponsor review:", len(unresolved_sponsor_pending))
    print("Remaining pending trial IDs:")
    for trial_id in commercial_pending + unresolved_sponsor_pending:
        print(trial_id, "-", pack[trial_id]["lead_sponsor"])
    print()
    print("Saved decision register:", decisions_file)
    print("Existing non-pending decisions were preserved.")
    print("PENDING remains unresolved; final sponsor aggregation still requires eligibility and identity checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parent)
    arguments = parser.parse_args()
    main(arguments.project)
