"""Create a documented, provisional sponsor identity map for the school snapshot.

Run: python 21_build_sponsor_identity_map.py
No extra packages are required. Clinical/commercial decisions are not changed.
The embedded interpretations are LLM-assisted and limited to the saved extract.
Default exact-name rows are provisional, not individually verified legal entities.
"""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SNAPSHOT = "parkinsons_research_20261121T200122_094848Z"
METHOD = "LLM_ASSISTED_SPONSOR_IDENTITY_21_V1"
ACCESSED_ON = "2026-11-22"

# COMBINE applies only to the exact registered labels and trial sets checked below.
# KEEP_SEPARATE is an analysis choice at registered-entity level, not group level.
# UNRESOLVED and NO_ALIAS_EVIDENCE also retain separate IDs, with explicit notes.
CASES = [
    {
        "case_id": "ID21_CONTERA", "action": "COMBINE",
        "names": ["Contera Pharma", "Contera Pharma A/S"],
        "canonical_name": "Contera Pharma A/S",
        "basis": "STUDY_SPECIFIC_CROSS_REGISTER_IDENTITY_INFERENCE",
        "notes": "The frozen NCT03956979 record gives EudraCT 2017-003415-19 and protocol "
                 "JM-010CS03. That exact EU record names Contera Pharma A/S. The company "
                 "contact page also uses Contera Pharma and Contera Pharma A/S together. "
                 "Combine these registered labels for this extract. Do not merge with "
                 "Bukwang, which is separately named as collaborator/parent.",
        "sources": [
            {"url": "https://www.clinicaltrialsregister.eu/ctr-search/trial/2017-003415-19/results",
             "mode": "FULL_PRIMARY_REGISTRY_PAGE", "date": "2024-11-16"},
            {"url": "https://conterapharma.com/contact/", "mode": "FULL_FIRST_PARTY_PAGE", "date": ""},
        ],
    },
    {
        "case_id": "ID21_UCB", "action": "COMBINE",
        "names": ["UCB Biopharma S.P.R.L.", "UCB Biopharma SRL"],
        "canonical_name": "UCB Biopharma SRL",
        "basis": "DOCUMENTED_NAME_AND_LEGAL_FORM_CHANGE",
        "notes": "UCB's dated supplier notice states that UCB Biopharma SPRL became "
                 "UCB Biopharma SRL on 1 October 2019 following Belgian company-code "
                 "changes, retaining the same entity and company number BE 0477.965.359. "
                 "The dotted registry spelling is treated as the same SPRL name. "
                 "Do not merge other UCB companies by brand alone.",
        "sources": [{"url": "https://www.ucb.com/_up/ucb_com_our_company/documents/ENG_20191204_UCB_Biopharma_SRL_Communication.pdf",
                     "mode": "PRIMARY_PDF_PAGE_1_VISUALLY_INSPECTED", "date": "2019-12-04"}],
    },
    {
        "case_id": "ID21_AXOVANT_SIO", "action": "COMBINE",
        "names": ["Axovant Sciences Ltd.", "Sio Gene Therapies"],
        "canonical_name": "Sio Gene Therapies Inc. (Axovant corporate continuity)",
        "basis": "DOCUMENTED_ISSUER_RENAME_AND_REDOMESTICATION",
        "notes": "The issuer's SEC filing describes Axovant Sciences Ltd., then Axovant "
                 "Gene Therapies Ltd., followed by its November 2020 domestication from "
                 "Bermuda to Delaware and Sio Gene Therapies Inc. name. Combine as "
                 "documented corporate continuity; flag the redomestication for identity "
                 "sensitivity. This is not a claim that the legal name was Sio in 2015. "
                 "This additional case was not found by text similarity.",
        "sources": [{"url": "https://www.sec.gov/Archives/edgar/data/1636050/000163605020000091/siox-20200930.htm",
                     "mode": "PRIMARY_ISSUER_SEC_FILING", "date": "2020-11-13"}],
    },
    {
        "case_id": "ID21_CEREVANCE", "action": "COMBINE",
        "names": ["Cerevance", "Cerevance Beta, Inc."],
        "canonical_name": "Cerevance Beta, Inc.",
        "basis": "STUDY_SPECIFIC_CROSS_REGISTER_IDENTITY_INFERENCE",
        "notes": "The HRA summary explicitly names NCT06553027 and Cerevance Beta, Inc. "
                 "as sponsor. This supports mapping the frozen generic Cerevance lead "
                 "for this particular NCT to Cerevance Beta, Inc. It is not proof that "
                 "every company using the Cerevance brand is the same legal entity. "
                 "The HRA opinion is from 2025; it supports snapshot identity, not "
                 "information available by the end of 2019.",
        "sources": [{"url": "https://www.hra.nhs.uk/planning-and-improving-research/application-summaries/research-summaries/phase-3-study-of-cvn424/",
                     "mode": "FULL_PRIMARY_HRA_PAGE_EXACT_NCT_MATCH", "date": "2025-11-18"}],
    },
    {
        "case_id": "ID21_WD", "action": "KEEP_SEPARATE",
        "names": ["Hong Kong WD Pharmaceutical Co., Limited", "Shanghai WD Pharmaceutical Co., Ltd."],
        "basis": "DOCUMENTED_PARENT_AND_SUBSIDIARY",
        "notes": "The company's history identifies the Hong Kong company incorporated "
                 "in 2015 and the Shanghai company registered in 2016 as its wholly "
                 "owned subsidiary. Retain distinct registered-entity IDs. A future "
                 "corporate-group analysis would be a separate mapping specification.",
        "sources": [{"url": "https://en.wdpharma.com/list-history.html",
                     "mode": "FULL_FIRST_PARTY_PAGE", "date": ""}],
    },
    {
        "case_id": "ID21_SUPERNUS", "action": "KEEP_SEPARATE",
        "names": ["MDD US Operations, LLC a subsidiary of Supernus Pharmaceuticals", "Supernus Pharmaceuticals, Inc."],
        "basis": "DOCUMENTED_PARENT_AND_SUBSIDIARY",
        "notes": "The issuer's subsidiaries exhibit lists MDD US Operations, LLC "
                 "separately from Supernus Pharmaceuticals, Inc. Retain separate entity "
                 "IDs. The parent description now embedded in the registry lead name "
                 "does not establish ownership in 2015 or make the entities identical.",
        "sources": [{"url": "https://www.sec.gov/Archives/edgar/data/1356576/000135657625000017/supn-ex21.htm",
                     "mode": "FULL_PRIMARY_ISSUER_SEC_EXHIBIT", "date": "2025-02-25"}],
    },
    {
        "case_id": "ID21_SUMITOMO", "action": "KEEP_SEPARATE",
        "names": ["Sumitomo Pharma America, Inc.", "Sumitomo Pharma Co., Ltd."],
        "basis": "DOCUMENTED_DISTINCT_GROUP_COMPANIES",
        "notes": "The Japanese parent's 2023 notice identifies the US company as a "
                 "subsidiary and describes Sunovion's change to Sumitomo Pharma America. "
                 "Retain distinct US-company and Japanese-parent IDs. Do not "
                 "retroactively assign every US-group registration to the parent.",
        "sources": [{"url": "https://www.sumitomo-pharma.com/news/20230620.html",
                     "mode": "FULL_FIRST_PARTY_DATED_NOTICE", "date": "2023-06-20"}],
    },
    {
        "case_id": "ID21_BIAL", "action": "UNRESOLVED_KEEP_SEPARATE",
        "names": ["Bial - Portela C S.A.", "Bial R&D Investments, S.A."],
        "basis": "SHARED_BRAND_INSUFFICIENT_FOR_ENTITY_MERGER",
        "notes": "Primary company contact material indexes both company names. This "
                 "establishes a reason to review the relationship, not one legal "
                 "identity. Full linked financial-report retrieval was unavailable. "
                 "Retain separate IDs in this provisional map; document a group-level "
                 "alternative if later required.",
        "sources": [{"url": "https://www.bial.com/en/contacts",
                     "mode": "INDEXED_PRIMARY_NAME_ENTRIES_PAGE_DYNAMIC_DETAILS_UNAVAILABLE", "date": ""}],
    },
    {
        "case_id": "ID21_YILING", "action": "UNRESOLVED_KEEP_SEPARATE",
        "names": ["Shijiazhuang Yiling Pharmaceutical Co. Ltd", "Yiling Pharmaceutical Inc."],
        "basis": "STUDY_PROGRAM_LINK_NOT_SUFFICIENT_LEGAL_IDENTITY",
        "notes": "Saved records link the names through the phenlarmide program and "
                 "a Shijiazhuang site, but a site or shared program does not identify "
                 "the lead legal entity. Indexed issuer reporting also lists a US "
                 "YiLing Pharmaceutical INC subsidiary, making the shortened label "
                 "ambiguous. Do not select that US company or the Chinese parent "
                 "without a study-specific legal match. Keep separate and assess "
                 "the alternative identity scenario later.",
        "sources": [{"url": "https://static.cninfo.com.cn/finalpage/2026-08-29/1225527198.PDF",
                     "mode": "INDEXED_PRIMARY_ISSUER_REPORT_EXCERPT_NOT_FULL_PDF", "date": "2026-08-29"}],
    },
    {
        "case_id": "ID21_BIOVIE_BIOTIE", "action": "NO_ALIAS_EVIDENCE_KEEP_SEPARATE",
        "names": ["BioVie Inc.", "Biotie Therapies Inc."],
        "basis": "TEXT_SIMILARITY_ONLY",
        "notes": "The algorithm suggested similar text. No positive identity evidence "
                 "was established in this review. Retain the different registered "
                 "names; this is not a comprehensive legal-relationship finding.", "sources": [],
    },
    {
        "case_id": "ID21_VITALGEN_VISTAGEN", "action": "NO_ALIAS_EVIDENCE_KEEP_SEPARATE",
        "names": ["Shanghai Vitalgen BioPharma Co., Ltd.", "VistaGen Therapeutics, Inc."],
        "basis": "TEXT_SIMILARITY_ONLY",
        "notes": "The algorithm suggested similar text. No positive identity evidence "
                 "was established in this review. Retain the different registered "
                 "names; spelling similarity alone cannot establish one sponsor.", "sources": [],
    },
]

