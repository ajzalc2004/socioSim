from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import json
import datetime

from app.models import init_db, SessionLocal, SimulationRun, AgentState, AgentInteraction, SocietalMetrics, AgentProfile, NetworkEdge
from app.core.simulation import SimulationRunner

# Initialize database
init_db()

app = FastAPI(title="SocioSim 1000-Agent API", version="2.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Preset Policies
PRESET_POLICIES = [
    {
        "name": "Increase GST on luxury goods by 10%",
        "description": "Impose a 10% Goods and Services Tax surcharge on luxury vehicles, high-end electronics, and premium hospitality services.",
        "params": {
            "description": "Increase GST on luxury goods by 10%",
            "increase_pct": 10.0
        }
    },
    {
        "name": "Ban private vehicles in city centers on Sundays",
        "description": "Restrict private cars and two-wheelers in central commercial wards on Sundays to promote public transit, walking, and reduce urban pollution.",
        "params": {
            "description": "Ban private vehicles in city centers on Sundays"
        }
    },
    {
        "name": "Provide ₹2,000 monthly unemployment allowance",
        "description": "Provide a direct state cash transfer of ₹2,000 per month to registered unemployed youth and low-income job seekers.",
        "params": {
            "description": "Provide ₹2,000 monthly unemployment allowance",
            "monthly_transfer": 2000.0
        }
    },
    {
        "name": "Make military service compulsory",
        "description": "Enforce mandatory 12-month national defense or civil defense service for all citizens graduating from high school or university.",
        "params": {
            "description": "Make military service compulsory"
        }
    },
    {
        "name": "Reduce electricity subsidy by 20%",
        "description": "Reduce state electricity tariff subsidies by 20% to cut state utility debt and encourage commercial power conservation.",
        "params": {
            "description": "Reduce electricity subsidy by 20%",
            "tariff_increase_pct": 20.0
        }
    },
    {
        "name": "Introduce a four-day work week",
        "description": "Implement a mandatory four-day work week (32-40 compressed hours) across corporate offices and industrial white-collar sectors.",
        "params": {
            "description": "Introduce a four-day work week"
        }
    },
    {
        "name": "Universal Basic Income",
        "description": "Provide a flat monthly cash transfer to all citizens, funded by a surcharge on high earners.",
        "params": {
            "monthly_transfer": 1500.0,
            "tax_rate_increase": 5.0
        }
    },
    {
        "name": "Fuel Subsidy Reduction",
        "description": "Reduce government subsidies on petroleum/CNG products to control public deficit.",
        "params": {
            "reduction_pct": 25.0
        }
    },
    {
        "name": "GST Rate Increase",
        "description": "Increase standard Goods and Services Tax (GST) rate on commodities and retail items.",
        "params": {
            "increase_pct": 3.0
        }
    },
    {
        "name": "Electricity Tariff Revision",
        "description": "Revise the electricity utility pricing slab (can be positive for hike, negative for subsidy).",
        "params": {
            "tariff_increase_pct": 20.0
        }
    },
    {
        "name": "Curfew Implementation",
        "description": "Implement restrictions on movement and business operating hours in public areas.",
        "params": {
            "curfew_hours": 8.0
        }
    },
    {
        "name": "Mandatory Paid Parental Leave",
        "description": "Enforce mandatory paid parental leave for both mothers and fathers across all public and corporate sectors.",
        "params": {
            "description": "Enforce mandatory paid parental leave for both mothers and fathers across all sectors."
        }
    },
    {
        "name": "Free Menstrual Hygiene in Schools",
        "description": "Provide free menstrual hygiene products in all public schools and universities.",
        "params": {
            "description": "Provide free menstrual hygiene products in all public schools and universities."
        }
    },
    {
        "name": "Women's Safety Measures",
        "description": "Increase street lighting, CCTV surveillance, and operate women-only public transport buses in all major wards.",
        "params": {
            "description": "Increase street lighting, CCTV surveillance, and operate women-only public transport buses."
        }
    },
    {
        "name": "Ban on Single-Use Plastics",
        "description": "Ban all single-use plastics to decrease carbon footprint, affecting packaging, product manufacturing, and retail packaging costs.",
        "params": {
            "description": "Ban all single-use plastics to decrease carbon footprint, affecting packaging and retail packaging costs."
        }
    },
    {
        "name": "Four-Day Work Week",
        "description": "Implement a mandatory four-day work week for corporate and office employees to improve work-life balance and health.",
        "params": {
            "description": "Implement a mandatory four-day work week for corporate and office employees to improve work-life balance."
        }
    },
    {
        "name": "Mobile Phone Ban in Schools",
        "description": "Ban the use of mobile phones by students inside school and college classrooms to minimize academic distraction.",
        "params": {
            "description": "Ban the use of mobile phones by students inside school and college classrooms."
        }
    },
    {
        "name": "Gig Worker Protections",
        "description": "Enforce minimum wage, medical insurance, and sick leave benefits for all delivery and gig transport workers.",
        "params": {
            "description": "Enforce minimum wage, medical insurance, and sick leave benefits for all delivery and gig transport workers."
        }
    },
    {
        "name": "Universal Health Insurance",
        "description": "Provide government-funded health insurance covering basic medical costs for all low-income and middle-income families.",
        "params": {
            "description": "Provide government-funded health insurance covering basic medical costs for all low-income and middle-income families."
        }
    },
    {
        "name": "Controversial Movie Ban",
        "description": "Ban a controversial film to prevent public order issues, affecting artistic freedom and local cinema attendance.",
        "params": {
            "description": "Ban a controversial film to prevent public order issues, affecting artistic freedom and local cinema attendance."
        }
    },
    {
        "name": "Forest Clearing for Highway",
        "description": "Clear a forest area to build a major highway corridor to reduce transport times, affecting air quality and agricultural soil.",
        "params": {
            "description": "Clear a forest area to build a major highway corridor to reduce transport times, affecting air quality and agricultural soil."
        }
    },
    {
        "name": "Foreign Conflict Participation",
        "description": "Participate in or support a foreign geopolitical war, affecting oil prices, inflation, and trade imports.",
        "params": {
            "description": "Participate in or support a foreign geopolitical war, affecting oil prices, inflation, and trade imports."
        }
    },
    {
        "name": "Custom Policy",
        "description": "Formulate a custom policy directive. Describe the policy guidelines, target demographics, and funding, and the AI engine will parse the custom shock multipliers.",
        "params": {
            "description": "Enter custom policy description..."
        }
    }
]

@app.get("/api/policies")
def get_policies():
    return PRESET_POLICIES

@app.get("/api/policy-library")
def get_policy_library():
    from app.core.policy_library import POLICY_LIBRARY
    return POLICY_LIBRARY

@app.get("/api/simulations")
def list_simulations(db: Session = Depends(get_db)):
    runs = db.query(SimulationRun).order_by(SimulationRun.created_at.desc()).all()
    result = []
    for r in runs:
        max_step = db.query(AgentState.step).filter(AgentState.run_id == r.id).order_by(AgentState.step.desc()).first()
        steps = max_step[0] if max_step else 0
        result.append({
            "id": r.id,
            "name": r.name,
            "policy_name": r.policy_name,
            "policy_params": json.loads(r.policy_params),
            "policy_analysis": json.loads(r.policy_analysis) if r.policy_analysis else None,
            "status": r.status,
            "created_at": r.created_at,
            "steps": steps
        })
    return result

from pydantic import BaseModel
class SimulationCreate(BaseModel):
    name: str
    policy_name: str
    policy_params: dict

@app.post("/api/simulations")
def create_simulation(req: SimulationCreate, db: Session = Depends(get_db)):
    # 1. Extract policy description
    policy_desc = ""
    if req.policy_name == "Custom Policy":
        policy_desc = req.policy_params.get("description", "")
    else:
        preset = next((p for p in PRESET_POLICIES if p["name"] == req.policy_name), None)
        if preset:
            policy_desc = preset["description"]
            
    # 2. Run Policy Analyzer Agent to build the structured impact graph
    from app.core.analyzer import analyze_policy
    analysis = analyze_policy(req.policy_name, policy_desc)
    
    # 3. Save simulation run record with the analysis graph
    run = SimulationRun(
        name=req.name,
        policy_name=req.policy_name,
        policy_params=json.dumps(req.policy_params),
        policy_analysis=json.dumps(analysis),
        status="running"
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    
    # Initialize simulation runner (this triggers procedural generation of 1000 agents)
    runner = SimulationRunner(db, run.id)
    runner.run_step(step=0)
    
    return {"id": run.id, "name": run.name, "status": run.status}

@app.post("/api/simulations/{run_id}/step")
def advance_simulation(run_id: int, db: Session = Depends(get_db)):
    run = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Simulation run not found")
        
    max_step = db.query(AgentState.step).filter(AgentState.run_id == run_id).order_by(AgentState.step.desc()).first()
    next_step = (max_step[0] + 1) if max_step else 0
    
    runner = SimulationRunner(db, run_id)
    metrics = runner.run_step(next_step)
    
    return {
        "step": next_step,
        "metrics": {
            "approval_rate": metrics.approval_rate,
            "compliance_rate": metrics.compliance_rate,
            "satisfaction_index": metrics.satisfaction_index,
            "economic_stress": metrics.economic_stress,
            "protest_likelihood": metrics.protest_likelihood,
            "social_trust": metrics.social_trust,
            "unrest_index": metrics.unrest_index
        }
    }

class CrisisCreate(BaseModel):
    crisis_type: str
    description: str

@app.post("/api/simulations/{run_id}/crisis")
def inject_crisis_event(run_id: int, req: CrisisCreate, db: Session = Depends(get_db)):
    run = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Simulation run not found")
        
    # Get current step
    max_step = db.query(AgentState.step).filter(AgentState.run_id == run_id).order_by(AgentState.step.desc()).first()
    step = max_step[0] if max_step else 0
    
    runner = SimulationRunner(db, run_id)
    metrics = runner.inject_crisis(step, req.crisis_type, req.description)
    
    return {
        "step": step,
        "metrics": {
            "approval_rate": metrics.approval_rate,
            "compliance_rate": metrics.compliance_rate,
            "satisfaction_index": metrics.satisfaction_index,
            "economic_stress": metrics.economic_stress,
            "protest_likelihood": metrics.protest_likelihood,
            "social_trust": metrics.social_trust,
            "unrest_index": metrics.unrest_index
        }
    }

@app.post("/api/simulations/{run_id}/reset")
def reset_simulation_run(run_id: int, db: Session = Depends(get_db)):
    run = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Simulation run not found")
        
    # Delete all snapshots, metrics, interactions, and crises beyond step 0
    db.query(AgentState).filter(AgentState.run_id == run_id, AgentState.step > 0).delete()
    db.query(AgentInteraction).filter(AgentInteraction.run_id == run_id, AgentInteraction.step > 0).delete()
    db.query(SocietalMetrics).filter(SocietalMetrics.run_id == run_id, SocietalMetrics.step > 0).delete()
    
    from app.models import CrisisEvent
    db.query(CrisisEvent).filter(CrisisEvent.run_id == run_id, CrisisEvent.step > 0).delete()
    
    # Reset status
    run.status = "running"
    db.commit()
    
    return {"message": f"Successfully reset simulation run {run_id} to Day 0 baseline."}

@app.get("/api/simulations/{run_id}/metrics")
def get_metrics_timeline(run_id: int, db: Session = Depends(get_db)):
    metrics = db.query(SocietalMetrics).filter(SocietalMetrics.run_id == run_id).order_by(SocietalMetrics.step.asc()).all()
    return [{
        "step": m.step,
        "approval_rate": m.approval_rate,
        "compliance_rate": m.compliance_rate,
        "satisfaction_index": m.satisfaction_index,
        "economic_stress": m.economic_stress,
        "protest_likelihood": m.protest_likelihood,
        "social_trust": m.social_trust,
        "unrest_index": m.unrest_index
    } for m in metrics]

@app.get("/api/simulations/{run_id}/agents")
def get_agents_states(
    run_id: int, 
    step: int = Query(None), 
    representative_only: bool = Query(False),
    db: Session = Depends(get_db)
):
    if step is None:
        max_step = db.query(AgentState.step).filter(AgentState.run_id == run_id).order_by(AgentState.step.desc()).first()
        step = max_step[0] if max_step else 0
        
    query = db.query(AgentState).filter(AgentState.run_id == run_id, AgentState.step == step)
    
    if representative_only:
        # Load representative agent IDs from profile records
        rep_ids = [p.agent_id for p in db.query(AgentProfile.agent_id).filter(AgentProfile.run_id == run_id, AgentProfile.is_representative == 1).all()]
        query = query.filter(AgentState.agent_id.in_(rep_ids))
        
    states = query.all()
    
    result = []
    for s in states:
        profile = db.query(AgentProfile).filter(AgentProfile.run_id == run_id, AgentProfile.agent_id == s.agent_id).first()
        result.append({
            "agent_id": s.agent_id,
            "name": s.name,
            "occupation": s.occupation,
            "gender": profile.gender if profile else "Unknown",
            "age": profile.age if profile else 0,
            "location": profile.location if profile else "Unknown",
            "income": s.income,
            "expenses": s.expenses,
            "cash": s.cash,
            "stress": s.stress,
            "sentiment": s.sentiment,
            "approval": s.approval,
            "opinion": s.opinion,
            "action": s.action,
            "direct_impact": s.direct_impact or "None",
            "affected_domains": json.loads(s.affected_domains) if s.affected_domains else [],
            "values": json.loads(profile.values) if (profile and profile.values) else {},
            "state": profile.state if profile else "Unknown",
            "religion": profile.religion if profile else "Unknown",
            "is_representative": profile.is_representative if profile else 0
        })
    return result

@app.get("/api/simulations/{run_id}/agent/{agent_id}")
def get_agent_history(run_id: int, agent_id: str, db: Session = Depends(get_db)):
    states = db.query(AgentState).filter(
        AgentState.run_id == run_id, AgentState.agent_id == agent_id
    ).order_by(AgentState.step.asc()).all()
    
    if not states:
        raise HTTPException(status_code=404, detail="Agent history not found")
        
    timeline = [{
        "step": s.step,
        "income": s.income,
        "expenses": s.expenses,
        "cash": s.cash,
        "stress": s.stress,
        "sentiment": s.sentiment,
        "approval": s.approval,
        "opinion": s.opinion,
        "action": s.action,
        "direct_impact": s.direct_impact or "None",
        "affected_domains": json.loads(s.affected_domains) if s.affected_domains else []
    } for s in states]
    
    profile = db.query(AgentProfile).filter(AgentProfile.run_id == run_id, AgentProfile.agent_id == agent_id).first()
    
    profile_dict = {
        "agent_id": profile.agent_id,
        "name": profile.name,
        "age": profile.age,
        "gender": profile.gender,
        "location": profile.location,
        "occupation": profile.occupation,
        "family_id": profile.family_id,
        "union_id": profile.union_id,
        "political_group": profile.political_group,
        "education": profile.education,
        "goals": profile.goals,
        "personality": profile.personality,
        "values": json.loads(profile.values) if (profile and profile.values) else {},
        "state": profile.state if profile else "Unknown",
        "religion": profile.religion if profile else "Unknown",
        "is_representative": profile.is_representative
    } if profile else {}
    
    return {
        "profile": profile_dict,
        "timeline": timeline
    }

@app.get("/api/simulations/{run_id}/agent/{agent_id}/ego")
def get_agent_ego_network(run_id: int, agent_id: str, db: Session = Depends(get_db)):
    """
    Returns the localized ego-network of a specific agent (direct connections and nodes details).
    """
    # 1. Fetch source agent profile and latest state
    profile = db.query(AgentProfile).filter(AgentProfile.run_id == run_id, AgentProfile.agent_id == agent_id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Agent profile not found")
        
    max_step = db.query(AgentState.step).filter(AgentState.run_id == run_id).order_by(AgentState.step.desc()).first()
    step = max_step[0] if max_step else 0
    
    state = db.query(AgentState).filter(AgentState.run_id == run_id, AgentState.agent_id == agent_id, AgentState.step == step).first()
    
    ego_node = {
        "id": agent_id,
        "name": profile.name,
        "occupation": profile.occupation,
        "stress": state.stress if state else 20.0,
        "approval": state.approval if state else 50.0,
        "is_representative": profile.is_representative
    }
    
    # 2. Get direct edges
    edges = db.query(NetworkEdge).filter(
        NetworkEdge.run_id == run_id, 
        (NetworkEdge.source_agent_id == agent_id) | (NetworkEdge.target_agent_id == agent_id)
    ).all()
    
    neighbor_ids = set()
    edge_list = []
    
    for e in edges:
        n_id = e.target_agent_id if e.source_agent_id == agent_id else e.source_agent_id
        neighbor_ids.add(n_id)
        edge_list.append({
            "source": e.source_agent_id,
            "target": e.target_agent_id,
            "type": e.edge_type
        })
        
    # 3. Get neighbor nodes profiles and state details
    neighbors_profiles = db.query(AgentProfile).filter(AgentProfile.run_id == run_id, AgentProfile.agent_id.in_(list(neighbor_ids))).all()
    neighbors_states = db.query(AgentState).filter(AgentState.run_id == run_id, AgentState.step == step, AgentState.agent_id.in_(list(neighbor_ids))).all()
    
    state_map = {s.agent_id: s for s in neighbors_states}
    neighbor_nodes = []
    
    for p in neighbors_profiles:
        s = state_map.get(p.agent_id)
        neighbor_nodes.append({
            "id": p.agent_id,
            "name": p.name,
            "occupation": p.occupation,
            "stress": s.stress if s else 20.0,
            "approval": s.approval if s else 50.0,
            "is_representative": p.is_representative
        })
        
    return {
        "ego": ego_node,
        "nodes": [ego_node] + neighbor_nodes,
        "edges": edge_list
    }

@app.get("/api/simulations/{run_id}/interactions")
def get_interactions(run_id: int, step: int = Query(None), db: Session = Depends(get_db)):
    query = db.query(AgentInteraction).filter(AgentInteraction.run_id == run_id)
    if step is not None:
        query = query.filter(AgentInteraction.step == step)
    interactions = query.order_by(AgentInteraction.step.desc()).all()
    
    return [{
        "step": i.step,
        "agent_id_1": i.agent_id_1,
        "agent_id_2": i.agent_id_2,
        "agent_name_1": i.agent_name_1,
        "agent_name_2": i.agent_name_2,
        "dialogue": i.dialogue,
        "sentiment_shift_1": i.sentiment_shift_1,
        "sentiment_shift_2": i.sentiment_shift_2
    } for i in interactions]

@app.get("/api/simulations/{run_id}/compare/{other_run_id}")
def compare_runs(run_id: int, other_run_id: int, db: Session = Depends(get_db)):
    run1 = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
    run2 = db.query(SimulationRun).filter(SimulationRun.id == other_run_id).first()
    
    if not run1 or not run2:
        raise HTTPException(status_code=404, detail="One or both simulation runs not found")
        
    metrics1 = db.query(SocietalMetrics).filter(SocietalMetrics.run_id == run_id).order_by(SocietalMetrics.step.asc()).all()
    metrics2 = db.query(SocietalMetrics).filter(SocietalMetrics.run_id == other_run_id).order_by(SocietalMetrics.step.asc()).all()
    
    return {
        "run1": {
            "id": run1.id,
            "name": run1.name,
            "policy_name": run1.policy_name,
            "metrics": [{
                "step": m.step,
                "approval_rate": m.approval_rate,
                "compliance_rate": m.compliance_rate,
                "satisfaction_index": m.satisfaction_index,
                "economic_stress": m.economic_stress,
                "protest_likelihood": m.protest_likelihood,
                "social_trust": m.social_trust,
                "unrest_index": m.unrest_index
            } for m in metrics1]
        },
        "run2": {
            "id": run2.id,
            "name": run2.name,
            "policy_name": run2.policy_name,
            "metrics": [{
                "step": m.step,
                "approval_rate": m.approval_rate,
                "compliance_rate": m.compliance_rate,
                "satisfaction_index": m.satisfaction_index,
                "economic_stress": m.economic_stress,
                "protest_likelihood": m.protest_likelihood,
                "social_trust": m.social_trust,
                "unrest_index": m.unrest_index
            } for m in metrics2]
        }
    }
