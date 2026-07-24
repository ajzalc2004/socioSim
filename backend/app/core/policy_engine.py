import os
import json
import requests

class PolicyEngine:
    @staticmethod
    def calculate_impacts(policy_name: str, params: dict, agent_profile: dict) -> dict:
        """
        Calculate the economic shock of a policy on an agent's income and expenses.
        Returns a dict: {
            "income_delta": float,
            "expense_delta": float,
            "sentiment_delta": float,
            "approval_delta": float
        }
        """
        income_delta = 0.0
        expense_delta = 0.0
        sentiment_delta = 0.0
        approval_delta = 50.0  # Starts neutral (0-100 scale)
        
        # Extract variables for convenience
        occupation = agent_profile.get("occupation", "").lower()
        baseline_income = agent_profile.get("income", 0.0)
        baseline_expenses = agent_profile.get("expenses", 0.0)
        fixed_expenses = agent_profile.get("fixed_expenses", 0.0)
        variable_expenses = agent_profile.get("variable_expenses", 0.0)
        savings = agent_profile.get("savings", 0.0)
        
        if policy_name == "Universal Basic Income":
            monthly_transfer = float(params.get("monthly_transfer", 1000.0))
            tax_rate_increase = float(params.get("tax_rate_increase", 0.0))  # in %
            
            # Everyone gets UBI
            income_delta += monthly_transfer
            
            # Tax rate increase affects higher earners
            if baseline_income > 30000:
                tax_hit = (tax_rate_increase / 100.0) * baseline_income
                expense_delta += tax_hit
                
            # Approval calculation: poor agents love it; rich agents calculate net benefit
            net_benefit = monthly_transfer - expense_delta
            if baseline_income <= 15000:
                approval_delta = 85.0 + (monthly_transfer / 500.0)
                sentiment_delta = 10.0 + (monthly_transfer / 1000.0)
            else:
                if net_benefit > 0:
                    approval_delta = 60.0 + (net_benefit / 1000.0)
                    sentiment_delta = 2.0
                else:
                    approval_delta = 35.0 + (net_benefit / 500.0)
                    sentiment_delta = -5.0

        elif policy_name == "Fuel Subsidy Reduction":
            reduction_pct = float(params.get("reduction_pct", 20.0))  # in %
            
            # Fuel affects transport costs
            # Auto drivers and delivery agents are hit hardest
            if "auto rickshaw" in occupation or "auto driver" in occupation:
                expense_delta += (reduction_pct / 100.0) * 3500.0  # heavily relies on CNG
                approval_delta = max(5.0, 40.0 - reduction_pct)
                sentiment_delta = - (reduction_pct / 5.0)
            elif "delivery" in occupation or "gig worker" in occupation:
                expense_delta += (reduction_pct / 100.0) * 2500.0  # petrol cost
                approval_delta = max(5.0, 45.0 - reduction_pct)
                sentiment_delta = - (reduction_pct / 6.0)
            elif baseline_income > 50000:  # has private car
                expense_delta += (reduction_pct / 100.0) * 1500.0
                approval_delta = 50.0 - (reduction_pct / 4.0)
                sentiment_delta = -1.0
            else:  # uses public transit
                expense_delta += (reduction_pct / 100.0) * 300.0
                approval_delta = 50.0 - (reduction_pct / 5.0)
                sentiment_delta = -0.5
                
        elif policy_name == "GST Rate Increase":
            increase_pct = float(params.get("increase_pct", 5.0))  # in %
            
            # GST increases all variable expenses
            expense_delta += (increase_pct / 100.0) * variable_expenses
            
            # Small business owners get a double hit: wholesale prices rise, demand drops
            if "kirana" in occupation or "shop" in occupation:
                income_loss = (increase_pct / 100.0) * baseline_income * 0.5
                income_delta -= income_loss
                approval_delta = max(10.0, 40.0 - (increase_pct * 3.0))
                sentiment_delta = - (increase_pct * 1.5)
            else:
                approval_delta = max(15.0, 50.0 - (increase_pct * 2.0))
                sentiment_delta = - (increase_pct * 0.8)

        elif policy_name == "Electricity Tariff Revision":
            tariff_increase_pct = float(params.get("tariff_increase_pct", 15.0))  # in % (can be negative for subsidy)
            
            # Electricity is part of fixed costs
            # Heavily affects micro entrepreneurs (tailors, startup office space, shop owners)
            if "tailor" in occupation or "micro-entrepreneur" in occupation:
                electricity_share = 1500.0
            elif "kirana" in occupation or "shop" in occupation:
                electricity_share = 3000.0  # fridges, lights
            elif "startup" in occupation or "founder" in occupation:
                electricity_share = 10000.0  # servers, AC
            else:
                electricity_share = 800.0  # typical household
                
            expense_delta += (tariff_increase_pct / 100.0) * electricity_share
            
            # Approval calculation
            if tariff_increase_pct < 0:  # subsidy
                approval_delta = min(95.0, 55.0 - (tariff_increase_pct * 1.2))
                sentiment_delta = - (tariff_increase_pct / 10.0)
            else:  # tax/increase
                approval_delta = max(10.0, 50.0 - (tariff_increase_pct * 0.8))
                sentiment_delta = - (tariff_increase_pct / 8.0)

        elif policy_name == "Curfew Implementation":
            curfew_hours = float(params.get("curfew_hours", 6.0))  # hours restricted per day
            
            # Restricts work and travel
            # Gig workers, daily wage workers, shop owners lose earnings
            if "daily wage" in occupation or "construction" in occupation or "worker" in occupation:
                income_loss = (curfew_hours / 24.0) * baseline_income * 0.8
                income_delta -= income_loss
                approval_delta = max(5.0, 30.0 - (curfew_hours * 2.0))
                sentiment_delta = - (curfew_hours * 3.0)
            elif "delivery" in occupation or "auto" in occupation or "kirana" in occupation or "shop" in occupation:
                income_loss = (curfew_hours / 24.0) * baseline_income * 0.6
                income_delta -= income_loss
                approval_delta = max(5.0, 35.0 - (curfew_hours * 1.8))
                sentiment_delta = - (curfew_hours * 2.5)
            elif "student" in occupation:
                approval_delta = max(15.0, 45.0 - (curfew_hours * 1.5))
                sentiment_delta = - (curfew_hours * 1.5)
            else:  # salaried workers can work from home or have fixed wages
                approval_delta = 50.0 - (curfew_hours * 0.5)
                sentiment_delta = - (curfew_hours * 0.4)
                
        else:  # Custom Policy and all other custom scenario presets
            description = params.get("description", "") or policy_name
            api_key = os.getenv("GEMINI_API_KEY")
            is_representative = agent_profile.get("is_representative", 0)
            if api_key and is_representative == 1:
                prompt = f"""
Analyze this custom public policy directive in India: '{description}'.
Determine the monthly economic and mental shocks it triggers for this specific citizen profile:
- Name: {agent_profile.get("name")}
- Occupation: {agent_profile.get("occupation")}
- Monthly Income: Rs. {baseline_income}
- Monthly Expenses: Rs. {baseline_expenses}

Output a JSON object containing keys:
- "income_delta": float (monthly income change, positive/negative Rs)
- "expense_delta": float (monthly expense change, positive/negative Rs)
- "sentiment_delta": float (sentiment shift from -20 to +20)
- "approval_delta": float (policy approval rating from 0 to 100)

Format your response strictly as JSON. No extra text or markdown formatting.
"""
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
                        res = json.loads(response.json()["candidates"][0]["content"]["parts"][0]["text"].strip())
                        return {
                            "income_delta": float(res.get("income_delta", 0.0)),
                            "expense_delta": float(res.get("expense_delta", 0.0)),
                            "sentiment_delta": float(res.get("sentiment_delta", 0.0)),
                            "approval_delta": float(res.get("approval_delta", 50.0))
                        }
                except Exception as e:
                    print(f"DEBUG custom policy shock API error: {e}")

            # Local keyword parsing fallback for Custom Policy
            desc_lower = description.lower()
            if any(x in desc_lower for x in ["subsidy", "free", "gift", "welfare", "transfer"]):
                if baseline_income < 15000:
                    income_delta = 1000.0
                    approval_delta = 80.0
                    sentiment_delta = 5.0
                else:
                    approval_delta = 55.0
            elif any(x in desc_lower for x in ["tax", "surcharge", "duty", "gst"]):
                if baseline_income > 40000:
                    expense_delta = baseline_income * 0.05
                    approval_delta = 30.0
                    sentiment_delta = -4.0
                else:
                    approval_delta = 45.0
            else:
                approval_delta = 50.0
                
        # Ensure values don't go out of logical bounds
        approval_delta = max(0.0, min(100.0, approval_delta))
        return {
            "income_delta": round(income_delta, 2),
            "expense_delta": round(expense_delta, 2),
            "sentiment_delta": round(sentiment_delta, 2),
            "approval_delta": round(approval_delta, 2)
        }
