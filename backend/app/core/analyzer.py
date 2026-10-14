import os
import json
import requests
from app.core.llm import call_llm_json

def analyze_policy(policy_name: str, policy_description: str) -> dict:
    """
    General Policy Interpretation Pipeline:
    Invokes LLM (Google Gemini / Local Ollama qwen3:8b) to parse ANY custom policy directive into a 
    structured societal impact graph:
    1. Identifies affected demographic groups & occupations.
    2. Maps impact domains (Finances, Work, Mobility, Health, Education, Safety, Freedom, etc.).
    3. Computes group-level economic and psychological shock vectors.
    4. Pinpoints top affected primary agent personas for Round 1 targeted response.
    """
    prompt = f"""
You are NitiSim's Policy Interpretation Pipeline Agent. Analyze this public policy directive for Indian society:

Policy Name: "{policy_name}"
Policy Details / Context: "{policy_description}"

You must evaluate how this policy impacts different strata of Indian society.

Output a JSON object matching this EXACT schema:
{{
  "category": "string (one of: Economy & Taxation, Agriculture, Education, Environment, Technology, Healthcare, Labour & Employment, Transportation, Housing, Law & Society, National Security, Energy & Utilities, Social Welfare)",
  "affected_groups": ["list of affected occupations/groups, e.g. Students, IT Professionals, Auto Drivers, Kirana Store Owners, Farmers, Daily Wage Workers, Factory Workers, ASHA Workers, HR Managers, Retired Veterans, Artisans"],
  "affected_domains": ["list of affected life areas, e.g. Finances, Daily Routine, Work, Transportation, Education, Health, Freedom, Safety, Environment"],
  "primary_affected_occupations": ["list of occupation keywords hit hardest, e.g. student, autodriver, delivery, worker, farmer, itprof, shopowner, factory_supervisor, asha_worker, hr_manager, veteran_officer, artisan_craft"],
  "group_impacts": {{
    "occupation_keyword": {{
      "severity": "High | Medium | Low | None",
      "nature": "income_loss | income_gain | expense_hike | expense_saving | mobility_restriction | lifestyle_shift | benefit",
      "income_delta_pct": float (-30.0 to +30.0),
      "expense_delta_pct": float (-30.0 to +30.0),
      "sentiment_shift": float (-25.0 to +25.0),
      "approval_baseline": float (0.0 to 100.0)
    }}
  }},
  "positive_impacts": ["2-3 specific positive downstream effects"],
  "negative_impacts": ["2-3 specific negative downstream burdens"],
  "short_term_effects": ["1-2 immediate effects in the first weeks/months"],
  "long_term_effects": ["1-2 structural societal shifts"]
}}

Output ONLY valid JSON. No markdown codeblock syntax, no preamble.
"""

    result = call_llm_json(prompt, system_prompt="You are NitiSim's Policy Interpretation Pipeline Agent.")
    if result and "category" in result and "affected_groups" in result:
        return result

    # DYNAMIC LOCAL HEURISTIC FALLBACK PARSER
    text_lower = (policy_name + " " + policy_description).lower()
    
    category = "Economy & Taxation"
    affected_groups = ["Shopowners", "IT Professionals", "Pensioners", "Daily Wage Workers"]
    affected_domains = ["Finances", "Work"]
    primary_occ = ["shopowner", "itprof", "worker"]
    group_impacts = {}
    
    pos = ["Aims to enhance societal efficiency and public welfare."]
    neg = ["May introduce compliance overheads or cost adjustments."]
    st = ["Initial citizen adaptation to new policy directives."]
    lt = ["Structural alignment in social and economic habits."]

    if any(x in text_lower for x in ["gst", "tax", "luxury", "surcharge", "duty"]):
        category = "Economy & Taxation"
        affected_groups = ["IT Professionals", "Shopowners", "Artisans", "HR Managers", "Startup Founders"]
        affected_domains = ["Finances", "Work", "Freedom"]
        primary_occ = ["itprof", "shopowner", "artisan_craft", "startup"]
        pos = ["Increases state revenue for public infrastructure.", "Discourages conspicuous consumption."]
        neg = ["Raises costs for consumer discretionary goods and services.", "Burdens retail merchants with GST filings."]
        st = ["Consumer spending slows down on non-essential items."]
        lt = ["Shift toward domestic thrift and essential goods investments."]

    elif any(x in text_lower for x in ["vehicle", "car", "transit", "sunday", "traffic", "transport", "ban"]):
        category = "Transportation"
        affected_groups = ["Auto Drivers", "Gig Delivery Workers", "Students", "IT Professionals", "Daily Wage Workers"]
        affected_domains = ["Transportation", "Daily Routine", "Environment", "Freedom"]
        primary_occ = ["autodriver", "delivery", "student", "itprof"]
        pos = ["Significantly reduces urban carbon emissions and noise pollution.", "Promotes public transit and walking."]
        neg = ["Restricts weekend leisure mobility for car owners.", "Affects weekend gig delivery earnings."]
        st = ["High surge in metro and bus ridership on Sundays."]
        lt = ["Accelerated adoption of electric vehicles and pedestrian city zones."]

    elif any(x in text_lower for x in ["unemployment", "allowance", "dole", "ubi", "cash transfer", "benefit", "stipend"]):
        category = "Social Welfare"
        affected_groups = ["Students", "Daily Wage Workers", "Gig Workers", "Homemakers", "Forest Produce Gatherers"]
        affected_domains = ["Finances", "Daily Routine", "Freedom"]
        primary_occ = ["student", "worker", "delivery", "homemaker", "forester"]
        pos = ["Provides baseline financial dignity and safety net for vulnerable youth.", "Boosts micro-spending in rural markets."]
        neg = ["Fiscal burden on state treasury.", "Potential labor market participation drop for low-tier jobs."]
        st = ["Immediate relief for unemployed job-seekers and students."]
        lt = ["Enhanced skill acquisition opportunities and poverty mitigation."]

    elif any(x in text_lower for x in ["military", "conscription", "service", "army", "defence", "agnipath"]):
        category = "National Security"
        affected_groups = ["Students", "Youth", "Retired Veterans", "Teachers", "Parents"]
        affected_domains = ["Freedom", "Safety", "Education", "Daily Routine"]
        primary_occ = ["student", "veteran_officer", "teacher", "worker"]
        pos = ["Instills national discipline, physical fitness, and civic responsibility.", "Strengthens defense reserves."]
        neg = ["Disrupts university education timelines and career planning.", "Causes anxiety among peace-oriented youth."]
        st = ["Young citizens register for military training programs."]
        lt = ["Disciplined workforce with basic emergency response capabilities."]

    elif any(x in text_lower for x in ["electricity", "power", "subsidy", "tariff", "utility"]):
        category = "Energy & Utilities"
        affected_groups = ["Kirana Shopowners", "Factory Supervisors", "Micro-entrepreneurs", "Homemakers", "Tailors"]
        affected_domains = ["Finances", "Work", "Daily Routine"]
        primary_occ = ["shopowner", "factory_supervisor", "tailor", "homemaker"]
        pos = ["Reduces state power utility debt and encourages energy conservation.", "Funds grid modernization."]
        neg = ["Increases monthly utility bills for households and small businesses.", "Raises operational costs for micro-units."]
        st = ["Households reduce air conditioning and heavy appliance usage."]
        lt = ["Widespread shift toward rooftop solar energy installations."]

    elif any(x in text_lower for x in ["four-day", "work week", "weekend", "working hours", "labour"]):
        category = "Labour & Employment"
        affected_groups = ["IT Professionals", "Corporate HR Managers", "Factory Supervisors", "Gig Workers", "Teachers"]
        affected_domains = ["Work", "Daily Routine", "Health", "Finances"]
        primary_occ = ["itprof", "hr_manager", "factory_supervisor", "delivery"]
        pos = ["Improves mental health, reduces burnout, and boosts weekend tourism/leisure.", "Saves workplace energy overheads."]
        neg = ["Requires longer 10-hour working days on active days.", "Challenging for continuous manufacturing factory floors."]
        st = ["Corporate HR teams adjust shift schedules and project timelines."]
        lt = ["Boost in service economy, tourism, and employee satisfaction."]

    return {
        "category": category,
        "affected_groups": affected_groups,
        "affected_domains": affected_domains,
        "primary_affected_occupations": primary_occ,
        "group_impacts": group_impacts,
        "positive_impacts": pos,
        "negative_impacts": neg,
        "short_term_effects": st,
        "long_term_effects": lt
    }

