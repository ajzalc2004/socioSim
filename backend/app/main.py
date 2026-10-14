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
    
    # Load profile map to attach occupation if missing in dialogue text
    profiles = db.query(AgentProfile).filter(AgentProfile.run_id == run_id).all()
    prof_map = {p.agent_id: p for p in profiles}
    
    result = []
    for i in interactions:
        dlg = i.dialogue or ""
        p1 = prof_map.get(i.agent_id_1)
        p2 = prof_map.get(i.agent_id_2)
        
        if p1 and p1.name in dlg and f"{p1.name} ({p1.occupation})" not in dlg:
            dlg = dlg.replace(p1.name, f"{p1.name} ({p1.occupation})")
        if p2 and p2.name in dlg and f"{p2.name} ({p2.occupation})" not in dlg:
            dlg = dlg.replace(p2.name, f"{p2.name} ({p2.occupation})")
            
        result.append({
            "step": i.step,
            "agent_id_1": i.agent_id_1,
            "agent_id_2": i.agent_id_2,
            "agent_name_1": i.agent_name_1,
            "agent_name_2": i.agent_name_2,
            "agent_occ_1": p1.occupation if p1 else "",
            "agent_occ_2": p2.occupation if p2 else "",
            "dialogue": dlg,
            "sentiment_shift_1": i.sentiment_shift_1,
            "sentiment_shift_2": i.sentiment_shift_2
        })
    return result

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

from pydantic import BaseModel
from typing import Optional

class AgentDialogueRequest(BaseModel):
    agent_id: str
    run_id: Optional[int] = None

@app.get("/api/simulations/graph/3d")
@app.get("/api/simulations/{run_id}/graph/3d")
def get_3d_graph(run_id: Optional[int] = None, db: Session = Depends(get_db)):
    """
    Returns GPU-accelerated 3D Force-Directed Network Graph payload for 1,000 agents.
    """
    run = None
    if run_id is not None:
        run = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
    
    if not run:
        run = db.query(SimulationRun).order_by(SimulationRun.id.desc()).first()
        if not run:
            raise HTTPException(status_code=404, detail="No active simulation run found")
        run_id = run.id

    profiles = db.query(AgentProfile).filter(AgentProfile.run_id == run_id).all()
    if not profiles:
        raise HTTPException(status_code=404, detail=f"No agent profiles found for run_id {run_id}")

    max_step_res = db.query(AgentState.step).filter(AgentState.run_id == run_id).order_by(AgentState.step.desc()).first()
    max_step = max_step_res[0] if max_step_res else 0

    states = db.query(AgentState).filter(AgentState.run_id == run_id, AgentState.step == max_step).all()
    state_map = {s.agent_id: s for s in states}

    edges = db.query(NetworkEdge).filter(NetworkEdge.run_id == run_id).all()

    # Calculate degrees
    degrees = {}
    links = []
    for e in edges:
        s_id = str(e.source_agent_id)
        t_id = str(e.target_agent_id)
        degrees[s_id] = degrees.get(s_id, 0) + 1
        degrees[t_id] = degrees.get(t_id, 0) + 1
        links.append({"source": s_id, "target": t_id, "type": e.edge_type})

    nodes = []
    for p in profiles:
        a_id = str(p.agent_id)
        st = state_map.get(p.agent_id)
        appr = st.approval if st else 50.0
        stress_val = st.stress if st else 20.0

        if appr >= 75.0:
            stance = "STRONG_SUPPORT"
            color = "#00ff88"
        elif appr >= 55.0:
            stance = "LEAN_SUPPORT"
            color = "#70e000"
        elif appr >= 45.0:
            stance = "NEUTRAL"
            color = "#ffd60a"
        elif appr >= 25.0:
            stance = "LEAN_OPPOSE"
            color = "#ff7b00"
        else:
            stance = "STRONG_OPPOSE"
            color = "#d00000"

        deg = degrees.get(a_id, 0)
        node_val = round(1.0 + (deg * 0.4), 2)

        age = p.age
        if age <= 30:
            cohort = "Youth (18-30)"
        elif age <= 55:
            cohort = "Middle-aged (31-55)"
        else:
            cohort = "Senior (56+)"

        inc_val = p.income if hasattr(p, 'income') and p.income else 25000
        anxiety = min(100, max(0, int(stress_val)))

        nodes.append({
            "id": a_id,
            "name": f"Agent {a_id} ({p.name} - {p.occupation})",
            "val": node_val,
            "color": color,
            "demographics": {
                "age": age,
                "cohort": cohort,
                "occupation": p.occupation,
                "income": f"₹{int(inc_val):,}/mo",
                "stance": stance,
                "anxiety_score": anxiety
            }
        })

    return {
        "run_id": run.id,
        "policy_name": run.policy_name,
        "nodes": nodes,
        "links": links
    }

