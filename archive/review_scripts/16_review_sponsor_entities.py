"""Apply the first documented sponsor-entity review batch to the school snapshot.

Run: python 16_review_sponsor_entities.py
There are 25 reviewed sponsor name/class entries: 22 NO and 3 YES.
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
ENTITY_BATCH = [{'lead_sponsor': 'Shanghai East Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public university-affiliated hospital',
  'evidence_url': 'https://www.easthospital.cn/English/index/about.shtml',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The hospital identifies itself as East Hospital affiliated to Tongji '
                    'University and describes its participation in the Shanghai public-hospital '
                    'system. The registered lead is the public academic hospital, not a business '
                    'collaborator. Entity-type interpretation of the registered lead. Contemporary '
                    'sources do not establish every historical ownership detail; no aliases, '
                    'subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT05435755',
              'protocol_sha256': 'bdb854b0565079900b83d4c0eb20930b453a026b43364008abd2a9efe3f02e65'},
             {'nct_id': 'NCT04414813',
              'protocol_sha256': '603ffcd7df3903668687cff828150b85d04954a7edae78cca0fbe1eb38353965'},
             {'nct_id': 'NCT05691114',
              'protocol_sha256': '81fceaca242f80d5d8e60eee207c93ffe87d14e81e39b85fb445e9b23a4753b2'}]},
 {'lead_sponsor': 'Xuanwu Hospital, Beijing',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'University clinical medical school / hospital',
  'evidence_url': 'https://en.ccmu.edu.cn/AboutCMU/AffiliatedHospitals/index.htm',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'Capital Medical University explicitly lists Xuanwu Hospital as its First '
                    'Clinical Medical School. Classified as an academic institutional lead under '
                    'the study definition; commercial collaborators are not substituted for it. '
                    'Entity-type interpretation of the registered lead. Contemporary sources do '
                    'not establish every historical ownership detail; no aliases, subsidiaries or '
                    'parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT03594656',
              'protocol_sha256': '409e64bcd0398abcabe51447fac7264ad2579f691806fd3d0d7f6f8a68aafcdc'},
             {'nct_id': 'NCT05901818',
              'protocol_sha256': '95bc10a6d22c44b56459e6ed0cba26202286d960568df226d879fbc2ad2ffb4b'},
             {'nct_id': 'NCT06607900',
              'protocol_sha256': '3815ff72b983eeb6470c9c157165854d364723416ad9400c39dfddcc2bde4cd6'}]},
 {'lead_sponsor': 'Calibr, a division of Scripps Research',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Nonprofit translational research institute',
  'evidence_url': 'https://calibr.scripps.edu/our-story/',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official Calibr-Skaggs history calls it a nonprofit translational '
                    'research center, founded in 2012 as an independent nonprofit and now a '
                    'Scripps Research division. Its drug-development activity does not make the '
                    'registered nonprofit lead a commercial company. Entity-type interpretation of '
                    'the registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT05950906',
              'protocol_sha256': 'a875769d2a807e85ff6e41815f1216d3c22510133efa3dc9d4aba9dee14ed8c7'}]},
 {'lead_sponsor': 'Center for Neurology, Stockholm',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public regional healthcare / academic center',
  'evidence_url': 'https://regionstockholm.varbi.com/se/what:job/jobID:972893/type:job/where:125/apply:1',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'Region Stockholm identifies Centrum for neurologi at Akademiskt '
                    'specialistcentrum as part of Stockholms Lans Sjukvardsomrade (SLSO), a '
                    'regional healthcare provider. The snapshot investigator affiliation also '
                    'names this SLSO unit, resolving the English sponsor-name match. Entity-type '
                    'interpretation of the registered lead. Contemporary sources do not establish '
                    'every historical ownership detail; no aliases, subsidiaries or parent '
                    'portfolios are merged.',
  'trials': [{'nct_id': 'NCT04305002',
              'protocol_sha256': '5e1844fd4fe422c9edd810bf816e22b802c0fbc61db1e5c436294fc5479169c4'}]},
 {'lead_sponsor': 'China Medical University Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Nonprofit university hospital',
  'evidence_url': 'https://www.medicaltravel.org.tw/Hospital-Content.aspx?id=51&l=2',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The Taiwan medical-travel hospital profile explicitly classifies ownership as '
                    'Non-Profit Proprietary Hospitals. This is the China Medical University '
                    'Hospital profile, not a name-based assumption that a private hospital must be '
                    'commercial. Entity-type interpretation of the registered lead. Contemporary '
                    'sources do not establish every historical ownership detail; no aliases, '
                    'subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT04470037',
              'protocol_sha256': 'df2b26236391d41ddee395f0de0994f9bae77c2d8a4acf003aae4bfd3e048cb1'}]},
 {'lead_sponsor': 'Fondazione I.R.C.C.S. Istituto Neurologico Carlo Besta',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public-law research hospital foundation',
  'evidence_url': 'https://www.istituto-besta.it/attachments/permanent_download/amministrazione-trasparente/2110/bilancio-preventivo-2026',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The institute budget document states that Carlo Besta became a foundation '
                    'with public-law legal personality in 2006. Classified as a public '
                    'research-hospital foundation, rather than a commercial-company lead. '
                    'Entity-type interpretation of the registered lead. Contemporary sources do '
                    'not establish every historical ownership detail; no aliases, subsidiaries or '
                    'parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT05287503',
              'protocol_sha256': '57a277e9a72dd58bd46de52337fa7b2aa69b138edfb14b0ad897f194e286a746'}]},
 {'lead_sponsor': "Fundació Institut de Recerca de l'Hospital de la Santa Creu i Sant Pau",
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Hospital research foundation',
  'evidence_url': 'https://recercasantpau.cat/en/financial-accounting-and-budget-management',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official transparency page identifies the Research Institute Foundation '
                    'of Hospital de la Santa Creu i Sant Pau and its research accounts and '
                    'governance. Classified as an institutional hospital-research foundation under '
                    'the study scope, not as a pharmaceutical company or CRO. Entity-type '
                    'interpretation of the registered lead. Contemporary sources do not establish '
                    'every historical ownership detail; no aliases, subsidiaries or parent '
                    'portfolios are merged.',
  'trials': [{'nct_id': 'NCT05709301',
              'protocol_sha256': '4daa48b25ab2aba1644d94e9209d6cf63d35ffa4b754455dd8739c8f6cbb636e'}]},
 {'lead_sponsor': 'HealthPartners Institute',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Nonprofit health-system research institute',
  'evidence_url': 'https://www.healthpartners.com/institute/about/',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official institute profile identifies HealthPartners Institute as the '
                    'research/education component of a nonprofit health system. No company '
                    'collaborator is substituted for the registered institutional lead. '
                    'Entity-type interpretation of the registered lead. Contemporary sources do '
                    'not establish every historical ownership detail; no aliases, subsidiaries or '
                    'parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT04251585',
              'protocol_sha256': 'd4d6d9463d12bee34ef09c2e4215ccd7c315b843570e7eaf450d7f547de68820'}]},
 {'lead_sponsor': 'Inje University',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'University / academic institution',
  'evidence_url': 'https://www.paik.ac.kr/paik_eng/user/contents/view.do?menuNo=2300022',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official Inje/Paik university profile describes Inje University and its '
                    'founding by a private public-interest foundation. Classified as an academic '
                    'university lead, not a commercial company. Entity-type interpretation of the '
                    'registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT02415062',
              'protocol_sha256': 'c52dc83c6ed88bac62cc6d4c46bec6a36104db6cc4b9afc971598a191f0cbcb3'}]},
 {'lead_sponsor': 'Maria Sklodowska-Curie National Research Institute of Oncology',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'State research institute',
  'evidence_url': 'https://nio.gov.pl/jednostki-organizacyjne',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official organization page identifies NIO-PIB as the Maria '
                    'Sklodowska-Curie State Research Institute. The registered state research '
                    'institute is outside the commercial-company lead definition; this decision '
                    'makes no clinical eligibility claim about the study. Entity-type '
                    'interpretation of the registered lead. Contemporary sources do not establish '
                    'every historical ownership detail; no aliases, subsidiaries or parent '
                    'portfolios are merged.',
  'trials': [{'nct_id': 'NCT02406105',
              'protocol_sha256': '6700bd0efe1b716b5fd867263b0d9fa0e110d8b4136350826604469b8523f139'}]},
 {'lead_sponsor': 'National Cheng-Kung University Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'National university hospital',
  'evidence_url': 'https://researchoutput.ncku.edu.tw/en/organisations/national-cheng-kung-university-hospital/',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The university organization profile explicitly describes NCKUH as a national '
                    'hospital established in 1980 and opened in 1988. Classified as a national '
                    'university-hospital lead. Entity-type interpretation of the registered lead. '
                    'Contemporary sources do not establish every historical ownership detail; no '
                    'aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT02917122',
              'protocol_sha256': '6f10a31a6453d7721f2e81fe3ee09a394ed248ce74ea51bdae911bc1943699c6'}]},
 {'lead_sponsor': 'National Neuroscience Institute',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public healthcare specialty institute',
  'evidence_url': 'https://www.nni.com.sg/about-nni',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The institute identifies itself as part of SingHealth, a public healthcare '
                    'cluster, and its academic medical center. This resolves the institutional '
                    'type of the Singapore lead. Entity-type interpretation of the registered '
                    'lead. Contemporary sources do not establish every historical ownership '
                    'detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT04491383',
              'protocol_sha256': '7c863b3d1c5c7e4a1d522a5ab176393dc9738d1b5053fce878b73585f225a8bd'}]},
 {'lead_sponsor': 'Ottawa Hospital Research Institute',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Not-for-profit hospital research corporation',
  'evidence_url': 'https://ohri.ca/en/who-we-are/organizational-structure',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official governance page explicitly describes OHRI as a not-for-profit '
                    'corporation fulfilling the hospital research mission. Incorporation alone '
                    'does not imply a for-profit sponsor. Entity-type interpretation of the '
                    'registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT02382198',
              'protocol_sha256': '26c9dd6a2346d03ff5d7cab59e8d51a81a958c566c614e1c029ba8111e64a483'}]},
 {'lead_sponsor': 'Phramongkutklao College of Medicine and Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Military medical college / public hospital',
  'evidence_url': 'https://www.ha.or.th/EN/Hospitals/Certificate%20Status/Details/680',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The Thai Healthcare Accreditation Institute identifies Phramongkutklao '
                    'Hospital under the Royal Thai Army Medical Department. The registered '
                    'military medical college/hospital is classified as a public academic '
                    'healthcare lead. Entity-type interpretation of the registered lead. '
                    'Contemporary sources do not establish every historical ownership detail; no '
                    'aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT05551182',
              'protocol_sha256': '578771d836b7811cc7dbe6bfef9f6ba7101731ef032644547a1efdea4d47a036'}]},
 {'lead_sponsor': 'Region Skane',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Regional public authority',
  'evidence_url': 'https://www.skane.se/en/politics-and-democracy/how-region-skane-is-governed/',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official regional governance page describes Region Skane as a tax-funded, '
                    'self-governing administrative region with an elected council. It is a public '
                    'authority rather than a commercial company. Entity-type interpretation of the '
                    'registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT05635409',
              'protocol_sha256': '65b54456ddd83b7b68b1a8c59c8749aec6e0ca592daf6dfce231fd77a0334947'}]},
 {'lead_sponsor': 'Seoul National University Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'National public university hospital',
  'evidence_url': 'https://www.snuh.org/global/en/about/newsView.do?bbs_no=6813',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'An official SNUH institutional statement explicitly describes it as a '
                    'national public hospital. The registered public academic hospital is outside '
                    'the commercial-company lead definition. Entity-type interpretation of the '
                    'registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT02789592',
              'protocol_sha256': 'd28086aed8ac40193c2b837738eb70c59923bd5f8e09da7622259f15a0d3c6b9'}]},
 {'lead_sponsor': 'Taipei Medical University Shuang Ho Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Ministry-affiliated university hospital',
  'evidence_url': 'https://www.cdc.gov.tw/En/Category/ListContent/C4w0xUaCBCKzdd6BxDGWcA?uaid=LgG4_1kPzR7S1lAA634XJg',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The Taiwan CDC hospital directory lists the exact institution as Taipei '
                    'Medical University Shuang Ho Hospital, Ministry of Health and Welfare. '
                    'Classified as a government/academic institutional lead under this study '
                    'scope; no private company is substituted for the named lead. Entity-type '
                    'interpretation of the registered lead. Contemporary sources do not establish '
                    'every historical ownership detail; no aliases, subsidiaries or parent '
                    'portfolios are merged.',
  'trials': [{'nct_id': 'NCT03958708',
              'protocol_sha256': 'd3c2a4a1a40c853bc395f89cc4b2a1ef5e05737d63454a4c8c7a16500ad24ca7'}]},
 {'lead_sponsor': 'The Foundation for Orthopaedics and Regenerative Medicine',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': '501(c)(3) nonprofit research foundation',
  'evidence_url': 'https://www.thepsci.com/psci-difference-stem-cell.html',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The site of its medical director explicitly identifies the Foundation for '
                    'Orthopaedics and Regenerative Medicine as a 501(c)(3) nonprofit research '
                    'foundation. The snapshot contact is the same medical director, Chadwick '
                    'Prodromos. The related treatment clinic is not substituted for the registered '
                    'foundation. Entity-type interpretation of the registered lead. Contemporary '
                    'sources do not establish every historical ownership detail; no aliases, '
                    'subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT05152394',
              'protocol_sha256': '41ef69b2174c19bd517687695b654684bade89185d3d8a69e49b7a3eddb6264e'}]},
 {'lead_sponsor': 'The Fourth Affiliated Hospital of Zhejiang University School of Medicine',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'University-affiliated hospital',
  'evidence_url': 'https://www.ezhejiang.gov.cn/eyiwu/2019-11/13/c_342629.htm',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The Zhejiang government hospital profile identifies the Fourth Affiliated '
                    'Hospital of Zhejiang University School of Medicine and its academic role. '
                    'Classified as a university institutional lead under the stated scope. '
                    'Entity-type interpretation of the registered lead. Contemporary sources do '
                    'not establish every historical ownership detail; no aliases, subsidiaries or '
                    'parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT06356662',
              'protocol_sha256': '61e31e469f47e4d7906792f7527ac73b519a4a4941484f2ef9b7d36914950aa5'}]},
 {'lead_sponsor': 'Wayne State University',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public research university',
  'evidence_url': 'https://gme.med.wayne.edu/wsu',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'Wayne State School of Medicine describes the university as a public urban '
                    'research university. The registered academic institution is outside the '
                    'commercial-company lead definition. Entity-type interpretation of the '
                    'registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT03858270',
              'protocol_sha256': '85c108a0e78ab800403b4a85c25f99e3beac53866dba91e1f9047d803ec52194'}]},
 {'lead_sponsor': 'Yonsei University',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'University / academic institution',
  'evidence_url': 'https://www.yonsei.ac.kr/en_sc/1776/subview.do',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official university profile describes Yonsei University and its campuses, '
                    'colleges and graduate schools. Classified as an academic university lead; '
                    'private university status does not by itself make it a commercial-company '
                    'lead. Entity-type interpretation of the registered lead. Contemporary sources '
                    'do not establish every historical ownership detail; no aliases, subsidiaries '
                    'or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT02450786',
              'protocol_sha256': 'b1fd582c46e2f6b80bf6bc73af7a94c8a0c0a67a29e7dbf5ff14ad53ea37d42c'}]},
 {'lead_sponsor': 'Zhujiang Hospital',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'NO',
  'organization_type': 'Public university-affiliated hospital',
  'evidence_url': 'https://www.smu.edu.cn/english/info/1026/1066.htm',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'Southern Medical University identifies Zhujiang Hospital as its Second '
                    'Affiliated Hospital / Second School of Clinical Medicine and describes '
                    'transfer with the university to Guangdong Provincial Government in 2004. '
                    'Classified as a public academic hospital lead. Entity-type interpretation of '
                    'the registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT05997043',
              'protocol_sha256': '6044349a17bd99affe9265ff018c93b7913b9497f4a8160a0e45d8566e36f8b5'}]},
 {'lead_sponsor': 'IRCCS San Raffaele Roma',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'YES',
  'organization_type': 'Corporate private research hospital',
  'evidence_url': 'https://sanraffaele.it/wp-content/uploads/2025/07/FASCICOLO-2024_IRCCS-SR-Roma-S.r.l.pdf',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The official 2024 financial report identifies IRCCS San Raffaele Roma S.r.l., '
                    'tax identifier 10636891003, as a limited-liability company with share capital '
                    'and shareholder San Raffaele S.p.A. Match is to the Rome/Pisana institution '
                    'in the snapshot, not the similarly named Milan hospital. Classify the '
                    'registered corporate hospital as commercial; do not merge its portfolio with '
                    'the shareholder. Entity-type interpretation of the registered lead. '
                    'Contemporary sources do not establish every historical ownership detail; no '
                    'aliases, subsidiaries or parent portfolios are merged. Financial evidence '
                    'refers to the year ended 2024-12-31; publication date is not asserted.',
  'trials': [{'nct_id': 'NCT02763137',
              'protocol_sha256': 'b1c1da0cb42a0caf114295636131c04ed10aa58530bf52c2afdaebb9307175fb'},
             {'nct_id': 'NCT04569656',
              'protocol_sha256': '5133e7b12ed6b16b296081fc5a41c5c58a70ca933c086d73dff8aedfea381c16'}]},
 {'lead_sponsor': 'Medi Help Line',
  'sponsor_class': 'OTHER',
  'commercial_decision': 'YES',
  'organization_type': 'Commercial clinical research / regulatory services company',
  'evidence_url': 'https://www.medihelpline.net/about-us',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'Its official company profile describes Medi Help Line as a healthcare '
                    'outsourcing company providing clinical research and regulatory services to '
                    'pharmaceutical/device companies. The snapshot study director is Ok Nam Park '
                    'of Medihelpline Co., Ltd., matching the official CEO profile. Commercial '
                    'CRO/service-company leads are included under the same entity rule used for '
                    'Invicro; no product ownership is inferred. Entity-type interpretation of the '
                    'registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT04220762',
              'protocol_sha256': '46ba3c4eb2274873cba99f8c4c00fadb0fc27d312475d716d44a3320ccff2c54'}]},
 {'lead_sponsor': 'OMNI Medical Services, LLC',
  'sponsor_class': 'NETWORK',
  'commercial_decision': 'YES',
  'organization_type': 'Commercial physician-owned healthcare services company',
  'evidence_url': 'https://www.omnidoctors.com/post/omni-signs-master-distribution-agreement-with-ryah-group',
  'evidence_publication_date': '',
  'evidence_accessed_on': '2026-11-22',
  'decision_notes': 'The registered sponsor links to omnidoctors.com and names Ryan Lakin. The '
                    'official company announcement identifies OMNI Medical Services LLC as a '
                    'physician-owned healthcare/certification company and describes a commercial '
                    'distribution agreement. Confirm commercial identity; clinical eligibility of '
                    'its broad cannabis registration remains unresolved. Do not infer that RYAH '
                    'owns the sponsor or merge their portfolios. Entity-type interpretation of the '
                    'registered lead. Contemporary sources do not establish every historical '
                    'ownership detail; no aliases, subsidiaries or parent portfolios are merged.',
  'trials': [{'nct_id': 'NCT03944447',
              'protocol_sha256': '993843d4c0d8921f0679a0629712acb286e56460e4fbe05c292201265da0be27'}]}]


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
    temporary = path.with_name(path.name + f".rule16_{stamp}.tmp")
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
            updates = {field: entry[field] for field in ("commercial_decision", "organization_type", "evidence_url", "evidence_publication_date", "evidence_accessed_on", "decision_notes")}
            updates["commercial_decision_method"] = "LLM_ASSISTED_SPONSOR_ENTITY_REVIEW"
            updates["entity_review_batch"] = "SPONSOR_ENTITY_BATCH16_V1"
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
        sponsor_backup = backups / f"sponsor_decisions_before_rule16_{stamp}.csv"
        clinical_backup = backups / f"clinical_decisions_before_rule16_{stamp}.csv"
        before_hashes = {"sponsor_decisions": fingerprint(sponsor_file), "clinical_decisions": fingerprint(decisions_file)}
        input_hashes = {"raw_snapshot": fingerprint(raw_file), "review_pack": fingerprint(pack_file)}
        shutil.copy2(sponsor_file, sponsor_backup)
        shutil.copy2(decisions_file, clinical_backup)
        log_file = review / f"sponsor_entities16_log_{stamp}.json"
        log = {
            "batch": "SPONSOR_ENTITY_BATCH16_V1", "snapshot": SNAPSHOT_NAME,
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
            raise RuntimeError("The batch could not finish writing. Backups and a log were saved. Close CSV files in Excel and rerun script 16; earlier decisions are preserved.") from error
        finally:
            for temporary, _ in staged:
                temporary.unlink(missing_ok=True)
        print("Sponsor backup saved to:", sponsor_backup)
        print("Clinical backup saved to:", clinical_backup)
        print("Batch log saved to:", log_file)

    print("SPONSOR-ENTITY REVIEW: FIRST BATCH APPLIED")
    print("Sponsor name/class entries checked:", len(ENTITY_BATCH))
    print("New sponsor YES decisions:", sum(row["decision"] == "YES" for row in sponsor_updates))
    print("New sponsor NO decisions:", sum(row["decision"] == "NO" for row in sponsor_updates))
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
