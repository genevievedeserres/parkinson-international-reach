# International reach and continued Parkinson's trial registration

Geneviève De Serres — MATH60033A individual research paper

I examine whether commercial lead sponsors with eligible Parkinson’s registrations first posted in 2015–2019 across at least two reported countries are more likely to register another eligible trial in 2020–2024, after accounting for their earlier trial volume. I use sponsor-level logistic regression and a frozen ClinicalTrials.gov snapshot downloaded on 21 November 2026.

## Read the paper and inspect the evidence

- [Research paper — PDF](paper/International_Reach_Parkinson_Data_Focused_Draft.pdf)
- [Editable paper — Word](paper/International_Reach_Parkinson_Data_Focused_Draft.docx)
- [Five manuscript tables](reference_outputs/paper_tables.md)
- [Dataset codebook and variable definitions](docs/sponsor_dataset_codebook.md)
- [Data source, snapshot, reuse terms, and limitations](PROVENANCE.json)
- [Main coefficients](reference_outputs/24_logistic_regression/reference_coefficients.csv) and [probability comparison](reference_outputs/24_logistic_regression/reference_probability_contrast.csv)

The paper, code, cached records, screening decisions, sponsor identity map, and saved results are all included here. The files can be read without executing Python. The command below rebuilds the sponsor dataset, refits the analysis, and checks the results against the saved reference files.

## Main result

| Quantity | Reference result |
| --- | --- |
| Included trial registrations | 321 |
| Baseline sponsors | 88 |
| Sponsors in the regression with classifiable reach | 82 |
| Sponsors continuing in the regression sample | 26 |
| Adjusted international-reach odds ratio | 0.964 |
| Model-based 95% confidence interval | 0.314–2.962 |
| Adjusted probability difference | −0.75 percentage points |
| Model-based 95% interval for the difference | −23.36 to 21.87 percentage points |

I do not find clear support for the positive hypothesis. The wide intervals also prevent me from concluding that the relationship is negligible. These are provisional associations in a registry snapshot; four clinical decisions and six sponsors’ reach values remain unresolved. The paper explains the eligibility, identity, geography, volume, and timing limitations.

## Download the complete project

On the repository page, select **Code → Download ZIP**, extract the download, and open the folder containing `reproduce.py`. Alternatively, clone the repository:

```text
git clone https://github.com/genevievedeserres/parkinson-international-reach.git
cd parkinson-international-reach
```

## Run it with one command

Install **64-bit Python 3.12** if it is not already available. Internet access is needed for the first run to install the listed Python packages. No ClinicalTrials.gov account or API key is needed.

Open a terminal in the folder containing `reproduce.py` and this README. VSCodium is optional; any terminal can run the command:

```powershell
python reproduce.py
```

If the `python` command selects another Python version, use:

```powershell
py -3.12 reproduce.py
```

The command creates a private environment named `.reproduce-venv`, installs the exact versions in `requirements.txt`, unpacks the saved data, runs the analysis, and checks the rebuilt results. You do not need to activate that environment yourself. Your original NeuroSensia project and its environment are not changed.

Allow several minutes for the first package installation. Subsequent runs use the prepared environment. The actual measured test time is recorded in `REPRODUCTION_TEST.md`.

A successful run ends with:

```text
REPRODUCTION PASSED
Sponsors: 82 | Continuing: 26
International reach odds ratio: 0.964
95% CI: 0.314 to 2.962
Adjusted probability difference: -0.75 percentage points
```

This is a check that the program reproduced the existing results. It does not resolve the remaining research uncertainties or independently verify the review decisions.

## Find the results

Every run creates a new folder under `results/`, so a previous run is preserved. The terminal prints the exact folder path. `results/latest.json` also identifies the latest successful run.

Open these files inside that run folder:

