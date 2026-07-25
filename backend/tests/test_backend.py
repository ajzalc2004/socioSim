import sys
import os
import datetime

# Add the parent directory to Python path to import app modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.personas import AGENT_PERSONAS
from app.core.memory import MemoryStream
from app.core.policy_engine import PolicyEngine
from app.core.agent import AIAgent

def test_personas_loaded():
    assert len(AGENT_PERSONAS) == 20
    print("[PASS] 20 Primary Representative Personas loaded successfully.")

def test_policy_engine_shocks():
    # Test UBI on farmer profile
    farmer_profile = AGENT_PERSONAS["farmer_rajesh"]
    ubi_params = {"monthly_transfer": 1000.0, "tax_rate_increase": 0.0}
    impact = PolicyEngine.calculate_impacts("Universal Basic Income", ubi_params, farmer_profile)
    
    assert impact["income_delta"] == 1000.0
    assert impact["expense_delta"] == 0.0
    assert impact["approval_delta"] > 50.0  # Farmers should highly approve of UBI cash transfers
    
    # Test freeform custom policy input: "Ban private vehicles in city centers on Sundays"
    driver_profile = AGENT_PERSONAS["autodriver_manpreet"]
    custom_policy = "Ban private vehicles in city centers on Sundays"
    custom_impact = PolicyEngine.calculate_impacts(custom_policy, {"description": custom_policy}, driver_profile)
    assert custom_impact["approval_delta"] < 50.0 or custom_impact["income_delta"] < 0.0

    # Test freeform custom policy input: "Provide ₹2,000 monthly unemployment allowance"
    student_profile = AGENT_PERSONAS["student_ananya"]
    allowance_policy = "Provide ₹2,000 monthly unemployment allowance"
    allowance_impact = PolicyEngine.calculate_impacts(allowance_policy, {"description": allowance_policy, "monthly_transfer": 2000.0}, student_profile)
    assert allowance_impact["income_delta"] == 2000.0
    assert allowance_impact["approval_delta"] > 75.0

    print("[PASS] General Policy Engine interpretation verified across custom policy directives.")

def test_memory_retrieval_formula():
    stream = MemoryStream("test_agent")
    now = datetime.datetime.utcnow()
    
    # Add a few memories with varying parameters
    stream.add_memory("I bought rice from the local shop.", importance=3.0, timestamp=now - datetime.timedelta(hours=5))
    stream.add_memory("The government announced a major new curfew policy today.", importance=8.0, timestamp=now - datetime.timedelta(hours=1))
    stream.add_memory("I had some tea in the morning.", importance=1.0, timestamp=now)
    
    # Query for "curfew"
    results = stream.retrieve("curfew", current_time=now, limit=1)
    
    assert len(results) == 1
    assert "curfew" in results[0]["description"].lower()
    assert results[0]["importance"] == 8.0
    print("[PASS] Stanford-inspired memory stream retrieval verified.")

if __name__ == "__main__":
    print("Running SocioSim Backend Unit Tests...")
    test_personas_loaded()
    test_policy_engine_shocks()
    test_memory_retrieval_formula()
    print("All tests completed successfully!")
