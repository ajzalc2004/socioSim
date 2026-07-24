# SocioSim Policy Library: A curated catalog of 100+ public policy scenarios.

POLICY_LIBRARY = {
    "Economy & Taxation": [
        {
            "name": "Increase Income Tax by 5%",
            "description": "Increase individual income tax rates by 5% on high and middle-income brackets to fund public infrastructure.",
            "severity": "Moderate",
            "stakeholders": ["Salaried Employees", "Employers", "IT Professionals", "Government"],
            "trade_offs": "Increases state revenue but reduces net disposable income and consumer spending.",
            "suggested_metrics": ["Economic Optimism", "Unrest Index"]
        },
        {
            "name": "Reduce GST on Essential Goods",
            "description": "Lower standard Goods & Services Tax (GST) to 0% on essential food items, dairy, and basic grains.",
            "severity": "Moderate",
            "stakeholders": ["Consumers", "Kirana Store Owners", "Low-income Families", "Retailers"],
            "trade_offs": "Reduces cost of living for poor, but decreases government tax collections.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Increase GST on Luxury Goods",
            "description": "Hike the Goods & Services Tax (GST) rate by 10% on luxury cars, high-end electronics, and premium hotels.",
            "severity": "Moderate",
            "stakeholders": ["High Earners", "Automobile Manufacturers", "Premium Retailers"],
            "trade_offs": "Generates progressive tax revenue, but may slow down growth in luxury retail sectors.",
            "suggested_metrics": ["Economic Optimism", "Public Satisfaction"]
        },
        {
            "name": "Universal Basic Income (UBI)",
            "description": "Provide a flat monthly cash transfer of Rs. 1500 to all adult citizens, funded by progressive surcharges.",
            "severity": "Major",
            "stakeholders": ["Low-income Families", "Daily Wage Workers", "High Earners", "Government"],
            "trade_offs": "Eradicates extreme poverty, but risks fiscal deficit and inflationary pressures.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Remove Fuel Subsidies",
            "description": "Deregulate petrol and diesel prices by removing state subsidies to balance the fiscal budget.",
            "severity": "Major",
            "stakeholders": ["Commuters", "Truck Drivers", "Consumers", "Public Transport Operators"],
            "trade_offs": "Reduces public deficit, but triggers transport inflation and spikes commodity costs.",
            "suggested_metrics": ["Unrest Index", "Economic Optimism"]
        },
        {
            "name": "Introduce Wealth Tax",
            "description": "Levy an annual 2% tax on individual net assets exceeding Rs. 10 Crores.",
            "severity": "Major",
            "stakeholders": ["High Earners", "Startup Founders", "Investors", "Government"],
            "trade_offs": "Reduces wealth inequality, but risks capital flight and lower investment.",
            "suggested_metrics": ["Economic Optimism", "Public Satisfaction"]
        },
        {
            "name": "Raise Minimum Wage",
            "description": "Increase the legal minimum wage across all sectors by 25% to support blue-collar workers.",
            "severity": "Moderate",
            "stakeholders": ["Daily Wage Workers", "Employers", "Small Business Owners", "Unions"],
            "trade_offs": "Improves daily livelihoods, but increases labor cost overheads for small firms.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Four-Day Work Week",
            "description": "Mandate a four-day (32 hours) work week for corporate and office sectors without wage cuts.",
            "severity": "Moderate",
            "stakeholders": ["Salaried Employees", "Employers", "IT Professionals"],
            "trade_offs": "Improves employee mental health and work-life balance, but risks initial productivity drops.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        }
    ],
    "Agriculture": [
        {
            "name": "Ban Chemical Fertilizers",
            "description": "Enforce a complete ban on chemical urea and pesticides, mandating organic alternatives within 2 years.",
            "severity": "Major",
            "stakeholders": ["Farmers", "Pesticide Manufacturers", "Consumers", "Farming Unions"],
            "trade_offs": "Improves soil health and water purity, but risks crop yield drops and food inflation.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Subsidize Organic Farming",
            "description": "Provide 50% subsidy on organic seeds, bio-fertilizers, and organic farming machinery.",
            "severity": "Moderate",
            "stakeholders": ["Farmers", "Bio-fertilizer Startups", "Rural Landowners"],
            "trade_offs": "Encourages sustainable farming practices, but adds fiscal burden on state budgets.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Increase MSP",
            "description": "Raise the Minimum Support Price (MSP) for essential staple crops by 15% to guarantee farmer earnings.",
            "severity": "Moderate",
            "stakeholders": ["Paddy Farmers", "Consumers", "Grain Merchants", "Government Procurement"],
            "trade_offs": "Protects rural incomes, but increases wholesale grocery costs for urban consumers.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Remove MSP",
            "description": "Deregulate agriculture by removing the Minimum Support Price (MSP) system and letting market forces decide prices.",
            "severity": "Major",
            "stakeholders": ["Farmers", "Farming Unions", "Grain Merchants", "Consumers"],
            "trade_offs": "Encourages crop diversification and market efficiency, but exposes farmers to extreme price crashes.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Water Usage Restrictions",
            "description": "Implement strict daily water extraction limits on borewells in drought-prone farming Wards.",
            "severity": "Moderate",
            "stakeholders": ["Farmers", "Local Panchayats", "Water Board Officials"],
            "trade_offs": "Preserves underground aquifers, but limits crop irrigation capacity.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Ban Stubble Burning",
            "description": "Impose heavy penal fines on burning crop residue after harvest to control regional air pollution.",
            "severity": "Moderate",
            "stakeholders": ["Farmers", "Urban Residents", "Pollution Control Board"],
            "trade_offs": "Clears winter smog and improves public health, but increases residue clearance costs for farmers.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "AI Farming Subsidies",
            "description": "Provide government subsidies for smart IoT sensors, automated drip irrigation, and crop health drone mapping.",
            "severity": "Minor",
            "stakeholders": ["Farmers", "Agri-Tech Startups", "Government Development"],
            "trade_offs": "Improves water efficiency and crop yields, but benefits larger tech-literate farmers more.",
            "suggested_metrics": ["Economic Optimism", "Public Satisfaction"]
        }
    ],
    "Education": [
        {
            "name": "School Timing Changes",
            "description": "Shift public and private school hours from 8 AM - 2 PM to 9 AM - 3 PM to align with working parents.",
            "severity": "Minor",
            "stakeholders": ["Students", "Parents", "Teachers", "School Bus Operators"],
            "trade_offs": "Aligns with parent work schedules, but overlaps school exit hours with peak traffic.",
            "suggested_metrics": ["Public Satisfaction", "Daily Routine"]
        },
        {
            "name": "AI Tutors in Government Schools",
            "description": "Deploy personalized AI learning assistants in classrooms to support understaffed public schools.",
            "severity": "Moderate",
            "stakeholders": ["Students", "Teachers", "Education Departments", "IT Vendors"],
            "trade_offs": "Provides quality tutoring at scale, but risks reducing direct student-teacher mentorship.",
            "suggested_metrics": ["Public Satisfaction", "Academic Progress"]
        },
        {
            "name": "Ban Smartphones in Schools",
            "description": "Enforce a complete ban on student mobile phone usage inside school and college classrooms.",
            "severity": "Minor",
            "stakeholders": ["Students", "Parents", "Teachers", "School Admins"],
            "trade_offs": "Reduces classroom distractions, but limits instant student-parent contact.",
            "suggested_metrics": ["Public Satisfaction", "Academic Focus"]
        },
        {
            "name": "Free Laptops for Students",
            "description": "Distribute free laptops to all high school students in low-income brackets to bridge the digital divide.",
            "severity": "Moderate",
            "stakeholders": ["Students", "Parents", "Government", "Hardware Manufacturers"],
            "trade_offs": "Enables online learning access, but poses significant budgetary expenses.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Mandatory Coding from Grade 6",
            "description": "Include coding and basic computational thinking as a compulsory subject from middle school.",
            "severity": "Minor",
            "stakeholders": ["Students", "Teachers", "Parents", "IT Companies"],
            "trade_offs": "Prepares youth for future tech careers, but adds academic stress to younger students.",
            "suggested_metrics": ["Public Satisfaction", "Academic Stress"]
        },
        {
            "name": "Free College Education",
            "description": "Waive tuition fees for all public universities for students whose household income is below Rs. 3 Lakhs.",
            "severity": "Major",
            "stakeholders": ["Students", "Parents", "Public Universities", "Government"],
            "trade_offs": " democratizes higher education, but heavily strains state university budgets.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        }
    ],
    "Environment": [
        {
            "name": "Cut Forest for Highway",
            "description": "Clear a forest area to build a major highway corridor to reduce transport times, affecting air quality and agricultural soil.",
            "severity": "Major",
            "stakeholders": ["Farmers", "Truck Drivers", "Environmentalists", "Doctors"],
            "trade_offs": "Speeds up commercial transit, but damages regional ecosystem and public health.",
            "suggested_metrics": ["Unrest Index", "Environmental Concern"]
        },
        {
            "name": "Ban Plastic Bags",
            "description": "Impose strict bans and fines on single-use plastic carry bags in retail stores and markets.",
            "severity": "Moderate",
            "stakeholders": ["Retailers", "Consumers", "Plastic Manufacturers", "Local Municipalities"],
            "trade_offs": "Reduces municipal solid waste, but increases packaging costs for small shopowners.",
            "suggested_metrics": ["Public Satisfaction", "Environmental Concern"]
        },
        {
            "name": "Carbon Tax",
            "description": "Levy a tax on industries and transport operators based on their direct greenhouse gas emissions.",
            "severity": "Major",
            "stakeholders": ["Manufacturers", "Truck Drivers", "Consumers", "Government"],
            "trade_offs": "Encourages cleaner production, but increases costs of power and commodities.",
            "suggested_metrics": ["Economic Optimism", "Unrest Index"]
        },
        {
            "name": "Ban Diesel Vehicles",
            "description": "Phase out diesel passenger cars and older commercial trucks from urban limits within 3 years.",
            "severity": "Major",
            "stakeholders": ["Car Owners", "Truck Drivers", "Auto Dealerships", "Public Health Advocates"],
            "trade_offs": "Improves city air quality, but forces vehicle owners to bear high replacement costs.",
            "suggested_metrics": ["Unrest Index", "Environmental Concern"]
        },
        {
            "name": "Mandatory EV Transition",
            "description": "Mandate that all commercial delivery and auto fleets transition to electric vehicles by 2030.",
            "severity": "Major",
            "stakeholders": ["Auto Drivers", "Gig Workers", "Fleet Operators", "EV Startups"],
            "trade_offs": "Decreases carbon emissions, but requires huge charging infrastructure investments.",
            "suggested_metrics": ["Economic Optimism", "Unrest Index"]
        },
        {
            "name": "Water Rationing",
            "description": "Restrict daily water tap supply to 4 hours in residential wards during extreme summer heatwaves.",
            "severity": "Moderate",
            "stakeholders": ["Residents", "Homemakers", "Water Board Officials"],
            "trade_offs": "Preserves municipal reserves, but causes high daily inconvenience for households.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        }
    ],
    "Technology": [
        {
            "name": "AI Replacing Government Clerks",
            "description": "Automate administrative paperwork and certificate approvals using artificial intelligence models.",
            "severity": "Major",
            "stakeholders": ["Government Employees", "IT Contractors", "General Public"],
            "trade_offs": "Reduces administrative delays and corruption, but threatens public sector jobs.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Facial Recognition in Public",
            "description": "Deploy facial recognition cameras in train stations and markets to assist police surveillance.",
            "severity": "Moderate",
            "stakeholders": ["Police", "CCTV Vendors", "Students", "General Public"],
            "trade_offs": "Improves crime prevention, but sparks privacy and civil liberty debates.",
            "suggested_metrics": ["Public Satisfaction", "Privacy Concern"]
        },
        {
            "name": "Digital-Only Govt Services",
            "description": "Mandate that all license renewals, pension distributions, and municipal queries be submitted online.",
            "severity": "Moderate",
            "stakeholders": ["IT Professionals", "Pensioners", "Rural Residents", "Government"],
            "trade_offs": "Streamlines public admin, but excludes elderly and digitally illiterate citizens.",
            "suggested_metrics": ["Public Satisfaction", "Daily Routine"]
        },
        {
            "name": "Mandatory Digital ID",
            "description": "Enforce a unified biometric digital ID card as a mandatory requirement to access welfare subsidies.",
            "severity": "Moderate",
            "stakeholders": ["Low-income Beneficiaries", "Welfare Departments", "Privacy Advocates"],
            "trade_offs": "Eliminates ghost accounts and leakage, but risks disenfranchising citizens during network failures.",
            "suggested_metrics": ["Public Satisfaction", "Unrest Index"]
        },
        {
            "name": "Social Media Age Verification",
            "description": "Require platforms to verify identity documents for all accounts to protect minors.",
            "severity": "Moderate",
            "stakeholders": ["Students", "Parents", "Social Media Companies", "Privacy Advocates"],
            "trade_offs": "Reduces cyberbullying and minor exploitation, but raises data security risks.",
            "suggested_metrics": ["Public Satisfaction", "Privacy Concern"]
        },
        {
            "name": "Deepfake Regulations",
            "description": "Impose strict criminal penalties and scanning liabilities on sharing non-consensual deepfake media.",
            "severity": "Minor",
            "stakeholders": ["Social Platforms", "General Public", "Police"],
            "trade_offs": "Controls misinformation and reputation damage, but increases online moderation censorship.",
            "suggested_metrics": ["Public Satisfaction", "Security Trust"]
        }
    ],
    "Healthcare": [
        {
            "name": "Mandatory Vaccination",
            "description": "Require complete immunization records as a mandatory condition to enroll children in public schools.",
            "severity": "Moderate",
            "stakeholders": ["Parents", "Doctors", "School Admins", "Health Departments"],
            "trade_offs": "Ensures community herd immunity, but restricts parental choice.",
            "suggested_metrics": ["Public Satisfaction", "Public Health Trust"]
        },
        {
            "name": "Sugar Tax",
            "description": "Levy an additional 20% excise tax on carbonated sodas and packaged sweet beverages.",
            "severity": "Minor",
            "stakeholders": ["Beverage Corporations", "Consumers", "Doctors", "Retailers"],
            "trade_offs": "Reduces diabetes risks, but raises daily grocery costs.",
            "suggested_metrics": ["Public Satisfaction", "Economic Impact"]
        },
        {
            "name": "Ban Junk Food Near Schools",
            "description": "Prohibit sales of fried items and sugar candies within 100 meters of school and college gates.",
            "severity": "Minor",
            "stakeholders": ["Students", "Parents", "Street Food Vendors", "School Admins"],
            "trade_offs": "Promotes healthy eating habits, but cuts earnings of micro-vendors.",
            "suggested_metrics": ["Public Satisfaction", "Vendor Impact"]
        },
        {
            "name": "Universal Healthcare",
            "description": "Fund full health coverage and free diagnostics for all citizens in government clinics.",
            "severity": "Major",
            "stakeholders": ["Doctors", "Low-income Families", "Private Hospitals", "Government"],
            "trade_offs": "Provides health security for all, but demands high tax funding.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Organ Donation Opt-Out",
            "description": "Set all adult citizens as default organ donors at death, unless they explicitly opt out.",
            "severity": "Moderate",
            "stakeholders": ["Doctors", "Patients", "Religious Organizations", "General Public"],
            "trade_offs": "Saves thousands of lives, but raises personal and ethical debates.",
            "suggested_metrics": ["Public Satisfaction", "Health Trust"]
        },
        {
            "name": "Mental Health Leave Policy",
            "description": "Mandate that corporate employers provide 7 days of paid mental health leave annually.",
            "severity": "Minor",
            "stakeholders": ["Salaried Employees", "Employers", "IT Professionals"],
            "trade_offs": "Reduces workplace stress and burnout, but increases staffing cover costs.",
            "suggested_metrics": ["Public Satisfaction", "Work stress"]
        }
    ],
    "Labour": [
        {
            "name": "Gig Worker Protections",
            "description": "Enforce minimum wage, medical insurance, and sick leave benefits for all delivery and gig transport workers.",
            "severity": "Moderate",
            "stakeholders": ["Delivery Gig Workers", "Logistics Startups", "IT Professionals", "Consumers"],
            "trade_offs": "Secures safety for gig riders, but increases food delivery fees.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Mandatory Work-from-Home",
            "description": "Enforce mandatory work-from-home rules for IT and office employees during winter pollution seasons.",
            "severity": "Moderate",
            "stakeholders": ["IT Professionals", "Employers", "Auto Drivers", "Local Cafes"],
            "trade_offs": "Reduces road traffic and smog, but cuts earnings for transport drivers and local lunch spots.",
            "suggested_metrics": ["Public Satisfaction", "Daily Routine"]
        },
        {
            "name": "6-Hour Workday",
            "description": "Reduce the standard working day limit from 8 hours to 6 hours to boost employment numbers.",
            "severity": "Major",
            "stakeholders": ["Employees", "Employers", "Labor Unions"],
            "trade_offs": "Reduces burnout and opens up new jobs, but may lower output for manufacturing firms.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Universal Pension",
            "description": "Provide a guaranteed monthly pension of Rs. 3000 to all citizens over 60 years old.",
            "severity": "Major",
            "stakeholders": ["Pensioners", "Low-income Families", "Taxpayers", "Government"],
            "trade_offs": "Secures elderly dignity, but represents a huge recurring state expenditure.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Mandatory Parental Leave",
            "description": "Enforce mandatory paid parental leave (both mothers and fathers) across all public and corporate sectors.",
            "severity": "Moderate",
            "stakeholders": ["Salaried Employees", "Employers", "Women's Advocates"],
            "trade_offs": "Promotes gender equity in parenting, but adds temporary coverage overheads for businesses.",
            "suggested_metrics": ["Public Satisfaction", "Work stress"]
        }
    ],
    "Transportation": [
        {
            "name": "Congestion Charges",
            "description": "Levy an entry toll fee on private cars entering busy business districts during morning peak hours.",
            "severity": "Moderate",
            "stakeholders": ["Commuters", "Auto Drivers", "Traffic Police", "Shopowners"],
            "trade_offs": "Reduces city center gridlock, but increases daily travel bills for middle-class drivers.",
            "suggested_metrics": ["Unrest Index", "Traffic Flow"]
        },
        {
            "name": "Odd-Even Traffic Rules",
            "description": "Restrict private vehicle travel on alternate days based on odd/even license plates during winter.",
            "severity": "Moderate",
            "stakeholders": ["Car Owners", "Auto Drivers", "Commuters"],
            "trade_offs": "Cuts smog levels significantly, but strains public transit capacity due to high commuter loads.",
            "suggested_metrics": ["Unrest Index", "Daily Routine"]
        },
        {
            "name": "Free Public Transport",
            "description": "Make travel on all public buses, metros, and local trains completely free for all citizens.",
            "severity": "Major",
            "stakeholders": ["Commuters", "Metro Boards", "Auto Drivers", "Government"],
            "trade_offs": "Spurs high public transport usage and saves travel cash, but requires huge tax subsidies.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Ban Old Vehicles",
            "description": "Scrap and ban all passenger petrol cars older than 15 years and diesel cars older than 10 years.",
            "severity": "Moderate",
            "stakeholders": ["Car Owners", "Scrap Dealers", "Automobile Dealerships"],
            "trade_offs": "Clears highly polluting vehicles from city limits, but penalizes low-income owners.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Women's Safety Measures",
            "description": "Increase street lighting, CCTV surveillance, and operate women-only public transport buses in all major wards.",
            "severity": "Moderate",
            "stakeholders": ["Women Commuters", "Auto Drivers", "Local Municipalities"],
            "trade_offs": "Significantly improves safety and savings for women, but requires large infrastructure spending.",
            "suggested_metrics": ["Public Satisfaction", "Daily Routine"]
        }
    ],
    "Housing": [
        {
            "name": "Rent Control",
            "description": "Limit annual rent increases in urban residential wards to a maximum cap of 4%.",
            "severity": "Moderate",
            "stakeholders": ["Tenants", "Landowners", "Real Estate Developers"],
            "trade_offs": "Protects tenants from eviction and high rent, but may slow new house construction.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Affordable Housing Program",
            "description": "Launch a subsidized construction drive to build 10,000 low-cost apartments for slum residents.",
            "severity": "Major",
            "stakeholders": ["Slum Dwellers", "Builders", "Taxpayers", "Local Wards"],
            "trade_offs": "Eradicates informal slums and elevates living conditions, but requires large capital budgets.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Property Tax Increase",
            "description": "Hike municipal property tax by 3% on luxury penthouses and large commercial premises.",
            "severity": "Minor",
            "stakeholders": ["Property Owners", "Business Owners", "Municipal Corporation"],
            "trade_offs": "Provides city funds for parks and roads, but raises overheads for commercial businesses.",
            "suggested_metrics": ["Economic Optimism", "Public Satisfaction"]
        },
        {
            "name": "Empty-Home Tax",
            "description": "Levy an annual 5% tax on residential units left vacant for more than 6 months.",
            "severity": "Moderate",
            "stakeholders": ["Investors", "Landlords", "Tenants"],
            "trade_offs": "Forces empty apartments into the rental market to lower rents, but reduces investment returns.",
            "suggested_metrics": ["Public Satisfaction", "Rental Rates"]
        }
    ],
    "Law & Society": [
        {
            "name": "Controversial Movie Ban",
            "description": "Ban a controversial film to prevent public order issues, affecting artistic freedom and local cinema attendance.",
            "severity": "Moderate",
            "stakeholders": ["Students", "Parents", "Artists", "Shopkeepers", "Police"],
            "trade_offs": "Protects public safety and order, but limits free speech and cinema crowds.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Curfew during Unrest",
            "description": "Impose a strict 8 PM to 6 AM curfew on movement in public areas during civil unrest.",
            "severity": "Major",
            "stakeholders": ["Residents", "Shopowners", "Police", "Delivery Workers"],
            "trade_offs": "Suppresses immediate violence, but halts daily earnings and limits local trade.",
            "suggested_metrics": ["Unrest Index", "Daily Routine"]
        },
        {
            "name": "Expand CCTV Coverage",
            "description": "Install street surveillance cameras across all major neighborhood junctions and parks.",
            "severity": "Minor",
            "stakeholders": ["Residents", "Police", "Privacy Advocates"],
            "trade_offs": "Decreases crime and increases public security, but raises privacy concerns.",
            "suggested_metrics": ["Public Satisfaction", "Privacy Concern"]
        },
        {
            "name": "Data Privacy Legislation",
            "description": "Enforce strict data compliance requirements and fines on companies that monetize personal data without consent.",
            "severity": "Moderate",
            "stakeholders": ["IT Companies", "Consumers", "Law Firms"],
            "trade_offs": "Protects digital privacy rights, but increases legal overheads for tech startups.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        }
    ],
    "National Security": [
        {
            "name": "Foreign Conflict Participation",
            "description": "Participate in or support a foreign geopolitical war, affecting oil prices, inflation, and trade imports.",
            "severity": "Major",
            "stakeholders": ["Students", "Pensioners", "Shopowners", "Consumers"],
            "trade_offs": "Supports strategic allies, but spikes domestic fuel costs and inflation.",
            "suggested_metrics": ["Unrest Index", "Economic Optimism"]
        },
        {
            "name": "Increase Defence Spending",
            "description": "Increase the national defense budget by 10%, funding it through welfare program reductions.",
            "severity": "Major",
            "stakeholders": ["Defense Personnel", "Welfare Beneficiaries", "Taxpayers"],
            "trade_offs": "Upgrades borders and military readiness, but reduces welfare nets for low-income families.",
            "suggested_metrics": ["Unrest Index", "Economic Optimism"]
        },
        {
            "name": "Mandatory Military Service",
            "description": "Require all college graduates to undergo 1 year of compulsory military training and civil defense.",
            "severity": "Major",
            "stakeholders": ["Students", "Parents", "Defense Forces"],
            "trade_offs": "Builds national discipline and defense reserves, but delays career entries.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Cybersecurity Emergency",
            "description": "Authorize security agencies to scan public networks to protect vital server grids from foreign cyber threats.",
            "severity": "Moderate",
            "stakeholders": ["IT Professionals", "Defense Agencies", "Privacy Advocates"],
            "trade_offs": "Secures power and banking grids, but limits individual web encryption.",
            "suggested_metrics": ["Public Satisfaction", "Privacy Concern"]
        }
    ],
    "Energy": [
        {
            "name": "Build Nuclear Power Plant",
            "description": "Construct a clean-energy nuclear power station to phase out local coal-fired electricity production.",
            "severity": "Major",
            "stakeholders": ["Residents", "Power Boards", "Environmentalists"],
            "trade_offs": "Provides massive carbon-free electricity, but sparks local safety debates and waste worries.",
            "suggested_metrics": ["Public Satisfaction", "Environmental Concern"]
        },
        {
            "name": "Close Coal Plants",
            "description": "Shut down the city's old coal power stations within 2 years to reduce heavy smog.",
            "severity": "Major",
            "stakeholders": ["Residents", "Power Board Employees", "Industry Owners"],
            "trade_offs": "Clears winter smog and breathing hazards, but risks initial power outages and grid hikes.",
            "suggested_metrics": ["Unrest Index", "Environmental Concern"]
        },
        {
            "name": "Solar Subsidy",
            "description": "Provide a 40% government subsidy to households that install rooftop solar panels.",
            "severity": "Moderate",
            "stakeholders": ["Homeowners", "Solar Manufacturers", "Power Boards"],
            "trade_offs": "Increases renewable energy share and cuts home power bills, but represents a high capital expense.",
            "suggested_metrics": ["Public Satisfaction", "Economic Optimism"]
        },
        {
            "name": "Electricity Tariff Increase",
            "description": "Raise electricity utility tariffs by 20% to help power distribution companies clear massive debts.",
            "severity": "Moderate",
            "stakeholders": ["Consumers", "Power Boards", "Shopkeepers", "Low-income Families"],
            "trade_offs": "Secures utility grid stability, but raises monthly bills for all households.",
            "suggested_metrics": ["Unrest Index", "Economic Optimism"]
        }
    ],
    "Disaster Management": [
        {
            "name": "Pandemic Lockdown",
            "description": "Impose a complete lockdown, closing stores, schools, and transit to curb health emergencies.",
            "severity": "Major",
            "stakeholders": ["Shopowners", "Gig Workers", "Students", "Homemakers", "Doctors"],
            "trade_offs": "Halts infection spreads and saves lives, but stops all informal daily livelihood earnings.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Drought Water Restrictions",
            "description": "Ban non-essential water usage (gardens, car washing) during extreme dry spells.",
            "severity": "Moderate",
            "stakeholders": ["Residents", "Farmers", "Water Board Officials"],
            "trade_offs": "Preserves core drinking reserves, but restricts farming and home convenience.",
            "suggested_metrics": ["Unrest Index", "Public Satisfaction"]
        },
        {
            "name": "Heatwave Work-Hour Limits",
            "description": "Ban outdoor manual labor (construction, gig delivery) between 12 PM and 4 PM during extreme heatwaves.",
            "severity": "Moderate",
            "stakeholders": ["Laborers", "Contractors", "Gig Workers", "Doctors"],
            "trade_offs": "Prevents sunstrokes and heat stress, but cuts daily wage earnings for workers.",
            "suggested_metrics": ["Public Satisfaction", "Daily Routine"]
        }
    ],
    "AI & Robotics": [
        {
            "name": "Robot Tax",
            "description": "Levy an automation tax on companies that replace human labor with automated robotics.",
            "severity": "Moderate",
            "stakeholders": ["Manufacturing Corporations", "Labor Unions", "Consumers"],
            "trade_offs": "Slows down worker displacement, but hampers production efficiency and technological growth.",
            "suggested_metrics": ["Economic Optimism", "Unrest Index"]
        },
        {
            "name": "AI Replacing Teachers",
            "description": "Deliver curriculum courses entirely via interactive AI platforms, reducing the staff strength of schools.",
            "severity": "Major",
            "stakeholders": ["Students", "Teachers", "School Boards"],
            "trade_offs": "Enables highly customized learning paths at low cost, but reduces critical human mentorship.",
            "suggested_metrics": ["Unrest Index", "Academic Progress"]
        },
        {
            "name": "Autonomous Police Drones",
            "description": "Deploy automated drones for aerial patrolling and traffic fine tracking in public plazas.",
            "severity": "Moderate",
            "slateholders": ["Residents", "Police", "Privacy Advocates"],
            "trade_offs": "Enforces laws with zero human bias, but sparks high public surveillance debates.",
            "suggested_metrics": ["Public Satisfaction", "Privacy Concern"]
        }
    ],
    "International Relations": [
        {
            "name": "Trade Sanctions",
            "description": "Impose trade and export bans on select foreign nations due to geopolitical disputes.",
            "severity": "Major",
            "stakeholders": ["Exporters", "Retailers", "IT Startups", "Government"],
            "trade_offs": "Upholds national foreign policy stances, but hits domestic export industries and raises retail prices.",
            "suggested_metrics": ["Economic Optimism", "Unrest Index"]
        },
        {
            "name": "Free Trade Agreement",
            "description": "Sign a tariff-free trade pact with neighboring nations to boost goods circulation.",
            "severity": "Major",
            "stakeholders": ["Exporters", "Manufacturers", "Farmers", "Consumers"],
            "trade_offs": "Lowers import commodity costs for buyers, but exposes domestic farmers to cheaper foreign imports.",
            "suggested_metrics": ["Economic Optimism", "Public Satisfaction"]
        },
        {
            "name": "Climate Treaty Commitments",
            "description": "Enforce strict emissions reductions on local factories to comply with global climate pacts.",
            "severity": "Major",
            "stakeholders": ["Factory Owners", "Environmentalists", "Workers"],
            "trade_offs": "Positions the state as a green leader, but increases operational overheads for manufacturers.",
            "suggested_metrics": ["Economic Optimism", "Environmental Concern"]
        }
    ]
}
