"""
SocioSim Mathematical and Memory Substrate Unit & Integration Tests
Validates:
1. Pydantic v2 schemas and validation contracts.
2. Graph-Aware Vector Memory Engine with composite scoring and MMR diversification.
3. Simulation Analytics (Sarle's Bimodality Coefficient, Newman's Assortativity, Cohort Heterogeneity).
4. FastAPI async endpoints (/api/simulation/tick, /api/agent/{agent_id}/recall, /api/simulation/analytics).
"""

import sys
import os
import math
import unittest
import numpy as np
import networkx as nx
from fastapi.testclient import TestClient

# Ensure backend root is on sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.schemas import (
    StanceType,
    ProvenanceType,
    DemographicProfile,
    MemoryItem,
    AgentState,
    SimulationTickOutput,
    SimulationAnalytics,
    TickRequest,
    RecallRequest,
    RecallResponse,
)
from app.core.memory_engine import GraphAwareMemoryEngine, EmbeddingEngine
from app.core.analytics import (
    compute_society_analytics,
    compute_sarle_bimodality_coefficient,
    compute_network_assortativity,
    map_stance_to_numeric,
    map_numeric_to_stance,
    STANCE_TO_NUMERIC
)
from app.main import app


# ============================================================================
# STEP 1: SCHEMAS & VALIDATION CONTRACTS TESTS
# ============================================================================

def test_stance_numeric_mapping():
    """Verify numeric stance mapping: -2.0 to +2.0."""
    assert StanceType.STRONG_OPPOSE.to_numeric() == -2.0
    assert StanceType.LEAN_OPPOSE.to_numeric() == -1.0
    assert StanceType.NEUTRAL.to_numeric() == 0.0
    assert StanceType.LEAN_SUPPORT.to_numeric() == 1.0
    assert StanceType.STRONG_SUPPORT.to_numeric() == 2.0

    # Reverse mapping from continuous values
    assert StanceType.from_numeric(-2.0) == StanceType.STRONG_OPPOSE
    assert StanceType.from_numeric(-1.8) == StanceType.STRONG_OPPOSE
    assert StanceType.from_numeric(-0.9) == StanceType.LEAN_OPPOSE
    assert StanceType.from_numeric(0.0) == StanceType.NEUTRAL
    assert StanceType.from_numeric(1.1) == StanceType.LEAN_SUPPORT
    assert StanceType.from_numeric(2.0) == StanceType.STRONG_SUPPORT

    # Approval percentage mapping [0, 100]
    assert StanceType.from_approval(85.0) == StanceType.STRONG_SUPPORT
    assert StanceType.from_approval(60.0) == StanceType.LEAN_SUPPORT
    assert StanceType.from_approval(50.0) == StanceType.NEUTRAL
    assert StanceType.from_approval(35.0) == StanceType.LEAN_OPPOSE
    assert StanceType.from_approval(15.0) == StanceType.STRONG_OPPOSE


def test_demographic_profile_validation():
    """Verify DemographicProfile validation constraints."""
    profile = DemographicProfile(
        age=45,
        income_bracket="₹25k-₹50k",
        occupation_cohort="farmer",
        geographic_district="Karnataka Rural",
        baseline_anxiety_score=42.5
    )
    assert profile.age == 45
    assert profile.occupation_cohort == "farmer"
    assert profile.baseline_anxiety_score == 42.5

    # Out of bounds anxiety score
    raised_profile_error = False
    try:
        DemographicProfile(
            age=30,
            income_bracket="<₹25k",
            occupation_cohort="student",
            geographic_district="Metro",
            baseline_anxiety_score=150.0  # Invalid > 100
        )
    except Exception:
        raised_profile_error = True
    assert raised_profile_error, "Should raise ValidationError for anxiety > 100"


