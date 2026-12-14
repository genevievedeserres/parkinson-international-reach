"""Exploratory identity, volume-form and covariate-support checks.

Run: python 25_check_identity_and_volume_choices.py
Keep scripts 23 and 24 in the same folder: their verified helpers are reused.
Uses numpy/scipy/statsmodels and Plotly for a self-contained browser chart. Source registers and
the original regression results are preserved. No preferred model is selected.
"""

import argparse
import importlib.util
import io
import json
import math
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

METHOD = "EXPLORATORY_IDENTITY_VOLUME_CHECKS25_V1"
SNAPSHOT = "parkinsons_research_20261121T200122_094848Z"
VARIANTS = [
    {"id": "CURRENT_MAP", "label": "Current sponsor map", "case_ids": [],
     "purpose": "Reproduce the script-24 reference, retaining the current provisional sponsor identities."},
    {"id": "EXACT_LABELS", "label": "Exact registry names (diagnostic)", "case_ids": [],
     "purpose": "Count each exact registered name/class separately, deliberately withholding all alias reconciliation. "
                "This ignores supported renames and is a diagnostic benchmark, not a preferred legal-entity specification."},
    {"id": "SPLIT_AXOVANT_SIO", "label": "Withhold Axovant/Sio continuity", "case_ids": ["ID21_AXOVANT_SIO"],
     "purpose": "Keep the Axovant and Sio labels separate to examine the corporate-continuity convention. "
                "This does not assert that they were unrelated entities or reconstruct historical registry versions."},
    {"id": "WITHHOLD_CROSS_REGISTER", "label": "Withhold study-specific alias matches",
     "case_ids": ["ID21_CONTERA", "ID21_CEREVANCE"],
     "purpose": "Withhold the two study-specific cross-register identity inferences, retaining exact labels "
                "within those cases. Directly documented UCB name/form continuity remains in place."},
    {"id": "HYPOTHETICAL_YILING", "label": "Hypothetical Yiling alias match", "case_ids": ["ID21_YILING"],
     "purpose": "Hypothetically combine the two unresolved Yiling labels. This is an assumption, not new "
                "evidence about which legal entity led those studies."},
    {"id": "HYPOTHETICAL_BIAL_FAMILY", "label": "Hypothetical Bial family unit", "case_ids": ["ID21_BIAL"],
     "purpose": "Hypothetically combine the two Bial labels as a family-level analysis unit. Shared-brand "
                "evidence is not treated as proof of one legal entity. This changes the unit convention."},
    {"id": "KNOWN_PARENT_GROUPS", "label": "Documented parent/subsidiary units",
     "case_ids": ["ID21_WD", "ID21_SUPERNUS", "ID21_SUMITOMO"],
     "purpose": "Combine each of three documented parent/subsidiary pairs as a group unit. This asks about "
                "the continued registration of the specified group, rather than its separately registered "
                "lead entities. This is a static portfolio grouping, not ownership at each registration "
                "date or a complete ultimate-parent reconstruction."},
]
FORMS = [
    ("LOG_LINEAR", "Original log-volume model"),
    ("RAW_COUNT", "Linear raw trial count"),
    ("QUADRATIC_LOG", "Curved log-volume model"),
    ("VOLUME_CATEGORIES", "Volume groups: 1, 2, 3+ trials"),
]
RESULT_FIELDS = [
    "check_id", "check_family", "label", "fit_status", "fit_message", "cohort_sponsors",
    "model_sponsors", "continuing", "unknown_reach", "parameters", "volume_form",
    "reach_log_odds", "reach_odds_ratio", "reach_or_ci95_low", "reach_or_ci95_high",
    "adjusted_probability_difference", "difference_ci95_low", "difference_ci95_high",
    "log_likelihood", "aic", "comparison_dataset", "fit_warnings", "purpose",
]


def load_helper(path, module_name, method):
    if not path.is_file():
        raise FileNotFoundError(f"Keep {path.name} in the same folder as script 25.")
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.SNAPSHOT != SNAPSHOT or module.METHOD != method:
        raise ValueError(f"Unexpected helper version/snapshot in {path.name}.")
    return module


