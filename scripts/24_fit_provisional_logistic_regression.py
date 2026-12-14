"""Fit the prespecified provisional sponsor logistic regression and checks.

Run: python 24_fit_provisional_logistic_regression.py
Uses the existing numpy, scipy, pandas (via statsmodels) and statsmodels packages.
Uses the specific Logit import, without importing statsmodels.api.
Source data and review decisions are read-only. This is an association analysis.
"""

import argparse
import csv
import hashlib
import io
import json
import math
import os
import platform
import sys
import warnings
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

try:
    import numpy as np
    import scipy
    import statsmodels
    from scipy.optimize import linprog
    from scipy.special import expit
    from scipy.stats import chi2, norm
    from statsmodels.discrete.discrete_model import Logit
    from statsmodels.tools.sm_exceptions import PerfectSeparationError
except (ImportError, OSError) as error:
    print(f"The regression import failed: {error}")
    print("Copy this terminal message for review before changing your installation.")
    sys.exit(1)

SNAPSHOT = "parkinsons_research_20261121T200122_094848Z"
METHOD = "PROVISIONAL_SPONSOR_LOGIT24_V1"
TERMS = ["intercept", "international_reach", "log1p_baseline_trial_count"]
POLICIES = ["KNOWN_REACH_ONLY", "UNKNOWN_AS_0", "UNKNOWN_AS_1"]
Z95 = float(norm.ppf(0.975))
MODEL_COLUMNS = [
    "scenario_id", "geography_policy", "fit_status", "fit_message", "sponsors", "continuing",
    "not_continuing", "unknown_reach_sponsors", "international_reach_log_odds",
    "international_reach_odds_ratio", "international_reach_or_ci95_low",
    "international_reach_or_ci95_high", "international_reach_wald_p",
    "adjusted_probability_difference", "adjusted_difference_ci95_low",
    "adjusted_difference_ci95_high", "log_likelihood", "aic", "score_max_per_observation",
    "design_condition_number", "smallest_reach_outcome_cell", "separation_lp_margin_sum",
    "fit_warnings", "analysis_status",
]


class FitProblem(RuntimeError):
    pass


def sha(value):
    return hashlib.sha256(value).hexdigest()


