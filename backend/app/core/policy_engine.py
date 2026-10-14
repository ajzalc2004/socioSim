import os
import json
import requests

class PolicyEngine:
    @staticmethod
    def calculate_impacts(policy_name: str, params: dict, agent_profile: dict, policy_analysis: dict = None) -> dict:
        """
        General Policy Interpretation Engine:
        Evaluates dynamic economic shocks (income delta, expense delta, sentiment shift, approval)
        for any citizen profile against ANY custom or preset public policy directive.
        """
        income_delta = 0.0
        expense_delta = 0.0
        sentiment_delta = 0.0
        approval_delta = 50.0  # Default neutral stance (0-100 scale)
        
        # Extract agent profile attributes
        occupation = agent_profile.get("occupation", "").lower()
        baseline_income = float(agent_profile.get("income", 0.0))
        baseline_expenses = float(agent_profile.get("expenses", 0.0))
        fixed_expenses = float(agent_profile.get("fixed_expenses", baseline_expenses * 0.6))
        variable_expenses = float(agent_profile.get("variable_expenses", baseline_expenses * 0.4))
        age = int(agent_profile.get("age", 35))

        description = params.get("description", "") or policy_name
        full_text = (policy_name + " " + description).lower()
        
        # 0. Check if structured policy analysis graph has group_impacts for this occupation
        if policy_analysis and "group_impacts" in policy_analysis:
            impacts_dict = policy_analysis.get("group_impacts", {})
            matched_occ = None
            for key, val in impacts_dict.items():
                k_low = key.lower()
                if k_low in occupation or occupation in k_low or \
                   ("farmer" in k_low and "farmer" in occupation) or \
                   ("worker" in k_low and "worker" in occupation) or \
                   ("driver" in k_low and "driver" in occupation) or \
                   ("student" in k_low and "student" in occupation) or \
                   ("it" in k_low and ("it" in occupation or "software" in occupation)):
                    matched_occ = val
                    break
            
            if matched_occ:
                inc_pct = float(matched_occ.get("income_delta_pct", 0.0))
                exp_pct = float(matched_occ.get("expense_delta_pct", 0.0))
                income_delta = (inc_pct / 100.0) * baseline_income
                expense_delta = (exp_pct / 100.0) * variable_expenses
                sentiment_delta = float(matched_occ.get("sentiment_shift", 0.0))
                approval_delta = float(matched_occ.get("approval_baseline", 50.0))
                return {
                    "income_delta": round(income_delta, 2),
                    "expense_delta": round(expense_delta, 2),
                    "sentiment_delta": round(sentiment_delta, 2),
                    "approval_delta": round(max(0.0, min(100.0, approval_delta)), 2)
                }

        # DYNAMIC GENERAL POLICY INTERPRETATION ENGINE

        # 1. Foreign Conflict / War / Geopolitical Defence
        if any(w in full_text for w in ["conflict", "war", "geopolitical", "foreign", "military", "conscription", "army", "defence"]):
            if "veteran" in occupation or "officer" in occupation:
                approval_delta = 85.0
                sentiment_delta = 8.0
            elif "auto" in occupation or "driver" in occupation or "delivery" in occupation or "worker" in occupation:
                # Fuel & food price inflation hits transport & daily wage workers hard
                expense_delta += 1500.0
                approval_delta = 28.0
                sentiment_delta = -6.0
            elif "farmer" in occupation:
                # Diesel and fertilizer import costs rise
                expense_delta += 1200.0
                approval_delta = 30.0
                sentiment_delta = -5.0
            elif "student" in occupation or age < 25:
                # Anti-war sentiment and career distraction
                approval_delta = 32.0
                sentiment_delta = -7.0
            elif "doctor" in occupation or "teacher" in occupation:
                approval_delta = 48.0
                sentiment_delta = -1.0
            elif "it" in occupation or "hr" in occupation or "startup" in occupation:
                approval_delta = 54.0
                sentiment_delta = 0.0
            else:
                approval_delta = 40.0
                sentiment_delta = -3.0

        # 2. GST / Taxation on Luxury / Consumption
        elif "gst" in full_text or "luxury" in full_text or ("tax" in full_text and "increase" in full_text):
            pct = float(params.get("increase_pct", 10.0))
            if "luxury" in full_text:
                if baseline_income > 60000:
                    expense_delta += (pct / 100.0) * variable_expenses * 0.4
                    approval_delta = max(20.0, 50.0 - pct * 2.0)
                    sentiment_delta = - (pct * 0.5)
                else:
                    approval_delta = 62.0
                    sentiment_delta = 1.0
            else:
                expense_delta += (pct / 100.0) * variable_expenses
                if "shop" in occupation or "kirana" in occupation or "artisan" in occupation:
                    income_delta -= (pct / 100.0) * baseline_income * 0.4
                    approval_delta = max(10.0, 40.0 - pct * 3.0)
                    sentiment_delta = - (pct * 1.5)
                else:
                    approval_delta = max(15.0, 50.0 - pct * 2.0)
                    sentiment_delta = - (pct * 0.8)

        # 3. Vehicle / Traffic Restriction
        elif "vehicle" in full_text or "private car" in full_text or "city center" in full_text or "traffic" in full_text:
            if "auto" in occupation or "driver" in occupation or "delivery" in occupation:
                income_delta -= 300.0
                approval_delta = 38.0
                sentiment_delta = -2.0
            elif baseline_income > 50000:
                approval_delta = 45.0
                sentiment_delta = -3.0
            else:
                approval_delta = 74.0
                sentiment_delta = 4.0

        # 4. Unemployment Allowance / Cash Transfer / UBI / Welfare
        elif any(w in full_text for w in ["unemployment", "allowance", "ubi", "basic income", "dole", "cash transfer", "welfare"]):
            transfer = float(params.get("monthly_transfer", 2000.0))
            if baseline_income <= 20000 or "student" in occupation or "worker" in occupation or "delivery" in occupation:
                income_delta += transfer
                approval_delta = min(98.0, 82.0 + (transfer / 500.0))
                sentiment_delta = 8.0
            else:
                tax_contrib = (transfer / 2000.0) * (baseline_income * 0.02)
                expense_delta += tax_contrib
                approval_delta = 54.0
                sentiment_delta = 1.0

        # 5. Electricity Subsidy Reduction / Utility Tariff Hike
        elif "electricity" in full_text or "power" in full_text or "utility" in full_text or "tariff" in full_text:
            pct = float(params.get("tariff_increase_pct", 20.0))
            if "shop" in occupation or "kirana" in occupation:
                power_cost = 3000.0
            elif "factory" in occupation or "supervisor" in occupation:
                power_cost = 4500.0
            elif "tailor" in occupation or "artisan" in occupation:
                power_cost = 1500.0
            elif "startup" in occupation:
                power_cost = 8000.0
            else:
                power_cost = 900.0
            
            expense_delta += (pct / 100.0) * power_cost
            approval_delta = max(10.0, 50.0 - pct * 1.2)
            sentiment_delta = - (pct / 4.0)

        # 6. Four-Day Work Week / Work Hour Reforms
        elif "four-day" in full_text or "work week" in full_text or "4-day" in full_text:
            if "it" in occupation or "hr" in occupation or "office" in occupation or "engineer" in occupation:
                approval_delta = 88.0
                sentiment_delta = 14.0
            elif "factory" in occupation or "supervisor" in occupation:
                approval_delta = 65.0
                sentiment_delta = 4.0
            elif "delivery" in occupation or "worker" in occupation or "driver" in occupation:
                approval_delta = 50.0
                sentiment_delta = 1.0
            else:
                approval_delta = 68.0
                sentiment_delta = 5.0

        # 7. Healthcare / Hygiene / Women's Safety / Parental Leave
        elif any(w in full_text for w in ["health", "hygiene", "women", "safety", "parental", "leave", "insurance"]):
            if "homemaker" in occupation or "student" in occupation or "asha" in occupation or "teacher" in occupation or "doctor" in occupation:
                approval_delta = 86.0
                sentiment_delta = 10.0
            else:
                approval_delta = 72.0
                sentiment_delta = 5.0

        # 8. Environment / Plastic Ban / Forest Clearing
        elif any(w in full_text for w in ["plastic", "forest", "highway", "environment", "carbon"]):
            if "forest" in full_text or "clearing" in full_text:
                if "farmer" in occupation or "forester" in occupation or "student" in occupation:
                    approval_delta = 25.0
                    sentiment_delta = -8.0
                else:
                    approval_delta = 55.0
            else: # Plastic Ban
                if "shop" in occupation or "kirana" in occupation or "artisan" in occupation:
                    expense_delta += 800.0
                    approval_delta = 38.0
                    sentiment_delta = -3.0
                else:
                    approval_delta = 80.0
                    sentiment_delta = 6.0

        # 9. Curfew / Restrictions
        elif "curfew" in full_text or "lockdown" in full_text:
            hours = float(params.get("curfew_hours", 6.0))
            if "worker" in occupation or "construction" in occupation or "delivery" in occupation or "auto" in occupation:
                income_delta -= (hours / 24.0) * baseline_income * 0.7
                approval_delta = max(5.0, 30.0 - hours * 2.0)
                sentiment_delta = - (hours * 3.0)
            else:
                approval_delta = 45.0 - (hours * 0.5)
                sentiment_delta = - (hours * 0.4)

        # 10. Generic Custom Policy fallback
        else:
            if "subsidy" in full_text or "free" in full_text or "welfare" in full_text:
                if baseline_income < 20000:
                    income_delta += 1000.0
                    approval_delta = 80.0
                    sentiment_delta = 6.0
                else:
                    approval_delta = 58.0
            elif "ban" in full_text or "restrict" in full_text or "penalty" in full_text:
                approval_delta = 38.0
                sentiment_delta = -4.0
            else:
                approval_delta = 50.0

        # Ensure values stay bounded cleanly
        approval_delta = max(0.0, min(100.0, approval_delta))
        return {
            "income_delta": round(income_delta, 2),
            "expense_delta": round(expense_delta, 2),
            "sentiment_delta": round(sentiment_delta, 2),
            "approval_delta": round(approval_delta, 2)
        }


