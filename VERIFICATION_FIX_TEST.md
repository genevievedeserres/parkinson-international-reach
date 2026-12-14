# Sponsor-keyed verification correction — 13 December 2026

## Reported failure and cause

The user's Windows run completed all five analysis stages but stopped at the reference comparison for `24_logistic_regression/leave_one_sponsor_out.csv`. Its first row contained Hoffmann-La Roche (`SP_d730ac645fbac86b`) where the saved first row contained Anavex Life Sciences Corp. (`SP_ef9e7da0be8a0350`).

The influence table is displayed in descending order of the absolute change in the reach coefficient. These two sponsors have identical model inputs: reach 1, one baseline trial, and continuation 1. Their saved absolute changes are 0.19349522529607274 and 0.1934952252960727, differing only at floating-point precision. Small numerical differences between platforms can reverse their positions. The original checker compared row positions and incorrectly required that display ordering to match. The Windows CSV itself was not supplied; its complete numerical agreement still needs to be confirmed by the updated local run.

## Correction

Only this influence table is now matched by `omitted_sponsor_id`. Each ID must be nonempty, unique, and present in both files. Every field is still compared. Numerical tolerances remain relative 1e-7 and absolute 1e-9, and text must agree. All other reference CSV files keep their original positional comparison. Frozen-file checksums and freshly generated output hashes are still enforced.

The model scripts, raw data, screening and identity decisions, saved reference CSVs, requirements, and manuscript table cells were not changed. The runner's checksum was updated for this code correction, and the new checker tests have their own checksum.

## Tests completed

Eight regression tests passed: reversed influence rows with tiny numerical differences are accepted; changed estimates, changed sponsor names, duplicate IDs, empty IDs, missing rows, and missing/unexpected IDs are rejected. A final test confirms that other files still require matching row positions.

A fresh local Git repository was cloned to a path containing spaces and rerun with the pinned existing Python 3.12 environment and `--offline --use-current-environment`:

- Full analysis and verification: **PASS**, 10.3 seconds after environment setup.
- Reference CSV files: **26/26 matched**, covering 96,631 cells.
- Paper tables: **5/5 matched**.
- Newly generated output hashes: **33/33 verified**.
- Tracked repository files unchanged after the run: **PASS**.
- Reference result: **82 sponsors**, **26 continuation outcomes**, reach odds ratio **0.964**, 95% interval **0.314–2.962**, probability difference **−0.75 percentage points**.

These tests were run by ChatGPT/Codex in Linux. Installation/bootstrap was not retested for this checker-only correction. The numerical Windows rerun remains to be confirmed. The earlier graphics compatibility correction remains included.

Run the checker tests with `python -m unittest discover -s tests -v`. Machine-readable evidence is in `test_records/verification_fix_test.json`.

## Apply this update to the existing extracted project

Save `NeuroSensia_Reproduction_Verification_Fix.zip` in Downloads and leave it zipped. In the existing project terminal containing `reproduce.py`, run these commands separately:

```powershell
Expand-Archive -LiteralPath "$env:USERPROFILE\Downloads\NeuroSensia_Reproduction_Verification_Fix.zip" -DestinationPath . -Force
python reproduce.py
```

The update contains the runner, its checksum inventory, README, this note, and checker tests/evidence. It preserves the saved data, scientific scripts, private environment, and previous run folders. Do not manually alter reference values or disable verification to obtain a pass.
