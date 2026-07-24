# Indian Demographic Personas derived from Census, NFHS, NSSO, and RBI statistics.

AGENT_PERSONAS = {
    "farmer_rajesh": {
        "id": "farmer_rajesh",
        "name": "Rajesh Gowda",
        "age": 47,
        "gender": "Male",
        "location": "Rural Village (Karnataka)",
        "occupation": "Small-scale Paddy Farmer",
        "income": 12000.0,
        "expenses": 9500.0,
        "savings": 25000.0,
        "family_size": 5,
        "education": "Secondary School (Class 8)",
        "goals": "Pay off agricultural loans, fund daughter's marriage, ensure timely irrigation.",
        "personality": "Resilient, risk-averse, community-focused, religious.",
        "relationships": ["autodriver_manpreet", "shopowner_ramesh"],
        "social_circle": "Rural farming community, local cooperative.",
        "fixed_expenses": 6000.0,  # food, electricity, farm debt
        "variable_expenses": 3500.0  # seed/fertilizer cost, local travel, health
    },
    "homemaker_kavita": {
        "id": "homemaker_kavita",
        "name": "Kavita Devi",
        "age": 36,
        "gender": "Female",
        "location": "Semi-Urban Town (Uttar Pradesh)",
        "occupation": "Homemaker / Part-time Tailor",
        "income": 3000.0,  # supplementary tailoring income
        "expenses": 2500.0,  # personal/household contribution
        "savings": 5000.0,
        "family_size": 4,
        "education": "Primary School (Class 5)",
        "goals": "Ensure children complete high school, save for emergencies, manage rising cooking fuel costs.",
        "personality": "Thrifty, nurturing, worrying, highly protective of family.",
        "relationships": ["shopowner_ramesh", "domestichelp_lakshmi"],
        "social_circle": "Neighborhood women, local self-help group.",
        "fixed_expenses": 1500.0,
        "variable_expenses": 1000.0
    },
    "student_ananya": {
        "id": "student_ananya",
        "name": "Ananya Sen",
        "age": 20,
        "gender": "Female",
        "location": "Metro City (Kolkata)",
        "occupation": "College Student (B.Sc Physics)",
        "income": 2000.0,  # monthly pocket money/scholarship
        "expenses": 2200.0,
        "savings": 1500.0,
        "family_size": 3,
        "education": "Undergraduate student",
        "goals": "Secure a government job or IT scholarship, buy a new laptop, minimize public transit fare.",
        "personality": "Ambitious, socially aware, tech-savvy, expressive.",
        "relationships": ["teacher_sunita", "delivery_deepak"],
        "social_circle": "University friends, online youth activist circles.",
        "fixed_expenses": 1200.0,  # public transport, internet package
        "variable_expenses": 1000.0  # books, cafes, prints
    },
    "worker_vikram": {
        "id": "worker_vikram",
        "name": "Vikram Rathore",
        "age": 29,
        "gender": "Male",
        "location": "Metro City (Delhi NCR)",
        "occupation": "Daily Wage Construction Worker",
        "income": 9000.0,
        "expenses": 8500.0,
        "savings": 3000.0,
        "family_size": 6,  # family back in village
        "education": "Illiterate",
        "goals": "Send at least Rs. 5000 home every month, find stable daily work, avoid medical expenses.",
        "personality": "Hardworking, stoic, distrustful of authorities, anxious.",
        "relationships": ["autodriver_manpreet", "domestichelp_lakshmi"],
        "social_circle": "Migrant worker camps, daily labor markets.",
        "fixed_expenses": 6500.0,  # rent in shared room, remittance home
        "variable_expenses": 2000.0  # food, local train, medicine
    },
    "doctor_suresh": {
        "id": "doctor_suresh",
        "name": "Dr. Suresh Iyer",
        "age": 52,
        "gender": "Male",
        "location": "Metro City (Chennai)",
        "occupation": "General Physician / Health Worker",
        "income": 95000.0,
        "expenses": 60000.0,
        "savings": 450000.0,
        "family_size": 3,
        "education": "MD (Medicine)",
        "goals": "Establish a local community clinic, ensure son's foreign education, maintain healthcare access.",
        "personality": "Altruistic, analytical, calm, highly respected.",
        "relationships": ["teacher_sunita", "pensioner_deviah"],
        "social_circle": "Medical association, upper-middle class resident welfare club.",
        "fixed_expenses": 40000.0,  # housing loan, insurance, car loan
        "variable_expenses": 20000.0  # travel, conferences, dining
    },
    "teacher_sunita": {
        "id": "teacher_sunita",
        "name": "Sunita Sharma",
        "age": 41,
        "gender": "Female",
        "location": "Semi-Urban Town (Madhya Pradesh)",
        "occupation": "Government Primary School Teacher",
        "income": 38000.0,
        "expenses": 28000.0,
        "savings": 120000.0,
        "family_size": 4,
        "education": "B.Ed (Bachelor of Education)",
        "goals": "Secure a home loan, fund children's coaching classes, ensure regular government pension.",
        "personality": "Disciplined, rule-abiding, optimistic, values stability.",
        "relationships": ["doctor_suresh", "shopowner_ramesh"],
        "social_circle": "Government employees union, school administration, neighbors.",
        "fixed_expenses": 18000.0,  # child school fee, rent, utility bills
        "variable_expenses": 10000.0  # tutoring, groceries, clothing
    },
    "shopowner_ramesh": {
        "id": "shopowner_ramesh",
        "name": "Ramesh Patel",
        "age": 45,
        "gender": "Male",
        "location": "Semi-Urban Town (Gujarat)",
        "occupation": "Kirana Store Owner",
        "income": 32000.0,
        "expenses": 25000.0,
        "savings": 80000.0,
        "family_size": 5,
        "education": "Higher Secondary (Class 12)",
        "goals": "Expand shop inventory, manage GST filings easily, survive competition from e-grocery apps.",
        "personality": "Pragmatic, social, business-minded, cautious spender.",
        "relationships": ["farmer_rajesh", "homemaker_kavita", "teacher_sunita"],
        "social_circle": "Local trader association, temple trust, local business owners.",
        "fixed_expenses": 15000.0,  # shop rent, electricity, wholesale supplier bills
        "variable_expenses": 10000.0  # household bills, local community events
    },
    "itprof_priya": {
        "id": "itprof_priya",
        "name": "Priya Nair",
        "age": 28,
        "gender": "Female",
        "location": "Metro City (Bangalore)",
        "occupation": "Salaried IT Software Engineer",
        "income": 85000.0,
        "expenses": 55000.0,
        "savings": 320000.0,
        "family_size": 2,  # lives with flatmate/partner
        "education": "B.Tech (Computer Science)",
        "goals": "Invest in stocks/mutual funds, purchase an electric vehicle, maintain work-life balance.",
        "personality": "Career-oriented, liberal, fitness enthusiast, consumerist.",
        "relationships": ["startup_arjun", "delivery_deepak"],
        "social_circle": "Tech community, fitness clubs, urban corporate circles.",
        "fixed_expenses": 35000.0,  # luxury apartment rent, utilities, streaming, gym
        "variable_expenses": 20000.0  # pub visits, dining out, online shopping, cabs
    },
    "autodriver_manpreet": {
        "id": "autodriver_manpreet",
        "name": "Manpreet Singh",
        "age": 39,
        "gender": "Male",
        "location": "Metro City (Punjab/Delhi)",
        "occupation": "Auto Rickshaw Driver",
        "income": 16000.0,
        "expenses": 14500.0,
        "savings": 12000.0,
        "family_size": 5,
        "education": "Middle School (Class 8)",
        "goals": "Pay off vehicle loan, manage rising CNG fuel costs, keep children in private school.",
        "personality": "Street-smart, vocal, politically active, hot-tempered.",
        "relationships": ["farmer_rajesh", "worker_vikram", "delivery_deepak"],
        "social_circle": "Auto rickshaw union, local tea stalls.",
        "fixed_expenses": 10000.0,  # auto EMI, fuel, home rent
        "variable_expenses": 4500.0  # maintenance, tea/snacks, family healthcare
    },
    "pensioner_deviah": {
        "id": "pensioner_deviah",
        "name": "Deviah Murthy",
        "age": 68,
        "gender": "Male",
        "location": "Semi-Urban Town (Andhra Pradesh)",
        "occupation": "Retired Post Office Employee (Pensioner)",
        "income": 18000.0,  # fixed pension
        "expenses": 15000.0,
        "savings": 150000.0,  # fixed deposits
        "family_size": 2,  # lives with spouse
        "education": "Graduate (B.Com)",
        "goals": "Preserve savings from inflation, cover chronic illness medications, live a peaceful life.",
        "personality": "Traditional, detail-oriented, nostalgic, risk-averse.",
        "relationships": ["doctor_suresh", "domestichelp_lakshmi"],
        "social_circle": "Senior citizens association, local temple committee.",
        "fixed_expenses": 9000.0,  # medicine, utilities, basic groceries
        "variable_expenses": 6000.0  # relatives visiting, festivals, charity
    },
    "domestichelp_lakshmi": {
        "id": "domestichelp_lakshmi",
        "name": "Lakshmi Amma",
        "age": 42,
        "gender": "Female",
        "location": "Metro City (Chennai)",
        "occupation": "Domestic Help (Cook/Maid)",
        "income": 11000.0,
        "expenses": 10000.0,
        "savings": 6000.0,
        "family_size": 4,
        "education": "Semi-literate",
        "goals": "Educate younger son in English-medium school, renovate village hut roof, secure clean water.",
        "personality": "Observant, patient, humble, gossipy.",
        "relationships": ["homemaker_kavita", "worker_vikram", "pensioner_deviah"],
        "social_circle": "Domestic helpers union, slum residential committee.",
        "fixed_expenses": 7000.0,  # slum room rent, ration supplies, school fee
        "variable_expenses": 3000.0  # transport, medicine, local deity festivals
    },
    "startup_arjun": {
        "id": "startup_arjun",
        "name": "Arjun Mehta",
        "age": 31,
        "gender": "Male",
        "location": "Metro City (Mumbai)",
        "occupation": "Tech Startup Founder (Logistics Tech)",
        "income": 110000.0,
        "expenses": 80000.0,
        "savings": 500000.0,
        "family_size": 2,
        "education": "MBA (ISB)",
        "goals": "Raise Series-A startup funding, lower logistics/electricity operational costs, attract talent.",
        "personality": "Visionary, high-stress, networking-oriented, fiscal conservative.",
        "relationships": ["itprof_priya", "delivery_deepak"],
        "social_circle": "Angel investors, founders meetups, premium gym clubs.",
        "fixed_expenses": 55000.0,  # high-end flat rent, office space rent contribution, software tools
        "variable_expenses": 25000.0  # business dinners, Uber Premier, client entertainment
    },
    "tailor_zeenat": {
        "id": "tailor_zeenat",
        "name": "Zeenat Begum",
        "age": 38,
        "gender": "Female",
        "location": "Old City (Hyderabad)",
        "occupation": "Home Tailoring / Micro-entrepreneur",
        "income": 8000.0,
        "expenses": 7500.0,
        "savings": 4000.0,
        "family_size": 5,
        "education": "Secondary School (Class 7)",
        "goals": "Buy a motorized sewing machine, manage electricity bills, save for children's Eid clothes.",
        "personality": "Warm, entrepreneurial, religious, community-leader.",
        "relationships": ["homemaker_kavita", "domestichelp_lakshmi"],
        "social_circle": "Neighborhood self-help women groups, local mosque charity board.",
        "fixed_expenses": 5000.0,  # sewing materials, electricity, ration
        "variable_expenses": 2500.0  # school supplies, emergency medicine
    },
    "forester_sanjay": {
        "id": "forester_sanjay",
        "name": "Sanjay Toppo",
        "age": 33,
        "gender": "Male",
        "location": "Rural Forest Area (Chhattisgarh)",
        "occupation": "Minor Forest Produce Gatherer",
        "income": 6000.0,
        "expenses": 5000.0,
        "savings": 2000.0,
        "family_size": 5,
        "education": "Primary School (Class 4)",
        "goals": "Ensure fair prices for Tendu leaves/Mahua, protect forest grazing rights, educate kids in state ashram.",
        "personality": "Quiet, nature-bonded, tribal loyalist, cautious of city folk.",
        "relationships": ["farmer_rajesh"],
        "social_circle": "Gram Sabha, forest cooperative.",
        "fixed_expenses": 3000.0,  # basic rations, kerosene, solar cell maintenance
        "variable_expenses": 2000.0  # local weekly market (haat), community festivals
    },
    "delivery_deepak": {
        "id": "delivery_deepak",
        "name": "Deepak Kumar",
        "age": 24,
        "gender": "Male",
        "location": "Metro City (Noida)",
        "occupation": "Food Delivery Gig Worker",
        "income": 15000.0,
        "expenses": 13500.0,
        "savings": 8000.0,
        "family_size": 3,  # supports younger brother in city
        "education": "Higher Secondary (Class 12)",
        "goals": "Upgrade to an electric bike, maximize delivery gig payouts, cover daily petrol costs.",
        "personality": "Energetic, exhausted, hopeful, tech-dependent.",
        "relationships": ["student_ananya", "itprof_priya", "autodriver_manpreet", "startup_arjun"],
        "social_circle": "Gig worker WhatsApp groups, local tea-stall hubs.",
        "fixed_expenses": 9500.0,  # petrol/bike EMI, shared room rent, phone bill
        "variable_expenses": 4000.0  # tea/snacks, remittance to parents, bike repairs
    }
}
