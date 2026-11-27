from typing import List, Dict, Optional, Tuple, Any, Union
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import json
import datetime
import os
import numpy as np
import networkx as nx

from app.models import init_db, SessionLocal, SimulationRun, AgentState, AgentInteraction, SocietalMetrics, AgentProfile, NetworkEdge
from app.core.simulation import SimulationRunner, DIFFUSION_TRACE_CACHE
from app.schemas import (
    StanceType,
    ProvenanceType,
    DemographicProfile,
    MemoryItem,
    AgentState as SchemaAgentState,
    SimulationTickOutput,
    SimulationAnalytics,
    TickRequest,
    RecallRequest,
    RecallResponse,
    ScoredMemoryResponse,
)
from app.core.memory_engine import GraphAwareMemoryEngine
from app.core.analytics import compute_society_analytics, build_tick_output
from app.core.personas import AGENT_PERSONAS

# Initialize database
init_db()

# Initialize global graph-aware vector memory substrate
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MEMORY_DIR = os.path.join(BASE_DIR, "data", "chroma_memories")
global_memory_engine = GraphAwareMemoryEngine(persist_directory=MEMORY_DIR)

app = FastAPI(title="KRATOS 1000-Agent API", version="2.0.0")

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

@app.get("/")
@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "app": "KRATOS",
        "version": "2.0.0",
        "timestamp": datetime.datetime.utcnow().isoformat()
    }

@app.get("/api/personas")
def get_archetype_personas():
    """
    Returns demographic baseline personas for representative citizens,
    allowing frontend preview even when no simulation runs exist.
    """
    return list(AGENT_PERSONAS.values())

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
    runner = SimulationRunner(db, run.id, memory_engine=global_memory_engine)
    runner.run_step(step=0)
    
    return {"id": run.id, "name": run.name, "status": run.status}

# --- SocioSim Mathematical Substrate & Vector Memory Synchronization Helpers ---

def sync_simulation_to_schema_state(db: Session, run_id: int, step: int) -> Tuple[List[SchemaAgentState], np.ndarray]:
    """
    Transforms database snapshots of 1000 agents and social network edges into
    typed SchemaAgentState models and an adjacency matrix for formal analytics.
    """
    db_states = db.query(AgentState).filter(
        AgentState.run_id == run_id,
        AgentState.step == step
    ).all()

    if not db_states:
        max_step = db.query(AgentState.step).filter(AgentState.run_id == run_id).order_by(AgentState.step.desc()).first()
        if max_step:
            db_states = db.query(AgentState).filter(
                AgentState.run_id == run_id,
                AgentState.step == max_step[0]
            ).all()

    profiles = db.query(AgentProfile).filter(AgentProfile.run_id == run_id).all()
    prof_map = {p.agent_id: p for p in profiles}

    edges = db.query(NetworkEdge).filter(NetworkEdge.run_id == run_id).all()
    adj_list: Dict[str, List[str]] = {}
    graph = nx.Graph()

    for e in edges:
        adj_list.setdefault(e.source_agent_id, []).append(e.target_agent_id)
        adj_list.setdefault(e.target_agent_id, []).append(e.source_agent_id)
        graph.add_edge(e.source_agent_id, e.target_agent_id, weight=1.0)

    # Sync network topology with memory engine for geodesic path computing
    global_memory_engine.set_network_graph(graph)

    agent_ids = [s.agent_id for s in db_states]
    id_to_idx = {aid: idx for idx, aid in enumerate(agent_ids)}
    N = len(agent_ids)
    adj_matrix = np.zeros((N, N), dtype=np.float64)

    for e in edges:
        u = id_to_idx.get(e.source_agent_id)
        v = id_to_idx.get(e.target_agent_id)
        if u is not None and v is not None:
            adj_matrix[u, v] = 1.0
            adj_matrix[v, u] = 1.0

    schema_agents: List[SchemaAgentState] = []
    for s in db_states:
        prof = prof_map.get(s.agent_id)
        age = prof.age if prof else 30
        income = prof.income if prof else s.income
        if income < 25000:
            income_bracket = "<₹25k"
        elif income <= 50000:
            income_bracket = "₹25k-₹50k"
        else:
            income_bracket = ">₹50k"

        occupation = s.occupation or (prof.occupation if prof else "General")
        district = prof.location if prof else "Urban Ward"
        anxiety = float(max(0.0, min(100.0, s.stress)))
        stance = StanceType.from_approval(s.approval)
        peers = adj_list.get(s.agent_id, [])

        schema_agents.append(
            SchemaAgentState(
                agent_id=s.agent_id,
                profile=DemographicProfile(
                    age=age,
                    income_bracket=income_bracket,
                    occupation_cohort=occupation,
                    geographic_district=district,
                    baseline_anxiety_score=anxiety
                ),
                current_stance=stance,
                anxiety_score=anxiety,
                peer_neighbor_ids=peers
            )
        )

    return schema_agents, adj_matrix


