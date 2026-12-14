> Historical record for the original PNG-based package. The current graphics update and its tests are documented in `GRAPHICS_FIX_TEST.md`.

# Reproduction test record

Test date: 13 December 2026. Tests were performed by ChatGPT/Codex in an isolated Linux environment, not on Geneviève's Windows computer.

## What was tested

The package was copied into a new local Git repository, committed, and cloned to a separate folder whose path contained spaces. The clone contained no environment, expanded raw data, or generated analysis. The command was launched from a different current folder to check that it finds its own files reliably.

```powershell
python reproduce.py
```

The default command created its private environment, installed the exact requirements, unpacked the frozen data, ran scripts 23–27, and compared regenerated results with the saved analysis. No previous fitted output was copied into the generated analysis folders. The archived reference results were used only for comparison after fitting.

Initial online installation attempts experienced connection timeouts in the cloud test environment and were stopped. The successful clean-clone test used the exact public package wheels downloaded beforehand: the test environment set `PIP_NO_INDEX=1` and `PIP_FIND_LINKS` to that temporary wheel cache. This tested installation into an empty environment without relying on a live connection during the command. The cache is not included in the delivery ZIP; a normal first run downloads the pinned packages through the computer's configured pip source.

## Results

| Check | Result |
| --- | --- |
| Fresh local Git clone and empty environment | PASS |
| Automatic environment creation and pinned-package installation from prefetched wheels | PASS |
| Full command, including installation | 56.5 seconds |
| Analysis after setup | 20.6 seconds |
| Reference CSV files compared | 26 / 26 passed |
| Individual CSV cells compared | 96,631 |
| Fresh generated-file hashes verified | 33 / 33 passed |
| Generated paper tables versus manuscript table cells | 5 / 5 matched |
| Main log likelihood recalculated from coefficients and observations | Matched |
| Offline repeat with Python network connections denied | PASS; 29.2 seconds |
| Deliberately modified frozen input | Rejected with nonzero exit status, as intended |
| Tracked files unchanged after tests | PASS |
| Windows 64-bit Python 3.12 binary package availability | All 21 pinned dependencies resolved |
| Actual execution on Windows | Still to be checked on the user's computer |

The successful clean-clone test used Python 3.12.16 on Linux. Numerical CSV cells were compared with relative tolerance 1e-7 and absolute tolerance 1e-9; strings, classifications, counts and displayed manuscript cells also had to agree.

The reference analysis reproduced **82 sponsors**, **26 continuation outcomes**, an international-reach odds ratio of **0.964**, its 95% interval **0.314–2.962**, and an adjusted probability difference of **−0.75 percentage points**. All 48 eligibility/geography fits, 82 influence refits, seven identity fits and five volume/support fits completed as in the saved reference analysis.

## Limits of the test

These are computational checks using the recorded screening audit, eligibility decisions and sponsor identities. They do not independently establish the correctness of each decision, resolve the four pending trials or six unknown reach values, validate historical geography, or establish a causal/predictive/commercial relationship. Scripts 1–9 and the original API request log were not available; the initial screening audit is preserved and reconciled rather than regenerated from unavailable code. The full raw registry snapshot is included, compressed and hash-checked.

The complete Word/PDF paper is separate. This command reproduces its analysis, tables and figure. `test_records/` contains the machine-readable test evidence. The local test commit was `36858d1e16278861ddecab9f681c44f2aa3452ba`; it was not pushed to a remote repository.

## Wording for the paper's reproducibility appendix

The earlier draft's sentence saying that the integrated reproduction test remains incomplete can now be replaced with:

> The analysis was reproduced from a fresh local Git clone using a single command and pinned Python 3.12 dependencies. The test used cached registry data and recorded review decisions. It rebuilt the sponsor dataset, fitted the reference and sensitivity models, and regenerated the five paper tables and figure. All 26 reference CSV files matched within the stated numerical tolerance, and all five displayed tables matched the draft. An offline repeat also passed. Package installation was tested with prefetched public wheels because of connection timeouts in the cloud test environment. The computational test ran in Linux; execution on my Windows computer remains a separate local check. These checks establish computational consistency, not independent verification of every clinical or identity decision.
