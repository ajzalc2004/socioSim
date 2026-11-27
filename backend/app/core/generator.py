import random
from sqlalchemy.orm import Session
from app.models import AgentProfile, NetworkEdge
from app.core.personas import AGENT_PERSONAS
import json

def assign_agent_values(occupation: str, age: int) -> str:
    occ_lower = occupation.lower()
    
    # Default baseline weights
    vals = {
        "personal_freedom": 0.6,
        "national_security": 0.5,
        "economic_growth": 0.6,
        "environmental_protection": 0.5,
        "education_quality": 0.5,
        "social_welfare": 0.6
    }
    
    if "student" in occ_lower:
        vals["personal_freedom"] = 0.8
        vals["education_quality"] = 0.9
        vals["environmental_protection"] = 0.7
        vals["national_security"] = 0.35
    elif "retired" in occ_lower or "pensioner" in occ_lower:
        vals["national_security"] = 0.8
        vals["social_welfare"] = 0.8
        vals["personal_freedom"] = 0.5
    elif "farmer" in occ_lower or "gatherer" in occ_lower:
        vals["social_welfare"] = 0.85
        vals["economic_growth"] = 0.75
        vals["environmental_protection"] = 0.7
    elif "driver" in occ_lower or "gig" in occ_lower or "delivery" in occ_lower or "labor" in occ_lower:
        vals["economic_growth"] = 0.85
        vals["social_welfare"] = 0.8
        vals["personal_freedom"] = 0.6
    elif "doctor" in occ_lower or "health" in occ_lower or "teacher" in occ_lower:
        vals["social_welfare"] = 0.85
        vals["education_quality"] = 0.8
        vals["environmental_protection"] = 0.7
    elif "shopowner" in occ_lower or "kirana" in occ_lower or "founder" in occ_lower or "it" in occ_lower or "employer" in occ_lower:
        vals["economic_growth"] = 0.9
        vals["personal_freedom"] = 0.75
        vals["social_welfare"] = 0.45
        
    # Scale slightly based on age
    if age > 50:
        vals["national_security"] = min(1.0, vals["national_security"] + 0.1)
        vals["personal_freedom"] = max(0.0, vals["personal_freedom"] - 0.1)
    elif age < 25:
        vals["personal_freedom"] = min(1.0, vals["personal_freedom"] + 0.1)
        vals["national_security"] = max(0.0, vals["national_security"] - 0.1)
        
    return json.dumps(vals)

def assign_state_religion(name: str, occupation: str, location: str) -> tuple:
    name_lower = name.lower()
    loc_lower = location.lower()
    
    # 1. State extraction
    state = "Delhi"
    if "karnataka" in loc_lower or "bengaluru" in loc_lower or "gowda" in name_lower:
        state = "Karnataka"
    elif "uttar pradesh" in loc_lower or "up" in loc_lower or "varanasi" in loc_lower:
        state = "Uttar Pradesh"
    elif "kolkata" in loc_lower or "west bengal" in loc_lower or "sen" in name_lower or "bengal" in loc_lower:
        state = "West Bengal"
    elif "kerala" in loc_lower or "wayanad" in loc_lower or "malappuram" in loc_lower:
        state = "Kerala"
    elif "maharashtra" in loc_lower or "mumbai" in loc_lower:
        state = "Maharashtra"
    elif "bihar" in loc_lower or "patna" in loc_lower:
        state = "Bihar"
    elif "rajasthan" in loc_lower:
        state = "Rajasthan"
    elif "punjab" in loc_lower or "amritsar" in loc_lower or "singh" in name_lower or "preet" in name_lower:
        state = "Punjab"
    elif "tamil nadu" in loc_lower or "chennai" in loc_lower:
        state = "Tamil Nadu"
    else:
        state = random.choice(["Delhi", "Karnataka", "Uttar Pradesh", "West Bengal", "Kerala", "Maharashtra", "Bihar", "Rajasthan", "Punjab", "Tamil Nadu"])

    # 2. Religion assignment
    religion = "Hindu"
    if "begum" in name_lower or "zeenat" in name_lower or "khan" in name_lower or "ahmed" in name_lower or "choudhury" in name_lower:
        religion = "Muslim"
    elif "singh" in name_lower or "preet" in name_lower or "sikh" in name_lower or "bose" in name_lower:
        religion = "Sikh" if "singh" in name_lower or "preet" in name_lower else "Hindu"
    elif "joseph" in name_lower or "mary" in name_lower or "john" in name_lower or "thomas" in name_lower:
        religion = "Christian"
    else:
        # Statistical distribution
        religion = random.choices(["Hindu", "Muslim", "Christian", "Sikh"], weights=[0.80, 0.14, 0.03, 0.03])[0]
        
    return state, religion