def test_memory_item_contract():
    """Verify MemoryItem schema constraints and defaults."""
    item = MemoryItem(
        memory_id="mem_001",
        agent_id="farmer_rajesh",
        tick_timestamp=5,
        text_content="Fertilizer prices doubled in the local cooperative shop.",
        importance_score=8.5,
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        origin_agent_id="farmer_rajesh",
        geodesic_distance=0
    )
    assert item.memory_id == "mem_001"
    assert item.importance_score == 8.5
    assert item.provenance == ProvenanceType.DIRECT_OBSERVATION
    assert item.geodesic_distance == 0

    # Importance score out of bounds (< 1.0 or > 10.0)
    raised_importance_error = False
    try:
        MemoryItem(
            memory_id="mem_err",
            agent_id="a1",
            tick_timestamp=1,
            text_content="Invalid importance",
            importance_score=0.5,  # Invalid < 1.0
            provenance=ProvenanceType.HEARSAY,
            origin_agent_id="a2",
            geodesic_distance=1
        )
    except Exception:
        raised_importance_error = True
    assert raised_importance_error, "Should raise ValidationError for importance < 1.0"


def test_agent_state_contract():
    """Verify AgentState contract."""
    profile = DemographicProfile(
        age=28,
        income_bracket="₹50k-₹100k",
        occupation_cohort="itprof",
        geographic_district="Bengaluru Central",
        baseline_anxiety_score=30.0
    )
    state = AgentState(
        agent_id="itprof_priya",
        profile=profile,
        current_stance=StanceType.LEAN_SUPPORT,
        anxiety_score=35.0,
        peer_neighbor_ids=["student_ananya", "shopowner_ramesh"]
    )
    assert state.agent_id == "itprof_priya"
    assert state.current_stance == StanceType.LEAN_SUPPORT
    assert len(state.peer_neighbor_ids) == 2


# ============================================================================
# STEP 2: GRAPH-AWARE VECTOR MEMORY STREAM TESTS
# ============================================================================

def test_memory_engine_scoring_formula():
    """
    Validates:
    Score(m) = w_r * S_rel + w_t * S_rec + w_i * S_imp + w_g * S_graph
    1. Direct observation: S_graph = 1.0
    2. Hearsay: S_graph = EdgeWeight / max(1, geodesic_distance)
    3. Exponential decay: exp(-lambda * delta_t)
    4. Importance: importance / 10.0
    """
    engine = GraphAwareMemoryEngine(in_memory=True, decay_lambda=0.15)

    # Topology: A1 --- (w=0.8) --- A2 --- (w=0.5) --- A3
    G = nx.Graph()
    G.add_edge("A1", "A2", weight=0.8)
    G.add_edge("A2", "A3", weight=0.5)
    engine.set_network_graph(G)

    # Memory 1: Direct personal observation at current tick (t=10, tick_timestamp=10)
    # delta_t = 0 => S_rec = exp(0) = 1.0. S_imp = 8.0/10 = 0.8. S_graph = 1.0.
    m1 = MemoryItem(
        memory_id="m1_direct",
        agent_id="A1",
        tick_timestamp=10,
        text_content="Fuel subsidy reduction announced by central government.",
        importance_score=8.0,
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        origin_agent_id="A1",
        geodesic_distance=0
    )

    # Memory 2: Hearsay from A2 (geodesic distance = 1, edge_weight = 0.8)
    # S_graph = 0.8 / 1 = 0.8.
    m2 = MemoryItem(
        memory_id="m2_hearsay_1hop",
        agent_id="A1",
        tick_timestamp=10,
        text_content="A2 told me transport bus fares will rise next week.",
        importance_score=8.0,
        provenance=ProvenanceType.HEARSAY,
        origin_agent_id="A2",
        geodesic_distance=1
    )

    # Memory 3: Hearsay from A3 (geodesic distance = 2, edge_weight to A3 via path = 1.0 or lookup)
    m3 = MemoryItem(
        memory_id="m3_hearsay_2hop",
        agent_id="A1",
        tick_timestamp=10,
        text_content="Rumors from distant district that fuel rationing started.",
        importance_score=8.0,
        provenance=ProvenanceType.HEARSAY,
        origin_agent_id="A3",
        geodesic_distance=2
    )

    engine.add_memories([m1, m2, m3])

    query_emb = engine.embedding_engine.embed_text("fuel subsidy and transport fares")
    score_m1, b1 = engine.compute_memory_score(m1, query_emb, current_tick=10, querying_agent_id="A1")
    score_m2, b2 = engine.compute_memory_score(m2, query_emb, current_tick=10, querying_agent_id="A1")
    score_m3, b3 = engine.compute_memory_score(m3, query_emb, current_tick=10, querying_agent_id="A1")

    # Direct observation must have S_graph = 1.0
    assert b1["graph"] == 1.0
    assert b1["recency"] == 1.0
    assert b1["importance"] == 0.8

    # 1-hop hearsay with weight 0.8 must have S_graph = 0.8
    assert math.isclose(b2["graph"], 0.8, abs_tol=1e-3)

    # 2-hop hearsay must have lower S_graph than 1-hop hearsay
    assert b3["graph"] <= 0.5
    assert score_m1 > score_m3


