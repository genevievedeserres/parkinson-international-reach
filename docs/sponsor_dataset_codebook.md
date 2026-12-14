# Provisional sponsor dataset — script 23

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

12 reference sponsors have some flagged baseline geography gaps;
6 already have at least two observed country labels and therefore
still have classifiable reach = 1. The other 6 have unknown binary reach. Classifiable
reach is not a claim that every location is completely reported. The 82-row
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
For the 4 pending IDs in this run, E0000 is the recorded-INCLUDE-only reference;
E1111 hypothetically admits all pending records. Actual decisions stay PENDING in every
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