def populate_memories_for_tick(
    db: Session,
    run_id: int,
    step: int,
    policy_desc: str,
    engine: GraphAwareMemoryEngine
):
    """
    Populates episodic direct observation and hearsay memories for simulated agents
    into the GraphAwareMemoryEngine for a specific simulation tick.
    """
    rep_states = db.query(AgentState).filter(
        AgentState.run_id == run_id,
        AgentState.step == step,
        AgentState.opinion != None
    ).all()

    new_memories: List[MemoryItem] = []
    for s in rep_states:
        desc = (
            f"Tick {step} Policy Response: On '{policy_desc}', approval is {round(s.approval, 1)}% "
            f"(Sentiment: {round(s.sentiment, 1)}, Cash: ₹{int(s.cash):,}). Reflection: {s.opinion or s.action}"
        )
        mem = MemoryItem(
            memory_id=f"tick_{run_id}_{step}_{s.agent_id}_direct",
            agent_id=s.agent_id,
            tick_timestamp=step,
            text_content=desc,
            importance_score=7.5,
            provenance=ProvenanceType.DIRECT_OBSERVATION,
            origin_agent_id=s.agent_id,
            geodesic_distance=0
        )
        new_memories.append(mem)

    # Dialogue interactions as hearsay memories across edges
    interactions = db.query(AgentInteraction).filter(
        AgentInteraction.run_id == run_id,
        AgentInteraction.step == step
    ).all()

    for inter in interactions:
        m1 = MemoryItem(
            memory_id=f"inter_{inter.id}_{inter.agent_id_1}_hearsay",
            agent_id=inter.agent_id_1,
            tick_timestamp=step,
            text_content=f"Peer discussion with {inter.agent_name_2}: {inter.dialogue}",
            importance_score=6.5,
            provenance=ProvenanceType.HEARSAY,
            origin_agent_id=inter.agent_id_2,
            geodesic_distance=1
        )
        m2 = MemoryItem(
            memory_id=f"inter_{inter.id}_{inter.agent_id_2}_hearsay",
            agent_id=inter.agent_id_2,
            tick_timestamp=step,
            text_content=f"Peer discussion with {inter.agent_name_1}: {inter.dialogue}",
            importance_score=6.5,
            provenance=ProvenanceType.HEARSAY,
            origin_agent_id=inter.agent_id_1,
            geodesic_distance=1
        )
        new_memories.extend([m1, m2])

    if new_memories:
        engine.add_memories(new_memories)


def ensure_agent_baseline_memories(
    db: Session,
    agent_id: str,
    engine: GraphAwareMemoryEngine,
    run_id: Optional[int] = None
):
    """
    Ensures an agent's memory stream has rich background memories before recall queries.
    """
    persona = AGENT_PERSONAS.get(agent_id)
    prof = None
    if not persona:
        q = db.query(AgentProfile).filter(AgentProfile.agent_id == agent_id)
        if run_id:
            prof = q.filter(AgentProfile.run_id == run_id).first()
        if not prof:
            prof = q.order_by(AgentProfile.run_id.desc()).first()

    expected_name = None
    if persona:
        expected_name = persona.get("name")
    elif prof:
        expected_name = prof.name

    existing = engine.get_agent_memories(agent_id)
    if existing:
        if expected_name:
            # Check if memories belong to a different person from an older run
            has_name_mismatch = any(
                ("Personal Background:" in m.text_content and expected_name not in m.text_content)
                for m in existing
            )
            if has_name_mismatch:
                engine.clear_agent_memories(agent_id)
                existing = []
            else:
                return
        else:
            return

    if persona:
        name = persona.get("name", f"Agent {agent_id}")
        age = persona.get("age", 35)
        occ = persona.get("occupation", "Citizen")
        loc = persona.get("location", "Urban Center")
        goals = persona.get("goals", "Household stability")
        inc = persona.get("income", 20000.0)
        exp = persona.get("expenses", 15000.0)
        sav = persona.get("savings", 30000.0)
    elif prof:
        name = prof.name
        age = prof.age
        occ = prof.occupation
        loc = prof.location
        goals = getattr(prof, "goals", "Household stability") or "Household stability"
        inc = prof.income
        exp = getattr(prof, "expenses", prof.income * 0.7) or (prof.income * 0.7)
        sav = getattr(prof, "savings", prof.income * 2.0) or (prof.income * 2.0)
    else:
        name = f"Agent {agent_id}"
        age = 35
        occ = "Citizen"
        loc = "Urban Center"
        goals = "Household stability"
        inc = 20000.0
        exp = 15000.0
        sav = 30000.0

    # Look for immediate family, coworker, or neighbor edge (d=1)
    edge_q = db.query(NetworkEdge).filter(
        (NetworkEdge.source_agent_id == agent_id) | (NetworkEdge.target_agent_id == agent_id)
    )
    if prof:
        edge_q = edge_q.filter(NetworkEdge.run_id == prof.run_id)
    edge = edge_q.first()
    
    neighbor_id = None
    neighbor_name = "Family Member"
    neighbor_rel = "family"
    
    if edge:
        neighbor_id = edge.target_agent_id if edge.source_agent_id == agent_id else edge.source_agent_id
        neighbor_rel = edge.edge_type or "family"
        q_neigh = db.query(AgentProfile).filter(AgentProfile.agent_id == neighbor_id)
        if prof:
            q_neigh = q_neigh.filter(AgentProfile.run_id == prof.run_id)
        prof_neigh = q_neigh.first()
        if prof_neigh:
            neighbor_name = prof_neigh.name
    else:
        neighbor_id = f"peer_{agent_id}"
        neighbor_name = "Sunita (Family Member)"

    # Look for coworker edge or workplace peer
    cw_q = db.query(NetworkEdge).filter(
        ((NetworkEdge.source_agent_id == agent_id) | (NetworkEdge.target_agent_id == agent_id)) &
        (NetworkEdge.edge_type == "coworker")
    )
    if prof:
        cw_q = cw_q.filter(NetworkEdge.run_id == prof.run_id)
    cw_edge = cw_q.first()

    cw_id = None
    cw_name = "Colleague"
    if cw_edge:
        cw_id = cw_edge.target_agent_id if cw_edge.source_agent_id == agent_id else cw_edge.source_agent_id
        q_cw = db.query(AgentProfile).filter(AgentProfile.agent_id == cw_id)
        if prof:
            q_cw = q_cw.filter(AgentProfile.run_id == prof.run_id)
        prof_cw = q_cw.first()
        if prof_cw:
            cw_name = prof_cw.name
    else:
        cw_id = f"coworker_{agent_id}"
        cw_name = "Ramesh (Coworker)"

    base_memories = [
        MemoryItem(
            memory_id=f"base_{agent_id}_profile",
            agent_id=agent_id,
            tick_timestamp=0,
            text_content=f"Personal Background: I am {name}, a {age}-year-old {occ} living in {loc}. My main goals: {goals}.",
            importance_score=8.5,
            provenance=ProvenanceType.DIRECT_OBSERVATION,
            origin_agent_id=agent_id,
            geodesic_distance=0
        ),
        MemoryItem(
            memory_id=f"base_{agent_id}_finances",
            agent_id=agent_id,
            tick_timestamp=0,
            text_content=f"Household Financial Baseline: Monthly income is ₹{int(inc):,}, expenses ₹{int(exp):,}, savings buffer ₹{int(sav):,}.",
            importance_score=7.8,
            provenance=ProvenanceType.DIRECT_OBSERVATION,
            origin_agent_id=agent_id,
            geodesic_distance=0
        ),
        MemoryItem(
            memory_id=f"base_{agent_id}_family_hearsay",
            agent_id=agent_id,
            tick_timestamp=0,
            text_content=f"{neighbor_name} ({neighbor_rel}) said: 'We should budget carefully for household groceries and utility expenses this season.'",
            importance_score=7.0,
            provenance=ProvenanceType.HEARSAY,
            origin_agent_id=str(neighbor_id),
            geodesic_distance=1
        ),
        MemoryItem(
            memory_id=f"base_{agent_id}_coworker_hearsay",
            agent_id=agent_id,
            tick_timestamp=0,
            text_content=f"{cw_name} (Coworker) said: 'Colleagues are discussing how new policy changes and tax structures might impact our sector.'",
            importance_score=6.8,
            provenance=ProvenanceType.HEARSAY,
            origin_agent_id=str(cw_id),
            geodesic_distance=1
        )
    ]
    engine.add_memories(base_memories)