def test_recency_decay_dynamics():
    """Verify exponential recency decay exp(-lambda * delta_t)."""
    engine = GraphAwareMemoryEngine(in_memory=True, decay_lambda=0.15)

    m_recent = MemoryItem(
        memory_id="m_recent",
        agent_id="A1",
        tick_timestamp=10,
        text_content="Recent shock statement",
        importance_score=5.0,
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        origin_agent_id="A1"
    )
    m_old = MemoryItem(
        memory_id="m_old",
        agent_id="A1",
        tick_timestamp=0,
        text_content="Recent shock statement",
        importance_score=5.0,
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        origin_agent_id="A1"
    )

    engine.add_memories([m_recent, m_old])
    q_emb = engine.embedding_engine.embed_text("Recent shock statement")

    s_recent, b_recent = engine.compute_memory_score(m_recent, q_emb, current_tick=10)
    s_old, b_old = engine.compute_memory_score(m_old, q_emb, current_tick=10)

    # S_rec for delta_t=0 is 1.0; for delta_t=10 is exp(-1.5) approx 0.2231
    assert math.isclose(b_recent["recency"], 1.0, abs_tol=1e-4)
    expected_old_recency = math.exp(-0.15 * 10)
    assert math.isclose(b_old["recency"], expected_old_recency, abs_tol=1e-3)
    assert s_recent > s_old


def test_mmr_deduplication():
    """
    Verify Maximal Marginal Relevance (MMR) deduplication:
    Eliminates redundant echo-chamber opinions and selects diverse, high-relevance memories.
    """
    engine = GraphAwareMemoryEngine(in_memory=True)

    # Add 1 high-relevance fuel memory
    m1 = MemoryItem(
        memory_id="fuel_primary",
        agent_id="A1",
        tick_timestamp=5,
        text_content="Fuel subsidy cut by 25 percent causing diesel price hike.",
        importance_score=9.0,
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        origin_agent_id="A1"
    )
    # Add 2 almost identical duplicate opinions from peers (redundant echo chamber)
    m2_dup = MemoryItem(
        memory_id="fuel_dup_1",
        agent_id="A1",
        tick_timestamp=5,
        text_content="Diesel price hike from fuel subsidy cut by 25 percent.",
        importance_score=8.5,
        provenance=ProvenanceType.HEARSAY,
        origin_agent_id="peer_1"
    )
    m3_dup = MemoryItem(
        memory_id="fuel_dup_2",
        agent_id="A1",
        tick_timestamp=5,
        text_content="Diesel fuel price hike after 25 percent subsidy reduction.",
        importance_score=8.0,
        provenance=ProvenanceType.HEARSAY,
        origin_agent_id="peer_2"
    )
    # Add a diverse, distinct memory (e.g. food inflation / daily budget)
    m4_diverse = MemoryItem(
        memory_id="budget_diverse",
        agent_id="A1",
        tick_timestamp=4,
        text_content="Monthly food grocery expenses rose due to wholesale market inflation.",
        importance_score=7.0,
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        origin_agent_id="A1"
    )

    engine.add_memories([m1, m2_dup, m3_dup, m4_diverse])

    # Query with lambda_mmr = 0.5 (balanced relevance and diversity)
    results = engine.retrieve_mmr(
        agent_id="A1",
        query="fuel price rise and household budget",
        current_tick=5,
        k=2,
        lambda_mmr=0.5
    )

    retrieved_ids = [mem.memory_id for mem, _, _ in results]
    assert len(retrieved_ids) == 2
    # First item must be primary fuel memory
    assert retrieved_ids[0] == "fuel_primary"
    # Second item must be the diverse budget memory, NOT the redundant duplicate
    assert retrieved_ids[1] == "budget_diverse"


