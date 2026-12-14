"""Prepare sponsor-name and unresolved-trial audits for the frozen school extract.

Run in the project terminal: python 20_prepare_sponsor_identity_review.py
Uses Python's standard library. Reads the existing registers without changing them.
Outputs are preparation reports, not a final sponsor dataset or identity decisions.
"""

import argparse
import csv
import hashlib
import io
import itertools
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

SNAPSHOT_NAME = "parkinsons_research_20261121T200122_094848Z"
METHOD_VERSION = "SPONSOR_PREPARATION_20_V1"
GENERIC_WORDS = {
    "a", "ab", "ag", "and", "as", "co", "company", "corp", "corporation",
    "inc", "incorporated", "limited", "llc", "ltd", "of", "plc", "pty",
    "rd", "research", "sa", "sas", "srl", "sprl", "the",
    "bio", "biopharma", "bioscience", "biosciences", "biotherapeutics",
    "gmbh", "holdings", "laboratories", "medical", "pharma", "pharmaceutical",
    "pharmaceuticals", "science", "sciences", "therapeutics", "group",
    "brain", "center", "centre", "development", "health", "investments",
    "medicine", "neuroscience", "operations", "subsidiary", "technology", "therapies",
    "hong", "kong", "shanghai", "us",
}


def sha256_bytes(value):
    return hashlib.sha256(value).hexdigest()


def protocol_hash(protocol):
    text = json.dumps(protocol, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256_bytes(text.encode("utf-8"))


def read_table(path, required):
    # Keep literal NA, empty strings and the original source spelling.
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=";")
        if not set(required).issubset(reader.fieldnames or []):
            raise ValueError(f"Required columns are missing from {path.name}.")
        rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError(f"Malformed CSV rows in {path.name} need review.")
    return rows


def unique_index(rows, columns, label):
    indexed = {}
    for row in rows:
        key = tuple(row[column] for column in columns)
        if any(not value for value in key) or key in indexed:
            raise ValueError(f"Blank or duplicate keys in {label} need review: {key}")
        indexed[key] = row
    return indexed


def period_of(value):
    posted = date.fromisoformat(value)
    if date(2015, 1, 1) <= posted <= date(2019, 12, 31):
        return "BASELINE_2015_2019"
    if date(2020, 1, 1) <= posted <= date(2024, 12, 31):
        return "FOLLOWUP_2020_2024"
    raise ValueError(f"First Posted {value} is outside the school window.")


def name_tokens(name):
    # Used ONLY to suggest pairs for review. Never used as a sponsor identity key.
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.findall(r"[a-z0-9]+", ascii_name.casefold())


def identity_hints(name):
    words = set(name_tokens(name))
    hints = []
    if words & {"foundation", "university", "institute", "hospital", "center", "centre"}:
        hints.append("ENTITY_TYPE_CHECK")
    if words & {"subsidiary", "holdings"} or "a sanofi company" in name.casefold():
        hints.append("OWNERSHIP_IS_NOT_AUTOMATIC_IDENTITY")
    return " | ".join(hints)


def csv_bytes(rows, fields):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def write_report(path, content):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(content)
    temporary.replace(path)