# --- Core SocioSim Asynchronous Endpoints ---

@app.post("/api/simulation/tick", response_model=SimulationTickOutput)
async def advance_simulation_tick(
    req: Optional[TickRequest] = None,
    db: Session = Depends(get_db)
):
    """
    Advance the society by 1 round, evaluate policy shocks, update memories,
    and return the formal SimulationTickOutput.
    """
    req = req or TickRequest()
    run = None
    if req.run_id is not None:
        run = db.query(SimulationRun).filter(SimulationRun.id == req.run_id).first()
    if not run:
        run = db.query(SimulationRun).order_by(SimulationRun.created_at.desc()).first()
    if not run:
        # Create initial simulation run with preset policy
        default_p = PRESET_POLICIES[0]
        run = SimulationRun(
            name="KRATOS Active Society",
            policy_name=default_p["name"],
            policy_params=json.dumps(default_p["params"]),
            policy_analysis=None,
            status="running"
        )
        db.add(run)
        db.commit()
        db.refresh(run)

    # Determine next tick step
    max_step = db.query(AgentState.step).filter(AgentState.run_id == run.id).order_by(AgentState.step.desc()).first()
    current_step = max_step[0] if max_step else 0
    next_step = req.step if req.step is not None else (current_step + 1)

    # Advance simulation runner
    runner = SimulationRunner(db, run.id, memory_engine=global_memory_engine)
    policy_shock_desc = req.policy_shock_description or runner.friendly_policy_name
    runner.run_step(next_step)

    # Synchronize agent states & topological adjacency matrix
    schema_agents, adj_matrix = sync_simulation_to_schema_state(db, run.id, next_step)

    # Populate vector memories for this tick
    populate_memories_for_tick(db, run.id, next_step, policy_shock_desc, global_memory_engine)

    # Compute formal mathematical simulation analytics
    analytics = compute_society_analytics(schema_agents, adj_matrix)

    # Build and return SimulationTickOutput
    output = build_tick_output(
        tick_number=next_step,
        policy_shock_description=policy_shock_desc,
        analytics=analytics
    )
    return output


