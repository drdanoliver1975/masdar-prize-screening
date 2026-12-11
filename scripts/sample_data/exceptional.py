"""Three exceptional applications: operating at scale, consistent figures, independent evidence for key claims."""
from .common import att, build, f, m

SYN01 = build(
    "SYN-01", "Exceptional",
    {"name": "Tumaini WaterWorks Ltd", "type": "SME", "legal_form": "Private limited company", "country": "Kenya", "hq_city": "Kisumu",
     "founded_year": 2016, "years_operating": 11, "registration_number": "KE-PVT-2016-48213", "employees": 142,
     "website": "https://tumaini-waterworks.example", "previous_winner": False, "stated_annual_revenue_usd": 3150000,
     "principals": ["Achieng Otieno", "Samuel Mwangi"],
     "contact": {"name": "Achieng Otieno", "title": "Chief Executive", "email": "achieng.otieno@tumaini-waterworks.example"}},
    "Water",
    {"name": "Tumaini solar water kiosks", "tagline": "Solar-powered, pay-per-litre safe water kiosks run by local women entrepreneurs",
     "stage": "In market", "trl": 9, "markets": ["Kenya", "Uganda", "Tanzania"], "customers_or_users": "Households in peri-urban and rural settlements; county water utilities"},
    {"beneficiaries_total": 1180000, "beneficiaries_description": "People with daily access to safe water from 412 kiosks (independently audited, Dec 2025)"},
    [
        """Around 14 million people in the Lake Victoria basin drink untreated water, and waterborne disease is the second cause of child admissions in our counties. Tumaini kiosks are containerised, solar-powered purification stations (ultrafiltration plus UV) that sell certified safe water at USD 0.004 per litre, a quarter of the price of vendor-delivered water. What is new is the combination of three things: a remote water-quality sensor array that shuts a kiosk off automatically if turbidity or chlorine readings fail; a mobile-money metering system that lets families buy water in 5-litre increments; and a franchise model in which 87% of kiosks are owned and run by women from the community. Our sensor and shut-off design is patented in Kenya (KE Patent 2021/1187, see A4).""",
        """Alternatives are borehole hand pumps, which fail within three years in 40% of cases in our region, and diesel-powered treatment plants that cost four times more to run. Our kiosks run on solar power with battery storage for 36 hours, have 99.1% uptime across 2025 (A2), and every litre is tested in real time, which no competitor in East Africa offers at this price. Because county utilities can monitor quality remotely, three counties have signed service contracts that pay us for performance (A3).""",
        """Technical viability: 412 kiosks are operating, the oldest since 2017. The University of Nairobi's water engineering department tested 2,400 samples from 60 kiosks over 12 months and found 99.6% met WHO drinking-water guidelines (A1). Commercial viability: revenue grew from USD 1.72 million in 2023 to USD 3.05 million in 2025, and we have been profitable for three years, with audited accounts (A5). Each kiosk pays back its capital cost in 26 months.""",
        """Adoption has grown each year: 96 kiosks in 2020, 238 in 2023 and 412 in 2025. Kiosks sell 2.9 million litres a day. Three county governments (Kisumu, Siaya, Homa Bay) contract us under performance agreements, and in 2025 we entered Uganda and Tanzania with 31 kiosks under a licensing partnership with a local utility. Repeat purchase is 92% of households month on month (A2).""",
        """1,180,000 people now have daily access to safe water from our kiosks, verified by an independent audit of kiosk transaction and household registration data in December 2025 (A2). The University of Nairobi evaluation (A1) compared 1,200 households using kiosks with 1,200 matched households that did not: diarrhoeal illness among children under five fell by 41% over 12 months. Households save on average 2.1 hours a day previously spent collecting water, mostly time of women and girls.""",
        """Environmental: replacing boiling with kiosk water avoided an estimated 61,400 tonnes of CO2e in 2025, calculated under a published small-scale methodology and verified by an accredited third party (A3). Solar power avoids diesel use entirely. Economic: 358 women run kiosks as franchisees, earning a median USD 214 a month, above the county median income. Households spend 30% less on water than before.""",
        """We have an independent board of seven, four of them women, with audit and risk committees. Our accounts have been audited by an international firm since 2018 (A5). We hold six months of operating cash, our revenue comes from 412 sites and three government contracts, and no customer is more than 18% of revenue. Kiosks are designed to run without grid power, and spare parts are stocked in four regional depots. We publish an annual water-quality and safeguarding report.""",
        """We will build 60 new kiosks in Siaya and Homa Bay counties for schools and health centres (USD 330,000), expand the women's franchise training academy to 150 new operators (USD 120,000), upgrade sensors at 200 existing kiosks to measure arsenic and fluoride (USD 90,000) and fund an independent three-year impact study (USD 60,000). Each line has a milestone and a cost per unit in our plan (A3).""",
        """Sheikh Zayed believed that water is the foundation of life and of development. Our work puts safe water and income into the hands of the women who carry the burden of water collection. We run on the sun, waste nothing (rejected water irrigates kiosk gardens), and every kiosk is owned by someone from the community it serves. Human development is built into the model: girls who no longer fetch water stay in school longer.""",
        """Our open kiosk design has been adopted by two other organisations, in Malawi and Rwanda, under a free licence. We have trained 38 county water officers in remote quality monitoring. In 2025 the Kenyan Ministry of Water used our kiosk standard as a reference in its national guidelines for decentralised water treatment (A3).""",
        """Families who used to drink lake water now buy safe water every day: 92% buy again each month. Our franchisees run hygiene sessions at schools; 41,000 pupils took part in 2025, and handwashing at participating schools rose from 34% to 71% (A1). Communities now ask their county officials for safe-water kiosks by name.""",
    ],
    [
        {"id": "IM1", "metric": "People with daily safe-water access", "value": 1180000, "unit": "people", "period": "Dec 2025", "evidence": "A2", "kind": "beneficiaries"},
        {"id": "IM2", "metric": "Samples meeting WHO guidelines", "value": 99.6, "unit": "%", "period": "2024-2025", "evidence": "A1", "kind": "outcome"},
        {"id": "IM3", "metric": "Reduction in child diarrhoeal illness", "value": 41, "unit": "%", "period": "12 months", "evidence": "A1", "kind": "outcome"},
        {"id": "IM4", "metric": "CO2e avoided", "value": 61400, "unit": "tonnes", "period": "2025", "evidence": "A3", "kind": "environmental"},
        {"id": "IM5", "metric": "Women franchisees", "value": 358, "unit": "people", "period": "2025", "evidence": "A2", "kind": "outcome"},
    ],
    [f(2023, 1720000, 96000, 2410000), f(2024, 2380000, 188000, 3120000), f(2025, 3050000, 301000, 3940000)],
    [{"item": "60 new kiosks for schools and health centres", "amount_usd": 330000},
     {"item": "Franchise training academy, 150 new operators", "amount_usd": 120000},
     {"item": "Arsenic and fluoride sensors for 200 kiosks", "amount_usd": 90000},
     {"item": "Independent three-year impact study", "amount_usd": 60000}],
    [
        att("A1", "UoN_Evaluation_Tumaini_2025.pdf", "University of Nairobi independent evaluation of Tumaini kiosks (2025)", """
Department of Civil and Construction Engineering, University of Nairobi. Independent evaluation, final report, October 2025.
Scope: 60 randomly selected Tumaini kiosks in Kisumu, Siaya and Homa Bay; 2,400 water samples taken monthly from September 2024 to August 2025; household study of 1,200 kiosk-using households and 1,200 matched comparison households.
Water quality: 2,391 of 2,400 samples (99.6%) met WHO guideline values for E. coli, turbidity and residual chlorine. The nine failures were all detected by the kiosk sensors, which shut dispensing off automatically within four minutes in every case.
Health: the 12-month prevalence of diarrhoeal illness among children under five was 41% lower in kiosk households than in comparison households (95% confidence interval 33% to 48%).
Time use: kiosk households spent on average 2.1 fewer hours a day collecting water.
Schools: in 22 schools with franchisee-led hygiene sessions, observed handwashing after toilet use rose from 34% to 71%.
Limitations: the household study is quasi-experimental (matched comparison, not randomised). Evaluators had full access to kiosk data. The evaluation was funded by a grant from a development agency, not by Tumaini.
"""),
        att("A2", "Tumaini_Operations_Audit_Dec2025.pdf", "Independent operations and beneficiary audit, December 2025", """
Limited assurance report by an independent assurance provider on Tumaini WaterWorks operating data, year to 31 December 2025.
Kiosks in operation at 31 December 2025: 412 (381 Kenya, 31 Uganda and Tanzania). Uptime across all kiosks: 99.1%.
Registered households: 236,000. Average household size (Kenya census 2019 by county): 5.0. People served: 1,180,000.
Daily volume sold (average, Q4 2025): 2.9 million litres. Month-on-month repeat purchase: 92% of registered households.
Franchisees: 358 women and 54 men operate kiosks; median franchisee monthly income USD 214.
Method: reconciliation of mobile-money transaction records to kiosk meters for a sample of 40 kiosks; site visits to 12 kiosks; review of household registration process. No material misstatement found.
"""),
        att("A3", "Tumaini_Carbon_and_Government_Letters.pdf", "Carbon verification statement and county government letters", """
Part 1. Verification statement (accredited validation and verification body), March 2026: emission reductions for the Tumaini safe-water programme, monitoring period 1 January to 31 December 2025, verified at 61,400 tonnes CO2e under a published methodology for safe drinking water supply (displacement of water boiling). Conservative baseline fuel mix applied.
Part 2. Letter from the County Government of Kisumu, Department of Water (June 2025): confirms the performance-based service contract with Tumaini covering 74 kiosks and states that remote quality monitoring data are shared daily with the county.
Part 3. Letter from the Ministry of Water, Sanitation and Irrigation (August 2025): notes that the Tumaini kiosk standard was used as a reference case in drafting national guidelines for decentralised water treatment.
Part 4. Prize money plan with milestones: 60 kiosks at USD 5,500 each; academy at USD 800 per trainee; sensor upgrade at USD 450 per kiosk; impact study tendered to an independent institution.
"""),
        att("A4", "KE_Patent_2021_1187_Summary.pdf", "Kenya patent 2021/1187: automatic quality shut-off for water dispensing", """
Kenya Industrial Property Institute. Patent number KE 2021/1187, granted 14 September 2022. Title: Water dispensing system with real-time multi-parameter quality monitoring and automatic shut-off. Owner: Tumaini WaterWorks Ltd.
Abstract: a dispensing unit measures turbidity, free chlorine and UV transmittance before each dispense and locks the valve when any reading is outside thresholds, reporting the event over a mobile network.
"""),
        att("A5", "Tumaini_Audited_Financial_Statements_2023-2025.pdf", "Audited financial statements summary 2023-2025", """
Summary of audited financial statements, Tumaini WaterWorks Ltd (USD, converted at year-end rates). Auditor: international audit firm; unqualified opinions in all three years.
2023: revenue 1,720,000; net income 96,000; total assets 2,410,000; cash 610,000.
2024: revenue 2,380,000; net income 188,000; total assets 3,120,000; cash 840,000.
2025: revenue 3,050,000; net income 301,000; total assets 3,940,000; cash 1,180,000.
Revenue mix 2025: water sales 71%, county performance contracts 23%, licensing 6%. Largest single customer: Kisumu County, 17.6% of revenue.
"""),
    ],
    "https://www.youtube.com/watch?v=tumaini-demo-01",
)

