"""Apply the second documented sponsor-entity review batch to the school snapshot.

Run: python 18_review_remaining_sponsors.py
There are 22 reviewed sponsor entries: 17 NO, 2 YES and 3 UNSURE.
Sponsor YES confirms company type only; it does not create a clinical INCLUDE.
Only blank sponsor decisions and PENDING clinical decisions can be changed.
Earlier decisions/notes are preserved, including decisions contrary to this batch.
"""

import argparse
import csv
import hashlib
import json
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

SNAPSHOT_NAME = "parkinsons_research_20261121T200122_094848Z"
ENTITY_BATCH = [{'lead_sponsor': 'ASST Gaetano Pini-CTO',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public-law regional healthcare institution',
  'evidence_url': 'https://www.asst-pini-cto.it/sites/default/files/amministrazione-trasparente/disposizioni-generali/piano-triennale-prevenzione-corruzione-trasparenza/2023-2025/PIAO-2023-2025.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_PRIMARY_DOCUMENT_EXCERPT',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'The institution transparency plan explicitly describes ASST Gaetano Pini-CTO '
                    'as an entity with public-law legal personality. It is a public regional '
                    'healthcare institution, not a commercial company. The primary document '
                    'excerpt was available through the search index; the full PDF could not be '
                    'retrieved in this review. This is a documented entity-type interpretation; '
                    'uncertain identities remain unresolved. Existing registry names/classes and '
                    'historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT02680977',
              'protocol_sha256': '7b29a3c9a3e38b36adf9d561aacea970eef03e9c9ae6d81271c21f67a1b1a3b8'}]},
 {'lead_sponsor': 'Ain Shams University',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'University / academic institution',
  'evidence_url': 'https://services.asu.edu.eg/en',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_OFFICIAL_INSTITUTIONAL_PROFILE',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'The official university service portal identifies Ain Shams as an educational '
                    'and research institution and describes its university history. Classify the '
                    'registered academic university lead outside the commercial-company scope. '
                    'This is an institutional-type decision, not a historical ownership '
                    'reconstruction. This is a documented entity-type interpretation; uncertain '
                    'identities remain unresolved. Existing registry names/classes and historical '
                    'portfolios are not merged.',
  'trials': [{'nct_id': 'NCT06612593',
              'protocol_sha256': '631bcc741a55202452ae89c9a55ddfbf696337bf238b27f8383a6d3db1e5a665'}]},
 {'lead_sponsor': 'Belarusian Medical Academy of Post-Graduate Education',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'State postgraduate medical education institution',
  'evidence_url': 'https://t.me/s/minzdravbelarus?before=7618',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'PRIMARY_INSTITUTIONAL_ANNOUNCEMENT',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'The Belarus Ministry of Health public channel reproduces the academy '
                    'announcement identifying BelMAPO as a state educational institution from '
                    '2000. This supports the academic identity of the named 2019 registered lead. '
                    'No automatic merger with its later institutional successor is performed; the '
                    'original sponsor name is preserved. This is a documented entity-type '
                    'interpretation; uncertain identities remain unresolved. Existing registry '
                    'names/classes and historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT04146519',
              'protocol_sha256': 'd415fdd52d07069320fe31dfd274875779d035e8299a5b549a621fb2d31ac152'}]},
 {'lead_sponsor': "Brigham and Women's Hospital",
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Nonprofit academic hospital',
  'evidence_url': 'https://www.chiamass.gov/wp-content/uploads/docs/r/hospital-profiles/2022/brig-and-wom.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'PRIMARY_GOVERNMENT_HOSPITAL_PROFILE',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'The Massachusetts Center for Health Information and Analysis FY2022 hospital '
                    "profile explicitly identifies Brigham and Women's Hospital as non-profit and "
                    'an academic medical center. Classification does not rely on similarly named '
                    'Faulkner Hospital or on the status of a collaborator. This is a documented '
                    'entity-type interpretation; uncertain identities remain unresolved. Existing '
                    'registry names/classes and historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT04616456',
              'protocol_sha256': '4b51206ba2625081b6e92d3f6a161c5aa57ad6c310bbe44f0f32dfd4774a56e7'}]},
 {'lead_sponsor': 'Dongzhimen Hospital, Beijing',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'University clinical medical school / hospital',
  'evidence_url': 'https://english.bucm.edu.cn/schools_hospitals/Hospitals/62491.htm',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_OFFICIAL_UNIVERSITY_PROFILE',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'Beijing University of Chinese Medicine identifies Dongzhimen Hospital as its '
                    'First School of Clinical Medicine and describes its clinical '
                    'education/research responsibilities. Classify the registered academic '
                    'hospital under the institutional-lead exclusion. The primary university '
                    'profile was available through indexed text. This is a documented entity-type '
                    'interpretation; uncertain identities remain unresolved. Existing registry '
                    'names/classes and historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT02616120',
              'protocol_sha256': '71953974d6ab4b16042aeeee9b7825b5e266d19b26e58dae330d052f9e256a63'}]},
 {'lead_sponsor': 'El Instituto Nacional de Neurologia y Neurocirugia Manuel Velasco Suarez',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'National public health research institute',
  'evidence_url': 'https://ccinshae.salud.gob.mx/red-de-institutos-y-hospitales/instituciones/instituto-nacional-de-neurologia-y-neurocirugia-manuel-velasco-suarez/',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_PRIMARY_GOVERNMENT_DIRECTORY',
  'supplementary_evidence_json': '[{"url": '
                                 '"https://dof.gob.mx/nota_detalle.php?codigo=5735614&fecha=09/08/2024", '
                                 '"type": "INDEXED_FEDERAL_PUBLIC_ENTITY_LIST"}]',
  'decision_notes': 'The Mexican health-ministry coordinating body lists this exact institution in '
                    'its national health-institute network. The federal public-entity list also '
                    'names it among decentralized national health institutes. Classify the '
                    'registered public institutional lead; a business collaborator is not '
                    'substituted. This is a documented entity-type interpretation; uncertain '
                    'identities remain unresolved. Existing registry names/classes and historical '
                    'portfolios are not merged.',
  'trials': [{'nct_id': 'NCT03865121',
              'protocol_sha256': '8e5edd1c1553bcd8633e77564941dae2fe2a86df42bace45f7bf892de71d4de1'}]},
 {'lead_sponsor': 'International Center for Neurological Restoration, Cuba',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public budgetary health research institution',
  'evidence_url': 'https://www.directoriocubano.com/servicios/gaceta-oficial/2019/ordinaria/50/',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'OFFICIAL_GAZETTE_REPRODUCED_AND_INDEXED',
  'supplementary_evidence_json': '[{"url": '
                                 '"https://www.gacetaoficial.gob.cu/sites/default/files/goc-2019-o50.pdf", '
                                 '"type": "ORIGINAL_PUBLICATION_LOCATION_NOT_RETRIEVED"}]',
  'decision_notes': "The reproduced text of Cuba's official gazette of 2019-07-15, Resolution "
                    '160/2019, lists CIREN as item 93 under Ministry of Public Health budgetary '
                    'units. Classify the public budgetary research/health institution outside the '
                    'commercial-company scope. The government-authored publication is consulted '
                    'through a republication/indexed excerpt because the original-host PDF was '
                    'unavailable; charging for services is not used as a company-type test. This '
                    'is a documented entity-type interpretation; uncertain identities remain '
                    'unresolved. Existing registry names/classes and historical portfolios are not '
                    'merged.',
  'trials': [{'nct_id': 'NCT04110678',
              'protocol_sha256': 'e7a98474a20d7f8990ff1f2f0f405cca049754fd4b44789d31fccca191cb18a8'}]},
 {'lead_sponsor': 'London Health Sciences Centre Research Institute OR Lawson Research Institute '
                  "of St. Joseph's",
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Hospital-based academic research institutes',
  'evidence_url': 'https://www.lhsc.on.ca/doc/annual_report/2024/London%20Health%20Sciences%20Centre%20AUD%20%28March%2031%202024%29%20-%20No%20signatures%20unsecured.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'PRIMARY_INSTITUTIONAL_EVIDENCE_PLUS_INDEXED_FINANCIAL_DOCUMENT',
  'supplementary_evidence_json': '[{"url": "https://www.sjhc.london.on.ca/research/about-lawson", '
                                 '"type": "PRIMARY_INSTITUTIONAL_PROFILE"}]',
  'decision_notes': 'The LHSC financial statement describes its research corporation as '
                    'incorporated without share capital and its joint research arrangements with '
                    "St. Joseph's/Lawson. The St. Joseph's institutional page identifies Lawson as "
                    'its hospital research arm. Both named alternatives are institutional research '
                    "leads under this scope. The registry's combined OR label is retained and is "
                    'not converted into a legal merger or a canonical identity mapping. This is a '
                    'documented entity-type interpretation; uncertain identities remain '
                    'unresolved. Existing registry names/classes and historical portfolios are not '
                    'merged.',
  'trials': [{'nct_id': 'NCT02914366',
              'protocol_sha256': '3876031091e189e7bcee5634ebba12c292b581e6277f3e61cc9e6fdaf44c5734'}]},
 {'lead_sponsor': 'Massachusetts General Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Nonprofit academic hospital',
  'evidence_url': 'https://because.massgeneral.org/give/f1554901/',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_FIRST_PARTY_NONPROFIT_STATEMENT',
  'supplementary_evidence_json': '[]',
  'decision_notes': "The hospital's first-party fundraising page explicitly describes "
                    'Massachusetts General Hospital as a nonprofit organization. Classification is '
                    'supported by its academic hospital role and nonprofit health-system context. '
                    'The indexed first-party statement was inspected; the current page redirects '
                    'to a dynamic fundraiser. No parent-system portfolio or fiscal identifier is '
                    'assigned to the hospital. This is a documented entity-type interpretation; '
                    'uncertain identities remain unresolved. Existing registry names/classes and '
                    'historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT06098612',
              'protocol_sha256': 'fd8d2640882d119e5266c8c07da0ff44d795ef84a5bf77943307bda7857d6993'}]},
 {'lead_sponsor': 'Milton S. Hershey Medical Center',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Nonprofit academic hospital corporation',
  'evidence_url': 'https://bpb-us-e1.wpmucdn.com/sites.psu.edu/dist/7/64540/files/2020/02/may22013glrpagenda.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'PRIMARY_UNIVERSITY_GOVERNANCE_DOCUMENT',
  'supplementary_evidence_json': '[]',
  'decision_notes': "Penn State's 2013 board document explicitly describes The Milton S. Hershey "
                    'Medical Center as a Pennsylvania nonprofit corporation established in 2000 to '
                    'operate the clinical enterprise. This concerns the medical center itself, '
                    'rather than a separate faculty/friends association. This is a documented '
                    'entity-type interpretation; uncertain identities remain unresolved. Existing '
                    'registry names/classes and historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT03665454',
              'protocol_sha256': '208db64fe1bb4b094d9ab74e822b4cb99df3e6955d29b2fb03f135984e6453ca'}]},
 {'lead_sponsor': 'National Taiwan University Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public national university hospital',
  'evidence_url': 'https://www.medicaltravel.org.tw/Hospital-Content.aspx?id=1&l=2',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'PRIMARY_HOSPITAL_OWNERSHIP_PROFILE',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'The Taiwan hospital profile explicitly lists National Taiwan University '
                    'Hospital ownership as Public Hospitals. The exact national university '
                    'hospital is outside the commercial-company lead definition. This is a '
                    'documented entity-type interpretation; uncertain identities remain '
                    'unresolved. Existing registry names/classes and historical portfolios are not '
                    'merged.',
  'trials': [{'nct_id': 'NCT03242499',
              'protocol_sha256': '7c5783524b44f1b2bd3a4368863ee25b72a1f7f311bc6742422851d836fde664'}]},
 {'lead_sponsor': 'North Bristol NHS Trust',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Statutory public NHS trust',
  'evidence_url': 'https://www.legislation.gov.uk/uksi/1999/625/pdfs/uksi_19990625_en.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'PRIMARY_STATUTORY_ESTABLISHMENT_DOCUMENT',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'The North Bristol National Health Service Trust (Establishment) Order 1999, '
                    'SI 1999/625, establishes the named NHS trust. Classify the registered '
                    'statutory NHS healthcare institution outside the commercial-company scope; '
                    'the word corporate in a public-body description does not imply a for-profit '
                    'company. This is a documented entity-type interpretation; uncertain '
                    'identities remain unresolved. Existing registry names/classes and historical '
                    'portfolios are not merged.',
  'trials': [{'nct_id': 'NCT03652363',
              'protocol_sha256': '70322f30dae6574945dc5b9c1d0c194d03490e1b549237759806e1e518a9e550'}]},
 {'lead_sponsor': 'Sheffield Teaching Hospitals NHS Foundation Trust',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public NHS foundation trust',
  'evidence_url': 'https://www.england.nhs.uk/wp-content/uploads/2019/04/sheffield-teaching-hospital-nhs-ft-constitution.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'PRIMARY_TRUST_CONSTITUTION',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'The NHS England-hosted constitution identifies Sheffield Teaching Hospitals '
                    'NHS Foundation Trust and its statutory healthcare purposes under the NHS Act. '
                    'Classify the registered public NHS foundation trust, not a commercial '
                    'company. An associated charity is not substituted for the trust. This is a '
                    'documented entity-type interpretation; uncertain identities remain '
                    'unresolved. Existing registry names/classes and historical portfolios are not '
                    'merged.',
  'trials': [{'nct_id': 'NCT03840005',
              'protocol_sha256': 'a0ccb6ea2272fd30958d8045b14c0f6d5468c6946e6872f5be3f37bcf78a5fa6'}]},
 {'lead_sponsor': "St. Joseph's Hospital and Medical Center, Phoenix",
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Nonprofit healthcare hospital',
  'evidence_url': 'https://www.commonspirit.careers/job/phoenix/program-manager-community-spiritual-care/35300/102566335776',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'PRIMARY_EMPLOYER_INSTITUTIONAL_DESCRIPTION',
  'supplementary_evidence_json': '[]',
  'decision_notes': "The health system's own employer description explicitly identifies Saint "
                    "Joseph's Hospital and Medical Center in Phoenix as a nonprofit hospital. The "
                    'Phoenix location matches the registered sponsor and avoids similarly named '
                    'hospitals elsewhere. This is a documented entity-type interpretation; '
                    'uncertain identities remain unresolved. Existing registry names/classes and '
                    'historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT03567447',
              'protocol_sha256': 'a09d001ed508bf9f3ade6f2f0532dfb664ea9c012686b8edb39c430c9da6017c'},
             {'nct_id': 'NCT02812147',
              'protocol_sha256': 'b1e02504440ea69030b97b186dea5f7edbff53b694764cdcba734632ae06a713'}]},
 {'lead_sponsor': 'Suzhou Municipal Hospital of Anhui Province',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public nonprofit municipal hospital',
  'evidence_url': 'https://www.ahsz.gov.cn/site/tpl/150901851?columnId=167470091',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_PRIMARY_MUNICIPAL_GOVERNMENT_PROFILE',
  'supplementary_evidence_json': '[]',
  'decision_notes': 'The Suzhou, Anhui municipal health-government profile identifies Anhui Suzhou '
                    'Municipal Hospital as nonprofit and a public tertiary hospital, under the '
                    'municipal health commission. This is Suzhou in Anhui, China, not the '
                    'similarly romanized Suzhou hospital in Jiangsu. The official indexed profile '
                    'was inspected; no cross-province name merge is performed. This is a '
                    'documented entity-type interpretation; uncertain identities remain '
                    'unresolved. Existing registry names/classes and historical portfolios are not '
                    'merged.',
  'trials': [{'nct_id': 'NCT06539260',
              'protocol_sha256': '1880bf8e67f197011eb9b55317f5ed5ab2728e46196edb21f4bef0b3ac02af5c'}]},
 {'lead_sponsor': 'University of Jordan',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public university / academic institution',
  'evidence_url': 'https://mohe.gov.jo/EN/List/Official_Jordanian__Universities_',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_PRIMARY_HIGHER_EDUCATION_DIRECTORY',
  'supplementary_evidence_json': '[]',
  'decision_notes': "Jordan's Ministry of Higher Education lists The University of Jordan among "
                    'its official universities. Classify the registered university as an academic '
                    'institutional lead under the study definition. This does not classify a '
                    'separately incorporated clinical company by university affiliation alone. '
                    'This is a documented entity-type interpretation; uncertain identities remain '
                    'unresolved. Existing registry names/classes and historical portfolios are not '
                    'merged.',
  'trials': [{'nct_id': 'NCT03684122',
              'protocol_sha256': '52c634d7aabd1479fb4223eca0a6d10e727df811706287d184fd626e2c492e24'}]},
 {'lead_sponsor': 'Xiangya Hospital of Central South University',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public university-affiliated hospital',
  'evidence_url': 'https://www.nhc.gov.cn/wjw/xwdt/201810/467afa1b93f14a70a3d513c124845215.shtml',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_PRIMARY_HEALTH_COMMISSION_STATEMENT',
  'supplementary_evidence_json': '[]',
  'decision_notes': "China's National Health Commission institutional statement explicitly "
                    'identifies Central South University Xiangya Hospital as a directly '
                    'administered public hospital. This resolves public institutional type, '
                    'regardless of the commercial partner developing the investigated gene '
                    'therapy. Primary official indexed text was inspected; the full page was not '
                    'retrieved. This is a documented entity-type interpretation; uncertain '
                    'identities remain unresolved. Existing registry names/classes and historical '
                    'portfolios are not merged.',
  'trials': [{'nct_id': 'NCT05822739',
              'protocol_sha256': '4a517c598cb32182797422ecc542e51cfa7ef715754e539341baa26499fbffdd'}]},
 {'lead_sponsor': 'ClusterXStem-Costa Rica',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'YES',
  'organization_type': 'Commercial biotechnology company',
  'evidence_url': 'https://www.imprentanacional.go.cr/gaceta/?date=28%2F07%2F2023',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_PRIMARY_CORPORATE_NOTICE',
  'supplementary_evidence_json': '[{"url": '
                                 '"https://journals.sagepub.com/doi/10.1177/09636897261492438", '
                                 '"type": '
                                 '"ORIGINAL_TRIAL_PUBLICATION_CONTEXT_NOT_FULLY_RETRIEVED"}]',
  'decision_notes': 'The official Costa Rica gazette notice dated 2023-07-28 identifies '
                    'Clusterxstem Costa Rica S.A., legal identifier 3-101-807561, in a '
                    'corporate-constitution amendment. The name/jurisdiction match the registered '
                    'ClusterXStem-Costa Rica lead. The indexed official notice supports company '
                    'type; the full notice could not be retrieved during review. Do not merge the '
                    'Costa Rica entity with ClusterXStem Inc. or a Chilean affiliate. Its clinical '
                    'trial still requires clinical eligibility review. This is a documented '
                    'entity-type interpretation; uncertain identities remain unresolved. Existing '
                    'registry names/classes and historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT06141317',
              'protocol_sha256': 'b0f759ed2869e287ce67cc99cb5828c409705a6a5fa774b307c1b034429cfabd'}]},
 {'lead_sponsor': 'Torre Médica Santé',
  'sponsor_class': 'NETWORK',
  'commercial_decision': 'YES',
  'organization_type': 'Commercial private hospital operator',
  'evidence_url': 'https://www.gob.mx/cms/uploads/attachment/file/321039/HOSPITALES.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INDEXED_PRIMARY_GOVERNMENT_DIRECTORY_PLUS_MATCHED_LOCAL_GOVERNMENT_EVIDENCE',
  'supplementary_evidence_json': '[{"url": '
                                 '"https://empleo.leon.gob.mx/arch/archivoschambamodulos/Listasdevacantesb%C3%83%C2%A1sicas03-10-2025-1759518763.pdf", '
                                 '"type": "INDEXED_PRIMARY_MUNICIPAL_EMPLOYER_LIST"}, {"url": '
                                 '"https://medicasante.com.mx/sante", "type": '
                                 '"FIRST_PARTY_HOSPITAL_PROFILE"}]',
  'decision_notes': 'The government hospital directory lists Operadora Medica del Centro S de RL '
                    'de CV at Avenida Leon 428, Jardines del Moral, Leon 37160. The municipal '
                    'employer listing links that operator name to Torre Medica Sante, and the '
                    "hospital's own site gives the same address and private-hospital identity. "
                    'Company-type match is supported by name/address/operator evidence, not by '
                    'NETWORK coding. The original sponsor label remains unchanged and its trial '
                    'remains pending clinical review. This is a documented entity-type '
                    'interpretation; uncertain identities remain unresolved. Existing registry '
                    'names/classes and historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT04730245',
              'protocol_sha256': '3a8f8138660347bf5fb7858c913153b8a0a5c6128e583ba5607ae253ceefbff1'}]},
 {'lead_sponsor': 'Cedar Valley Digestive Health Center',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'UNSURE',
  'organization_type': 'Clinic versus hospital / physician-group identity unresolved',
  'evidence_url': 'https://cedarvalleygi.com/wp-content/uploads/2016/08/CVGastro-FAQ-Form-final.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INCONCLUSIVE_PRIMARY_BILLING_AND_INSTITUTIONAL_EVIDENCE',
  'supplementary_evidence_json': '[{"url": "https://cedarvalleymedical.com/about/", "type": '
                                 '"PRIMARY_PHYSICIAN_GROUP_DESCRIPTION"}, {"url": '
                                 '"https://cedarvalleygi.com/wp-content/uploads/2020/06/CVDH-Medicare-Workings-Form-v1.pdf", '
                                 '"type": "PRIMARY_CLINIC_BILLING_DOCUMENT"}]',
  'decision_notes': "The practice's billing documents distinguish a hospital-based outpatient "
                    'clinic from physician services supplied by Cedar Valley Medical Specialists. '
                    'The latter describes itself as independent and physician-owned. These facts '
                    'do not settle the legal/institutional identity of the registered Cedar Valley '
                    'Digestive Health Center sponsor for the 2024 trial. Keep UNSURE; do not '
                    'substitute the physician group or hospital for the named lead. This is a '
                    'documented entity-type interpretation; uncertain identities remain '
                    'unresolved. Existing registry names/classes and historical portfolios are not '
                    'merged.',
  'trials': [{'nct_id': 'NCT06460038',
              'protocol_sha256': '0fcc150baf8248d8de9d111db999ef8bf00102f190d5f879d4438910674c8129'}]},
 {'lead_sponsor': 'Istanbul Medipol University Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'UNSURE',
  'organization_type': 'University hospital versus corporate hospital entity unresolved',
  'evidence_url': 'https://medipol.com.tr/kurumsal/kisisel-verilerin-korunmasi',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INCONCLUSIVE_PRIMARY_UNIVERSITY_AND_HOSPITAL_GROUP_EVIDENCE',
  'supplementary_evidence_json': '[{"url": "https://www.medipol.edu.tr/en/university", "type": '
                                 '"PRIMARY_UNIVERSITY_PROFILE"}, {"url": '
                                 '"https://healthcare.medipol.edu.tr/privacy", "type": '
                                 '"PRIMARY_CORPORATE_PRIVACY_STATEMENT"}]',
  'decision_notes': 'Official material distinguishes university hospital privacy documents from '
                    'Medipolitan corporate-group documents; the university also describes its '
                    'foundation origin. The registered generic university-hospital label is not '
                    'sufficient to identify which legal entity led this 2019 trial. Keep UNSURE '
                    'pending study-specific entity confirmation; neither nonprofit university '
                    'status nor a corporate operator is automatically assigned to the registered '
                    'lead. This is a documented entity-type interpretation; uncertain identities '
                    'remain unresolved. Existing registry names/classes and historical portfolios '
                    'are not merged.',
  'trials': [{'nct_id': 'NCT04044131',
              'protocol_sha256': '162c516e613434be2dbfb329af19df24ad555fdeacda09050ae407ec2f66828d'}]},
 {'lead_sponsor': 'The Neurology Center',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'UNSURE',
  'organization_type': 'Houston practice legal identity / sponsor responsibility unresolved',
  'evidence_url': 'https://cdn.clinicaltrials.gov/large-docs/57/NCT04202757/Prot_000.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'evidence_access_mode': 'INCONCLUSIVE_PRIMARY_TRIAL_DOCUMENT_AND_MATCHING_PRACTICE_EVIDENCE',
  'supplementary_evidence_json': '[{"url": "https://www.myprivia.com/theneurologycenter", "type": '
                                 '"INDEXED_FIRST_PARTY_HOUSTON_PRACTICE_PAGE_NOT_RETRIEVED"}]',
  'decision_notes': 'The frozen record identifies a Houston site; the study protocol identifies '
                    'that site but names Carolina Longevity Institute as sponsor. A Houston '
                    'professional practice of the same name is a plausible identity match, but '
                    'commercial entity and study-responsibility matching are not fully established '
                    'from retrieved primary evidence. Keep UNSURE rather than assigning the status '
                    'of an unrelated similarly named practice or replacing the registered lead '
                    'with its collaborator. This is a documented entity-type interpretation; '
                    'uncertain identities remain unresolved. Existing registry names/classes and '
                    'historical portfolios are not merged.',
  'trials': [{'nct_id': 'NCT04202757',
              'protocol_sha256': '9ae860f03e2d24a5ca2b46eb052c84cc9bdb7b45acf803678ec5be46a94a5386'}]}]