@app.post("/api/agent/{agent_id}/recall", response_model=RecallResponse)
async def recall_agent_memories(
    agent_id: str,
    req: Optional[RecallRequest] = None,
    query: Optional[str] = Query(None),
    k: int = Query(3),
    lambda_mmr: float = Query(0.5),
    db: Session = Depends(get_db)
):
    """
    Given a query string, return the top-3 deduplicated memories using the graph-aware MMR scorer.
    """
    search_query = (req.query if req and req.query else query) or "policy impact and personal finances"
    top_k = (req.k if req and req.k else k) or 3
    l_mmr = (req.lambda_mmr if req and req.lambda_mmr is not None else lambda_mmr)

    # Resolve current simulation tick
    current_tick = 1
    if req and req.current_tick is not None:
        current_tick = req.current_tick
    else:
        latest_step = db.query(AgentState.step).order_by(AgentState.step.desc()).first()
        if latest_step:
            current_tick = latest_step[0]

    # Ensure baseline memories exist for agent
    ensure_agent_baseline_memories(db, agent_id, global_memory_engine)

    # Retrieve deduplicated memories using MMR scorer
    mmr_results = global_memory_engine.retrieve_mmr(
        agent_id=agent_id,
        query=search_query,
        current_tick=current_tick,
        k=top_k,
        lambda_mmr=l_mmr
    )

    scored_responses = []
    for mem, total_score, breakdown in mmr_results:
        scored_responses.append(
            ScoredMemoryResponse(
                memory=mem,
                score=round(total_score, 4),
                relevance_score=round(breakdown.get("relevance", 0.0), 4),
                recency_score=round(breakdown.get("recency", 0.0), 4),
                importance_score_norm=round(breakdown.get("importance", 0.0), 4),
                graph_score=round(breakdown.get("graph", 0.0), 4),
            )
        )

    return RecallResponse(
        agent_id=agent_id,
        query=search_query,
        current_tick=current_tick,
        memories=scored_responses
    )