MERGE_TRIAL_SCOPE = {
    "Contera Pharma": {"NCT03956979"},
    "Contera Pharma A/S": {"NCT05516875"},
    "UCB Biopharma S.P.R.L.": {"NCT04875962"},
    "UCB Biopharma SRL": {"NCT04651153", "NCT04658186", "NCT04867642", "NCT05543252", "NCT06055985"},
    "Axovant Sciences Ltd.": {"NCT02640729", "NCT02708186", "NCT02871427", "NCT02910102"},
    "Sio Gene Therapies": {"NCT03720418"},
    "Cerevance": {"NCT06553027"},
    "Cerevance Beta, Inc.": {"NCT04191577", "NCT05635461", "NCT06006247"},
}

HOPE_NAME = "Hope Biosciences Research Foundation"
HOPE_IDS = {"NCT04928287", "NCT04995081"}
HOPE_URLS = ["https://www.hopebio.org/about", "https://www.hopebio.org/",
             "https://cdn.clinicaltrials.gov/large-docs/87/NCT04928287/Prot_000.pdf"]


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, delimiter=";")
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError(f"Required columns missing from {path.name}.")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"Malformed rows in {path.name} need review.")
    return rows


def csv_content(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def sponsor_id(name, category):
    # These are internal identifiers, not official corporate registration numbers.
    value = json.dumps([name, category], ensure_ascii=False, separators=(",", ":"))
    return "SP_" + digest(value.encode("utf-8"))[:16]


def trial_ids(row):
    return {value.strip() for value in row["trial_ids"].split("|") if value.strip()}


def main(project_folder):
    root = project_folder.resolve()
    processed = root / "data" / "processed" / SNAPSHOT
    prepared = processed / "20_sponsor_preparation"
    review = root / "data" / "review" / SNAPSHOT
    preparation = json.loads((prepared / "preparation_manifest.json").read_text(encoding="utf-8"))
    if preparation.get("snapshot") != SNAPSHOT or preparation.get("method_version") != "SPONSOR_PREPARATION_20_V1":
        raise ValueError("Unexpected script-20 snapshot/method. Review the preparation inputs.")
    # Refuse stale inventory. Existing clinical/commercial decisions remain authoritative.
    for item in preparation["input_files"].values():
        if digest((root / item["path"]).read_bytes()) != item["sha256"]:
            raise ValueError("A source file changed after script 20. Rerun script 20 first.")
    inventory_file = prepared / "sponsor_name_inventory.csv"
    if digest(inventory_file.read_bytes()) != preparation["output_sha256"][inventory_file.name]:
        raise ValueError("The generated inventory changed. Rerun script 20; do not edit its reports.")
    inventory = read_csv(inventory_file, ["registered_lead_sponsor", "sponsor_class", "trial_ids",
                                         "included_baseline_trials", "pending_baseline_trials",
                                         "pending_followup_trials"])
    indexed = {}
    for row in inventory:
        key = (row["registered_lead_sponsor"], row["sponsor_class"])
        if not all(key) or key in indexed:
            raise ValueError("Blank/duplicate sponsor inventory keys need review.")
        indexed[key] = row
    for name, expected in MERGE_TRIAL_SCOPE.items():
        row = indexed.get((name, "INDUSTRY"))
        if row is None or trial_ids(row) != expected:
            raise ValueError(f"The reviewed trial scope for {name} changed. Do not extend its alias rule automatically.")
    if trial_ids(indexed[(HOPE_NAME, "INDUSTRY")]) != HOPE_IDS:
        raise ValueError("The Hope foundation trial scope changed and needs review.")

    decisions_file = review / "clinical_eligibility_decisions.csv"
    decision_rows = read_csv(decisions_file, ["nct_id", "clinical_decision"])
    totals = Counter(row["clinical_decision"] for row in decision_rows)
    cases_by_name = {}
    case_rows = []
    for case in CASES:
        for name in case["names"]:
            if (name, "INDUSTRY") not in indexed or name in cases_by_name:
                raise ValueError(f"Missing/overlapping reviewed identity name: {name}")
            cases_by_name[name] = case
        case_rows.append({
            "case_id": case["case_id"], "registered_name_a": case["names"][0],
            "registered_name_b": case["names"][1], "mapping_action": case["action"],
            "evidence_basis": case["basis"], "decision_notes": case["notes"],
            "sources_json": json.dumps(case["sources"], ensure_ascii=False),
            "evidence_accessed_on": ACCESSED_ON if case["sources"] else "",
            "review_method": METHOD,
        })

    mapped = []
    for (name, category), row in sorted(indexed.items()):
        case = cases_by_name.get(name) if category == "INDUSTRY" else None
        canonical = case["canonical_name"] if case and case["action"] == "COMBINE" else name
        rule = case["basis"] if case else "EXACT_REGISTERED_NAME_PROVISIONAL"
        note = case["notes"] if case else (
            "Retain the exact registry name/class as a provisional identity. "
            "This row is not an independent legal audit or proof that no aliases exist.")
        sources = case["sources"] if case else []
        mapped.append({
            "registered_lead_sponsor": name, "sponsor_class": category,
            "canonical_sponsor_id": sponsor_id(canonical, category),
            "canonical_sponsor_name": canonical, "mapping_rule": rule,
            "mapping_case_id": case["case_id"] if case else "",
            "mapping_action": case["action"] if case else "EXACT_NAME_PROVISIONAL",
            "mapping_notes": note,
            "evidence_sources_json": json.dumps(sources, ensure_ascii=False),
            "evidence_accessed_on": ACCESSED_ON if sources else "",
            "review_method": METHOD,
            "source_snapshot": SNAPSHOT, "source_trial_ids": row["trial_ids"],
            "commercial_review_required": "YES" if name == HOPE_NAME else "",
            "eligibility_pending_present": "YES" if (
                int(row["pending_baseline_trials"]) + int(row["pending_followup_trials"])) else "",
            "manual_notes": "",
        })
    # A hash collision must never silently unite different canonical labels.
    labels_by_id = {}
    for row in mapped:
        key, label = row["canonical_sponsor_id"], row["canonical_sponsor_name"]
        if key in labels_by_id and labels_by_id[key] != label:
            raise ValueError("Internal sponsor-ID collision needs review.")
        labels_by_id[key] = label

    followup = [{
        "registered_lead_sponsor": HOPE_NAME, "sponsor_class": "INDUSTRY",
        "trial_ids": " | ".join(sorted(HOPE_IDS)),
        "issue": "NONPROFIT_EVIDENCE_CONTRADICTS_REGISTRY_INDUSTRY_ASSUMPTION",
        "recommended_action": "REVIEW_AND_RECORD_COMMERCIAL_NO_WITH_EXPLICIT_CORRECTION_TRAIL",
        "status": "CORRECTION_NOT_APPLIED_BY_SCRIPT_21",
        "notes": "The foundation's own pages identify it as nonprofit and give EIN "
                 "84-3802908. The saved records name this foundation as lead and the "
                 "study protocol distinguishes it from Hope Biosciences LLC. Its two "
                 "current INCLUDE entries need an explicit noncommercial-lead correction "
                 "before a final commercial-sponsor dataset is produced. Do not merge "
                 "the foundation with the product-supplying LLC or infer nonprofit "
                 "status merely from the word Foundation.",
        "sources_json": json.dumps(HOPE_URLS), "evidence_accessed_on": ACCESSED_ON,
    }]

    payloads = {
        review / "sponsor_identity_map.csv": csv_content(mapped),
        review / "sponsor_identity_cases.csv": csv_content(case_rows),
        review / "sponsor_entity_followup.csv": csv_content(followup),
    }
    # Never overwrite manual identity edits or a different prior case register.
    for path, content in payloads.items():
        if path.exists() and path.read_bytes() != content:
            raise ValueError(f"Existing {path.name} differs from this version. It was preserved. "
                             "Do not delete it; review the differences before applying an update.")
    for item in preparation["input_files"].values():
        if "raw" not in item["path"].replace("\\", "/").split("/"):
            if digest((root / item["path"]).read_bytes()) != item["sha256"]:
                raise RuntimeError("A source register changed during preparation. Rerun script 20 first.")
    for path, content in payloads.items():
        if not path.exists():
            temporary = path.with_suffix(path.suffix + ".tmp")
            temporary.write_bytes(content)
            temporary.replace(path)
    baseline_ids = {mapped_row["canonical_sponsor_id"] for mapped_row in mapped
                    if int(indexed[(mapped_row["registered_lead_sponsor"],
                                    mapped_row["sponsor_class"])]["included_baseline_trials"]) > 0}
    combined = sum(case["action"] == "COMBINE" for case in CASES)
    summary = {
        "method": METHOD, "source_snapshot": SNAPSHOT,
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "clinical_totals_unchanged": dict(totals), "mapping_rows": len(mapped),
        "provisional_sponsor_ids": len(labels_by_id), "combined_alias_groups": combined,
        "included_baseline_provisional_ids": len(baseline_ids),
        "review_cases": len(CASES), "commercial_entity_rechecks": len(followup),
        "input_preparation_manifest_sha256": digest((prepared / "preparation_manifest.json").read_bytes()),
        "output_sha256": {p.name: digest(value) for p, value in payloads.items()},
        "limits": ["Not a final cohort, exhaustive identity audit or regression.",
                   "Four trial eligibility decisions remain unresolved.",
                   "The Hope foundation correction has been flagged, not applied.",
                   "Default exact-name identities are provisional; unresolved alias cases remain explicit.",
                   "Corporate continuity and study-specific cross-register inferences need identity sensitivity checks.",
                   "Evidence accessed after 2024 is for snapshot identity, not historical prediction."],
    }
    manifest_path = processed / "sponsor_identity21_manifest.json"
    temporary = manifest_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(manifest_path)
    print("SPONSOR IDENTITY MAP CREATED")
    print(f"Registered name/class entries: {len(mapped)}")
    print(f"Identity review cases recorded: {len(CASES)}")
    print(f"Alias groups combined: {combined}")
    print(f"Provisional sponsor IDs: {len(labels_by_id)}")
    print(f"Provisional IDs with included baseline trials: {len(baseline_ids)}")
    print(f"Commercial sponsor rechecks required: {len(followup)} (2 trial records)")
    print(f"Clinical decisions: INCLUDE {totals['INCLUDE']} | EXCLUDE {totals['EXCLUDE']} | PENDING {totals['PENDING']}")
    print(f"\nMapping saved to: {review / 'sponsor_identity_map.csv'}")
    print("Clinical and commercial decision registers were not changed.")
    print("The map is provisional; the nonprofit correction and unresolved cases remain explicit.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent)
    main(parser.parse_args().project_dir)
