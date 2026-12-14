"""Record 8 study-specific indication-link adjudications for the school snapshot.

Run from the project terminal: python 15_review_indication_links.py
Only PENDING entries are changed. Existing INCLUDE/EXCLUDE entries are preserved.
The embedded decisions are LLM-assisted interpretations of the saved registry text,
not an independent human clinical review. See each rationale and evidence excerpt.
"""

import argparse
import csv
import hashlib
import json
import re
import shutil
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

SNAPSHOT_NAME = "parkinsons_research_20261121T200122_094848Z"
REVIEW_GROUP = "INDICATION_LINK_REVIEW"
ALLOWED_PHASES = {"EARLY_PHASE1", "PHASE1", "PHASE2", "PHASE3"}

# These are explicit study-specific interpretations. A Parkinson keyword alone
# and a generic dementia label alone are not automatic inclusion criteria.
SOURCE_PROTOCOL_DEPENDENCIES = {'NCT03829657': '853b6be0186071cb9f0744e7a5dc295263a9ef05f31e1d32372b4db7c5067c95'}
ADJUDICATIONS = {'NCT04208152': {'reason_code': 'PD_DEVELOPMENT_LINK_PRIMARY_SOURCE',
                 'scope_tag': 'HEALTHY_VOLUNTEER_PD_LINK_CORROBORATED',
                 'population': 'HEALTHY_VOLUNTEERS',
                 'pd_link_basis': 'REGISTRY_KEYWORD_PLUS_PRIMARY_SOURCE',
                 'sensitivity_flags': 'HEALTHY_VOLUNTEER_STUDY|EXTERNALLY_CORROBORATED_PD_LINK|MULTIPLE_DEVELOPMENT_INDICATIONS',
                 'rationale': 'Anle138b safety, tolerability and pharmacokinetics are studied in '
                              'healthy volunteers. Parkinson disease appears in registry keywords, '
                              'not the condition label. The original clinical study publication '
                              'explicitly identifies NCT04208152 and places the trial in '
                              'Parkinson/synucleinopathy treatment development. Included under the '
                              'existing healthy-volunteer development scope; no Parkinson patient '
                              'cohort is asserted.',
                 'supporting_sources': [{'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC9065877/',
                                         'source_type': 'ORIGINAL_CLINICAL_RESEARCH_PUBLICATION',
                                         'accessed_on': '2026-11-22',
                                         'identifier': 'PMID:35500536; '
                                                       'DOI:10.1016/j.ebiom.2022.104021',
                                         'evidence_summary_paraphrase': 'The original anle138b '
                                                                        'phase 1a publication '
                                                                        'names NCT04208152, '
                                                                        'describes '
                                                                        'healthy-volunteer dosing '
                                                                        'and evaluates exposure in '
                                                                        'relation to Parkinson '
                                                                        'preclinical models as a '
                                                                        'step toward patient '
                                                                        'trials.'}],
                 'decision': 'INCLUDE',
                 'protocol_sha256': 'fd859e89b4f511c0459133e2eef1a7a8250c084f49f96ae61c6d072f969924b2'},
 'NCT03954600': {'reason_code': 'PD_DEVELOPMENT_LINK_PRIMARY_SOURCE',
                 'scope_tag': 'HEALTHY_VOLUNTEER_PD_LINK_CORROBORATED',
                 'population': 'HEALTHY_VOLUNTEERS',
                 'pd_link_basis': 'REGISTRY_KEYWORD_PLUS_PRIMARY_SOURCE',
                 'sensitivity_flags': 'HEALTHY_VOLUNTEER_STUDY|EXTERNALLY_CORROBORATED_PD_LINK|MULTIPLE_DEVELOPMENT_INDICATIONS|SPONSOR_SOURCE_SUPPORT',
                 'rationale': 'NPT520-34 is evaluated for single/multiple-dose safety, '
                              'tolerability and pharmacokinetics in healthy volunteers. Registry '
                              'keywords name Parkinson disease and ALS. A company-authored '
                              'announcement explicitly connects the NPT520-34 healthy-volunteer '
                              'phase 1 study to Parkinson and ALS treatment development. The '
                              'announcement does not name the NCT ID; its connection is inferred '
                              'from the matching sponsor, molecule and phase/design. This '
                              'supporting evidence establishes development relevance, not efficacy '
                              'or a Parkinson patient cohort.',
                 'supporting_sources': [{'url': 'https://www.biospace.com/neuropore-completes-phase-1-clinical-trial-in-healthy-volunteers-with-npt520-34-a-therapeutic-candidate-aimed-at-treating-parkinson-s-disease-and-amyotrophic-lateral-sclerosis',
                                         'source_type': 'SPONSOR_PRESS_RELEASE_REPUBLISHED',
                                         'accessed_on': '2026-11-22',
                                         'identifier': 'Neuropore Therapies release; Business Wire '
                                                       '20200113005024',
                                         'evidence_summary_paraphrase': 'Neuropore announcement '
                                                                        'dated 2020-01-13 '
                                                                        'describes its completed '
                                                                        'single/multiple-dose '
                                                                        'healthy-volunteer phase 1 '
                                                                        'NPT520-34 study as '
                                                                        'development for Parkinson '
                                                                        'disease and ALS. '
                                                                        'Republished company '
                                                                        'statement, not '
                                                                        'independent clinical '
                                                                        'results verification. '
                                                                        'Match to registry '
                                                                        'inferred from sponsor, '
                                                                        'molecule and design.'}],
                 'decision': 'INCLUDE',
                 'protocol_sha256': '32c7e727c687b73ec5cd9f3b3efff831a9041c53dd32bf555e1785650aaecffd'},
 'NCT02640729': {'reason_code': 'PD_COHORT_IN_INCLUSION_CRITERIA',
                 'scope_tag': 'MIXED_DISEASE_PD_DEMENTIA_TREATMENT',
                 'population': 'MIXED_DISEASE_PD_ELIGIBLE',
                 'pd_link_basis': 'INCLUSION_CRITERIA',
                 'sensitivity_flags': 'MIXED_DISEASE_PD_ELIGIBLE|PD_SYMPTOM_COMPLICATION_TREATMENT',
                 'rationale': 'Nelotanserin is administered for visual hallucinations in Lewy body '
                              'dementia. The inclusion criteria explicitly allow Parkinson disease '
                              'dementia as well as LBD. Included for an eligible Parkinson-related '
                              'dementia cohort, not on an assumption that all Lewy body dementia '
                              'is Parkinson disease. Eligibility does not prove the number of '
                              'Parkinson participants actually enrolled.',
                 'supporting_sources': [],
                 'decision': 'INCLUDE',
                 'protocol_sha256': '922c10c7478b0c721178f911d3b553d62a8f063419f9fed3661fec07aac3226f'},
 'NCT05532358': {'reason_code': 'PD_DEVELOPMENT_LINK_PRIMARY_SOURCE',
                 'scope_tag': 'HEALTHY_VOLUNTEER_PD_LINK_CORROBORATED',
                 'population': 'HEALTHY_VOLUNTEERS',
                 'pd_link_basis': 'REGISTRY_KEYWORD_PLUS_PRIMARY_SOURCE',
                 'sensitivity_flags': 'HEALTHY_VOLUNTEER_STUDY|EXTERNALLY_CORROBORATED_PD_LINK|MULTIPLE_DEVELOPMENT_INDICATIONS|DRUG_INTERACTION_STUDY',
                 'rationale': 'TEV-56286 (anle138b) drug interactions are studied in healthy '
                              'volunteers. The registry has a Parkinson keyword and the Health '
                              'Research Authority research summary explicitly identifies '
                              'NCT05532358 and Parkinson/MSA treatment development. Included as '
                              'treatment-development support, without claiming a Parkinson patient '
                              'cohort or Parkinson-exclusive development.',
                 'supporting_sources': [{'url': 'https://www.hra.nhs.uk/planning-and-improving-research/application-summaries/research-summaries/drug-drug-interaction-study-of-tev-56286-qsc206250/',
                                         'source_type': 'REGULATORY_RESEARCH_SUMMARY',
                                         'accessed_on': '2026-11-22',
                                         'identifier': 'IRAS:1005958; REC:22/FT/0098; NCT05532358',
                                         'evidence_summary_paraphrase': 'The UK Health Research '
                                                                        'Authority page identifies '
                                                                        'NCT05532358, MODAG as '
                                                                        'sponsor and '
                                                                        'healthy-volunteer '
                                                                        'TEV-56286 interaction '
                                                                        'testing for potential '
                                                                        'Parkinson disease and MSA '
                                                                        'treatment.'}],
                 'decision': 'INCLUDE',
                 'protocol_sha256': 'a387da3dd0835051bc87fbc05776c27897424a7ec95c79791c3e500c5cc5e622'},
 'NCT03750552': {'reason_code': 'PD_COHORT_IN_INCLUSION_CRITERIA',
                 'scope_tag': 'MIXED_DISEASE_PD_NOH_TREATMENT',
                 'population': 'MIXED_DISEASE_PD_ELIGIBLE',
                 'pd_link_basis': 'INCLUSION_CRITERIA',
                 'sensitivity_flags': 'MIXED_DISEASE_PD_ELIGIBLE|PD_SYMPTOM_COMPLICATION_TREATMENT',
                 'rationale': 'Ampreloxetine is administered for symptomatic neurogenic '
                              'orthostatic hypotension in primary autonomic failure. The inclusion '
                              'criteria explicitly define Parkinson disease participants using '
                              'UKPDS diagnostic criteria, alongside MSA and pure autonomic failure '
                              'groups. Included for the eligible Parkinson cohort; MSA and pure '
                              'autonomic failure are not equated with Parkinson disease.',
                 'supporting_sources': [],
                 'decision': 'INCLUDE',
                 'protocol_sha256': '69e6d65480f4a4164d833a14cc57cf99cf56e416c7867222c0853667f07a7cb8'},
 'NCT03325556': {'reason_code': 'PD_COHORT_IN_INCLUSION_CRITERIA',
                 'scope_tag': 'MIXED_DISEASE_PD_DEMENTIA_PSYCHOSIS_TREATMENT',
                 'population': 'MIXED_DISEASE_PD_ELIGIBLE',
                 'pd_link_basis': 'INCLUSION_CRITERIA',
                 'sensitivity_flags': 'MIXED_DISEASE_PD_ELIGIBLE|PD_SYMPTOM_COMPLICATION_TREATMENT',
                 'rationale': 'Pimavanserin relapse prevention is studied in dementia-related '
                              'psychosis. The inclusion criteria explicitly admit dementia '
                              'associated with Parkinson disease among several dementia diagnoses. '
                              'Included under the documented mixed-disease rule; a generic '
                              'dementia-related psychosis label alone would not establish '
                              'Parkinson eligibility.',
                 'supporting_sources': [],
                 'decision': 'INCLUDE',
                 'protocol_sha256': '5ae25e1f90e7bb6d06cb26ebdda062c286041675a831e9ec7c8687e3b536fc04'},
 'NCT02606682': {'reason_code': 'PD_DEVELOPMENT_LINK_PRIMARY_SOURCE',
                 'scope_tag': 'HEALTHY_VOLUNTEER_PD_LINK_CORROBORATED',
                 'population': 'HEALTHY_VOLUNTEERS',
                 'pd_link_basis': 'REGISTRY_KEYWORD_PLUS_PRIMARY_SOURCE',
                 'sensitivity_flags': 'HEALTHY_VOLUNTEER_STUDY|EXTERNALLY_CORROBORATED_PD_LINK|SPONSOR_SOURCE_SUPPORT',
                 'rationale': 'NPT200-11 single-dose safety, tolerability and pharmacokinetics are '
                              'studied in healthy volunteers; Parkinson disease is a registry '
                              'keyword. A company-authored phase 1 completion announcement links '
                              'this development to a prospective Parkinson disease treatment, '
                              'supported by original molecule research. The announcement does not '
                              'name the NCT ID; its connection is inferred from matching sponsor, '
                              'molecule, design and 55-participant count. No Parkinson patient '
                              'cohort or demonstrated human efficacy is asserted.',
                 'supporting_sources': [{'url': 'https://www.biospace.com/neuropore-therapies-announces-successful-completion-of-phase-i-with-its-lead-compound-npt200-11',
                                         'source_type': 'SPONSOR_PRESS_RELEASE_REPUBLISHED',
                                         'accessed_on': '2026-11-22',
                                         'identifier': 'Neuropore Therapies release; Business Wire '
                                                       '20160322005337',
                                         'evidence_summary_paraphrase': 'Neuropore announcement '
                                                                        'dated 2016-03-22 '
                                                                        'describes the NPT200-11 '
                                                                        'single-ascending-dose '
                                                                        'phase 1 trial in 55 '
                                                                        'healthy volunteers and '
                                                                        'its intended Parkinson '
                                                                        'development. Match to '
                                                                        'registry inferred from '
                                                                        'sponsor, molecule, design '
                                                                        'and enrollment. Sponsor '
                                                                        'statement, not '
                                                                        'independent results '
                                                                        'verification.'},
                                        {'url': 'https://www.nature.com/articles/s41598-018-34490-9',
                                         'source_type': 'ORIGINAL_PRECLINICAL_RESEARCH_PUBLICATION',
                                         'accessed_on': '2026-11-22',
                                         'identifier': 'DOI:10.1038/s41598-018-34490-9',
                                         'evidence_summary_paraphrase': 'Original research '
                                                                        'describes NPT200-11 as a '
                                                                        'molecule developed to '
                                                                        'address Parkinson-related '
                                                                        'pathology. This is '
                                                                        'preclinical development '
                                                                        'context and does not show '
                                                                        'therapeutic benefit in '
                                                                        'human patients.'}],
                 'decision': 'INCLUDE',
                 'protocol_sha256': '1e871fe50b5810f23c4733a61c667bf34850dfe5fe94db9f5f4e810a4a9dffa0'},
 'NCT04095793': {'reason_code': 'PD_COHORT_LINKED_EXTENSION',
                 'scope_tag': 'MIXED_DISEASE_PD_ACTIVE_TREATMENT_EXTENSION',
                 'population': 'MIXED_DISEASE_PD_ELIGIBLE',
                 'pd_link_basis': 'PARENT_INCLUSION_CRITERIA_AND_EXTENSION_DESCRIPTION',
                 'sensitivity_flags': 'MIXED_DISEASE_PD_ELIGIBLE|LINKED_ACTIVE_TREATMENT_EXTENSION|PD_SYMPTOM_COMPLICATION_TREATMENT',
                 'linked_nct_id': 'NCT03829657',
                 'rationale': 'This registration administers ampreloxetine in an open-label '
                              'treatment extension for symptomatic neurogenic orthostatic '
                              'hypotension in MSA, PD or pure autonomic failure. Eligibility '
                              'requires completion of Study 0170 and continued satisfaction of its '
                              'inclusion criteria. The same snapshot identifies NCT03829657 as '
                              'Study 0170, whose inclusion criteria explicitly permit Parkinson '
                              'disease. Count this distinct treatment registration under the '
                              'existing extension rule and retain the parent link for sensitivity '
                              'analysis.',
                 'supporting_sources': [],
                 'decision': 'INCLUDE',
                 'protocol_sha256': '2445e0e67b8a39918b97d1d12c5fb69b750cab2abb89ea4b6227cabee9036668'}}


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