def test_cross_agent_memory_leakage_isolation():
    """
    Validates zero cross-agent memory leakage:
    1. Memories belonging to Agent A are strictly returned for Agent A.
    2. Agent B's memories are never leaked to Agent A.
    3. ChromaDB query strictly scopes with where={"agent_id": current_agent_id}.
    """
    engine = GraphAwareMemoryEngine(in_memory=True)

    # Agent A memories (one direct, one hearsay)
    engine.add_memory(
        agent_id="AgentA",
        origin_agent_id="AgentA",
        text_content="Direct observation of Agent A regarding local tax reform.",
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        importance_score=8.0,
        geodesic_distance=0,
        tick_timestamp=1
    )
    engine.add_memory(
        agent_id="AgentA",
        origin_agent_id="SpeakerX",
        text_content="Hearsay told to Agent A by SpeakerX: 'Road construction is delayed.'",
        provenance="HEARSAY",
        importance_score=6.0,
        geodesic_distance=1,
        tick_timestamp=1
    )

    # Agent B memories (private thoughts and observations)
    engine.add_memory(
        agent_id="AgentB",
        origin_agent_id="AgentB",
        text_content="Private direct observation of Agent B on agricultural fertilizers.",
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        importance_score=9.0,
        geodesic_distance=0,
        tick_timestamp=1
    )
    engine.add_memory(
        agent_id="AgentB",
        origin_agent_id="SpeakerY",
        text_content="Hearsay heard exclusively by Agent B: 'Secret fertilizer subsidy update.'",
        provenance="HEARSAY",
        importance_score=7.0,
        geodesic_distance=1,
        tick_timestamp=1
    )

    # Query Agent A
    recalled_a = engine.recall_memories(agent_id="AgentA", query="tax and roads", top_k=5)
    assert len(recalled_a) > 0
    for mem in recalled_a:
        assert mem.agent_id == "AgentA", f"Memory leakage! Found memory for {mem.agent_id} in Agent A recall"
        assert "AgentB" not in mem.text_content
        assert mem.origin_agent_id != "AgentB"

    # Query Agent B
    recalled_b = engine.get_relevant_memories(agent_id="AgentB", query="fertilizers and subsidies", top_k=5)
    assert len(recalled_b) > 0
    for mem in recalled_b:
        assert mem.agent_id == "AgentB", f"Memory leakage! Found memory for {mem.agent_id} in Agent B recall"
        assert "AgentA" not in mem.text_content

    # Query candidate retrieval
    candidates_a = engine.retrieve_scored_candidates(agent_id="AgentA", query="tax and roads", current_tick=1)
    for mem, score, breakdown in candidates_a:
        assert mem.agent_id == "AgentA"