def fingerprint(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def protocol_fingerprint(protocol):
    text = json.dumps(protocol, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_csv(path, required):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, delimiter=";")
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not set(required).issubset(fields):
            raise RuntimeError(f"Missing or duplicate columns in {path.name}.")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise RuntimeError(f"Malformed rows in {path.name} need review.")
    return rows, fields


def index_rows(rows, columns, label):
    indexed = {}
    for row in rows:
        key = tuple(row[column] for column in columns)
        if any(not item for item in key) or key in indexed:
            raise RuntimeError(f"Blank or duplicate keys in {label} need review.")
        indexed[key] = row
    return indexed


def update_row(row, updates, fields):
    row.update(updates)
    for column in updates:
        if column not in fields:
            fields.append(column)


def stage_csv(path, rows, fields, stamp):
    temporary = path.with_name(path.name + f".rule18_{stamp}.tmp")
    try:
        with temporary.open("w", encoding="utf-8-sig", newline="") as target:
            writer = csv.DictWriter(target, fieldnames=fields, delimiter=";", restval="")
            writer.writeheader()
            writer.writerows(rows)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return temporary


def main(project_folder):
    review = project_folder / "data" / "review" / SNAPSHOT_NAME
    processed = project_folder / "data" / "processed" / SNAPSHOT_NAME
    raw_file = project_folder / "data" / "raw" / SNAPSHOT_NAME / "all_studies.json"
    sponsor_file = review / "sponsor_commercial_review.csv"
    decisions_file = review / "clinical_eligibility_decisions.csv"
    pack_file = processed / "clinical_review_pack.csv"
    sponsor_rows, sponsor_fields = read_csv(sponsor_file, ["lead_sponsor", "sponsor_class", "commercial_decision"])
    decision_rows, decision_fields = read_csv(decisions_file, ["nct_id", "clinical_decision"])
    pack_rows, _ = read_csv(pack_file, ["nct_id", "lead_sponsor", "sponsor_class", "review_group"])
    sponsors = index_rows(sponsor_rows, ["lead_sponsor", "sponsor_class"], "sponsor register")
    decisions = index_rows(decision_rows, ["nct_id"], "clinical register")
    pack = index_rows(pack_rows, ["nct_id"], "review pack")
    if not set(pack).issubset(decisions):
        raise RuntimeError("Review-pack IDs are missing from the clinical register.")
    if any(row["commercial_decision"] not in {"", "YES", "NO", "UNSURE"} for row in sponsor_rows):
        raise RuntimeError("An unrecognized commercial decision needs review.")
    if any(row["clinical_decision"] not in {"INCLUDE", "EXCLUDE", "PENDING"} for row in decision_rows):
        raise RuntimeError("An unrecognized clinical decision needs review.")

    studies = json.loads(raw_file.read_text(encoding="utf-8"))["studies"]
    protocols = {}
    for study in studies:
        protocol = study["protocolSection"]
        trial_id = protocol["identificationModule"]["nctId"]
        if trial_id in protocols:
            raise RuntimeError("Duplicate trial IDs in the raw snapshot.")
        protocols[trial_id] = protocol

    # Verify the original trial-to-sponsor links and frozen source protocols first.
    batch_keys = set()
    batch_trial_ids = set()
    for entry in ENTITY_BATCH:
        key = (entry["lead_sponsor"], entry["sponsor_class"])
        if key in batch_keys or key not in sponsors:
            raise RuntimeError("This batch has a duplicate or missing sponsor key.")
        batch_keys.add(key)
        for trial in entry["trials"]:
            trial_id = trial["nct_id"]
            if trial_id in batch_trial_ids or (trial_id,) not in pack or trial_id not in protocols:
                raise RuntimeError(f"Missing or duplicate batch trial {trial_id}.")
            batch_trial_ids.add(trial_id)
            row = pack[(trial_id,)]
            protocol = protocols[trial_id]
            raw_sponsor = protocol.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {})
            raw_key = (raw_sponsor.get("name", ""), raw_sponsor.get("class", ""))
            if raw_key != key or (row["lead_sponsor"], row["sponsor_class"]) != key:
                raise RuntimeError(f"{trial_id} no longer matches the reviewed sponsor.")
            if row["review_group"] != "SPONSOR_IDENTITY_REVIEW":
                raise RuntimeError(f"{trial_id} is not in the original sponsor-review group.")
            if protocol_fingerprint(protocol) != trial["protocol_sha256"]:
                raise RuntimeError(f"{trial_id} differs from the reviewed snapshot; re-review before applying decisions.")

    recorded_at = datetime.now(timezone.utc)
    sponsor_updates = []
    excluded_ids = []
    preserved_conflicts = []
    clinical_conflicts = []
    for entry in ENTITY_BATCH:
        key = (entry["lead_sponsor"], entry["sponsor_class"])
        sponsor_row = sponsors[key]
        existing = sponsor_row["commercial_decision"]
        if not existing:
            updates = {field: entry[field] for field in ("commercial_decision", "organization_type", "evidence_url", "evidence_publication_date", "evidence_accessed_on", "evidence_access_mode", "supplementary_evidence_json", "decision_notes")}
            updates["commercial_decision_method"] = "LLM_ASSISTED_SPONSOR_ENTITY_REVIEW"
            updates["entity_review_batch"] = "SPONSOR_ENTITY_BATCH18_V1"
            updates["entity_recorded_at_utc"] = recorded_at.isoformat()
            update_row(sponsor_row, updates, sponsor_fields)
            sponsor_updates.append({"lead_sponsor": key[0], "sponsor_class": key[1], "decision": entry["commercial_decision"]})
        elif existing != entry["commercial_decision"]:
            preserved_conflicts.append({"lead_sponsor": key[0], "sponsor_class": key[1], "existing": existing, "proposed": entry["commercial_decision"]})
            continue

        # Commercial YES is not a clinical inclusion rule.
        if sponsor_row["commercial_decision"] != "NO":
            continue
        for trial in entry["trials"]:
            trial_id = trial["nct_id"]
            clinical = decisions[(trial_id,)]
            if clinical["clinical_decision"] != "PENDING":
                if clinical["clinical_decision"] == "INCLUDE":
                    clinical_conflicts.append(trial_id)
                continue
            source_note = sponsor_row.get("decision_notes", "")
            source_url = sponsor_row.get("evidence_url", "")
            evidence = (
                "Registered lead: " + key[0] + "\nRegistered sponsor class: " + key[1]
                + "\nCommercial decision: NO\nOrganization type: " + sponsor_row.get("organization_type", "")
                + "\nInstitutional evidence URL: " + source_url
                + "\nEvidence accessed on: " + sponsor_row.get("evidence_accessed_on", "")
                + "\nEntity interpretation / evidence paraphrase: " + source_note
            )
            updates = {
                "clinical_decision": "EXCLUDE",
                "reason_code": "NONCOMMERCIAL_LEAD_SPONSOR",
                "decision_notes": "Registered lead has a documented NO commercial-company decision. The study fails the sponsor eligibility criterion; this exclusion makes no independent judgment about clinical efficacy or the remaining clinical criteria. " + source_note,
                "decision_method": "DOCUMENTED_SPONSOR_ELIGIBILITY_RULE_V1",
                "recorded_at_utc": recorded_at.isoformat(),
                "source_excerpt": evidence[:12000],
                "source_excerpt_truncated": str(len(evidence) > 12000),
                "source_protocol_sha256": trial["protocol_sha256"],
                "sponsor_entity_decision": "NO",
                "sponsor_entity_evidence_url": source_url,
                "sponsor_entity_evidence_accessed_on": sponsor_row.get("evidence_accessed_on", ""),
            }
            update_row(clinical, updates, decision_fields)
            excluded_ids.append(trial_id)

    if sponsor_updates or excluded_ids:
        stamp = recorded_at.strftime("%Y%m%dT%H%M%S_%fZ")
        backups = review / "backups"
        backups.mkdir(parents=True, exist_ok=True)
        sponsor_backup = backups / f"sponsor_decisions_before_rule18_{stamp}.csv"
        clinical_backup = backups / f"clinical_decisions_before_rule18_{stamp}.csv"
        before_hashes = {"sponsor_decisions": fingerprint(sponsor_file), "clinical_decisions": fingerprint(decisions_file)}
        input_hashes = {"raw_snapshot": fingerprint(raw_file), "review_pack": fingerprint(pack_file)}
        shutil.copy2(sponsor_file, sponsor_backup)
        shutil.copy2(decisions_file, clinical_backup)
        log_file = review / f"sponsor_entities18_log_{stamp}.json"
        log = {
            "batch": "SPONSOR_ENTITY_BATCH18_V1", "snapshot": SNAPSHOT_NAME,
            "recorded_at_utc": recorded_at.isoformat(), "status": "PREPARED",
            "sponsor_updates": sponsor_updates, "clinical_excluded_ids": excluded_ids,
            "preserved_sponsor_conflicts": preserved_conflicts, "preserved_clinical_conflicts": clinical_conflicts,
            "before_sha256": before_hashes, "input_sha256": input_hashes,
            "backups": {"sponsor_decisions": str(sponsor_backup), "clinical_decisions": str(clinical_backup)},
            "entity_adjudications": ENTITY_BATCH,
        }
        staged = []
        try:
            if sponsor_updates:
                staged.append((stage_csv(sponsor_file, sponsor_rows, sponsor_fields, stamp), sponsor_file))
            if excluded_ids:
                staged.append((stage_csv(decisions_file, decision_rows, decision_fields, stamp), decisions_file))
            log_file.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
            for temporary, target in staged:
                temporary.replace(target)
            log["status"] = "COMPLETE"
            log["after_sha256"] = {"sponsor_decisions": fingerprint(sponsor_file), "clinical_decisions": fingerprint(decisions_file)}
            log_file.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as error:
            log["status"] = "INCOMPLETE_CHECK_BACKUPS_AND_RERUN"
            log["error"] = str(error)
            log_file.write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
            raise RuntimeError("The batch could not finish writing. Backups and a log were saved. Close CSV files in Excel and rerun script 18; earlier decisions are preserved.") from error
        finally:
            for temporary, _ in staged:
                temporary.unlink(missing_ok=True)
        print("Sponsor backup saved to:", sponsor_backup)
        print("Clinical backup saved to:", clinical_backup)
        print("Batch log saved to:", log_file)

    print("SPONSOR-ENTITY REVIEW: SECOND BATCH APPLIED")
    print("Sponsor name/class entries checked:", len(ENTITY_BATCH))
    print("New sponsor YES decisions:", sum(row["decision"] == "YES" for row in sponsor_updates))
    print("New sponsor NO decisions:", sum(row["decision"] == "NO" for row in sponsor_updates))
    print("New sponsor UNSURE assessments:", sum(row["decision"] == "UNSURE" for row in sponsor_updates))
    print("New clinical EXCLUDE decisions:", len(excluded_ids))
    print("New clinical INCLUDE decisions: 0")
    print()
    counts = Counter(row["clinical_decision"] for row in decision_rows)
    for label in ("INCLUDE", "EXCLUDE", "PENDING"):
        print(f"{label:8s} {counts[label]:4d}")
    commercial_pending = 0
    unresolved_pending = 0
    pending_sponsor_keys = set()
    for (trial_id,), row in decisions.items():
        if row["clinical_decision"] != "PENDING" or (trial_id,) not in pack:
            continue
        trial = pack[(trial_id,)]
        key = (trial["lead_sponsor"], trial["sponsor_class"])
        status = sponsors.get(key, {}).get("commercial_decision", "")
        if status == "YES" or (not status and key[1] == "INDUSTRY"):
            commercial_pending += 1
        else:
            unresolved_pending += 1
            pending_sponsor_keys.add(key)
    print()
    print("Pending trials with commercial lead confirmed; clinical review still needed:", commercial_pending)
    print("Pending trials needing more sponsor review:", unresolved_pending)
    print("Distinct sponsor name/class entries in that remaining sponsor review:", len(pending_sponsor_keys))
    print("Preserved contrary sponsor decisions:", len(preserved_conflicts))
    print("Preserved clinical INCLUDE decisions with a sponsor conflict:", len(clinical_conflicts))
    print()
    print("Saved sponsor register:", sponsor_file)
    print("Saved clinical register:", decisions_file)
    print("Prior decisions and notes were preserved. PENDING remains unresolved.")
    print("Company type alone does not establish clinical eligibility; sponsor aliases remain separate.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    main(args.project)
