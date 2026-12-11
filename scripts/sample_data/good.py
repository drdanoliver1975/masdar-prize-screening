"""Four good applications: credible and operating, but with gaps such as self-reported figures, partial audits
or a figure that does not reconcile."""
from .common import att, build, f, m

SYN04 = build(
    "SYN-04", "Good",
    {"name": "Sanjeevani Mobile Diagnostics Pvt Ltd", "type": "SME", "legal_form": "Private limited company", "country": "India", "hq_city": "Bhubaneswar",
     "founded_year": 2018, "years_operating": 9, "registration_number": "IN-CIN-U85100OR2018PTC029114", "employees": 186,
     "website": "https://sanjeevani-diagnostics.example", "previous_winner": False, "stated_annual_revenue_usd": 2400000,
     "principals": ["Dr Ananya Mishra", "Rohit Patnaik"],
     "contact": {"name": "Dr Ananya Mishra", "title": "Founder and CEO", "email": "ananya@sanjeevani-diagnostics.example"}},
    "Health",
    {"name": "Sanjeevani screening vans", "tagline": "Solar-powered vans with AI-read chest X-rays for tuberculosis screening in remote districts",
     "stage": "In market", "trl": 8, "markets": ["India (Odisha, Jharkhand)"], "customers_or_users": "District health departments; patients in tribal and rural blocks"},
    {"beneficiaries_total": 410000, "beneficiaries_description": "People screened for tuberculosis since 2020"},
    [
        """Tuberculosis is still India's deadliest infectious disease, and many cases in tribal districts are never diagnosed because the nearest X-ray machine is hours away. Our vans carry a portable digital X-ray unit powered by rooftop solar panels and batteries, and an AI model reads each image in under a minute and flags presumptive TB. Flagged patients give a sputum sample on the spot, which goes to a molecular test the same day. The new part is doing screening, triage and sample transport in one visit, without grid power.""",
        """Government mobile units exist but run on diesel generators and need a radiologist to read images days later. We give results in minutes, run on solar power and reach villages without roads suitable for large trucks. Our AI reader is a licensed commercial model validated for Indian populations; our own software manages patient follow-up.""",
        """We operate 14 vans. In a 2024 district study with the state TB cell, our AI triage had 93% sensitivity against molecular testing (A1). We are paid per person screened under contracts with two state governments, and revenue grew from USD 1.1 million in 2023 to USD 2.1 million in 2025 (A3). We were loss-making in 2023 and broke even in 2024.""",
        """Two state governments contract us, covering 11 districts. Since 2020 we have screened 410,000 people. Demand exceeds our capacity: three more districts have asked for vans.""",
        """We have screened 410,000 people and found 6,850 people with TB who started treatment, about one in four of the cases notified in our blocks in 2025 (A1). Diagnosis now takes one day instead of an average of 23. We estimate this has prevented around 20,000 further infections, based on published transmission rates; we have not measured this directly.""",
        """Each van replaces a diesel generator and avoids about 9 tonnes of CO2 a year. Patients save an average of USD 18 in travel and lost wages per screening, according to our patient feedback forms.""",
        """We have a board of five including one independent director. Our 2024 and 2025 accounts are audited; 2023 figures are management accounts because we changed auditors (A3). Our income depends on two government contracts, which is a risk we are addressing by bidding in a third state.""",
        """Four new vans (USD 360,000), a follow-up call centre to keep patients on treatment (USD 140,000) and a study of treatment completion (USD 100,000).""",
        """Sheikh Zayed cared for the health of every person regardless of where they lived. We take care to the people the health system finds hardest to reach, and we train young women from tribal communities as van technicians.""",
        """Our van design and screening protocol have been shared with the national TB programme, and one state has asked to use our protocol in its own mobile units.""",
        """Village health workers now organise screening days and bring people with a cough to the van. Stigma is falling: in follow-up interviews people say they are more willing to be tested because results are quick and private.""",
    ],
    [
        m("IM1", "People screened for TB", 410000, "people", "2020-2025", "A2", "beneficiaries"),
        m("IM2", "People diagnosed and started on treatment", 6850, "people", "2020-2025", "A1"),
        m("IM3", "AI triage sensitivity versus molecular test", 93, "%", "2024", "A1"),
        m("IM4", "Infections prevented (modelled)", 20000, "people", "2020-2025", ""),
        m("IM5", "Patient savings per screening", 18, "USD", "2025", ""),
    ],
    [f(2023, 1100000, -180000, 1900000, audited=False), f(2024, 1600000, 12000, 2300000), f(2025, 2100000, 95000, 2800000)],
    [{"item": "Four new screening vans", "amount_usd": 360000},
     {"item": "Treatment follow-up call centre", "amount_usd": 140000},
     {"item": "Treatment completion study", "amount_usd": 100000}],
    [
        att("A1", "State_TB_Cell_Evaluation_2024.pdf", "State TB cell district evaluation, 2024", """
State TB Cell, Department of Health. Evaluation of Sanjeevani mobile screening in three districts, January to December 2024. 1,912 people tested with both AI triage and molecular test: AI sensitivity 93%, specificity 74%. Cumulative people diagnosed through van screening and started on treatment, 2020 to 2025 (programme data): 6,850. Median time from screening to treatment start: 1 day (van) versus 23 days (facility pathway).
"""),
        att("A2", "Sanjeevani_Screening_Register_Summary.pdf", "Screening register summary 2020-2025", """
Internal summary of the screening register, prepared by Sanjeevani. People screened by year: 2020 21,000; 2021 48,000; 2022 66,000; 2023 79,000; 2024 92,000; 2025 104,000. Total 410,000. Not externally audited.
"""),
        att("A3", "Sanjeevani_Financial_Statements.pdf", "Financial statements 2023-2025", """
2023 (management accounts, unaudited): revenue USD 1,100,000; net loss 180,000. 2024 (audited): revenue 1,600,000; net income 12,000. 2025 (audited): revenue 2,100,000; net income 95,000; total assets 2,800,000. Two government contracts provide 96% of 2025 revenue.
"""),
    ],
    "https://www.youtube.com/watch?v=sanjeevani-vans",
)