def json_text(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def raw_identity(trial, m24):
    key = json_text([trial["lead_sponsor"], trial["sponsor_class"]])
    return "RAW_" + m24.sha(key.encode("utf-8"))[:16], trial["lead_sponsor"]


def apply_identity_variant(trials, variant, cases, m24):
    changed = []
    assignments = []
    # Only recorded INCLUDE trials enter these identity checks. Actual PENDING
    # decisions remain outside this reference pool and retain their own scenarios.
    for original in trials:
        if original["clinical_decision"] != "INCLUDE":
            continue
        row = dict(original)
        action = "KEEP_CURRENT_MAP"
        split = (variant["id"] == "EXACT_LABELS"
                 or (variant["id"] == "SPLIT_AXOVANT_SIO" and row["mapping_case_id"] == "ID21_AXOVANT_SIO")
                 or (variant["id"] == "WITHHOLD_CROSS_REGISTER" and row["mapping_case_id"] in {"ID21_CONTERA", "ID21_CEREVANCE"}))
        if split:
            row["sponsor_id"], row["sponsor_name"] = raw_identity(row, m24)
            action = "HYPOTHETICAL_EXACT_LABEL_UNIT"
        combine_cases = variant["case_ids"] if variant["id"] in {
            "HYPOTHETICAL_YILING", "HYPOTHETICAL_BIAL_FAMILY", "KNOWN_PARENT_GROUPS"} else []
        for case_id in combine_cases:
            case = cases[case_id]
            if row["lead_sponsor"] in {case["registered_name_a"], case["registered_name_b"]} and row["sponsor_class"] == "INDUSTRY":
                row["sponsor_id"] = "HYP_" + case_id
                row["sponsor_name"] = "Hypothetical unit: " + case_id.removeprefix("ID21_")
                action = "HYPOTHETICAL_SHARED_ANALYSIS_UNIT"
        changed.append(row)
        assignments.append({
            "variant_id": variant["id"], "nct_id": row["nct_id"],
            "registered_lead_sponsor": row["lead_sponsor"], "sponsor_class": row["sponsor_class"],
            "reference_sponsor_id": original["sponsor_id"], "variant_sponsor_id": row["sponsor_id"],
            "variant_sponsor_name": row["sponsor_name"], "action": action,
            "clinical_decision": original["clinical_decision"],
            "interpretation": "Scenario assignment only; actual sponsor map and review decisions preserved.",
        })
    return changed, assignments


def design(rows, form, m24):
    np = m24.np
    y, reference_X = m24.arrays(rows)
    counts = np.array([int(r["baseline_trial_count"]) for r in rows], dtype=float)
    if form == "LOG_LINEAR":
        return y, reference_X
    if form == "RAW_COUNT":
        return y, np.column_stack([reference_X[:, :2], counts])
    if form == "QUADRATIC_LOG":
        centered = reference_X[:, 2] - reference_X[:, 2].mean()
        return y, np.column_stack([reference_X[:, :2], centered, centered ** 2])
    if form == "VOLUME_CATEGORIES":
        return y, np.column_stack([reference_X[:, :2], counts == 2, counts >= 3])
    raise ValueError("Unknown trial-volume form.")


def fit_variant(cohort, check_id, family, label, form, purpose, comparison_dataset, m24):
    record = {field: "" for field in RESULT_FIELDS}
    rows = m24.select_geography(cohort, "KNOWN_REACH_ONLY")
    record.update(check_id=check_id, check_family=family, label=label,
                  cohort_sponsors=len(cohort), model_sponsors=len(rows),
                  continuing=sum(int(r["continuation"]) for r in rows),
                  unknown_reach=sum(r["international_reach"] == "" for r in cohort),
                  volume_form=form, comparison_dataset=comparison_dataset, purpose=purpose)
    try:
        y, X = design(rows, form, m24)
        fit = m24.fit_checked(y, X)
        beta, covariance = fit["beta"], fit["covariance"]
        se = math.sqrt(float(covariance[1, 1]))
        contrast = m24.probability_contrast(beta, covariance, X)[0]
        record.update(fit_status="OK", parameters=X.shape[1], reach_log_odds=float(beta[1]),
                      reach_odds_ratio=float(m24.np.exp(beta[1])),
                      reach_or_ci95_low=float(m24.np.exp(beta[1] - m24.Z95 * se)),
                      reach_or_ci95_high=float(m24.np.exp(beta[1] + m24.Z95 * se)),
                      adjusted_probability_difference=contrast["difference"],
                      difference_ci95_low=contrast["ci95_low"], difference_ci95_high=contrast["ci95_high"],
                      log_likelihood=float(fit["result"].llf), aic=float(fit["result"].aic),
                      fit_warnings=" | ".join(fit["warnings"]))
        return record, fit, rows, X
    except (m24.FitProblem, m24.PerfectSeparationError, m24.np.linalg.LinAlgError,
            ValueError, FloatingPointError, OverflowError) as error:
        record.update(fit_status="FAILED", fit_message=str(error))
        return record, None, rows, None


def draw_chart(records):
    """Export an offline browser chart without importing Pillow or Matplotlib."""
    import plotly
    import plotly.graph_objects as go

    colors = {"IDENTITY": "#2563A6", "VOLUME_FORM": "#B86516", "SUPPORT": "#12796B"}
    finite = [r for r in records if r["fit_status"] == "OK"]
    if not finite:
        raise ValueError("No successful fits are available for the comparison chart.")
    fig = go.Figure()
    for y, record in enumerate(records):
        if record["fit_status"] != "OK":
            fig.add_annotation(x=1, y=y, text="Fit failed — see CSV", showarrow=False)
            continue
        value, low, high = record["reach_odds_ratio"], record["reach_or_ci95_low"], record["reach_or_ci95_high"]
        color = "#17212B" if record["check_id"] == "CURRENT_MAP" else colors[record["check_family"]]
        fig.add_trace(go.Scatter(
            x=[value], y=[y], mode="markers", showlegend=False,
            marker={"size": 9, "symbol": "diamond" if y == 0 else "circle", "color": color},
            error_x={"type": "data", "symmetric": False, "array": [high - value],
                     "arrayminus": [value - low], "color": color, "thickness": 1.6, "width": 5},
            hovertemplate=(record["label"] + f"<br>n = {record['model_sponsors']}"
                           + f"<br>OR {value:.3f}; 95% CI {low:.3f}–{high:.3f}<extra></extra>"),
        ))
        fig.add_annotation(x=1.035, xref="paper", y=y, yref="y",
                           text=f"{value:.2f} [{low:.2f}, {high:.2f}]", showarrow=False,
                           xanchor="left", font={"family": "Consolas, monospace", "size": 12})
    fig.add_vline(x=1, line={"color": "#707B85", "dash": "dash", "width": 1})
    fig.update_layout(
        autosize=True, height=800, template="plotly_white", showlegend=False,
        margin={"l": 405, "r": 225, "t": 115, "b": 135},
        font={"family": "Arial, sans-serif", "size": 12, "color": "#17212B"},
        paper_bgcolor="white", plot_bgcolor="white",
        title={"text": "International reach: sensitivity to analysis choices<br>"
                        "<sup>Continued eligible Parkinson trial registration | exploratory checks | 95% Wald intervals</sup>",
               "x": 0.025, "xanchor": "left", "font": {"size": 20}},
        xaxis={"type": "log", "title": "Adjusted odds ratio for international reach (log scale)",
               "range": [math.log10(min(r["reach_or_ci95_low"] for r in finite) / 1.25),
                         math.log10(max(r["reach_or_ci95_high"] for r in finite) * 1.25)],
               "tickmode": "array", "tickvals": [0.25, 0.5, 1, 2, 4],
               "ticktext": ["0.25", "0.5", "1", "2", "4"],
               "gridcolor": "#e5e9ed", "zeroline": False, "fixedrange": False},
        yaxis={"tickmode": "array", "tickvals": list(range(len(records))),
               "ticktext": [f"{r['label']}  (n={r['model_sponsors']})" for r in records],
               "range": [len(records) - 0.3, -0.7], "showgrid": False,
               "zeroline": False, "ticks": "", "fixedrange": True},
    )
    fig.add_annotation(x=0, y=-0.19, xref="paper", yref="paper", xanchor="left",
                       text="Each row is a separate fit. Identity and shared-range checks can change the unit or sample.",
                       showarrow=False, font={"size": 11, "color": "#4D5B66"})
    fig.add_annotation(x=0, y=-0.24, xref="paper", yref="paper", xanchor="left",
                       text="The dashed line marks OR = 1. Original model and source decisions are retained.",
                       showarrow=False, font={"size": 11, "color": "#4D5B66"})
    chart = fig.to_html(
        full_html=True, include_plotlyjs=True, include_mathjax=False,
        div_id="robustness-comparison", default_width="100%", default_height="800px",
        config={"responsive": True, "displaylogo": False,
                "toImageButtonOptions": {"format": "svg", "filename": "robustness_comparison", "width": 1260, "height": 800}},
    )
    return chart.encode("utf-8"), plotly.__version__



def main(root, helper_folder):
    root = root.resolve()
    helper23 = helper_folder / "23_build_provisional_sponsor_dataset.py"
    helper24 = helper_folder / "24_fit_provisional_logistic_regression.py"
    m23 = load_helper(helper23, "sponsor_helpers23", "PROVISIONAL_SPONSOR_DATASET23_V1")
    m24 = load_helper(helper24, "regression_helpers24", "PROVISIONAL_SPONSOR_LOGIT24_V1")
    base, eligibility, reference_id, data_manifest, dataset_hash = m24.input_data(root)
    processed = root / "data" / "processed" / SNAPSHOT
    previous_folder = processed / "24_logistic_regression"
    previous_manifest_bytes = (previous_folder / "regression24_manifest.json").read_bytes()
    previous_manifest = json.loads(previous_manifest_bytes)
    if previous_manifest.get("status") != "COMPLETE" or previous_manifest.get("method") != m24.METHOD:
        raise ValueError("The script-24 regression is incomplete or has an unexpected version.")
    if previous_manifest.get("input_dataset_manifest_sha256") != dataset_hash:
        raise ValueError("The dataset changed after script 24. Rerun script 24 before these checks.")
    for name, expected in previous_manifest["output_sha256"].items():
        if Path(name).name != name or "/" in name or "\\" in name:
            raise ValueError("Unexpected filename in script 24's manifest.")
        if m24.file_sha(previous_folder / name) != expected:
            raise ValueError(f"{name} changed after script 24. Review it before rerunning the model.")
    dataset_folder = processed / "23_sponsor_dataset"
    audit_bytes = (dataset_folder / "trial_aggregation_audit.csv").read_bytes()
    if m24.sha(audit_bytes) != data_manifest["output_sha256"]["trial_aggregation_audit.csv"]:
        raise ValueError("The trial audit changed during preparation.")
    trials = m24.read_table(audit_bytes, ["nct_id", "clinical_decision", "lead_sponsor", "sponsor_id",
                           "sponsor_class", "mapping_case_id"], "script-23 trial audit")
    case_path = root / "data" / "review" / SNAPSHOT / "sponsor_identity_cases.csv"
    case_bytes = case_path.read_bytes()
    case_rows = m24.read_table(case_bytes, ["case_id", "registered_name_a", "registered_name_b", "mapping_action"],
                               "identity case register")
    cases = {r["case_id"]: r for r in case_rows}
    if len(cases) != len(case_rows) or not {c for v in VARIANTS for c in v["case_ids"]}.issubset(cases):
        raise ValueError("The identity case register has missing/duplicate cases.")
    expected_actions = {"ID21_AXOVANT_SIO": "COMBINE", "ID21_CONTERA": "COMBINE", "ID21_CEREVANCE": "COMBINE",
                        "ID21_YILING": "UNRESOLVED_KEEP_SEPARATE", "ID21_BIAL": "UNRESOLVED_KEEP_SEPARATE",
                        "ID21_WD": "KEEP_SEPARATE", "ID21_SUPERNUS": "KEEP_SEPARATE", "ID21_SUMITOMO": "KEEP_SEPARATE"}
    if any(cases[key]["mapping_action"] != action for key, action in expected_actions.items()):
        raise ValueError("An identity case decision changed; review these exploratory scenario definitions before rerunning.")
    required_names = {name for v in VARIANTS for c in v["case_ids"]
                      for name in (cases[c]["registered_name_a"], cases[c]["registered_name_b"])}
    active_names = {r["lead_sponsor"] for r in trials if r["clinical_decision"] == "INCLUDE"}
    if not required_names.issubset(active_names):
        raise ValueError("A reviewed identity case no longer matches this trial pool. Review the scenario definitions.")
    results, assignments, sponsor_rows, definitions = [], [], [], []
    reference_fit = None
    for variant in VARIANTS:
        hypothetical, mapped = apply_identity_variant(trials, variant, cases, m24)
        cohort = m23.aggregate(hypothetical, set(), variant["id"])
        m24.validate_rows([{k: str(value) if not isinstance(value, str) else value for k, value in r.items()}
                           for r in cohort])
        result, fit, selected, X = fit_variant(cohort, variant["id"], "IDENTITY", variant["label"], "LOG_LINEAR",
                    variant["purpose"], "IDENTITY_DATASET_" + variant["id"], m24)
        results.append(result)
        assignments.extend(mapped)
        sponsor_rows.extend(cohort)
        definitions.append({"variant_id": variant["id"], "label": variant["label"],
            "case_ids_json": json_text(variant["case_ids"]), "purpose": variant["purpose"],
            "recorded_include_trials": len(hypothetical), "baseline_sponsors": len(cohort),
            "identity_assignments_changed": sum(r["reference_sponsor_id"] != r["variant_sponsor_id"] for r in mapped),
            "recorded_pending_trials_admitted": 0,
            "source_case_rows_json": json_text([cases[c] for c in variant["case_ids"]]),
            "decision_status": "EXPLORATORY_SCENARIO_NOT_A_REVIEW_REGISTER_UPDATE"})
        if variant["id"] == "CURRENT_MAP":
            if fit is None or not m24.np.allclose(fit["beta"], previous_manifest["coefficients"], rtol=1e-8, atol=1e-9):
                raise ValueError("The reference reconstruction does not reproduce script 24.")
            original_by_id = {r["sponsor_id"]: r for r in base}
            if len(cohort) != len(base) or any(
                str(r[k]) != original_by_id[r["sponsor_id"]][k]
                for r in cohort for k in ("baseline_trial_count", "continuation", "international_reach")):
                raise ValueError("The current-map reconstruction differs from script 23's reference.")
            reference_fit = fit
    reference_rows = m24.select_geography(base, "KNOWN_REACH_ONLY")
    reference_ids = [r["sponsor_id"] for r in reference_rows]
    forms, fits_by_form = [], {}
    for form, label in FORMS:
        result, fit, selected, X = fit_variant(base, "FORM_" + form, "VOLUME_FORM", label, form,
            "Exploratory volume functional form on the same fixed reference sponsors/outcomes.",
            "SAME_REFERENCE_SPONSORS_AND_OUTCOMES", m24)
        if [r["sponsor_id"] for r in selected] != reference_ids:
            raise RuntimeError("A volume-form comparison changed its analysis sample.")
        forms.append(result)
        fits_by_form[form] = (fit, X)
    ranges = previous_manifest["observed_volume_ranges_by_reach"]
    shared = [max(ranges["0"][0], ranges["1"][0]), min(ranges["0"][1], ranges["1"][1])]
    common = [r for r in reference_rows if shared[0] <= int(r["baseline_trial_count"]) <= shared[1]]
    excluded = [r for r in reference_rows if r not in common]
    shared_result, shared_fit, selected, shared_X = fit_variant(common, "SHARED_RANGE_REFIT", "SUPPORT",
        "Shared volume range refit", "LOG_LINEAR",
        "Refit within the shared observed min/max volume range. This is a smaller conditional population, "
        "not automatic removal of invalid records or proof of dense covariate overlap.",
        "SHARED_VOLUME_RANGE_SUBSET", m24)
    forms.append(shared_result)
    _, full_X = m24.arrays(reference_rows)
    _, common_X = m24.arrays(common)
    standardizations = []
    for population, X in [("ALL_REFERENCE_MODEL_SPONSORS", full_X), ("REFERENCE_SPONSORS_IN_SHARED_RANGE", common_X)]:
        contrast = m24.probability_contrast(reference_fit["beta"], reference_fit["covariance"], X)[0]
        standardizations.append({"standardization_population": population, "sponsors_averaged": len(X),
                                "fitting_sample_sponsors": len(reference_rows), **contrast,
                                "interpretation": "Same original coefficients/covariance; only averaging population changes."})
    quadratic, quadratic_X = fits_by_form["QUADRATIC_LOG"]
    shape_test = {"comparison": "QUADRATIC_LOG_VS_ORIGINAL_LOG_SAME_SPONSORS", "status": "NOT_AVAILABLE",
                  "likelihood_ratio": "", "degrees_of_freedom": 1, "p_value": "",
                  "interpretation": "Exploratory one-term shape diagnostic; not model selection or predictive validation."}
    if quadratic is not None:
        original_X = fits_by_form["LOG_LINEAR"][1]
        if m24.np.linalg.matrix_rank(m24.np.c_[quadratic_X, original_X]) != quadratic_X.shape[1]:
            raise ValueError("The intended quadratic comparison is not nested.")
        lr = 2 * (quadratic["result"].llf - reference_fit["result"].llf)
        if lr < -1e-8:
            raise ValueError("A nested likelihood ordering failed its numerical check.")
        shape_test.update(status="OK", likelihood_ratio=float(max(0.0, lr)), p_value=float(m24.chi2.sf(max(0.0, lr), 1)))
    chart_records = results + [r for r in forms if r["check_id"] != "FORM_LOG_LINEAR"]
    chart, plotly_version = draw_chart(chart_records)
    summary = {
        "method": METHOD, "snapshot": SNAPSHOT, "status": "PREPARED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_dataset_manifest_sha256": dataset_hash,
        "input_regression24_manifest_sha256": m24.sha(previous_manifest_bytes),
        "input_identity_cases_sha256": m24.sha(case_bytes),
        "script_sha256": {p.name: m24.file_sha(p) for p in [helper23, helper24, Path(__file__).resolve()]},
        "identity_fit_attempts": len(results), "identity_fit_successes": sum(r["fit_status"] == "OK" for r in results),
        "volume_support_fit_attempts": len(forms), "volume_support_fit_successes": sum(r["fit_status"] == "OK" for r in forms),
        "reference_model_sponsors": len(reference_rows), "shared_volume_range": shared,
        "shared_range_model_sponsors": len(common), "shared_range_excluded_sponsors": len(excluded),
        "quadratic_shape_test": shape_test, "chart_estimates": len(chart_records),
        "versions": {**previous_manifest["versions"], "python": platform.python_version(), "numpy": m24.np.__version__,
                     "scipy": m24.scipy.__version__, "statsmodels": m24.statsmodels.__version__,
                     "plotly": plotly_version, "chart_format": "SELF_CONTAINED_HTML"},
        "limitations": ["Exploratory checks chosen after the initial fit, not a new prespecified primary analysis.",
                        "All checks use recorded INCLUDE trials; actual PENDING decisions remain unresolved.",
                        "Hypothetical identity/family assignments are not new legal-identity evidence.",
                        "Group-unit variants change the question and are not an exhaustive ultimate-parent mapping.",
                        "AIC comparisons require the same outcome observations; identity and subset rows are not automatically ranked.",
                        "Only the nested same-sample quadratic addition receives a likelihood-ratio test.",
                        "Shared min/max ranges do not guarantee dense covariate support or remove confounding.",
                        "Intervals remain model-based asymptotic conditional estimates; no causal or validated predictive interpretation.",
                        "Original sources, sponsor map, main model and hypothesis are preserved; no model is selected automatically."],
    }
    payloads = {
        "identity_sensitivity_results.csv": m24.csv_bytes(results, RESULT_FIELDS),
        "identity_variant_definitions.csv": m24.csv_bytes(definitions),
        "identity_trial_assignments.csv": m24.csv_bytes(assignments),
        "identity_variant_sponsors.csv": m24.csv_bytes(sponsor_rows, m23.SPONSOR_FIELDS),
        "volume_and_support_results.csv": m24.csv_bytes(forms, RESULT_FIELDS),
        "quadratic_shape_test.csv": m24.csv_bytes([shape_test]),
        "probability_standardization_support.csv": m24.csv_bytes(standardizations),
        "shared_range_excluded_sponsors.csv": m24.csv_bytes(excluded, list(base[0])),
        "robustness_comparison.html": chart,
        "robustness_explanation.md": report(summary, results, forms).encode("utf-8"),
    }
    # Final freshness checks protect against edits made while diagnostics run.
    if m24.file_sha(previous_folder / "regression24_manifest.json") != m24.sha(previous_manifest_bytes):
        raise RuntimeError("The main regression changed while these checks were running.")
    if m24.file_sha(case_path) != m24.sha(case_bytes):
        raise RuntimeError("The identity case register changed while these checks were running.")
    if m24.file_sha(dataset_folder / "sponsor_dataset_manifest.json") != dataset_hash:
        raise RuntimeError("The sponsor dataset changed while these checks were running.")
    for item in data_manifest["input_files"].values():
        relative = m24.relative_input_path(item["path"])
        if "raw" not in relative.parts and m24.file_sha(root / relative) != item["sha256"]:
            raise RuntimeError("An input register changed. Rebuild scripts 23 and 24 before these checks.")
    output = processed / "25_identity_volume_checks"
    output.mkdir(parents=True, exist_ok=True)
    summary["output_sha256"] = {name: m24.sha(value) for name, value in payloads.items()}
    manifest_path = output / "robustness25_manifest.json"
    m24.write_file(manifest_path, (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    for name, content in payloads.items():
        m24.write_file(output / name, content)
    summary["status"] = "COMPLETE"
    m24.write_file(manifest_path, (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    reference = results[0]
    print("IDENTITY AND VOLUME CHECKS COMPLETE")
    print(f"Reference odds ratio reproduced: {reference['reach_odds_ratio']:.3f}")
    print(f"Identity fits successful: {summary['identity_fit_successes']}/{len(results)}")
    print(f"Volume/support fits successful: {summary['volume_support_fit_successes']}/{len(forms)}")
    print(f"Sponsors in original model: {len(reference_rows)}")
    print(f"Sponsors in shared-volume-range refit: {len(common)}")
    print(f"Sponsors outside that diagnostic range: {len(excluded)}")
    print(f"Separate estimates in comparison chart: {len(chart_records)}")
    print(f"\nSaved to: {output}")
    print("Original model, sponsor mapping and review decisions preserved.")
    print("These are exploratory checks. The original model remains the reference.")


def report(summary, identity_results, form_results):
    shape = summary["quadratic_shape_test"]
    shape_message = (f"Adding the squared centered-log-volume term gives a likelihood-ratio statistic of "
                     f"{shape['likelihood_ratio']:.3f} on 1 degree of freedom, p = {shape['p_value']:.3f}. "
                     "This diagnostic does not establish that the original shape is correct."
                     if shape["status"] == "OK" else "The quadratic comparison was not estimable; see the fit-status CSV.")
    lines = ["# Identity and trial-volume checks", "",
        "These exploratory checks were prepared after the first model was fitted. They report "
        "how selected analysis choices affect the international-reach estimate. They do not "
        "replace the main specification or choose a hypothesis/model from the results.", "",
        "## Reading the comparison", "",
        "![Odds-ratio comparison](robustness_comparison.png)", "",
        "Points are adjusted odds ratios; horizontal lines are model-based 95% Wald intervals. "
        "The vertical line marks OR = 1. Every row is a separate fit. Wide intervals remain "
        "substantial uncertainty even when several point estimates are close together.", "",
        "## Sponsor identity choices", "",
        "For each variant, the eligible trial pool is fixed to recorded INCLUDE trials. "
        "Sponsor membership, earlier trial count, earlier country union and continuation are "
        "recomputed from the trial audit after assigning hypothetical IDs. Outcomes are not "
        "copied from the original sponsor table. All actual PENDING decisions remain unresolved.", "",
    ]
    for variant in VARIANTS:
        row = next(r for r in identity_results if r["check_id"] == variant["id"])
        detail = (f"OR {row['reach_odds_ratio']:.3f}, 95% CI [{row['reach_or_ci95_low']:.3f}, "
                  f"{row['reach_or_ci95_high']:.3f}], model n={row['model_sponsors']}." if row["fit_status"] == "OK"
                  else "Fit failed: " + row["fit_message"])
        lines.append(f"- **{variant['label']}**: {variant['purpose']} {detail}")
    lines += ["", "Trial-to-variant assignments, sponsor rows and supporting recorded case entries "
        "are saved in separate CSVs. Hypothetical Yiling and Bial assignments are sensitivity assumptions, "
        "not new identity decisions. The documented parent/subsidiary scenario concerns only three "
        "specified pairs. It is a static grouping of named trial portfolios: later ownership evidence "
        "does not establish shared ownership at original registration, and the grouping can include "
        "pre-acquisition trials. It does not reconstruct ultimate ownership through time.", "",
        "## Trial-volume functional form", "",
        "The original ln(1 + earlier count) term imposes a straight-line relationship on the log-odds "
        "scale. Alternatives use raw count, a centered log term plus its square, or categories "
        "1 / 2 / at least 3 trials. Every form uses the same original sponsors and outcomes. "
        "International reach is still the second design column, with no reach interaction; its "
        "conditional odds ratio is therefore constant across volume levels in each model.", "",
        "The quadratic addition is nested within the same-sample model comparison: the script "
        "checks design-space nesting and uses a one-degree-of-freedom likelihood-ratio test. "
        "Other forms are not given this nested test. AIC is descriptive for same-outcome data; "
        "no model is automatically selected and these exploratory tests do not validate the "
        "functional form or predictive performance.", "",
        shape_message, "",
        "## Shared trial-volume support", "",
        f"The shared observed min/max range is {summary['shared_volume_range']}. The refit contains "
        f"{summary['shared_range_model_sponsors']} sponsors rather than {summary['reference_model_sponsors']}; "
        f"{summary['shared_range_excluded_sponsors']} outside-range sponsors are listed separately. "
        "This changes the analyzed population; it is not automatic removal of faulty records. "
        "Shared min/max ranges do not prove dense overlap at every count. AIC or likelihood tests "
        "against the full-sample model are not used for this smaller-sample comparison.", "",
        "A separate probability-contrast file holds the original fitted coefficients/covariance "
        "fixed and changes only the averaging population to the shared-range sponsors. That "
        "calculation and the smaller-sample refit answer different diagnostic questions.", "",
        "## Limits and reproducibility", "",
        "All records and the script-24 reference remain preserved. No sponsor is removed from "
        "the actual cohort or assigned a new reviewed identity by this script. Identity variants "
        "can change units/outcomes, so their AIC values are not automatically ranked against "
        "the original model even when sample counts happen to match. The 48 eligibility/geography "
        "fits from script 24 remain separate; this script does not exhaust their joint combinations "
        "with identity or functional-form choices. Clinical-scope and independent source review "
        "remain necessary for final reporting. These are snapshot associations, not causal effects "
        "or validated commercial-demand predictions.", "",
        "The manifest records hashes, helper versions and fit statuses. Generated reports are "
        "regenerated on rerun; manual decisions belong in the source review registers. "
        "In VSCodium, open this file and press Ctrl+Shift+V for the formatted view.", "",
        "Primary method documentation consulted 2026-11-23:", "",
        "- https://stat.ethz.ch/R-manual/R-devel/library/stats/html/anova.glm.html",
        "- https://www.statsmodels.org/stable/pitfalls.html",
        "- https://www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.LogitResults.aic.html", "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent)
    try:
        main(parser.parse_args().project_dir, Path(__file__).resolve().parent)
    except PermissionError:
        print("Stopped: close generated result files in Excel or other programs, then rerun.")
        sys.exit(1)
    except (ImportError, ValueError, RuntimeError, OSError, KeyError) as error:
        print(f"Stopped: {error}")
        sys.exit(1)
