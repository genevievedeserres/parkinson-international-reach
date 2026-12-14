"""Build sponsor-level research tables from the current reviewed snapshot.

Run: python 23_build_provisional_sponsor_dataset.py
Uses Python's standard library. Source files and review decisions are not edited.
The tables are provisional and retain eligibility, identity and geography uncertainty.
No regression is fitted by this script.
"""

import argparse
import calendar
import csv
import hashlib
import io
import itertools
import json
import math
import os
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

SNAPSHOT = "parkinsons_research_20261121T200122_094848Z"
METHOD = "PROVISIONAL_SPONSOR_DATASET23_V1"
PHASES = {"EARLY_PHASE1", "PHASE1", "PHASE2", "PHASE3"}
SPONSOR_FIELDS = [
    "scenario_id", "sponsor_id", "sponsor_name", "registered_names_json",
    "baseline_trial_count", "log1p_baseline_trial_count", "followup_trial_count",
    "continuation", "baseline_reported_country_count", "baseline_reported_countries_json",
    "international_reach", "international_reach_status", "baseline_country_information_status",
    "baseline_trials_with_incomplete_country_information", "baseline_trial_ids_json",
    "followup_trial_ids_json", "hypothetically_admitted_pending_ids_json",
    "baseline_trials_posted_after_actual_completion", "baseline_trials_with_uncertain_completion_timing",
    "mapping_rules_json", "unresolved_identity_case_ids_json", "commercial_basis_json",
    "analysis_status", "snapshot",
]
TRIAL_FIELDS = [
    "nct_id", "title", "clinical_decision", "reason_code", "lead_sponsor", "sponsor_class",
    "sponsor_id", "sponsor_name", "first_posted", "registration_period", "commercial_decision_recorded",
    "commercial_basis", "countries_reported_json", "reported_country_count", "locations_reported",
    "locations_without_country", "country_information_incomplete", "completion_date",
    "completion_date_type", "registration_completion_timing", "first_posted_after_actual_completion",
    "healthy_volunteers_allowed", "clinical_scope_tag", "recorded_sensitivity_flags",
    "mapping_rule", "mapping_case_id", "mapping_action", "source_protocol_sha256", "snapshot",
]
ASSUMPTION_FIELDS = [
    "scenario_id", "scenario_role", "hypothetically_admitted_pending_ids_json",
    "hypothetically_omitted_pending_ids_json", "baseline_sponsors", "continuing_sponsors",
    "classifiable_reach_sponsors", "unknown_reach_sponsors", "interpretation",
]
PENDING_FIELDS = [
    "nct_id", "lead_sponsor", "first_posted", "registration_period", "clinical_decision",
    "commercial_basis", "sponsor_id", "recorded_include_baseline_trials_same_mapped_id",
    "recorded_include_followup_trials_same_mapped_id", "conditional_role", "limitation",
]


def digest(value):
    return hashlib.sha256(value).hexdigest()


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def table(value, required, label):
    reader = csv.DictReader(io.StringIO(value.decode("utf-8-sig"), newline=""), delimiter=";")
    if not set(required).issubset(reader.fieldnames or []):
        raise ValueError(f"Required columns missing from {label}.")
    rows = list(reader)
    if any(None in row or any(v is None for v in row.values()) for row in rows):
        raise ValueError(f"Malformed CSV rows in {label} need review.")
    return rows


def unique(rows, columns, label):
    result = {}
    for row in rows:
        key = tuple(row[column] for column in columns)
        if not all(key) or key in result:
            raise ValueError(f"Blank/duplicate keys in {label}: {key}")
        result[key] = row
    return result


def csv_bytes(rows, fields):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def period_of(value):
    posted = date.fromisoformat(value)
    if date(2015, 1, 1) <= posted <= date(2019, 12, 31):
        return "BASELINE_2015_2019"
    if date(2020, 1, 1) <= posted <= date(2024, 12, 31):
        return "FOLLOWUP_2020_2024"
    raise ValueError(f"First Posted {value} is outside the school study window.")