@app.post("/api/simulations/agent-dialogue/3d")
def get_3d_agent_dialogue(req: AgentDialogueRequest, db: Session = Depends(get_db)):
    """
    Generates persona-grounded first-person explanation when an agent is clicked in the 3D Graph.
    Uses local Ollama qwen3:8b or LLM provider with Prompt 2 specification.
    """
    run_id = req.run_id
    run = None
    if run_id is not None:
        run = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()

    if not run:
        run = db.query(SimulationRun).order_by(SimulationRun.id.desc()).first()
        if not run:
            raise HTTPException(status_code=404, detail="No active simulation run found")
        run_id = run.id

    policy_name = run.policy_name
    policy_params = json.loads(run.policy_params) if run.policy_params else {}
    policy_desc = policy_params.get("description", policy_name)

    agent_id_str = str(req.agent_id).strip()
    p = db.query(AgentProfile).filter(AgentProfile.run_id == run_id, AgentProfile.agent_id == agent_id_str).first()
    if not p and not agent_id_str.startswith("agent_"):
        p = db.query(AgentProfile).filter(AgentProfile.run_id == run_id, AgentProfile.agent_id == f"agent_{agent_id_str}").first()
    if not p and agent_id_str.startswith("agent_"):
        p = db.query(AgentProfile).filter(AgentProfile.run_id == run_id, AgentProfile.agent_id == agent_id_str.replace("agent_", "")).first()
    if not p:
        try:
            num = int(agent_id_str.replace("agent_", ""))
            p = db.query(AgentProfile).filter(AgentProfile.run_id == run_id).offset(max(0, num - 1)).first()
        except ValueError:
            pass

    if not p:
        raise HTTPException(status_code=404, detail=f"Agent {req.agent_id} not found")

    max_step_res = db.query(AgentState.step).filter(AgentState.run_id == run_id).order_by(AgentState.step.desc()).first()
    max_step = max_step_res[0] if max_step_res else 0

    target_ids = [p.agent_id, agent_id_str]
    st = db.query(AgentState).filter(
        AgentState.run_id == run_id,
        AgentState.agent_id.in_(target_ids),
        AgentState.step == max_step
    ).first()
    if not st:
        st = db.query(AgentState).filter(
            AgentState.run_id == run_id,
            AgentState.agent_id.in_(target_ids)
        ).order_by(AgentState.step.desc()).first()

    appr = st.approval if st else 50.0
    stress_val = st.stress if st else 20.0
    stored_opinion = st.opinion if st and st.opinion else f"I am evaluating the impact of {policy_name} on my household."

    if appr >= 75.0:
        stance = "STRONG_SUPPORT"
        color_name = "Vibrant Green"
    elif appr >= 55.0:
        stance = "LEAN_SUPPORT"
        color_name = "Lime Green"
    elif appr >= 45.0:
        stance = "NEUTRAL"
        color_name = "Gold Yellow"
    elif appr >= 25.0:
        stance = "LEAN_OPPOSE"
        color_name = "Orange"
    else:
        stance = "STRONG_OPPOSE"
        color_name = "Crimson Red"

    # Get edge connections
    edges = db.query(NetworkEdge).filter(
        NetworkEdge.run_id == run_id,
        (NetworkEdge.source_agent_id.in_(target_ids)) | (NetworkEdge.target_agent_id.in_(target_ids))
    ).all()
    degree = len(edges)

    neighbor_ids = [e.target_agent_id if e.source_agent_id in target_ids else e.source_agent_id for e in edges]
    neighbor_profiles = db.query(AgentProfile).filter(
        AgentProfile.run_id == run_id,
        AgentProfile.agent_id.in_(neighbor_ids)
    ).all() if neighbor_ids else []

    neighbor_states = db.query(AgentState).filter(
        AgentState.run_id == run_id,
        AgentState.step == max_step,
        AgentState.agent_id.in_(neighbor_ids)
    ).all() if neighbor_ids else []

    prof_map = {np.agent_id: np for np in neighbor_profiles}
    state_map = {ns.agent_id: ns for ns in neighbor_states}

    n_support = sum(1 for s in neighbor_states if s.approval >= 55.0)
    n_oppose = sum(1 for s in neighbor_states if s.approval < 45.0)
    n_neutral = len(neighbor_states) - n_support - n_oppose

    neighbor_summary = f"{n_support} supportive, {n_oppose} opposing, {n_neutral} neutral peers"

    # Build structured relations list for frontend
    relations = []
    for e in edges:
        other_id = e.target_agent_id if e.source_agent_id in target_ids else e.source_agent_id
        other_prof = prof_map.get(other_id)
        other_st = state_map.get(other_id)
        appr_val = other_st.approval if other_st else 50.0

        if appr_val >= 75.0:
            n_stance = "STRONG_SUPPORT"
            n_color = "#00ff88"
        elif appr_val >= 55.0:
            n_stance = "LEAN_SUPPORT"
            n_color = "#70e000"
        elif appr_val >= 45.0:
            n_stance = "NEUTRAL"
            n_color = "#ffd60a"
        elif appr_val >= 25.0:
            n_stance = "LEAN_OPPOSE"
            n_color = "#ff7b00"
        else:
            n_stance = "STRONG_OPPOSE"
            n_color = "#d00000"

        relations.append({
            "target_id": str(other_id),
            "name": other_prof.name if other_prof else f"Agent {other_id}",
            "occupation": other_prof.occupation if other_prof else "Citizen",
            "edge_type": e.edge_type,
            "stance": n_stance,
            "color": n_color
        })

    expenses = p.expenses if hasattr(p, 'expenses') and p.expenses else p.income * 0.7
    savings = p.savings if hasattr(p, 'savings') and p.savings else p.income * 3
    liquidity_months = round(savings / max(1.0, expenses), 1)
    anxiety_score = min(100, max(0, int(stress_val)))

    prompt_text = f"""You are Agent #{p.agent_id} ({p.name}), a {p.age}-year-old {p.occupation} living in {p.location}.
The active simulation policy is: "{policy_name}" (Context: "{policy_desc}").

### YOUR PROFILE & STANCE
- Monthly Income: ₹{int(p.income):,}/mo | Financial Buffer: {liquidity_months} months
- Current Stance in Graph: {stance} ({color_name}) | Anxiety Score: {anxiety_score}/100
- Persona Reflection: "{stored_opinion}"
- Local Network Cluster: Connected to {degree} peers ({neighbor_summary}).

### TASK
Speak directly to the evaluator in authentic first-person character.
Explain in 2-3 concise, realistic sentences:
1. Why you take this exact stance ({stance}) regarding "{policy_name}".
2. How your daily work budget or conversations with your network peers ({neighbor_summary}) influenced your reasoning.

Do NOT use corporate jargon or AI pleasantries. Speak strictly with the authentic voice of a {p.occupation}."""

    dialogue = ""
    try:
        from app.core.llm import call_llm
        dialogue = call_llm(
            prompt_text,
            system_prompt=f"Speak strictly in 2-3 authentic, realistic sentences in character as {p.name}, a {p.occupation} in India."
        )
    except Exception as e:
        print(f"[3D DIALOGUE WARNING] call_llm call failed: {e}")

    # Fallback to authentic persona-grounded narrative if LLM returned empty or timed out
    if not dialogue or not dialogue.strip():
        financial_impact = "tighten our daily household budget" if appr < 50 else "help ease our household financial pressure"
        convo_mention = f"Speaking with my {degree} peers ({neighbor_summary}) makes it clear" if degree > 0 else "Looking at our monthly numbers,"
        if stored_opinion and len(stored_opinion) > 15 and "evaluating the impact" not in stored_opinion.lower():
            dialogue = f"As a {p.occupation} earning ₹{int(p.income):,}/month, my stance on '{policy_name}' is {stance.replace('_', ' ')}. {convo_mention} that this policy will {financial_impact}. {stored_opinion}"
        else:
            dialogue = f"As a {p.occupation} earning ₹{int(p.income):,}/month in {p.location}, I stand in {stance.replace('_', ' ')} regarding '{policy_name}'. {convo_mention} the monthly expense impact on our family budget of ₹{int(expenses):,} makes this a critical issue for my household."

    dialogue = dialogue.strip().strip('"').strip("'").strip()

    return {
        "agent_id": str(p.agent_id),
        "name": p.name,
        "occupation": p.occupation,
        "stance": stance,
        "color_name": color_name,
        "anxiety_score": anxiety_score,
        "dialogue": dialogue,
        "policy_name": policy_name,
        "relations": relations
    }