SYN05 = build(
    "SYN-05", "Good",
    {"name": "Lingap Baybayin Foundation", "type": "NPO", "legal_form": "Non-stock, non-profit foundation", "country": "Philippines", "hq_city": "Puerto Princesa",
     "founded_year": 2013, "years_operating": 14, "registration_number": "PH-SEC-CN201312874", "employees": 48,
     "website": "https://lingap-baybayin.example", "previous_winner": False, "stated_annual_revenue_usd": 820000,
     "principals": ["Maria Clara Reyes", "Jose Dela Cruz"],
     "contact": {"name": "Maria Clara Reyes", "title": "Executive Director", "email": "mc.reyes@lingap-baybayin.example"}},
    "Climate Action",
    {"name": "Community blue-carbon guardians", "tagline": "Fishing communities restore mangroves and coral reefs and earn from monitoring them",
     "stage": "In market", "trl": 8, "markets": ["Philippines (Palawan, Eastern Samar)"], "customers_or_users": "Coastal fishing villages and municipal governments"},
    {"beneficiaries_total": 96000, "beneficiaries_description": "People in coastal villages benefiting from restored fisheries and storm protection"},
    [
        """Mangroves and reefs protect coasts from typhoons and feed fish stocks, but 40% of Palawan's mangroves were lost to fish ponds and cutting. We pay fishing families as 'guardians' to replant and monitor mangroves and reef nurseries. The innovation is a phone app that lets guardians record survival of every seedling with geotagged photos, creating data that buyers of verified blue-carbon credits and municipal governments pay for.""",
        """Many groups plant mangroves, but survival is often below 20% because planting is done once by volunteers. Our guardians are paid to keep seedlings alive for five years, and survival is above 70%. The monitoring data gives buyers confidence.""",
        """Since 2016 we have restored 1,140 hectares of mangroves and 9 hectares of reef. Seedling survival after three years is 74% (A1). We earn from municipal contracts and the first sale of blue-carbon credits in 2025, but most of our income is still grants.""",
        """22 villages and 4 municipal governments work with us; 610 guardians are paid. One provincial government adopted our guardian model in its coastal plan.""",
        """Fish catches in restored areas have risen about 30% according to guardians' logbooks. In Typhoon Odette-scale storms, villages behind restored mangroves reported less damage. 96,000 people live in the villages we work in.""",
        """We estimate our mangroves store 410,000 tonnes of CO2e; 18,500 tonnes have been verified and sold as credits (A2). Guardians earned USD 1.1 million in total since 2016.""",
        """Our board has seven members including two community representatives. Accounts are audited every year (A3). Grants make up 71% of income, which we know is a risk.""",
        """USD 300,000 to extend the guardian programme to 10 villages in Eastern Samar, USD 150,000 for reef nurseries, USD 90,000 for a carbon-registry application for 600 more hectares and USD 60,000 for an independent fisheries study.""",
        """Sheikh Zayed planted millions of mangroves along the UAE coast. Our guardians do the same and earn a living, showing that protecting nature and lifting people out of poverty go together.""",
        """Three other foundations in Indonesia and Vietnam have visited and one now uses our app. Students from the state university do field placements with our guardians.""",
        """Fishers who used to cut mangroves for charcoal now protect them, and villages have created no-take zones voluntarily.""",
    ],
    [
        m("IM1", "People in partner coastal villages", 54000, "people", "2025", "A1", "beneficiaries"),
        m("IM2", "People in villages covered by provincial plan", 22000, "people", "2025", "", "beneficiaries"),
        m("IM3", "Mangroves restored", 1140, "hectares", "2016-2025", "A1", "environmental"),
        m("IM4", "Seedling survival after three years", 74, "%", "2025", "A1"),
        m("IM5", "Verified blue-carbon credits sold", 18500, "tonnes CO2e", "2025", "A2", "environmental"),
        m("IM6", "Increase in fish catch", 30, "%", "2025", ""),
    ],
    [f(2023, 690000, 21000, 940000), f(2024, 760000, -15000, 980000), f(2025, 830000, 34000, 1050000)],
    [{"item": "Guardian programme in 10 Eastern Samar villages", "amount_usd": 300000},
     {"item": "Reef nurseries", "amount_usd": 150000},
     {"item": "Carbon registry application for 600 hectares", "amount_usd": 90000},
     {"item": "Independent fisheries study", "amount_usd": 60000}],
    [
        att("A1", "Lingap_Restoration_Monitoring_2025.pdf", "Restoration monitoring report 2025 (reviewed by a state university)", """
Monitoring report reviewed by a marine science institute of a state university. Restored mangrove area 1,140 ha (satellite imagery and field plots). Three-year seedling survival 74% across 220 plots. 22 villages; resident population 54,000 (municipal census data). Reef nurseries: 9 ha, 41% coral cover in 2025 versus 12% baseline.
"""),
        att("A2", "Blue_Carbon_Credit_Issuance_2025.pdf", "Blue carbon credit issuance statement", """
Issuance statement from a carbon registry: 18,500 verified credits (tonnes CO2e) issued for the Lingap mangrove project, vintage 2016-2023, sold to two corporate buyers in 2025. Note: total stock figures (410,000 t) are project estimates, not verified.
"""),
        att("A3", "Lingap_Audited_Accounts_2023-2025.pdf", "Audited financial statements summary", """
Audited by an accredited auditor. Income (USD): 2023 690,000; 2024 760,000; 2025 830,000. Surplus/(deficit): 21,000; (15,000); 34,000. Grants 71% of 2025 income, municipal contracts 17%, carbon sales 12%.
"""),
    ],
    "https://vimeo.com/lingap-guardians",
)