def completion_timing(status):
    """Return after-completion 0/1/unknown without inventing partial-date days."""
    completion = status.get("completionDateStruct", {})
    value = completion.get("date", "")
    if completion.get("type") != "ACTUAL" or not value:
        return "ACTUAL_COMPLETION_NOT_AVAILABLE", ""
    try:
        parts = value.split("-")
        if len(parts) == 3:
            earliest = latest = date.fromisoformat(value)
        elif len(parts) == 2:
            year, month = map(int, parts)
            earliest = date(year, month, 1)
            latest = date(year, month, calendar.monthrange(year, month)[1])
        elif len(parts) == 1:
            earliest, latest = date(int(value), 1, 1), date(int(value), 12, 31)
        else:
            raise ValueError("Unexpected date precision")
        posted = date.fromisoformat(status["studyFirstPostDateStruct"]["date"])
    except (ValueError, KeyError):
        return "DATE_NEEDS_REVIEW", ""
    if posted > latest:
        return "FIRST_POSTED_AFTER_ACTUAL_COMPLETION", "1"
    if posted <= earliest:
        return "FIRST_POSTED_ON_OR_BEFORE_ACTUAL_COMPLETION", "0"
    return "RELATION_UNKNOWN_WITHIN_COMPLETION_DATE_INTERVAL", ""


def aggregate(trials, admitted, scenario_id):
    groups = defaultdict(list)
    for trial in trials:
        if trial["clinical_decision"] == "INCLUDE" or trial["nct_id"] in admitted:
            groups[trial["sponsor_id"]].append(trial)
    rows = []
    for sponsor_id, records in sorted(groups.items()):
        baseline = [r for r in records if r["registration_period"] == "BASELINE_2015_2019"]
        later = [r for r in records if r["registration_period"] == "FOLLOWUP_2020_2024"]
        if not baseline:
            continue
        countries = sorted({country for r in baseline for country in json.loads(r["countries_reported_json"])})
        incomplete = sum(r["country_information_incomplete"] == "1" for r in baseline)
        reach = "1" if len(countries) >= 2 else ("0" if len(countries) == 1 and not incomplete else "")
        geography = "NO_COUNTRIES_REPORTED" if not countries else (
            "PARTIAL_COUNTRY_INFORMATION" if incomplete else "COUNTRIES_REPORTED_FOR_ALL_BASELINE_LOCATIONS")
        hypothetical = sorted(r["nct_id"] for r in records if r["clinical_decision"] == "PENDING")
        rows.append({
            "scenario_id": scenario_id, "sponsor_id": sponsor_id, "sponsor_name": records[0]["sponsor_name"],
            "registered_names_json": json_text(sorted({r["lead_sponsor"] for r in records})),
            "baseline_trial_count": len(baseline), "log1p_baseline_trial_count": math.log1p(len(baseline)),
            "followup_trial_count": len(later), "continuation": int(bool(later)),
            "baseline_reported_country_count": len(countries),
            "baseline_reported_countries_json": json_text(countries),
            "international_reach": reach,
            "international_reach_status": "AT_LEAST_TWO_REPORTED_COUNTRIES" if reach == "1" else (
                "ONE_REPORTED_COUNTRY_NO_FLAGGED_GAPS" if reach == "0" else "UNKNOWN_DUE_TO_COUNTRY_GAPS"),
            "baseline_country_information_status": geography,
            "baseline_trials_with_incomplete_country_information": incomplete,
            "baseline_trial_ids_json": json_text(sorted(r["nct_id"] for r in baseline)),
            "followup_trial_ids_json": json_text(sorted(r["nct_id"] for r in later)),
            "hypothetically_admitted_pending_ids_json": json_text(hypothetical),
            "baseline_trials_posted_after_actual_completion": sum(r["first_posted_after_actual_completion"] == "1" for r in baseline),
            "baseline_trials_with_uncertain_completion_timing": sum(r["first_posted_after_actual_completion"] == "" for r in baseline),
            "mapping_rules_json": json_text(sorted({r["mapping_rule"] for r in records})),
            "unresolved_identity_case_ids_json": json_text(sorted({r["mapping_case_id"] for r in records
                if r["mapping_action"] == "UNRESOLVED_KEEP_SEPARATE"})),
            "commercial_basis_json": json_text(sorted({r["commercial_basis"] for r in records})),
            "analysis_status": "PROVISIONAL_RECORDED_INCLUDE_ONLY" if not admitted else "HYPOTHETICAL_ELIGIBILITY_SCENARIO",
            "snapshot": SNAPSHOT,
        })
    if len({r["sponsor_id"] for r in rows}) != len(rows):
        raise RuntimeError("Duplicate sponsors appeared during aggregation.")
    return rows


