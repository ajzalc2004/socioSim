import os
import json
import requests

def analyze_policy(policy_name: str, policy_description: str) -> dict:
    """
    Policy Analyzer Agent: Invokes Gemini to convert a raw policy name and description 
    into a structured impact graph. If the API is missing or fails, runs a local fallback.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    
    prompt = f"""
You are a public policy analysis agent. Your task is to analyze the following public policy and output a structured JSON analysis.

Policy Name: {policy_name}
Policy Description: {policy_description}

Please analyze the policy and categorize it under one of these core domains:
- Economy & Taxation
- Agriculture
- Education
- Environment
- Technology
- Healthcare
- Labour
- Transportation
- Housing
- Law & Society
- National Security
- Energy
- Disaster Management
- AI & Robotics
- International Relations

Analyze the policy's downstream effects, trade-offs, and affected groups in the context of Indian society.
Output exactly a JSON object matching this schema:
{{
  "category": "string (one of the 15 domains above)",
  "affected_groups": ["list of affected occupations/groups, e.g. Students, Parents, Farmers, Shopowners, IT Professionals, Pensioners, Gig Workers, Auto Drivers, Doctors"],
  "affected_domains": ["list of affected life areas, e.g. Daily Routine, Finances, Work, Education, Transportation, Health, Freedom, Safety, Environment"],
  "positive_impacts": ["2-3 specific positive downstream effects or benefits"],
  "negative_impacts": ["2-3 specific negative downstream effects, costs, or burdens"],
  "short_term_effects": ["1-2 immediate effects in the first weeks/months"],
  "long_term_effects": ["1-2 structural changes in the future"]
}}

