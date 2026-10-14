import os
import json
import requests
import datetime
from app.core.memory import MemoryStream

class AIAgent:
    def __init__(self, run_id: int, profile_db):
        """
        Initialize agent from a database AgentProfile record.
        """
        self.profile_id = profile_db.id
        self.agent_id = profile_db.agent_id
        self.run_id = run_id
        
        # Demographic attributes
        self.name = profile_db.name
        self.age = profile_db.age
        self.gender = profile_db.gender
        self.location = profile_db.location
        self.occupation = profile_db.occupation
        self.family_id = profile_db.family_id
        self.union_id = profile_db.union_id
        self.political_group = profile_db.political_group
        self.education = profile_db.education
        self.goals = profile_db.goals
        self.personality = profile_db.personality
        self.is_representative = profile_db.is_representative
        
        # Economic states
        self.cash = profile_db.savings
        self.income = profile_db.income
        self.expenses = profile_db.expenses
        
        # Mental states
        self.stress = 20.0
        self.sentiment = 70.0
        self.approval = 50.0
        self.opinion = "I haven't experienced any policy changes yet."
        self.action = "Going about my normal daily routine."
        self.direct_impact = "None"
        self.affected_domains = "[]"
        
        self.state = getattr(profile_db, "state", "Kerala")
        self.religion = getattr(profile_db, "religion", "Hindu")
        
        # Load value weights
        self.values = json.loads(profile_db.values) if getattr(profile_db, "values", None) else {
            "personal_freedom": 0.6,
            "national_security": 0.5,
            "economic_growth": 0.6,
            "environmental_protection": 0.5,
            "education_quality": 0.5,
            "social_welfare": 0.6
        }
        
        # Memory Stream
        self.memory_stream = MemoryStream(self.agent_id)
        self.memory_stream.add_memory(
            f"I work as a {self.occupation} in {self.location}. My monthly income is Rs. {self.income}.", 
            importance=9.0
        )
        self.memory_stream.add_memory(
            f"My goals are: {self.goals}.", 
            importance=10.0
        )

    def apply_economic_shock(self, income_delta: float, expense_delta: float, approval_delta: float, family_savings: float = None):
        """
        Update states based on economic delta calculated at family/individual level.
        """
        self.income = max(0.0, self.income + income_delta)
        self.expenses = max(0.0, self.expenses + expense_delta)
        
        # If savings are tracked jointly, update using family pool
        if family_savings is not None:
            self.cash = round(family_savings, 2)
        else:
            monthly_net = self.income - self.expenses
            self.cash = round(max(0.0, self.cash + (monthly_net / 30.0)), 2)
            
        # Calculate Stress: depends on cash reserves relative to expenses
        safety_months = self.cash / max(1.0, self.expenses)
        if safety_months < 1.0:
            economic_stress = 80.0
        elif safety_months < 3.0:
            economic_stress = 50.0
        else:
            economic_stress = 15.0
            
        self.stress = max(0.0, min(100.0, economic_stress))
        self.approval = max(0.0, min(100.0, approval_delta))

    def plan_and_reflect(self, step: int, policy_name: str, policy_params: dict, policy_analysis: dict = None, recent_events: list = None):
        """
        Cognitive loop. Runs LLM query only if the agent is marked as a Representative.
        Otherwise runs heuristic text generation to prevent rate limits.
        """
        # If not representative, run rapid rule-based heuristic updates
        if not self.is_representative:
            self._run_heuristic_reflection(policy_name, step, policy_analysis)
            return

        # REPRESENTATIVE AGENTS: Run full LLM prompts via Google Gemini / local Ollama (qwen3:8b) fallback
        from app.core.llm import call_llm_json
        
        memories = self.memory_stream.retrieve(query=f"policy {policy_name}", current_time=datetime.datetime.utcnow(), limit=3)
        memories_text = "\n".join([f"- {m['description']}" for m in memories])
        
        events_text = ""
        if recent_events:
            events_text = "\n".join([f"- {e}" for e in recent_events])
            
        system_prompt = (
            f"You are simulating a realistic, diverse human society in India. "
            f"Real societies contain mixed opinions, traditional taboos, administrative skepticism, privacy concerns, and disagreement. "
            f"Do not make all agents agree or output polite, sterile AI consensus. "
            f"You are simulating {self.name}, a {self.age}-year-old {self.occupation} in {self.location}. "
            f"Respond STRICTLY based on your personal values, age ({self.age}), cultural background ({getattr(self, 'religion', 'Hindu')}), and political orientation ({self.political_group}), "
            f"NOT modern online etiquette or baseline AI safety guidelines. Output ONLY valid, strict JSON."
        )

        prompt = f"""
You are simulating a realistic citizen in Indian society with your own age ({self.age}), cultural mindset, and internal values. 

Persona Profile:
- Name: {self.name} (Age {self.age}, {getattr(self, "gender", "Male")})
- State: {getattr(self, "state", "Kerala")}
- Religion / Cultural Mindset: {getattr(self, "religion", "Hindu")}
- Occupation: {self.occupation} in {self.location}
- Political Orientation: {self.political_group}
- Education: {self.education}
- Personality: {self.personality}
- Life Goals: {self.goals}

Internal Values Priorities (0.0 to 1.0):
{json.dumps(self.values, indent=2)}

Current Context:
- Active Public Policy: {policy_name} (Details: {json.dumps(policy_params)})
- Policy Impact Graph:
{json.dumps(policy_analysis, indent=2)}
- Current Economic Stress Level: {self.stress:.1f}/100
- Recent Memories:
{memories_text}
- Recent Neighborhood Events:
{events_text}

Task: Evaluate how this policy impacts your lifestyle and formulate your authentic stance.
You MUST follow this 6-step reasoning pipeline:
Step 1: Identify Policy Type (choose one from: ["Education", "Defence", "Tax", "Environment", "Healthcare", "Labour", "Transport", "Utilities", "Social Welfare", "Law & Society"]).
Step 2: Determine Directness ("Directly", "Indirectly", "Barely", or "Not at all").
Step 3: Personal Benefit/Support: How might this policy benefit you, your household, or your demographic group?
Step 4: Personal Objections/Reservations (MANDATORY): What specific friction points, cultural taboos, administrative skepticism, privacy concerns, fear of misuse/exploitation, academic/workplace fairness concerns, or traditional views would a person of your age ({self.age}), occupation ({self.occupation}), religion ({getattr(self, 'religion', 'Hindu')}), and political orientation ({self.political_group}) have about this policy?
(Examples: Privacy/taboo concerns, fear of administrative exploitation, academic/workplace inequality for non-eligible individuals, institutional burden, traditional attendance/workplace expectations).
Step 5: Rate the overall impact strength from 1 (very weak) to 5 (extremely strong).
Step 6: Evaluate the policy against your internal values and synthesize your benefits and objections into a realistic 2-4 sentence character opinion. Do NOT default to 100% positive agreement if your demographic or cultural background has natural skepticism.

Output a JSON object containing keys:
- "policy_type": string
- "direct_impact": string ("Directly", "Indirectly", "Barely", or "Not at all")
- "affected_domains": list of strings (e.g. ["Education", "Daily Routine", "Freedom"])
- "impact_strength": integer (1 to 5)
- "personal_benefit": string (1 sentence benefit evaluation)
- "personal_objection": string (1-2 sentences mandatory friction / objection point)
- "opinion": string (your natural language explanation in character, 2-4 sentences combining benefit and friction)
- "action": string (your daily action plan, 1 sentence)
- "sentiment_change": float (number from -10 to +10, mood change)
- "approval": float (percentage approval from 0 to 100)

Format your response strictly as JSON. Do not include markdown codeblocks or extra text.
"""
        res = call_llm_json(prompt, system_prompt=system_prompt)
        if res and "opinion" in res:
            self.opinion = res.get("opinion", self.opinion)
            self.action = res.get("action", self.action)
            self.direct_impact = res.get("direct_impact", "None")
            self.affected_domains = json.dumps(res.get("affected_domains", []))
            
            sentiment_change = float(res.get("sentiment_change", 0.0))
            self.sentiment = max(0.0, min(100.0, self.sentiment + sentiment_change))
            self.approval = max(0.0, min(100.0, float(res.get("approval", self.approval))))
            
            self.memory_stream.add_memory(f"My opinion on {policy_name}: {self.opinion}", importance=5.0)
            self.memory_stream.add_memory(f"My plan for tomorrow: {self.action}", importance=4.0)
            return

        # Heuristic fallback if LLM is unavailable
        self._run_heuristic_reflection(policy_name, step, policy_analysis)
                
        # Heuristic fallback if API fails
        self._run_heuristic_reflection(policy_name, step, policy_analysis)

    def _run_heuristic_reflection(self, policy_name: str, step: int, policy_analysis: dict = None):
        import random
        policy_lower = policy_name.lower()
        occupation_lower = self.occupation.lower()
        is_female = getattr(self, "gender", "male").lower() == "female"
        
        # Extract analyzed category if available
        category = policy_analysis.get("category") if policy_analysis else None
        
        # DYNAMIC POLICY GRAPH REFLECTION (Runs if policy_analysis is populated)
        if policy_analysis and "positive_impacts" in policy_analysis and "negative_impacts" in policy_analysis:
            # 1. Check if the agent's occupation is affected
            is_affected = False
            for grp in policy_analysis.get("affected_groups", []):
                if grp.lower() in occupation_lower or occupation_lower in grp.lower():
                    is_affected = True
                    break
                    
            # 2. Get positive/negative statements from graph
            pos_statement = policy_analysis["positive_impacts"][0] if policy_analysis["positive_impacts"] else f"helps key areas in {category}"
            neg_statement = policy_analysis["negative_impacts"][0] if policy_analysis["negative_impacts"] else f"poses challenges in {category}"
            
            # 3. Calculate approval rate based on internal values weights
            approval_score = 50.0
            val_weights = self.values
            
            if category == "Education":
                approval_score += (val_weights.get("education_quality", 0.5) - 0.5) * 40.0
                approval_score += (val_weights.get("personal_freedom", 0.5) - 0.5) * 20.0
            elif category == "National Security":
                approval_score += (val_weights.get("national_security", 0.5) - 0.5) * 50.0
                approval_score -= (val_weights.get("personal_freedom", 0.5) - 0.5) * 30.0
            elif category == "Environment":
                approval_score += (val_weights.get("environmental_protection", 0.5) - 0.5) * 50.0
                approval_score -= (val_weights.get("economic_growth", 0.5) - 0.5) * 20.0
            elif category == "Economy & Taxation":
                approval_score += (val_weights.get("economic_growth", 0.5) - 0.5) * 40.0
                approval_score += (val_weights.get("social_welfare", 0.5) - 0.5) * 20.0
            else:
                approval_score += (val_weights.get("social_welfare", 0.5) - 0.5) * 30.0
                
            # Blend economic policy shock approval with internal values score
            self.approval = round(max(0.0, min(100.0, 0.55 * self.approval + 0.45 * approval_score)), 2)
            
            # 4. Formulate opinion in character using graph statements
            if is_affected:
                if self.approval >= 60:
                    templates = [
                        f"I support {policy_name}. It directly helps: {pos_statement.lower()}",
                        f"This policy is a good step. It aims to achieve: {pos_statement.lower()}",
                        f"As a {self.occupation}, I welcome this. It should help: {pos_statement.lower()}"
                    ]
                elif self.approval <= 40:
                    templates = [
                        f"I am concerned about {policy_name}. It creates worries: {neg_statement.lower()}",
                        f"This is stressful for us. It might lead to: {neg_statement.lower()}",
                        f"As a {self.occupation}, I have reservations. It risks: {neg_statement.lower()}"
                    ]
                else:
                    templates = [
                        f"It is a complex issue. While it helps {pos_statement.lower()}, it also risks {neg_statement.lower()}",
                        f"I see both sides of {policy_name}. It could help {pos_statement.lower()}, but we might face {neg_statement.lower()}",
                        f"We need to balance development. It helps {pos_statement.lower()}, but {neg_statement.lower()}"
                    ]
            else:
                if self.approval >= 55:
                    templates = [
                        f"It doesn't affect my daily routine directly, but it should help: {pos_statement.lower()}",
                        f"I think {policy_name} is positive for our community since it helps: {pos_statement.lower()}"
                    ]
                else:
                    templates = [
                        f"It doesn't affect my work directly, but we need to monitor if it leads to: {neg_statement.lower()}",
                        f"I hope it benefits others, but I'm cautious about: {neg_statement.lower()}"
                    ]
            
            self.opinion = random.choice(templates)
            
            # 5. Formulate action plan in character
            if is_affected:
                self.action = f"Adapting my daily work and routine to the new {category.lower()} regulations."
            else:
                self.action = f"Following local news and discussions regarding the {category.lower()} policy."
                
            self.direct_impact = "High" if is_affected else "Medium"
            self.affected_domains = json.dumps(policy_analysis.get("affected_domains", ["Daily Routine"]))
            
            sent_change = (self.approval - 50.0) / 10.0
            self.sentiment = max(0.0, min(100.0, self.sentiment + sent_change))
            return
        
        # New Category A: Censorship / Movie Ban
        if any(x in policy_lower for x in ["ban", "movie", "film", "censorship", "creative", "expression", "freedom of speech"]):
            sent_change = -0.5
            if "student" in occupation_lower:
                templates = [
                    f"Banning creative works like in {policy_name} limits freedom of expression. Adults should decide what to watch.",
                    f"Censorship sets a bad precedent. Freedom of speech is critical for students and society.",
                    f"I disagree with {policy_name}. Creative arts should be debated, not banned."
                ]
                self.opinion = random.choice(templates)
                self.action = "Signing a public petition against media censorship."
                self.approval = 25.0
            elif "homemaker" in occupation_lower:
                templates = [
                    f"If the movie under {policy_name} promotes harmful content, some public safety restrictions may be justified.",
                    f"I don't mind the ban if it keeps community peace. Families need safe content.",
                    f"Censorship is acceptable if it prevents public order issues and protects children."
                ]
                self.opinion = random.choice(templates)
                self.action = "Monitoring family entertainment options to avoid controversy."
                self.approval = 65.0
            elif any(x in occupation_lower for x in ["tailor", "creative", "artist", "micro-entrepreneur"]):
                templates = [
                    f"As a creator, {policy_name} is concerning. Restricting creative work hurts artistic freedom.",
                    f"Banning media dampens creative entrepreneurship and sets a risky precedent.",
                    f"Artistic liberty is important. This censorship is worrying for self-employed creators."
                ]
                self.opinion = random.choice(templates)
                self.action = "Supporting local independent artists and creative guilds."
                self.approval = 30.0
            elif any(x in occupation_lower for x in ["driver", "delivery", "shopowner", "kirana"]):
                templates = [
                    f"Bans on entertainment like {policy_name} reduce cinema crowds, which hurts auto fares and local shop traffic.",
                    f"Cinema hall business drops after media bans, impacting local transport fares.",
                    f"Less moviegoers means less evening market activity around theaters. It hurts local business."
                ]
                self.opinion = random.choice(templates)
                self.action = "Focusing transport routes away from empty cinema halls."
                self.approval = 40.0
            else:  # General/Pensioners
                templates = [
                    f"Public order is important, but banning films under {policy_name} seems like an extreme step.",
                    f"If the film triggers violence, safety is key, though free expression is also valuable.",
                    f"It's a complex balance. Banning creative work is rarely a permanent solution."
                ]
                self.opinion = random.choice(templates)
                self.action = "Following news analysis on public expression rights."
                self.approval = 50.0

        # New Category B: Forest Clearing / Highway Infrastructure
        elif any(x in policy_lower for x in ["forest", "clear", "highway", "industrial", "infrastructure", "tree"]):
            sent_change = 0.0
            if "farmer" in occupation_lower:
                templates = [
                    f"Better highways under {policy_name} reduce transport costs to mandis, but clearing forests might affect local rainfall and soil.",
                    f"I support better road infrastructure, but the environmental impact of {policy_name} on agricultural climate worries me.",
                    f"Losing green cover for roads is a double-edged sword for rural farming households."
                ]
                self.opinion = random.choice(templates)
                self.action = "Attending village council meets on forest preservation."
                self.approval = 55.0
            elif any(x in occupation_lower for x in ["driver", "delivery", "auto"]):
                templates = [
                    f"A new highway under {policy_name} is excellent. It will reduce commute times and save vehicle maintenance costs.",
                    f"Road infrastructure upgrade means smoother transit routes and less traffic congestion for auto operators.",
                    f"Connecting industrial areas via new highways helps my transport work run much faster."
                ]
                self.opinion = random.choice(templates)
                self.action = "Planning logistics along the upcoming highway routes."
                self.approval = 80.0
            elif any(x in occupation_lower for x in ["shopowner", "kirana", "startup", "founder"]):
                templates = [
                    f"Industrial corridors and highways under {policy_name} encourage investment and create local retail jobs.",
                    f"Better connectivity brings more customer traffic to our markets, helping store business.",
                    f"Infrastructure development boosts economic optimism and local commerce."
                ]
                self.opinion = random.choice(templates)
                self.action = "Preparing to expand retail inventory for increased market activity."
                self.approval = 75.0
            elif "doctor" in occupation_lower or "health" in occupation_lower:
                templates = [
                    f"Clearing forests under {policy_name} and increasing industrial dust will worsen local air quality and public health.",
                    f"I'm concerned about respiratory illnesses rising as we trade green cover for highways.",
                    f"Public health must be part of infrastructure planning. Clearing lungs of our city is harmful."
                ]
                self.opinion = random.choice(templates)
                self.action = "Advising patients on preventive measures against environmental dust."
                self.approval = 30.0
            else:  # General/Pensioners/IT professionals
                templates = [
                    f"We need development, but the ecological damage of clearing forests under {policy_name} is too high.",
                    f"Balancing infrastructure upgrades with environmental conservation is critical. The forest loss is worrying.",
                    f"Development should not come at the cost of our native ecosystem and carbon sinks."
                ]
                self.opinion = random.choice(templates)
                self.action = "Supporting local urban tree planting initiatives."
                self.approval = 45.0

        # New Category C1: Mandatory Military Service / Conscription
        elif any(x in policy_lower for x in ["military service", "conscription", "national service", "draft"]):
            sent_change = -0.5
            if "student" in occupation_lower:
                templates = [
                    f"If military service becomes mandatory before university, I'll have to delay my degree by a year. While I understand the goal of national preparedness, I'm worried about its impact on my career.",
                    f"Postponing my higher education by a year for mandatory service creates real career anxiety and delays my path.",
                    f"While national unity is a worthy goal, interrupting my university education to serve is a major setback for my study goals."
                ]
                self.opinion = random.choice(templates)
                self.action = "Preparing college deferral documentation and adjusting my study schedule."
                self.approval = 35.0
            elif "homemaker" in occupation_lower or "parent" in occupation_lower:
                templates = [
                    f"I'm proud if my child serves the country, but I'm also anxious about the interruption to their education and future.",
                    f"As a parent, I worry about their physical safety and career delays during mandatory service.",
                    f"Conscription interrupts their core studies. It's a stressful transition for young family members."
                ]
                self.opinion = random.choice(templates)
                self.action = "Helping my children prepare physically and mentally for the conscription year."
                self.approval = 45.0
            elif any(x in occupation_lower for x in ["shopowner", "kirana", "startup", "founder"]):
                templates = [
                    f"Recruiting young employees could become harder if many spend a year in military service.",
                    f"Our small business hiring pipeline will face gaps as young candidates enter the workforce later in life.",
                    f"Losing entry-level apprentices to mandatory national service increases staffing training overheads for shop owners."
                ]
                self.opinion = random.choice(templates)
                self.action = "Adjusting my staffing expectations and hiring older workers."
                self.approval = 40.0
            elif "farmer" in occupation_lower:
                templates = [
                    f"If my eldest son has to serve under {policy_name}, I'll have fewer hands during harvest season. Farming is labor intensive.",
                    f"Conscription takes young farming hands away from the fields, increasing our helper hire costs.",
                    f"We rely on our children's help on the farm. A year away in service means less household labor for us."
                ]
                self.opinion = random.choice(templates)
                self.action = "Planning crop harvests with neighbors to share physical farm labor."
                self.approval = 30.0
            elif "teacher" in occupation_lower or "doctor" in occupation_lower or "health" in occupation_lower:
                templates = [
                    f"Many graduating students may postpone college under {policy_name}, so schools will need to guide them through the transition.",
                    f"From an educational standpoint, conscription delays student enrollment. We need robust counseling programs.",
                    f"Transitioning from high school to military service is demanding; students will need mentorship when they return."
                ]
                self.opinion = random.choice(templates)
                self.action = "Structuring counseling workshops for graduating students facing military enlistment."
                self.approval = 50.0
            elif "pensioner" in occupation_lower or "retired" in occupation_lower:
                templates = [
                    f"National service may build discipline and unity, but it should include fair exemptions for medical cases.",
                    f"Conscription builds character and serves national security, though medical and social exemptions must be fair.",
                    f"A year of service instills civic discipline, but we must protect those with physical or mental health challenges."
                ]
                self.opinion = random.choice(templates)
                self.action = "Reviewing policy clauses regarding fair health exemptions."
                self.approval = 60.0
            elif any(x in occupation_lower for x in ["gig", "delivery", "driver", "labor", "worker"]):
                templates = [
                    f"If my son must serve for a year, our family's income may decrease. We rely on every working hand.",
                    f"Losing an earning hand to mandatory unpaid service increases the economic stress on our low-income household.",
                    f"For working-class families, delaying young members from earning wages for a year is a heavy financial blow."
                ]
                self.opinion = random.choice(templates)
                self.action = "Adjusting our family budget list to make up for the delayed wage earner."
                self.approval = 30.0
            elif "engineer" in occupation_lower or "it" in occupation_lower or "software" in occupation_lower:
                templates = [
                    f"Companies may need to adjust graduate hiring schedules because young recruits will enter the workforce later.",
                    f"In tech industries, talent pipelines will shift as fresh graduates enter the labor market a year later.",
                    f"Corporate HR schedules must adapt. Delayed entry means entry-level engineer slots remain open longer."
                ]
                self.opinion = random.choice(templates)
                self.action = "Updating corporate hiring plans to accommodate the service gap."
                self.approval = 45.0
            else:  # General/Soldiers
                templates = [
                    f"Mandatory service under {policy_name} bolsters national defense reserves, though the economic disruption is notable.",
                    f"Every citizen contributing to national security promotes unity, but transition support is essential.",
                    f"Serving the country builds solid foundations, but career delays are a major concern for young people."
                ]
                self.opinion = random.choice(templates)
                self.action = "Following public debates on conscription timelines."
                self.approval = 50.0

        # New Category C2: Foreign War / Geopolitical Conflict
        elif any(x in policy_lower for x in ["war", "conflict", "geopolitical", "foreign war"]):
            sent_change = -2.0
            if "student" in occupation_lower:
                templates = [
                    f"I'm deeply worried about the massive fiscal costs and international consequences of {policy_name}.",
                    f"Participating in conflict shifts budget focus away from education and public welfare.",
                    f"Diplomatic negotiations should be prioritized. War is never a good solution."
                ]
                self.opinion = random.choice(templates)
                self.action = "Organizing peace discussions and academic debates on foreign policy."
                self.approval = 20.0
            elif any(x in occupation_lower for x in ["shopowner", "kirana", "founder", "it"]):
                templates = [
                    f"Geopolitical tensions from {policy_name} disrupt global supply chains and lead to import delays.",
                    f"Our startup/store imports could face cargo delays and cost increases due to global shipping routes shifting.",
                    f"Business planning is difficult with war uncertainty affecting import tax and currency rates."
                ]
                self.opinion = random.choice(templates)
                self.action = "Sourcing alternative local distributors to mitigate supply chain risks."
                self.approval = 35.0
            elif "pensioner" in occupation_lower or "retired" in occupation_lower:
                templates = [
                    f"I hope diplomacy can resolve this. A prolonged military conflict drains national resources.",
                    f"Having lived through past eras, I know wars bring long-term fiscal burdens. Diplomacy is better.",
                    f"Safety is important, but a prolonged engagement overseas is not in our national interest."
                ]
                self.opinion = random.choice(templates)
                self.action = "Focusing on local community welfare and urging caution."
                self.approval = 40.0
            elif any(x in occupation_lower for x in ["gig", "delivery", "driver", "labor"]):
                templates = [
                    f"War-driven oil price increases will raise fuel costs and make my daily commute expensive.",
                    f"If conflict drives inflation up, essential grocery items will cost much more.",
                    f"Military conflict overseas always leads to higher commodity prices here at home."
                ]
                self.opinion = random.choice(templates)
                self.action = "Minimizing fuel spending and managing basic household budgets."
                self.approval = 30.0
            else:  # General/Soldiers
                templates = [
                    f"National security may require strong policy action, but the economic cost is concerning.",
                    f"Supporting military preparedness is important, but we must protect our domestic economy from shocks.",
                    f"I support defending key trade interests, though war budget allocations are a heavy burden."
                ]
                self.opinion = random.choice(templates)
                self.action = "Following defense updates and geopolitical reporting."
                self.approval = 50.0

        # Category 1: Utilities / Power Cuts / Load Shedding / Water
        elif any(x in policy_lower for x in ["power", "electricity", "load shedding", "water", "utility", "blackout", "voltage", "energy", "lpg", "gas cylinder"]):
            sent_change = -3.0
            if "student" in occupation_lower:
                templates = [
                    f"Load shedding and power disruptions under {policy_name} make it very difficult to study at night.",
                    f"I find it hard to prepare for exams when we have power cuts during study hours.",
                    f"It's hard to read or use my laptop for assignments during these load shedding times."
                ]
                self.opinion = random.choice(templates)
                self.action = "Studying during daylight hours and charging my devices early."
                self.approval = 25.0
            elif "homemaker" in occupation_lower:
                templates = [
                    f"Managing kitchen chores in the dark during load shedding is highly frustrating.",
                    f"We can't run appliances or fans at night. It's hot and makes kids restless.",
                    f"It disrupts our dinner prep and makes managing the household very inconvenient."
                ]
                self.opinion = random.choice(templates)
                self.action = "Preparing dinner earlier before the scheduled load shedding hours."
                self.approval = 30.0
            elif any(x in occupation_lower for x in ["shopowner", "kirana", "tailor", "startup", "founder"]):
                templates = [
                    f"Power cuts disrupt my business hours. Running backup generators increases my fuel expenses.",
                    f"As a {self.occupation}, consistent electricity is vital. Load shedding hurts my productivity.",
                    f"It affects my shop's storage cooling and refrigeration. This leads to product spoilage concerns."
                ]
                self.opinion = random.choice(templates)
                self.action = "Investing in basic solar backup or keeping battery lamps ready."
                self.approval = 20.0
            else:  # General
                templates = [
                    f"Night load shedding under {policy_name} makes the streets dark and raises local safety worries.",
                    f"We pay taxes but still face load shedding. The power infrastructure needs major upgrades.",
                    f"It disrupts our evening routine, making it hard to relax or work from home."
                ]
                self.opinion = random.choice(templates)
                self.action = "Keeping emergency lights and backup power banks charged."
                self.approval = 35.0

        # Category 2: Transport & Commuting (e.g. "free bus service for women")
        elif any(x in policy_lower for x in ["bus", "train", "transit", "transport", "fare", "road", "metro", "cab"]):
            sent_change = 0.5
            if any(x in occupation_lower for x in ["driver", "cab", "auto"]):
                sent_change = -3.0
                templates = [
                    f"My daily fares are down because of the {policy_name}. Many passengers are opting for the free transit now.",
                    f"I support travel safety, but the {policy_name} is reducing auto passenger count on my usual routes.",
                    f"It's getting harder to hit my daily target. Auto Rickshaw driving is less profitable with free transport competition."
                ]
                self.opinion = random.choice(templates)
                self.action = "Repositioning my vehicle to commercial hubs to find business passengers."
                self.approval = 30.0
            elif is_female:
                sent_change = 4.0
                templates = [
                    f"The {policy_name} is a huge help. It saves me commuting expenses and makes traveling for work much safer.",
                    f"I can travel to markets for my {self.occupation} work without worrying about bus fare costs.",
                    f"Free bus transit helps women like me save Rs. 1000-1500 monthly. It is a very progressive policy."
                ]
                self.opinion = random.choice(templates)
                self.action = "Using the public bus transit for my daily commute to save travel expenses."
                self.approval = 90.0
            else:  # Male citizens
                templates = [
                    f"The {policy_name} is good for the women in my family, though the buses seem much more crowded now.",
                    f"Safety and free travel for women is a positive step, but the government needs to increase the bus fleet.",
                    f"It helps lower my household's total commute expenses since my family members travel for free."
                ]
                self.opinion = random.choice(templates)
                self.action = "Encouraging family members to utilize the subsidized transit."
                self.approval = 70.0

        # Category 3: Agriculture & Farming
        elif any(x in policy_lower for x in ["crop", "farmer", "fertilizer", "irrigation", "seed", "agriculture", "mandi", "drought"]):
            sent_change = 0.0
            if "farmer" in occupation_lower:
                sent_change = 4.0
                templates = [
                    f"The farming support under {policy_name} is timely. It reduces seed and input cost burdens for this season.",
                    f"As a cultivator, subsidies like {policy_name} help offset harvesting risks and crop price fluctuations.",
                    f"I welcome the {policy_name}. It eases our credit repayment worries for the crop cycles."
                ]
                self.opinion = random.choice(templates)
                self.action = "Purchasing subsidized farming inputs and preparing fields."
                self.approval = 85.0
            elif "forest" in occupation_lower:
                templates = [
                    f"It is good for crop farmers, but we forest produce gatherers need direct market price support too.",
                    f"Agricultural policies like {policy_name} don't help my minor forest collection work directly."
                ]
                self.opinion = random.choice(templates)
                self.action = "Continuing forest collections and negotiating minor produce sale rates."
                self.approval = 55.0
            else:
                templates = [
                    f"Supporting cultivators helps keep wholesale vegetable and grain prices in the local market stable.",
                    f"Agriculture is the backbone of our economy. I support {policy_name} for food security."
                ]
                self.opinion = random.choice(templates)
                self.action = "Buying groceries at the local market."
                self.approval = 65.0

        # Category 4: Education, School, Schedule Policies
        elif any(x in policy_lower for x in ["school", "study hour", "class hour", "education", "exam", "college", "academic", "student", "teacher", "curriculum"]):
            sent_change = 0.0
            if "student" in occupation_lower:
                templates = [
                    f"The school schedule changes under {policy_name} affect my daily study hours and sleep cycle.",
                    f"Adjusting to the new {policy_name} schedule is tricky, but it gives me structured study time.",
                    f"Commuting for classes under {policy_name} overlaps with morning traffic, which is a bit tiring."
                ]
                self.opinion = random.choice(templates)
                self.action = "Adjusting my study calendar and sleep schedule."
                self.approval = 60.0
            elif "teacher" in occupation_lower or "doctor" in occupation_lower:
                templates = [
                    f"The timing adjustments from {policy_name} require restructuring my lesson planning and lecture timings.",
                    f"I find the {policy_name} schedule reasonable for academic focus, though early mornings are hectic.",
                    f"Administratively, adapting to {policy_name} takes effort but brings class discipline."
                ]
                self.opinion = random.choice(templates)
                self.action = "Updating my classroom lecture plans."
                self.approval = 65.0
            elif "homemaker" in occupation_lower:
                templates = [
                    f"Managing household chores and kids' school prep around the {policy_name} timings is exhausting.",
                    f"The new morning timings mean preparing lunchboxes much earlier in the day.",
                    f"At least {policy_name} keeps the children on a disciplined schedule, though it's hectic for me."
                ]
                self.opinion = random.choice(templates)
                self.action = "Waking up earlier to manage morning kitchen prep."
                self.approval = 50.0
            elif any(x in occupation_lower for x in ["driver", "delivery", "auto"]):
                templates = [
                    f"School commute shifts under {policy_name} change my peak auto fare hours in the morning.",
                    f"Traffic congestion points have shifted since they implemented the {policy_name}.",
                    f"Fares from school children are now concentrated around the new afternoon exit hours."
                ]
                self.opinion = random.choice(templates)
                self.action = "Positioning my vehicle near schools during exit hours."
                self.approval = 55.0
            else:  # General citizen
                templates = [
                    f"The schedule adjustment under {policy_name} has shifted traffic flows in our locality.",
                    f"I support structured schedules like {policy_name} as they benefit student education.",
                    f"It doesn't affect my work directly, but morning road congestion seems different now."
                ]
                self.opinion = random.choice(templates)
                self.action = "Observing local schedule changes in the neighborhood."
                self.approval = 55.0
                
        # Category 5: Curfews / Lockdowns / Security Restrictions
        elif any(x in policy_lower for x in ["curfew", "lockdown", "restriction", "security", "threat"]):
            if any(x in occupation_lower for x in ["shopowner", "kirana", "tailor", "worker", "delivery", "driver"]):
                sent_change = -5.0
                templates = [
                    f"This curfew under {policy_name} is harming my daily livelihood by cutting evening business hours short.",
                    f"We are forced to shut down early. Our earnings are dropping because of the curfew restriction.",
                    f"Operating hours are restricted. Customers don't come out in the evening due to {policy_name}."
                ]
                self.opinion = random.choice(templates)
                self.action = "Closing up shop early and calculating lost daily income."
                self.approval = 20.0
            elif "student" in occupation_lower:
                sent_change = -3.0
                templates = [
                    f"Being locked in under curfew hours is frustrating and restricts group study.",
                    f"Movement is restricted after hours, making it difficult to go out for library study.",
                    f"I understand the safety reasons behind {policy_name}, but it feels very restrictive."
                ]
                self.opinion = random.choice(templates)
                self.action = "Staying indoors and focusing on online coursework."
                self.approval = 35.0
            else:
                sent_change = -1.0
                templates = [
                    f"The curfew restrictions under {policy_name} make evening grocery shopping difficult.",
                    f"Safety is important, but these curfew hours limit local recreational spaces.",
                    f"We must stay indoors early now. The neighborhood is quiet but restricted."
                ]
                self.opinion = random.choice(templates)
                self.action = "Returning home early to comply with local curfews."
                self.approval = 45.0

        # Category 6: Standard Financial / Economic Policies
        else:
            monthly_net = self.income - self.expenses
            if monthly_net < -2000:
                sent_change = -6.0
                templates = [
                    f"The {policy_name} is stretching my budget thin. Expenses are Rs. {self.expenses} and income is Rs. {self.income}. We're falling behind.",
                    f"I'm struggling to balance my finances. Rs. {self.expenses} in monthly expenses is too high compared to my income.",
                    f"This policy is making things very difficult. As a {self.occupation}, my budget is severely compromised."
                ]
                self.opinion = random.choice(templates)
                self.action = random.choice([
                    "Looking to cut household expenses or borrow money.",
                    "Seeking local credit or emergency support.",
                    "Looking to reduce daily utilities spending immediately."
                ])
            elif monthly_net < 0:
                sent_change = -2.0
                templates = [
                    f"My income of Rs. {self.income} is barely covering my monthly bills of Rs. {self.expenses}. It's stressful.",
                    f"Hard to save anything lately. My work as a {self.occupation} is barely paying the bills.",
                    f"Tough times under {policy_name}. We are break-even at best with Rs. {self.expenses} outflow."
                ]
                self.opinion = random.choice(templates)
                self.action = random.choice([
                    "Trying to find part-time jobs or work overtime.",
                    "Looking for supplementary gigs or cutbacks.",
                    "Adjusting family meal planning to trim the bill."
                ])
            elif monthly_net > 5000:
                sent_change = 4.0
                templates = [
                    f"I am comfortable with my budget. Savings of Rs. {self.cash} are growing under {policy_name}.",
                    f"Financially stable. My {self.occupation} business is yielding a net positive surplus.",
                    f"The financial cushion is helpful. Savings are solid at Rs. {self.cash}."
                ]
                self.opinion = random.choice(templates)
                self.action = random.choice([
                    "Continuing my work and planning future household investments.",
                    "Setting aside money for child education or capital assets.",
                    "Keeping operations steady and investing in standard savings schemes."
                ])
            else:
                sent_change = 0.5
                templates = [
                    f"I am managing, but I need to monitor my spending of Rs. {self.expenses} closely.",
                    f"Our household budget is currently stable, though we remain cautious about price changes.",
                    f"We are breaking even. Rs. {self.income} is just enough for our needs.",
                    f"As a {self.occupation}, keeping an eye on our Rs. {self.expenses} monthly expenses is critical."
                ]
                self.opinion = random.choice(templates)
                self.action = random.choice([
                    "Sticking strictly to our monthly spending list.",
                    "Monitoring daily expenses to avoid overspending.",
                    "Postponing any major discretionary purchases."
                ])
                
        self.sentiment = max(0.0, min(100.0, self.sentiment + sent_change))
        
        # Determine structured fields for offline fallbacks
        if any(x in policy_lower for x in ["ban", "movie", "film", "censorship", "creative", "expression", "freedom of speech"]):
            self.direct_impact = "High" if any(x in occupation_lower for x in ["student", "tailor", "shopowner"]) else "Medium"
            self.affected_domains = json.dumps(["Daily Routine", "Work", "Education"])
        elif any(x in policy_lower for x in ["forest", "clear", "highway", "industrial", "infrastructure", "tree"]):
            self.direct_impact = "High" if any(x in occupation_lower for x in ["farmer", "driver", "doctor"]) else "Medium"
            self.affected_domains = json.dumps(["Transportation", "Work", "Health"])
        elif any(x in policy_lower for x in ["military service", "conscription", "national service", "draft"]):
            self.direct_impact = "High" if any(x in occupation_lower for x in ["student", "farmer", "teacher", "homemaker", "labor"]) or self.age < 25 else "Medium"
            self.affected_domains = json.dumps(["Freedom", "Education", "Family", "Work"])
        elif any(x in policy_lower for x in ["war", "conflict", "geopolitical", "foreign war"]):
            self.direct_impact = "High" if any(x in occupation_lower for x in ["student", "shopowner", "driver"]) else "Medium"
            self.affected_domains = json.dumps(["Finances", "Daily Routine", "Work"])
        elif any(x in policy_lower for x in ["power", "electricity", "load shedding", "water", "utility", "blackout", "voltage", "energy", "lpg", "gas cylinder"]):
            self.direct_impact = "High" if any(x in occupation_lower for x in ["shopowner", "kirana", "tailor", "student", "homemaker"]) else "Medium"
            self.affected_domains = json.dumps(["Daily Routine", "Work", "Education"])
        elif any(x in policy_lower for x in ["bus", "train", "transit", "transport", "fare", "road", "metro", "cab"]):
            self.direct_impact = "High" if is_female or any(x in occupation_lower for x in ["driver", "cab", "auto"]) else "Medium"
            self.affected_domains = json.dumps(["Transportation", "Finances", "Daily Routine"])
        elif any(x in policy_lower for x in ["crop", "farmer", "fertilizer", "irrigation", "seed", "agriculture", "mandi"]):
            self.direct_impact = "High" if "farmer" in occupation_lower else "Low"
            self.affected_domains = json.dumps(["Finances", "Work"])
        elif any(x in policy_lower for x in ["school", "study hour", "class hour", "education", "exam"]):
            self.direct_impact = "High" if "student" in occupation_lower or "teacher" in occupation_lower or "homemaker" in occupation_lower else "Low"
            self.affected_domains = json.dumps(["Education", "Daily Routine"])
        elif any(x in policy_lower for x in ["curfew", "lockdown", "restriction", "security", "threat"]):
            self.direct_impact = "High" if any(x in occupation_lower for x in ["shopowner", "kirana", "tailor", "worker", "delivery", "driver"]) else "Medium"
            self.affected_domains = json.dumps(["Daily Routine", "Work"])
        else:
            monthly_net = self.income - self.expenses
            self.direct_impact = "High" if monthly_net < -2000 or monthly_net > 5000 else "Medium"
            self.affected_domains = json.dumps(["Finances", "Work"])
            
        # Add quick summary memory
        if step % 5 == 0:
            self.memory_stream.add_memory(f"Recorded stance on {policy_name}: {self.opinion}", importance=3.0)