SYN02 = build(
    "SYN-02", "Exceptional",
    {"name": "Teranga Cold Chain Association", "type": "NPO", "legal_form": "Registered association", "country": "Senegal", "hq_city": "Thiès",
     "founded_year": 2015, "years_operating": 12, "registration_number": "SN-ASSOC-2015-00731", "employees": 64,
     "website": "https://teranga-coldchain.example", "previous_winner": False, "stated_annual_revenue_usd": 1480000,
     "principals": ["Aminata Diallo", "Ibrahima Sarr"],
     "contact": {"name": "Aminata Diallo", "title": "Executive Director", "email": "a.diallo@teranga-coldchain.example"}},
    "Food",
    {"name": "Farmer-owned solar cold rooms", "tagline": "Cooperative-owned solar cold storage that cuts post-harvest loss for smallholders",
     "stage": "In market", "trl": 9, "markets": ["Senegal", "The Gambia", "Mali"], "customers_or_users": "Smallholder vegetable and fruit farmers organised in 210 cooperatives"},
    {"beneficiaries_total": 51500, "beneficiaries_description": "Smallholder farmers who store produce in Teranga cold rooms (2025)"},
    [
        """Smallholder farmers in the Niayes and Casamance regions lose 30 to 45% of their tomatoes, onions and mangoes after harvest because they have no cold storage and must sell at harvest-time prices. Teranga installs 20-tonne solar-powered cold rooms that are owned by farmer cooperatives. The innovation is in the model as much as the technology: a pay-as-you-store crate system using mobile money, a thermal battery made from locally sourced phase-change material that keeps produce cool for 30 hours without sun, and a market-price service that tells members when to sell. Ownership transfers to the cooperative after five years of storage fees.""",
        """Diesel cold stores cost three times more to run and are owned by traders, not farmers. Evaporative coolers are cheap but only reduce temperature by 6 to 8 degrees. Our cold rooms hold 4 to 8 degrees Celsius with no fuel, and the cooperative keeps the margin. No other provider in the Sahel combines farmer ownership, solar thermal storage and price information.""",
        """We have operated cold rooms since 2017. 186 units are running, with an average 97.8% uptime in 2025 (A2). The Institut Sénégalais de Recherches Agricoles measured post-harvest losses at 24 sites over two seasons (A1). Storage fees cover operating costs at 91% of sites; our association's income comes from fees, equipment leasing and grants, and our accounts are audited every year (A4).""",
        """210 cooperatives have joined since 2017, and 64 more are on the waiting list. 51,500 farmers stored produce in 2025, against 18,200 in 2021. Utilisation averages 78% across the year. In 2024 the Gambian Department of Agriculture invited us to replicate the model, and 21 units now operate there under a local partner.""",
        """For the 51,500 farmers who used the cold rooms in 2025, post-harvest losses on stored crops fell from 38% to 9% (A1). Because they can wait for better prices, members earned on average 31% more per tonne sold than non-members in the same markets. 58% of members are women, who mostly grow and trade vegetables. School attendance of members' children improved in a household survey (A3).""",
        """Food: an estimated 23,700 tonnes of produce were saved from spoilage in 2025 (A1). Environment: the cold rooms run on solar power with no diesel or HFC refrigerants (we use propane-based units), avoiding about 9,800 tonnes of CO2e a year compared with diesel cold stores (A3). Economic: additional farmer income of USD 6.4 million in 2025 from reduced loss and better prices.""",
        """Teranga is a registered association with a board of nine, including three elected farmer representatives. Our accounts are audited annually by a regional audit firm (A4). We keep reserves equal to five months of costs. Funding is diversified: storage fees and leasing 58%, foundation grants 34%, government contracts 8%. Each cooperative elects a cold-room committee and publishes its fee income at a general meeting.""",
        """USD 400,000 will fund 20 new cold rooms in Casamance; USD 100,000 will train 60 cooperative cold-room committees in finance and maintenance; USD 60,000 will extend the price-information service to Mali; USD 40,000 will fund an independent evaluation of the Gambian sites.""",
        """Sheikh Zayed devoted his life to greening the desert and feeding his people. Teranga carries the same conviction: that land and the people who farm it deserve dignity and a fair return. We use the sun, waste less food and put ownership into farmers' hands, so that the next generation sees a future in farming.""",
        """The cold-room design and cooperative statutes are published openly. Two NGOs in Burkina Faso and Mauritania have built 14 units from our designs. The Senegalese Ministry of Agriculture invited us to present the model at its 2025 national food security forum.""",
        """Farmers now harvest at the right time instead of rushing to sell, and cooperatives manage shared assets with published accounts. Women's groups that once sold at a loss now negotiate with wholesalers as a bloc. Young people are returning to vegetable farming in villages with cold rooms (A3).""",
    ],
    [
        m("IM1", "Farmers storing produce", 51500, "people", "2025", "A2", "beneficiaries"),
        m("IM2", "Post-harvest loss on stored crops", 9, "% (from 38%)", "2024-2025 seasons", "A1"),
        m("IM3", "Produce saved from spoilage", 23700, "tonnes", "2025", "A1", "environmental"),
        m("IM4", "Additional income per tonne for members", 31, "%", "2025", "A3"),
        m("IM5", "CO2e avoided versus diesel cold storage", 9800, "tonnes a year", "2025", "A3", "environmental"),
    ],
    [f(2023, 1120000, 64000, 2210000), f(2024, 1310000, 88000, 2540000), f(2025, 1490000, 102000, 2890000)],
    [{"item": "20 solar cold rooms in Casamance", "amount_usd": 400000},
     {"item": "Training for 60 cooperative committees", "amount_usd": 100000},
     {"item": "Price-information service in Mali", "amount_usd": 60000},
     {"item": "Independent evaluation of Gambian sites", "amount_usd": 40000}],
    [
        att("A1", "ISRA_PostHarvest_Study_2025.pdf", "ISRA post-harvest loss study, two seasons (2024-2025)", """
Institut Sénégalais de Recherches Agricoles, Centre pour le Développement de l'Horticulture. Study of post-harvest losses at 24 Teranga cold-room sites and 24 comparison villages, dry seasons 2024 and 2025.
Average physical loss on tomatoes, onions and mangoes: 38% in comparison villages; 9% for produce stored in Teranga cold rooms.
Extrapolation to all 186 operating units, using fee-recorded storage volumes for 2025 (81,700 tonnes stored): 23,700 tonnes saved from spoilage.
Cold-room temperatures logged hourly: 4 to 8 °C for 97% of hours.
Method note: losses measured by weighing at intake and at sale for a random 10% of crates.
"""),
        att("A2", "Teranga_Annual_Operations_2025.pdf", "Annual operations data 2025, reviewed by the auditor", """
Units in operation: 186 (165 Senegal, 21 The Gambia). Uptime 97.8%. Cooperatives: 210. Farmers who stored produce at least once in 2025: 51,500 (from crate registration and mobile-money records; 58% women). Utilisation: 78% average. Agreed-upon procedures performed by the statutory auditor on the farmer register and fee records; no exceptions reported.
"""),
        att("A3", "Teranga_Household_Survey_and_Carbon_Note.pdf", "Household income survey 2025 and carbon note", """
Household survey of 1,400 member and 1,400 non-member households by an independent survey firm, March 2025. Average price per tonne realised by members 31% higher than non-members in the same markets. Children's school attendance 6 percentage points higher among members. Younger farmers (under 30) make up 22% of new members in 2025, against 9% in 2021.
Carbon note: comparison with diesel-powered cold storage of the same capacity; 9,800 tonnes CO2e a year avoided; calculation reviewed by a university energy lab.
"""),
        att("A4", "Teranga_Audited_Accounts_2023-2025.pdf", "Audited accounts summary 2023-2025", """
Teranga Cold Chain Association. Audited by a regional audit firm, unqualified opinions. Income (USD): 2023 1,120,000; 2024 1,310,000; 2025 1,490,000. Surplus: 64,000; 88,000; 102,000. Total assets: 2,210,000; 2,540,000; 2,890,000. Unrestricted reserves at end 2025: 5.2 months of expenditure. Income mix 2025: storage fees and leasing 58%, grants 34%, government 8%.
"""),
    ],
    "https://vimeo.com/teranga-cold-rooms",
)