def test_strict_cross_agent_isolation_agent_979():
    """
    Explicit regression test for cross-agent memory leakage:
    Verifies Agent agent_979 (Ishaan Toppo, ASHA worker) NEVER retrieves Anita Mehta's private background profile.
    ChromaDB queries must strictly filter by where={'agent_id': str(agent_id)}.
    """
    engine = GraphAwareMemoryEngine(in_memory=True)

    # Anita Mehta's private profile
    engine.add_memory(
        agent_id="agent_anita",
        origin_agent_id="agent_anita",
        text_content="Personal Background: I am Anita Mehta, a 50-year-old Home Tailoring / Micro-entrepreneur.",
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        importance_score=8.5,
        geodesic_distance=0,
        tick_timestamp=0
    )

    # Ishaan Toppo's private profile
    engine.add_memory(
        agent_id="agent_979",
        origin_agent_id="agent_979",
        text_content="Personal Background: I am Ishaan Toppo, a 38-year-old Anganwadi / ASHA Health Worker.",
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        importance_score=8.5,
        geodesic_distance=0,
        tick_timestamp=0
    )

    # Ishaan Toppo queries recall_memories
    recalled = engine.recall_memories(agent_id="agent_979", query="Personal Background and occupation", top_k=5)
    assert len(recalled) == 1
    assert recalled[0].agent_id == "agent_979"
    assert "Ishaan Toppo" in recalled[0].text_content
    assert "Anita Mehta" not in recalled[0].text_content

    # Ishaan Toppo candidate retrieval
    candidates = engine.retrieve_scored_candidates(agent_id="agent_979", query="Anita Mehta personal background", top_candidates=5)
    for mem, score, breakdown in candidates:
        assert mem.agent_id == "agent_979"
        assert "Anita Mehta" not in mem.text_content


def test_hearsay_recall_and_provenance_filtering():
    """
    Validates that:
    1. Query filter checks memory OWNER ('agent_id'), NOT 'origin_agent_id'.
    2. Hearsay memories are recalled for the listener/recipient.
    3. Both DIRECT_OBSERVATION and HEARSAY appear in recall when relevant.
    """
    engine = GraphAwareMemoryEngine(in_memory=True)

    # Listener = "Listener_1", Speaker = "Speaker_2"
    # When speaker talks to listener:
    engine.add_memory(
        agent_id="Listener_1",
        origin_agent_id="Speaker_2",
        text_content="Speaker_2 said: 'Bus fares are increasing next Monday.'",
        provenance="HEARSAY",
        importance_score=6.0,
        geodesic_distance=1,
        tick_timestamp=2
    )
    # Direct observation by listener
    engine.add_memory(
        agent_id="Listener_1",
        origin_agent_id="Listener_1",
        text_content="I checked my wallet balance and have Rs 500 left.",
        provenance=ProvenanceType.DIRECT_OBSERVATION,
        importance_score=7.5,
        geodesic_distance=0,
        tick_timestamp=2
    )

    recalled = engine.recall_memories(agent_id="Listener_1", query="bus fares and money", top_k=3, current_tick=2)
    assert len(recalled) == 2
    provenances = {m.provenance for m in recalled}
    assert ProvenanceType.HEARSAY in provenances or "HEARSAY" in provenances
    assert ProvenanceType.DIRECT_OBSERVATION in provenances or "DIRECT_OBSERVATION" in provenances


def test_day0_baseline_hearsay_seeding():
    """
    Validates that on Day 0, audit retrieval demonstrates both DIRECT_OBSERVATION and HEARSAY.
    """
    engine = GraphAwareMemoryEngine(in_memory=True)
    engine.seed_archetype_memories_if_empty(
        agent_id="test_doctor",
        agent_name="Dr. Suresh",
        occupation="Doctor",
        current_tick=0
    )

    audit = engine.audit_memory_retrieval(
        agent_id="test_doctor",
        query="hospital budget and equipment tariffs",
        current_tick=0,
        k=2,
        agent_name="Dr. Suresh",
        occupation="Doctor"
    )
    retrieved = audit["retrieved_memories"]
    assert len(retrieved) == 2
    provs = [m["provenance"] for m in retrieved]
    assert "DIRECT_OBSERVATION" in provs
    assert "HEARSAY" in provs


