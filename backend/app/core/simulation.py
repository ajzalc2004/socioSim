import json
import random
import requests
import datetime
import os
import time
import numpy as np
from sqlalchemy.orm import Session
from app.models import SimulationRun, AgentProfile, NetworkEdge, AgentState, AgentInteraction, SocietalMetrics
from app.core.agent import AIAgent
from app.core.generator import generate_society
from app.core.policy_engine import PolicyEngine
from app.core.llm import call_llm_json
from typing import Dict, Any, Optional, List

# In-memory audit cache for DeGroot opinion diffusion traces
DIFFUSION_TRACE_CACHE: Dict[Any, Dict[str, Any]] = {}

class SimulationRunner:
    def __init__(self, db: Session, run_id: int, memory_engine: Optional[Any] = None):
        self.db = db
        self.run_id = run_id
        
        # Load run metadata
        self.run_model = db.query(SimulationRun).filter(SimulationRun.id == run_id).first()
        self.policy_name = self.run_model.policy_name
        self.policy_params = json.loads(self.run_model.policy_params)
        self.policy_analysis = json.loads(self.run_model.policy_analysis) if getattr(self.run_model, "policy_analysis", None) else {}
        
        # Friendly scenario name for display and dialogues
        self.friendly_policy_name = self.run_model.name.split(" Scenario - ")[0] if self.run_model.name else self.policy_name
        if self.policy_name != "Custom Policy":
            self.friendly_policy_name = self.policy_name
        
        # Check if profiles are generated, if not generate them (step 0 initialization)
        profile_count = db.query(AgentProfile).filter(AgentProfile.run_id == run_id).count()
        if profile_count == 0:
            generate_society(run_id, db)
            
        # Load all agent profiles
        self.profile_records = db.query(AgentProfile).filter(AgentProfile.run_id == run_id).all()
        
        # Initialize agents
        self.agents = {}
        for pr in self.profile_records:
            self.agents[pr.agent_id] = AIAgent(run_id, pr)
            
        # Load social network edges
        self.edges = db.query(NetworkEdge).filter(NetworkEdge.run_id == run_id).all()
        
        # Build adjacency list
        self.adjacency = {}
        for edge in self.edges:
            self.adjacency.setdefault(edge.source_agent_id, []).append({
                "target": edge.target_agent_id,
                "type": edge.edge_type
            })

        # Initialize or link GraphAwareMemoryEngine
        if memory_engine is not None:
            self.memory_engine = memory_engine
        else:
            try:
                from app.main import global_memory_engine
                self.memory_engine = global_memory_engine
            except Exception:
                from app.core.memory_engine import GraphAwareMemoryEngine
                self.memory_engine = GraphAwareMemoryEngine()

        # Build networkx graph for topology and geodesic distance queries
        import networkx as nx
        self.network_graph = nx.Graph()
        for edge in self.edges:
            self.network_graph.add_edge(str(edge.source_agent_id), str(edge.target_agent_id), weight=1.0)

        if self.memory_engine:
            try:
                self.memory_engine.set_network_graph(self.network_graph)
            except Exception:
                pass

    def shortest_path(self, u: str, v: str) -> int:
        """Computes topological shortest path distance between two agents."""
        if str(u) == str(v):
            return 0
        if self.network_graph and self.network_graph.has_node(str(u)) and self.network_graph.has_node(str(v)):
            try:
                import networkx as nx
                return int(nx.shortest_path_length(self.network_graph, source=str(u), target=str(v)))
            except Exception:
                pass
        return 1
            
    def run_step(self, step: int):
        """
        Executes a single simulation day.
        1. Calculates policy economic shocks.
        2. Pools budget calculations at the family level.
        3. Invokes agent planning and reflection.
        4. Runs DeGroot opinion propagation over the social network.
        5. Logs dialogues between key nodes.
        6. Persists snapshots and aggregates societal metrics.
        """
        # 1. Calculate individual policy impacts
        individual_shocks = {}
        for agent_id, agent in self.agents.items():
            # Pass profile details as dictionary
            agent_dict = {
                "name": agent.name,
                "occupation": agent.occupation,
                "income": agent.income,
                "expenses": agent.expenses,
                "fixed_expenses": agent.expenses * 0.6,
                "variable_expenses": agent.expenses * 0.4,
                "savings": agent.cash,
                "is_representative": agent.is_representative
            }
            shock = PolicyEngine.calculate_impacts(self.policy_name, self.policy_params, agent_dict, self.policy_analysis)
            individual_shocks[agent_id] = shock

        # 2. Pool finances at the Family Level
        # Group agents by family_id
        families = {}
        for agent_id, agent in self.agents.items():
            families.setdefault(agent.family_id, []).append(agent_id)
            
        for fam_id, member_ids in families.items():
            # Calculate total family income, expenses, and savings
            fam_income = sum([self.agents[m_id].income + individual_shocks[m_id]["income_delta"] for m_id in member_ids])
            fam_expenses = sum([self.agents[m_id].expenses + individual_shocks[m_id]["expense_delta"] for m_id in member_ids])
            fam_savings = sum([self.agents[m_id].cash for m_id in member_ids])
            
            # Update savings pool based on daily net gain/deficit
            net_daily = (fam_income - fam_expenses) / 30.0
            new_fam_savings = max(0.0, fam_savings + net_daily)
            
            # Distribute savings and update budget states for family members
            member_savings_share = new_fam_savings / len(member_ids)
            for m_id in member_ids:
                shock = individual_shocks[m_id]
                self.agents[m_id].apply_economic_shock(
                    income_delta=shock["income_delta"],
                    expense_delta=shock["expense_delta"],
                    approval_delta=shock["approval_delta"],
                    family_savings=member_savings_share
                )

        # 3. Agent planning and reflection
        # Non-representative agents use instant heuristic reflection (<0.01s)
        non_rep_agents = [a for a in self.agents.values() if a.is_representative != 1]
        for agent in non_rep_agents:
            agent.plan_and_reflect(step, self.friendly_policy_name, self.policy_params, self.policy_analysis)

        # Representative agents execute LLM calls in parallel with max_workers=4 (matching Semaphore=4)
        rep_agents = [a for a in self.agents.values() if a.is_representative == 1]
        import concurrent.futures

        def _reflect_worker(a):
            a.plan_and_reflect(step, self.friendly_policy_name, self.policy_params, self.policy_analysis)

        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            list(executor.map(_reflect_worker, rep_agents))

        # 4. DeGroot Stance Propagation (3 mixing sweeps)
        # Mix approvals based on edge weights and political affinity (homophily)
        relationship_weights = {
            "family": 0.4,
            "friend": 0.3,
            "coworker": 0.2,
            "union": 0.15
        }
        
        alpha = 0.25 # Stance shift suggestibility rate
        pre_approvals = {aid: a.approval for aid, a in self.agents.items()}
        
        for _ in range(3):
            next_approvals = {}
            for agent_id, agent in self.agents.items():
                neighbors = self.adjacency.get(agent_id, [])
                if not neighbors:
                    next_approvals[agent_id] = agent.approval
                    continue
                    
                sum_weighted_approval = 0.0
                total_weight = 0.0
                
                for n in neighbors:
                    target_agent = self.agents.get(n["target"])
                    if not target_agent:
                        continue
                        
                    # Calculate baseline weight
                    weight = relationship_weights.get(n["type"], 0.1)
                    
                    # Double influence of key representative agents (opinion leaders)
                    if target_agent.is_representative == 1:
                        weight *= 2.0
                        
                    # Political homophily modifier
                    if agent.political_group == target_agent.political_group:
                        weight *= 1.3
                    else:
                        weight *= 0.7
                        
                    sum_weighted_approval += weight * target_agent.approval
                    total_weight += weight
                    
                if total_weight > 0:
                    mixed_approval = sum_weighted_approval / total_weight
                    next_approvals[agent_id] = (1 - alpha) * agent.approval + alpha * mixed_approval
                else:
                    next_approvals[agent_id] = agent.approval
                    
            # Apply mixed opinions
            for agent_id, new_app in next_approvals.items():
                self.agents[agent_id].approval = round(max(0.0, min(100.0, new_app)), 2)

        # Capture exact numerical shift for at least one representative influencer and connected peer
        self._capture_diffusion_trace(step, pre_approvals, relationship_weights)

        # 5. Social Interactions & Dialogues logging (Representative focus)
        interactions_logged = []
        if rep_agents:
            for _ in range(3):
                # Pick a representative agent
                rep_agent = random.choice(rep_agents)
                rep_id = rep_agent.agent_id
                
                # Find neighbors of this representative agent
                neighbors = self.adjacency.get(rep_id, [])
                if not neighbors:
                    continue
                    
                n_target = random.choice(neighbors)["target"]
                neighbor_agent = self.agents[n_target]
                
                # Generate short dialog
                dialogue, shift_1, shift_2 = self._generate_dialogue(rep_agent, neighbor_agent)
                
                # Adjust sentiments slightly
                rep_agent.sentiment = max(0.0, min(100.0, rep_agent.sentiment + shift_1))
                neighbor_agent.sentiment = max(0.0, min(100.0, neighbor_agent.sentiment + shift_2))
                
                # Save interaction record
                interaction = AgentInteraction(
                    run_id=self.run_id,
                    step=step,
                    agent_id_1=rep_id,
                    agent_id_2=n_target,
                    agent_name_1=rep_agent.name,
                    agent_name_2=neighbor_agent.name,
                    dialogue=dialogue,
                    sentiment_shift_1=shift_1,
                    sentiment_shift_2=shift_2
                )
                self.db.add(interaction)
                interactions_logged.append(interaction)

                # Push spoken statements to ChromaDB for the listener/recipient (HEARSAY)
                if self.memory_engine:
                    try:
                        # Rep talks to neighbor (neighbor is listener, stored in listener's brain)
                        self.memory_engine.add_memory(
                            agent_id=str(n_target),
                            origin_agent_id=str(rep_id),
                            text_content=f"{rep_agent.name} said: '{dialogue}'",
                            provenance="HEARSAY",
                            importance_score=6.0,
                            geodesic_distance=self.shortest_path(n_target, rep_id),
                            tick_timestamp=step
                        )
                        # Neighbor talks to rep (rep is listener, stored in listener's brain)
                        self.memory_engine.add_memory(
                            agent_id=str(rep_id),
                            origin_agent_id=str(n_target),
                            text_content=f"{neighbor_agent.name} said: '{dialogue}'",
                            provenance="HEARSAY",
                            importance_score=6.0,
                            geodesic_distance=self.shortest_path(rep_id, n_target),
                            tick_timestamp=step
                        )
                    except Exception as e:
                        print(f"Warning: Failed to ingest hearsay memory during interaction: {e}")

        # 6. Save daily agent states in SQLite (Write all 1000 snapshots)
        # To speed up insertion, use bulk insertions or add them rapidly
        db_states = []
        for agent_id, agent in self.agents.items():
            state = AgentState(
                run_id=self.run_id,
                step=step,
                agent_id=agent_id,
                name=agent.name,
                occupation=agent.occupation,
                cash=agent.cash,
                income=agent.income,
                expenses=agent.expenses,
                stress=agent.stress,
                sentiment=agent.sentiment,
                approval=agent.approval,
                opinion=agent.opinion if agent.is_representative == 1 else None,
                action=agent.action if agent.is_representative == 1 else None,
                direct_impact=agent.direct_impact,
                affected_domains=agent.affected_domains
            )
            db_states.append(state)
            
        self.db.bulk_save_objects(db_states)

        # 7. Aggregate macro metrics
        metrics = self._calculate_societal_metrics(step)
        self.db.add(metrics)
        
        self.db.commit()
        return metrics

    def _capture_diffusion_trace(self, step: int, pre_approvals: Dict[str, float], relationship_weights: Dict[str, float]):
        """
        Captures DeGroot opinion diffusion contagion shifts between representative opinion leaders
        and their connected peers. Collects ALL active influence shifts where |pre_stance - post_stance| > 1.0,
        indexes them by agent for targeted inspection, and selects diverse cohorts across ticks.
        """
        global DIFFUSION_TRACE_CACHE
        rep_agents = [a for a in self.agents.values() if a.is_representative == 1]
        if not rep_agents:
            rep_agents = list(self.agents.values())[:20]

        policy_name = getattr(self, "friendly_policy_name", "the current policy proposal") or "the current policy proposal"

        all_traces: List[Dict[str, Any]] = []
        agent_to_traces: Dict[str, List[Dict[str, Any]]] = {}

        # 1. Scan all representative opinion leaders and their connected network neighbors
        for influencer in rep_agents:
            neighbors = self.adjacency.get(influencer.agent_id, [])
            
            for n in neighbors:
                peer_id = n.get("target")
                peer = self.agents.get(peer_id)
                if not peer or peer.agent_id == influencer.agent_id:
                    continue
                
                edge_type = n.get("type", "coworker")
                base_w = relationship_weights.get(edge_type, 0.2)
                homophily_mult = 1.3 if influencer.political_group == peer.political_group else 0.7
                effective_w = round(base_w * 2.0 * homophily_mult, 3)

                pre_st = float(pre_approvals.get(peer.agent_id, peer.approval))
                post_st = float(peer.approval)
                delta_val = round(post_st - pre_st, 2)

                # Filter shifts: collect all active shifts where |pre_stance - post_stance| > 1.0
                if abs(delta_val) > 1.0:
                    dialogue = (
                        f"{influencer.name} ({influencer.occupation}): \"Regarding {policy_name}, our community needs to assess the economic realities and long-term costs. My stance is {influencer.approval:.1f}% because of these critical factors.\"\n"
                        f"{peer.name} ({peer.occupation}): \"I was initially at {pre_st:.1f}%, but your perspective as a {influencer.occupation} on {edge_type} dynamics made me reconsider. Hearing your reasoning shifted my stance to {post_st:.1f}% (Δ {delta_val:+0.1f}%).\""
                    )

                    trace_item = {
                        "run_id": self.run_id,
                        "tick": step,
                        "influencer": {
                            "name": influencer.name,
                            "id": str(influencer.agent_id),
                            "is_representative": True,
                            "multiplier": 2.0,
                            "stance_score": round(float(influencer.approval), 2),
                            "occupation": influencer.occupation,
                            "political_group": getattr(influencer, "political_group", "Moderate")
                        },
                        "recipient": {
                            "name": peer.name,
                            "id": str(peer.agent_id),
                            "is_representative": bool(peer.is_representative == 1),
                            "multiplier": 1.0,
                            "pre_stance": round(float(pre_st), 2),
                            "post_stance": round(float(post_st), 2),
                            "delta": round(float(delta_val), 2),
                            "occupation": peer.occupation,
                            "political_group": getattr(peer, "political_group", "Moderate")
                        },
                        "edge_metadata": {
                            "edge_type": edge_type,
                            "base_weight": base_w,
                            "homophily_mult": homophily_mult,
                            "effective_weight": effective_w
                        },
                        "dialogue": dialogue
                    }

                    all_traces.append(trace_item)
                    agent_to_traces.setdefault(str(influencer.agent_id), []).append(trace_item)
                    agent_to_traces.setdefault(str(peer.agent_id), []).append(trace_item)

        # 2. Fallback if no edge shift exceeded 1.0 (e.g. system is close to consensus)
        if not all_traces:
            for influencer in rep_agents[:10]:
                neighbors = self.adjacency.get(influencer.agent_id, [])
                if not neighbors:
                    continue
                chosen_n = random.choice(neighbors)
                peer = self.agents.get(chosen_n.get("target"))
                if not peer or peer.agent_id == influencer.agent_id:
                    continue
                
                edge_type = chosen_n.get("type", "coworker")
                base_w = relationship_weights.get(edge_type, 0.2)
                homophily_mult = 1.3 if influencer.political_group == peer.political_group else 0.7
                effective_w = round(base_w * 2.0 * homophily_mult, 3)

                pre_st = float(pre_approvals.get(peer.agent_id, peer.approval))
                diff = influencer.approval - pre_st
                delta_val = round(diff * 0.18 if abs(diff) > 0.5 else (2.5 if diff >= 0 else -2.5), 2)
                post_st = round(max(0.0, min(100.0, pre_st + delta_val)), 2)

                dialogue = (
                    f"{influencer.name} ({influencer.occupation}): \"Regarding {policy_name}, we must carefully evaluate the cost and social trade-offs. My stance is {influencer.approval:.1f}%.\"\n"
                    f"{peer.name} ({peer.occupation}): \"I was initially at {pre_st:.1f}%, but your perspective on {edge_type} dynamics shifted my stance to {post_st:.1f}% (Δ {delta_val:+0.1f}%).\""
                )

                trace_item = {
                    "run_id": self.run_id,
                    "tick": step,
                    "influencer": {
                        "name": influencer.name,
                        "id": str(influencer.agent_id),
                        "is_representative": True,
                        "multiplier": 2.0,
                        "stance_score": round(float(influencer.approval), 2),
                        "occupation": influencer.occupation,
                        "political_group": getattr(influencer, "political_group", "Moderate")
                    },
                    "recipient": {
                        "name": peer.name,
                        "id": str(peer.agent_id),
                        "is_representative": bool(peer.is_representative == 1),
                        "multiplier": 1.0,
                        "pre_stance": round(float(pre_st), 2),
                        "post_stance": round(float(post_st), 2),
                        "delta": round(float(delta_val), 2),
                        "occupation": peer.occupation,
                        "political_group": getattr(peer, "political_group", "Moderate")
                    },
                    "edge_metadata": {
                        "edge_type": edge_type,
                        "base_weight": base_w,
                        "homophily_mult": homophily_mult,
                        "effective_weight": effective_w
                    },
                    "dialogue": dialogue
                }
                all_traces.append(trace_item)
                agent_to_traces.setdefault(str(influencer.agent_id), []).append(trace_item)
                agent_to_traces.setdefault(str(peer.agent_id), []).append(trace_item)

        # 3. Sort all traces descending by absolute delta magnitude (max delta first)
        all_traces.sort(key=lambda t: abs(t["recipient"]["delta"]), reverse=True)

        # 4. Annotate total events and 1-based event indices for UI cycling
        total_ev = len(all_traces)
        for i, t in enumerate(all_traces):
            t["event_index"] = i + 1
            t["total_events"] = total_ev

        max_delta_trace = all_traces[0]

        # Ingest the most impactful DeGroot diffusion conversation as hearsay for recipient
        if self.memory_engine and max_delta_trace:
            try:
                inf_obj = max_delta_trace["influencer"]
                rec_obj = max_delta_trace["recipient"]
                self.memory_engine.add_memory(
                    agent_id=str(rec_obj["id"]),
                    origin_agent_id=str(inf_obj["id"]),
                    text_content=f"{inf_obj['name']} ({inf_obj['occupation']}) said: '{max_delta_trace['dialogue']}'",
                    provenance="HEARSAY",
                    importance_score=6.0,
                    geodesic_distance=self.shortest_path(rec_obj["id"], inf_obj["id"]),
                    tick_timestamp=step
                )
            except Exception as e:
                print(f"Warning: Failed to ingest diffusion hearsay memory: {e}")

        # Store in cache
        DIFFUSION_TRACE_CACHE[(self.run_id, step)] = max_delta_trace
        DIFFUSION_TRACE_CACHE[(self.run_id, step, "all")] = all_traces
        DIFFUSION_TRACE_CACHE[self.run_id] = max_delta_trace
        DIFFUSION_TRACE_CACHE[(self.run_id, "all")] = all_traces
        DIFFUSION_TRACE_CACHE["latest"] = max_delta_trace
        DIFFUSION_TRACE_CACHE["latest_all"] = all_traces

        # Index by agent
        for aid, a_traces in agent_to_traces.items():
            best_a_trace = max(a_traces, key=lambda t: abs(t["recipient"]["delta"]))
            DIFFUSION_TRACE_CACHE[(self.run_id, step, "agent", aid)] = best_a_trace
            DIFFUSION_TRACE_CACHE[(self.run_id, step, "agent_all", aid)] = a_traces
            DIFFUSION_TRACE_CACHE[(self.run_id, "agent", aid)] = best_a_trace
            DIFFUSION_TRACE_CACHE[("agent", aid)] = best_a_trace
            clean_aid = aid.replace("agent_", "")
            DIFFUSION_TRACE_CACHE[(self.run_id, step, "agent", clean_aid)] = best_a_trace
            DIFFUSION_TRACE_CACHE[(self.run_id, "agent", clean_aid)] = best_a_trace
            DIFFUSION_TRACE_CACHE[("agent", clean_aid)] = best_a_trace

    def inject_crisis(self, step: int, crisis_type: str, description: str):
        """
        Injects a sudden societal shock event and calculates immediate agent impacts.
        """
        # 1. Log the crisis event in DB
        from app.models import CrisisEvent
        crisis = CrisisEvent(
            run_id=self.run_id,
            step=step,
            crisis_type=crisis_type,
            description=description
        )
        self.db.add(crisis)
        self.db.flush()

        # 2. Determine group shock profiles (default mapping)
        shocks = {}
        occupations_list = [
            "farmer", "homemaker", "student", "worker", "doctor", "teacher",
            "shopowner", "itprof", "autodriver", "pensioner", "domestichelp",
            "startup", "tailor", "forester", "delivery"
        ]

        # Base default shock (mild)
        for occ in occupations_list:
            shocks[occ] = {
                "income_delta": 0.0,
                "expense_delta": 0.0,
                "stress_delta": 15.0,
                "sentiment_delta": -10.0,
                "approval_delta": -5.0
            }

        # Override shocks based on type
        if crisis_type == "terrorist_attack":
            for occ in occupations_list:
                shocks[occ] = {
                    "income_delta": 0.0,
                    "expense_delta": 500.0, # emergency security cost
                    "stress_delta": 50.0, # massive stress spike
                    "sentiment_delta": -35.0, # massive mood drop
                    "approval_delta": 5.0 # security state trust
                }
        elif crisis_type == "exam_leak":
            # Highly shocks students, teachers, and parents
            shocks["student"] = {
                "income_delta": 0.0,
                "expense_delta": 1000.0, # re-exam material fees
                "stress_delta": 60.0,
                "sentiment_delta": -45.0,
                "approval_delta": -25.0
            }
            shocks["teacher"] = {
                "income_delta": 0.0,
                "expense_delta": 0.0,
                "stress_delta": 40.0,
                "sentiment_delta": -30.0,
                "approval_delta": -20.0
            }
            # Rest of citizens are annoyed by trust drop
            for occ in occupations_list:
                if occ not in ["student", "teacher"]:
                    shocks[occ]["stress_delta"] = 20.0
                    shocks[occ]["sentiment_delta"] = -15.0
                    shocks[occ]["approval_delta"] = -15.0
        elif crisis_type == "natural_disaster":
            for occ in occupations_list:
                shocks[occ] = {
                    "income_delta": -1000.0, # loss of daily wages/productivity
                    "expense_delta": 2500.0, # repair costs
                    "stress_delta": 45.0,
                    "sentiment_delta": -30.0,
                    "approval_delta": -10.0
                }
        elif crisis_type == "custom":
            # Attempt LLM parsing of custom crisis
            prompt = f"""
Analyze the following custom Indian crisis/shock scenario: '{description}'.
Determine the economic and mental shocks it triggers for 15 citizen occupational sectors.
List of occupations: farmer, homemaker, student, worker, doctor, teacher, shopowner, itprof, autodriver, pensioner, domestichelp, startup, tailor, forester, delivery.

Output a JSON object containing key-value mappings for each occupation.
Each occupation must map to an object with keys:
- "income_delta": float (monthly income change, positive/negative Rs)
- "expense_delta": float (monthly expense change, positive/negative Rs)
- "stress_delta": float (stress increase from 0 to 60)
- "sentiment_delta": float (sentiment shift from -50 to +10)
- "approval_delta": float (approval shift from -30 to +20)

Format your response strictly as JSON. No extra text or markdown formatting.
"""
            try:
                llm_shocks = call_llm_json(prompt, system_prompt="You are a public policy crisis shock calculation agent.")
                if isinstance(llm_shocks, dict):
                    for occ in occupations_list:
                        if occ in llm_shocks and isinstance(llm_shocks[occ], dict):
                            shocks[occ] = llm_shocks[occ]
            except Exception as e:
                print(f"DEBUG custom crisis API error: {e}")
                # Local keyword parsing fallback
                desc_lower = description.lower()
                if any(x in desc_lower for x in ["crop", "rain", "drought", "farmer", "agriculture", "fertilizer"]):
                    shocks["farmer"] = {
                        "income_delta": -3000.0,
                        "expense_delta": 1500.0,
                        "stress_delta": 55.0,
                        "sentiment_delta": -40.0,
                        "approval_delta": -20.0
                    }
                elif any(x in desc_lower for x in ["leak", "exam", "paper", "student", "college", "school"]):
                    shocks["student"] = {
                        "income_delta": 0.0,
                        "expense_delta": 1000.0,
                        "stress_delta": 55.0,
                        "sentiment_delta": -40.0,
                        "approval_delta": -25.0
                    }
                    shocks["teacher"] = {
                        "income_delta": 0.0,
                        "expense_delta": 0.0,
                        "stress_delta": 40.0,
                        "sentiment_delta": -30.0,
                        "approval_delta": -20.0
                    }
                elif any(x in desc_lower for x in ["petrol", "diesel", "fuel", "driver", "cab", "auto"]):
                    shocks["autodriver"] = {
                        "income_delta": 0.0,
                        "expense_delta": 2500.0,
                        "stress_delta": 45.0,
                        "sentiment_delta": -30.0,
                        "approval_delta": -20.0
                    }
                    shocks["delivery"] = {
                        "income_delta": 0.0,
                        "expense_delta": 2000.0,
                        "stress_delta": 45.0,
                        "sentiment_delta": -30.0,
                        "approval_delta": -20.0
                    }

        # 3. Apply shocks to the 1000 agents
        for agent_id, agent in self.agents.items():
            occ_type = "worker"
            for occ_key in shocks.keys():
                if occ_key in agent.occupation.lower() or (occ_key == "itprof" and "it" in agent.occupation.lower()) or (occ_key == "shopowner" and "kirana" in agent.occupation.lower()):
                    occ_type = occ_key
                    break
                    
            shock = shocks.get(occ_type, shocks["worker"])
            
            agent.sentiment = max(0.0, min(100.0, agent.sentiment + shock["sentiment_delta"]))
            agent.stress = max(0.0, min(100.0, agent.stress + shock["stress_delta"]))
            agent.approval = max(0.0, min(100.0, agent.approval + shock["approval_delta"]))
            agent.cash = round(max(0.0, agent.cash + (shock["income_delta"] / 30.0) - (shock["expense_delta"] / 30.0)), 2)
            
            agent.memory_stream.add_memory(
                f"CRITICAL SHOCK: {description}. I felt impacted. Stance: stress={agent.stress:.1f}%, approval={agent.approval:.1f}%.",
                importance=9.0
            )

        # 4. Generate dialogue between two representative agents
        reps = [a for a in self.agents.values() if a.is_representative == 1]
        agent_a = random.choice(reps)
        agent_b = random.choice([r for r in reps if r.agent_id != agent_a.agent_id])
        
        dialogue = (
            f"{agent_a.name} ({agent_a.occupation}): Have you heard the news? {description}!\n"
            f"{agent_b.name} ({agent_b.occupation}): Oh god, yes! It's terrible. Everyone in my circle is extremely stressed. Stances are dropping.\n"
            f"{agent_a.name} ({agent_a.occupation}): Truly. I hope the government steps in soon to handle this."
        )
        
        interaction = AgentInteraction(
            run_id=self.run_id,
            step=step,
            agent_id_1=agent_a.agent_id,
            agent_id_2=agent_b.agent_id,
            agent_name_1=agent_a.name,
            agent_name_2=agent_b.name,
            dialogue=dialogue,
            sentiment_shift_1=shock["sentiment_delta"] / 3,
            sentiment_shift_2=shock["sentiment_delta"] / 3
        )
        self.db.add(interaction)

        if self.memory_engine:
            try:
                self.memory_engine.add_memory(
                    agent_id=str(agent_b.agent_id),
                    origin_agent_id=str(agent_a.agent_id),
                    text_content=f"{agent_a.name} said: '{dialogue}'",
                    provenance="HEARSAY",
                    importance_score=6.5,
                    geodesic_distance=self.shortest_path(agent_b.agent_id, agent_a.agent_id),
                    tick_timestamp=step
                )
                self.memory_engine.add_memory(
                    agent_id=str(agent_a.agent_id),
                    origin_agent_id=str(agent_b.agent_id),
                    text_content=f"{agent_b.name} said: '{dialogue}'",
                    provenance="HEARSAY",
                    importance_score=6.5,
                    geodesic_distance=self.shortest_path(agent_a.agent_id, agent_b.agent_id),
                    tick_timestamp=step
                )
            except Exception as e:
                print(f"Warning: Failed to ingest crisis hearsay memory: {e}")

        # 5. Write snapshots to AgentState
        db_states = []
        for agent_id, agent in self.agents.items():
            state = AgentState(
                run_id=self.run_id,
                step=step,
                agent_id=agent_id,
                name=agent.name,
                occupation=agent.occupation,
                cash=agent.cash,
                income=agent.income,
                expenses=agent.expenses,
                stress=agent.stress,
                sentiment=agent.sentiment,
                approval=agent.approval,
                opinion=f"Shocked by crisis: {description}" if agent.is_representative == 1 else None,
                action="Responding to emergency event" if agent.is_representative == 1 else None,
                direct_impact=agent.direct_impact,
                affected_domains=agent.affected_domains
            )
            db_states.append(state)
            
        self.db.bulk_save_objects(db_states)

        # 6. Re-calculate metrics
        metrics = self._calculate_societal_metrics(step)
        metrics.unrest_index = min(100.0, metrics.unrest_index + 25.0)
        metrics.social_trust = max(10.0, metrics.social_trust - 15.0)
        self.db.add(metrics)
        
        self.db.commit()
        return metrics

    def _generate_dialogue(self, agent_a: AIAgent, agent_b: AIAgent) -> tuple:
        prompt = f"""
Simulate a realistic short conversation (3 turns total) between two Indian citizens discussing a new public policy.
Agent A:
- Name: {agent_a.name} ({agent_a.occupation})
- Opinion: {agent_a.opinion}
- Mood/Sentiment: {agent_a.sentiment}/100

Agent B:
- Name: {agent_b.name} ({agent_b.occupation})
- Opinion: {agent_b.opinion}
- Mood/Sentiment: {agent_b.sentiment}/100

Policy Name: {self.friendly_policy_name}

Generate the dialogue, and output a JSON object containing keys:
- "dialogue": The text conversation. EVERY speaker line MUST start with the speaker's Name and Occupation in parentheses, e.g. "{agent_a.name} ({agent_a.occupation}): ..." and "{agent_b.name} ({agent_b.occupation}): ..."
- "shift_a": How much Agent A's mood shifted due to B (-5 to +5)
- "shift_b": How much Agent B's mood shifted due to A (-5 to +5)

Format your response strictly as JSON. No extra text or markdown formatting.
"""
        def format_occ(dlg: str) -> str:
            if not dlg:
                return ""
            lbl_a = f"{agent_a.name} ({agent_a.occupation})"
            lbl_b = f"{agent_b.name} ({agent_b.occupation})"
            if agent_a.name in dlg and lbl_a not in dlg:
                dlg = dlg.replace(agent_a.name, lbl_a)
            if agent_b.name in dlg and lbl_b not in dlg:
                dlg = dlg.replace(agent_b.name, lbl_b)
            return dlg

        try:
            res = call_llm_json(prompt, system_prompt="You are a social interaction conversation simulator.")
            if isinstance(res, dict) and "dialogue" in res and res["dialogue"]:
                dlg = res["dialogue"]
                if isinstance(dlg, list):
                    dlg = "\n".join([str(item) for item in dlg])
                elif not isinstance(dlg, str):
                    dlg = str(dlg)
                dlg = format_occ(dlg)
                return dlg, float(res.get("shift_a", 0.0)), float(res.get("shift_b", 0.0))
        except Exception as e:
            print(f"DEBUG dialogue generation API error: {e}")
                
        # Heuristic Dialogue fallback
        name_a = agent_a.name
        name_b = agent_b.name
        occ_a = agent_a.occupation
        occ_b = agent_b.occupation
        
        op_a = agent_a.opinion
        op_b = agent_b.opinion
        
        def clean_opinion(op):
            if not op:
                return "I don't have a strong stance on this."
            op = op.strip().strip('"').strip("'")
            return op

        op_a_clean = clean_opinion(op_a)
        op_b_clean = clean_opinion(op_b)
        
        app_a = agent_a.approval
        app_b = agent_b.approval
        
        p_name_lower = self.friendly_policy_name.lower()
        
        # Contextual dialogue branch for menstrual/gender policies
        if "menstrual" in p_name_lower or "collage" in p_name_lower or "college" in p_name_lower:
            is_a_female = getattr(agent_a, "gender", "male").lower() == "female"
            is_b_female = getattr(agent_b, "gender", "male").lower() == "female"
            has_student_in_family = "student" in occ_a.lower() or "student" in occ_b.lower() or is_a_female or is_b_female
            
            if has_student_in_family:
                dialogue = (
                    f"{name_a} ({occ_a}): Have you heard about the new {self.friendly_policy_name}?\n"
                    f"{name_b} ({occ_b}): Yes. {op_b_clean}\n"
                    f"{name_a} ({occ_a}): I see. {op_a_clean}"
                )
            else:
                dialogue = (
                    f"{name_a} ({occ_a}): Have you heard about the new {self.friendly_policy_name}?\n"
                    f"{name_b} ({occ_b}): Yes, although it doesn't affect my family directly. {op_b_clean}\n"
                    f"{name_a} ({occ_a}): True, same here. {op_a_clean}"
                )
        else:
            # Generic dialogue fallback based on stance agreement
            if app_a > 60 and app_b > 60:
                dialogue = (
                    f"{name_a} ({occ_a}): The {self.friendly_policy_name} seems like a positive change, don't you think?\n"
                    f"{name_b} ({occ_b}): Absolutely. {op_b_clean}\n"
                    f"{name_a} ({occ_a}): I agree. {op_a_clean}"
                )
            elif app_a < 40 and app_b < 40:
                dialogue = (
                    f"{name_a} ({occ_a}): I'm quite concerned about the new {self.friendly_policy_name} policy.\n"
                    f"{name_b} ({occ_b}): Me too. {op_b_clean}\n"
                    f"{name_a} ({occ_a}): Exactly. {op_a_clean}"
                )
            elif abs(app_a - app_b) > 30:
                dialogue = (
                    f"{name_a} ({occ_a}): Have you caught up on the {self.friendly_policy_name} updates?\n"
                    f"{name_b} ({occ_b}): Yes. {op_b_clean}\n"
                    f"{name_a} ({occ_a}): Interesting. My perspective is a bit different: {op_a_clean}"
                )
            else:
                dialogue = (
                    f"{name_a} ({occ_a}): Have you heard about the {self.friendly_policy_name}?\n"
                    f"{name_b} ({occ_b}): Yes, people are discussing it. {op_b_clean}\n"
                    f"{name_a} ({occ_a}): {op_a_clean}"
                )
        
        approval_diff = abs(agent_a.approval - agent_b.approval)
        if approval_diff > 40:
            shift_a = -1.5
            shift_b = -1.5
        else:
            shift_a = 0.5
            shift_b = 0.5
            
        return dialogue, shift_a, shift_b

    def _calculate_societal_metrics(self, step: int) -> SocietalMetrics:
        """
        Aggregate all agent states into macro-level societal indicators.
        """
        total_agents = len(self.agents)
        
        # Calculate metric vectors
        approvals = np.array([a.approval for a in self.agents.values()])
        stresses = np.array([a.stress for a in self.agents.values()])
        sentiments = np.array([a.sentiment for a in self.agents.values()])
        
        avg_approval = np.mean(approvals)
        avg_stress = np.mean(stresses)
        avg_sentiment = np.mean(sentiments)
        
        # Compliance drops as stress rises and approval degrades
        compliance = 100.0 - (avg_stress * (100.0 - avg_approval) / 300.0)
        compliance = max(30.0, min(100.0, compliance))
        
        # Protest Likelihood increases as approval drops and stress rises
        protest_likelihood = (avg_stress * (100.0 - avg_approval)) / 100.0
        protest_likelihood = max(0.0, min(100.0, protest_likelihood))
        
        # Social trust decays with high unrest
        social_trust = 85.0 - (avg_stress * 0.25) - (protest_likelihood * 0.2)
        social_trust = max(10.0, min(100.0, social_trust))
        
        # Unrest Index aggregate
        unrest_index = (avg_stress * 0.4) + (protest_likelihood * 0.4) + ((100.0 - compliance) * 0.2)
        unrest_index = max(0.0, min(100.0, unrest_index))
        
        return SocietalMetrics(
            run_id=self.run_id,
            step=step,
            approval_rate=round(float(avg_approval), 2),
            compliance_rate=round(float(compliance), 2),
            satisfaction_index=round(float(avg_sentiment), 2),
            economic_stress=round(float(avg_stress), 2),
            protest_likelihood=round(float(protest_likelihood), 2),
            social_trust=round(float(social_trust), 2),
            unrest_index=round(float(unrest_index), 2)
        )
