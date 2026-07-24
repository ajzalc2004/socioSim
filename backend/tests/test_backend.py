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
    assert len(AGENT_PERSONAS) == 15
    print("[PASS] Personas loaded successfully.")

def test_policy_engine_shocks():
    # Test UBI on farmer profile
    farmer_profile = AGENT_PERSONAS["farmer_rajesh"]
    ubi_params = {"monthly_transfer": 1000.0, "tax_rate_increase": 0.0}
    impact = PolicyEngine.calculate_impacts("Universal Basic Income", ubi_params, farmer_profile)
    
    assert impact["income_delta"] == 1000.0
    assert impact["expense_delta"] == 0.0
    assert impact["approval_delta"] > 50.0  # Farmers should highly approve of UBI cash transfers
    
    # Test Fuel Subsidy Cut on Auto Driver
    driver_profile = AGENT_PERSONAS["autodriver_manpreet"]
    fuel_params = {"reduction_pct": 20.0}
    fuel_impact = PolicyEngine.calculate_impacts("Fuel Subsidy Reduction", fuel_params, driver_profile)
    
    assert fuel_impact["expense_delta"] > 0.0  # Should cause increase in travel costs
    assert fuel_impact["approval_delta"] < 50.0  # Drivers should oppose fuel price hikes
    print("[PASS] Policy Engine shock math verified.")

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