# ============================================================================
# STEP 3: SIMULATION ANALYTICS TESTS
# ============================================================================

def test_sarle_bimodality_polarized_vs_unimodal():
    """
    Rigorously tests Sarle's Bimodality Coefficient:
    1. Bimodal distribution (equal camps at -2.0 and +2.0): BC > 0.555 -> is_polarized = True
    2. Unimodal normal distribution: BC <= 0.555 -> is_polarized = False
    3. Uniform distribution: BC approx 0.555 (5/9)
    """
    # 1. Bimodal population: 50 agents oppose (-2.0), 50 agents support (+2.0)
    bimodal_stances = np.array([-2.0] * 50 + [2.0] * 50)
    bc_bi, is_pol_bi, g_bi, k_bi = compute_sarle_bimodality_coefficient(bimodal_stances)

    assert is_pol_bi is True
    assert bc_bi > 0.555
    # For symmetric two-point distribution, BC is close to 1.0
    assert bc_bi > 0.70

    # 2. Unimodal normal population around neutral stance (0.0)
    np.random.seed(42)
    unimodal_stances = np.random.normal(loc=0.0, scale=0.4, size=200)
    unimodal_stances = np.clip(unimodal_stances, -2.0, 2.0)
    bc_uni, is_pol_uni, g_uni, k_uni = compute_sarle_bimodality_coefficient(unimodal_stances)

    assert is_pol_uni is False
    assert bc_uni <= 0.555
    assert bc_uni < 0.40  # Normal distribution BC ~ 0.333

    # 3. Small N edge case (N < 4)
    bc_small, is_pol_small, _, _ = compute_sarle_bimodality_coefficient([-1.0, 1.0])
    assert bc_small == 0.0
    assert is_pol_small is False


def test_newman_network_assortativity():
    """
    Tests Newman's continuous attribute assortativity:
    1. Perfect echo chambers: cluster 1 nodes have stance -2.0, cluster 2 nodes have stance +2.0.
       No cross-cluster edges. Assortativity r should be 1.0.
    2. Bipartite disassortative network: edges only between opposing nodes. r should be -1.0.
    """
    # 1. Two disconnected echo chambers (10 nodes each)
    N = 20
    stances = np.array([-2.0] * 10 + [2.0] * 10)
    adj_echo = np.zeros((N, N))

    for i in range(10):
        for j in range(10):
            if i != j:
                adj_echo[i, j] = 1.0
    for i in range(10, 20):
        for j in range(10, 20):
            if i != j:
                adj_echo[i, j] = 1.0

    r_echo = compute_network_assortativity(stances, adj_echo)
    assert math.isclose(r_echo, 1.0, abs_tol=1e-4)

    # 2. Strictly bipartite disassortative network
    adj_dis = np.zeros((N, N))
    for i in range(10):
        for j in range(10, 20):
            adj_dis[i, j] = 1.0
            adj_dis[j, i] = 1.0

    r_dis = compute_network_assortativity(stances, adj_dis)
    assert math.isclose(r_dis, -1.0, abs_tol=1e-4)