SYN06 = build(
    "SYN-06", "Good",
    {"name": "Carvão Vivo Agritech Ltda", "type": "SME", "legal_form": "Limited company", "country": "Brazil", "hq_city": "Petrolina",
     "founded_year": 2019, "years_operating": 8, "registration_number": "BR-CNPJ-34.118.552/0001-07", "employees": 58,
     "website": "https://carvaovivo.example", "previous_winner": False, "stated_annual_revenue_usd": 1350000,
     "principals": ["Luana Ferreira", "Paulo Nascimento"],
     "contact": {"name": "Luana Ferreira", "title": "CEO", "email": "luana@carvaovivo.example"}},
    "Food",
    {"name": "Mobile biochar kilns for semi-arid farms", "tagline": "Turning crop residue into biochar that holds water in degraded soils",
     "stage": "In market", "trl": 7, "markets": ["Brazil (Pernambuco, Bahia)"], "customers_or_users": "Smallholder and medium fruit farms in the São Francisco valley"},
    {"beneficiaries_total": 7400, "beneficiaries_description": "Farmers who have applied our biochar"},
    [
        """In the semi-arid northeast of Brazil, farmers burn grape and mango prunings in the open and their sandy soils hold little water. Our trailer-mounted kilns convert prunings into biochar on the farm, with low smoke, and we blend it with local compost. Biochar raises soil water retention, so farmers irrigate less. What is new is that the kiln comes to the farm, so residue does not have to be transported, and that we sell carbon removal certificates to share income with farmers.""",
        """Imported soil conditioners are expensive and fixed biochar plants need residue to be transported. Our mobile kilns cost less per tonne and the farmer gets both the biochar and a share of carbon income.""",
        """We have 22 kilns operating since 2022 and produced 6,300 tonnes of biochar in 2025. Field trials with a federal agricultural research unit showed 18% less irrigation water and 12% higher mango yields on treated plots (A1). Revenue reached USD 1.3 million in 2025, but we are still loss-making as we invest in kilns (A2).""",
        """7,400 farmers have bought or received biochar. Two large fruit exporters require their supplier farms to use it. We have a waiting list in Bahia.""",
        """Farmers using biochar irrigate less and get higher yields. Open burning of prunings, which causes respiratory illness, has fallen in our municipalities. Most farmers are smallholders with under 10 hectares.""",
        """We estimate 15,000 tonnes of CO2e removed in 2025, of which 4,200 tonnes have been certified (A3). Farmers save on average 18% of irrigation water.""",
        """We are a young company with a board of four, including one investor director. Our 2025 accounts are audited; 2023 and 2024 are reviewed but not audited (A2). We raised a seed round in 2024 that covers 20 months of costs.""",
        """USD 320,000 for 10 new kilns, USD 150,000 for a farmer training programme, USD 80,000 for certification of carbon removal for all kilns and USD 50,000 for soil monitoring.""",
        """Sheikh Zayed turned desert into farmland. We share that vision for Brazil's semi-arid region, where better soil means farming families can stay on their land.""",
        """Our kiln design was shared with a Portuguese agricultural cooperative, and the state extension service has started teaching biochar use.""",
        """Farmers who used to burn prunings now collect them for the kilns, and neighbours ask to join after seeing the results.""",
    ],
    [
        m("IM1", "Farmers applying biochar", 7400, "people", "2022-2025", "", "beneficiaries"),
        m("IM2", "Biochar produced", 6300, "tonnes", "2025", "A2"),
        m("IM3", "Irrigation water saved on treated plots", 18, "%", "2024 trial", "A1", "environmental"),
        m("IM4", "Certified carbon removal", 4200, "tonnes CO2e", "2025", "A3", "environmental"),
    ],
    [f(2023, 410000, -390000, 1200000, audited=False), f(2024, 820000, -260000, 2600000, audited=False), f(2025, 1300000, -110000, 3100000)],
    [{"item": "10 new mobile kilns", "amount_usd": 320000},
     {"item": "Farmer training programme", "amount_usd": 150000},
     {"item": "Carbon removal certification", "amount_usd": 80000},
     {"item": "Soil monitoring", "amount_usd": 50000}],
    [
        att("A1", "Federal_Research_Field_Trial_2024.pdf", "Field trial report with a federal agricultural research unit (2024)", """
Two-season trial on 24 mango and grape plots (12 treated, 12 control) in Petrolina. Irrigation volume to maintain target soil moisture: 18% lower on biochar plots. Mango yield: 12% higher on treated plots (not significant for grapes). Trial limited to two seasons; long-term effects not yet measured.
"""),
        att("A2", "CarvaoVivo_Financials_2023-2025.pdf", "Financial statements 2023-2025", """
2023 (reviewed): revenue USD 410,000; net loss 390,000. 2024 (reviewed): revenue 820,000; net loss 260,000. 2025 (audited): revenue 1,300,000; net loss 110,000; total assets 3,100,000. Biochar output 2025: 6,300 tonnes from 22 kilns.
"""),
        att("A3", "Carbon_Removal_Certificate_2025.pdf", "Carbon removal certificate 2025", """
Certificate from a carbon removal registry: 4,200 tonnes CO2e of biochar carbon removal certified for 2025 production at 8 of 22 kilns. The remaining kilns have not yet been through certification.
"""),
    ],
    "https://www.youtube.com/watch?v=carvao-vivo",
)

