import sys
import os

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.models import init_db, SessionLocal, SimulationRun, AgentProfile, NetworkEdge, AgentState
from app.core.generator import generate_society
from app.core.simulation import SimulationRunner

def test_society_generation():
    init_db()
    db = SessionLocal()
    
    # Create test run
    run = SimulationRun(
        name="Test 1000-Agent Simulation",
        policy_name="Universal Basic Income",
        policy_params='{"monthly_transfer": 1000.0, "tax_rate_increase": 0.0}'
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    
    print(f"Created Test Simulation Run ID: {run.id}")
    
    # Generate 1000 agents
    generate_society(run.id, db)
    
    # Assertions
    profiles = db.query(AgentProfile).filter(AgentProfile.run_id == run.id).all()
    assert len(profiles) == 1000
    print(f"[PASS] Successfully generated exactly {len(profiles)} agent profiles.")
    
    # Check that core representative agents exist
    reps = db.query(AgentProfile).filter(AgentProfile.run_id == run.id, AgentProfile.is_representative == 1).all()
    assert len(reps) == 20
    print(f"[PASS] Identified {len(reps)} core representative primary agents.")
    
    # Check families
    families_count = len(set([p.family_id for p in profiles]))
    assert families_count > 200
    print(f"[PASS] Grouped agents into {families_count} distinct families.")
    
    # Check social network edges
    edges = db.query(NetworkEdge).filter(NetworkEdge.run_id == run.id).all()
    assert len(edges) > 1000
    print(f"[PASS] Successfully constructed social network with {len(edges)} connection edges.")
    
    # Run 1 simulation step to verify simulation math and state snapshots work
    print("Testing single-day simulation runner step execution...")
    runner = SimulationRunner(db, run.id)
    metrics = runner.run_step(step=1)
    
    assert metrics.approval_rate > 0.0
    states_count = db.query(AgentState).filter(AgentState.run_id == run.id, AgentState.step == 1).count()
    assert states_count == 1000
    print(f"[PASS] Executed step 1 successfully. Saved {states_count} agent state snapshots.")
    
    # Clean up test run
    db.delete(run)
    db.commit()
    db.close()
    print("[PASS] Cleaned up test run database rows.")

if __name__ == "__main__":
    print("Running 1000-Agent Social Simulation Unit Tests...")
    try:
        test_society_generation()
        print("All network simulation unit tests passed successfully!")
    except Exception as e:
        print(f"[FAIL] Network validation tests failed with error: {e}")
        sys.exit(1)