def inclusion_criteria(protocol):
    criteria = protocol.get("eligibilityModule", {}).get("eligibilityCriteria", "")
    return re.split(r"(?im)^\s*(?:Key\s+)?Exclusion\s+Criteria\b", criteria, maxsplit=1)[0]


def source_evidence(protocol, adjudication, protocols):
    identification = protocol["identificationModule"]
    conditions = protocol.get("conditionsModule", {})
    description = protocol.get("descriptionModule", {})
    sections = [
        "Brief title: " + identification.get("briefTitle", ""),
        "Registered conditions: " + " | ".join(conditions.get("conditions", [])),
        "Registered keywords: " + " | ".join(conditions.get("keywords", [])),
        "Inclusion section (before exclusion heading): " + inclusion_criteria(protocol),
        "Brief summary: " + description.get("briefSummary", ""),
        "Detailed description: " + description.get("detailedDescription", ""),
    ]
    parent_id = adjudication.get("linked_nct_id", "")
    if parent_id:
        parent = protocols[parent_id]
        sections.append("Linked parent " + parent_id + "; registered protocol ID: " + parent["identificationModule"]["orgStudyIdInfo"]["id"] + "\nParent inclusion section: " + inclusion_criteria(parent))
    if adjudication["supporting_sources"]:
        sections.append("Supplementary primary-source metadata and PARAPHRASES (not original registry text): " + json.dumps(adjudication["supporting_sources"], ensure_ascii=False))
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
        raise RuntimeError("This script expects the specific eight indication-link IDs reviewed for this snapshot.")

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

    # The extension depends on a second frozen registry protocol as evidence.
    for trial_id, expected in SOURCE_PROTOCOL_DEPENDENCIES.items():
        if trial_id not in protocols or protocol_fingerprint(protocols[trial_id]) != expected:
            raise RuntimeError(f"Linked source {trial_id} differs from the reviewed snapshot.")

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
        if not any(item.get("type") in {"DRUG", "BIOLOGICAL"} and item.get("name", "").strip() and not item.get("name", "").strip().casefold().startswith("placebo") for item in products):
            raise RuntimeError(f"{trial_id} does not list a named active drug/biological.")
        if adjudication["population"] == "HEALTHY_VOLUNTEERS":
            if protocol.get("eligibilityModule", {}).get("healthyVolunteers") is not True:
                raise RuntimeError(f"{trial_id} healthy-volunteer scope differs from the reviewed interpretation.")
            keywords = protocol.get("conditionsModule", {}).get("keywords", [])
            if not any("parkinson" in word.casefold() for word in keywords) or not adjudication["supporting_sources"]:
                raise RuntimeError(f"{trial_id} needs both its registry keyword and supplementary primary-source evidence.")
        else:
            parent_id = adjudication.get("linked_nct_id", "")
            evidence_protocol = protocols[parent_id] if parent_id else protocol
            if "parkinson" not in inclusion_criteria(evidence_protocol).casefold():
                raise RuntimeError(f"{trial_id} needs an explicit positive Parkinson inclusion criterion.")


    changed_ids = []
    skipped_ids = []
    counts = Counter()
    recorded_at = datetime.now(timezone.utc)
    for trial_id, adjudication in ADJUDICATIONS.items():
        row = decisions[trial_id]
        if row["clinical_decision"] != "PENDING":
            skipped_ids.append(trial_id)
            continue
        evidence = source_evidence(protocols[trial_id], adjudication, protocols)
        updates = {
            "clinical_decision": adjudication["decision"],
            "reason_code": adjudication["reason_code"],
            "decision_notes": adjudication["rationale"] + " Scope: clinical_eligibility_rules_v1; interpretation of the downloaded registry record.",
            "decision_method": "LLM_ASSISTED_STUDY_SPECIFIC_INDICATION_REVIEW",
            "recorded_at_utc": recorded_at.isoformat(),
            "source_excerpt": evidence[:12000],
            "source_excerpt_truncated": str(len(evidence) > 12000),
            "clinical_scope_tag": adjudication["scope_tag"],
            "source_protocol_sha256": adjudication["protocol_sha256"],
            "study_population_scope": adjudication["population"],
            "pd_link_basis": adjudication["pd_link_basis"],
            "pd_cohort_eligible": "NO_HEALTHY_VOLUNTEERS" if adjudication["population"] == "HEALTHY_VOLUNTEERS" else "YES_WITHIN_MIXED_DISEASE_STUDY",
            "sensitivity_flags": adjudication["sensitivity_flags"],
            "linked_nct_id": adjudication.get("linked_nct_id", ""),
            "supporting_sources_json": json.dumps(adjudication["supporting_sources"], ensure_ascii=False),
            "supporting_source_url": adjudication["supporting_sources"][0]["url"] if adjudication["supporting_sources"] else "",
            "supporting_source_accessed_on": "2026-11-22" if adjudication["supporting_sources"] else "",
            "linked_source_protocol_sha256": SOURCE_PROTOCOL_DEPENDENCIES.get(adjudication.get("linked_nct_id", ""), ""),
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
        backup_file = backup_folder / f"clinical_decisions_before_rule15_{stamp}.csv"
        before_hash = fingerprint(decisions_file)
        input_hashes = {"raw_snapshot": fingerprint(raw_file), "review_pack": fingerprint(pack_file), "sponsor_decisions": fingerprint(sponsor_file)}
        shutil.copy2(decisions_file, backup_file)
        temporary_file = decisions_file.with_name(f"clinical_decisions_rule15_{stamp}.tmp")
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
            "batch": "INDICATION_LINK_STUDY_SPECIFIC_REVIEW_V1",
            "snapshot": SNAPSHOT_NAME,
            "recorded_at_utc": recorded_at.isoformat(),
            "changed_ids": changed_ids,
            "preserved_non_pending_ids": skipped_ids,
            "decisions_before_sha256": before_hash,
            "decisions_after_sha256": fingerprint(decisions_file),
            "input_sha256": input_hashes,
            "backup_file": str(backup_file),
            "adjudications": ADJUDICATIONS,
            "linked_source_protocol_sha256": SOURCE_PROTOCOL_DEPENDENCIES,
        }
        (review / f"indication_links15_log_{stamp}.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        print("Backup saved to:", backup_file)

    print("INDICATION-LINK REVIEW APPLIED")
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
