"""Record 25 study-specific development-purpose adjudications for the school snapshot.

Run from the project terminal: python 13_review_development_purpose.py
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
REVIEW_GROUP = "DEVELOPMENT_PURPOSE_REVIEW"
ALLOWED_PHASES = {"EARLY_PHASE1", "PHASE1", "PHASE2", "PHASE3"}

# Explicit IDs and source fingerprints prevent this adjudication from becoming
# a blanket rule that includes all BASIC_SCIENCE, OTHER or missing-purpose trials.
ADJUDICATIONS = {'NCT03407378': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'PD_PATIENT_TREATMENT_DEVELOPMENT',
                 'rationale': 'IPT803 is administered as an adjunct/new treatment in patients with '
                              'Parkinson disease; movement improvement and individual treatment '
                              'response are assessed.',
                 'protocol_sha256': '0ef587443d616526746c078114784d81f2c7abe18e86191496179a3437d77bce'},
 'NCT02562768': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_AND_PD_DRUG_DEVELOPMENT',
                 'rationale': 'LY3154207 safety and tolerability are evaluated in healthy '
                              'participants and a contingent Parkinson disease cohort.',
                 'protocol_sha256': 'ef454d1886fc1770a4e2305950659fbc0446057aeaeb013086f622912f07f243'},
 'NCT03022799': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_DRUG_DEVELOPMENT',
                 'rationale': 'KM-819 single/multiple ascending-dose safety, tolerability and '
                              'pharmacokinetics study in healthy volunteers. The title and '
                              'registered condition explicitly link development to Parkinson '
                              'disease.',
                 'protocol_sha256': '69202defd5bc2b296e1d9d3369506dce9de94944959de283ebd2e65c6c5c3d30'},
 'NCT04338997': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'PD_PATIENT_DRUG_DEVELOPMENT',
                 'rationale': 'IZD174 is administered in a dose-escalation study in Parkinson '
                              'disease patients to assess exposure in plasma and cerebrospinal '
                              'fluid.',
                 'protocol_sha256': '72501f97f1b580fefca2cb9f8e6a68764ccc77cd24d0fc55f253e997629c3a5a'},
 'NCT06247410': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'PD_DRUG_FORMULATION_DEVELOPMENT',
                 'rationale': 'Generic rotigotine versus reference drug patch adhesion is compared '
                              'in patients with Parkinson disease. Included under the '
                              'formulation-development scope; flag for sensitivity excluding '
                              'generic/formulation studies.',
                 'protocol_sha256': 'c8ae0e0a2059dbd02d3218deaf383a7c165063ca3c03250a6819597defa3da45'},
 'NCT04651153': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_AND_PD_DRUG_DEVELOPMENT',
                 'rationale': 'Single-dose UCB7853 safety in healthy participants and '
                              'multiple-dose safety in Parkinson disease participants support '
                              'therapeutic development.',
                 'protocol_sha256': '1388e3345dfd4f56ede14353a72f155c9c926664e06169802ee5ed867199d40c'},
 'NCT02565628': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'PD_PATIENT_DRUG_DEVELOPMENT',
                 'rationale': 'PF-06669571 multiple-dose safety, tolerability, pharmacokinetics '
                              'and exploratory motor-symptom efficacy are evaluated in Parkinson '
                              'disease patients.',
                 'protocol_sha256': '18a91db2977f74d83117477748d472928adc9c3f564a155db1a937483bcde953'},
 'NCT03815071': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'PD_PATIENT_CELL_TREATMENT_DEVELOPMENT',
                 'rationale': 'Despite the HEALTH_SERVICES_RESEARCH label, the narrative describes '
                              'administration of iPS-derived neural stem cells to evaluate safety '
                              'and efficacy in Parkinson disease. Inclusion reflects the treatment '
                              'described, not acceptance of the purpose label.',
                 'protocol_sha256': '8fec5d06168b416d0abb1cc9a42185800d0ed245ad76daab0aef08f0be5c5361'},
 'NCT04265027': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_BIOEQUIVALENCE',
                 'rationale': 'Opicapone bioavailability, bioequivalence and tolerability across '
                              'API sources are assessed in healthy volunteers; Parkinson disease '
                              'is the registered condition. Included under the stated development '
                              'scope; flag bioequivalence sensitivity.',
                 'protocol_sha256': '8a08df62f40b19d7c36269d3fbd4f02fd1c3627488b6694aa4b193bcfbfecad2'},
 'NCT04384666': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_DRUG_FORMULATION_PK',
                 'rationale': 'LY03003 rotigotine injection and the reference rotigotine patch are '
                              'compared for pharmacokinetics in healthy volunteers; Parkinson '
                              'disease is the registered condition.',
                 'protocol_sha256': '9c6587f8cf46c3204415d3dcde764e59336ddec9c6c84d79ad185da84b7cd029'},
 'NCT02486432': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_DRUG_TOLERABILITY',
                 'rationale': 'Sinemet levodopa/carbidopa divided-dose tolerability is assessed in '
                              'healthy volunteers; Parkinson disease is the registered condition. '
                              'A missing purpose label does not negate the drug-development '
                              'description.',
                 'protocol_sha256': 'ab625e4f6e969944db117dced7e917e17bae3f1d6462f02387f71c8468c61929'},
 'NCT06450184': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_BIOEQUIVALENCE',
                 'rationale': 'Pimavanserin test and reference capsules are compared for '
                              'bioequivalence in healthy volunteers; Parkinson disease psychosis '
                              'is the registered condition. Flag bioequivalence sensitivity.',
                 'protocol_sha256': '270ef3cc6171822d1a25077665028ee7ec756644186c6ee768a415b8d946cea2'},
 'NCT02373072': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'PD_PATIENT_DRUG_DEVELOPMENT',
                 'rationale': 'PF-06649751 dose escalation assesses safety, tolerability and '
                              'pharmacokinetics in Parkinson disease; motor assessment is a '
                              'secondary endpoint.',
                 'protocol_sha256': '072eff947d7c3df3bcb5251e581888087455c451ce32eeba6252b84daa9cea8d'},
 'NCT04867642': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_AND_PD_DRUG_DEVELOPMENT',
                 'rationale': 'UCB0022 safety, tolerability, pharmacokinetics and food effects are '
                              'evaluated; title and conditions explicitly include Parkinson '
                              'disease participants.',
                 'protocol_sha256': '7272fef983a256c52300cc324423d89191b5bfed08cbbf3be0374bbe4bcaa260'},
 'NCT04693039': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'PD_PATIENT_DRUG_DEVELOPMENT',
                 'rationale': 'Phenlarmide safety, tolerability, pharmacokinetics and exploratory '
                              'efficacy are assessed in early/middle-stage Parkinson disease '
                              'patients.',
                 'protocol_sha256': '3ec1e648f7176ddd56d039f484f7f7dcd8e034f38ba0bb0aa6ce2d4a047349e5'},
 'NCT04350177': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_AND_PD_DRUG_DEVELOPMENT',
                 'rationale': 'IkT-148009 single/multiple-dose safety and tolerability are '
                              'assessed in healthy elderly participants and a specified Parkinson '
                              'disease patient cohort.',
                 'protocol_sha256': '86d6fc483e8acd9e2c903fa5358e19d510fc7fd5858239242cd9a57fa693f1dc'},
 'NCT04164121': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_DRUG_DEVELOPMENT',
                 'rationale': 'Phenlarmide safety, tolerability and pharmacokinetics in healthy '
                              'volunteers are intended to inform later clinical dosing; Parkinson '
                              'disease is the registered condition.',
                 'protocol_sha256': 'e9f08435259f78797940789daff7da12d5596814d08fd56e72fb2ef90b95b177'},
 'NCT02639221': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_DRUG_DEVELOPMENT',
                 'rationale': 'PXT002331 first-in-human single/multiple-dose safety, tolerability '
                              'and pharmacokinetics in healthy volunteers are linked to Parkinson '
                              'disease through the registered condition; missing purpose remains '
                              'documented.',
                 'protocol_sha256': '0f135bd427a4463ac1c1485de18fafae2d452eab499871bdd75eada658d8b512'},
 'NCT03068481': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_AND_PD_DRUG_DEVELOPMENT',
                 'rationale': 'KDT-3594 safety and pharmacokinetics are assessed in healthy men '
                              'and Parkinson disease patients, with exploratory patient efficacy.',
                 'protocol_sha256': 'f3f398b28b54af603a583927ac162e7d29be51b2dbcb619a429141a6f7fb0769'},
 'NCT04162275': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_DRUG_DEVELOPMENT',
                 'rationale': 'Finamine single-dose safety, tolerability and pharmacokinetics in '
                              'healthy adults inform subsequent dosing; Parkinson disease is the '
                              'registered condition. Product name is retained as recorded and not '
                              'silently equated with another product.',
                 'protocol_sha256': '2d8b97e452baf791ec60e1471e3935ba98cee537f3fd39bba6d11b5377eb9ff6'},
 'NCT02764892': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_THERAPEUTIC_DOSE_SELECTION',
                 'rationale': 'V81444 is administered to select a dose for future Parkinson '
                              'treatment trials and assess safety. PET receptor occupancy measures '
                              'the therapeutic drug effect; the objective is not development of '
                              'the imaging tracer.',
                 'protocol_sha256': '2c3473c2da98f8beda9fc8aef805aba27aef7019a1cd51d2504bfd456cd2245c'},
 'NCT05635461': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_VOLUNTEER_FORMULATION_FOOD_EFFECT',
                 'rationale': 'CVN424 suspension/tablet relative bioavailability and food effects '
                              'are assessed in healthy volunteers; Parkinson disease is the '
                              'registered condition.',
                 'protocol_sha256': '1b275a62f650ece1ea67640ac8adf0ac03301b782d0bc67204a55e84774e2b19'},
 'NCT04875962': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'HEALTHY_AND_PD_DRUG_DEVELOPMENT',
                 'rationale': 'UCB0599 safety, tolerability and single/multiple-dose '
                              'pharmacokinetics are assessed in healthy participants and Parkinson '
                              'disease participants.',
                 'protocol_sha256': '49341ae0e2403c21e03e92933ff758284de2c503bea39118e4e6f9df820f3a26'},
 'NCT05274568': {'decision': 'EXCLUDE',
                 'reason_code': 'IMAGING_NOT_TREATMENT',
                 'scope_tag': 'IMAGING_AGENT_DEVELOPMENT',
                 'rationale': 'The investigational product is the alpha-synuclein PET '
                              'radiopharmaceutical [18F]UCB-2897. Objectives concern imaging '
                              'signal, tracer microdose safety, dosimetry and imaging protocol; no '
                              'Parkinson treatment product is being evaluated.',
                 'protocol_sha256': '9a48caa40bf3b7a27955b1cd887a208d95d57f4151afd1549557f09c039bc121'},
 'NCT03887884': {'decision': 'INCLUDE',
                 'reason_code': 'PD_DEVELOPMENT_NARRATIVE_REVIEW',
                 'scope_tag': 'PD_PATIENT_DRUG_FORMULATION_PK',
                 'rationale': 'CVT-301 inhaled levodopa and oral Sinemet are administered for a '
                              'pharmacokinetic crossover comparison under fed conditions in '
                              'Parkinson disease patients.',
                 'protocol_sha256': 'fedac4e677c4119daa54edbfe156a4ac68adf03ff4df495323e5c10eac30c209'}}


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
    if group_ids != set(ADJUDICATIONS):
        raise RuntimeError("This script expects the specific 25 development-purpose IDs reviewed for this snapshot.")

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
            "decision_method": "LLM_ASSISTED_STUDY_SPECIFIC_DEVELOPMENT_REVIEW",
            "recorded_at_utc": recorded_at.isoformat(),
            "source_excerpt": evidence[:12000],
            "source_excerpt_truncated": str(len(evidence) > 12000),
            "clinical_scope_tag": adjudication["scope_tag"],
            "source_protocol_sha256": adjudication["protocol_sha256"],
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
        backup_file = backup_folder / f"clinical_decisions_before_rule13_{stamp}.csv"
        before_hash = fingerprint(decisions_file)
        input_hashes = {"raw_snapshot": fingerprint(raw_file), "review_pack": fingerprint(pack_file), "sponsor_decisions": fingerprint(sponsor_file)}
        shutil.copy2(decisions_file, backup_file)
        temporary_file = decisions_file.with_name(f"clinical_decisions_rule13_{stamp}.tmp")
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
            "batch": "DEVELOPMENT_PURPOSE_STUDY_SPECIFIC_REVIEW_V1",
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
        (review / f"development_purpose13_log_{stamp}.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Backup saved to:", backup_file)

    print("DEVELOPMENT-PURPOSE REVIEW APPLIED")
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
