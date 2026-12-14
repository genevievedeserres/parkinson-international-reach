# Clinical eligibility rules, version 1

This document records the operational scope used for the school research snapshot `parkinsons_research_20261121T200122_094848Z`. Decisions describe the registry records as downloaded. They do not establish clinical efficacy, commercial demand, sample availability or willingness to pay.

## Core scope

- Interventional trials first posted from 2015-01-01 through 2024-12-31, inclusive.
- Early phase 1 and phases 1–3; combined phase 1/2 and 2/3 records are allowed. Missing phases or ambiguous mixed phase 3/4 records require review.
- Commercial lead sponsors. Registered industry classification is an initial indicator; documented entity decisions can resolve other classifications. Academic, public, nonprofit and individually registered leads are outside the commercial-company lead definition used here. Their business collaborators are not substituted for the registered lead.
- Drug or biological treatment development linked explicitly to Parkinson's disease. Symptomatic and disease-modifying treatment development are included, as are treatment of Parkinson-related symptoms and complications.
- Safety, tolerability, pharmacokinetic, food-effect, bioavailability and bioequivalence studies can qualify, including studies in healthy volunteers when the record explicitly establishes the Parkinson treatment-development link.
- Mixed-disease studies can qualify when an explicit Parkinson cohort is eligible. Such records should be flagged for sensitivity analysis; a generic dementia label alone is insufficient.
- Count distinct eligible NCT registrations. Extensions administering qualifying treatments can qualify as separate registrations. Follow-up-only and other boundary cases still require narrative adjudication.
- Recruitment status and country completeness are not eligibility gates. Missing geography is retained for later analysis.

## Exclusions already recorded

1. Unrelated oncology records: explicit oncology condition/title, with no Parkinson word in the saved condition labels, titles or descriptions. Bare `PD` or `PD-1` is not evidence of Parkinson's disease.
2. Diagnostic or imaging-tool studies that evaluate tracers/biomarkers rather than Parkinson treatment products. A treatment study may still use imaging to measure treatment effects.
3. Non-drug interventions such as exercise/gamification, stimulation plus physiotherapy, and sample collection without administration of a drug or biological treatment.

GENETIC, COMBINATION_PRODUCT and OTHER intervention codes are referred for narrative review. They are not automatically rejected: a medicine-delivery combination or a gene/cell therapy may fall within the substantive scope.

## Treatment-group rule applied by script 12

Script 12 only considers PENDING decisions in the previously generated `PD_TREATMENT_CANDIDATE_REVIEW` group. For each trial it independently checks the raw first-posted date, interventional study type, accepted phases, a resolved commercial lead, TREATMENT purpose, a named non-placebo DRUG/BIOLOGICAL entry and an explicit Parkinson link in condition labels, titles or descriptions.

These entries are labelled `STRUCTURED_ELIGIBILITY_RULE_V1`, not as independently manually reviewed records. Non-TREATMENT labels remain for narrative review because safety/pharmacokinetic development studies can also have BASIC_SCIENCE or OTHER labels.

The explicit mixed-cohort adjudication for NCT05104463 uses the inclusion-criteria section, which permits Parkinson-associated cognitive impairment/dementia or Alzheimer's disease. It is separately labelled as an LLM-assisted study-specific decision. The program does not generally search all inclusion/exclusion criteria for positive disease evidence, since exclusion criteria can mention Parkinson's disease precisely to exclude it.

## Development-purpose adjudications applied by script 13

Script 13 records 25 explicit study-specific interpretations of the saved primary registry records, labelled `LLM_ASSISTED_STUDY_SPECIFIC_DEVELOPMENT_REVIEW`. It is not a blanket rule for BASIC_SCIENCE, OTHER, HEALTH_SERVICES_RESEARCH or missing-purpose labels, and does not imply independent human clinical verification.

Twenty-four records describe qualifying treatment development under the stated scope, including safety/tolerability, pharmacokinetics, dose selection, formulation and bioequivalence. Some healthy-volunteer studies establish the Parkinson link through the registered condition rather than a patient cohort; those are explicitly tagged for later sensitivity assessment. NCT03815071 describes neural stem-cell administration for Parkinson treatment despite its HEALTH_SERVICES_RESEARCH label. NCT02764892 uses PET to select a dose of therapeutic candidate V81444 and qualifies as therapeutic development. NCT05274568 instead develops the PET tracer [18F]UCB-2897 and is excluded as imaging rather than treatment.

The script contains each trial ID, rationale, scope tag and a canonical SHA-256 fingerprint of the reviewed protocol. It checks these against the raw snapshot, dates, study type, phases and commercial lead before writing. Only PENDING entries are updated; other decisions and notes are preserved. A backup precedes changes, and a timestamped log retains all 25 adjudications and input hashes. The original registered purpose is retained in the source data and evidence excerpt. A differing snapshot requires fresh review.

## Intervention-classification adjudications applied by script 14

Script 14 records ten study-specific inclusions, labelled `LLM_ASSISTED_STUDY_SPECIFIC_INTERVENTION_REVIEW`. Each decision is grounded in the stored protocol, including intervention descriptions and trial arms. The original registry intervention type and purpose remain unchanged. An additional adjudicated family records the analysis interpretation; this is not a blanket recoding of GENETIC, COMBINATION_PRODUCT or OTHER.

| NCT registration | Interpreted intervention | Inclusion basis |
| --- | --- | --- |
| NCT05603312 | Gene therapy | Bilateral AAV-GAD administration in Parkinson disease participants. |
| NCT04778176 | Drug delivery combination | Continuous levodopa/carbidopa administration through DopaFuse. |
| NCT06037590 | Drug delivery combination | Inhaled levodopa comparative bioavailability; healthy-volunteer development explicitly linked to Parkinson treatment. |
| NCT06753331 | Cell therapy | Implantation of iPSC-derived dopaminergic progenitor cells (DSP-1083), compared with sham surgery. |
| NCT05894343 | Gene therapy extension with active treatment | The arm description offers open-label AAV-GAD to prior sham participants; this is not follow-up-only. Linked to NCT05603312. |
| NCT06647277 | Microbiota biological treatment | Fecal microbiota transplantation after vancomycin in Parkinson disease patients. SUPPORTIVE_CARE purpose does not override the described treatment development. |
| NCT03462043 | Drug delivery combination | Levodopa infusion bioavailability comparison (ND0612 versus enteral suspension). |
| NCT03541356 | Drug delivery combination | Intranasal levodopa, including levodopa/carbidopa, for safety and pharmacokinetic/pharmacodynamic evaluation. |
| NCT02408562 | Therapeutic protein | sNN0031 infusion; the registry supplies rhPDGF-BB as an alias and measures PDGF-BB in CSF. |
| NCT03683225 | Drug combination | Pramipexole ER with aprepitant; narrative specifies idiopathic Parkinson disease participants. |