Output ONLY the JSON object. Do not include markdown wraps or extra text.
"""
    
    if api_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
            headers = {"Content-Type": "application/json"}
            data = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json"}
            }
            
            try:
                response = requests.post(url, headers=headers, json=data, timeout=8)
            except requests.exceptions.SSLError:
                import urllib3
                urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
                response = requests.post(url, headers=headers, json=data, timeout=8, verify=False)
                
            if response.status_code == 200:
                resp_json = response.json()
                content = resp_json["candidates"][0]["content"]["parts"][0]["text"].strip()
                return json.loads(content)
        except Exception as e:
            print(f"Policy Analyzer Gemini API failed: {e}. Running local fallback...")
            
    # LOCAL FALLBACK ENGINE: Analyzes policy based on keyword heuristics
    policy_lower = policy_name.lower() + " " + policy_description.lower()
    
    # 1. Categories Mapping
    category = "Economy & Taxation"
    if any(x in policy_lower for x in ["school", "education", "student", "teacher", "exam", "neet", "laptop", "coding", "tutor"]):
        category = "Education"
    elif any(x in policy_lower for x in ["fertilizer", "organic", "farming", "crop", "msp", "stubble", "agriculture", "farmer"]):
        category = "Agriculture"
    elif any(x in policy_lower for x in ["forest", "clear", "tree", "highway", "plastic", "carbon", "smog", "diesel", "ev", "environment", "water ration"]):
        category = "Environment"
    elif any(x in policy_lower for x in ["ai", "clerk", "face recognition", "digital id", "biometric", "social media", "deepfake", "internet shutdown", "technology"]):
        category = "Technology"
    elif any(x in policy_lower for x in ["vaccine", "sugar tax", "junk food", "healthcare", "organ donation", "mental health", "tobacco", "alcohol"]):
        category = "Healthcare"
    elif any(x in policy_lower for x in ["gig", "work-from-home", "wfh", "paternity", "maternity", "pension", "vacation", "labour", "mgnrega"]):
        category = "Labour"
    elif any(x in policy_lower for x in ["bus", "train", "metro", "fare", "toll", "traffic", "transportation", "rickshaw", "auto", "road"]):
        category = "Transportation"
    elif any(x in policy_lower for x in ["rent", "housing", "property tax", "slum", "apartment"]):
        category = "Housing"
    elif any(x in policy_lower for x in ["movie", "film", "ban", "curfew", "lockdown", "protest", "cctv", "hate speech", "privacy"]):
        category = "Law & Society"
    elif any(x in policy_lower for x in ["conscription", "military service", "war", "defence", "cybersecurity", "border", "national security"]):
        category = "National Security"
    elif any(x in policy_lower for x in ["nuclear", "coal", "solar", "tariff", "electricity", "energy", "power"]):
        category = "Energy"
    elif any(x in policy_lower for x in ["lockdown", "drought", "flood", "heatwave", "disaster"]):
        category = "Disaster Management"
    elif any(x in policy_lower for x in ["trade", "sanction", "export", "treaty", "relations"]):
        category = "International Relations"
        
    # 2. General domains and groups based on category
    domains_map = {
        "Economy & Taxation": ["Finances", "Work"],
        "Agriculture": ["Work", "Finances", "Environment"],
        "Education": ["Education", "Daily Routine", "Freedom"],
        "Environment": ["Environment", "Health", "Transportation"],
        "Technology": ["Freedom", "Daily Routine", "Privacy"],
        "Healthcare": ["Health", "Daily Routine", "Finances"],
        "Labour": ["Work", "Finances", "Daily Routine"],
        "Transportation": ["Transportation", "Daily Routine", "Finances"],
        "Housing": ["Finances", "Daily Routine"],
        "Law & Society": ["Freedom", "Safety", "Daily Routine"],
        "National Security": ["Safety", "Freedom", "Finances"],
        "Energy": ["Daily Routine", "Finances", "Work"],
        "Disaster Management": ["Daily Routine", "Safety", "Work"],
        "AI & Robotics": ["Work", "Education", "Freedom"],
        "International Relations": ["Finances", "Work"]
    }
    
    groups_map = {
        "Economy & Taxation": ["Shopowners", "IT Professionals", "Pensioners", "Daily Wage Workers"],
        "Agriculture": ["Farmers", "Daily Wage Workers"],
        "Education": ["Students", "Parents", "Teachers"],
        "Environment": ["Farmers", "Auto Drivers", "Doctors", "Daily Wage Workers"],
        "Technology": ["Students", "Parents", "IT Professionals"],
        "Healthcare": ["Doctors", "Parents", "Pensioners", "Daily Wage Workers"],
        "Labour": ["Daily Wage Workers", "IT Professionals", "Shopowners"],
        "Transportation": ["Auto Drivers", "Daily Wage Workers", "Students", "IT Professionals"],
        "Housing": ["Daily Wage Workers", "Shopowners", "Pensioners"],
        "Law & Society": ["Students", "Parents", "Shopowners", "Daily Wage Workers"],
        "National Security": ["Students", "Pensioners", "IT Professionals"],
        "Energy": ["Shopowners", "Daily Wage Workers", "Students"],
        "Disaster Management": ["Shopowners", "Daily Wage Workers", "Homemakers"],
        "AI & Robotics": ["IT Professionals", "Students", "Teachers"],
        "International Relations": ["Shopowners", "IT Professionals", "Pensioners"]
    }
    
    # 3. Dynamic scenario positive / negative fallback statements
    pos = [f"Aims to improve state-wide standards in {category}."]
    neg = [f"May introduce transition overheads or costs in {category}."]
    st = ["Initial adaptation to the new guidelines."]
    lt = ["Gradual structural alignment in society."]
    
    if category == "Education":
        pos = ["Promotes academic structured learning and student focus.", "Aligns youth skills with modern careers."]
        neg = ["May add academic anxiety or scheduling burdens.", "Strains public school resource capacity."]
        st = ["Students and teachers adjust to new timetable/curriculum changes."]
        lt = ["Long-term shifts in graduate competencies and university enrollment."]
    elif category == "National Security":
        pos = ["Bolsters regional stability and national defense reserves.", "Fosters citizen discipline and unity."]
        neg = ["Delays higher education and career entries for young adults.", "Restricts personal liberties and choice."]
        st = ["Graduating students prepare for enlistment or defense protocols."]
        lt = ["Structured civic resilience and altered entry-level hiring timelines."]
    elif category == "Agriculture":
        pos = ["Secures baseline earnings for farming households.", "Encourages agricultural soil restoration and output quality."]
        neg = ["Increases input costs for small-scale land holders.", "Risks initial crop yield variations."]
        st = ["Farmers apply for state incentives and seeds."]
        lt = ["Stabilized rural economy and modern irrigation practices."]
    elif category == "Technology":
        pos = ["Decreases cybersecurity vulnerabilities and minor exploitation.", "Controls malicious misinformation."]
        neg = ["Raises privacy and digital tracking concerns.", "Burdens tech companies with strict compliance regulations."]
        st = ["Platforms request biometric verification or content checks."]
        lt = ["Enhanced online safety at the cost of personal web anonymity."]
        
    return {
        "category": category,
        "affected_groups": groups_map.get(category, ["Students", "Shopowners", "Daily Wage Workers"]),
        "affected_domains": domains_map.get(category, ["Daily Routine", "Finances"]),
        "positive_impacts": pos,
        "negative_impacts": neg,
        "short_term_effects": st,
        "long_term_effects": lt
    }
