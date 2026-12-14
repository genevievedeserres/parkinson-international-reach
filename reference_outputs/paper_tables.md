Table 1. Construction of the reference cohort

| Stage | Unit | Number |
|:---|:---|---:|
| Broad registry extract | Unique trial records | 2,991 |
| Advanced beyond initial structural screening | Trial records | 752 |
| Set aside as noncommercial before focused clinical review | Trial records | 169 |
| Focused clinical decision register | Trial records | 583 |
| Recorded INCLUDE decisions | Trial records | 321 |
| Recorded EXCLUDE decisions | Trial records | 258 |
| Unresolved PENDING decisions | Trial records | 4 |
| Sponsors with an included 2015–2019 registration | Mapped sponsors | 88 |
| Sponsors with classifiable international reach | Mapped sponsors | 82 |

Table 2. Provenance and treatment of the principal inputs

| Input | Identifier or source | Treatment in this study |
|:---|:---|:---|
| Registry extract | ClinicalTrials.gov; NCT identifiers; snapshot dated 21 November 2026 | Raw JSON retained locally; 2,991 unique records |
| Clinical and commercial decisions | Versioned review registers linked to NCT and sponsor entries | Decisions and notes retained; four unresolved records explicit |
| Sponsor identities | Name/class map and documented identity cases | Reference mapping retained; alternatives examined separately |
| Analytic outputs | Dataset and model manifests with SHA-256 hashes | Saved outputs checked against their recorded hashes |
| Reuse terms | ClinicalTrials.gov Terms and Conditions | Source attribution and historical snapshot date stated; third-party rights remain relevant |

Table 3. Baseline sponsors by reported international reach

| Characteristic | One country, no flagged gap | At least two countries | Unknown reach |
|:---|---:|---:|---:|
| Sponsors | 45 | 37 | 6 |
| Sponsors with a further registration | 12 | 14 | 1 |
| Observed continuation (%) | 26.7 | 37.8 | 16.7 |
| Mean baseline trial count | 1.24 | 3.19 | 1.33 |
| Median baseline trial count | 1 | 2 | 1 |
| Baseline trial-count range | 1–4 | 1–21 | 1–2 |

Table 4. Logistic regression of further registration activity

| Term | Coefficient | Standard error | Odds ratio | 95% odds-ratio interval |
|:---|---:|---:|---:|:---|
| Intercept | −1.926 | 0.596 | — | — |
| International reach | −0.037 | 0.573 | 0.964 | 0.314–2.962 |
| ln(1 + baseline trial count) | 1.155 | 0.611 | 3.175 | 0.958–10.519 |

Table 5. Same-sample model comparisons

| Model | Parameters | Maximized log likelihood | AIC |
|:---|---:|---:|---:|
| Intercept only | 1 | −51.221 | 104.442 |
| Earlier volume only | 2 | −48.666 | 101.331 |
| International reach and earlier volume | 3 | −48.663 | 103.327 |
