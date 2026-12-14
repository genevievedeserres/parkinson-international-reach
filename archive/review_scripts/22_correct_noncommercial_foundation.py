"""Correct two commercial-cohort inclusions after the documented entity review.

Run: python 22_correct_noncommercial_foundation.py
Uses only Python's standard library. Backs up the four affected registers and
records their previous contents before applying this specific correction.
No raw registry fields or sponsor IDs are changed. PENDING stays unresolved.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SNAPSHOT = "parkinsons_research_20261121T200122_094848Z"
SPONSOR = "Hope Biosciences Research Foundation"
METHOD = "LLM_ASSISTED_NONCOMMERCIAL_LEAD_CORRECTION22"
BATCH = "NONCOMMERCIAL_FOUNDATION_CORRECTION22_V1"
REASON = "NONCOMMERCIAL_REGISTERED_LEAD_CORRECTION"
RESOLVED = "RESOLVED_NONCOMMERCIAL_LEAD_CORRECTION22"
ACCESSED_ON = "2026-11-22"
TARGET_PROTOCOLS = {
    "NCT04928287": "e8047aadeb479d1e9be93134b9f871988ec4e295a5c27c4e8df9030072f251ec",
    "NCT04995081": "d17b1bbcec64b333a372b919cac57052a5ed0e2888fe7f617fb03dd94757147b",
}
SOURCES = [
    {"url": "https://www.hopebio.org/about", "accessed_on": ACCESSED_ON,
     "access_mode": "FULL_FIRST_PARTY_ORGANIZATION_PAGE",
     "finding": "The named foundation describes itself as a nonprofit in Sugar Land, Texas."},
    {"url": "https://www.hopebio.org/", "accessed_on": ACCESSED_ON,
     "access_mode": "FULL_FIRST_PARTY_ORGANIZATION_PAGE",
     "finding": "The foundation identifies itself as a 501(c)(3) nonprofit and gives EIN 84-3802908."},
    {"url": "https://cdn.clinicaltrials.gov/large-docs/87/NCT04928287/Prot_000.pdf",
     "accessed_on": ACCESSED_ON, "access_mode": "PRIMARY_STUDY_PROTOCOL",
     "document_version_date": "2021-04-29",
     "finding": "HBPD03 protocol identifies the foundation and Hope Biosciences LLC separately; "
                "the saved registry names the foundation as lead."},
]
RATIONALE = (
    "Correction 22: the earlier automated INCLUDE relied on the registry INDUSTRY "
    "label as a commercial-lead indicator. Matched first-party evidence identifies "
    "the registered Hope Biosciences Research Foundation as nonprofit, with EIN "
    "84-3802908. The saved registry lead remains the foundation; it is not replaced "
    "by Hope Biosciences LLC. Exclude this record from the school's commercial-lead "
    "cohort on sponsor type. The Parkinson treatment evidence is not rejected. "
    "The raw INDUSTRY label is preserved as source data. The earlier decision and "
    "notes are retained in the backup and correction log. This is a documented "
    "LLM-assisted entity interpretation, not a comprehensive historical legal audit."
)
FILENAMES = {
    "commercial": "sponsor_commercial_review.csv",
    "clinical": "clinical_eligibility_decisions.csv",
    "identity": "sponsor_identity_map.csv",
    "followup": "sponsor_entity_followup.csv",
}


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read_csv_bytes(value, required, label):
    reader = csv.DictReader(io.StringIO(value.decode("utf-8-sig"), newline=""), delimiter=";")
    fields = reader.fieldnames or []
    if not set(required).issubset(fields):
        raise ValueError(f"Required columns are missing from {label}.")
    rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError(f"Malformed CSV rows in {label} need review.")
    return rows, list(fields)


def index_rows(rows, columns, label):
    result = {}
    for row in rows:
        key = tuple(row[c] for c in columns)
        if not all(key) or key in result:
            raise ValueError(f"Blank or duplicate keys in {label}: {key}")
        result[key] = row
    return result


def update(row, fields, values):
    for key, value in values.items():
        if key not in fields:
            fields.append(key)
        row[key] = value


def append_note(original, addition):
    return original + ("\n\n" if original else "") + addition


def csv_bytes(rows, fields):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def write_json(path, value):
    staged = path.with_suffix(path.suffix + ".tmp")
    staged.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(staged, path)


def finish_transaction(review, log_path, log, raw_hash):
    """Complete only the logged before-to-after writes; never overwrite later edits."""
    if log.get("batch") != BATCH or log.get("raw_sha256") != raw_hash:
        raise ValueError("The interrupted correction log does not match this snapshot/batch.")
    entries = log.get("files", [])
    if {entry.get("filename") for entry in entries} != set(FILENAMES.values()) or len(entries) != 4:
        raise ValueError("The correction log has unexpected register paths.")
    # Check every file before resuming any write. Only known filenames and simple
    # stage/backup basenames are allowed, including when resuming on Windows.
    for entry in entries:
        for key in ("stage_basename", "backup_basename"):
            if Path(entry[key]).name != entry[key] or "/" in entry[key] or "\\" in entry[key]:
                raise ValueError("Unexpected stage/backup path in correction log.")
        target = review / entry["filename"]
        if digest(target.read_bytes()) not in {entry["before_sha256"], entry["after_sha256"]}:
            raise ValueError(f"{target.name} changed outside the interrupted correction. "
                             "It was preserved; review the log and backups before continuing.")
        if digest((review / "backups" / entry["backup_basename"]).read_bytes()) != entry["before_sha256"]:
            raise ValueError("A correction backup no longer matches the recorded input.")
        if digest(target.read_bytes()) == entry["before_sha256"]:
            if digest((review / entry["stage_basename"]).read_bytes()) != entry["after_sha256"]:
                raise ValueError("An interrupted correction's staged file is missing or altered.")
    try:
        for entry in entries:
            target = review / entry["filename"]
            current = digest(target.read_bytes())
            if current == entry["after_sha256"]:
                continue
            if current != entry["before_sha256"]:
                raise RuntimeError("A register changed during the correction; later edits were preserved.")
            os.replace(review / entry["stage_basename"], target)
        log["status"] = "COMPLETE"
        log["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
        write_json(log_path, log)
    except OSError:
        log["status"] = "INCOMPLETE_CLOSE_CSV_FILES_AND_RERUN"
        write_json(log_path, log)
        raise


def main(project_folder):
    root = project_folder.resolve()
    review = root / "data" / "review" / SNAPSHOT
    raw_file = root / "data" / "raw" / SNAPSHOT / "all_studies.json"
    raw_bytes = raw_file.read_bytes()
    raw_hash = digest(raw_bytes)
    protocols = {}
    for study in json.loads(raw_bytes.decode("utf-8-sig"))["studies"]:
        protocol = study["protocolSection"]
        nct = protocol["identificationModule"]["nctId"]
        if nct in protocols:
            raise ValueError(f"Duplicate raw trial ID: {nct}")
        protocols[nct] = protocol
    for nct, expected in TARGET_PROTOCOLS.items():
        protocol = protocols[nct]
        actual = digest(json.dumps(protocol, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")).encode("utf-8"))
        lead = protocol["sponsorCollaboratorsModule"]["leadSponsor"]
        if actual != expected or (lead["name"], lead["class"]) != (SPONSOR, "INDUSTRY"):
            raise ValueError(f"{nct} no longer matches the frozen record reviewed for this correction.")

    log_path = review / "nonprofit_correction22_transaction.json"
    if log_path.exists():
        previous_log = json.loads(log_path.read_text(encoding="utf-8"))
        if previous_log.get("status") != "COMPLETE":
            finish_transaction(review, log_path, previous_log, raw_hash)
            print("Recovered the previously interrupted correction.")

    paths = {key: review / name for key, name in FILENAMES.items()}
    before = {key: path.read_bytes() for key, path in paths.items()}
    tables, fields = {}, {}
    requirements = {
        "commercial": ["lead_sponsor", "sponsor_class", "commercial_decision", "decision_notes"],
        "clinical": ["nct_id", "lead_sponsor", "clinical_decision", "reason_code", "decision_method", "source_snapshot"],
        "identity": ["registered_lead_sponsor", "sponsor_class", "canonical_sponsor_id", "source_snapshot", "commercial_review_required"],
        "followup": ["registered_lead_sponsor", "sponsor_class", "trial_ids", "status", "notes"],
    }
    for key in paths:
        tables[key], fields[key] = read_csv_bytes(before[key], requirements[key], paths[key].name)
    commercial = index_rows(tables["commercial"], ["lead_sponsor", "sponsor_class"], "commercial register")
    clinical = index_rows(tables["clinical"], ["nct_id"], "clinical register")
    identity = index_rows(tables["identity"], ["registered_lead_sponsor", "sponsor_class"], "identity map")
    followup = index_rows(tables["followup"], ["registered_lead_sponsor", "sponsor_class"], "entity follow-up")
    sponsor_key = (SPONSOR, "INDUSTRY")
    map_row, followup_row = identity[sponsor_key], followup[sponsor_key]
    if map_row["source_snapshot"] != SNAPSHOT:
        raise ValueError("The foundation's identity map uses a different snapshot.")
    if {x.strip() for x in followup_row["trial_ids"].split("|")} != set(TARGET_PROTOCOLS):
        raise ValueError("The foundation's follow-up trial IDs changed and need review.")
    if any(row["clinical_decision"] not in {"INCLUDE", "EXCLUDE", "PENDING"}
           for row in tables["clinical"]):
        raise ValueError("An invalid clinical decision needs review.")
    sponsor_row = commercial.get(sponsor_key)
    if sponsor_row and sponsor_row["commercial_decision"] not in {"", "NO"}:
        raise ValueError("An existing contrary foundation commercial decision was preserved. "
                         "Review its evidence before applying this correction.")

    new_ids, already_ids = [], []
    for nct in TARGET_PROTOCOLS:
        row = clinical[(nct,)]
        if row["lead_sponsor"] != SPONSOR or row["source_snapshot"] != SNAPSHOT:
            raise ValueError(f"Unexpected trial/sponsor/snapshot match for {nct}.")
        if row.get("correction_batch") == BATCH and row["clinical_decision"] == "EXCLUDE" and row["reason_code"] == REASON:
            already_ids.append(nct)
        elif (row["clinical_decision"], row["reason_code"], row["decision_method"]) == (
                "INCLUDE", "PD_DRUG_DEVELOPMENT_RULE_V1", "STRUCTURED_ELIGIBILITY_RULE_V1"):
            new_ids.append(nct)
        else:
            raise ValueError(f"{nct} has a different clinical decision. It was preserved; "
                             "review that decision before applying this specific correction.")
    pending_before = {r["nct_id"] for r in tables["clinical"] if r["clinical_decision"] == "PENDING"}

    complete = (not new_ids and sponsor_row and sponsor_row["commercial_decision"] == "NO"
                and map_row["commercial_review_required"] == "NO"
                and map_row.get("commercial_resolution_batch") == BATCH
                and followup_row["status"] == RESOLVED)
    if complete:
        if not log_path.exists() or json.loads(log_path.read_text(encoding="utf-8")).get("status") != "COMPLETE":
            raise ValueError("Correction markers exist without a complete audit log; review before continuing.")
        print("Correction already recorded; no files changed.")
        show_summary(tables, 0, log_path)
        return
    if already_ids:
        raise ValueError("Partial correction markers were found without a recoverable prepared transaction. "
                         "Existing files were preserved; review the correction log and backups.")
    if log_path.exists():
        raise ValueError("An earlier completed correction log exists but its markers now differ. "
                         "Existing files were preserved; review the later changes.")

    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%dT%H%M%S_%fZ")
    recorded_at = now.isoformat()
    corrections = []
    for nct in new_ids:
        row = clinical[(nct,)]
        previous = dict(row)
        update(row, fields["clinical"], {
            "clinical_decision": "EXCLUDE", "reason_code": REASON,
            "decision_notes": append_note(row.get("decision_notes", ""), RATIONALE),
            "decision_method": METHOD, "recorded_at_utc": recorded_at,
            "correction_batch": BATCH,
            "previous_decision_json": json.dumps({k: previous.get(k, "") for k in (
                "clinical_decision", "reason_code", "decision_method", "recorded_at_utc")}, ensure_ascii=False),
            "source_protocol_sha256": TARGET_PROTOCOLS[nct],
            "sponsor_entity_decision": "NO", "sponsor_entity_evidence_url": SOURCES[0]["url"],
            "sponsor_entity_evidence_accessed_on": ACCESSED_ON,
            "commercial_correction_sources_json": json.dumps(SOURCES, ensure_ascii=False),
        })
        corrections.append({"nct_id": nct, "before": previous, "after": dict(row)})

    sponsor_added = sponsor_row is None
    if sponsor_added:
        sponsor_row = {field: "" for field in fields["commercial"]}
        tables["commercial"].append(sponsor_row)
    # A pre-existing NO decision is authoritative and is preserved, including notes.
    if sponsor_added or not sponsor_row["commercial_decision"]:
        update(sponsor_row, fields["commercial"], {
            "lead_sponsor": SPONSOR, "sponsor_class": "INDUSTRY",
            "trials_requiring_review": "2", "trial_ids": " | ".join(sorted(TARGET_PROTOCOLS)),
            "commercial_decision": "NO", "organization_type": "Nonprofit research foundation",
            "evidence_url": SOURCES[0]["url"], "evidence_publication_date": "",
            "evidence_accessed_on": ACCESSED_ON,
            "decision_notes": append_note(sponsor_row.get("decision_notes", ""), RATIONALE),
            "commercial_decision_method": METHOD, "entity_review_batch": BATCH,
            "entity_recorded_at_utc": recorded_at,
            "evidence_access_mode": "PRIMARY_FIRST_PARTY_PAGES_WITH_MATCHED_STUDY_PROTOCOL",
            "supplementary_evidence_json": json.dumps(SOURCES, ensure_ascii=False),
        })
    identity_note = ("Correction 22 resolved the commercial-type flag as NO for the "
                     "registered nonprofit foundation. Its ID and alias mapping are retained "
                     "for audit; this does not make it eligible for the commercial cohort.")
    update(map_row, fields["identity"], {
        "commercial_review_required": "NO", "commercial_entity_decision": "NO",
        "commercial_resolution_batch": BATCH, "commercial_resolution_at_utc": recorded_at,
        "commercial_resolution_notes": append_note(map_row.get("commercial_resolution_notes", ""), identity_note),
        "commercial_resolution_sources_json": json.dumps(SOURCES, ensure_ascii=False),
    })
    update(followup_row, fields["followup"], {
        "status": RESOLVED, "notes": append_note(followup_row["notes"], identity_note),
        "resolution_batch": BATCH, "resolved_at_utc": recorded_at,
    })
    if pending_before != {r["nct_id"] for r in tables["clinical"] if r["clinical_decision"] == "PENDING"}:
        raise RuntimeError("The correction unexpectedly affected unresolved trial decisions.")
    after = {key: csv_bytes(tables[key], fields[key]) for key in paths}
    # Validate that nobody changed the registers while preparation was running.
    if any(path.read_bytes() != before[key] for key, path in paths.items()):
        raise RuntimeError("A register changed during preparation. Close it and rerun.")
    backup_dir = review / "backups"
    backup_dir.mkdir(exist_ok=True)
    entries = []
    for key, path in paths.items():
        backup_name = f"{path.stem}_before_correction22_{stamp}.csv"
        stage_name = f"{path.stem}_correction22_{stamp}.staged.csv"
        # Exclusive creation protects any existing backup or staged file.
        with (backup_dir / backup_name).open("xb") as target:
            target.write(before[key])
        with (review / stage_name).open("xb") as target:
            target.write(after[key])
        entries.append({"filename": path.name, "backup_basename": backup_name,
                        "stage_basename": stage_name, "before_sha256": digest(before[key]),
                        "after_sha256": digest(after[key])})
    log = {"batch": BATCH, "method": METHOD, "snapshot": SNAPSHOT,
           "status": "PREPARED", "prepared_at_utc": recorded_at, "raw_sha256": raw_hash,
           "files": entries, "sources": SOURCES, "rationale": RATIONALE,
           "sponsor_entry_added": sponsor_added, "trial_corrections": corrections,
           "pending_ids_unchanged": sorted(pending_before)}
    write_json(log_path, log)
    finish_transaction(review, log_path, log, raw_hash)
    show_summary(tables, len(new_ids), log_path)


def show_summary(tables, changed, log_path):
    counts = Counter(row["clinical_decision"] for row in tables["clinical"])
    print("NONCOMMERCIAL FOUNDATION CORRECTION COMPLETE")
    print(f"Trial INCLUDE decisions corrected to EXCLUDE: {changed}")
    print("Foundation commercial decision: NO")
    print("Foundation review flag: RESOLVED")
    print(f"Clinical decisions: INCLUDE {counts['INCLUDE']} | EXCLUDE {counts['EXCLUDE']} | PENDING {counts['PENDING']}")
    print("Sponsor IDs and alias mappings preserved.")
    print(f"Correction log: {log_path}")
    print("PENDING remains unresolved. No regression or final sponsor dataset was created.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent)
    try:
        main(parser.parse_args().project_dir)
    except PermissionError:
        print("Stopped: close the project CSV files in Excel or other programs, then rerun this script.")
        sys.exit(1)
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        print(f"Stopped: {error}")
        sys.exit(1)