def file_sha(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def read_table(value, required, label):
    reader = csv.DictReader(io.StringIO(value.decode("utf-8-sig"), newline=""), delimiter=";")
    if not set(required).issubset(reader.fieldnames or []):
        raise ValueError(f"Required columns missing from {label}.")
    rows = list(reader)
    if any(None in r or any(v is None for v in r.values()) for r in rows):
        raise ValueError(f"Malformed rows in {label} need review.")
    return rows


def csv_bytes(rows, fields=None):
    fields = fields or list(rows[0])
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fields, delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8-sig")


def write_file(path, value):
    stage = path.with_suffix(path.suffix + ".tmp")
    stage.write_bytes(value)
    os.replace(stage, path)


def validate_rows(rows):
    if not rows:
        raise ValueError("A sponsor dataset is empty.")
    seen = set()
    for row in rows:
        if not row["sponsor_id"] or row["sponsor_id"] in seen:
            raise ValueError("A scenario has blank/duplicate sponsor IDs. Scenarios must be fitted separately.")
        seen.add(row["sponsor_id"])
        if row["snapshot"] != SNAPSHOT or row["international_reach"] not in {"", "0", "1"}:
            raise ValueError("A snapshot label or international-reach value is invalid.")
        if row["continuation"] not in {"0", "1"}:
            raise ValueError("Continuation must be 0 or 1.")
        count, followup = int(row["baseline_trial_count"]), int(row["followup_trial_count"])
        if count < 1 or followup < 0 or int(row["continuation"]) != int(followup > 0):
            raise ValueError("A trial count or continuation indicator is inconsistent.")
        if not math.isclose(float(row["log1p_baseline_trial_count"]), math.log1p(count), rel_tol=1e-12):
            raise ValueError("An earlier-volume logarithm is inconsistent with its count.")


def select_geography(rows, policy):
    if policy not in POLICIES:
        raise ValueError("Unrecognized missing-geography policy.")
    selected = []
    for original in rows:
        row = dict(original)
        if row["international_reach"] == "":
            if policy == "KNOWN_REACH_ONLY":
                continue
            row["international_reach"] = "0" if policy == "UNKNOWN_AS_0" else "1"
        selected.append(row)
    return selected


def arrays(rows):
    y = np.array([int(r["continuation"]) for r in rows], dtype=float)
    X = np.column_stack([
        np.ones(len(rows)),
        [int(r["international_reach"]) for r in rows],
        [float(r["log1p_baseline_trial_count"]) for r in rows],
    ])
    return y, X


def separation_check(y, X):
    """Check for a nonzero weakly separating direction using a bounded LP.

    A = (2y-1)X, after positive column scaling. Maximize sum(A b),
    subject to A b >= 0 and ||b||_1 <= 1, writing b=b_plus-b_minus.
    A positive optimum identifies complete or quasi separation to LP tolerance.
    This is a numerical diagnostic, not an exact-arithmetic certificate.
    """
    scaled = X / np.maximum(np.max(np.abs(X), axis=0), 1e-12)
    A = (2 * y - 1)[:, None] * scaled
    k = X.shape[1]
    objective = np.r_[-A.sum(axis=0), A.sum(axis=0)]
    bounds_matrix = np.vstack([np.c_[-A, A], np.ones((1, 2 * k))])
    result = linprog(objective, A_ub=bounds_matrix, b_ub=np.r_[np.zeros(len(y)), 1.0],
                     bounds=(0, None), method="highs")
    if not result.success:
        raise FitProblem("SEPARATION_DIAGNOSTIC_FAILED: " + result.message)
    positive_margin_sum = max(0.0, -float(result.fun))
    if positive_margin_sum > 1e-7:
        raise FitProblem("SEPARATION_DETECTED: ordinary finite logistic MLE is not reported.")
    return positive_margin_sum


def fit_checked(y, X):
    if len(y) <= X.shape[1] or set(y.tolist()) != {0.0, 1.0}:
        raise FitProblem("INSUFFICIENT_OUTCOME_VARIATION")
    if np.linalg.matrix_rank(X) != X.shape[1]:
        raise FitProblem("RANK_DEFICIENT_DESIGN")
    margin = separation_check(y, X)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = Logit(y, X, missing="raise", check_rank=True)
        result = model.fit(method="newton", maxiter=200, tol=1e-10, disp=False)
    messages = [f"{w.category.__name__}: {w.message}" for w in caught]
    if not result.mle_retvals.get("converged", False):
        raise FitProblem("NONCONVERGENCE: " + " | ".join(messages))
    if any("Separation" in w.category.__name__ for w in caught):
        raise FitProblem("SEPARATION_WARNING: " + " | ".join(messages))
    beta, covariance = np.asarray(result.params), np.asarray(result.cov_params())
    information = -np.asarray(model.hessian(beta))
    score = float(np.max(np.abs(model.score(beta))) / len(y))
    if (not np.all(np.isfinite(beta)) or not np.all(np.isfinite(covariance))
            or not np.all(np.isfinite(information)) or np.min(np.linalg.eigvalsh(information)) <= 1e-9
            or np.any(np.diag(covariance) <= 0) or score > 1e-7):
        raise FitProblem("UNSTABLE_MLE_OR_COVARIANCE")
    return {"result": result, "beta": beta, "covariance": covariance,
            "warnings": messages, "score_max_per_observation": score,
            "design_condition_number": float(np.linalg.cond(X)), "separation_lp_margin_sum": margin}


def probability_contrast(beta, covariance, X):
    """Binary 0->1 standardized probability contrast and conditional delta SE."""
    X0, X1 = X.copy(), X.copy()
    X0[:, 1], X1[:, 1] = 0, 1
    p0, p1 = expit(X0 @ beta), expit(X1 @ beta)
    difference = float(np.mean(p1 - p0))
    gradient = np.mean(p1[:, None] * (1 - p1[:, None]) * X1
                       - p0[:, None] * (1 - p0[:, None]) * X0, axis=0)
    variance = float(gradient @ covariance @ gradient)
    if variance < -1e-12:
        raise FitProblem("INVALID_DELTA_METHOD_VARIANCE")
    se = math.sqrt(max(0.0, variance))
    return {"probability_if_reach_0": float(np.mean(p0)), "probability_if_reach_1": float(np.mean(p1)),
            "difference": difference, "standard_error": se,
            "ci95_low": difference - Z95 * se, "ci95_high": difference + Z95 * se}, p0, p1


def fit_record(rows, policy, scenario_id):
    selected = select_geography(rows, policy)
    record = {field: "" for field in MODEL_COLUMNS}
    record.update(scenario_id=scenario_id, geography_policy=policy, sponsors=len(selected),
                  continuing=sum(int(r["continuation"]) for r in selected),
                  not_continuing=sum(1 - int(r["continuation"]) for r in selected),
                  unknown_reach_sponsors=sum(r["international_reach"] == "" for r in rows),
                  analysis_status="PROVISIONAL_ASSOCIATION_WITH_FIXED_IDENTITY_MAPPING")
    try:
        if not selected:
            raise FitProblem("NO_ROWS_AFTER_GEOGRAPHY_POLICY")
        y, X = arrays(selected)
        fitted = fit_checked(y, X)
        beta, covariance = fitted["beta"], fitted["covariance"]
        se = math.sqrt(covariance[1, 1])
        contrast, p0, p1 = probability_contrast(beta, covariance, X)
        cells = Counter((int(r["international_reach"]), int(r["continuation"])) for r in selected)
        record.update(fit_status="OK", international_reach_log_odds=float(beta[1]),
                      international_reach_odds_ratio=float(np.exp(beta[1])),
                      international_reach_or_ci95_low=float(np.exp(beta[1] - Z95 * se)),
                      international_reach_or_ci95_high=float(np.exp(beta[1] + Z95 * se)),
                      international_reach_wald_p=float(2 * norm.sf(abs(beta[1] / se))),
                      adjusted_probability_difference=contrast["difference"],
                      adjusted_difference_ci95_low=contrast["ci95_low"],
                      adjusted_difference_ci95_high=contrast["ci95_high"],
                      log_likelihood=float(fitted["result"].llf), aic=float(fitted["result"].aic),
                      score_max_per_observation=fitted["score_max_per_observation"],
                      design_condition_number=fitted["design_condition_number"],
                      smallest_reach_outcome_cell=min(cells[(a, b)] for a in (0, 1) for b in (0, 1)),
                      separation_lp_margin_sum=fitted["separation_lp_margin_sum"],
                      fit_warnings=" | ".join(fitted["warnings"]))
        return record, fitted, contrast, selected, p0, p1
    except (FitProblem, PerfectSeparationError, np.linalg.LinAlgError, ValueError, FloatingPointError, OverflowError) as error:
        record.update(fit_status="FAILED", fit_message=str(error))
        return record, None, None, selected, None, None


def relative_input_path(value):
    relative = Path(value.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts or not relative.parts or relative.parts[0] != "data":
        raise ValueError("Unexpected input path in script 23's manifest.")
    return relative


def input_data(root):
    folder = root / "data" / "processed" / SNAPSHOT / "23_sponsor_dataset"
    manifest_path = folder / "sponsor_dataset_manifest.json"
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    if (manifest.get("status"), manifest.get("method"), manifest.get("snapshot")) != (
            "COMPLETE", "PROVISIONAL_SPONSOR_DATASET23_V1", SNAPSHOT):
        raise ValueError("Script 23's dataset is incomplete or has an unexpected method/snapshot.")
    reports = {}
    for name, expected in manifest["output_sha256"].items():
        if Path(name).name != name or "/" in name or "\\" in name:
            raise ValueError("Unexpected report filename in script 23's manifest.")
        content = (folder / name).read_bytes()
        if sha(content) != expected:
            raise ValueError(f"{name} changed after script 23. Review the change and rerun script 23.")
        reports[name] = content
    for item in manifest["input_files"].values():
        relative = relative_input_path(item["path"])
        if file_sha(root / relative) != item["sha256"]:
            raise ValueError("A source/register changed after script 23. Rerun script 23 before modeling.")
    required = ["sponsor_id", "sponsor_name", "baseline_trial_count", "followup_trial_count",
                "log1p_baseline_trial_count", "international_reach", "continuation", "snapshot", "scenario_id"]
    base = read_table(reports["sponsor_analysis_provisional.csv"], required, "reference sponsor table")
    scenario_rows = read_table(reports["eligibility_scenario_sponsors.csv"], required, "eligibility scenarios")
    assumptions = read_table(reports["eligibility_scenario_assumptions.csv"],
                             ["scenario_id", "scenario_role", "baseline_sponsors", "continuing_sponsors"], "scenario assumptions")
    validate_rows(base)
    scenarios = defaultdict(list)
    for row in scenario_rows:
        scenarios[row["scenario_id"]].append(row)
    scenario_ids = [r["scenario_id"] for r in assumptions]
    if len(set(scenario_ids)) != len(scenario_ids) or set(scenario_ids) != set(scenarios):
        raise ValueError("Scenario IDs do not match their assumptions file.")
    for assumption in assumptions:
        rows = scenarios[assumption["scenario_id"]]
        validate_rows(rows)
        if len(rows) != int(assumption["baseline_sponsors"]) or sum(int(r["continuation"]) for r in rows) != int(assumption["continuing_sponsors"]):
            raise ValueError("A scenario's sponsor counts differ from its assumptions file.")
    references = [r["scenario_id"] for r in assumptions if r["scenario_role"] == "RECORDED_INCLUDE_ONLY_REFERENCE"]
    if len(references) != 1 or scenarios[references[0]] != base:
        raise ValueError("The reference table does not match the reference eligibility scenario.")
    known_file = read_table(reports["regression_input_known_reach_provisional.csv"], required, "known-reach input")
    if known_file != select_geography(base, "KNOWN_REACH_ONLY"):
        raise ValueError("The known-reach input differs from the reference table's classifiable rows.")
    return base, scenarios, references[0], manifest, sha(manifest_bytes)


def model_metrics(name, fit, y, X):
    result = fit["result"]
    predicted = np.asarray(result.predict(X))
    return {"model": name, "sponsors": len(y), "parameters_including_intercept": X.shape[1],
            "log_likelihood": float(result.llf), "aic": float(result.aic),
            "bic": float(-2 * result.llf + math.log(len(y)) * X.shape[1]),
            "training_log_loss": float(-result.llf / len(y)),
            "training_brier_score": float(np.mean((y - predicted) ** 2)),
            "evaluation_scope": "IN_SAMPLE_FIT_NOT_VALIDATED_PREDICTIVE_PERFORMANCE"}


def main(root):
    root = root.resolve()
    base, scenarios, reference_id, data_manifest, manifest_hash = input_data(root)
    output = root / "data" / "processed" / SNAPSHOT / "24_logistic_regression"
    output.mkdir(parents=True, exist_ok=True)
    record, fit, contrast, rows, p0, p1 = fit_record(base, "KNOWN_REACH_ONLY", reference_id)
    if fit is None:
        write_file(output / "regression24_manifest.json", (json.dumps({
            "method": METHOD, "status": "BLOCKED_REFERENCE_FIT", "reference_diagnostic": record,
            "input_dataset_manifest_sha256": manifest_hash}, indent=2) + "\n").encode())
        raise FitProblem("Reference model was not reported: " + record["fit_message"])
    y, X = arrays(rows)
    beta, covariance = fit["beta"], fit["covariance"]
    coefficients = []
    for j, term in enumerate(TERMS):
        se = math.sqrt(covariance[j, j])
        low, high = beta[j] - Z95 * se, beta[j] + Z95 * se
        coefficients.append({"term": term, "log_odds_coefficient": float(beta[j]), "standard_error": se,
            "coefficient_ci95_low": float(low), "coefficient_ci95_high": float(high),
            "exponentiated_coefficient": float(np.exp(beta[j])),
            "exponentiated_ci95_low": float(np.exp(low)), "exponentiated_ci95_high": float(np.exp(high)),
            "odds_ratio": float(np.exp(beta[j])) if j else "", "or_ci95_low": float(np.exp(low)) if j else "",
            "or_ci95_high": float(np.exp(high)) if j else "", "wald_p_value": float(2 * norm.sf(abs(beta[j] / se))),
            "effect_unit": ("INTERCEPT_ODDS_AT_ZERO_PREDICTORS_NOT_AN_ODDS_RATIO" if j == 0 else
                            "REACH_1_VS_0_AT_FIXED_VOLUME" if j == 1 else "ONE_UNIT_INCREASE_IN_LN_ONE_PLUS_TRIAL_COUNT"),
            "interval_method": "MODEL_BASED_WALD_NORMAL_95_PERCENT"})
    null_X, volume_X = X[:, [0]], X[:, [0, 2]]
    null_fit, volume_fit = fit_checked(y, null_X), fit_checked(y, volume_X)
    metrics = [model_metrics("INTERCEPT_ONLY", null_fit, y, null_X),
               model_metrics("EARLIER_VOLUME_ONLY", volume_fit, y, volume_X),
               model_metrics("INTERNATIONAL_REACH_AND_EARLIER_VOLUME", fit, y, X)]
    comparisons = []
    for name, reduced, df in [("FULL_VS_INTERCEPT_ONLY", null_fit, 2), ("FULL_VS_EARLIER_VOLUME_ONLY", volume_fit, 1)]:
        lr = 2 * (fit["result"].llf - reduced["result"].llf)
        if lr < -1e-8:
            raise FitProblem("A nested-model likelihood ordering failed its numerical check.")
        lr = max(0.0, lr)
        comparisons.append({"comparison": name, "likelihood_ratio_statistic": float(lr),
                            "degrees_of_freedom": df, "p_value": float(chi2.sf(lr, df)),
                            "interpretation": "In-sample nested-model likelihood comparison, not predictive validation."})
    all_records = []
    for scenario_id, scenario in sorted(scenarios.items()):
        for policy in POLICIES:
            fitted_record = record if (scenario_id, policy) == (reference_id, "KNOWN_REACH_ONLY") else fit_record(scenario, policy, scenario_id)[0]
            all_records.append(fitted_record)
    influence = []
    for omitted in rows:
        reduced = [r for r in rows if r["sponsor_id"] != omitted["sponsor_id"]]
        refit = fit_record(reduced, "KNOWN_REACH_ONLY", reference_id)[0]
        change = float(refit["international_reach_log_odds"]) - beta[1] if refit["fit_status"] == "OK" else ""
        influence.append({"omitted_sponsor_id": omitted["sponsor_id"], "omitted_sponsor_name": omitted["sponsor_name"],
            "fit_status": refit["fit_status"], "fit_message": refit["fit_message"],
            "reach_odds_ratio_without_sponsor": refit["international_reach_odds_ratio"],
            "change_in_reach_log_odds": change,
            "absolute_change_in_reach_log_odds": abs(change) if change != "" else "",
            "purpose": "INFLUENCE_CHECK_NOT_CROSS_VALIDATION_OR_AUTOMATIC_EXCLUSION"})
    influence.sort(key=lambda r: float(r["absolute_change_in_reach_log_odds"]) if r["fit_status"] == "OK" else math.inf, reverse=True)
    support = []
    for reach in ("0", "1"):
        for count in sorted({int(r["baseline_trial_count"]) for r in rows}):
            members = [r for r in rows if r["international_reach"] == reach and int(r["baseline_trial_count"]) == count]
            support.append({"international_reach": reach, "baseline_trial_count": count,
                            "sponsors": len(members), "continuing": sum(int(r["continuation"]) for r in members)})
    ranges = {reach: [min(int(r["baseline_trial_count"]) for r in rows if r["international_reach"] == reach),
                      max(int(r["baseline_trial_count"]) for r in rows if r["international_reach"] == reach)] for reach in ("0", "1")}
    overlap = [max(ranges["0"][0], ranges["1"][0]), min(ranges["0"][1], ranges["1"][1])]
    predictions = []
    observed_fitted = np.asarray(fit["result"].predict(X))
    for j, row in enumerate(rows):
        count = int(row["baseline_trial_count"])
        predictions.append({"sponsor_id": row["sponsor_id"], "sponsor_name": row["sponsor_name"],
            "baseline_trial_count": count, "international_reach": row["international_reach"],
            "observed_continuation": row["continuation"], "fitted_probability": float(observed_fitted[j]),
            "probability_setting_reach_0": float(p0[j]), "probability_setting_reach_1": float(p1[j]),
            "modeled_probability_difference": float(p1[j] - p0[j]),
            "volume_outside_shared_observed_range": int(not overlap[0] <= count <= overlap[1]),
            "interpretation": "In-sample model calculations; reach contrast is associational, not causal."})
    succeeded = sum(r["fit_status"] == "OK" for r in all_records)
    loo_succeeded = sum(r["fit_status"] == "OK" for r in influence)
    summary = {
        "method": METHOD, "snapshot": SNAPSHOT, "status": "PREPARED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "versions": {"python": platform.python_version(), "numpy": np.__version__,
                     "scipy": scipy.__version__, "statsmodels": statsmodels.__version__},
        "input_dataset_manifest_sha256": manifest_hash, "reference_scenario": reference_id,
        "reference_model": record, "adjusted_probability_contrast": contrast,
        "coefficient_order": TERMS, "coefficients": beta.tolist(), "covariance": covariance.tolist(),
        "model_comparisons": comparisons, "eligibility_scenarios": len(scenarios),
        "geography_policies": POLICIES, "sensitivity_fits_attempted": len(all_records),
        "sensitivity_fits_successful": succeeded, "leave_one_out_attempted": len(influence),
        "leave_one_out_successful": loo_succeeded, "observed_volume_ranges_by_reach": ranges,
        "shared_observed_volume_range": overlap,
        "sponsors_outside_shared_volume_range": sum(r["volume_outside_shared_observed_range"] for r in predictions),
        "limitations": ["Provisional snapshot associations; eligibility, identity and clinical-scope questions remain.",
                        "Wald and delta intervals are asymptotic, conditional on the chosen sample/mapping/model.",
                        "Missing-geography assignments are hypothetical constant assumptions, not multiple imputation or bounds.",
                        "Identity mapping is held fixed in the 48 current eligibility/geography fits.",
                        "Default registry INDUSTRY labels and exact-name identities are not independent historical legal audits.",
                        "Linear log-volume effect and common covariate support require further assessment.",
                        "In-sample fit and leave-one-out coefficient checks are not validated predictive performance.",
                        "No sponsor is automatically excluded for influence and no hypothesis is selected from sensitivity results."],
    }
    payloads = {
        "reference_coefficients.csv": csv_bytes(coefficients),
        "reference_probability_contrast.csv": csv_bytes([contrast]),
        "model_comparison.csv": csv_bytes(metrics),
        "likelihood_ratio_tests.csv": csv_bytes(comparisons),
        "eligibility_geography_sensitivity.csv": csv_bytes(all_records, MODEL_COLUMNS),
        "leave_one_sponsor_out.csv": csv_bytes(influence),
        "covariate_support.csv": csv_bytes(support),
        "reference_fitted_probabilities.csv": csv_bytes(predictions),
        "regression_explanation.md": explanation(summary, coefficients).encode("utf-8"),
    }
    # A review change during fitting makes the newly prepared results stale.
    source_folder = root / "data" / "processed" / SNAPSHOT / "23_sponsor_dataset"
    if file_sha(source_folder / "sponsor_dataset_manifest.json") != manifest_hash:
        raise RuntimeError("The dataset changed during fitting. Rerun this script after script 23 finishes.")
    for item in data_manifest["input_files"].values():
        relative = relative_input_path(item["path"])
        if "raw" not in relative.parts and file_sha(root / relative) != item["sha256"]:
            raise RuntimeError("A source register changed during fitting. Rerun script 23 first.")
    summary["output_sha256"] = {name: sha(value) for name, value in payloads.items()}
    manifest_path = output / "regression24_manifest.json"
    write_file(manifest_path, (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    for name, value in payloads.items():
        write_file(output / name, value)
    summary["status"] = "COMPLETE"
    write_file(manifest_path, (json.dumps(summary, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print("PROVISIONAL LOGISTIC REGRESSION COMPLETE")
    print(f"Sponsors analyzed: {len(rows)}")
    print(f"Continuing sponsors in this model: {int(y.sum())}")
    print("Reference model fit: converged; numerical and separation checks passed")
    print(f"International reach adjusted odds ratio: {record['international_reach_odds_ratio']:.3f}")
    print(f"95% confidence interval: {record['international_reach_or_ci95_low']:.3f} to {record['international_reach_or_ci95_high']:.3f}")
    print(f"Adjusted probability difference: {100 * contrast['difference']:.2f} percentage points")
    print(f"95% interval for that difference: {100 * contrast['ci95_low']:.2f} to {100 * contrast['ci95_high']:.2f} percentage points")
    print(f"Eligibility/geography fits successful: {succeeded}/{len(all_records)}")
    print(f"Leave-one-sponsor-out fits successful: {loo_succeeded}/{len(influence)}")
    print(f"\nSaved to: {output}")
    print("Source data and review decisions preserved. Results remain provisional associations.")


def explanation(summary, coefficients):
    reach = coefficients[1]
    contrast = summary["adjusted_probability_contrast"]
    lines = [
        "# First provisional sponsor logistic regression", "",
        f"Snapshot: {SNAPSHOT}. Method: {METHOD}. Generated {summary['generated_at_utc']}.", "",
        "## What was fitted", "",
        "For sponsor i, r_i is earlier international reach and n_i is earlier trial count:", "",
        "$$\\eta_i=\\beta_0+\\beta_1 r_i+\\beta_2\\ln(1+n_i),\\qquad p_i=\\frac{1}{1+e^{-\\eta_i}}.$$", "",
        "Continuation is 1 for another eligible registration first posted during 2020-2024 and 0 otherwise. "
        f"The reference uses recorded INCLUDE trials and sponsors with classifiable reach. The {summary['reference_model']['unknown_reach_sponsors']} "
        "unknown-reach sponsors remain in the source table and separate sensitivity analyses. Actual PENDING "
        "decisions are never rewritten by hypothetical scenarios.", "",
        "## Likelihood and estimation", "",
        "Assuming independent sponsor outcomes conditional on these covariates:", "",
        "$$L(\\beta)=\\prod_i p_i^{y_i}(1-p_i)^{1-y_i},\\quad "
        "\\ell(\\beta)=\\sum_i[y_i\\eta_i-\\log(1+e^{\\eta_i})].$$", "",
        "With x_i=(1,r_i,ln(1+n_i)), the score is sum_i x_i(y_i-p_i) and the Hessian is "
        "-sum_i p_i(1-p_i)x_i x_i^T. Statsmodels Logit maximizes this likelihood numerically. "
        "The intercept is explicitly included. Covariance is the inverse observed information. "
        "Coefficient intervals use beta +/- 1.96 SE and odds-ratio intervals exponentiate their endpoints.", "",
        "## Reference estimate", "",
        f"International reach OR = {reach['odds_ratio']:.6f}, 95% Wald CI "
        f"[{reach['or_ci95_low']:.6f}, {reach['or_ci95_high']:.6f}], p = {reach['wald_p_value']:.6f}.", "",
        "An OR near 1 is a similar estimated odds level after adjusting for earlier trial volume. "
        "This wide interval is compatible with materially lower or higher odds. It does not establish "
        "no association, verify the positive hypothesis, or identify a causal effect. The hypothesis and "
        "prespecified predictors are retained regardless of the result.", "",
        "The volume OR is for a one-unit increase in ln(1+n), not one additional trial. For counts n_a "
        "and n_b, its conditional odds multiplier is ((1+n_b)/(1+n_a))^beta_2.", "",
        "## Adjusted probability difference", "",
        "For each included sponsor, retain its trial count and calculate the model probability once "
        "with reach set to 1 and once with reach set to 0. Average their differences across the model "
        "sample. This standardizes both modeled reach levels to the same empirical volume distribution.", "",
        f"Mean modeled probability under reach 0: {contrast['probability_if_reach_0']:.6f}; "
        f"under reach 1: {contrast['probability_if_reach_1']:.6f}.", "",
        f"Average difference: {100 * contrast['difference']:.4f} percentage points; 95% delta interval "
        f"[{100 * contrast['ci95_low']:.4f}, {100 * contrast['ci95_high']:.4f}] percentage points.", "",
        "The delta gradient is the sample average of p1(1-p1)x1 - p0(1-p0)x0. Its variance is "
        "g^T Cov(beta) g. This interval conditions on the observed volume distribution and chosen "
        "sample/identity mapping. It does not include all registry, eligibility or identity uncertainty. "
        "Wald/delta intervals are normal approximations and are not silently clipped to probability bounds.", "",
        "## Benchmarks and diagnostics", "",
        "The intercept-only and volume-only benchmarks use exactly the same sponsors as the full model. "
        "FULL_VS_INTERCEPT_ONLY tests both slopes together (2 df); FULL_VS_EARLIER_VOLUME_ONLY tests "
        "the added international-reach term (1 df). Likelihood-ratio statistics are 2 times the "
        "log-likelihood improvement. AIC, BIC, log loss and Brier scores describe in-sample fit only. "
        "They are not cross-validated predictive performance.", "",
        "The script checks design rank, a scaled linear-program diagnostic for complete/quasi separation, "
        "optimizer convergence, score size, finite covariance and positive observed information. "
        "The LP seeks a direction with every signed margin nonnegative and a positive sum, with an "
        "L1 coefficient bound. Its tolerance is 1e-7; this is a numerical check, not an exact certificate. "
        "Failures are recorded instead of quietly substituting a penalized model.", "",
        f"Observed earlier-count ranges: {summary['observed_volume_ranges_by_reach']}. "
        f"Shared min/max range: {summary['shared_observed_volume_range']}. "
        f"{summary['sponsors_outside_shared_volume_range']} model sponsors are outside that shared range. "
        "The adjusted contrast can evaluate modeled reach/volume combinations with sparse support; "
        "covariate_support.csv shows the actual cells. Shared min/max is not proof of dense support.", "",
        "leave_one_sponsor_out.csv refits after omitting one sponsor at a time and records changes "
        "in the international-reach coefficient. These are influence checks, not automatic exclusions "
        "or cross-validation predictions.", "",
        "## Sensitivity files", "",
        f"There are {summary['eligibility_scenarios']} separate eligibility assignments, each fitted "
        "with known reach only, unknown reach hypothetically set to 0, and unknown reach hypothetically "
        "set to 1. The constant assignments are illustrative assumptions, not multiple imputation or "
        "mathematical bounds. Each model uses one row per sponsor; scenario copies are never pooled. "
        "Failed fits remain explicit. Confidence intervals condition on each scenario and do not "
        "integrate uncertainty across scenarios. Sponsor identities are fixed; identity alternatives "
        "and clinical-scope sensitivity remain subsequent work. No preferred hypothesis or model "
        "is selected from the sensitivity results.", "",
        "## Reproduction and sources", "",
        "regression24_manifest.json stores coefficients, covariance, diagnostics, package versions "
        "and input/output hashes. A consumer should require COMPLETE status and verify hashes. "
        "Generated result files are regenerated on rerun; source data/review registers are preserved. "
        "To view this Markdown explanation in VSCodium, open the file and press Ctrl+Shift+V.", "",
        "Documentation consulted 2026-11-23:", "",
        "- https://www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.Logit.html",
        "- https://www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.Logit.fit.html",
        "- https://www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.LogitResults.get_margeff.html",
        "- https://www.statsmodels.org/stable/pitfalls.html",
        "- https://cran.r-project.org/web/packages/detectseparation/refman/detectseparation.html",
        "- https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html", "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent)
    try:
        main(parser.parse_args().project_dir)
    except PermissionError:
        print("Stopped: close generated result files in Excel or other programs, then rerun.")
        sys.exit(1)
    except (ValueError, RuntimeError, OSError, KeyError) as error:
        print(f"Stopped: {error}")
        sys.exit(1)