| File or folder | What it contains |
| --- | --- |
| `research_results_report.html` | Formatted results and review checklist. Double-click to open in a browser. |
| `paper_tables/paper_tables.html` | The five paper tables and the comparison figure, displayed together. |
| `paper_tables/table_1.csv` through `table_5.csv` | Editable table values; semicolon-separated UTF-8 files. |
| `paper_tables/paper_tables.md` | Tables in Markdown. In VSCodium, press Ctrl+Shift+V to preview. |
| `paper_tables/paper_numbers.json` | Additional computed numbers used in the paper. |
| `robustness_comparison.html` | Regenerated comparison figure. Open in a browser; the camera button exports SVG. |
| `verification.json` | Success/failure, package versions, timings, and numerical comparison checks. |
| `23_...log` through `27_...log` | The terminal output from each stage. |
| `project/data/processed/` | Full sponsor tables, model results, sensitivity results, and manifests. |

The submitted Word/PDF manuscript is included under `paper/`. This command reproduces the data analysis and its tables/figure; it does not typeset the manuscript.

## What each stage does

| Script | Purpose |
| --- | --- |
| `reproduce.py` | Prepare the environment, verify inputs, run the stages, and check agreement. |
| `scripts/23_build_provisional_sponsor_dataset.py` | Construct sponsor portfolios and all 16 hypothetical pending-eligibility scenarios from the raw snapshot and recorded decisions. |
| `scripts/24_fit_provisional_logistic_regression.py` | Fit the reference logistic regression and simpler benchmarks; calculate confidence intervals, 48 eligibility/geography fits, and 82 influence refits. |
| `scripts/25_check_identity_and_volume_choices.py` | Run seven identity and five volume/support fits; regenerate the comparison figure. |
| `scripts/26_prepare_research_results_report.py` | Reconcile the selection counts and create the research report. |
| `scripts/27_export_paper_tables.py` | Generate the five manuscript tables and additional descriptive quantities from the rebuilt outputs. |

The reference model is:

```text
log[p / (1 - p)] = beta0 + beta1 * international_reach
                  + beta2 * ln(1 + baseline_trial_count)
```

Continuation means at least one further eligible registration first posted during 2020–2024. International reach means at least two reported country labels across a sponsor's eligible 2015–2019 portfolio. A blank reach value remains unknown. The baseline cohort contains 88 sponsors; the reference regression uses the 82 whose reach can be classified.

The estimation is deterministic. A project seed of **2026** is recorded and `PYTHONHASHSEED` is set; the fits do not use random folds or simulations. Leaving one sponsor out is an influence check, not predictive cross-validation.

## What is frozen and what is rebuilt

`inputs/` contains the full saved registry extract, the initial screening audit, the completed decision registers and sponsor map, the unresolved cases, and the available correction logs/backups. `PROVENANCE.json` documents the source, extraction identifier, periods, hashes, reuse terms, and limitations. The original API request/pagination log was not available in the supplied files; its exact query is not invented here.

The raw extract is compressed as `all_studies.json.gz` because the expanded JSON exceeds GitHub's normal per-file limit. The command expands it into the generated result folder and verifies its SHA-256 hash before analysis. The expanded data and local environment are excluded from Git.

Manual and LLM-assisted research decisions are **inputs** to this reproduction. Rerunning the program does not repeat independent clinical/legal review, invent decisions for the four pending trials, or classify the six unknown-reach sponsors as domestic. Earlier scripts 10–22 are retained under `archive/` to document the available workflow; they are not rerun because they write review decisions. Scripts 1–9 were not supplied with this package. The initial screening audit is therefore cached and reconciled rather than regenerated from unavailable screening code.

`reference_outputs/` contains the previously saved CSV results and manuscript table cells. The analysis scripts do not use those files to fit models. Only after regeneration does the runner compare rebuilt results against them. Counts, labels and identities must agree; numerical cells use relative tolerance 1e-7 and absolute tolerance 1e-9. All five displayed paper tables must also match the manuscript cells exactly. Newly generated output manifests are checked, and the main log likelihood is independently recalculated from the fitted coefficients and sponsor observations.

The leave-one-sponsor-out CSV is compared by `omitted_sponsor_id`, with each ID required exactly once in both files. Its display order depends on calculated influence values; tiny floating-point differences between platforms can swap nearly tied rows. Matching by ID checks every sponsor's values without requiring the same rank among tied results. Missing, duplicate, unexpected or changed sponsor results still fail verification. Other reference CSV files retain their original row-position checks. See `VERIFICATION_FIX_TEST.md` for the tests of this correction.