FIRST_NAMES = [
    "Rajesh", "Kavita", "Ananya", "Vikram", "Suresh", "Sunita", "Ramesh", "Priya", "Manpreet", "Deviah", 
    "Lakshmi", "Arjun", "Zeenat", "Sanjay", "Deepak", "Aarav", "Aditi", "Amit", "Neha", "Rahul", "Pooja", 
    "Vijay", "Jyoti", "Abhishek", "Karan", "Simran", "Harpreet", "Gurpreet", "Rohan", "Siddharth", "Ishaan", 
    "Riya", "Kiran", "Divya", "Sandeep", "Ajay", "Meera", "Swati", "Anil", "Sunil", "Raj", "Anita"
]

LAST_NAMES = [
    "Gowda", "Devi", "Sen", "Rathore", "Iyer", "Sharma", "Patel", "Nair", "Singh", "Murthy", "Amma", 
    "Mehta", "Begum", "Toppo", "Kumar", "Joshi", "Verma", "Reddy", "Das", "Roy", "Banerjee", "Gupta", 
    "Rao", "Pillai", "Choudhury", "Mishra", "Pandey", "Nishad", "Yadav", "Bose", "Menon"
]

OCCUPATIONS = [
    {"title": "Small-scale Paddy Farmer", "type": "farmer", "income": 12000, "expenses": 9500, "savings": 25000, "union": "Kisan Union"},
    {"title": "Homemaker / Part-time Tailor", "type": "homemaker", "income": 3000, "expenses": 2500, "savings": 5000, "union": None},
    {"title": "College Student", "type": "student", "income": 2000, "expenses": 2200, "savings": 1500, "union": "Youth Student Org"},
    {"title": "Daily Wage Construction Worker", "type": "worker", "income": 9000, "expenses": 8500, "savings": 3000, "union": "Labor Builders Union"},
    {"title": "General Physician / Health Worker", "type": "doctor", "income": 95000, "expenses": 60000, "savings": 450000, "union": "Medical Association"},
    {"title": "Government Primary School Teacher", "type": "teacher", "income": 38000, "expenses": 28000, "savings": 120000, "union": "Teachers Union"},
    {"title": "Kirana Store Owner", "type": "shopowner", "income": 32000, "expenses": 25000, "savings": 80000, "union": "Retail Merchants Trust"},
    {"title": "Salaried IT Software Engineer", "type": "itprof", "income": 85000, "expenses": 55000, "savings": 320000, "union": None},
    {"title": "Auto Rickshaw Driver", "type": "autodriver", "income": 16000, "expenses": 14500, "savings": 12000, "union": "Auto Rickshaw Union"},
    {"title": "Retired Post Office Employee (Pensioner)", "type": "pensioner", "income": 18000, "expenses": 15000, "savings": 150000, "union": "Senior Citizens Council"},
    {"title": "Domestic Help (Cook/Maid)", "type": "domestichelp", "income": 11000, "expenses": 10000, "savings": 6000, "union": "Domestic Help Union"},
    {"title": "Tech Startup Founder (Logistics Tech)", "type": "startup", "income": 110000, "expenses": 80000, "savings": 500000, "union": None},
    {"title": "Home Tailoring / Micro-entrepreneur", "type": "tailor", "income": 8000, "expenses": 7500, "savings": 4000, "union": "Self Help Cooperative"},
    {"title": "Minor Forest Produce Gatherer", "type": "forester", "income": 6000, "expenses": 5000, "savings": 2000, "union": "Forest Collectives"},
    {"title": "Food Delivery Gig Worker", "type": "delivery", "income": 15000, "expenses": 13500, "savings": 8000, "union": "Gig Workers Union"},
    {"title": "Factory Floor Supervisor", "type": "factory_supervisor", "income": 42000, "expenses": 32000, "savings": 140000, "union": "Industrial Workers Union"},
    {"title": "Anganwadi / ASHA Health Worker", "type": "asha_worker", "income": 10500, "expenses": 9000, "savings": 18000, "union": "ASHA Workers Union"},
    {"title": "Corporate HR Manager", "type": "hr_manager", "income": 125000, "expenses": 85000, "savings": 650000, "union": None},
    {"title": "Retired Officer / Security Operations Manager", "type": "veteran_officer", "income": 75000, "expenses": 45000, "savings": 850000, "union": "Ex-Servicemen Welfare Association"},
    {"title": "Handicraft Artisan & E-commerce Seller", "type": "artisan_craft", "income": 28000, "expenses": 21000, "savings": 45000, "union": "Craft Guild Cooperative"}
]