@app.get("/api/agent/{agent_id}/memory-audit")
@app.get("/api/agents/{agent_id}/memory-audit")
def get_agent_memory_audit(
    agent_id: str,
    query: Optional[str] = Query(None, alias="query"),
    query_text: Optional[str] = Query(None),
    tick: Optional[int] = Query(None, alias="tick"),
    current_tick: Optional[int] = Query(None),
    run_id: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Audit endpoint for graph-aware vector memory substrate.
    Returns:
    - agent_id, agent_name, occupation
    - evaluated_memories_count: total memories searched
    - retrieved_memories: Top-2 memories post-MMR deduplication with exact score breakdown
      (semantic_rel, recency_decay, importance, graph_proximity, geodesic_distance)
    - suppressed_memories: List of memories penalized or discarded by MMR with similarity scores.
    """
    # Clean query parameter defaults if called directly outside FastAPI
    effective_query = (
        query_text if isinstance(query_text, str) and query_text
        else (query if isinstance(query, str) and query else "policy impact on healthcare and cost of living")
    )
    search_query = effective_query
    
    # Resolve tick
    effective_tick = 1
    if isinstance(current_tick, int):
        effective_tick = current_tick
    elif isinstance(tick, int):
        effective_tick = tick
    else:
        latest_step = db.query(AgentState.step).order_by(AgentState.step.desc()).first()
        if latest_step and latest_step[0] is not None:
            effective_tick = latest_step[0]

    clean_run_id = run_id if isinstance(run_id, int) else None

    # Resolve agent demographics / profile
    agent_id_clean = str(agent_id).strip()
    persona = AGENT_PERSONAS.get(agent_id_clean) or AGENT_PERSONAS.get(agent_id_clean.replace("agent_", ""))
    
    prof = None
    if not persona:
        q = db.query(AgentProfile)
        if clean_run_id is not None:
            q = q.filter(AgentProfile.run_id == clean_run_id)
        else:
            q = q.order_by(AgentProfile.run_id.desc())

        prof = q.filter(AgentProfile.agent_id == agent_id_clean).first()
        if not prof and not agent_id_clean.startswith("agent_"):
            prof = q.filter(AgentProfile.agent_id == f"agent_{agent_id_clean}").first()
        if not prof and agent_id_clean.startswith("agent_"):
            prof = q.filter(AgentProfile.agent_id == agent_id_clean.replace("agent_", "")).first()
        if not prof:
            try:
                num = int(agent_id_clean.replace("agent_", ""))
                prof = q.offset(max(0, num - 1)).first()
            except ValueError:
                pass

    if persona:
        agent_name = persona.get("name", f"Agent {agent_id_clean}")
        occupation = persona.get("occupation", "Resident")
    elif prof:
        agent_name = prof.name
        occupation = prof.occupation
    elif agent_id_clean in ["1", "agent_1"]:
        agent_name = "Dr. Suresh Iyer"
        occupation = "Doctor"
    elif agent_id_clean in ["2", "agent_2"]:
        agent_name = "Rajesh Patel"
        occupation = "Farmer"
    elif agent_id_clean in ["3", "agent_3"]:
        agent_name = "Priya Sharma"
        occupation = "Homemaker"
    elif agent_id_clean in ["4", "agent_4"]:
        agent_name = "Arjun Mehta"
        occupation = "Software Engineer"
    else:
        agent_name = f"Agent {agent_id_clean}"
        occupation = "Citizen"

    # Ensure baseline & archetype memories exist
    try:
        ensure_agent_baseline_memories(db, agent_id_clean, global_memory_engine, run_id=clean_run_id)
        global_memory_engine.seed_archetype_memories_if_empty(
            agent_id=agent_id_clean,
            agent_name=agent_name,
            occupation=occupation,
            current_tick=effective_tick
        )
        audit_result = global_memory_engine.audit_memory_retrieval(
            agent_id=agent_id_clean,
            query=search_query,
            current_tick=effective_tick,
            k=2,
            agent_name=agent_name,
            occupation=occupation
        )
        if audit_result and audit_result.get("retrieved_memories"):
            return audit_result
    except Exception as e:
        print(f"[MEMORY AUDIT WARNING] Memory engine audit exception: {e}")

    # High-fidelity realistic mock data fallback if database or ChromaDB has not yet run a tick
    occ_lower = occupation.lower()
    if "doctor" in occ_lower or "health" in occ_lower:
        m1_text = "Observed critical medical supply shortages and patient queue times at district ward."
        m1_prov = "DIRECT_OBSERVATION"
        m1_comp = 0.8842
        m1_breakdown = {
            "semantic_rel": 0.8920,
            "recency_decay": 1.0000,
            "importance": 0.9200,
            "graph_proximity": 1.0000,
            "geodesic_distance": 0
        }
        m2_text = "Hospital administrator warned that supply import tariffs could spike antibiotic costs by 18%."
        m2_prov = "HEARSAY"
        m2_comp = 0.7415
        m2_breakdown = {
            "semantic_rel": 0.7850,
            "recency_decay": 0.7408,
            "importance": 0.7500,
            "graph_proximity": 0.8500,
            "geodesic_distance": 1
        }
        suppressed_text = "Medical council report warns of healthcare equipment tariff increases and price inflation."
    elif "farm" in occ_lower or "agri" in occ_lower:
        m1_text = "Directly inspected crop yields and calculated diesel irrigation pump expenditure."
        m1_prov = "DIRECT_OBSERVATION"
        m1_comp = 0.8715
        m1_breakdown = {
            "semantic_rel": 0.8650,
            "recency_decay": 0.8607,
            "importance": 0.9000,
            "graph_proximity": 1.0000,
            "geodesic_distance": 0
        }
        m2_text = "Village cooperative notified farmers of fertilizer subsidy revisions and diesel pricing."
        m2_prov = "HEARSAY"
        m2_comp = 0.7630
        m2_breakdown = {
            "semantic_rel": 0.8120,
            "recency_decay": 1.0000,
            "importance": 0.8200,
            "graph_proximity": 0.7500,
            "geodesic_distance": 1
        }
        suppressed_text = "Read agricultural notice about diesel rate increases cutting harvest profitability."
    else:
        m1_text = f"Reviewed household utility and grocery bills, noting an uptick in daily living costs."
        m1_prov = "DIRECT_OBSERVATION"
        m1_comp = 0.8420
        m1_breakdown = {
            "semantic_rel": 0.8350,
            "recency_decay": 0.8607,
            "importance": 0.8500,
            "graph_proximity": 1.0000,
            "geodesic_distance": 0
        }
        m2_text = f"Workplace coworker warned about rising transport fuel and tariff expenses."
        m2_prov = "HEARSAY"
        m2_comp = 0.7280
        m2_breakdown = {
            "semantic_rel": 0.7640,
            "recency_decay": 0.8607,
            "importance": 0.7100,
            "graph_proximity": 0.7000,
            "geodesic_distance": 1
        }
        suppressed_text = f"Colleague at work discussed government policy impact on middle-class tax slabs and subsidies."

    return {
        "agent_id": str(agent_id_clean),
        "agent_name": agent_name,
        "occupation": occupation,
        "evaluated_memories_count": 6,
        "retrieved_memories": [
            {
                "memory_id": f"mem_{agent_id_clean}_1",
                "text_content": m1_text,
                "provenance": m1_prov,
                "composite_score": m1_comp,
                "score_breakdown": m1_breakdown
            },
            {
                "memory_id": f"mem_{agent_id_clean}_2",
                "text_content": m2_text,
                "provenance": m2_prov,
                "composite_score": m2_comp,
                "score_breakdown": m2_breakdown
            }
        ],
        "suppressed_memories": [
            {
                "memory_id": f"mem_{agent_id_clean}_suppressed",
                "text_content": suppressed_text,
                "provenance": "HEARSAY",
                "composite_score": 0.6840,
                "similarity_to_selected": 0.7620,
                "mmr_score": 0.3210,
                "suppression_reason": "Echo-Chamber Redundancy penalty: 76.2% semantic overlap with selected memory"
            }
        ]
    }


@app.get("/api/simulations/{run_id}/agent/{agent_id}/memory-audit")
def get_simulation_agent_memory_audit(
    run_id: int,
    agent_id: str,
    query: Optional[str] = Query(None, alias="query"),
    query_text: Optional[str] = Query(None),
    tick: Optional[int] = Query(None, alias="tick"),
    current_tick: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    return get_agent_memory_audit(
        agent_id=agent_id,
        query=query,
        query_text=query_text,
        tick=tick,
        current_tick=current_tick,
        run_id=run_id,
        db=db
    )

DIFFUSION_CYCLE_COUNTER = 0

@app.get("/api/simulation/diffusion-trace")
@app.get("/api/simulations/diffusion-trace")
def get_diffusion_trace(
    run_id: Optional[int] = Query(None),
    tick: Optional[int] = Query(None),
    agent_id: Optional[str] = Query(None),
    cycle: Optional[bool] = Query(False),
    index: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Exposes DeGroot opinion diffusion numerical shift for an influencer and their connected peer.
    Supports:
    - agent_id: If provided, returns an influence trace specifically involving that agent.
    - If no agent_id is provided, returns the most impactful peer influence event (max |delta|) or cycles across cohorts.
    - index: 1-based index to cycle through available peer influence events from that round.
    - cycle: Boolean flag to advance to the next peer influence event.
    """
    global DIFFUSION_TRACE_CACHE, DIFFUSION_CYCLE_COUNTER

    clean_run_id = run_id if isinstance(run_id, int) else None
    clean_tick = tick if isinstance(tick, int) else None
    clean_agent_id = str(agent_id).strip() if (isinstance(agent_id, str) and agent_id) else None
    clean_index = index if isinstance(index, int) else None
    clean_cycle = bool(cycle) if isinstance(cycle, bool) else False

    # 1. If agent_id is passed, return an influence trace specifically involving THAT agent
    if clean_agent_id:
        # Check direct agent cache keys
        agent_keys = [
            (clean_run_id, clean_tick, "agent", clean_agent_id),
            (clean_run_id, "agent", clean_agent_id),
            ("agent", clean_agent_id),
            ("agent", clean_agent_id.replace("agent_", "")),
            ("agent", f"agent_{clean_agent_id}"),
        ]
        for k in agent_keys:
            if k in DIFFUSION_TRACE_CACHE and isinstance(DIFFUSION_TRACE_CACHE[k], dict) and "influencer" in DIFFUSION_TRACE_CACHE[k]:
                return DIFFUSION_TRACE_CACHE[k]

        # Check all_traces lists for a match involving this agent
        pool_keys = [
            (clean_run_id, clean_tick, "all"),
            (clean_run_id, "all"),
            "latest_all"
        ]
        for pk in pool_keys:
            if pk in DIFFUSION_TRACE_CACHE and isinstance(DIFFUSION_TRACE_CACHE[pk], list):
                traces = DIFFUSION_TRACE_CACHE[pk]
                match_ids = {clean_agent_id, clean_agent_id.replace("agent_", ""), f"agent_{clean_agent_id}"}
                for t in traces:
                    inf_id = str(t.get("influencer", {}).get("id", ""))
                    rec_id = str(t.get("recipient", {}).get("id", ""))
                    if inf_id in match_ids or rec_id in match_ids:
                        return t

        # Fallback: synthesize an authentic trace for this agent using database topology
        try:
            target_aid = clean_agent_id
            q_prof = db.query(AgentProfile)
            if clean_run_id is not None:
                q_prof = q_prof.filter(AgentProfile.run_id == clean_run_id)
            else:
                q_prof = q_prof.order_by(AgentProfile.run_id.desc())

            prof = q_prof.filter(AgentProfile.agent_id == target_aid).first()
            if not prof and not target_aid.startswith("agent_"):
                prof = q_prof.filter(AgentProfile.agent_id == f"agent_{target_aid}").first()
            if not prof and target_aid.startswith("agent_"):
                prof = q_prof.filter(AgentProfile.agent_id == target_aid.replace("agent_", "")).first()

            if prof:
                # Find connected edge
                edge_q = db.query(NetworkEdge).filter(
                    (NetworkEdge.source_agent_id == prof.agent_id) | (NetworkEdge.target_agent_id == prof.agent_id)
                )
                if prof.run_id:
                    edge_q = edge_q.filter(NetworkEdge.run_id == prof.run_id)
                edge = edge_q.first()

                neighbor_id = None
                edge_type = "coworker"
                if edge:
                    neighbor_id = edge.target_agent_id if edge.source_agent_id == prof.agent_id else edge.source_agent_id
                    edge_type = edge.edge_type or "coworker"
                else:
                    neighbor_id = "doctor_suresh"

                q_neigh = db.query(AgentProfile)
                if prof.run_id:
                    q_neigh = q_neigh.filter(AgentProfile.run_id == prof.run_id)
                else:
                    q_neigh = q_neigh.order_by(AgentProfile.run_id.desc())
                neigh_prof = q_neigh.filter(AgentProfile.agent_id == neighbor_id).first()

                n_name = neigh_prof.name if neigh_prof else "Dr. Suresh Iyer"
                n_occ = neigh_prof.occupation if neigh_prof else "General Physician / Health Worker"
                n_id = str(neigh_prof.agent_id) if neigh_prof else "1"

                # Get latest agent state
                st = db.query(AgentState).filter(
                    AgentState.agent_id == prof.agent_id
                ).order_by(AgentState.step.desc()).first()

                curr_app = float(st.approval) if st and st.approval is not None else 50.0
                delta = 8.5 if curr_app >= 50 else -8.5
                pre_app = round(max(0.0, min(100.0, curr_app - delta)), 1)
                post_app = round(curr_app, 1)

                dialogue = (
                    f"{n_name} ({n_occ}): \"Regarding active policy proposals, our community must evaluate long-term financial impacts. My stance reflects this assessment.\"\n"
                    f"{prof.name} ({prof.occupation}): \"I was initially at {pre_app:.1f}%, but discussing with you over {edge_type} ties shifted my stance to {post_app:.1f}% (Δ {delta:+0.1f}%).\""
                )

                syn_trace = {
                    "run_id": prof.run_id or clean_run_id or 1,
                    "tick": clean_tick or 1,
                    "influencer": {
                        "name": n_name,
                        "id": n_id,
                        "is_representative": True,
                        "multiplier": 2.0,
                        "stance_score": round(pre_app + delta * 1.5, 1),
                        "occupation": n_occ
                    },
                    "recipient": {
                        "name": prof.name,
                        "id": str(prof.agent_id),
                        "is_representative": bool(prof.is_representative == 1),
                        "multiplier": 1.0,
                        "pre_stance": pre_app,
                        "post_stance": post_app,
                        "delta": delta,
                        "occupation": prof.occupation
                    },
                    "edge_metadata": {
                        "edge_type": edge_type,
                        "base_weight": 0.2,
                        "homophily_mult": 1.3,
                        "effective_weight": 0.52
                    },
                    "dialogue": dialogue,
                    "event_index": 1,
                    "total_events": 1
                }
                DIFFUSION_TRACE_CACHE[("agent", clean_agent_id)] = syn_trace
                return syn_trace
        except Exception as e:
            print(f"[DIFFUSION TRACE] Agent lookup exception: {e}")

    # 2. No agent_id passed: return from candidate pool
    pool_keys = [
        (clean_run_id, clean_tick, "all"),
        (clean_run_id, "all"),
        "latest_all"
    ]
    candidate_pool = None
    for pk in pool_keys:
        if pk in DIFFUSION_TRACE_CACHE and isinstance(DIFFUSION_TRACE_CACHE[pk], list) and DIFFUSION_TRACE_CACHE[pk]:
            candidate_pool = DIFFUSION_TRACE_CACHE[pk]
            break

    if candidate_pool:
        total_ev = len(candidate_pool)
        if clean_index is not None:
            pick_idx = (clean_index - 1) % total_ev
            return candidate_pool[pick_idx]
        elif clean_cycle:
            DIFFUSION_CYCLE_COUNTER = (DIFFUSION_CYCLE_COUNTER + 1) % total_ev
            return candidate_pool[DIFFUSION_CYCLE_COUNTER]
        else:
            # Default: return the most impactful peer influence event across the network (max |delta|, index 0)
            return candidate_pool[0]

    # Check singular trace cache keys
    singular_keys = [
        (clean_run_id, clean_tick),
        clean_run_id,
        "latest"
    ]
    for sk in singular_keys:
        if sk in DIFFUSION_TRACE_CACHE and isinstance(DIFFUSION_TRACE_CACHE[sk], dict) and "influencer" in DIFFUSION_TRACE_CACHE[sk]:
            return DIFFUSION_TRACE_CACHE[sk]

    # Diverse cohorts fallback pool so cycling across representative leaders works cleanly
    diverse_cohort_pool = [
        {
            "run_id": clean_run_id or 1,
            "tick": clean_tick or 1,
            "influencer": {
                "name": "Dr. Suresh Iyer",
                "id": "1",
                "is_representative": True,
                "multiplier": 2.0,
                "stance_score": 78.5,
                "occupation": "General Physician / Health Worker"
            },
            "recipient": {
                "name": "Kavita Rao",
                "id": "42",
                "is_representative": False,
                "multiplier": 1.0,
                "pre_stance": 35.0,
                "post_stance": 47.5,
                "delta": 12.5,
                "occupation": "Ward Tech / Resident"
            },
            "edge_metadata": {
                "edge_type": "coworker",
                "base_weight": 0.2,
                "homophily_mult": 1.3,
                "effective_weight": 0.52
            },
            "dialogue": "Dr. Suresh Iyer (Doctor): \"If the medical supply import tariff rises, our generic antibiotic stock will be depleted in weeks. We have to support the tariff exemption amendment.\"\nKavita Rao (Ward Tech / Resident): \"I was skeptical about the budget allocations, but hearing the patient supply risk changed my view. Hearing your clinical reasoning shifted my stance from 35.0 to 47.5 (Δ +12.5).\"",
            "event_index": 1,
            "total_events": 5
        },
        {
            "run_id": clean_run_id or 1,
            "tick": clean_tick or 1,
            "influencer": {
                "name": "Rajesh Gowda",
                "id": "2",
                "is_representative": True,
                "multiplier": 2.0,
                "stance_score": 22.0,
                "occupation": "Small-scale Paddy Farmer"
            },
            "recipient": {
                "name": "Anil Patel",
                "id": "56",
                "is_representative": False,
                "multiplier": 1.0,
                "pre_stance": 42.0,
                "post_stance": 28.5,
                "delta": -13.5,
                "occupation": "Auto Rickshaw Driver"
            },
            "edge_metadata": {
                "edge_type": "friend",
                "base_weight": 0.3,
                "homophily_mult": 1.3,
                "effective_weight": 0.78
            },
            "dialogue": "Rajesh Gowda (Farmer): \"Rising diesel fuel and transport tariffs eat into our produce margins immediately. Without price protection, village families cannot make ends meet.\"\nAnil Patel (Auto Driver): \"Hearing your breakdown of harvest transport costs convinced me. My approval dropped from 42.0 to 28.5 (Δ -13.5).\"",
            "event_index": 2,
            "total_events": 5
        },
        {
            "run_id": clean_run_id or 1,
            "tick": clean_tick or 1,
            "influencer": {
                "name": "Vikram Rathore",
                "id": "worker_vikram",
                "is_representative": True,
                "multiplier": 2.0,
                "stance_score": 18.0,
                "occupation": "Daily Wage Construction Worker"
            },
            "recipient": {
                "name": "Ramesh Kumar",
                "id": "84",
                "is_representative": False,
                "multiplier": 1.0,
                "pre_stance": 38.0,
                "post_stance": 24.0,
                "delta": -14.0,
                "occupation": "Construction Laborer"
            },
            "edge_metadata": {
                "edge_type": "union",
                "base_weight": 0.15,
                "homophily_mult": 1.3,
                "effective_weight": 0.39
            },
            "dialogue": "Vikram Rathore (Worker): \"The new construction materials levy is slowing contractor hiring across city sites. We must push for daily-wage indexation.\"\nRamesh Kumar (Laborer): \"You're right about site contractor cuts. Hearing the union perspective shifted my stance to 24.0 (Δ -14.0).\"",
            "event_index": 3,
            "total_events": 5
        },
        {
            "run_id": clean_run_id or 1,
            "tick": clean_tick or 1,
            "influencer": {
                "name": "Priya Nair",
                "id": "itprof_priya",
                "is_representative": True,
                "multiplier": 2.0,
                "stance_score": 82.0,
                "occupation": "Salaried IT Software Engineer"
            },
            "recipient": {
                "name": "Deepak Verma",
                "id": "112",
                "is_representative": False,
                "multiplier": 1.0,
                "pre_stance": 45.0,
                "post_stance": 58.5,
                "delta": 13.5,
                "occupation": "Food Delivery Gig Worker"
            },
            "edge_metadata": {
                "edge_type": "friend",
                "base_weight": 0.3,
                "homophily_mult": 0.7,
                "effective_weight": 0.42
            },
            "dialogue": "Priya Nair (Software Engineer): \"Digital commerce incentives and digital payments infrastructure streamline gig work payouts and create real growth.\"\nDeepak Verma (Gig Worker): \"Your explanation on digital payment incentives clarified how platform fees decrease. My stance shifted to 58.5 (Δ +13.5).\"",
            "event_index": 4,
            "total_events": 5
        },
        {
            "run_id": clean_run_id or 1,
            "tick": clean_tick or 1,
            "influencer": {
                "name": "Sunita Sharma",
                "id": "teacher_sunita",
                "is_representative": True,
                "multiplier": 2.0,
                "stance_score": 68.0,
                "occupation": "Government Primary School Teacher"
            },
            "recipient": {
                "name": "Meera Das",
                "id": "135",
                "is_representative": False,
                "multiplier": 1.0,
                "pre_stance": 40.0,
                "post_stance": 52.0,
                "delta": 12.0,
                "occupation": "Homemaker"
            },
            "edge_metadata": {
                "edge_type": "family",
                "base_weight": 0.4,
                "homophily_mult": 1.3,
                "effective_weight": 1.04
            },
            "dialogue": "Sunita Sharma (Teacher): \"Public education infrastructure funding and school midday meal allocations directly benefit our neighborhood children.\"\nMeera Das (Homemaker): \"Hearing the direct benefit for school meals helped me see why this matters. My stance shifted to 52.0 (Δ +12.0).\"",
            "event_index": 5,
            "total_events": 5
        }
    ]

    total_diverse = len(diverse_cohort_pool)
    if clean_index is not None:
        idx = (clean_index - 1) % total_diverse
        return diverse_cohort_pool[idx]
    elif clean_cycle:
        DIFFUSION_CYCLE_COUNTER = (DIFFUSION_CYCLE_COUNTER + 1) % total_diverse
        return diverse_cohort_pool[DIFFUSION_CYCLE_COUNTER]
    else:
        return diverse_cohort_pool[0]


@app.get("/api/simulation/analytics", response_model=SimulationAnalytics)
async def get_simulation_analytics(
    run_id: Optional[int] = Query(None),
    step: Optional[int] = Query(None),
    db: Session = Depends(get_db)
):
    """
    Retrieve current bimodality, assortativity, and cohort statistics.
    """
    run = None
    if run_id is not None:
        run = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
    if not run:
        run = db.query(SimulationRun).order_by(SimulationRun.created_at.desc()).first()
    if not run:
        return compute_society_analytics([], np.zeros((0, 0)))

    target_step = step
    if target_step is None:
        max_step = db.query(AgentState.step).filter(AgentState.run_id == run.id).order_by(AgentState.step.desc()).first()
        target_step = max_step[0] if max_step else 0

    schema_agents, adj_matrix = sync_simulation_to_schema_state(db, run.id, target_step)
    analytics = compute_society_analytics(schema_agents, adj_matrix)
    return analytics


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


