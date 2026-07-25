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
        
        # Check if structured policy analysis graph has group_impacts for this occupation
        if policy_analysis and "group_impacts" in policy_analysis:
            impacts_dict = policy_analysis.get("group_impacts", {})
            # Look for exact or partial occupation match
            matched_occ = None
            for key, val in impacts_dict.items():
                if key.lower() in occupation or occupation in key.lower():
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

        # 1. GST / Taxation on Luxury / Consumption
        if "gst" in full_text or "luxury" in full_text or ("tax" in full_text and "increase" in full_text):
            pct = float(params.get("increase_pct", 10.0))
            if "luxury" in full_text:
                if baseline_income > 60000:
                    # High earners purchase luxury goods; expenses increase
                    expense_delta += (pct / 100.0) * variable_expenses * 0.4
                    approval_delta = max(20.0, 50.0 - pct * 2.0)
                    sentiment_delta = - (pct * 0.5)
                else:
                    # Low/middle earners buying basic goods are unaffected
                    approval_delta = 55.0
                    sentiment_delta = 0.5
            else: # Standard GST increase
                expense_delta += (pct / 100.0) * variable_expenses
                if "shop" in occupation or "kirana" in occupation or "artisan" in occupation:
                    income_delta -= (pct / 100.0) * baseline_income * 0.4
                    approval_delta = max(10.0, 40.0 - pct * 3.0)
                    sentiment_delta = - (pct * 1.5)
                else:
                    approval_delta = max(15.0, 50.0 - pct * 2.0)
                    sentiment_delta = - (pct * 0.8)

        # 2. Vehicle / Traffic Restriction (e.g. Ban private vehicles on Sundays)
        elif "vehicle" in full_text or "private car" in full_text or "city center" in full_text or "traffic" in full_text:
            if "auto" in occupation or "driver" in occupation or "delivery" in occupation:
                # Gig & transport workers adjust shift routing
                income_delta -= 300.0 # slight Sunday gig drop or rerouting cost
                approval_delta = 40.0
                sentiment_delta = -2.0
            elif baseline_income > 50000:
                # Car owners lose Sunday car mobility, but enjoy lower pollution
                approval_delta = 45.0
                sentiment_delta = -3.0
            else:
                # Transit riders, students, homemakers strongly support clean pedestrian streets
                approval_delta = 72.0
                sentiment_delta = 4.0

        # 3. Unemployment Allowance / Cash Transfer / UBI
        elif "unemployment" in full_text or "allowance" in full_text or "ubi" in full_text or "basic income" in full_text or "dole" in full_text:
            transfer = float(params.get("monthly_transfer", 2000.0))
            if baseline_income <= 20000 or "student" in occupation or "worker" in occupation or "delivery" in occupation:
                income_delta += transfer
                approval_delta = min(98.0, 80.0 + (transfer / 500.0))
                sentiment_delta = 8.0
            else:
                tax_contrib = (transfer / 2000.0) * (baseline_income * 0.02)
                expense_delta += tax_contrib
                approval_delta = 52.0
                sentiment_delta = 1.0

        # 4. Compulsory Military Service / Conscription
        elif "military" in full_text or "conscription" in full_text or "army" in full_text:
            if "veteran" in occupation or "officer" in occupation:
                approval_delta = 88.0
                sentiment_delta = 10.0
            elif age < 25 or "student" in occupation:
                # Young adults and students face immediate life path alteration
                approval_delta = 32.0
                sentiment_delta = -12.0
            elif "teacher" in occupation or "doctor" in occupation:
                approval_delta = 62.0
                sentiment_delta = 2.0
            else:
                approval_delta = 55.0
                sentiment_delta = 0.0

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

        # 7. Fuel Subsidy Cut Preset
        elif policy_name == "Fuel Subsidy Reduction":
            pct = float(params.get("reduction_pct", 20.0))
            if "auto" in occupation or "driver" in occupation:
                expense_delta += (pct / 100.0) * 3500.0
                approval_delta = max(5.0, 40.0 - pct)
                sentiment_delta = - (pct / 5.0)
            elif "delivery" in occupation:
                expense_delta += (pct / 100.0) * 2500.0
                approval_delta = max(5.0, 45.0 - pct)
                sentiment_delta = - (pct / 6.0)
            else:
                expense_delta += (pct / 100.0) * 800.0
                approval_delta = 45.0 - (pct / 4.0)
                sentiment_delta = -1.0

        # 8. Curfew Implementation Preset
        elif policy_name == "Curfew Implementation":
            hours = float(params.get("curfew_hours", 6.0))
            if "worker" in occupation or "construction" in occupation:
                income_delta -= (hours / 24.0) * baseline_income * 0.8
                approval_delta = max(5.0, 30.0 - hours * 2.0)
                sentiment_delta = - (hours * 3.0)
            elif "delivery" in occupation or "auto" in occupation or "shop" in occupation:
                income_delta -= (hours / 24.0) * baseline_income * 0.6
                approval_delta = max(5.0, 35.0 - hours * 1.8)
                sentiment_delta = - (hours * 2.5)
            else:
                approval_delta = 50.0 - (hours * 0.5)
                sentiment_delta = - (hours * 0.4)

        # 9. Generic Custom Policy fallback if none of above triggered
        else:
            if "subsidy" in full_text or "free" in full_text or "welfare" in full_text:
                if baseline_income < 20000:
                    income_delta += 1000.0
                    approval_delta = 80.0
                    sentiment_delta = 6.0
                else:
                    approval_delta = 55.0
            elif "ban" in full_text or "restrict" in full_text or "penalty" in full_text:
                approval_delta = 42.0
                sentiment_delta = -3.0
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