SYN03 = build(
    "SYN-03", "Exceptional",
    {"name": "Alokito Microgrids Ltd", "type": "SME", "legal_form": "Private limited company", "country": "Bangladesh", "hq_city": "Rajshahi",
     "founded_year": 2014, "years_operating": 13, "registration_number": "BD-RJSC-C-118842", "employees": 211,
     "website": "https://alokito-microgrids.example", "previous_winner": False, "stated_annual_revenue_usd": 6900000,
     "principals": ["Farhana Rahman", "Tanvir Ahmed"],
     "contact": {"name": "Farhana Rahman", "title": "Managing Director", "email": "farhana@alokito-microgrids.example"}},
    "Energy",
    {"name": "Alokito smart solar microgrids", "tagline": "Pay-as-you-go solar microgrids that power homes, irrigation pumps and small businesses",
     "stage": "In market", "trl": 9, "markets": ["Bangladesh", "Nepal"], "customers_or_users": "Off-grid and weak-grid households, farmers and micro-enterprises"},
    {"beneficiaries_total": 640000, "beneficiaries_description": "People in households connected to Alokito microgrids (Dec 2025)"},
    [
        """Millions of people in river-island (char) and hill communities in Bangladesh have no reliable grid power, and farmers pay for diesel irrigation pumps at volatile prices. Alokito builds 30 to 250 kW solar microgrids with batteries, smart meters and a demand-management platform that schedules irrigation pumps to absorb midday solar surplus. Customers pay per kWh by mobile money. The new part is our dispatch software, which raises solar utilisation from a typical 55% to 86% by shifting productive loads, cutting the cost of each kWh by a third.""",
        """Solar home systems power lights and phones but not pumps or mills. Diesel mini-grids cost USD 0.45 per kWh. Our tariff is USD 0.21 per kWh, with 24-hour supply, and we serve productive uses that create income. Our dispatch software is our own and has been licensed to two utilities.""",
        """We operate 168 microgrids, the first since 2015, with 99.3% availability in 2025 (A2). The national infrastructure finance company that refinances off-grid projects has audited our technical performance (A2). Revenue grew from USD 4.1 million in 2023 to USD 6.6 million in 2025, with positive net income each year, audited by an international firm (A4).""",
        """128,000 household and business connections are active. Connections grew 38% a year since 2021. 4,900 irrigation pumps run on our grids. In 2025 a state electricity company in Nepal licensed our dispatch platform for 12 hill microgrids.""",
        """640,000 people live in connected households (Dec 2025). An independent survey found children study 1.8 hours more per evening, and 63% of micro-enterprises reported higher income (A3). Farmers using solar irrigation cut pumping costs by 52% and added a third rice crop on 11,000 hectares (A3).""",
        """Our grids displaced diesel and kerosene and avoided 74,200 tonnes CO2e in 2025, verified under an international carbon standard (A1). Battery packs are returned to the manufacturer for recycling under contract. Economic: USD 9.8 million in annual savings for customers compared with diesel and kerosene, and 2,300 new micro-enterprises.""",
        """We have a board of eight with two independent directors and an audit committee. Accounts are audited by an international firm (A4). Our grids are built on raised platforms to survive monsoon flooding, and none were lost in the 2024 floods. Revenue comes from 128,000 customers and grid-hardware sales to two utilities.""",
        """USD 350,000 for six new microgrids on river islands in Kurigram; USD 150,000 for an open-source release of our dispatch software with documentation; USD 100,000 for a women's electrician apprenticeship for 120 trainees.""",
        """Sheikh Zayed showed that clean energy and human development go together. Alokito brings clean power to communities that the grid passed by, and with it light to study, power to farm and work to earn. We hire and train local technicians, so the knowledge stays in the community.""",
        """Our dispatch platform has been licensed in Nepal, and the national rural electrification board cites our flood-resilient design in its 2025 mini-grid guidelines (A2). We host visits from utilities and developers each quarter.""",
        """Farmers who once waited for diesel now schedule irrigation by text message when the sun is strongest. Women run 41% of the new micro-enterprises on our grids. Communities form grid user committees that resolve disputes and set evening-use priorities for schools and clinics.""",
    ],
    [
        m("IM1", "People in connected households", 640000, "people", "Dec 2025", "A2", "beneficiaries"),
        m("IM2", "CO2e avoided", 74200, "tonnes", "2025", "A1", "environmental"),
        m("IM3", "Reduction in pumping cost for farmers", 52, "%", "2025", "A3"),
        m("IM4", "Solar utilisation with dispatch software", 86, "%", "2025", "A2"),
        m("IM5", "New micro-enterprises", 2300, "businesses", "2021-2025", "A3"),
    ],
    [f(2023, 4100000, 210000, 11800000), f(2024, 5300000, 340000, 14200000), f(2025, 6600000, 520000, 16900000)],
    [{"item": "Six river-island microgrids", "amount_usd": 350000},
     {"item": "Open-source release of dispatch software", "amount_usd": 150000},
     {"item": "Women's electrician apprenticeship (120)", "amount_usd": 100000}],
    [
        att("A1", "Alokito_Carbon_Verification_2025.pdf", "Carbon verification report 2025", """
Verification by an accredited body under an international carbon standard. Project: Alokito solar microgrids, Bangladesh. Monitoring period 2025. Verified emission reductions: 74,200 tonnes CO2e. Baseline: diesel generation and kerosene lighting. Site visits to 14 microgrids; meter data reconciled to billing.
"""),
        att("A2", "Alokito_Technical_Audit_2025.pdf", "Technical performance audit by the refinancing institution", """
Technical audit commissioned by the national infrastructure finance company. 168 microgrids in operation; availability 99.3%; solar utilisation 86% (dispatch-managed) versus 57% at four comparison grids without it. Active connections 128,000; average household size 5.0; people in connected households 640,000. No grid lost to the 2024 floods; all generation equipment on platforms above the 1-in-50-year flood level. The rural electrification board's 2025 mini-grid guidelines cite the Alokito platform design.
"""),
        att("A3", "Alokito_Socioeconomic_Survey_2025.pdf", "Independent socio-economic survey 2025", """
Survey of 2,000 connected and 1,000 unconnected households by a university economics department. Children in connected households study 1.8 hours more each evening. 63% of micro-enterprises report higher income since connection. Farmers using grid-powered irrigation pay 52% less per hectare than with diesel; 11,000 hectares added a third rice crop. 2,300 micro-enterprises started since 2021, 41% owned by women.
"""),
        att("A4", "Alokito_Audited_Financials_2023-2025.pdf", "Audited financial statements summary 2023-2025", """
Unqualified opinions by an international audit firm. Revenue (USD): 2023 4,100,000; 2024 5,300,000; 2025 6,600,000. Net income: 210,000; 340,000; 520,000. Total assets: 11,800,000; 14,200,000; 16,900,000. Long-term concessional debt from the refinancing institution: 6,200,000 at end 2025, covenants met.
"""),
    ],
    "https://www.youtube.com/watch?v=alokito-grids",
)

SAMPLES = [SYN01, SYN02, SYN03]
