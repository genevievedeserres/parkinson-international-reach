"""Record 10 study-specific intervention-classification adjudications for the school snapshot.

Run from the project terminal: python 14_review_intervention_classification.py
Only PENDING entries are changed. Existing INCLUDE/EXCLUDE entries are preserved.
The embedded decisions are LLM-assisted interpretations of the saved registry text,
not an independent human clinical review. See each rationale and evidence excerpt.
"""

import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

SNAPSHOT_NAME = "parkinsons_research_20261121T200122_094848Z"
REVIEW_GROUP = "INTERVENTION_CLASSIFICATION_REVIEW"
ALLOWED_PHASES = {"EARLY_PHASE1", "PHASE1", "PHASE2", "PHASE3"}

# Explicit IDs and source fingerprints limit these interpretations to the reviewed
# records. GENETIC, OTHER and COMBINATION_PRODUCT are not blanket inclusion rules.
PREVIOUSLY_REVIEWED_GROUP_IDS = {"NCT06538298", "NCT05837130", "NCT04116216"}
ADJUDICATIONS = {'NCT05603312': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'GENE_THERAPY_BIOLOGICAL',
                 'scope_tag': 'PD_GENE_THERAPY_ADMINISTRATION',
                 'rationale': 'AAV-mediated GAD gene transfer is administered by bilateral '
                              'infusion in Parkinson disease participants. The GENETIC registry '
                              'code is retained; the described therapeutic gene product qualifies '
                              'within the biological-treatment scope.',
                 'sensitivity_flags': 'GENE_THERAPY',
                 'protocol_sha256': 'd82b94ab391fdd7cd0eb895105324f0979e67626ef531ad10e0fbca9501c2bf4'},
 'NCT04778176': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'DRUG_DELIVERY_COMBINATION',
                 'scope_tag': 'PD_DRUG_DELIVERY_DEVELOPMENT',
                 'rationale': 'The DopaFuse system continuously administers levodopa/carbidopa to '
                              'Parkinson disease patients; plasma exposure, safety and motor '
                              'symptoms are evaluated. This is administration of a medicine '
                              'through a delivery system, rather than a device-only intervention.',
                 'sensitivity_flags': 'DRUG_DELIVERY_STUDY',
                 'protocol_sha256': '76d9e59773307a88a34a5960736ad27508f16ad158134be106468197e742b934'},
 'NCT06037590': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'DRUG_DELIVERY_COMBINATION',
                 'scope_tag': 'HEALTHY_VOLUNTEER_DRUG_BIOAVAILABILITY',
                 'rationale': 'Levodopa Cyclops and INBRIJA administer inhaled levodopa for a '
                              'comparative bioavailability study in healthy volunteers. The '
                              'narrative explicitly links formulation development to treatment of '
                              'Parkinson OFF episodes. Included under the previously documented '
                              'healthy-volunteer development scope.',
                 'sensitivity_flags': 'HEALTHY_VOLUNTEER_STUDY|DRUG_DELIVERY_STUDY|COMPARATIVE_BIOAVAILABILITY',
                 'protocol_sha256': '324f1d4ab4eab4c8230062ead7dfab76c20e49f28d5396348d318a4ad889c32a'},
 'NCT06753331': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'CELL_THERAPY_BIOLOGICAL',
                 'scope_tag': 'PD_CELL_THERAPY_ADMINISTRATION',
                 'rationale': 'DSP-1083 implantation administers dopaminergic progenitor cells '
                              'derived from induced pluripotent stem cells in Parkinson disease '
                              'patients, compared with sham surgery. This is a therapeutic cell '
                              'product despite the COMBINATION_PRODUCT registry code.',
                 'sensitivity_flags': 'CELL_THERAPY',
                 'protocol_sha256': 'c6838e1fa4a6079d4b127bfe4477ac1c43fd5793c7a2a0dfa590c674e5ac2032'},
 'NCT05894343': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'GENE_THERAPY_BIOLOGICAL',
                 'scope_tag': 'PD_ACTIVE_TREATMENT_EXTENSION',
                 'rationale': 'This registration includes both long-term follow-up and an '
                              'active-treatment arm: participants previously randomized to sham '
                              'surgery in MGT-GAD-025 can receive open-label bilateral AAV-GAD '
                              'treatment. It is not follow-up-only. Count as a distinct eligible '
                              'NCT registration under the current rule; retain its link to the '
                              'parent registration and assess sensitivity excluding linked '
                              'extensions.',
                 'sensitivity_flags': 'GENE_THERAPY|LINKED_ACTIVE_TREATMENT_EXTENSION',
                 'linked_nct_id': 'NCT05603312',
                 'supporting_source_url': 'https://cdn.clinicaltrials.gov/large-docs/12/NCT05603312/Prot_SAP_000.pdf',
                 'supporting_source_accessed_on': '2026-11-22',
                 'supporting_source_note': 'Parent protocol MGT-GAD-025 v6.0 dated 2023-09-22 '
                                           'describes the option of bilateral open-label AAV-GAD '
                                           'for sham participants in MGT-GAD-026. The snapshot arm '
                                           'descriptions directly establish the active treatment.',
                 'protocol_sha256': '48762cecc812e81854ce6ae2863c30d8d7dc01553a2bdc7a89c00605187a88a0'},
 'NCT06647277': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'MICROBIOTA_BIOLOGICAL_TREATMENT',
                 'scope_tag': 'PD_MICROBIOTA_TREATMENT_ADMINISTRATION',
                 'rationale': 'The narrative describes fecal microbiota transplantation following '
                              'ten days of vancomycin in Parkinson disease patients, with safety '
                              'and Parkinson symptom/quality-of-life assessments. Included as '
                              'biological treatment development despite COMBINATION_PRODUCT and '
                              'SUPPORTIVE_CARE labels. FDA biological-product classification '
                              'supports the product-family interpretation; it does not establish '
                              'efficacy or approval for Parkinson disease.',
                 'sensitivity_flags': 'MICROBIOTA_TREATMENT|SUPPORTIVE_CARE_LABEL',
                 'supporting_source_url': 'https://www.fda.gov/vaccines-blood-biologics/fecal-microbiota-products',
                 'supporting_source_accessed_on': '2026-11-22',
                 'supporting_source_note': 'FDA identifies fecal microbiota products used for '
                                           'disease diagnosis, prevention or treatment as '
                                           'biological products. Used solely to support '
                                           'intervention-family classification, not a finding '
                                           'about this trial product or indication approval.',
                 'protocol_sha256': 'f295fb00ce27abd51ca2a9dbc2f365971b5fca344c8862f0e3167d9c6f9ea906'},
 'NCT03462043': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'DRUG_DELIVERY_COMBINATION',
                 'scope_tag': 'PD_DRUG_DELIVERY_BIOAVAILABILITY',
                 'rationale': 'ND0612 subcutaneous infusion and carbidopa-levodopa enteral '
                              'suspension administer qualifying medicines to advanced Parkinson '
                              'disease patients for a relative-bioavailability comparison. Drug '
                              'delivery combination coding does not make this a device-only study.',
                 'sensitivity_flags': 'DRUG_DELIVERY_STUDY|COMPARATIVE_BIOAVAILABILITY',
                 'protocol_sha256': 'd4f6f981bbe5f0bb1ee2eccec1cbbd8da431c56a65c2805cd4c40a5b1e46b4ad'},
 'NCT03541356': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'DRUG_DELIVERY_COMBINATION',
                 'scope_tag': 'PD_INTRANASAL_DRUG_DEVELOPMENT',
                 'rationale': 'INP103 uses the POD device to administer intranasal levodopa, '
                              'including a levodopa/carbidopa arm, in levodopa-responsive '
                              'Parkinson disease patients. Safety, pharmacokinetics and '
                              'pharmacodynamic response are studied; this is medicine development '
                              'through a delivery device.',
                 'sensitivity_flags': 'DRUG_DELIVERY_STUDY',
                 'protocol_sha256': '02ff5011d6ef021f65a1afd8b27e3dc92067fe012023918dab5dbda3a99b0bd3'},
 'NCT02408562': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'THERAPEUTIC_PROTEIN_BIOLOGICAL',
                 'scope_tag': 'PD_PROTEIN_INFUSION_DEVELOPMENT',
                 'rationale': 'The experimental arm administers sNN0031 infusion solution through '
                              'an implanted infusion system in Parkinson disease patients, versus '
                              'artificial-CSF placebo. The intervention alias is rhPDGF-BB and an '
                              'outcome measures Platelet Derived Growth Factor-BB in CSF. Included '
                              'as therapeutic protein development, while retaining the original '
                              'OTHER registry code.',
                 'sensitivity_flags': 'THERAPEUTIC_PROTEIN|INFUSION_DELIVERY_STUDY',
                 'protocol_sha256': '5afd30967642916af07ad091098aad48129cd81ec88d48f70723cb2713887b99'},
 'NCT03683225': {'decision': 'INCLUDE',
                 'reason_code': 'PD_TREATMENT_INTERVENTION_NARRATIVE_REVIEW',
                 'family': 'DRUG_COMBINATION',
                 'scope_tag': 'PD_DRUG_COMBINATION_DEVELOPMENT',
                 'rationale': 'CTC-413 administers pramipexole ER with aprepitant for safety, '
                              'tolerability and initial efficacy. Although the title says '
                              'parkinsonian disorders, the detailed description explicitly states '
                              'all participants have idiopathic Parkinson disease.',
                 'sensitivity_flags': 'DRUG_COMBINATION_STUDY',
                 'protocol_sha256': '092af26a2685b85767566c33e09dbb1fab8f12d7fbf130aa82cf208e2ccdc49b'}}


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
        "Arms: " + json.dumps(protocol.get("armsInterventionsModule", {}).get("armGroups", []), ensure_ascii=False),
        "Interventions: " + json.dumps(products, ensure_ascii=False),
        "Brief summary: " + description.get("briefSummary", ""),
        "Detailed description: " + description.get("detailedDescription", ""),
        "Outcomes: " + json.dumps(protocol.get("outcomesModule", {}), ensure_ascii=False),
    ]
    return "\n\n".join(sections)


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
    if group_ids != set(ADJUDICATIONS) | PREVIOUSLY_REVIEWED_GROUP_IDS:
        raise RuntimeError("This script expects 10 reviewed intervention IDs and 3 previously reviewed non-drug IDs in this snapshot group.")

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
    skipped_ids = []
    counts = Counter()
    recorded_at = datetime.now(timezone.utc)
    for trial_id, adjudication in ADJUDICATIONS.items():
        row = decisions[trial_id]
        if row["clinical_decision"] != "PENDING":
            skipped_ids.append(trial_id)
            continue
        evidence = source_evidence(protocols[trial_id])
        updates = {
            "clinical_decision": adjudication["decision"],
            "reason_code": adjudication["reason_code"],
            "decision_notes": adjudication["rationale"] + " Scope: clinical_eligibility_rules_v1; interpretation of the downloaded registry record.",
            "decision_method": "LLM_ASSISTED_STUDY_SPECIFIC_INTERVENTION_REVIEW",
            "recorded_at_utc": recorded_at.isoformat(),
            "source_excerpt": evidence[:12000],
            "source_excerpt_truncated": str(len(evidence) > 12000),
            "clinical_scope_tag": adjudication["scope_tag"],
            "source_protocol_sha256": adjudication["protocol_sha256"],
            "adjudicated_intervention_family": adjudication["family"],
            "sensitivity_flags": adjudication["sensitivity_flags"],
            "linked_nct_id": adjudication.get("linked_nct_id", ""),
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
        backup_file = backup_folder / f"clinical_decisions_before_rule14_{stamp}.csv"
        before_hash = fingerprint(decisions_file)
        input_hashes = {"raw_snapshot": fingerprint(raw_file), "review_pack": fingerprint(pack_file), "sponsor_decisions": fingerprint(sponsor_file)}
        shutil.copy2(decisions_file, backup_file)
        temporary_file = decisions_file.with_name(f"clinical_decisions_rule14_{stamp}.tmp")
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
            "batch": "INTERVENTION_CLASSIFICATION_STUDY_SPECIFIC_REVIEW_V1",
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
        (review / f"intervention_classification14_log_{stamp}.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Backup saved to:", backup_file)

    print("INTERVENTION-CLASSIFICATION REVIEW APPLIED")
    print("Study-specific records checked:", len(ADJUDICATIONS))
    print("New INCLUDE decisions:", counts["INCLUDE"])
    print("New EXCLUDE decisions:", counts["EXCLUDE"])
    print("Existing non-pending decisions preserved in this batch:", len(skipped_ids))
    print()
    totals = Counter(row["clinical_decision"] for row in decision_rows)
    for label in ("INCLUDE", "EXCLUDE", "PENDING"):
        print(f"{label:8s} {totals[label]:4d}")
    print()
    print("Remaining pending records by review group:")
    pending_groups = Counter(pack[key]["review_group"] for key in pack if decisions[key]["clinical_decision"] == "PENDING")
    for group, count in pending_groups.most_common():
        print(f"{group:36s} {count:4d}")
    print()
    print("Saved decision register:", decisions_file)
    print("Existing non-pending decisions were preserved.")
    print("PENDING remains unresolved; final sponsor aggregation still requires eligibility and identity checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parent)
    arguments = parser.parse_args()
    main(arguments.project)