LOCATIONS = [
    "Ward A (Urban Center)", "Ward B (Suburban)", "Ward C (Semi-Urban)", 
    "Rural Hamlet North", "Rural Hamlet South"
]

POLITICAL_GROUPS = ["Progressive", "Conservative", "Moderate", "Independent"]
EDUCATIONS = ["Secondary School (Class 8)", "Primary School (Class 5)", "Undergraduate Graduate", "Illiterate", "MD (Medicine)", "B.Ed", "Higher Secondary", "B.Tech", "MBA"]

def generate_society(run_id: int, db: Session):
    """
    Procedurally generates 1000 agents and their relationships.
    Saves profiles and network edges into the database.
    """
    agents = []
    
    # 1. Map the 20 core representative agents from AGENT_PERSONAS
    rep_keys = list(AGENT_PERSONAS.keys())
    rep_mapping = {} # maps core persona key to procedurally generated agent_id
    
    for i, key in enumerate(rep_keys):
        persona = AGENT_PERSONAS[key]
        agent_id = f"agent_{i+1}"
        rep_mapping[key] = agent_id
        
        # Parse location type
        loc = "Ward A (Urban Center)"
        if "Rural" in persona["location"]:
            loc = "Rural Hamlet North"
        elif "Semi-Urban" in persona["location"]:
            loc = "Ward C (Semi-Urban)"
            
        rep_state, rep_religion = assign_state_religion(persona["name"], persona["occupation"], persona["location"])
        profile = AgentProfile(
            run_id=run_id,
            agent_id=agent_id,
            name=persona["name"],
            age=persona["age"],
            gender=persona["gender"],
            location=loc,
            occupation=persona["occupation"],
            income=persona["income"],
            expenses=persona["expenses"],
            savings=persona["savings"],
            family_id=i + 1,  # Core reps get separate base family IDs initially
            union_id="Gig Workers Union" if "delivery" in key else ("Kisan Union" if "farmer" in key else None),
            political_group=random.choice(POLITICAL_GROUPS),
            education=persona["education"],
            goals=persona["goals"],
            personality=persona["personality"],
            is_representative=1,
            values=assign_agent_values(persona["occupation"], persona["age"]),
            state=rep_state,
            religion=rep_religion
        )
        agents.append(profile)
        db.add(profile)

    # 2. Generate 980 additional agents grouped into families
    # Total agents target = 1000. Current generated: 20. Remaining: 980.
    current_agent_num = 21
    family_counter = 21 # Start family IDs from 21 onwards
    
    while current_agent_num <= 1000:
        # Determine family size (1 to 5)
        fam_size = random.choices([1, 2, 3, 4, 5], weights=[0.1, 0.2, 0.3, 0.3, 0.1])[0]
        fam_size = min(fam_size, 1001 - current_agent_num)
        
        surname = random.choice(LAST_NAMES)
        family_location = random.choice(LOCATIONS)
        
        # Family details
        for f_idx in range(fam_size):
            agent_id = f"agent_{current_agent_num}"
            first_name = random.choice(FIRST_NAMES)
            
            # Demographic role assignment based on index in family
            if f_idx == 0:  # Head of household (Adult)
                age = random.randint(25, 60)
                gender = random.choice(["Male", "Female"])
                # Adult job
                job = random.choice(OCCUPATIONS)
            elif f_idx == 1 and fam_size > 1: # Spouse (Adult)
                age = random.randint(25, 55)
                gender = "Female" if agents[-1].gender == "Male" else "Male"
                job = random.choice(OCCUPATIONS)
            elif f_idx >= 2: # Child or Elder
                is_elder = random.random() < 0.25
                if is_elder:
                    age = random.randint(60, 80)
                    gender = random.choice(["Male", "Female"])
                    # Retired
                    job = [o for o in OCCUPATIONS if o["type"] == "pensioner"][0]
                else:
                    age = random.randint(3, 22)
                    gender = random.choice(["Male", "Female"])
                    if age >= 18:
                        job = [o for o in OCCUPATIONS if o["type"] == "student"][0]
                    else:
                        job = {"title": "School Student", "type": "child", "income": 0, "expenses": 1000, "savings": 0, "union": None}
            
            # Fill profile values
            std_state, std_religion = assign_state_religion(f"{first_name} {surname}", job["title"], family_location)
            profile = AgentProfile(
                run_id=run_id,
                agent_id=agent_id,
                name=f"{first_name} {surname}",
                age=age,
                gender=gender,
                location=family_location,
                occupation=job["title"],
                income=float(job["income"]),
                expenses=float(job["expenses"]),
                savings=float(job["savings"]) + random.randint(-500, 1000) if job["savings"] > 0 else 0.0,
                family_id=family_counter,
                union_id=job.get("union"),
                political_group=random.choice(POLITICAL_GROUPS),
                education=random.choice(EDUCATIONS),
                goals=f"Maintain household budget stability, cover child education, secure health funds.",
                personality=random.choice(["Resilient", "Anxious", "Hardworking", "Optimistic", "Frugal", "Generous"]),
                is_representative=0,
                values=assign_agent_values(job["title"], age),
                state=std_state,
                religion=std_religion
            )
            agents.append(profile)
            db.add(profile)
            current_agent_num += 1
            
        family_counter += 1
        
    db.flush() # Commit temporarily to obtain models IDs if needed

    # 3. Social Network Edge Generation
    # Store edges in memory list first to write bulk
    edges = []
    
    # 3.1 Family Edges (Full clique within household)
    agents_by_family = {}
    for a in agents:
        agents_by_family.setdefault(a.family_id, []).append(a.agent_id)
        
    for fam_id, members in agents_by_family.items():
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                edges.append(NetworkEdge(run_id=run_id, source_agent_id=members[i], target_agent_id=members[j], edge_type="family"))
                edges.append(NetworkEdge(run_id=run_id, source_agent_id=members[j], target_agent_id=members[i], edge_type="family"))

    # 3.2 Coworker Edges
    # Group agents by occupation
    agents_by_occupation = {}
    for a in agents:
        # Exclude students, pensioners, children, and homemakers from workplace edges
        if "student" in a.occupation.lower() or "retired" in a.occupation.lower() or "homemaker" in a.occupation.lower() or "student" in a.occupation.lower():
            continue
        agents_by_occupation.setdefault(a.occupation, []).append(a.agent_id)
        
    for occ, members in agents_by_occupation.items():
        if len(members) < 2:
            continue
        for a_id in members:
            # Connect to 1-3 coworkers
            k = min(random.randint(1, 3), len(members) - 1)
            coworkers = random.sample([m for m in members if m != a_id], k)
            for cw in coworkers:
                edges.append(NetworkEdge(run_id=run_id, source_agent_id=a_id, target_agent_id=cw, edge_type="coworker"))

    # 3.3 Union/Cooperative Edges
    agents_by_union = {}
    for a in agents:
        if a.union_id:
            agents_by_union.setdefault(a.union_id, []).append(a.agent_id)
            
    for union, members in agents_by_union.items():
        if len(members) < 2:
            continue
        for a_id in members:
            # Connect to 1-2 union brothers
            k = min(random.randint(1, 2), len(members) - 1)
            union_mates = random.sample([m for m in members if m != a_id], k)
            for um in union_mates:
                edges.append(NetworkEdge(run_id=run_id, source_agent_id=a_id, target_agent_id=um, edge_type="union"))

    # 3.4 Friend Edges (Geographically clustered)
    agents_by_location = {}
    for a in agents:
        agents_by_location.setdefault(a.location, []).append(a.agent_id)
        
    for a in agents:
        # Generate 2 to 4 friends
        num_friends = random.randint(2, 4)
        local_members = agents_by_location[a.location]
        
        for _ in range(num_friends):
            # 80% chance local friend, 20% long-range friend
            if random.random() < 0.8 and len(local_members) > 1:
                friend_id = random.choice([m for m in local_members if m != a.agent_id])
            else:
                friend_id = random.choice([x.agent_id for x in agents if x.agent_id != a.agent_id])
                
            edges.append(NetworkEdge(run_id=run_id, source_agent_id=a.agent_id, target_agent_id=friend_id, edge_type="friend"))

    # Add all edges to session
    for edge in edges:
        db.add(edge)
        
    db.commit()
    print(f"Generated synthetic society of {len(agents)} agents with {len(edges)} social edges successfully.")

    # 4. Seed Day-0 Baseline Hearsay & Direct Memories in ChromaDB Vector Engine
    try:
        from app.core.memory_engine import GraphAwareMemoryEngine
        try:
            from app.main import global_memory_engine
            mem_engine = global_memory_engine
        except Exception:
            mem_engine = GraphAwareMemoryEngine()

        rep_and_sample_agents = [a for a in agents if a.is_representative == 1] or agents[:30]
        agent_by_id = {a.agent_id: a for a in agents}

        # Build adjacency for fast 1-hop neighbor lookup
        neighbors_by_agent = {}
        for edge in edges:
            neighbors_by_agent.setdefault(edge.source_agent_id, []).append((edge.target_agent_id, edge.edge_type))

        for a in rep_and_sample_agents:
            # 1. Direct Observation
            mem_engine.add_memory(
                agent_id=str(a.agent_id),
                origin_agent_id=str(a.agent_id),
                text_content=f"Personal Background: I am {a.name}, a {a.age}-year-old {a.occupation} living in {a.location}. Goals: {a.goals}.",
                provenance="DIRECT_OBSERVATION",
                importance_score=8.5,
                geodesic_distance=0,
                tick_timestamp=0
            )
            mem_engine.add_memory(
                agent_id=str(a.agent_id),
                origin_agent_id=str(a.agent_id),
                text_content=f"Household Financial Reality: Monthly income is ₹{int(a.income):,} with typical living expenses in {a.location}.",
                provenance="DIRECT_OBSERVATION",
                importance_score=7.8,
                geodesic_distance=0,
                tick_timestamp=0
            )

            # 2. 1-2 Initial Neighborhood Hearsay Memories from immediate family or coworkers (d=1)
            agent_edges = neighbors_by_agent.get(a.agent_id, [])
            family_peers = [e for e in agent_edges if e[1] == "family"]
            coworker_peers = [e for e in agent_edges if e[1] == "coworker"]
            other_peers = [e for e in agent_edges if e[1] not in ("family", "coworker")]

            # First hearsay: Family member or peer (d=1)
            target_1_id, rel_1 = family_peers[0] if family_peers else (other_peers[0] if other_peers else (None, "neighbor"))
            target_1_prof = agent_by_id.get(target_1_id) if target_1_id else None
            name_1 = target_1_prof.name if target_1_prof else "Sunita (Family Member)"
            orig_1 = str(target_1_id) if target_1_id else f"family_{a.agent_id}"

            mem_engine.add_memory(
                agent_id=str(a.agent_id),
                origin_agent_id=orig_1,
                text_content=f"{name_1} ({rel_1}) said: 'Household utility bills and grocery prices have been fluctuating; we should manage budgets carefully.'",
                provenance="HEARSAY",
                importance_score=7.0,
                geodesic_distance=1,
                tick_timestamp=0
            )

            # Second hearsay: Coworker or neighborhood peer (d=1)
            target_2_id, rel_2 = coworker_peers[0] if coworker_peers else (other_peers[1] if len(other_peers) > 1 else (None, "coworker"))
            target_2_prof = agent_by_id.get(target_2_id) if target_2_id else None
            name_2 = target_2_prof.name if target_2_prof else "Ramesh (Coworker)"
            orig_2 = str(target_2_id) if target_2_id else f"coworker_{a.agent_id}"

            mem_engine.add_memory(
                agent_id=str(a.agent_id),
                origin_agent_id=orig_2,
                text_content=f"{name_2} ({rel_2}) said: 'Colleagues at work mentioned that upcoming regional policy changes might alter tax slabs and subsidies.'",
                provenance="HEARSAY",
                importance_score=6.8,
                geodesic_distance=1,
                tick_timestamp=0
            )
    except Exception as e:
        print(f"Warning: Failed to seed Day-0 baseline memories in ChromaDB: {e}")