SYN07 = build(
    "SYN-07", "Good",
    {"name": "Mama Kwanza Telehealth Ltd", "type": "SME", "legal_form": "Company limited by shares", "country": "Uganda", "hq_city": "Mbarara",
     "founded_year": 2017, "years_operating": 10, "registration_number": "UG-URSB-80020001744210", "employees": 97,
     "website": "https://mamakwanza.example", "previous_winner": False, "stated_annual_revenue_usd": 960000,
     "principals": ["Grace Atuhaire", "Dr Peter Ssali"],
     "contact": {"name": "Grace Atuhaire", "title": "Co-founder and CEO", "email": "grace@mamakwanza.example"}},
    "Health",
    {"name": "Mama Kwanza maternal telehealth", "tagline": "Midwives on call by phone and community health workers with smart kits for every pregnancy",
     "stage": "In market", "trl": 9, "markets": ["Uganda", "Rwanda"], "customers_or_users": "Pregnant women and new mothers in rural districts; district health offices"},
    {"beneficiaries_total": 168000, "beneficiaries_description": "Women supported through pregnancy and the first six weeks after birth"},
    [
        """Most maternal deaths in rural Uganda follow delays in recognising danger signs and reaching care. Our community health workers carry a low-cost kit (blood pressure cuff, urine strips, pulse oximeter) linked to a phone app that triages each reading and connects to a midwife call centre around the clock. Women can also call a toll-free line. The new part is that the triage rules trigger transport vouchers automatically for high-risk women.""",
        """Many apps exist, but few connect a community health worker's readings to a live midwife and transport in one step. Ours works on basic phones by voice and SMS as well as smartphones.""",
        """We have run since 2018 in 14 districts. A study with a regional referral hospital found that high-risk women were referred on average 9 hours earlier (A1). We are paid by district health offices and by a health insurer per enrolled woman; revenue was USD 0.96 million in 2025 (A2).""",
        """168,000 women have enrolled since 2018. 1,450 community health workers use our kit. In 2024 we started in two districts of Rwanda.""",
        """In our districts, facility deliveries rose from 61% to 82% among enrolled women. The referral study found earlier referral for pre-eclampsia. District records suggest maternal deaths fell by about a third in our districts, but this has not been independently evaluated.""",
        """Each referral by voucher saves families an average of USD 22 in transport. Health workers earn an extra USD 35 a month in performance payments.""",
        """We have a board of six with two independent members and audited accounts for the last three years (A2). Our main risk is reliance on donor-funded district budgets.""",
        """USD 250,000 to expand to six more districts, USD 200,000 to fund transport vouchers, USD 150,000 for an independent evaluation of maternal outcomes.""",
        """Sheikh Zayed placed the health of mothers and children at the heart of national development. We believe no woman should die giving life.""",
        """Two district health offices in Rwanda copied our triage rules, and the Ministry of Health invited us to its digital health working group.""",
        """Families now plan for facility births and save for transport. Men attend antenatal visits more often in villages where our health workers run couples' sessions.""",
    ],
    [
        m("IM1", "Women enrolled since 2018", 168000, "people", "2018-2025", "A2", "beneficiaries"),
        m("IM2", "Facility deliveries among enrolled women", 82, "% (from 61%)", "2025", ""),
        m("IM3", "Earlier referral of high-risk women", 9, "hours", "2024", "A1"),
        m("IM4", "Community health workers using the kit", 1450, "people", "2025", "A2"),
    ],
    [f(2023, 640000, 18000, 520000), f(2024, 790000, 31000, 610000), f(2025, 960000, 44000, 720000)],
    [{"item": "Expansion to six districts", "amount_usd": 250000},
     {"item": "Transport vouchers", "amount_usd": 200000},
     {"item": "Independent maternal outcomes evaluation", "amount_usd": 150000}],
    [
        att("A1", "Referral_Hospital_Study_2024.pdf", "Regional referral hospital study on referral timing (2024)", """
Retrospective review of 640 high-risk pregnancies at a regional referral hospital, 2022-2024. Women referred through Mama Kwanza arrived a median of 9 hours earlier after first danger sign than other referrals. Study not designed to measure mortality.
"""),
        att("A2", "MamaKwanza_Annual_Report_and_Accounts_2025.pdf", "Annual report and audited accounts 2025", """
Audited accounts (unqualified): revenue USD 640,000 (2023), 790,000 (2024), 960,000 (2025); net income 18,000; 31,000; 44,000. Enrolment register: 168,000 women since 2018. Health workers trained and active: 1,450. Revenue by source 2025: district health offices 62%, health insurer 24%, grants 14%.
"""),
    ],
    "https://www.youtube.com/watch?v=mamakwanza",
)

SAMPLES = [SYN04, SYN05, SYN06, SYN07]