def main(project_folder):
    root = project_folder.resolve()
    review = root / "data" / "review" / SNAPSHOT
    processed = root / "data" / "processed" / SNAPSHOT
    paths = {
        "raw": root / "data" / "raw" / SNAPSHOT / "all_studies.json",
        "clinical": review / "clinical_eligibility_decisions.csv",
        "commercial": review / "sponsor_commercial_review.csv",
        "identity": review / "sponsor_identity_map.csv",
        "entity_followup": review / "sponsor_entity_followup.csv",
    }
    correction_log = review / "nonprofit_correction22_transaction.json"
    if correction_log.exists():
        paths["correction22_log"] = correction_log
    inputs = {key: path.read_bytes() for key, path in paths.items()}
    if "correction22_log" in inputs and json.loads(inputs["correction22_log"]).get("status") != "COMPLETE":
        raise ValueError("Script 22's correction is incomplete. Rerun script 22 before preparing the dataset.")
    decisions = unique(table(inputs["clinical"], ["nct_id", "clinical_decision", "lead_sponsor", "source_snapshot"],
                             paths["clinical"].name), ["nct_id"], "clinical register")
    commercial = unique(table(inputs["commercial"], ["lead_sponsor", "sponsor_class", "commercial_decision"],
                              paths["commercial"].name), ["lead_sponsor", "sponsor_class"], "commercial register")
    identity = unique(table(inputs["identity"], ["registered_lead_sponsor", "sponsor_class", "canonical_sponsor_id",
                      "canonical_sponsor_name", "source_snapshot", "source_trial_ids", "commercial_review_required"],
                      paths["identity"].name), ["registered_lead_sponsor", "sponsor_class"], "identity map")
    followups = table(inputs["entity_followup"], ["registered_lead_sponsor", "sponsor_class", "status"],
                      paths["entity_followup"].name)
    unresolved_entities = {(r["registered_lead_sponsor"], r["sponsor_class"]) for r in followups
                           if not r["status"].startswith("RESOLVED_")}
    labels = {}
    for row in identity.values():
        ident, label = row["canonical_sponsor_id"], row["canonical_sponsor_name"]
        if not ident or not label or row["source_snapshot"] != SNAPSHOT:
            raise ValueError("An incomplete identity row or snapshot mismatch needs review.")
        if ident in labels and labels[ident] != label:
            raise ValueError("One sponsor ID has conflicting canonical names.")
        labels[ident] = label
    protocols = {}
    for study in json.loads(inputs["raw"].decode("utf-8-sig"))["studies"]:
        protocol = study["protocolSection"]
        nct = protocol["identificationModule"]["nctId"]
        if nct in protocols:
            raise ValueError(f"Duplicate trial ID in raw snapshot: {nct}")
        protocols[nct] = protocol

    trials = []
    for (nct,), decision in sorted(decisions.items()):
        value = decision["clinical_decision"]
        if value not in {"INCLUDE", "EXCLUDE", "PENDING"} or decision["source_snapshot"] != SNAPSHOT:
            raise ValueError(f"Invalid decision/snapshot for {nct}.")
        protocol = protocols[nct]
        lead = protocol["sponsorCollaboratorsModule"]["leadSponsor"]
        name, category = lead["name"], lead.get("class", "UNKNOWN")
        if decision["lead_sponsor"] != name:
            raise ValueError(f"Raw-to-register sponsor mismatch for {nct}.")
        protocol_hash = digest(json_text_with_sorted_keys(protocol).encode("utf-8"))
        if decision.get("source_protocol_sha256") and decision["source_protocol_sha256"] != protocol_hash:
            raise ValueError(f"Previously reviewed source protocol changed for {nct}.")
        key = (name, category)
        mapped = identity.get(key, {})
        commercial_value = commercial.get(key, {}).get("commercial_decision", "")
        if commercial_value not in {"", "YES", "NO", "UNSURE"}:
            raise ValueError(f"Unrecognized commercial decision for {name}.")
        basis = ("DOCUMENTED_" + commercial_value if commercial_value else
                 "REGISTRY_INDUSTRY_LABEL_ONLY" if category == "INDUSTRY" else "NO_RECORDED_COMPANY_DECISION")
        if value in {"INCLUDE", "PENDING"}:
            if not mapped or nct not in {x.strip() for x in mapped["source_trial_ids"].split("|")}:
                raise ValueError(f"{nct} is outside the documented sponsor-map scope. Review its identity first.")
            design = protocol.get("designModule", {})
            if design.get("studyType") != "INTERVENTIONAL" or not (set(design.get("phases", [])) & PHASES):
                raise ValueError(f"{nct} no longer meets the saved study-type/phase scope.")
            if commercial_value == "NO":
                raise ValueError(f"{nct} has a noncommercial lead but is not EXCLUDE. Review its decision.")
        if value == "INCLUDE" and (
            commercial_value == "UNSURE" or (not commercial_value and category != "INDUSTRY")
            or mapped.get("commercial_review_required") == "YES" or key in unresolved_entities
            or mapped.get("commercial_entity_decision") == "NO"
        ):
            raise ValueError(f"{nct} still has an unresolved/contrary commercial-lead flag.")
        status = protocol["statusModule"]
        posted = status["studyFirstPostDateStruct"]["date"]
        locations = protocol.get("contactsLocationsModule", {}).get("locations", []) or []
        countries = sorted({(loc.get("country") or "").strip() for loc in locations
                            if (loc.get("country") or "").strip()})
        without_country = sum(not (loc.get("country") or "").strip() for loc in locations)
        timing, after_completion = completion_timing(status)
        healthy = protocol.get("eligibilityModule", {}).get("healthyVolunteers")
        trials.append({
            "nct_id": nct, "title": protocol["identificationModule"].get("briefTitle", ""),
            "clinical_decision": value, "reason_code": decision.get("reason_code", ""),
            "lead_sponsor": name, "sponsor_class": category,
            "sponsor_id": mapped.get("canonical_sponsor_id", ""),
            "sponsor_name": mapped.get("canonical_sponsor_name", ""),
            "first_posted": posted, "registration_period": period_of(posted),
            "commercial_decision_recorded": commercial_value, "commercial_basis": basis,
            "countries_reported_json": json_text(countries), "reported_country_count": len(countries),
            "locations_reported": len(locations), "locations_without_country": without_country,
            "country_information_incomplete": int(not locations or without_country > 0),
            "completion_date": status.get("completionDateStruct", {}).get("date", ""),
            "completion_date_type": status.get("completionDateStruct", {}).get("type", ""),
            "registration_completion_timing": timing,
            "first_posted_after_actual_completion": after_completion,
            "healthy_volunteers_allowed": "1" if healthy is True else "0" if healthy is False else "",
            "clinical_scope_tag": decision.get("clinical_scope_tag", ""),
            "recorded_sensitivity_flags": decision.get("sensitivity_flags", ""),
            "mapping_rule": mapped.get("mapping_rule", ""),
            "mapping_case_id": mapped.get("mapping_case_id", ""),
            "mapping_action": mapped.get("mapping_action", ""),
            "source_protocol_sha256": protocol_hash, "snapshot": SNAPSHOT,
        })
    # CSV-like values in memory have the same explicit 0/1 representation.
    for row in trials:
        row["country_information_incomplete"] = str(row["country_information_incomplete"])
    pending = sorted(r["nct_id"] for r in trials if r["clinical_decision"] == "PENDING")
    if len(pending) > 8:
        raise ValueError("More than eight pending trials: prepare a tailored sensitivity design before enumeration.")
    scenario_rows, assumptions = [], []
    base = None
    for bits in itertools.product((0, 1), repeat=len(pending)):
        admitted = {nct for nct, bit in zip(pending, bits) if bit}
        scenario_id = "E" + ("".join(map(str, bits)) if bits else "0")
        rows = aggregate(trials, admitted, scenario_id)
        if not admitted:
            base = rows
        scenario_rows.extend(rows)
        assumptions.append({
            "scenario_id": scenario_id,
            "scenario_role": "RECORDED_INCLUDE_ONLY_REFERENCE" if not admitted else "HYPOTHETICAL_PENDING_ELIGIBILITY",
            "hypothetically_admitted_pending_ids_json": json_text(sorted(admitted)),
            "hypothetically_omitted_pending_ids_json": json_text(sorted(set(pending) - admitted)),
            "baseline_sponsors": len(rows), "continuing_sponsors": sum(r["continuation"] for r in rows),
            "classifiable_reach_sponsors": sum(r["international_reach"] != "" for r in rows),
            "unknown_reach_sponsors": sum(r["international_reach"] == "" for r in rows),
            "interpretation": "Hypothetical admission/omission only; actual PENDING decisions remain unresolved. "
                              "Current identity mapping fixed; these scenarios do not bound regression coefficients.",
        })
    base = base or []
    known_reach = [r for r in base if r["international_reach"] != ""]
    unknown_reach = [r for r in base if r["international_reach"] == ""]
    active = [r for r in trials if r["clinical_decision"] == "INCLUDE"]
    pending_rows = []
    for row in trials:
        if row["clinical_decision"] != "PENDING":
            continue
        same = [r for r in active if r["sponsor_id"] == row["sponsor_id"]]
        earlier = sum(r["registration_period"] == "BASELINE_2015_2019" for r in same)
        later = len(same) - earlier
        role = ("COULD_ADD_OR_CHANGE_BASELINE_PORTFOLIO" if row["registration_period"] == "BASELINE_2015_2019"
                else "COULD_CHANGE_CONTINUATION" if earlier else "FOLLOWUP_ONLY_UNDER_CURRENT_MAP")
        pending_rows.append({k: row[k] for k in ("nct_id", "lead_sponsor", "first_posted",
                            "registration_period", "clinical_decision", "commercial_basis", "sponsor_id")})
        pending_rows[-1].update({"recorded_include_baseline_trials_same_mapped_id": earlier,
                                "recorded_include_followup_trials_same_mapped_id": later,
                                "conditional_role": role,
                                "limitation": "Conditional on current provisional identity map; future alias evidence may change this role."})
    totals = dict(Counter(r["clinical_decision"] for r in trials))
    cells = Counter((r["international_reach"] or "UNKNOWN", r["continuation"]) for r in base)
    summary = {
        "method": METHOD, "snapshot": SNAPSHOT, "status": "PREPARED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "clinical_decisions": totals, "reference_sponsors": len(base),
        "reference_continuing_sponsors": sum(r["continuation"] for r in base),
        "reference_known_international_reach": len(known_reach),
        "reference_unknown_international_reach": len(unknown_reach),
        "reference_sponsors_with_any_country_gaps": sum(r["baseline_trials_with_incomplete_country_information"] > 0 for r in base),
        "reference_international_sponsors": sum(r["international_reach"] == "1" for r in base),
        "reference_single_reported_country_sponsors": sum(r["international_reach"] == "0" for r in base),
        "reference_contingency_table": [{"international_reach": key[0], "continuation": key[1], "sponsors": count}
                                        for key, count in sorted(cells.items())],
        "included_trial_registrations": len(active),
        "included_baseline_registrations": sum(r["registration_period"] == "BASELINE_2015_2019" for r in active),
        "included_followup_registrations": sum(r["registration_period"] == "FOLLOWUP_2020_2024" for r in active),
        "included_followup_only_sponsor_ids": len({r["sponsor_id"] for r in active} - {r["sponsor_id"] for r in base}),
        "pending_ids_in_bit_order": pending, "eligibility_scenarios": len(assumptions),
        "scenario_baseline_sponsors_min": min(r["baseline_sponsors"] for r in assumptions),
        "scenario_baseline_sponsors_max": max(r["baseline_sponsors"] for r in assumptions),
        "input_files": {key: {"path": str(path.relative_to(root)), "sha256": digest(inputs[key])} for key, path in paths.items()},
        "limits": ["Provisional table, not a finalized analysis cohort or fitted model.",
                   "Reference uses recorded INCLUDE decisions only; all pending records are reported and varied separately.",
                   "Blank international_reach is unknown, never automatically zero.",
                   "Country values are distinct registry-reported labels, including jurisdictions/territories; no sovereignty recoding.",
                   "Current snapshot locations and sponsor labels may reflect later record changes.",
                   "Identity alternatives and clinical-scope sensitivity analyses remain to be assessed.",
                   "Default exact-name mappings and registry INDUSTRY commercial labels are not independently verified legal identities.",
                   "Scenario assignments never overwrite actual review decisions."],
    }
    payloads = {
        "sponsor_analysis_provisional.csv": csv_bytes(base, SPONSOR_FIELDS),
        "regression_input_known_reach_provisional.csv": csv_bytes(known_reach, SPONSOR_FIELDS),
        "sponsors_unknown_reach.csv": csv_bytes(unknown_reach, SPONSOR_FIELDS),
        "trial_aggregation_audit.csv": csv_bytes(trials, TRIAL_FIELDS),
        "pending_trial_impact.csv": csv_bytes(pending_rows, PENDING_FIELDS),
        "eligibility_scenario_assumptions.csv": csv_bytes(assumptions, ASSUMPTION_FIELDS),
        "eligibility_scenario_sponsors.csv": csv_bytes(scenario_rows, SPONSOR_FIELDS),
        "sponsor_dataset_codebook.md": codebook(summary).encode("utf-8"),
    }
    if any(path.read_bytes() != inputs[key] for key, path in paths.items() if key != "raw"):
        raise RuntimeError("An input register changed during preparation. Close it and rerun this script.")
    output = processed / "23_sponsor_dataset"
    output.mkdir(parents=True, exist_ok=True)
    summary["output_sha256"] = {name: digest(value) for name, value in payloads.items()}
    manifest = output / "sponsor_dataset_manifest.json"
    write_file(manifest, (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    for name, content in payloads.items():
        write_file(output / name, content)
    summary["status"] = "COMPLETE"
    write_file(manifest, (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print("PROVISIONAL SPONSOR DATASET CREATED")
    print(f"Recorded INCLUDE trials: {len(active)}")
    print(f"Sponsors with an included 2015-2019 trial: {len(base)}")
    print(f"Sponsors with a further eligible 2020-2024 registration: {summary['reference_continuing_sponsors']}")
    print(f"International reach = 1: {summary['reference_international_sponsors']}")
    print(f"International reach = 0: {summary['reference_single_reported_country_sponsors']}")
    print(f"International reach unknown: {len(unknown_reach)}")
    print(f"Rows in provisional regression input with known reach: {len(known_reach)}")
    print(f"Pending trials retained in sensitivity audit: {len(pending)}")
    print(f"Hypothetical eligibility scenarios: {len(assumptions)}")
    print(f"Baseline sponsors across those scenarios: {summary['scenario_baseline_sponsors_min']}-{summary['scenario_baseline_sponsors_max']}")
    print(f"\nSaved to: {output}")
    print("Review decisions and sponsor mappings were not changed. Unknown geography was not set to zero.")
    print("These tables are provisional. No regression has been fitted.")


def json_text_with_sorted_keys(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_file(path, content):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(content)
    os.replace(temporary, path)


def codebook(summary):
    text = """# Provisional sponsor dataset — script 23

All files describe the frozen school snapshot. They do not establish information
available in 2019 and do not fit a model. CSVs use semicolons and UTF-8 with BOM.
These are generated reports: record manual decisions in the review registers,
not in these files. Rerunning script 23 regenerates these reports.

## Main variables

| Variable | Definition |
| --- | --- |
| sponsor_id | Internal ID from the current provisional identity map. |
| baseline_trial_count | Distinct eligible NCT registrations first posted 2015-01-01 through 2019-12-31, inclusive. |
| log1p_baseline_trial_count | Natural logarithm ln(1 + baseline_trial_count), not log base 10. |
| followup_trial_count | Distinct eligible NCT registrations first posted 2020-01-01 through 2024-12-31, inclusive. |
| continuation | 1 if followup_trial_count >= 1; otherwise 0. Zero means no such registration found under the stated scope, snapshot and identity mapping. |
| baseline_reported_country_count | Size of the country-label union across baseline trials. Zero means no country labels reported, not operation in zero countries. |
| international_reach | 1 if the baseline union contains at least two country labels; 0 for exactly one label with no flagged country gaps; blank if reach remains unknown. |
| baseline_trials_with_incomplete_country_information | Baseline trials with no reported locations or at least one reported location lacking a country. |
| baseline_trials_posted_after_actual_completion | Baseline trials whose First Posted date is definitely after actual completion in this snapshot. |
| baseline_trials_with_uncertain_completion_timing | Baseline trials with estimated/missing completion or insufficient date precision for the after-completion comparison. |

Every sponsor row has at least one baseline registration under its scenario.
Later-only sponsors remain in the trial audit but are outside this baseline cohort.
Countries are combined across the whole earlier portfolio: two single-country
trials in different countries establish reach of at least two. Later locations
are never used to construct the baseline variable. The source location lists
may themselves have been updated after the trial's first posting.

Country labels are used as reported by ClinicalTrials.gov, including separate
jurisdictions/territories; they are not claimed to be a sovereign-state coding.
No country spellings are silently merged. Any alternative geographic-unit coding
must be recorded separately and its effect on the binary variable assessed.

__ANY_GAPS__ reference sponsors have some flagged baseline geography gaps;
__KNOWN_WITH_GAPS__ already have at least two observed country labels and therefore
still have classifiable reach = 1. The other __UNKNOWN__ have unknown binary reach. Classifiable
reach is not a claim that every location is completely reported. The __KNOWN__-row
known-reach file retains sponsors with classifiable 0/1 reach; it is not a claim
that excluding the unknown-reach sponsors is statistically harmless. Missing-geography
sensitivity remains required before final interpretation.

## Files and scenarios

- sponsor_analysis_provisional.csv: reference cohort using recorded INCLUDE trials only; all unknown reach values retained.
- regression_input_known_reach_provisional.csv: reference rows with classifiable reach, for a provisional regression.
- sponsors_unknown_reach.csv: reference rows with unknown reach, including source trial IDs.
- trial_aggregation_audit.csv: every clinical-register row, including EXCLUDE and PENDING; dates, source country information, identity rules and protocol hashes remain traceable.
- pending_trial_impact.csv: unresolved trials and their conditional role under the current mapping.
- eligibility_scenario_assumptions.csv: explicitly hypothetical admission/omission assignments for each PENDING trial, with cohort counts.
- eligibility_scenario_sponsors.csv: sponsor tables recomputed for every assignment, including the reference assignment.
- sponsor_dataset_manifest.json: inputs, hashes, counts, completion status and limitations.

Scenario IDs encode pending-trial decisions in the NCT order saved in the manifest.
For the __PENDING_COUNT__ pending IDs in this run, __REFERENCE_SCENARIO__ is the recorded-INCLUDE-only reference;
__ALL_ADMITTED_SCENARIO__ hypothetically admits all pending records. Actual decisions stay PENDING in every
source/audit file. Both baseline cohort membership and all model variables are
recomputed for each assignment. These scenarios hold sponsor identities fixed;
they do not resolve the uncertain Bial/Yiling relationships or exhaust possible
identity corrections. They are not mathematical bounds on model coefficients.
Each scenario is a separate hypothetical dataset. Repeated sponsors across
scenarios do not represent additional independent observations for one model.

The current map's default exact-name rows remain provisional. Distinct registered
entities are not automatically merged with current parents. Name changes,
cross-register identity inferences and Axovant/Sio corporate continuity retain
their different evidence bases for later identity-sensitivity checks.

The source INDUSTRY label is distinguished from documented commercial decisions.
A contradictory NO/UNSURE or open commercial flag on an INCLUDE trial blocks the
build. The excluded Hope foundation remains traceable in the audit and identity
map. Clinical-scope sensitivity flags are carried from the decision register;
their presence/absence is not a new complete independent clinical review.

First Posted defines periods. Trial updates are not new registrations. Actual
completion dates recorded only by month/year are treated as intervals, without
inventing a completion day. The registration/completion comparison is a snapshot
description and is not a treatment-start measure.
"""
    return (text.replace("__ANY_GAPS__", str(summary["reference_sponsors_with_any_country_gaps"]))
            .replace("__KNOWN_WITH_GAPS__", str(summary["reference_sponsors_with_any_country_gaps"]
                                               - summary["reference_unknown_international_reach"]))
            .replace("__UNKNOWN__", str(summary["reference_unknown_international_reach"]))
            .replace("__KNOWN__", str(summary["reference_known_international_reach"]))
            .replace("__PENDING_COUNT__", str(len(summary["pending_ids_in_bit_order"])))
            .replace("__REFERENCE_SCENARIO__", "E" + ("0" * len(summary["pending_ids_in_bit_order"]) or "0"))
            .replace("__ALL_ADMITTED_SCENARIO__", "E" + ("1" * len(summary["pending_ids_in_bit_order"]) or "0")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent)
    try:
        main(parser.parse_args().project_dir)
    except PermissionError:
        print("Stopped: close the generated CSV files in Excel or other programs, then rerun this script.")
        sys.exit(1)
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        print(f"Stopped: {error}")
        sys.exit(1)
