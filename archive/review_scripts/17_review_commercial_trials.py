"""Record 4 study-specific clinical reviews after commercial-lead confirmation for the school snapshot.

Run from the project terminal: python 17_review_commercial_trials.py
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
ASSESSMENT_ID = "COMMERCIAL_TRIAL_REVIEW17_V1"
ALLOWED_PHASES = {"EARLY_PHASE1", "PHASE1", "PHASE2", "PHASE3"}

# Four explicit records. Three are included under the current scope; one receives
# a documented unresolved assessment and stays PENDING.
ADJUDICATIONS = {'NCT04220762': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_COMMERCIAL_LEAD_CONFIRMED',
                 'scope_tag': 'PD_PATIENT_DRUG_DOSE_DEVELOPMENT',
                 'sensitivity_flags': 'COMMERCIAL_CRO_LEAD|BOTANICAL_DRUG_AS_REGISTERED',
                 'rationale': 'The phase 2 study assigns WIN-1001X dose groups or placebo to '
                              'participants with early Parkinson disease and evaluates '
                              'motor/nonmotor outcomes. The registry classifies the '
                              'investigational product as DRUG, and the commercial Medi Help Line '
                              'lead is confirmed by batch 16. Include under the existing '
                              'drug-development scope. Product ownership is not attributed to the '
                              'CRO.',
                 'protocol_sha256': '46ba3c4eb2274873cba99f8c4c00fadb0fc27d312475d716d44a3320ccff2c54'},
 'NCT02763137': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_COMMERCIAL_LEAD_CONFIRMED',
                 'scope_tag': 'PD_PATIENT_DRUG_ADMINISTRATION_PK',
                 'sensitivity_flags': 'CORPORATE_HEALTHCARE_LEAD|DRUG_ADMINISTRATION_STUDY|FIRST_POSTED_AFTER_ACTUAL_COMPLETION',
                 'rationale': 'The registered phase 2 trial administers levodopa/carbidopa with '
                              'intermittent versus semi-continuous oral dosing to Parkinson '
                              'disease participants for pharmacokinetics, tolerability and motor '
                              'response. IRCCS San Raffaele Roma is a confirmed corporate lead. '
                              'First Posted is 2016-05-05, so the record belongs to the 2015-2019 '
                              'registration period even though the reported actual completion is '
                              '2015-10. Retain retrospective-registration sensitivity flag.',
                 'protocol_sha256': 'b1c1da0cb42a0caf114295636131c04ed10aa58530bf52c2afdaebb9307175fb'},
 'NCT04569656': {'decision': 'INCLUDE',
                 'reason_code': 'PD_SYMPTOM_TREATMENT_AS_REGISTERED_DRUG',
                 'scope_tag': 'PD_CONSTIPATION_FIBER_PREPARATION_AS_REGISTERED_DRUG',
                 'sensitivity_flags': 'CORPORATE_HEALTHCARE_LEAD|PD_SYMPTOM_COMPLICATION_TREATMENT|FIBER_PREPARATION_SCOPE_BOUNDARY|FIRST_POSTED_AFTER_ACTUAL_COMPLETION',
                 'rationale': 'The phase 2 interventional trial administers a partially hydrolyzed '
                              'guar-gum/sodium-hyaluronate preparation to Parkinson disease '
                              'patients with constipation. It is retained under the current '
                              'registry-based DRUG and Parkinson-complication treatment scope, '
                              'with a fiber-preparation boundary flag for a stricter '
                              'pharmaceutical scope analysis. This is not an assertion of '
                              'medicinal-product approval or regulatory classification. Actual '
                              'completion is 2016-12-20 but First Posted is 2020-09-30; the '
                              'follow-up-period registration is not evidence of research newly '
                              'conducted in 2020.',
                 'protocol_sha256': '5133e7b12ed6b16b296081fc5a41c5c58a70ca933c086d73dff8aedfea381c16'},
 'NCT03944447': {'decision': 'PENDING',
                 'reason_code': 'TREATMENT_DESIGN_AND_SPONSOR_RESPONSIBILITY_REVIEW',
                 'scope_tag': 'BROAD_CANNABIS_STUDY_DESIGN_UNRESOLVED',
                 'sensitivity_flags': 'BROAD_MULTICONDITION_STUDY|TREATMENT_ASSIGNMENT_UNRESOLVED|LLC_INC_RESPONSIBILITY_DISTINCTION',
                 'rationale': 'Parkinson disease is explicitly a registry condition, and the '
                              'record is labelled interventional phase 2 TREATMENT with a DRUG '
                              'entry. The narrative emphasizes existing cannabis use, '
                              'recommendations/certifications and repeated questionnaires; '
                              'optional devices and multiple aims make the exact qualifying '
                              'treatment-development component unclear. Do not classify it as '
                              'observational solely from this description, and do not reject it '
                              'solely for lacking a Parkinson-specific outcome. A 2022 '
                              'applicant-authored grant proposal explicitly names NCT03944447 but '
                              'describes both prior observational work and planned treatment '
                              'research focused on pain/veterans. It distinguishes nonprofit OMNI '
                              'Medical Services Inc. from a separate clinic-operating LLC. Retain '
                              'the registered LLC lead and its existing company decision; do not '
                              'replace it with the nonprofit collaborator. Eligibility remains '
                              'unresolved pending clarification of study-specific intervention '
                              'assignment and sponsor responsibilities.',
                 'supporting_source_url': 'https://www.michigan.gov/cra/-/media/Project/Websites/cra/Grant-Information/FY22-VMR-Grant-Program---Received-Proposals/Omni-Medical-Services-2022.pdf?hash=A94BA79FBA439421B0083AEF765C406B&rev=cd3353af98144172960ef43292413176',
                 'supporting_source_accessed_on': '2026-11-22',
                 'supporting_source_note': 'Applicant-authored 2022 research proposal hosted by '
                                           'the State of Michigan. Pages 2-3 distinguish nonprofit '
                                           'Inc. from the LLC managing affiliated clinics and '
                                           'identify NCT03944447; subsequent sections describe '
                                           'past observational data and planned treatment '
                                           'research. This proposal does not resolve the '
                                           'qualifying Parkinson treatment-study component of the '
                                           'frozen registry record. No finding of grant award, '
                                           'study execution or regulatory approval is inferred.',
                 'protocol_sha256': '993843d4c0d8921f0679a0629712acb286e56460e4fbe05c292201265da0be27'}}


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
        raise RuntimeError("This script expects the four reviewed IDs in the original sponsor-review group.")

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

    changed_ids = []
    already_recorded_pending = []
    skipped_ids = []
    counts = Counter()
    recorded_at = datetime.now(timezone.utc)
    for trial_id, adjudication in ADJUDICATIONS.items():
        row = decisions[trial_id]
        if row["clinical_decision"] != "PENDING":
            skipped_ids.append(trial_id)
            continue
        if adjudication["decision"] == "PENDING" and row.get("clinical_review_assessment_id") == ASSESSMENT_ID and row.get("source_protocol_sha256") == adjudication["protocol_sha256"]:
            already_recorded_pending.append(trial_id)
            continue
        evidence = source_evidence(protocols[trial_id])
        if adjudication.get("supporting_source_url"):
            evidence += "\nSupplementary source URL: " + adjudication["supporting_source_url"] + "\nSupplementary source PARAPHRASE: " + adjudication["supporting_source_note"]
        note = adjudication["rationale"] + " Scope: clinical_eligibility_rules_v1; interpretation of the downloaded registry record."
        old_note = row.get("decision_notes", "").strip()
        if old_note:
            note = old_note + "\n\n[Study-specific review 17] " + note
        completion = protocols[trial_id].get("statusModule", {}).get("completionDateStruct", {})
        updates = {
            "clinical_decision": adjudication["decision"],
            "reason_code": adjudication["reason_code"],
            "decision_notes": note,
            "decision_method": "LLM_ASSISTED_STUDY_SPECIFIC_COMMERCIAL_TRIAL_REVIEW",
            "recorded_at_utc": recorded_at.isoformat(),
            "source_excerpt": evidence[:12000],
            "source_excerpt_truncated": str(len(evidence) > 12000),
            "clinical_scope_tag": adjudication["scope_tag"],
            "source_protocol_sha256": adjudication["protocol_sha256"],
            "clinical_review_assessment_id": ASSESSMENT_ID,
            "sensitivity_flags": adjudication["sensitivity_flags"],
            "registration_timing_flag": registration_timing(protocols[trial_id]),
            "completion_date_at_snapshot": completion.get("date", ""),
            "completion_date_type_at_snapshot": completion.get("type", ""),
            "supporting_source_url": adjudication.get("supporting_source_url", ""),
            "supporting_source_accessed_on": adjudication.get("supporting_source_accessed_on", ""),
            "supporting_source_note": adjudication.get("supporting_source_note", ""),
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
        backup_file = backup_folder / f"clinical_decisions_before_rule17_{stamp}.csv"
        before_hash = fingerprint(decisions_file)
        input_hashes = {"raw_snapshot": fingerprint(raw_file), "review_pack": fingerprint(pack_file), "sponsor_decisions": fingerprint(sponsor_file)}
        shutil.copy2(decisions_file, backup_file)
        temporary_file = decisions_file.with_name(f"clinical_decisions_rule17_{stamp}.tmp")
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
            "batch": "COMMERCIAL_TRIAL_STUDY_SPECIFIC_REVIEW17_V1",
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
        (review / f"commercial_trials17_log_{stamp}.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Backup saved to:", backup_file)

    print("COMMERCIAL-TRIAL CLINICAL REVIEW APPLIED")
    print("Study-specific records checked:", len(ADJUDICATIONS))
    print("New INCLUDE decisions:", counts["INCLUDE"])
    print("New EXCLUDE decisions:", counts["EXCLUDE"])
    print("New unresolved assessments; kept PENDING:", counts["PENDING"])
    print("Unresolved assessment already recorded:", len(already_recorded_pending))
    print("Existing non-pending decisions preserved in this batch:", len(skipped_ids))
    print()
    totals = Counter(row["clinical_decision"] for row in decision_rows)
    for label in ("INCLUDE", "EXCLUDE", "PENDING"):
        print(f"{label:8s} {totals[label]:4d}")
    print()
    reviewed_commercial_pending = sum(decisions[key]["clinical_decision"] == "PENDING" for key in ADJUDICATIONS)
    other_pending = sum(decisions[key]["clinical_decision"] == "PENDING" for key in pack if key not in ADJUDICATIONS)
    print("Commercial-trial clinical review still unresolved:", reviewed_commercial_pending)
    print("Other pending records; sponsor review remains:", other_pending)
    print()
    print("Saved decision register:", decisions_file)
    print("Existing non-pending decisions were preserved.")
    print("PENDING remains unresolved; final sponsor aggregation still requires eligibility and identity checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parent)
    arguments = parser.parse_args()
    main(arguments.project)