The FDA [Fecal Microbiota Products](https://www.fda.gov/vaccines-blood-biologics/fecal-microbiota-products) page, accessed 2026-11-22, supports classification of disease-treatment fecal microbiota products as biological products. This is a classification reference, not evidence that this trial product is approved or effective for Parkinson disease. Its URL and access date are recorded with NCT06647277. The active-treatment option for prior sham participants is explicit in the downloaded NCT05894343 arm description and corroborated by the [parent protocol, MGT-GAD-025 v6.0, 2023-09-22](https://cdn.clinicaltrials.gov/large-docs/12/NCT05603312/Prot_SAP_000.pdf), accessed 2026-11-22.

All ten decisions carry scope and sensitivity flags. The linked extension should be assessed in a sensitivity analysis excluding related extensions, because distinct registrations are not necessarily independent development programs or new investment decisions. Microbiota treatment, gene/cell therapies, drug delivery and healthy-volunteer bioavailability can also be assessed through alternative scope definitions. A separate registration qualifies under the current distinct-NCT rule; no claim of a separate sponsor investment decision is made.

Only PENDING entries among these ten IDs are changed. The three previously reviewed non-drug records in this review group are left unchanged. Source fingerprints, commercial-lead checks, accepted phases and registration dates are validated before writing. The script preserves prior decisions/notes, creates a backup, retains a batch log, and refuses a changed source protocol. It does not perform sponsor alias reconciliation or country aggregation.

## Indication-link adjudications applied by script 15

Script 15 records eight study-specific inclusions, labelled `LLM_ASSISTED_STUDY_SPECIFIC_INDICATION_REVIEW`. Four registrations explicitly permit Parkinson disease participants within broader disease populations. Four are healthy-volunteer development studies with a Parkinson registry keyword and supplementary primary-source corroboration. These are distinct evidence categories: an eligible Parkinson cohort is not claimed for a healthy-volunteer trial, and eligibility alone does not establish the number of Parkinson participants enrolled.

| NCT registration | Population scope | Parkinson linkage basis |
| --- | --- | --- |
| NCT04208152 | Healthy volunteers | Anle138b registry keyword plus original clinical publication explicitly identifying this registration. |
| NCT03954600 | Healthy volunteers | NPT520-34 registry keyword plus company-authored phase 1 completion release; the release is matched by sponsor, molecule and design and does not itself state the NCT ID. |
| NCT02640729 | Mixed-disease, Parkinson eligible | Nelotanserin inclusion criteria explicitly allow Parkinson disease dementia. |
| NCT05532358 | Healthy volunteers | Anle138b/TEV-56286 registry keyword plus HRA research summary explicitly identifying this registration and Parkinson/MSA development. |
| NCT03750552 | Mixed-disease, Parkinson eligible | Ampreloxetine inclusion criteria explicitly define Parkinson disease participants alongside MSA and pure autonomic failure groups. |
| NCT03325556 | Mixed-disease, Parkinson eligible | Pimavanserin inclusion criteria explicitly admit dementia associated with Parkinson disease among several dementia diagnoses. |
| NCT02606682 | Healthy volunteers | NPT200-11 registry keyword plus company-authored phase 1 completion release, matched by sponsor, molecule, design and enrollment; original preclinical research provides molecule-development context. |
| NCT04095793 | Mixed-disease, Parkinson eligible; active-treatment extension | Child description and continued parent eligibility; parent Study 0170 is NCT03829657 and explicitly admits Parkinson disease. |

### Supplementary indication evidence

This operational clarification supplements registry-only indication fields for the four keyword-linked healthy-volunteer records. A registry keyword alone is insufficient under this rule: a study-specific primary source must also establish the treatment-development link. Source URLs, identifiers, types, access dates and short evidence paraphrases are embedded in the script and retained in the decision register and batch log. Company-authored releases are distinguished from original research publications; they are not independent results verification. All sources below were accessed on 2026-11-22.

- NCT04208152: [Levin et al., original clinical trial publication](https://pmc.ncbi.nlm.nih.gov/articles/PMC9065877/), PMID 35500536, DOI 10.1016/j.ebiom.2022.104021. The original healthy-volunteer trial is explicitly identified as this NCT registration and described in the context of synucleinopathy/Parkinson development.
- NCT03954600: [Neuropore company-authored completion release, 2020-01-13, republished by BioSpace](https://www.biospace.com/neuropore-completes-phase-1-clinical-trial-in-healthy-volunteers-with-npt520-34-a-therapeutic-candidate-aimed-at-treating-parkinson-s-disease-and-amyotrophic-lateral-sclerosis). This links its NPT520-34 healthy-volunteer phase 1 study to Parkinson disease and ALS development. The registry match is an explicit inference from sponsor, molecule and design, not a claimed NCT citation in the release.
- NCT05532358: [UK Health Research Authority research summary](https://www.hra.nhs.uk/planning-and-improving-research/application-summaries/research-summaries/drug-drug-interaction-study-of-tev-56286-qsc206250/), IRAS 1005958, REC 22/FT/0098. The summary identifies the exact NCT registration and connects healthy-volunteer drug interaction testing to potential Parkinson/MSA treatment development.
- NCT02606682: [Neuropore company-authored completion release, 2016-03-22, republished by BioSpace](https://www.biospace.com/neuropore-therapies-announces-successful-completion-of-phase-i-with-its-lead-compound-npt200-11), supported by [original molecule research](https://www.nature.com/articles/s41598-018-34490-9), DOI 10.1038/s41598-018-34490-9. The clinical release describes the same sponsor/molecule, single-dose design and 55 healthy volunteers as the registry; its connection to the NCT registration is an inference. The research article supplies preclinical development context, not evidence of patient benefit.

NCT04095793 explicitly requires completion of Study 0170 and continuation of its inclusion criteria. The frozen registry snapshot identifies NCT03829657 with protocol ID 0170, whose criteria explicitly address Parkinson disease. Script 15 validates the parent protocol fingerprint as well as the child's before applying the decision, retains the parent NCT link, and stores parent inclusion evidence. Treatment extensions are counted as distinct eligible registrations under the current rule and flagged for sensitivity analysis.

New fields distinguish `study_population_scope`, `pd_link_basis` and `pd_cohort_eligible`; these fields concern study design and eligibility, not actual Parkinson enrollment. Healthy-volunteer development, multiple possible development indications, mixed-disease populations, sponsor-supported linkage and linked treatment extensions carry explicit sensitivity flags. Prespecify analyses excluding the externally corroborated healthy-volunteer group and mixed-disease group, and consider a stricter registry-only indication definition. Reassess sponsor eligibility, baseline counts, country union and continuation outcomes for each scope, not just the final regression rows.

Supplementary publications/release dates and evidence access dates do not determine the trial's baseline/follow-up period. Period assignment continues to use the frozen registry First Posted date. Source interpretation is retrospective to the downloaded snapshot and is not an as-known-at-registration reconstruction.

Script 15 updates only PENDING entries, preserves prior decisions and notes, checks dates/phases/commercial leads and source fingerprints, creates a backup before writing, and records all changed IDs and evidence in a timestamped log. It does not merge sponsors or infer unknown geography.

## Sponsor-entity adjudications applied by script 16: first batch

Script 16 reviews 25 sponsor name/class entries covering 30 of the 53 remaining trial records. Twenty-two entries are classified NO under the commercial-company definition, covering 26 trials. Three entries are classified YES, covering four trials. Commercial YES resolves entity type only and does not create a clinical INCLUDE decision. The other 22 sponsor name/class entries, covering 23 trial records, remain for subsequent evidence review.

The company definition includes registered commercial lead organizations that are CROs or corporate healthcare providers, consistent with the earlier Invicro/SocraTec treatment. It is not restricted to companies owning or developing the investigated medicine. This distinction must be explicit in interpretation: registry sponsorship does not establish product ownership or an independent pharmaceutical investment decision. Flag sponsor type for a sensitivity analysis restricted to pharmaceutical/biotechnology product developers.

The San Raffaele classification concerns the Rome/Pisana institution and its corporate financial report, rather than the similarly named Milan hospital. Its corporate legal form is not inferred from the hospital name. The report's financial year end is 2024-12-31; that is not treated as its publication date. Medi Help Line's official clinical/regulatory services company profile is supported by the matching company name and study-director affiliation in the snapshot. OMNI's official company announcement and snapshot website/contact identify a commercial services company; its cannabis trial still requires separate clinical adjudication. No shareholder, collaborator, similarly named clinic or parent company is substituted for the registered lead.

The following entity interpretations are LLM-assisted primary-source reviews. They are not an exhaustive legal-status audit for every historical year. Evidence access date is 2026-11-22; unknown publication dates remain blank. Existing sponsor names/classes, country information, trial IDs and earlier notes remain unchanged. Sponsor aliases and ownership aggregation remain a separate step.

| Registered sponsor | Commercial decision | Trials covered | Entity type | Evidence |
| --- | --- | ---: | --- | --- |
| Shanghai East Hospital | NO | 3 | Public university-affiliated hospital | [Primary source](https://www.easthospital.cn/English/index/about.shtml) |
| Xuanwu Hospital, Beijing | NO | 3 | University clinical medical school / hospital | [Primary source](https://en.ccmu.edu.cn/AboutCMU/AffiliatedHospitals/index.htm) |
| Calibr, a division of Scripps Research | NO | 1 | Nonprofit translational research institute | [Primary source](https://calibr.scripps.edu/our-story/) |
| Center for Neurology, Stockholm | NO | 1 | Public regional healthcare / academic center | [Primary source](https://regionstockholm.varbi.com/se/what:job/jobID:972893/type:job/where:125/apply:1) |
| China Medical University Hospital | NO | 1 | Nonprofit university hospital | [Primary source](https://www.medicaltravel.org.tw/Hospital-Content.aspx?id=51&l=2) |
| Fondazione I.R.C.C.S. Istituto Neurologico Carlo Besta | NO | 1 | Public-law research hospital foundation | [Primary source](https://www.istituto-besta.it/attachments/permanent_download/amministrazione-trasparente/2110/bilancio-preventivo-2026) |
| Fundació Institut de Recerca de l'Hospital de la Santa Creu i Sant Pau | NO | 1 | Hospital research foundation | [Primary source](https://recercasantpau.cat/en/financial-accounting-and-budget-management) |
| HealthPartners Institute | NO | 1 | Nonprofit health-system research institute | [Primary source](https://www.healthpartners.com/institute/about/) |
| Inje University | NO | 1 | University / academic institution | [Primary source](https://www.paik.ac.kr/paik_eng/user/contents/view.do?menuNo=2300022) |
| Maria Sklodowska-Curie National Research Institute of Oncology | NO | 1 | State research institute | [Primary source](https://nio.gov.pl/jednostki-organizacyjne) |
| National Cheng-Kung University Hospital | NO | 1 | National university hospital | [Primary source](https://researchoutput.ncku.edu.tw/en/organisations/national-cheng-kung-university-hospital/) |
| National Neuroscience Institute | NO | 1 | Public healthcare specialty institute | [Primary source](https://www.nni.com.sg/about-nni) |
| Ottawa Hospital Research Institute | NO | 1 | Not-for-profit hospital research corporation | [Primary source](https://ohri.ca/en/who-we-are/organizational-structure) |
| Phramongkutklao College of Medicine and Hospital | NO | 1 | Military medical college / public hospital | [Primary source](https://www.ha.or.th/EN/Hospitals/Certificate%20Status/Details/680) |
| Region Skane | NO | 1 | Regional public authority | [Primary source](https://www.skane.se/en/politics-and-democracy/how-region-skane-is-governed/) |
| Seoul National University Hospital | NO | 1 | National public university hospital | [Primary source](https://www.snuh.org/global/en/about/newsView.do?bbs_no=6813) |
| Taipei Medical University Shuang Ho Hospital | NO | 1 | Ministry-affiliated university hospital | [Primary source](https://www.cdc.gov.tw/En/Category/ListContent/C4w0xUaCBCKzdd6BxDGWcA?uaid=LgG4_1kPzR7S1lAA634XJg) |
| The Foundation for Orthopaedics and Regenerative Medicine | NO | 1 | 501(c)(3) nonprofit research foundation | [Primary source](https://www.thepsci.com/psci-difference-stem-cell.html) |
| The Fourth Affiliated Hospital of Zhejiang University School of Medicine | NO | 1 | University-affiliated hospital | [Primary source](https://www.ezhejiang.gov.cn/eyiwu/2019-11/13/c_342629.htm) |
| Wayne State University | NO | 1 | Public research university | [Primary source](https://gme.med.wayne.edu/wsu) |
| Yonsei University | NO | 1 | University / academic institution | [Primary source](https://www.yonsei.ac.kr/en_sc/1776/subview.do) |
| Zhujiang Hospital | NO | 1 | Public university-affiliated hospital | [Primary source](https://www.smu.edu.cn/english/info/1026/1066.htm) |
| IRCCS San Raffaele Roma | YES | 2 | Corporate private research hospital | [Primary source](https://sanraffaele.it/wp-content/uploads/2025/07/FASCICOLO-2024_IRCCS-SR-Roma-S.r.l.pdf) |
| Medi Help Line | YES | 1 | Commercial clinical research / regulatory services company | [Primary source](https://www.medihelpline.net/about-us) |
| OMNI Medical Services, LLC | YES | 1 | Commercial physician-owned healthcare services company | [Primary source](https://www.omnidoctors.com/post/omni-signs-master-distribution-agreement-with-ryah-group) |

The exact institution names, sponsor classes, associated trial IDs, evidence URLs and paraphrased rationales are embedded in the script and retained in the batch log. Clinical EXCLUDE decisions resulting from documented sponsor NO use `NONCOMMERCIAL_LEAD_SPONSOR` and `DOCUMENTED_SPONSOR_ELIGIBILITY_RULE_V1`. This is a failure of the sponsor eligibility criterion and is not a separate judgment about a trial's clinical merit or its other eligibility criteria.

Only blank sponsor decisions are populated. Any contrary existing YES/NO/UNSURE decision and its notes are preserved and flagged; affected PENDING trials remain unresolved. Existing non-PENDING clinical decisions are also preserved and potential sponsor conflicts are flagged. The script checks the frozen protocol fingerprints and exact trial-to-sponsor keys before writing. It backs up both registers, stages replacement CSVs, and retains a status log to support recovery if a write is interrupted. Safe reruns complete pending exclusions without duplicating entries or overriding prior decisions. The clinical register remains one row per trial, while the sponsor-commercial register remains one row per sponsor name/class key.

## Clinical review after commercial-lead confirmation: script 17

Script 17 assesses four registrations whose lead-company type was confirmed by script 16. Three receive INCLUDE decisions under the current scope. One remains PENDING with a documented unresolved assessment. The method marker is `LLM_ASSISTED_STUDY_SPECIFIC_COMMERCIAL_TRIAL_REVIEW`. Confirmed commercial type alone does not settle clinical eligibility.

| Registration | Decision | Basis |
| --- | --- | --- |
| NCT04220762 | INCLUDE | Phase 2 assigned WIN-1001X dose groups/placebo in early Parkinson disease; motor and nonmotor therapeutic endpoints. Medi Help Line remains the registered lead CRO; product ownership is not inferred. |
| NCT02763137 | INCLUDE | Phase 2 levodopa/carbidopa administration comparison in Parkinson disease. First Posted 2016-05-05 places it in the baseline registration window despite actual completion recorded as 2015-10. |
| NCT04569656 | INCLUDE, scope/timing flags | Phase 2 preparation for Parkinson-related constipation, registered as DRUG. Retained under the registry-based treatment scope; fiber-based preparation is explicitly flagged for a stricter pharmaceutical-scope sensitivity analysis. This classification does not establish medicinal-product approval. |
| NCT03944447 | PENDING | Broad cannabis record with Parkinson in its condition list; the exact qualifying treatment assignment and sponsor responsibilities require clarification. The record is not rejected for lacking a Parkinson-specific endpoint, and its registered interventional classification is not silently replaced with observational. |

The PHGG/sodium-hyaluronate constipation study (NCT04569656) started in 2016 and has actual completion 2016-12-20, while First Posted is 2020-09-30. It therefore meets the existing follow-up registration-window rule. It is not evidence of research newly conducted in 2020. NCT02763137 similarly registers after reported actual completion. These examples reinforce that the primary outcome concerns additional eligible registrations, not necessarily newly initiated research or new investment decisions.

Script 17 stores `registration_timing_flag`, the reported completion date and its ACTUAL/ESTIMATED type. A partial completion month/year is compared as a date interval, rather than being converted into an invented exact day. Estimated completion is not treated as proof of actual completion. These flags do not alter the First Posted period rule. Before the final regression, derive the same timing flags uniformly across the entire eligible cohort and assess sensitivity to retrospective registrations. Recompute sponsor eligibility, baseline trial volume, country union and continuation for any alternative scope.

For OMNI, an [applicant-authored 2022 proposal hosted by Michigan](https://www.michigan.gov/cra/-/media/Project/Websites/cra/Grant-Information/FY22-VMR-Grant-Program---Received-Proposals/Omni-Medical-Services-2022.pdf?hash=A94BA79FBA439421B0083AEF765C406B&rev=cd3353af98144172960ef43292413176), accessed 2026-11-22, distinguishes nonprofit OMNI Medical Services Inc. from a clinic-operating LLC. Study responsibilities need clarification. The saved registry names the LLC as lead and Inc. as collaborator; this review retains those roles and the existing LLC entity decision. It does not merge the two entities or infer a completed intervention, regulatory approval or grant award from the proposal. This is supplementary evidence, separate from the frozen registry fields.

The unresolved cannabis assessment is recorded with reason `TREATMENT_DESIGN_AND_SPONSOR_RESPONSIBILITY_REVIEW`. Its positive Parkinson condition label is retained. Absence of a disease-specific endpoint is not introduced as a new exclusion criterion, which would be inconsistent with the previously defined healthy-volunteer and mixed-disease scope. Further protocol/assignment and responsibility evidence is needed to resolve this particular record.

Script 17 verifies source fingerprints, dates, phases and confirmed commercial decisions before writing. It changes only PENDING rows, appends to existing notes, backs up the register, and stores all four interpretations in a batch log. Repeated execution leaves even the already-recorded PENDING assessment unchanged. Earlier INCLUDE/EXCLUDE decisions are preserved. Expected remaining unresolved records after this batch are one commercial-trial assessment and 23 further sponsor-review records. No regression or final sponsor aggregation is performed by this step.

## Remaining sponsor-entity assessments: script 18

Script 18 assesses the 22 sponsor name/class entries covering the 23 trial records left for sponsor review after script 17. Seventeen sponsor entries are classified NO, covering 18 trial records. Two entries are classified YES (ClusterXStem-Costa Rica and Torre Medica Sante), covering two records. Three entries receive UNSURE assessments and remain unresolved (Cedar Valley Digestive Health Center, Istanbul Medipol University Hospital and The Neurology Center). The previously unresolved OMNI clinical assessment is outside this sponsor batch and remains unchanged.

A sponsor NO creates an EXCLUDE decision only for a PENDING clinical row belonging to that registered lead. A sponsor YES confirms company type but does not create an INCLUDE decision. Sponsor UNSURE is unresolved and must not be treated as NO or as a clinical EXCLUDE. Expected totals after this batch are 321 INCLUDE, 256 EXCLUDE and 6 PENDING: three commercially confirmed records still requiring clinical review (including OMNI), plus three sponsor-identity cases.

### Evidence and unresolved identities

The batch records each evidence URL, its access mode, supplementary source locations and a paraphrased entity rationale. Access date is 2026-11-22. Directly retrieved primary documents are distinguished from indexed excerpts of primary official sources. An indexed official excerpt is not described as inspection of the full document. CIREN classification uses government-authored gazette text consulted through a republication/index; the original-host PDF was unavailable. Unknown publication dates remain blank. These are documented LLM-assisted entity interpretations, not a comprehensive historical legal-status audit.

- Cedar Valley: first-party billing materials distinguish a hospital-based clinic from physicians employed by Cedar Valley Medical Specialists. The latter's physician-owned status is not automatically assigned to the separately named registered lead. The exact sponsor entity needs clarification.
- Istanbul Medipol: primary university and hospital-group material distinguishes foundation/university hospital documentation and corporate-group documentation. The generic registered hospital label does not identify the responsible legal entity sufficiently for a final company-type decision.
- The Neurology Center: the frozen record is tied to Houston, while the study protocol names Carolina Longevity Institute as sponsor. A similarly named Houston professional practice is a plausible candidate, but direct legal-entity and responsibility matching remains incomplete. Neither an unrelated practice nor the collaborator is substituted for the registered lead.

ClusterXStem-Costa Rica is matched to the Costa Rica S.A. named in the indexed official corporate notice dated 2023-07-28 (legal identifier 3-101-807561). It is not merged with ClusterXStem Inc. or a Chilean affiliate. Torre Medica Sante is matched through the government hospital directory's corporate operator/address and municipal employer/hospital-brand evidence. This is a company-type interpretation of the registered hospital brand, not an assertion about ownership of the investigated medicines.

| Registered sponsor | Commercial decision | Trials covered | Entity interpretation | Evidence |
| --- | --- | ---: | --- | --- |
| ASST Gaetano Pini-CTO | NO | 1 | Public-law regional healthcare institution | [Source](https://www.asst-pini-cto.it/sites/default/files/amministrazione-trasparente/disposizioni-generali/piano-triennale-prevenzione-corruzione-trasparenza/2023-2025/PIAO-2023-2025.pdf) |
| Ain Shams University | NO | 1 | University / academic institution | [Source](https://services.asu.edu.eg/en) |
| Belarusian Medical Academy of Post-Graduate Education | NO | 1 | State postgraduate medical education institution | [Source](https://t.me/s/minzdravbelarus?before=7618) |
| Brigham and Women's Hospital | NO | 1 | Nonprofit academic hospital | [Source](https://www.chiamass.gov/wp-content/uploads/docs/r/hospital-profiles/2022/brig-and-wom.pdf) |
| Dongzhimen Hospital, Beijing | NO | 1 | University clinical medical school / hospital | [Source](https://english.bucm.edu.cn/schools_hospitals/Hospitals/62491.htm) |
| El Instituto Nacional de Neurologia y Neurocirugia Manuel Velasco Suarez | NO | 1 | National public health research institute | [Source](https://ccinshae.salud.gob.mx/red-de-institutos-y-hospitales/instituciones/instituto-nacional-de-neurologia-y-neurocirugia-manuel-velasco-suarez/) |
| International Center for Neurological Restoration, Cuba | NO | 1 | Public budgetary health research institution | [Source](https://www.directoriocubano.com/servicios/gaceta-oficial/2019/ordinaria/50/) |
| London Health Sciences Centre Research Institute OR Lawson Research Institute of St. Joseph's | NO | 1 | Hospital-based academic research institutes | [Source](https://www.lhsc.on.ca/doc/annual_report/2024/London%20Health%20Sciences%20Centre%20AUD%20%28March%2031%202024%29%20-%20No%20signatures%20unsecured.pdf) |
| Massachusetts General Hospital | NO | 1 | Nonprofit academic hospital | [Source](https://because.massgeneral.org/give/f1554901/) |
| Milton S. Hershey Medical Center | NO | 1 | Nonprofit academic hospital corporation | [Source](https://bpb-us-e1.wpmucdn.com/sites.psu.edu/dist/7/64540/files/2020/02/may22013glrpagenda.pdf) |
| National Taiwan University Hospital | NO | 1 | Public national university hospital | [Source](https://www.medicaltravel.org.tw/Hospital-Content.aspx?id=1&l=2) |
| North Bristol NHS Trust | NO | 1 | Statutory public NHS trust | [Source](https://www.legislation.gov.uk/uksi/1999/625/pdfs/uksi_19990625_en.pdf) |
| Sheffield Teaching Hospitals NHS Foundation Trust | NO | 1 | Public NHS foundation trust | [Source](https://www.england.nhs.uk/wp-content/uploads/2019/04/sheffield-teaching-hospital-nhs-ft-constitution.pdf) |
| St. Joseph's Hospital and Medical Center, Phoenix | NO | 2 | Nonprofit healthcare hospital | [Source](https://www.commonspirit.careers/job/phoenix/program-manager-community-spiritual-care/35300/102566335776) |
| Suzhou Municipal Hospital of Anhui Province | NO | 1 | Public nonprofit municipal hospital | [Source](https://www.ahsz.gov.cn/site/tpl/150901851?columnId=167470091) |
| University of Jordan | NO | 1 | Public university / academic institution | [Source](https://mohe.gov.jo/EN/List/Official_Jordanian__Universities_) |
| Xiangya Hospital of Central South University | NO | 1 | Public university-affiliated hospital | [Source](https://www.nhc.gov.cn/wjw/xwdt/201810/467afa1b93f14a70a3d513c124845215.shtml) |
| ClusterXStem-Costa Rica | YES | 1 | Commercial biotechnology company | [Source](https://www.imprentanacional.go.cr/gaceta/?date=28%2F07%2F2023) |
| Torre Médica Santé | YES | 1 | Commercial private hospital operator | [Source](https://www.gob.mx/cms/uploads/attachment/file/321039/HOSPITALES.pdf) |
| Cedar Valley Digestive Health Center | UNSURE | 1 | Clinic versus hospital / physician-group identity unresolved | [Source](https://cedarvalleygi.com/wp-content/uploads/2016/08/CVGastro-FAQ-Form-final.pdf) |
| Istanbul Medipol University Hospital | UNSURE | 1 | University hospital versus corporate hospital entity unresolved | [Source](https://medipol.com.tr/kurumsal/kisisel-verilerin-korunmasi) |
| The Neurology Center | UNSURE | 1 | Houston practice legal identity / sponsor responsibility unresolved | [Source](https://cdn.clinicaltrials.gov/large-docs/57/NCT04202757/Prot_000.pdf) |

The noncommercial classifications include direct evidence from a Massachusetts government hospital profile for Brigham and Women's Hospital, Penn State governance material concerning the nonprofit Hershey Medical Center itself, the North Bristol statutory establishment order, Sheffield's NHS constitution, a Taiwan public-hospital ownership profile, and the Phoenix hospital's own nonprofit description. Institutional-type decisions retain exact registry names. The two names within the London research-institute OR label are not converted into a legal merger. Suzhou in Anhui is distinguished from the similarly romanized city/hospital in Jiangsu.

Script 18 stores the source-access distinction in `evidence_access_mode` and additional locations in `supplementary_evidence_json`. It preserves every existing nonblank sponsor decision, flags contrary decisions, and leaves affected clinical rows unresolved. Earlier INCLUDE/EXCLUDE decisions and notes are preserved. Raw protocol fingerprints and exact trial-to-sponsor keys are validated before writing. Both registers receive backups, staged writes and an interruption-recovery log. Repeated execution does not duplicate assessments or treat the three existing UNSURE values as new changes. All uncertainty must still be resolved or explicitly addressed in a documented sensitivity framework before reporting a final sponsor-level model.

## Clinical review of the two sponsors confirmed by batch 18: script 19

Script 19 records two study-specific INCLUDE decisions after the commercial identity confirmations from script 18. The method marker is `LLM_ASSISTED_STUDY_SPECIFIC_CONFIRMED_TRIAL_REVIEW`. Both decisions concern the registered treatment-development design and the frozen source record. The original intervention labels, sponsor names/classes and study dates are retained.

| Registration | Registered lead | Treatment evidence | Decision |
| --- | --- | --- | --- |
| NCT06141317 | ClusterXStem-Costa Rica | Interventional phase 1/2 randomized cell-treatment study in Parkinson disease, with an experimental PASC arm and a saline-control arm. The active treatment is registered as BIOLOGICAL. | INCLUDE |
| NCT04730245 | Torre Medica Sante | Interventional phase 1 single-group treatment study in Parkinson disease. The administered sodium-phosphate enema, oral rifaximin and polyethylene-glycol regimen is registered as DRUG and assesses motor complications. This regimen modifies microbiota through medicines; it is not a fecal-transplant intervention. | INCLUDE |

The cell-treatment record has First Posted 2023-11-21, actual start 2023-06-23 and actual completion 2025-09-01. It belongs to the 2020-2024 registration period, even though treatment follow-up completed later. Its first-public-posting-after-start flag is retained. Biological properties and treatment effects described by the registry are not independently established by the eligibility decision.

The Torre record has First Posted 2021-01-29 and actual completion 2020-03-30. It also belongs to the 2020-2024 registration period, with a first-posting-after-actual-completion flag. It is not interpreted as research newly performed in 2021. The single-group design and healthcare-provider lead are separately flagged for sensitivity assessment. Date flags remain examples of the operational definitions; the same date comparisons must be derived for the complete cohort before a timing sensitivity analysis is reported.

For both records, script 19 independently checks frozen protocol fingerprints, accepted phases, interventional type, the First Posted window, the documented sponsor YES decision and the exact reviewed active-treatment name/type. Source evidence includes dates, design, trial arms, interventions and the study descriptions. The exact active treatment is checked rather than relying on the presence of an inactive BIOLOGICAL control entry.

Only PENDING rows are updated. Existing notes are appended to, and earlier INCLUDE/EXCLUDE decisions are preserved. A backup and batch log precede/report changes. Repeated execution makes no further changes. Expected totals are 323 INCLUDE, 256 EXCLUDE and 4 PENDING. The four unresolved records are NCT03944447 (OMNI clinical design/responsibility assessment), NCT06460038 (Cedar Valley identity), NCT04044131 (Medipol identity), and NCT04202757 (The Neurology Center identity/responsibility). They remain unresolved for further evidence review or an explicitly documented sensitivity framework; no final sponsor table or regression is created by script 19.

## Sponsor identity preparation and unresolved-record impact: script 20

Script 20 creates preparation reports from the saved raw snapshot, clinical review pack, clinical decision register and commercial review register. It does not amend either decision register. At the state following script 19, there are 323 INCLUDE, 256 EXCLUDE and 4 PENDING trial records. Included registrations comprise 182 baseline-period and 141 follow-up-period records before sponsor-name reconciliation.

The unresolved trials have different possible roles in the study:

| Registration | First Posted | Period | Remaining question |
| --- | --- | --- | --- |
| NCT03944447 | 2019-05-09 | Baseline | Treatment design and sponsor responsibility |
| NCT04044131 | 2019-08-05 | Baseline | Registered hospital's commercial legal identity |
| NCT04202757 | 2019-12-18 | Baseline | Registered practice identity and sponsor responsibility |
| NCT06460038 | 2024-06-14 | Follow-up | Registered clinic versus hospital/physician-group identity |

These dates are taken from the frozen registry, not inferred from trial start dates. None of the four registered sponsor names has an included exact-name match in the current clinical register. The three baseline records could therefore add baseline sponsors under an exact-name analysis if ultimately eligible. The follow-up-only record cannot contribute a new baseline sponsor by itself; it could affect continuation if an alias links its lead to a baseline sponsor. These are conditional possibilities, not identity findings or final exclusion decisions.

The reports are written to `data/processed/<snapshot>/20_sponsor_preparation/`:

- `sponsor_name_inventory.csv`: one row per exact registered lead-name/class pair among INCLUDE or PENDING trials. The present extract has 162 such entries, including 89 with at least one included baseline registration. These numbers are not final counts of canonical sponsors. Period counts, trial IDs, recorded commercial decisions and entity-review hints support the next review.
- `unresolved_trial_impact.csv`: all current PENDING records, their periods, reported geography, exact-name matches and possible roles in the model dataset. PENDING is retained explicitly.
- `possible_sponsor_name_pairs.csv`: incomplete suggestions based on shared distinctive words or similar distinctive text. Generic company and sector terms are removed only for this suggestion step. The present extract yields 10 suggestions. A suggestion is not evidence that two names represent one entity. A missing suggestion is not evidence that two names represent different entities; rebrands with dissimilar names require separate review. Neither parents nor subsidiaries are automatically merged.
- `preparation_manifest.json`: input and output SHA256 hashes, method version, counts, creation time and limitations. CSV reports are regenerated on rerun and are not manual decision registers.

Registry INDUSTRY labels are explicitly distinguished from documented commercial decisions. Entity-type wording such as Foundation or University is a prompt to inspect the entity, not an automatic reclassification. In particular, a registry INDUSTRY label does not independently establish historical for-profit status. Sponsor identity and any commercial-type corrections need evidence and their own recorded decisions before the final analysis.

The script checks trial-key consistency, snapshot labels, raw-to-pack sponsor/date agreement, any recorded source-protocol hashes and INCLUDE/commercial-decision conflicts. Exact names/classes remain separate. Validation against the matching working extract checked stable report CSVs on rerun, retained PENDING records and unchanged input registers. The reports do not fit a regression or resolve missing geography.

Unresolved eligibility should be resolved by further evidence or addressed through explicitly labelled sensitivity scenarios. Scenario assignments must remain separate from the actual PENDING decisions. For each scenario, recompute sponsor eligibility, baseline trial counts, baseline country union and continuation after applying the documented identity mapping. Do not assume a maximum/minimum set of inclusions produces mathematical bounds on the regression coefficient.

## Provisional sponsor identity map: script 21

Script 21 creates `sponsor_identity_map.csv`, `sponsor_identity_cases.csv` and `sponsor_entity_followup.csv` in the snapshot's review folder. Its manifest is saved as `sponsor_identity21_manifest.json` in the processed folder. The method is `LLM_ASSISTED_SPONSOR_IDENTITY_21_V1`; evidence was accessed on 2026-11-22. These are documented LLM-assisted interpretations, not independent human legal adjudications. Neither clinical nor commercial decisions are amended by this script.

The analysis convention is the registered lead entity with documented name/issuer continuity. A shared corporate brand, product, collaborator, current parent or trial site does not automatically establish that two registered leads are one sponsor. A separate corporate-group sensitivity mapping may be specified later. Current registry names and current ownership descriptions are not assumed to be the names or owners at original registration.

The current mapping has 162 registered name/class rows and 158 provisional sponsor IDs. Four alias groups are combined. Eighty-eight IDs have at least one currently included baseline registration, compared with 89 exact-name/class entries before mapping. The baseline reduction is the Axovant/Sio combination. These counts do not establish a final analysis cohort; clinical uncertainty, commercial-type correction, unresolved identities and geography remain to be addressed.

### Combined labels and evidence

| Registered labels | Mapping basis | Primary evidence |
| --- | --- | --- |
| Contera Pharma / Contera Pharma A/S | Study-specific identity inference: saved NCT03956979 has EudraCT 2017-003415-19 and protocol JM-010CS03; that exact EU record names Contera Pharma A/S. The company's contact page uses both forms. | [EU trial results](https://www.clinicaltrialsregister.eu/ctr-search/trial/2017-003415-19/results), [company contact page](https://conterapharma.com/contact/) |
| UCB Biopharma S.P.R.L. / UCB Biopharma SRL | Documented legal-form/name change retaining the same entity and company number, effective 2019-10-01. The dated PDF's first page was visually inspected. | [UCB supplier notice dated 2019-12-04](https://www.ucb.com/_up/ucb_com_our_company/documents/ENG_20191204_UCB_Biopharma_SRL_Communication.pdf) |
| Axovant Sciences Ltd. / Sio Gene Therapies | Documented issuer continuity through Axovant Gene Therapies and November 2020 Bermuda-to-Delaware domestication/name change. Retain a sensitivity flag for this continuity convention. This case was not identified by the name-similarity suggestions. | [Issuer SEC filing](https://www.sec.gov/Archives/edgar/data/1636050/000163605020000091/siox-20200930.htm) |
| Cerevance / Cerevance Beta, Inc. | Study-specific identity inference: the HRA summary explicitly names both NCT06553027 and Cerevance Beta, Inc. This maps the one generic Cerevance lead in this extract; it is not a group-wide identity rule. | [HRA trial summary](https://www.hra.nhs.uk/planning-and-improving-research/application-summaries/research-summaries/phase-3-study-of-cvn424/) |

Contera and Cerevance are cross-register inferences for particular studies. UCB is a documented entity-preserving name/form change. Axovant/Sio uses issuer continuity across a domestication. The evidence types remain distinct in the case register, rather than being described as four identical kinds of legal proof. The later HRA opinion supports snapshot identity, not knowledge available in 2019. Alternative identity scenarios should distinguish these evidence types.

### Names retained separately

The ten text-similarity suggestions plus the additional Axovant/Sio case produce eleven case entries. The four combined groups above leave seven suggested pairs with separate IDs:

- Hong Kong WD and Shanghai WD: the [company's own history](https://en.wdpharma.com/list-history.html) identifies parent and subsidiary companies established in 2015 and 2016.
- MDD US Operations and Supernus: the [issuer's subsidiary exhibit](https://www.sec.gov/Archives/edgar/data/1356576/000135657625000017/supn-ex21.htm) lists the LLC separately. A parent descriptor inside the current lead-name string is retained as source text and is not treated as proof of ownership in 2015.
- Sumitomo Pharma America and Sumitomo Pharma Co.: the [2023 company notice](https://www.sumitomo-pharma.com/news/20230620.html) distinguishes the US company from the Japanese parent and records the Sunovion name change. They receive separate registered-entity IDs.
- The two Bial labels: shared-brand contact entries provide a review lead but insufficient evidence for one legal identity. Dynamic contact details and the linked full financial report were unavailable; indexed primary names are distinguished from full-page inspection. The provisional map retains separate IDs and an unresolved relationship note.
- The two Yiling labels: the saved phenlarmide program/site links do not establish the lead legal entity. An [indexed issuer-report excerpt](https://static.cninfo.com.cn/finalpage/2026-08-29/1225527198.PDF) also names a US YiLing Pharmaceutical INC subsidiary. The shortened registry name is therefore not assigned to either that subsidiary or the Chinese parent without further study-specific evidence. Separate IDs and an unresolved identity scenario are retained. Full report inspection is not claimed.
- BioVie/Biotie and Vitalgen/VistaGen: spelling similarity alone is insufficient. No positive alias evidence was established in this review; the names remain separate. This is not a comprehensive legal finding that no relationship exists.

All other rows retain an explicit `EXACT_REGISTERED_NAME_PROVISIONAL` rule. Those default rows are not individually verified legal identities, and the review is not an exhaustive search for all renames or ownership events. Internal sponsor IDs are deterministic analysis identifiers, not official company registration numbers. Original lead spelling and class remain separate columns.

### Commercial-type correction identified but not applied

Hope Biosciences Research Foundation is labelled INDUSTRY in the frozen registry, and its two records (NCT04928287 and NCT04995081) currently remain INCLUDE. However, the foundation's [own organizational description](https://www.hopebio.org/about) identifies it as a nonprofit in Sugar Land, while its [homepage](https://www.hopebio.org/) provides EIN 84-3802908. The publicly posted [HBPD03 protocol](https://cdn.clinicaltrials.gov/large-docs/87/NCT04928287/Prot_000.pdf) distinguishes the foundation and Hope Biosciences LLC. The registered foundation must not be silently replaced by that LLC.

This evidence identifies a needed correction to reliance on the registry INDUSTRY category. Script 21 flags the entity and both trial IDs in `sponsor_entity_followup.csv` and marks the map row `commercial_review_required=YES`. It does not change the two INCLUDE rows or create a commercial NO decision: that correction requires an explicit audit trail preserving the previous decisions and rationale. Clinical totals after running script 21 therefore still read 323 INCLUDE, 256 EXCLUDE and 4 PENDING. They must not be described as 323 finally eligible commercial-lead trials. A final commercial-sponsor dataset must address this flag before analysis.

The script verifies script-20 input/output fingerprints and the exact trial sets covered by the four alias rules. It blocks automatic extension to additional generic-brand trials. Existing identity/case/follow-up files with differing content are preserved and cause a review message rather than being overwritten. Validation checked alias combinations, distinct parent/subsidiary IDs, retained unresolved cases, unchanged clinical/commercial registers, stable repeated outputs, stale-input rejection and preservation of manual edits. No regression is fitted by this step.

## Explicit noncommercial-lead correction: script 22

Script 22 records the foundation correction identified in script 21. Hope Biosciences Research Foundation receives a commercial NO decision, supported by the same matched first-party nonprofit descriptions and HBPD03 protocol evidence. The saved registry INDUSTRY label remains unchanged. The foundation is retained as the registered lead and is not merged with Hope Biosciences LLC. These are LLM-assisted interpretations of matched entity evidence, not an independent historical legal-status certification.

The two trial records affected are NCT04928287 (First Posted 2021-06-16) and NCT04995081 (First Posted 2021-08-06). Both were previously included by `STRUCTURED_ELIGIBILITY_RULE_V1`, which relied on the INDUSTRY category as a commercial-lead indicator. Script 22 explicitly changes those two decisions to EXCLUDE with reason `NONCOMMERCIAL_REGISTERED_LEAD_CORRECTION` and method `LLM_ASSISTED_NONCOMMERCIAL_LEAD_CORRECTION22`. Their Parkinson treatment-development evidence is retained; the exclusion concerns the school's commercial-lead requirement. The broader NeuroSensia source can retain nonprofit-sponsored studies outside this school cohort.

Expected totals after the correction are 321 INCLUDE, 258 EXCLUDE and 4 PENDING. The four unresolved NCT IDs are unchanged. The foundation's identity row retains its sponsor ID, name, alias rules and manual notes, while its commercial review flag is closed with a recorded NO resolution. Its entity-follow-up entry is marked `RESOLVED_NONCOMMERCIAL_LEAD_CORRECTION22`. All other sponsors' decisions and identity mappings are preserved. The map retains its historical rows, including the excluded foundation; row count alone is not the analysis-cohort count.

The new commercial register entry is keyed by the exact foundation name and original INDUSTRY class. An existing manual NO classification is preserved. A contrary nonblank commercial decision stops this specific correction rather than being overwritten. Trial changes are restricted to the two originally generated INCLUDE decisions or a matching already-recorded correction; other decisions stop the operation for review.

Before writing, script 22 verifies frozen protocol fingerprints, exact lead names/classes, snapshot labels, target keys and current register contents. Four registers receive exact-byte backups: commercial review, clinical decisions, identity map and entity follow-up. Original clinical rows and corrected rows are stored in `nonprofit_correction22_transaction.json`, together with sources, rationale, before/after file hashes and the unchanged pending IDs. Clinical notes are appended to rather than replaced; selected previous decision fields are also retained on the corrected rows. Raw files and recorded sponsor IDs are not edited.

The transaction log is written with PREPARED status before register replacement and COMPLETE status afterward. If an open CSV or interrupted write prevents completion, rerunning checks every affected file against its logged before/after hash before finishing the prepared replacements. An intervening edit blocks recovery and is preserved. An already completed correction makes no further changes on rerun. The script does not provide an atomic filesystem transaction across all four files; its staged files, backups and log make a partial write detectable and recoverable.

Validation checked exact backup bytes, the two intended corrections, retained prior notes and unrelated rows, unchanged pending IDs and sponsor IDs, repeat-run stability, contrary manual-decision protection, recovery after a simulated file lock, and preservation of an intervening identity-map edit. Reports from scripts 20 and 21 remain records of their earlier preparation stages; the correction log documents the later changes. Subsequent aggregation must use the current clinical/commercial registers and identity map, rather than the earlier inventory counts.

This correction supplies a concrete example of why a registry category and an automated eligibility interpretation require verification. The original generated INCLUDE decisions, matching nonprofit evidence and recorded correction can support the paper's required discussion of an incorrect or misleading model-assisted output after the student independently verifies and describes the example.

## Provisional sponsor-level tables: script 23

Script 23 creates one row per mapped sponsor with at least one included registration first posted during 2015-2019. It reads the current clinical/commercial registers, current identity map, entity follow-up register and saved raw snapshot. It also checks that any script-22 correction log is complete. It does not edit those sources or fit a regression. All generated tables remain provisional, with the limitations from eligibility, identity and scope review retained.

The recorded-INCLUDE-only reference uses 321 trial registrations: 182 first posted in the baseline window and 139 in the follow-up window. These map to 88 baseline sponsors under the current identity convention. Sixty-five other mapped sponsors have included follow-up registrations but no included baseline registration; they are outside the baseline-defined sponsor cohort and remain traceable in the trial audit. Twenty-seven of the 88 baseline sponsors have at least one included 2020-2024 registration. These are descriptive snapshot counts, not model estimates.

The main columns are defined as follows:

| Column | Derivation |
| --- | --- |
| baseline_trial_count | Number of distinct eligible NCT records first posted from 2015-01-01 through 2019-12-31, inclusive. |
| log1p_baseline_trial_count | Natural logarithm of one plus the baseline trial count. |
| baseline_reported_country_count | Size of the union of reported country labels across all baseline records. |
| international_reach | 1 for at least two observed baseline country labels; 0 for exactly one label with no flagged country gaps; blank when reach remains unknown. |
| followup_trial_count | Number of distinct eligible NCT records first posted from 2020-01-01 through 2024-12-31, inclusive. |
| continuation | 1 when followup_trial_count is positive; 0 when none is found under the stated snapshot, scope and identity convention. |

International reach is a portfolio measure: two single-country baseline trials in different countries qualify even if neither individual trial is multinational. Follow-up countries are not used in the baseline union. Source locations may themselves have been updated after first posting; this is not a reconstruction of information available at the end of 2019. Country labels are counted as recorded by ClinicalTrials.gov, including its separately recorded jurisdictions/territories. They are not silently converted into a sovereign-state classification. Any alternate geographic-unit coding must be separately documented and reassessed for its effect on the binary variable.

A trial has flagged country gaps if it has no reported locations or any reported location lacks a country. Twelve reference sponsors have at least one such baseline record. Six of them nevertheless already list at least two country labels and retain reach = 1. The other six have unknown reach. Thus the reference table contains 37 sponsors with reach = 1, 45 with reach = 0 and 6 unknown. The separate provisional regression input contains the 82 classifiable rows; it is not described as a set with complete location reporting. Excluding the unknown-reach sponsors is a provisional modeling choice whose sensitivity must be assessed, not an assertion that missingness is harmless.

### Outputs and unresolved eligibility scenarios

Reports are saved in `data/processed/<snapshot>/23_sponsor_dataset/`:

- `sponsor_analysis_provisional.csv`: all 88 reference sponsor rows, including the six unknown reach values.
- `regression_input_known_reach_provisional.csv`: 82 reference rows with classifiable reach for a first provisional model.
- `sponsors_unknown_reach.csv`: six reference rows requiring missing-geography assessment, with source trial IDs.
- `trial_aggregation_audit.csv`: all 583 clinical-register rows, including INCLUDE, EXCLUDE and PENDING decisions, source dates/countries, commercial-decision basis, identity rules, timing flags and protocol hashes. Excluded Hope records remain traceable here.
- `pending_trial_impact.csv`: the four actual PENDING records and their conditional roles under the current identity map.
- `eligibility_scenario_assumptions.csv`: 16 explicit hypothetical assignments for the four pending records, with cohort counts and NCT IDs admitted/omitted under each assignment.
- `eligibility_scenario_sponsors.csv`: recomputed sponsor tables for every assignment, including the reference. Under the current map, the baseline cohort ranges from 88 to 91 sponsors. These are conditional membership counts, not bounds on an odds ratio or regression coefficient.
- `sponsor_dataset_codebook.md`: definitions, output descriptions and limitations.
- `sponsor_dataset_manifest.json`: method, input/output hashes, summary counts, pending-ID bit order, limitations and completion status.

E0000 is the reference containing recorded INCLUDE trials only, with no unresolved record admitted to that working cohort. E1111 hypothetically admits all four pending records. The four trials remain PENDING in the actual registers and trial audit in every case. Every assignment recomputes baseline membership, trial volume, country union and continuation. Three of the pending trials can add baseline sponsors; the fourth is follow-up-only under the current map. A later identity correction could change that role. Holding identities fixed for these 16 eligibility scenarios does not settle the Bial/Yiling relationship questions or replace separate identity and clinical-scope sensitivity work. Each scenario is a separate hypothetical dataset; repeated sponsors across scenarios are not additional independent observations to pool into one regression.

First Posted, rather than study start or update date, determines period membership. Actual completion dates reported only by month/year are treated as intervals for late-registration flags. Estimated completion is not evidence of actual completion. The same comparison is derived across the trial audit, rather than only for selected examples from earlier review batches. A structured healthy-volunteers-allowed indicator and previously recorded scope/sensitivity flags are retained as audit fields; their absence is not a new independent confirmation of clinical scope.

The script validates unique keys, raw-to-register sponsor matches, any recorded protocol fingerprints, identity-map scope and unresolved/contrary commercial flags. An INCLUDE trial with a commercial NO/UNSURE or a remaining commercial review flag blocks the build. Default INDUSTRY labels are distinguished from documented entity decisions. Input registers are checked for changes before report publication. Reports have a PREPARED/COMPLETE manifest and hashes; a downstream model must check completion and hashes before reading them. Generated reports are regenerated on rerun and are not places to record manual review decisions.

Validation checked 88 unique reference rows, agreement with source trial sets/counts, retained unknown geography and pending decisions, the excluded foundation, all 16 recomputed scenarios, unchanged source registers and repeat-run stability. Constructed examples verified country unions across baseline trials, isolation from follow-up geography, retained uncertainty for incomplete single-country portfolios, positive reach despite additional missing-country records, changes in membership/continuation under hypothetical eligibility, the natural-log transformation and interval-aware completion comparisons.

## First provisional logistic regression: script 24

Script 24 fits the prespecified sponsor model using the 82 reference sponsors with classifiable international reach. Twenty-six have continuation = 1; the 27th continuer in the full 88-row reference cohort has unknown reach and is retained in the geography sensitivity work. This is a provisional association analysis of the downloaded snapshot, not a finalized cohort or validated prediction system.

The specification is `logit(p_i) = beta_0 + beta_1 international_reach_i + beta_2 ln(1 + baseline_trial_count_i)`. Statsmodels Logit maximizes the independent-sponsor Bernoulli likelihood, with an explicitly included intercept. The script uses `from statsmodels.discrete.discrete_model import Logit` rather than the broader API import that previously encountered the Windows application-control problem. No penalized model is silently substituted for ordinary maximum likelihood.

The generated `regression_explanation.md` derives the Bernoulli likelihood, its log likelihood, score and Hessian. Model-based coefficient covariance uses inverse observed information. Reported coefficient intervals are two-sided 95% Wald normal intervals. International-reach OR and its interval exponentiate the corresponding log-odds estimate/endpoints. The intercept's exponent is labelled odds at zero predictors, not an odds ratio; zero earlier count is outside this baseline cohort. The volume OR represents a one-unit change in ln(1 + count), not one additional trial. The multiplier comparing counts n_a and n_b is `((1+n_b)/(1+n_a))^beta_2`.

### Reference estimates and interpretation

The verified fit gives international-reach beta approximately -0.037028, adjusted OR 0.963649, 95% Wald interval [0.313517, 2.961944], and Wald p approximately 0.948467. This near-one point estimate has a wide interval compatible with substantially lower or higher odds. It neither verifies the positive hypothesis nor establishes no association. The original hypothesis and predictors remain prespecified despite the result. These are snapshot associations; resource differences, registry updates, selection and identity uncertainty prevent causal interpretation.

For the adjusted probability contrast, each model sponsor's earlier trial count is held at its observed value while reach is set once to 0 and once to 1. The two sets of probabilities are averaged over the same 82 sponsors. Estimated means are approximately 0.320669 under reach 0 and 0.313193 under reach 1. Their difference is -0.007476, or -0.7476 percentage points, with 95% delta-method interval [-23.3606, 21.8654] percentage points. The gradient is the average of `p1(1-p1)x1 - p0(1-p0)x0`; its variance is `g^T Cov(beta) g`. These intervals condition on the empirical volume distribution, the sample, mapping and model; they do not integrate registry or scenario uncertainty. Normal-approximation intervals are not silently clipped to parameter bounds.

### Benchmarks, diagnostics and sensitivity

Intercept-only and earlier-volume-only benchmarks use exactly the same 82 sponsors. The full versus intercept-only likelihood-ratio statistic is approximately 5.114659 on 2 degrees of freedom (p approximately 0.077511). Full versus earlier-volume-only is approximately 0.004184 on 1 degree of freedom (p approximately 0.948427). The first comparison concerns both slopes together; the second concerns the incremental international-reach term. AIC, BIC, log loss and Brier scores are labelled in-sample fit quantities. No out-of-sample predictive comparison is reported by this script.

Checks include full design rank, convergence, finite estimates/covariance, small per-observation score, positive observed information and a scaled linear-program diagnostic for complete/quasi separation. With `A = diag(2y-1) X`, after positive column scaling, the diagnostic maximizes `sum(A b)` subject to `A b >= 0` and `||b||_1 <= 1`, representing b by nonnegative positive/negative parts. A positive optimum above 1e-7 is flagged as a separating direction. This is a numerical diagnostic, not an exact-arithmetic certificate. The use of linear programming for separation is supported by the detectseparation documentation/Konis reference; this script implements the stated bounded directional check, not that R package. Failed ordinary fits are explicitly recorded rather than reported as finite estimates.

The 16 eligibility scenarios are each fitted separately under three geography policies: classifiable reach only, unknown reach hypothetically assigned 0, and unknown reach hypothetically assigned 1. All 48 fits complete successfully in the current extract. Their reach point estimates range approximately from OR 0.837144 to 1.052762. This descriptive range is neither a confidence interval nor mathematical bounds on the coefficient; the two constant geography assignments do not enumerate every possible geographic configuration or constitute multiple imputation. Scenario intervals condition on each assignment. Actual eligibility/geography decisions remain unchanged and identities stay fixed.

All 82 leave-one-sponsor-out refits also complete successfully. Their coefficient changes are saved as influence checks, with no automatic exclusion of a sponsor. They are not cross-validation predictions. Earlier counts range from 1 to 4 in the reach-0 group and 1 to 21 in the reach-1 group; nine model sponsors are outside the shared min/max volume range. `covariate_support.csv` records counts/outcomes at each reach/volume combination. Standardized contrasts can use sparse or unobserved combinations; shared min/max ranges do not establish dense support or validate the linear log-volume assumption. Identity alternatives, clinical-scope review, missing-geography assumptions and functional-form/common-support checks remain relevant before final reporting. The independent-sponsor likelihood assumption also needs consideration where different registered entities share ownership.

### Outputs and verification

Files are written to `data/processed/<snapshot>/24_logistic_regression/`:

- `reference_coefficients.csv`: coefficients, standard errors, Wald intervals, exponentiated quantities and effect-unit definitions.
- `reference_probability_contrast.csv`: standardized probabilities, their average difference, delta standard error and interval.
- `model_comparison.csv` and `likelihood_ratio_tests.csv`: same-sample benchmarks and nested-model comparisons.
- `eligibility_geography_sensitivity.csv`: one explicit status/result per scenario and geography policy; failed fits would remain visible.
- `leave_one_sponsor_out.csv`: sponsor-specific influence refits and coefficient changes.
- `covariate_support.csv` and `reference_fitted_probabilities.csv`: observed support and in-sample model calculations, explicitly labelled as such.
- `regression_explanation.md`: equations, interpretation, uncertainty, reproducibility and documentation links.
- `regression24_manifest.json`: completion status, package versions, reference coefficients/covariance, diagnostics and hashes.

Script 24 checks the script-23 COMPLETE manifest, report hashes and current upstream source/register hashes before modeling. It supports normalized Windows/Unix relative paths. A modified or stale dataset blocks fitting; source changes during fitting block report publication. Generated reports have a PREPARED/COMPLETE manifest. The local verification used Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Statsmodels 0.15.0. Each run records its own versions for comparison with the student's environment.

Validation compared the fit against an independently coded stable Bernoulli log likelihood and a separate SciPy BFGS optimization. The binary standardized contrast and delta standard error agreed with Statsmodels `get_margeff(at='overall', dummy=True)` and a numerical gradient. Constructed complete/quasi-separated and rank-deficient samples were blocked; a finite nonseparated example was accepted. Further checks confirmed separate scenario fits, one omitted sponsor per influence fit, stable repeated CSVs, source preservation, retained unknown values and rejection of altered input data before existing results were overwritten.

Primary software documentation consulted 2026-11-23: [Logit](https://www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.Logit.html), [likelihood fitting](https://www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.Logit.fit.html), [binary marginal contrasts](https://www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.LogitResults.get_margeff.html), [estimation pitfalls](https://www.statsmodels.org/stable/pitfalls.html), [separation documentation](https://cran.r-project.org/web/packages/detectseparation/refman/detectseparation.html), and [SciPy linear programming](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.linprog.html).

## Exploratory identity, volume-form and support checks: script 25

Script 25 reuses the verified aggregation and fitting helpers from scripts 23 and 24. It keeps the recorded INCLUDE trial pool fixed, retains the original model as the reference, and writes separate exploratory results. These checks were developed after viewing the first regression; they are not presented as additional prespecified primary models or used to choose a preferred hypothesis. Actual PENDING records remain unresolved and are not admitted to this reference trial pool.

### Identity variants

For every identity variant, the same 321 included trial IDs are assigned once each, then baseline cohort membership, earlier volume, baseline country union and continuation are recomputed. Sponsor-level outcomes are not copied from the original table after changing IDs. All source registers and sponsor IDs remain unchanged outside the hypothetical reports.

| Variant | Model sponsors | Reach OR | Interpretation |
| --- | ---: | ---: | --- |
| Current sponsor map | 82 | 0.963649 | Reproduces script 24. |
| Exact registered labels | 83 | 0.842533 | Diagnostic withholding all alias reconciliation, including supported renames; not the preferred entity definition. |
| Withhold Axovant/Sio continuity | 83 | 1.049810 | Sensitivity to the corporate-continuity convention; not a claim that the labels were unrelated. |
| Withhold study-specific cross-register matches | 82 | 0.754017 | Retains separate Contera/Cerevance labels for these cases; directly documented UCB continuity stays in place. |
| Hypothetical Yiling alias match | 82 | 0.814871 | Tests the unresolved label match without recording it as fact. |
| Hypothetical Bial family unit | 82 | 0.963649 | A family-level unit assumption, not proof of one legal entity. |
| Specified documented parent/subsidiary units | 82 | 0.877581 | Groups the WD, Supernus/MDD and Sumitomo pairs as different analysis units. |

All seven fits succeed, and their 95% Wald intervals include OR = 1. This describes the reported checks and does not establish no association or exhaustive robustness to every possible identity error. The group scenario is a static grouping of named portfolios. Later relationship evidence does not establish shared ownership at original registration, and this grouping can include pre-acquisition trials. It is neither a complete ultimate-parent mapping nor historical ownership reconstruction. AIC values from variants with changed units/outcomes are not automatically ranked against the reference, even when their sample sizes coincide.

### Earlier-volume specification and shared support

The original log-volume model is compared descriptively with linear raw trial count, centered log-volume plus its square, and volume categories 1 / 2 / at least 3. All four forms use the same 82 sponsors and outcomes and a constant international-reach effect without interactions. Their reach ORs are approximately 0.963649, 1.003662, 1.019850 and 1.153568 respectively, with wide 95% intervals including 1. These are exploratory functional-form alternatives, not selected replacement models.

The added squared centered-log term is checked by a same-sample, one-degree-of-freedom nested likelihood-ratio comparison. The design-space nesting is verified numerically. LR is approximately 0.526215, p approximately 0.468202. This diagnostic does not verify that the original functional form is correct. Non-nested raw-count/category alternatives are not assigned this likelihood-ratio test. Same-sample AIC values are available descriptively without automatic selection. Formal deviance/likelihood comparisons require nested models on the same observations, as described in the primary R `anova.glm` documentation.

A separate log-volume refit restricts the 82 reference-model sponsors to the shared observed volume range of 1-4 trials. It contains 73 sponsors, including 20 continuers; nine outside-range sponsors are listed in a diagnostic output. They remain in the actual reference analysis. Reach OR is approximately 0.997667, with 95% interval [0.320146, 3.109023]. This check changes the analyzed population. Its AIC/likelihood is not compared with the full-sample model as if the observations were the same. A shared min/max range does not establish dense overlap at every count or eliminate confounding.

To distinguish changes in standardization from changes in fitting, the original 82-sponsor coefficients/covariance are also held fixed while averaging their modeled probability contrasts over the 73 shared-range sponsors. The average difference is approximately -0.7332 percentage points, with delta interval [-22.9139, 21.4475] percentage points, compared with -0.7476 over all 82. These two fixed-fit contrasts and the 73-row refit answer different diagnostic questions.

### Reports, chart and verification

Outputs are saved to `data/processed/<snapshot>/25_identity_volume_checks/`. They include identity results/definitions, all trial-to-variant assignments, recomputed sponsor tables, volume/support results, the nested shape test, fixed-fit standardization comparisons, and the nine outside-range diagnostic rows. `robustness_comparison.png` displays eleven distinct estimates with 95% Wald intervals: the seven identity rows, three alternative volume forms, and the shared-range refit. The original log-volume reference appears once in the chart. It distinguishes the exploratory status and differing units/samples. The figure is produced with Matplotlib, using a logarithmic odds-ratio axis and a reference line at 1. A readable Markdown explanation and a COMPLETE/hash manifest accompany the data.

Script 25 verifies script-23/24 manifests and current upstream hashes, checks reference-model reproduction, and requires the recorded identity cases to retain their expected decision types. A changed identity decision blocks reuse of these particular scenario definitions. The source code hashes for scripts 23-25 and package versions are recorded. No review data, original model output or hypothesis is replaced by the exploratory checks.

Validation checked that all 321 source trial IDs enter exactly once in every identity assignment, that recomputed Contera/Yiling continuation responds to the reassignment, and that counts/unknowns and the different sample sizes are retained. Same-sample functional forms and the 1-df nested likelihood comparison were verified. The curved-model probability contrast/standard error agree with the package's binary marginal calculations. Fixed-fit standardization remains distinct from subset refitting. Repeated CSVs were stable, source/main-model hashes unchanged, and a changed identity case was rejected before existing exploratory results were overwritten. The chart was visually inspected for readable labels and complete intervals.

Primary method documentation consulted 2026-11-23: [same-data nested GLM comparisons](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/anova.glm.html), [Statsmodels estimation pitfalls](https://www.statsmodels.org/stable/pitfalls.html), and [Logit AIC definition](https://www.statsmodels.org/stable/generated/statsmodels.discrete.discrete_model.LogitResults.aic.html). These checks do not replace independent clinical/source review, clinical-scope sensitivity or any subsequently proposed sponsor-separated predictive validation.

## Provisional research reporting pack: script 26

Script 26 assembles the completed outputs from stages 23-25 into a self-contained HTML report, a generated results paragraph, reconciled selection counts, a sensitivity summary and a remaining-review checklist. It uses only Python's standard library. It performs no new model fit or eligibility/identity adjudication and preserves all existing source registers and analysis outputs.

The trial-selection counts are checked against the saved raw extract, initial structural-screen audit, current commercial decisions and clinical-register audit. There are 2,991 broad-search records, 2,239 not advanced by the initial structural screen and 752 advanced for relevance/sponsor review. Of these, 169 were set aside as noncommercial before focused clinical review. The 583-row clinical register contains 321 INCLUDE, 258 EXCLUDE and 4 PENDING records. The included records represent 153 provisional sponsor IDs: 65 later-only sponsors and 88 with an included baseline registration. The reference cohort has six unknown-reach sponsors and 82 classifiable-reach model rows. Twenty-seven baseline sponsors continue under the recorded decisions, of whom 26 are in the classifiable-reach model. These are successive/hierarchical stages with different units, not a list of additive totals or 2,991 confirmed Parkinson drug trials.

The HTML report presents the main coefficients, the reach OR and adjusted probability contrast with their model-based intervals, the same-sample benchmarks and nested likelihood comparisons, the sensitivity/influence summary and the embedded eleven-estimate chart from script 25. The volume OR's log-scale unit and the intercept's odds interpretation remain explicit. Point-estimate ranges across sensitivity versions are distinguished from confidence intervals and mathematical bounds. Numerical fit success is not described as source or assumption validation, and the report does not claim causal effects or validated predictive/commercial-demand performance.

The four actual PENDING trial IDs and six unknown-reach sponsors are listed individually. Remaining paper tasks include independent source verification, broad clinical-scope/late-registration review, documented identity conventions, at least five verified academic sources, and the course-required authorship/LLM disclosure. Sensitivity frameworks can document unresolved records without inventing definitive eligibility decisions. The report retains the distinction between current/dated snapshot evidence and information available at original registration.

`llm_error_example_generated.md` prepares a source-linked candidate for the required model-output discussion using the script-22 foundation correction. It shows the preserved earlier INCLUDE rationales, corrected sponsor-type decisions, and recorded source-access details. It explicitly asks the student to inspect the sources and describe their own verification. Recorded assisted-review access dates are not represented as dates of independent student review. No authorship certification or independent-verification claim is generated automatically.

Reports are saved to `data/processed/<snapshot>/26_research_report/`. The generated HTML, Markdown templates and CSV summaries are refreshed on rerun. Two working copies, `results_draft.md` and `llm_error_example_to_verify.md`, are created only when absent. Existing copies are preserved byte-for-byte, even when the latest generated template changes. Their states are recorded separately from managed output hashes. This protects student edits while leaving current generated text in the corresponding `_generated.md` files. Manual eligibility/identity decisions still belong in the source review registers, not the generated checklist.

Script 26 requires matching COMPLETE manifests and output hashes for stages 23-25, consistent upstream source hashes, unchanged identity-case evidence, and reconciled reference/pending/geography counts. It verifies that all records set aside before focused review still have recorded commercial NO decisions. Source changes before or during report preparation block publication. The report has a PREPARED/COMPLETE manifest with its own script hash and generated-file hashes. Its displayed timestamp defaults to America/Halifax; when an IANA timezone database is unavailable on Windows, the computer's actual local timezone/offset is retained instead.

Validation reconciled every selection branch and sponsor subtotal, checked numerical summaries against the source manifests, retained all pending/unknown entries and confirmed the embedded PNG matches the verified script-25 image. HTML structure was parsed to verify the report tables and navigation, with no scripts or remote display resources. The chart itself was visually inspected in stage 25. Existing student-draft edits survived regeneration, fresh templates remained separate, and alteration of an upstream model table was rejected before overwriting the previous report. All source registers and stages 23-25 remained unchanged. A local headless browser was unavailable for full HTML visual rendering; no browser-rendering validation is claimed.

The results paragraph is provisional prose for student verification/editing, not a completed paper. The remaining-review list makes the next source/writing tasks explicit, while keeping the school's frozen snapshot separate from later NeuroSensia live-data and contact features.

## Decision record and reproducibility

Every decision remains keyed to its NCT ID and source snapshot. The register stores decision, reason, method, evidence excerpt and recording timestamp. The recording timestamp is not the trial's registration date. Source excerpts can be truncated and are labelled when truncated; the complete source remains in `all_studies.json`.

Script 12 updates PENDING entries only, backs up the decision register before changes, and records changed IDs and input fingerprints in a batch log. Existing INCLUDE/EXCLUDE decisions are preserved. Repeated execution does not duplicate entries.

PENDING means unresolved and must not be silently counted as EXCLUDE. Eligibility and sponsor identity decisions must be completed or addressed through a documented sensitivity analysis before final sponsor continuation outcomes and the primary regression are reported.

## Remaining methodological checks

- Independently inspect a documented sample of rule-based inclusions; correct errors through the decision register with supporting evidence.
- Document the current sensitivity treatment of the four PENDING records and incorporate independent evidence if obtained.
- Consider sensitivity to mixed-disease studies, bioequivalence studies, extensions and unresolved borderline records.
- Review/report the script-25 log-volume and shared-support diagnostics while retaining their exploratory status.
- Finalize/document sponsor identity conventions and the unresolved alias cases. Do not automatically merge subsidiaries with current parents.
- Inspect entity-type anomalies among INDUSTRY-labelled leads; a registry category is not a legal-status audit.
- Verify the recorded foundation correction and its evidence as part of the independent review sample.
- Interpret historical country coverage as represented in the downloaded snapshot unless historical record versions are reconstructed. Later location updates can affect the apparent earlier portfolio.

The broader NeuroSensia data source retains records outside this school cohort, including potentially relevant biomarker and sample-collection studies.