Timestamps, environment metadata, image encoding, and their resulting hashes can change between runs. Numerical agreement is checked separately. Frozen inputs and source code have exact checksums in `checksums.json`; an unexpected change stops the run.

## Offline rerun and an existing environment

After the initial setup, this command performs no installation and needs no internet:

```powershell
python reproduce.py --offline
```

For an instructor who already installed every pinned requirement in an isolated Python 3.12 environment:

```powershell
python reproduce.py --use-current-environment
```

This option checks exact versions and stops if they differ. The default command is easier because it prepares its own environment.

## If the command stops

- **Cannot find `reproduce.py`:** open the extracted folder containing this README in VSCodium. Check the terminal's current folder.
- **Wrong Python version:** use `py -3.12 reproduce.py` on Windows.
- **Package download fails:** check internet access and rerun the same command. An incomplete environment is repaired by installing the pinned requirements again.
- **A frozen file changed:** extract a fresh copy into another folder. Do not edit checksums to conceal a data change. New research belongs in a separate working project.
- **Windows application control blocks a DLL:** keep the full error for diagnosis or contact the computer administrator. The regression uses the specific `Logit` import. The revised chart uses a self-contained Plotly HTML file and does not require Pillow or Matplotlib. No application-control setting needs to be changed.
- **A stage fails or results differ:** inspect the printed error, the stage log, and the run's `verification.json`. The program exits with a nonzero status and does not label the run successful.

## Repository contents

| Location | Contents |
| --- | --- |
| `paper/` | Research paper in PDF and editable Word formats. |
| `scripts/` and `reproduce.py` | Analysis stages and the one-command runner. |
| `inputs/raw/` | Compressed full public registry snapshot. |
| `inputs/screening/` and `inputs/review/` | Recorded screening, eligibility, commercial-status, and sponsor-identity decisions, including correction logs. |
| `reference_outputs/` | Saved reference estimates, sensitivity outputs, and the five paper tables. |
| `docs/` and `PROVENANCE.json` | Variable definitions, source identifiers, snapshot dates, reuse terms, and limitations. |
| `tests/` and `test_records/` | Checker regression tests and machine-readable reproduction evidence. |
| `archive/` | Available earlier review scripts retained for documentation. |

The repository link and the PDF can be included in the submission email. A teacher can read the paper, code, codebook, and saved outputs directly from the repository, or download the whole project to reproduce the analysis.

Local environments, expanded raw JSON, and generated `results/` folders are excluded from Git. The data remain subject to ClinicalTrials.gov's stated terms; no blanket licence is asserted for third-party registry content.

## Reproduction status

The latest complete test passed from a fresh local Git clone in Linux using the pinned Python 3.12 environment: 26 reference CSV files (96,631 cells), all five manuscript tables, and 33 newly generated output hashes matched. Eight checker regression tests also passed. [The verification correction and its evidence](VERIFICATION_FIX_TEST.md) document why the influence table is matched by sponsor ID. [The graphics correction](GRAPHICS_FIX_TEST.md) avoids the Pillow extension blocked during the earlier Windows run. Successful execution of the latest combined corrections on the author's Windows computer remains to be confirmed.

This repository freezes the school analysis. It does not query the live registry or update the paper when new trials are registered.

## Assistance and interpretation

ChatGPT/Codex helped generate and explain code, debug it, prepare this package, and test reproduction. The paper's full LLM disclosure and documented error example remain separate submission requirements. Successful reproduction establishes computational consistency with the frozen recorded decisions, not causal validity, clinical eligibility, historical legal identity, predictive performance, or commercial demand.

## Graphics compatibility update

The original Windows run completed stages 23 and 24 but stopped while drawing the stage-25 PNG chart because application control blocked Pillow's `_imaging` DLL. This update replaces that rendering step with a self-contained Plotly HTML chart. The same fitted estimates and confidence intervals are drawn on the same logarithmic odds-ratio scale. The report embeds the chart; it works offline after generation. The camera button exports a vector SVG from the browser. The Python workflow does not call static image export or load the blocked imaging extension. The full original numerical comparison checks remain in place. See `GRAPHICS_FIX_TEST.md` for the revised tests.
