"""Assemble a provisional research results pack from completed stages 23-25.

Run: python 26_prepare_research_results_report.py
Uses only Python's standard library; no models are refitted and no review
decisions are changed. The HTML report is self-contained and opens in a browser.
"""

import argparse
import csv
import hashlib
import html
import io
import json
import math
import os
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

SNAPSHOT = "parkinsons_research_20261121T200122_094848Z"
METHOD = "PROVISIONAL_RESEARCH_REPORT26_V1"


def sha(value):
    return hashlib.sha256(value).hexdigest()


def file_sha(path):
    result = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def read_table(value, required, label):
    reader = csv.DictReader(io.StringIO(value.decode("utf-8-sig"), newline=""), delimiter=";")
    if not set(required).issubset(reader.fieldnames or []):
        raise ValueError(f"Required columns missing from {label}.")
    rows = list(reader)
    if any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError(f"Malformed CSV rows in {label} need review.")
    return rows


def csv_bytes(rows, fields=None):
    fields = fields or list(rows[0])
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def relative_path(value):
    path = Path(value.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts or not path.parts or path.parts[0] != "data":
        raise ValueError("Unexpected upstream path in a report manifest.")
    return path


def checked_pack(folder, manifest_name, expected_method):
    manifest_bytes = (folder / manifest_name).read_bytes()
    manifest = json.loads(manifest_bytes)
    if (manifest.get("status"), manifest.get("method"), manifest.get("snapshot")) != (
            "COMPLETE", expected_method, SNAPSHOT):
        raise ValueError(f"{manifest_name} is incomplete or has an unexpected method/snapshot.")
    files = {}
    for name, expected in manifest["output_sha256"].items():
        if Path(name).name != name or "/" in name or "\\" in name:
            raise ValueError("Unexpected output filename in a report manifest.")
        content = (folder / name).read_bytes()
        if sha(content) != expected:
            raise ValueError(f"{name} changed after its analysis stage. Review the change before reporting.")
        files[name] = content
    return manifest, files, sha(manifest_bytes)


def unique(rows, key, label):
    indexed = {}
    for row in rows:
        value = row[key]
        if not value or value in indexed:
            raise ValueError(f"Blank/duplicate {key} in {label}.")
        indexed[value] = row
    return indexed


def number(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("A reported numeric estimate is not finite.")
    return result


def f(value, digits=3):
    return f"{number(value):.{digits}f}"


def pvalue(value):
    return "<0.001" if number(value) < 0.001 else f(value)


def esc(value):
    return html.escape(str(value), quote=True)


def html_table(headers, rows):
    head = "".join(f"<th scope='col'>{esc(x)}</th>" for x in headers)
    body = "".join("<tr>" + "".join(f"<td>{esc(x)}</td>" for x in row) + "</tr>" for row in rows)
    return f"<div class='table-wrap'><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>"


def write_file(path, value):
    stage = path.with_suffix(path.suffix + ".tmp")
    stage.write_bytes(value)
    os.replace(stage, path)


def load_results(root):
    processed = root / "data" / "processed" / SNAPSHOT
    d, dfiles, dh = checked_pack(processed / "23_sponsor_dataset", "sponsor_dataset_manifest.json",
                                "PROVISIONAL_SPONSOR_DATASET23_V1")
    m, mfiles, mh = checked_pack(processed / "24_logistic_regression", "regression24_manifest.json",
                                "PROVISIONAL_SPONSOR_LOGIT24_V1")
    c, cfiles, ch = checked_pack(processed / "25_identity_volume_checks", "robustness25_manifest.json",
                                "EXPLORATORY_IDENTITY_VOLUME_CHECKS25_V1")
    if m["input_dataset_manifest_sha256"] != dh or c["input_dataset_manifest_sha256"] != dh or c["input_regression24_manifest_sha256"] != mh:
        raise ValueError("Stages 23-25 do not describe the same dataset/model. Rebuild the affected stages first.")
    for item in d["input_files"].values():
        if file_sha(root / relative_path(item["path"])) != item["sha256"]:
            raise ValueError("A source/register changed after script 23. Rebuild the analysis before this report.")
    case_path = root / "data" / "review" / SNAPSHOT / "sponsor_identity_cases.csv"
    if file_sha(case_path) != c["input_identity_cases_sha256"]:
        raise ValueError("The identity case register changed after script 25.")
    base = read_table(dfiles["sponsor_analysis_provisional.csv"], ["sponsor_id", "continuation", "international_reach"], "sponsor table")
    audit = read_table(dfiles["trial_aggregation_audit.csv"], ["nct_id", "clinical_decision", "sponsor_id"], "trial audit")
    pending = read_table(dfiles["pending_trial_impact.csv"], ["nct_id", "lead_sponsor", "first_posted", "clinical_decision"], "pending trial report")
    unknown = read_table(dfiles["sponsors_unknown_reach.csv"], ["sponsor_id", "sponsor_name", "baseline_trial_ids_json"], "unknown reach report")
    coefficients = read_table(mfiles["reference_coefficients.csv"], ["term", "odds_ratio", "or_ci95_low", "or_ci95_high", "wald_p_value"], "model coefficients")
    terms = unique(coefficients, "term", "coefficient table")
    if set(terms) != {"intercept", "international_reach", "log1p_baseline_trial_count"}:
        raise ValueError("The main model's predictors differ from this report template.")
    probabilities = read_table(mfiles["reference_probability_contrast.csv"], ["difference", "ci95_low", "ci95_high"], "probability contrast")
    if len(probabilities) != 1:
        raise ValueError("Expected one reference probability contrast.")
    unique(base, "sponsor_id", "reference sponsor table")
    unique(audit, "nct_id", "trial audit")
    active = [r for r in audit if r["clinical_decision"] == "INCLUDE"]
    known = [r for r in base if r["international_reach"] in {"0", "1"}]
    counts = Counter(r["clinical_decision"] for r in audit)
    if dict(counts) != d["clinical_decisions"] or len(base) != d["reference_sponsors"]:
        raise ValueError("The report's source counts do not reconcile with the dataset manifest.")
    if (len(known), sum(int(r["continuation"]) for r in known)) != (m["reference_model"]["sponsors"], m["reference_model"]["continuing"]):
        raise ValueError("The main model and sponsor table have inconsistent sample counts.")
    if {r["nct_id"] for r in pending} != {r["nct_id"] for r in audit if r["clinical_decision"] == "PENDING"}:
        raise ValueError("The pending-trial list does not match the actual review decisions.")
    if any(r["international_reach"] != "" for r in unknown) or len(unknown) + len(known) != len(base):
        raise ValueError("The unknown-reach and known-reach subsets do not reconcile.")
    if {r["sponsor_id"] for r in unknown} != {r["sponsor_id"] for r in base if r["international_reach"] == ""}:
        raise ValueError("Unknown-reach sponsor IDs differ between the source reports.")
    return {"data": d, "model": m, "checks": c, "data_files": dfiles, "model_files": mfiles,
            "check_files": cfiles, "base": base, "audit": audit, "pending": pending,
            "unknown": unknown, "coefficients": coefficients, "terms": terms,
            "probability": probabilities[0], "active": active, "known": known,
            "manifest_hashes": {"23": dh, "24": mh, "25": ch}, "case_hash": file_sha(case_path)}


def selection_flow(root, results):
    d = results["data"]
    path = root / "data" / "processed" / SNAPSHOT / "trial_screening_audit.csv"
    screen_bytes = path.read_bytes()
    screen = read_table(screen_bytes, ["nct_id", "screen_status"], "initial structural screening")
    indexed = unique(screen, "nct_id", "initial structural screening")
    if any(r["screen_status"] not in {"PASS_INITIAL_SCREEN", "REVIEW_REQUIRED", "DOES_NOT_PASS_INITIAL_SCREEN"} for r in screen):
        raise ValueError("An initial screening label needs review.")
    raw_path = root / relative_path(d["input_files"]["raw"]["path"])
    studies = json.loads(raw_path.read_text(encoding="utf-8-sig"))["studies"]
    raw = {}
    for study in studies:
        protocol = study["protocolSection"]
        nct = protocol["identificationModule"]["nctId"]
        if nct in raw:
            raise ValueError("Duplicate raw trial IDs need review.")
        raw[nct] = protocol
    if set(raw) != set(indexed):
        raise ValueError("The broad screening audit no longer matches the frozen raw extract.")
    retained = {r["nct_id"] for r in screen if r["screen_status"] != "DOES_NOT_PASS_INITIAL_SCREEN"}
    clinical_ids = {r["nct_id"] for r in results["audit"]}
    if not clinical_ids.issubset(retained):
        raise ValueError("Clinical-register IDs fall outside the retained initial-screen set.")
    set_aside = retained - clinical_ids
    commercial_path = root / relative_path(d["input_files"]["commercial"]["path"])
    commercial_rows = read_table(commercial_path.read_bytes(), ["lead_sponsor", "sponsor_class", "commercial_decision"], "commercial register")
    commercial = {(r["lead_sponsor"], r["sponsor_class"]): r["commercial_decision"] for r in commercial_rows}
    if len(commercial) != len(commercial_rows):
        raise ValueError("Duplicate commercial-decision keys need review.")
    for nct in set_aside:
        lead = raw[nct]["sponsorCollaboratorsModule"]["leadSponsor"]
        if commercial.get((lead["name"], lead.get("class", "UNKNOWN"))) != "NO":
            raise ValueError("A previously set-aside sponsor is no longer classified NO. Recheck cohort preparation.")
    clinical_path = root / relative_path(d["input_files"]["clinical"]["path"])
    clinical_rows = read_table(clinical_path.read_bytes(), ["nct_id", "clinical_decision"], "current clinical register")
    clinical = unique(clinical_rows, "nct_id", "current clinical register")
    if set(clinical) != clinical_ids or any(clinical[r["nct_id"]]["clinical_decision"] != r["clinical_decision"] for r in results["audit"]):
        raise ValueError("The trial audit does not match the current clinical decisions.")
    counts = Counter(r["clinical_decision"] for r in results["audit"])
    active_ids = {r["sponsor_id"] for r in results["active"]}
    cohort_ids = {r["sponsor_id"] for r in results["base"]}
    if len(active_ids - cohort_ids) != d["included_followup_only_sponsor_ids"]:
        raise ValueError("Later-only sponsor counts do not reconcile.")
    stages = [
        ("RAW", "Broad registry records downloaded", len(raw), "trial registrations", ""),
        ("SCREEN_NOT_ADVANCED", "Not advanced by initial structural screen", len(raw) - len(retained), "trial registrations", "RAW"),
        ("SCREEN_RETAINED", "Advanced for relevance/sponsor review", len(retained), "trial registrations", "RAW"),
        ("SET_ASIDE", "Noncommercial lead: set aside before focused review", len(set_aside), "trial registrations", "SCREEN_RETAINED"),
        ("CLINICAL_REGISTER", "Focused clinical decision register", len(clinical_ids), "trial registrations", "SCREEN_RETAINED"),
        ("INCLUDE", "Recorded INCLUDE", counts["INCLUDE"], "trial registrations", "CLINICAL_REGISTER"),
        ("EXCLUDE", "Recorded EXCLUDE", counts["EXCLUDE"], "trial registrations", "CLINICAL_REGISTER"),
        ("PENDING", "Actual PENDING decisions", counts["PENDING"], "trial registrations", "CLINICAL_REGISTER"),
        ("MAPPED_INCLUDED_SPONSORS", "Mapped sponsors among included registrations", len(active_ids), "provisional sponsor IDs", "INCLUDE"),
        ("LATER_ONLY_SPONSORS", "Later-only sponsors outside the baseline cohort", len(active_ids - cohort_ids), "provisional sponsor IDs", "MAPPED_INCLUDED_SPONSORS"),
        ("BASELINE_SPONSORS", "Sponsors with at least one included 2015-2019 record", len(cohort_ids), "provisional sponsor IDs", "MAPPED_INCLUDED_SPONSORS"),
        ("UNKNOWN_REACH", "Baseline sponsors with unknown reach", len(results["unknown"]), "provisional sponsor IDs", "BASELINE_SPONSORS"),
        ("REFERENCE_MODEL", "Sponsors in the provisional main model", len(results["known"]), "provisional sponsor IDs", "BASELINE_SPONSORS"),
    ]
    return [{"stage": a, "description": b, "count": c, "unit": u, "parent_stage": parent}
            for a, b, c, u, parent in stages], path, sha(screen_bytes)


def sensitivity_summary(results):
    groups = [
        ("Eligibility/geography scenarios", results["model_files"]["eligibility_geography_sensitivity.csv"],
         "international_reach_odds_ratio", "international_reach_or_ci95_low", "international_reach_or_ci95_high",
         "Separate hypothetical eligibility/geography assignments with the current map fixed."),
        ("Leave-one-sponsor-out influence checks", results["model_files"]["leave_one_sponsor_out.csv"],
         "reach_odds_ratio_without_sponsor", None, None,
         "Each removes one sponsor for a coefficient-influence check; no held-out predictions are evaluated."),
        ("Sponsor identity variants", results["check_files"]["identity_sensitivity_results.csv"],
         "reach_odds_ratio", "reach_or_ci95_low", "reach_or_ci95_high",
         "Some assignments are hypothetical or change the analysis unit; not new legal-identity decisions."),
        ("Volume forms and shared-range refit", results["check_files"]["volume_and_support_results.csv"],
         "reach_odds_ratio", "reach_or_ci95_low", "reach_or_ci95_high",
         "Four same-sample forms plus a smaller-population refit; no automatic ranking across different samples."),
    ]
    rows = []
    for label, content, estimate, low, high, note in groups:
        entries = read_table(content, ["fit_status", estimate], label)
        successful = [r for r in entries if r["fit_status"] == "OK"]
        values = [number(r[estimate]) for r in successful]
        ci_count = sum(number(r[low]) <= 1 <= number(r[high]) for r in successful) if low else ""
        rows.append({"check_group": label, "attempts": len(entries), "successful": len(successful),
                     "failed": len(entries) - len(successful), "smallest_point_estimate": min(values) if values else "",
                     "largest_point_estimate": max(values) if values else "",
                     "successful_intervals_including_one": ci_count,
                     "interpretation": note + " Point-estimate ranges are not confidence intervals or mathematical bounds."})
    expected = [(results["model"]["sensitivity_fits_attempted"], results["model"]["sensitivity_fits_successful"]),
                (results["model"]["leave_one_out_attempted"], results["model"]["leave_one_out_successful"]),
                (results["checks"]["identity_fit_attempts"], results["checks"]["identity_fit_successes"]),
                (results["checks"]["volume_support_fit_attempts"], results["checks"]["volume_support_fit_successes"])]
    if any((r["attempts"], r["successful"]) != pair for r, pair in zip(rows, expected)):
        raise ValueError("Sensitivity fit counts do not match their manifests.")
    return rows


def remaining_review(results):
    rows = []
    for r in results["pending"]:
        rows.append({"review_type": "TRIAL_ELIGIBILITY", "record_id": r["nct_id"], "name": r["lead_sponsor"],
                     "status": "PENDING", "detail": r.get("conditional_role", "Unresolved eligibility/identity"),
                     "source_ids_json": json.dumps([r["nct_id"]]),
                     "next_action": "Verify the study-specific clinical/sponsor question or retain it explicitly in the documented sensitivity framework."})
    for r in results["unknown"]:
        rows.append({"review_type": "BASELINE_GEOGRAPHY", "record_id": r["sponsor_id"], "name": r["sponsor_name"],
                     "status": "UNKNOWN_REACH", "detail": r["baseline_country_information_status"],
                     "source_ids_json": r["baseline_trial_ids_json"],
                     "next_action": "Inspect the saved location records and document any added historical evidence; retain unknown if unresolved."})
    tasks = [
        ("INDEPENDENT_SOURCE_CHECK", "Included/excluded record verification", "Check a documented sample of source records and sponsor decisions, including the foundation correction."),
        ("CLINICAL_SCOPE", "Scope and late-registration sensitivity", "Review the broad treatment-development scope, healthy/mixed populations, extensions and post-completion registrations before final interpretation."),
        ("IDENTITY_ASSUMPTIONS", "Provisional entity conventions", "Document default exact-name identities, unresolved Bial/Yiling cases and the distinction between registered entities and static family/group scenarios."),
        ("PAPER_COMPLETION", "Literature and disclosure", "Complete at least five verified academic sources and the course-required authorship/LLM disclosures; independently verify the proposed error example."),
    ]
    rows.extend({"review_type": kind, "record_id": "", "name": title, "status": "TO_DOCUMENT",
                 "detail": "Remaining paper/review task; this generated checklist is not a decision register.",
                 "source_ids_json": "[]", "next_action": action} for kind, title, action in tasks)
    return rows


def results_draft(results):
    d, m, c = results["data"], results["model"], results["checks"]
    reach, contrast = results["terms"]["international_reach"], results["probability"]
    comparisons = {r["comparison"]: r for r in m["model_comparisons"]}
    null = comparisons["FULL_VS_INTERCEPT_ONLY"]
    volume = comparisons["FULL_VS_EARLIER_VOLUME_ONLY"]
    return (
        "# Provisional results paragraph — student review required\n\n"
        "This draft reports the current downloaded snapshot and recorded decisions. "
        "It does not certify independent source review or replace the student's interpretation.\n\n"
        f"The reviewed dataset contained {d['included_trial_registrations']} included trial registrations. "
        f"Under the current sponsor mapping, {d['reference_sponsors']} sponsors had at least one included "
        f"registration first posted during 2015–2019; {d['reference_continuing_sponsors']} had another "
        f"included registration first posted during 2020–2024. International reach was unknown for "
        f"{d['reference_unknown_international_reach']} baseline sponsors. The provisional logistic "
        f"regression therefore used {m['reference_model']['sponsors']} sponsors with classifiable reach, "
        f"including {m['reference_model']['continuing']} with continued registration activity.\n\n"
        "Adjusting for the natural logarithm of one plus earlier trial count, the odds ratio for "
        f"international reach was {f(reach['odds_ratio'])} (95% Wald confidence interval "
        f"{f(reach['or_ci95_low'])}–{f(reach['or_ci95_high'])}; p = {pvalue(reach['wald_p_value'])}). "
        f"The average adjusted probability difference was {100 * number(contrast['difference']):.2f} "
        f"percentage points (95% delta-method interval {100 * number(contrast['ci95_low']):.2f} to "
        f"{100 * number(contrast['ci95_high']):.2f}). The estimate was imprecise and compatible with "
        "materially lower or higher odds of continuation. The current model does not clearly support "
        "the prespecified positive association hypothesis.\n\n"
        f"The likelihood-ratio comparison with the intercept-only benchmark gave "
        f"LR = {f(null['likelihood_ratio_statistic'])} on {null['degrees_of_freedom']} degrees of freedom "
        f"(p = {pvalue(null['p_value'])}). Adding international reach to the volume-only model gave "
        f"LR = {f(volume['likelihood_ratio_statistic'])} on {volume['degrees_of_freedom']} degree of freedom "
        f"(p = {pvalue(volume['p_value'])}). These are same-sample likelihood comparisons.\n\n"
        f"All {m['sensitivity_fits_attempted']} eligibility/geography fits and "
        f"{m['leave_one_out_attempted']} leave-one-sponsor-out influence fits completed. Exploratory "
        f"checks included {c['identity_fit_attempts']} identity variants and "
        f"{c['volume_support_fit_attempts']} volume/support models. These checks use different "
        "assumptions, and some change the sponsor unit or population; they are reported separately "
        "rather than used to select a preferred result.\n\n"
        "The findings describe additional eligible registrations in this registry and period. "
        "They remain provisional because of unresolved eligibility/geography, broad clinical-scope "
        "decisions, default sponsor identities and possible later record updates. Model intervals "
        "condition on the chosen sample, mapping and specification. Commercial demand, sample "
        "availability and willingness to pay remain separate questions for subsequent NeuroSensia work.\n"
    )


def error_example(root, results):
    item = results["data"]["input_files"].get("correction22_log")
    if not item:
        return "# LLM-use example\n\nThe correction-22 log is unavailable. Verify the original output and source evidence before documenting an example.\n"
    log = json.loads((root / relative_path(item["path"])).read_bytes())
    if log.get("status") != "COMPLETE":
        raise ValueError("The foundation correction audit is incomplete.")
    lines = ["# Candidate LLM-use example — independently verify before submission", "",
             "The proposal requires an example of an incorrect, unverifiable or misleading model output. "
             "The following candidate is traceable to preserved generated decisions and their correction. "
             "The student must inspect the linked source material and describe their own verification.", "",
             "## Earlier output and correction", ""]
    for change in log.get("trial_corrections", []):
        old, new = change["before"], change["after"]
        lines += [f"### {change['nct_id']}", "",
                  f"Registered lead: {old['lead_sponsor']}", "",
                  f"Earlier decision: {old['clinical_decision']} / {old['decision_method']}", "",
                  "Earlier generated rationale:", "", "> " + old.get("decision_notes", "").replace("\n", "\n> "), "",
                  f"Corrected decision: {new['clinical_decision']} / {new['reason_code']}", ""]
    lines += ["## Why the earlier interpretation was misleading", "",
              "The original generated rule used the registry INDUSTRY category as a commercial-lead "
              "indicator and treated that check as resolved. Matched first-party evidence identifies "
              "the registered foundation as nonprofit. The reviewed cohort requires commercial leads. "
              "The correction therefore concerns sponsor type while retaining the original registry label "
              "and Parkinson treatment evidence. The foundation is not replaced with the separately named LLC.", "",
              "## Source locations recorded in the audit", ""]
    for source in log.get("sources", []):
        url = source.get("url", "")
        if url.startswith("https://"):
            lines.append(f"- {url} (recorded access: {source.get('accessed_on', 'unknown')}; {source.get('access_mode', '')})")
    lines += ["", "Record what you checked, when you checked it and how the evidence changed the decision. "
              "The access dates above describe the recorded assisted review, not an assertion that "
              "you independently verified the material on those dates. The saved correction log contains "
              "the previous rows, corrected rows and backup hashes. Complete the course's authorship "
              "and LLM-use statements using your actual contributions and usage; no certification is generated here.", ""]
    return "\n".join(lines)


def report_html(results, flow, checks, review, generated):
    d, m, c = results["data"], results["model"], results["checks"]
    reach, contrast = results["terms"]["international_reach"], results["probability"]
    coefficient_rows = []
    labels = {"intercept": "Intercept", "international_reach": "International reach: ≥2 versus one reported country",
              "log1p_baseline_trial_count": "Earlier volume: +1 unit in ln(1 + trial count)"}
    for row in results["coefficients"]:
        intercept = row["term"] == "intercept"
        coefficient_rows.append([labels[row["term"]], f(row["log_odds_coefficient"]), f(row["standard_error"]),
            "—" if intercept else f(row["odds_ratio"]),
            "—" if intercept else f"{f(row['or_ci95_low'])}–{f(row['or_ci95_high'])}", pvalue(row["wald_p_value"])])
    check_rows = [[r["check_group"], f"{r['successful']}/{r['attempts']}",
                  "—" if r["smallest_point_estimate"] == "" else f"{f(r['smallest_point_estimate'])}–{f(r['largest_point_estimate'])}",
                  "Not stored for these refits" if r["successful_intervals_including_one"] == "" else
                  f"{r['successful_intervals_including_one']}/{r['successful']}"] for r in checks]
    pending_rows = [[r["nct_id"], r["lead_sponsor"], r["first_posted"], r["clinical_decision"]] for r in results["pending"]]
    geography_labels = {"NO_COUNTRIES_REPORTED": "No countries reported",
                        "PARTIAL_COUNTRY_INFORMATION": "Some country information missing"}
    unknown_rows = [[r["sponsor_name"], r["baseline_trial_count"], r["baseline_reported_country_count"],
                     geography_labels.get(r["baseline_country_information_status"],
                                          r["baseline_country_information_status"].replace("_", " ").title())]
                    for r in results["unknown"]]
    benchmark = read_table(results["model_files"]["model_comparison.csv"], ["model", "aic", "log_likelihood"], "benchmarks")
    benchmark_rows = [[r["model"].replace("_", " ").title(), r["sponsors"], f(r["log_likelihood"]), f(r["aic"])] for r in benchmark]
    comparison_rows = [[r["comparison"].replace("_", " ").title(), f(r["likelihood_ratio_statistic"]),
                        r["degrees_of_freedom"], pvalue(r["p_value"])] for r in m["model_comparisons"]]
    active = results["active"]
    late = sum(r["first_posted_after_actual_completion"] == "1" for r in active)
    uncertain_timing = sum(r["first_posted_after_actual_completion"] == "" for r in active)
    chart = html.escape(results["check_files"]["robustness_comparison.html"].decode("utf-8"), quote=True)
    draft = results_draft(results).split("\n\n")[2:]
    process_tasks = [r for r in review if r["status"] == "TO_DOCUMENT"]
    cards = [("Baseline sponsors", d["reference_sponsors"]), ("Main-model sponsors", m["reference_model"]["sponsors"]),
             ("Continuers in main model", m["reference_model"]["continuing"]),
             ("Unknown baseline reach", d["reference_unknown_international_reach"])]
    # All dynamic source text is escaped; the figure is embedded, with no scripts
    # or external resources required to display this report.
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Provisional Parkinson trial research results</title>
<style>
:root{{--ink:#182b3b;--muted:#526575;--blue:#1c5578;--border:#d9e2e8;--paper:#fff;--bg:#f3f6f8;--soft:#eaf3f8}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 system-ui,-apple-system,Segoe UI,sans-serif}}
main{{max-width:1120px;margin:32px auto;padding:42px 52px;background:var(--paper);border:1px solid var(--border);border-radius:12px}}
h1{{font-size:clamp(26px,4vw,40px);line-height:1.17;max-width:900px;margin:12px 0 20px}}h2{{font-size:24px;margin:36px 0 12px}}h3{{font-size:18px;margin:24px 0 10px}}
p{{margin:10px 0 16px}}a{{color:var(--blue)}}nav{{display:flex;gap:22px;flex-wrap:wrap;border-block:1px solid var(--border);padding:12px 0;margin:24px 0}}
.eyebrow{{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--blue);font-weight:700}}.muted,.note{{color:var(--muted)}}.note{{font-size:14px}}
.badge{{display:inline-block;padding:3px 10px;border-radius:6px;background:#fff2d8;color:#6c4a05;font-weight:650;font-size:13px}}
.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:22px 0}}.card{{padding:16px;background:var(--soft);border-radius:8px}}.card b{{display:block;font-size:30px;line-height:1.1;margin-bottom:6px}}.card span{{font-size:14px;color:var(--muted)}}
.finding{{border-left:5px solid var(--blue);padding:16px 22px;background:#f0f6fa;margin:24px 0}}.finding .number{{font-size:32px;font-weight:750;line-height:1.2}}.finding p:last-child{{margin-bottom:0}}
.table-wrap{{overflow-x:auto;margin:12px 0 18px}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{padding:10px 12px;border-bottom:1px solid var(--border);text-align:left;vertical-align:top}}th{{background:#edf3f7;font-weight:650}}tr:last-child td{{border-bottom:0}}td:first-child{{min-width:170px}}
figure{{margin:18px 0}}img{{max-width:100%;height:auto;display:block}}figcaption{{color:var(--muted);font-size:14px;margin-top:8px}}
.draft{{padding:18px 22px;background:#f7f8fa;border:1px solid var(--border);border-radius:8px}}code{{font-size:.88em;overflow-wrap:anywhere}}li{{margin:8px 0}}footer{{margin-top:36px;padding-top:18px;border-top:1px solid var(--border);font-size:13px;color:var(--muted)}}
@media(max-width:700px){{main{{margin:0;padding:24px 18px;border-radius:0}}.cards{{grid-template-columns:repeat(2,1fr)}}th,td{{padding:8px}}}}
@media print{{body{{background:white;font-size:11pt}}main{{margin:0;padding:0;border:0;max-width:none}}nav{{display:none}}.finding,.cards,figure{{break-inside:avoid}}h2,h3{{break-after:avoid}}a{{text-decoration:none}}}}
</style></head><body><main>
<header><div class="eyebrow">Research results draft · MATH60033A</div><h1>International reach and continued Parkinson trial registration</h1>
<span class="badge">Provisional — source and scope review remains open</span>
<p class="muted">Prepared for Geneviève De Serres · {esc(generated)}<br>Frozen snapshot: <code>{esc(SNAPSHOT)}</code></p></header>
<nav aria-label="Report sections"><a href="#results">Main result</a><a href="#selection">Dataset</a><a href="#checks">Sensitivity checks</a><a href="#review">Remaining review</a><a href="#draft">Draft paragraph</a></nav>
<div class="cards">{''.join(f'<div class="card"><b>{esc(value)}</b><span>{esc(label)}</span></div>' for label,value in cards)}</div>
<section id="results"><h2>Main result</h2><div class="finding"><div class="number">Adjusted odds ratio {f(reach['odds_ratio'])}</div>
<p>95% Wald confidence interval: <b>{f(reach['or_ci95_low'])}–{f(reach['or_ci95_high'])}</b>; p = {pvalue(reach['wald_p_value'])}.</p>
<p>The point estimate is close to equal modeled odds after accounting for earlier trial volume. The interval is wide and compatible with materially lower or higher odds. The current provisional model does not clearly support the positive association hypothesis.</p></div>
<p>The average adjusted probability difference is <b>{100*number(contrast['difference']):.2f} percentage points</b>, with a 95% delta-method interval of {100*number(contrast['ci95_low']):.2f} to {100*number(contrast['ci95_high']):.2f} percentage points.</p>
<p>Continuation means another eligible registration first posted during 2020–2024. International reach means at least two reported country labels across the sponsor’s 2015–2019 portfolio. The model adjusts for the natural logarithm of one plus earlier trial count.</p>
{html_table(['Term','Log-odds coefficient','Standard error','Adjusted OR','95% OR interval','Wald p'],coefficient_rows)}
<p class="note">The volume OR is per one-unit increase in ln(1 + trial count), rather than per additional trial. The intercept’s exponent is an odds level, so its OR cells are left blank. Intervals condition on the chosen sample, mapping and model assumptions.</p>
<h3>Same-sample benchmarks</h3>{html_table(['Model','Sponsors','Log likelihood','AIC'],benchmark_rows)}
{html_table(['Nested likelihood comparison','LR statistic','Degrees of freedom','p value'],comparison_rows)}
<p class="note">These describe in-sample fit. They are separate from validated predictive performance; the original model remains the reference.</p></section>
<section id="selection"><h2>How the dataset was assembled</h2>
<p>The download was a broad registry search. Initial structural screening was followed by relevance, treatment and commercial-lead review. Counts below describe successive stages and are not meant to be added together.</p>
{html_table(['Stage','Count','Unit'],[[r['description'],r['count'],r['unit']] for r in flow])}
<p>Of the {d['reference_sponsors']} baseline sponsors, {d['reference_continuing_sponsors']} had a further included registration. The classifiable-reach model contains {m['reference_model']['continuing']} continuers among {m['reference_model']['sponsors']} sponsors. The number of continuers with unknown reach is {d['reference_continuing_sponsors'] - m['reference_model']['continuing']}.</p>
<p class="note">Country values are registry-reported labels, including separately recorded jurisdictions. The snapshot’s locations and sponsor names may reflect later record changes. First Posted defines the windows, regardless of trial start or completion date. Among the included registrations, {late} are definitely first posted after their recorded actual completion; completion timing is unresolved for {uncertain_timing}. These timing flags do not establish when research investment began.</p></section>
<section id="checks"><h2>What the completed checks show</h2>
{html_table(['Check group','Successful fits','Range of OR point estimates','95% intervals including 1'],check_rows)}
<p class="note">Point-estimate ranges are not confidence intervals or mathematical bounds. Successful fits establish that the numerical procedure completed, not that the assumptions or source decisions are correct. The leave-one-out file stores coefficient-influence estimates rather than confidence intervals or held-out predictions.</p>
<figure><iframe title="Adjusted international-reach odds ratios and 95 percent intervals" srcdoc="{chart}" style="width:100%;height:830px;border:0"></iframe>
<figcaption>The reference is displayed once. Some identity choices change the sponsor unit or outcome, and the shared-range refit changes the population. Each row is a separate exploratory fit.</figcaption></figure>
<p>The shared-range refit uses {c['shared_range_model_sponsors']} sponsors with earlier trial counts in the observed range {esc(c['shared_volume_range'][0])}–{esc(c['shared_volume_range'][1])}. The {c['shared_range_excluded_sponsors']} outside-range sponsors remain in the original model. The range alone does not guarantee dense covariate support.</p></section>
<section id="review"><h2>Remaining review questions</h2><h3>Actual PENDING trials</h3>
{html_table(['Trial ID','Registered lead','First Posted','Decision'],pending_rows)}
<p class="note">The completed sensitivity assignments do not turn these PENDING decisions into factual inclusions or exclusions.</p>
<h3>Baseline sponsors with unknown reach</h3>{html_table(['Sponsor','Earlier trials','Reported country labels','Information status'],unknown_rows)}
<h3>Before final paper reporting</h3><ul>{''.join(f'<li><b>{esc(r["name"])}</b>: {esc(r["next_action"])}</li>' for r in process_tasks)}</ul>
<p>The candidate LLM-error example is documented separately with its previous decisions, correction and source locations. Its verification by the student remains an explicit task.</p></section>
<section id="draft"><h2>Draft results paragraph</h2><p class="note">Editable prose for student review. This is a provisional results section, not a completed paper or authorship declaration.</p>
<div class="draft">{''.join('<p>'+esc(paragraph.strip())+'</p>' for paragraph in draft if paragraph.strip())}</div></section>
<footer><b>Working copies.</b> The script preserves existing <code>results_draft.md</code> and <code>llm_error_example_to_verify.md</code> files. Their <code>_generated.md</code> templates are refreshed on rerun; use those for the latest generated text.<br><br>
<b>Scope of use.</b> This report describes snapshot associations in eligible registry registrations. Commercial demand, sample availability and willingness to pay remain separate questions for subsequent NeuroSensia work.<br>
All figures and tables are embedded or generated from verified analysis outputs. No external resources are required to display this HTML. The accompanying manifest records input/output hashes and completion status.</footer>
</main></body></html>"""


def main(root, report_timezone):
    root = root.resolve()
    results = load_results(root)
    flow, screen_path, screen_hash = selection_flow(root, results)
    checks = sensitivity_summary(results)
    review = remaining_review(results)
    try:
        local_now = datetime.now(ZoneInfo(report_timezone))
    except ZoneInfoNotFoundError:
        # On Windows without an IANA database, use the computer's configured local
        # timezone, keeping its actual offset visible rather than inventing one.
        local_now = datetime.now().astimezone()
    generated = local_now.strftime("%Y-%m-%d %H:%M %Z")
    payloads = {
        "research_results_report.html": report_html(results, flow, checks, review, generated).encode("utf-8"),
        "results_draft_generated.md": results_draft(results).encode("utf-8"),
        "selection_flow.csv": csv_bytes(flow),
        "sensitivity_summary.csv": csv_bytes(checks),
        "remaining_review_checklist.csv": csv_bytes(review),
        "llm_error_example_generated.md": error_example(root, results).encode("utf-8"),
    }
    # Recheck source freshness before publishing new report files.
    processed = root / "data" / "processed" / SNAPSHOT
    for stage, folder, name in [("23","23_sponsor_dataset","sponsor_dataset_manifest.json"),
                               ("24","24_logistic_regression","regression24_manifest.json"),
                               ("25","25_identity_volume_checks","robustness25_manifest.json")]:
        if file_sha(processed / folder / name) != results["manifest_hashes"][stage]:
            raise RuntimeError("An analysis stage changed during report preparation. Rebuild the report after it finishes.")
    for item in results["data"]["input_files"].values():
        relative = relative_path(item["path"])
        if file_sha(root / relative) != item["sha256"]:
            raise RuntimeError("A source register changed during report preparation.")
    if file_sha(root / "data" / "review" / SNAPSHOT / "sponsor_identity_cases.csv") != results["case_hash"]:
        raise RuntimeError("The identity case register changed during report preparation.")
    if file_sha(screen_path) != screen_hash:
        raise RuntimeError("The screening audit changed during report preparation.")
    summary = {
        "method": METHOD, "snapshot": SNAPSHOT, "status": "PREPARED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(), "report_local_time": local_now.isoformat(),
        "report_timezone_requested": report_timezone, "analysis_manifest_hashes": results["manifest_hashes"],
        "initial_screening_audit_sha256": screen_hash, "identity_case_register_sha256": results["case_hash"],
        "report_script_sha256": file_sha(Path(__file__).resolve()),
        "reference_sponsors": len(results["base"]), "model_sponsors": len(results["known"]),
        "pending_trial_reviews_listed": len(results["pending"]), "unknown_reach_sponsors_listed": len(results["unknown"]),
        "review_checklist_items": len(review), "limitations": [
            "Provisional report from recorded review decisions and conditional models; independent verification remains open.",
            "No new model, eligibility decision, legal-identity adjudication or predictive validation is performed.",
            "The results paragraph and LLM-use example require student verification/editing before final submission.",
            "Generated templates/reports are refreshed on rerun. Existing editable drafts are preserved; manual eligibility decisions belong in review registers."],
        "output_sha256": {name: sha(value) for name, value in payloads.items()},
    }
    output = processed / "26_research_report"
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "research_report26_manifest.json"
    write_file(manifest, (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    for name, content in payloads.items():
        write_file(output / name, content)
    summary["editable_drafts"] = {}
    for name, template in [("results_draft.md", "results_draft_generated.md"),
                           ("llm_error_example_to_verify.md", "llm_error_example_generated.md")]:
        path = output / name
        try:
            with path.open("xb") as stream:
                stream.write(payloads[template])
            disposition = "CREATED"
        except FileExistsError:
            disposition = "EXISTING_FILE_PRESERVED"
        summary["editable_drafts"][name] = {"status": disposition, "template_file": template,
                                           "sha256_at_report_time": file_sha(path),
                                           "managed_output": False}
    summary["status"] = "COMPLETE"
    write_file(manifest, (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print("PROVISIONAL RESEARCH REPORT PACK CREATED")
    print("HTML report: research_results_report.html")
    print("Editable results paragraph: results_draft.md")
    print(f"Pending trial reviews listed: {len(results['pending'])}")
    print(f"Sponsors with unknown reach listed: {len(results['unknown'])}")
    print("LLM-error example prepared for independent verification.")
    print("No models refitted. Source data, review decisions and existing model outputs preserved.")
    print(f"\nSaved to: {output}")
    print("Open the HTML file with your browser to read the formatted report.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--report-timezone", default="America/Halifax")
    args = parser.parse_args()
    try:
        main(args.project_dir, args.report_timezone)
    except PermissionError:
        print("Stopped: close generated report files in other programs, then rerun.")
        sys.exit(1)
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        print(f"Stopped: {error}")
        sys.exit(1)