def test_compute_society_analytics_full():
    """Validates complete compute_society_analytics output structure."""
    agents = []
    # 10 farmers opposing, 10 IT professionals supporting
    for i in range(10):
        agents.append(
            AgentState(
                agent_id=f"farmer_{i}",
                profile=DemographicProfile(
                    age=40 + i,
                    income_bracket="<₹25k",
                    occupation_cohort="farmer",
                    geographic_district="Rural District",
                    baseline_anxiety_score=60.0
                ),
                current_stance=StanceType.STRONG_OPPOSE,
                anxiety_score=65.0
            )
        )
    for i in range(10):
        agents.append(
            AgentState(
                agent_id=f"itprof_{i}",
                profile=DemographicProfile(
                    age=25 + i,
                    income_bracket=">₹50k",
                    occupation_cohort="itprof",
                    geographic_district="Metro Central",
                    baseline_anxiety_score=25.0
                ),
                current_stance=StanceType.STRONG_SUPPORT,
                anxiety_score=30.0
            )
        )

    # 2-cluster adjacency matrix
    adj = np.zeros((20, 20))
    for i in range(10):
        for j in range(10):
            if i != j:
                adj[i, j] = 1.0
    for i in range(10, 20):
        for j in range(10, 20):
            if i != j:
                adj[i, j] = 1.0

    analytics = compute_society_analytics(agents, adj)

    assert isinstance(analytics, SimulationAnalytics)
    assert analytics.agent_count == 20
    assert analytics.is_polarized is True
    assert analytics.bimodality_coefficient > 0.555
    assert math.isclose(analytics.network_assortativity, 1.0, abs_tol=1e-3)
    assert analytics.cohort_breakdown["farmer"] == -2.0
    assert analytics.cohort_breakdown["itprof"] == 2.0
    assert analytics.stance_distribution[StanceType.STRONG_OPPOSE] == 10
    assert analytics.stance_distribution[StanceType.STRONG_SUPPORT] == 10


# ============================================================================
# STEP 4: FASTAPI ROUTE INTEGRATION TESTS
# ============================================================================

def test_api_analytics_endpoint():
    """Verify GET /api/simulation/analytics."""
    client = TestClient(app)
    response = client.get("/api/simulation/analytics")
    assert response.status_code == 200
    data = response.json()

    assert "bimodality_coefficient" in data
    assert "is_polarized" in data
    assert "network_assortativity" in data
    assert "cohort_breakdown" in data
    assert "cohort_heterogeneity" in data
    assert "stance_distribution" in data


def test_api_agent_recall_endpoint():
    """Verify POST /api/agent/{agent_id}/recall with MMR deduplication."""
    client = TestClient(app)
    response = client.post(
        "/api/agent/farmer_rajesh/recall",
        json={"query": "paddy harvest and irrigation loans", "k": 3, "lambda_mmr": 0.5}
    )
    assert response.status_code == 200
    data = response.json()

    assert data["agent_id"] == "farmer_rajesh"
    assert "memories" in data
    assert len(data["memories"]) <= 3
    if len(data["memories"]) > 0:
        first = data["memories"][0]
        assert "score" in first
        assert "relevance_score" in first
        assert "recency_score" in first
        assert "importance_score_norm" in first
        assert "graph_score" in first
        assert first["memory"]["agent_id"] == "farmer_rajesh"


if __name__ == "__main__":
    print("Executing SocioSim Substrate Test Suite...")
    test_stance_numeric_mapping()
    test_demographic_profile_validation()
    test_memory_item_contract()
    test_agent_state_contract()
    print("[PASS] Step 1: All Pydantic Schemas & Data Contracts verified.")

    test_memory_engine_scoring_formula()
    test_recency_decay_dynamics()
    test_mmr_deduplication()
    test_cross_agent_memory_leakage_isolation()
    test_hearsay_recall_and_provenance_filtering()
    test_day0_baseline_hearsay_seeding()
    print("[PASS] Step 2: Graph-Aware Vector Memory & MMR Scorer verified.")

    test_sarle_bimodality_polarized_vs_unimodal()
    test_newman_network_assortativity()
    test_compute_society_analytics_full()
    print("[PASS] Step 3: Simulation Analytics & Bimodality Coefficient verified.")

    test_api_analytics_endpoint()
    test_api_agent_recall_endpoint()
    print("[PASS] Step 4: FastAPI Asynchronous Endpoints verified.")
    print("\nALL SOCIOSIM CORE SUBSTRATE TESTS PASSED PERFECTLY!")