def main(project_folder):
    root = project_folder.resolve()
    processed = root / "data" / "processed" / SNAPSHOT_NAME
    review = root / "data" / "review" / SNAPSHOT_NAME
    inputs = {
        "raw_snapshot": root / "data" / "raw" / SNAPSHOT_NAME / "all_studies.json",
        "review_pack": processed / "clinical_review_pack.csv",
        "clinical_register": review / "clinical_eligibility_decisions.csv",
        "commercial_register": review / "sponsor_commercial_review.csv",
    }
    missing = [str(path) for path in inputs.values() if not path.is_file()]
    if missing:
        raise FileNotFoundError("Required project files were not found:\n" + "\n".join(missing))
    # Read and fingerprint exactly the bytes used by this run.
    raw_bytes = inputs["raw_snapshot"].read_bytes()
    input_hashes = {key: sha256_bytes(path.read_bytes()) for key, path in inputs.items()
                    if key != "raw_snapshot"}
    input_hashes["raw_snapshot"] = sha256_bytes(raw_bytes)
    pack = unique_index(read_table(inputs["review_pack"],
                        ["nct_id", "lead_sponsor", "sponsor_class", "first_posted"]),
                        ["nct_id"], "clinical review pack")
    decisions = unique_index(read_table(inputs["clinical_register"],
                             ["nct_id", "lead_sponsor", "clinical_decision", "source_snapshot"]),
                             ["nct_id"], "clinical decision register")
    sponsors = unique_index(read_table(inputs["commercial_register"],
                            ["lead_sponsor", "sponsor_class", "commercial_decision"]),
                            ["lead_sponsor", "sponsor_class"], "commercial review register")
    if set(pack) != set(decisions):
        raise ValueError("The clinical pack and decision register have different trial IDs.")
    if any(row["clinical_decision"] not in {"INCLUDE", "EXCLUDE", "PENDING"}
           or row["source_snapshot"] != SNAPSHOT_NAME for row in decisions.values()):
        raise ValueError("An invalid clinical decision or snapshot label needs review.")
    if any(row["commercial_decision"] not in {"", "YES", "NO", "UNSURE"}
           for row in sponsors.values()):
        raise ValueError("An invalid commercial decision needs review.")
    studies = json.loads(raw_bytes.decode("utf-8-sig"))["studies"]
    protocols = {}
    for study in studies:
        protocol = study["protocolSection"]
        nct = protocol["identificationModule"]["nctId"]
        if nct in protocols:
            raise ValueError(f"Duplicate raw trial ID: {nct}")
        protocols[nct] = protocol

    groups = defaultdict(list)
    selected = []
    for (nct,), decision in decisions.items():
        if decision["clinical_decision"] == "EXCLUDE":
            continue
        protocol = protocols[nct]
        source = protocol["sponsorCollaboratorsModule"]["leadSponsor"]
        name, category = source["name"], source.get("class", "UNKNOWN")
        posted = protocol["statusModule"]["studyFirstPostDateStruct"]["date"]
        original = pack[(nct,)]
        if (name, category, posted) != (original["lead_sponsor"], original["sponsor_class"],
                                        original["first_posted"]) or name != decision["lead_sponsor"]:
            raise ValueError(f"Source-to-register name/class/date mismatch for {nct}.")
        recorded_hash = decision.get("source_protocol_sha256", "")
        if recorded_hash and recorded_hash != protocol_hash(protocol):
            raise ValueError(f"The saved source protocol has changed for {nct}.")
        commercial = sponsors.get((name, category), {}).get("commercial_decision", "")
        if decision["clinical_decision"] == "INCLUDE" and (
                commercial in {"NO", "UNSURE"} or (not commercial and category != "INDUSTRY")):
            raise ValueError(f"An INCLUDE/commercial-identity conflict needs review for {nct}.")
        locations = protocol.get("contactsLocationsModule", {}).get("locations", [])
        countries = sorted({loc.get("country", "").strip() for loc in locations
                            if loc.get("country", "").strip()})
        record = {
            "nct_id": nct, "lead_sponsor": name, "sponsor_class": category,
            "first_posted": posted, "period": period_of(posted),
            "clinical_decision": decision["clinical_decision"],
            "commercial_decision_recorded": commercial,
            "commercial_basis": "DOCUMENTED_" + commercial if commercial else
                                ("REGISTRY_INDUSTRY_LABEL_ONLY" if category == "INDUSTRY"
                                 else "NO_RECORDED_COMPANY_DECISION"),
            "countries": countries,
            "country_information_incomplete": not locations or any(
                not loc.get("country", "").strip() for loc in locations),
            "reason_code": decision.get("reason_code", ""),
            "protocol_sha256": protocol_hash(protocol),
        }
        selected.append(record)
        groups[(name, category)].append(record)

    inventory = []
    for (name, category), records in sorted(groups.items()):
        counts = Counter((r["clinical_decision"], r["period"]) for r in records)
        def count(decision, baseline):
            return counts[(decision, "BASELINE_2015_2019" if baseline else "FOLLOWUP_2020_2024")]
        inventory.append({
            "registered_lead_sponsor": name, "sponsor_class": category,
            "included_baseline_trials": count("INCLUDE", True),
            "included_followup_trials": count("INCLUDE", False),
            "pending_baseline_trials": count("PENDING", True),
            "pending_followup_trials": count("PENDING", False),
            "commercial_decision_recorded": records[0]["commercial_decision_recorded"],
            "commercial_basis": records[0]["commercial_basis"],
            "identity_review_hint": identity_hints(name),
            "trial_ids": " | ".join(sorted(r["nct_id"] for r in records)),
            "identity_status": "EXACT_REGISTERED_NAME_ONLY_NOT_CANONICAL",
        })

    unresolved = []
    for r in sorted(selected, key=lambda x: x["nct_id"]):
        if r["clinical_decision"] != "PENDING":
            continue
        same_name = [s for s in selected if s["lead_sponsor"] == r["lead_sponsor"]
                     and s["clinical_decision"] == "INCLUDE"]
        baseline_count = sum(s["period"] == "BASELINE_2015_2019" for s in same_name)
        impact = ("COULD_ADD_BASELINE_SPONSOR_OR_CHANGE_EXISTING_BASELINE_PORTFOLIO"
                  if r["period"] == "BASELINE_2015_2019" else
                  ("COULD_CHANGE_CONTINUATION_FOR_EXACT_NAME_BASELINE_SPONSOR" if baseline_count
                   else "NO_EXACT_NAME_BASELINE_MATCH_ALIAS_REVIEW_NEEDED"))
        unresolved.append({k: r[k] for k in ("nct_id", "lead_sponsor", "sponsor_class",
                            "first_posted", "period", "clinical_decision", "commercial_basis",
                            "reason_code", "protocol_sha256")})
        unresolved[-1].update({
            "reported_countries": " | ".join(r["countries"]),
            "country_information_incomplete": str(r["country_information_incomplete"]),
            "included_baseline_trials_exact_name": baseline_count,
            "included_trials_all_periods_exact_name": len(same_name),
            "potential_impact": impact,
            "interpretation": "UNRESOLVED; not a final exclusion; aliases not yet reconciled",
        })

    pairs = []
    for left, right in itertools.combinations(inventory, 2):
        a, b = left["registered_lead_sponsor"], right["registered_lead_sponsor"]
        tokens_a, tokens_b = name_tokens(a), name_tokens(b)
        significant_a = {t for t in tokens_a if t not in GENERIC_WORDS and len(t) > 1}
        significant_b = {t for t in tokens_b if t not in GENERIC_WORDS and len(t) > 1}
        common = significant_a & significant_b
        distinctive_a, distinctive_b = " ".join(sorted(significant_a)), " ".join(sorted(significant_b))
        similarity = SequenceMatcher(None, distinctive_a, distinctive_b).ratio()
        # Empty/generic names must not form spurious similarity matches.
        near_match = min(len(distinctive_a), len(distinctive_b)) >= 4 and similarity >= 0.82
        if not common and not near_match:
            continue
        pairs.append({
            "registered_name_a": a, "sponsor_class_a": left["sponsor_class"],
            "registered_name_b": b, "sponsor_class_b": right["sponsor_class"],
            "shared_name_tokens": " | ".join(sorted(common)),
            "distinctive_name_similarity": f"{similarity:.3f}",
            "review_status": "SUGGESTION_ONLY_NO_MERGER",
            "review_limitation": "Text similarity misses unrelated-looking former names and acquisitions",
        })

    out = processed / "20_sponsor_preparation"
    tables = {
        "sponsor_name_inventory.csv": (inventory, list(inventory[0]) if inventory else
                                       ["registered_lead_sponsor", "sponsor_class"]),
        "unresolved_trial_impact.csv": (unresolved, list(unresolved[0]) if unresolved else
                                       ["nct_id", "clinical_decision", "potential_impact"]),
        "possible_sponsor_name_pairs.csv": (pairs, list(pairs[0]) if pairs else
                                            ["registered_name_a", "registered_name_b", "review_status"]),
    }
    payloads = {name: csv_bytes(rows, fields) for name, (rows, fields) in tables.items()}
    # Refuse to publish reports if source registers changed during preparation.
    if any(sha256_bytes(path.read_bytes()) != input_hashes[key]
           for key, path in inputs.items() if key != "raw_snapshot"):
        raise RuntimeError("An input register changed during the run. Close it and rerun.")
    out.mkdir(parents=True, exist_ok=True)
    for name, content in payloads.items():
        write_report(out / name, content)
    summary = {
        "method_version": METHOD_VERSION, "snapshot": SNAPSHOT_NAME,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "clinical_totals": dict(Counter(r["clinical_decision"] for r in decisions.values())),
        "exact_sponsor_name_class_entries": len(inventory),
        "entries_with_included_baseline_trials": sum(x["included_baseline_trials"] > 0 for x in inventory),
        "pending_baseline_trials": sum(r["period"] == "BASELINE_2015_2019" for r in unresolved),
        "pending_followup_trials": sum(r["period"] == "FOLLOWUP_2020_2024" for r in unresolved),
        "possible_name_pairs": len(pairs),
        "input_files": {key: {"path": str(path.relative_to(root)), "sha256": input_hashes[key]}
                        for key, path in inputs.items()},
        "output_sha256": {name: sha256_bytes(content) for name, content in payloads.items()},
        "limits": ["Preparation only: no final sponsor cohort, canonical identity or regression.",
                   "PENDING remains unresolved; no eligibility decisions are changed.",
                   "All counts use exact registered names/classes, before alias reconciliation.",
                   "Name-pair suggestions are incomplete and are not identity evidence.",
                   "Commercial INDUSTRY labels are distinguished from documented entity reviews.",
                   "Report CSVs are regenerated on rerun; do not enter manual decisions in them."],
    }
    write_report(out / "preparation_manifest.json",
                 (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    totals = summary["clinical_totals"]
    print("SPONSOR IDENTITY PREPARATION COMPLETE")
    print(f"Clinical decisions: INCLUDE {totals.get('INCLUDE', 0)} | "
          f"EXCLUDE {totals.get('EXCLUDE', 0)} | PENDING {totals.get('PENDING', 0)}")
    print(f"Exact sponsor name/class entries: {len(inventory)}")
    print(f"Entries with included baseline trials: {summary['entries_with_included_baseline_trials']}")
    print(f"Pending baseline trials: {summary['pending_baseline_trials']}")
    print(f"Pending follow-up trials: {summary['pending_followup_trials']}")
    print(f"Possible name pairs for review: {len(pairs)}")
    print("\nUnresolved records:")
    for row in unresolved:
        print(f"{row['nct_id']} | {row['first_posted']} | {row['lead_sponsor']}")
    print(f"\nReports saved to: {out}")
    print("Clinical and commercial decision registers were not changed.")
    print("Exact names are not yet canonical sponsors. PENDING remains unresolved.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent,
                        help="Project folder; defaults to the folder containing this script.")
    args = parser.parse_args()
    main(args.project_dir)
