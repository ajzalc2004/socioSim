"""
KRATOS Data Contracts & Validation Schemas (Pydantic v2)
Defines the mathematical, agent demographic, topological, vector memory,
and simulation analytics data contracts for the KRATOS multi-agent engine.
"""

from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator


class StanceType(str, Enum):
    """
    Categorical stance of an agent regarding a policy shock directive.
    Mapped to formal interval values:
    STRONG_OPPOSE = -2.0, LEAN_OPPOSE = -1.0, NEUTRAL = 0.0,
    LEAN_SUPPORT = 1.0, STRONG_SUPPORT = 2.0.
    """
    STRONG_OPPOSE = "STRONG_OPPOSE"
    LEAN_OPPOSE = "LEAN_OPPOSE"
    NEUTRAL = "NEUTRAL"
    LEAN_SUPPORT = "LEAN_SUPPORT"
    STRONG_SUPPORT = "STRONG_SUPPORT"

    def to_numeric(self) -> float:
        """Converts categorical stance to continuous numeric score [-2.0, +2.0]."""
        mapping = {
            StanceType.STRONG_OPPOSE: -2.0,
            StanceType.LEAN_OPPOSE: -1.0,
            StanceType.NEUTRAL: 0.0,
            StanceType.LEAN_SUPPORT: 1.0,
            StanceType.STRONG_SUPPORT: 2.0,
        }
        return mapping[self]

    @classmethod
    def from_numeric(cls, value: float) -> "StanceType":
        """Maps a continuous score [-2.0, +2.0] into a categorical StanceType."""
        if value <= -1.5:
            return cls.STRONG_OPPOSE
        elif value <= -0.5:
            return cls.LEAN_OPPOSE
        elif value <= 0.5:
            return cls.NEUTRAL
        elif value <= 1.5:
            return cls.LEAN_SUPPORT
        else:
            return cls.STRONG_SUPPORT

    @classmethod
    def from_approval(cls, approval_pct: float) -> "StanceType":
        """Maps a 0-100 approval percentage into discrete StanceType."""
        if approval_pct >= 75.0:
            return cls.STRONG_SUPPORT
        elif approval_pct >= 55.0:
            return cls.LEAN_SUPPORT
        elif approval_pct >= 45.0:
            return cls.NEUTRAL
        elif approval_pct >= 25.0:
            return cls.LEAN_OPPOSE
        else:
            return cls.STRONG_OPPOSE


class ProvenanceType(str, Enum):
    """
    Provenance tracking for social contagion and information diffusion.
    - DIRECT_OBSERVATION: First-hand experience or official policy impact.
    - HEARSAY: Rumor, peer opinion, or secondary transmission across social graph edges.
    """
    DIRECT_OBSERVATION = "DIRECT_OBSERVATION"
    HEARSAY = "HEARSAY"


class DemographicProfile(BaseModel):
    """
    Demographic profile characterizing an individual simulated citizen.
    Data-grounded stratification by age, income, occupation, district, and anxiety.
    """
    model_config = ConfigDict(extra="ignore")

    age: int = Field(..., ge=0, le=120, description="Age in years")
    income_bracket: str = Field(..., description="Income bracket tier (e.g., '<₹25k', '₹25k-₹50k', '>₹100k')")
    occupation_cohort: str = Field(..., description="Occupation cohort or sector (e.g., 'farmer', 'student', 'itprof')")
    geographic_district: str = Field(..., description="Administrative or municipal geographic district")
    baseline_anxiety_score: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Psychological anxiety baseline score on a 0-100 scale"
    )


class MemoryItem(BaseModel):
    """
    Episodic memory record stored in the agent's graph-aware vector memory stream.
    Retrieved via composite semantic similarity, temporal recency decay,
    subjective stance importance, and geodesic network proximity.
    """
    model_config = ConfigDict(extra="ignore")

    memory_id: str = Field(..., description="Unique memory UUID or identifier")
    agent_id: str = Field(..., description="Identifier of the agent holding this memory")
    tick_timestamp: int = Field(..., ge=0, description="Simulation tick at which the memory occurred")
    text_content: str = Field(..., description="Verbatim observation, dialogue, or news headline")
    importance_score: float = Field(
        ...,
        ge=1.0,
        le=10.0,
        description="Subjective emotional/cognitive salience on a 1.0 to 10.0 scale"
    )
    provenance: ProvenanceType = Field(
        ...,
        description="DIRECT_OBSERVATION for direct experiences; HEARSAY for peer rumors"
    )
    origin_agent_id: str = Field(
        ...,
        description="Identifier of agent who originated this information"
    )
    geodesic_distance: int = Field(
        0,
        ge=0,
        description="Network shortest path distance from origin agent (0 for direct personal experience)"
    )
    embedding: Optional[List[float]] = Field(
        default=None,
        description="Dense vector embedding representation (e.g. 384-dim all-MiniLM-L6-v2)"
    )

    @field_validator("importance_score")
    @classmethod
    def validate_importance(cls, v: float) -> float:
        if not (1.0 <= v <= 10.0):
            raise ValueError("importance_score must be between 1.0 and 10.0")
        return v


class AgentState(BaseModel):
    """
    Dynamic simulation state of an agent at a given simulation round.
    """
    model_config = ConfigDict(extra="ignore")

    agent_id: str = Field(..., description="Unique agent identifier")
    profile: DemographicProfile = Field(..., description="Static demographic profile")
    current_stance: StanceType = Field(..., description="Current policy stance category")
    anxiety_score: float = Field(
        ...,
        ge=0.0,
        le=100.0,
        description="Current psychological anxiety level (0-100)"
    )
    peer_neighbor_ids: List[str] = Field(
        default_factory=list,
        description="List of immediate 1-hop social network neighbor agent IDs"
    )


class SimulationTickOutput(BaseModel):
    """
    Macro-level simulation round output containing statistical polarization metrics,
    topological network assortativity, and demographic heterogeneity.
    """
    model_config = ConfigDict(extra="ignore")

    tick_number: int = Field(..., ge=0, description="Chronological simulation tick number")
    policy_shock_description: str = Field(..., description="Summary of the active policy shock")
    stance_distribution: Dict[StanceType, int] = Field(
        ...,
        description="Counts of agents categorized under each StanceType"
    )
    variance: float = Field(..., description="Total societal variance in continuous stance values")
    bimodality_coefficient: float = Field(
        ...,
        description="Sarle's Bimodality Coefficient (BC) quantifying bifurcation into opposing attractor basins"
    )
    is_polarized: bool = Field(
        ...,
        description="True if BC > 0.555 (structural bimodal polarization), False if unimodal/simple variance"
    )
    network_assortativity: float = Field(
        ...,
        description="Newman's continuous attribute assortativity coefficient measuring echo-chamber homophily"
    )
    cohort_heterogeneity: Dict[str, float] = Field(
        ...,
        description="Within-cohort stance variance grouped by occupation cohorts"
    )


class SimulationAnalytics(BaseModel):
    """
    Comprehensive society analytics payload summarizing statistical and topological metrics.
    """
    model_config = ConfigDict(extra="ignore")

    mean_stance: float = Field(..., description="Societal mean continuous stance score [-2.0, +2.0]")
    variance: float = Field(..., description="Variance in continuous stance scores")
    bimodality_coefficient: float = Field(..., description="Sarle's Bimodality Coefficient")
    is_polarized: bool = Field(..., description="True if BC > 0.555, indicating structural bimodal bifurcation")
    network_assortativity: float = Field(
        ...,
        description="Newman's attribute assortativity coefficient across social network edges"
    )
    cohort_breakdown: Dict[str, float] = Field(
        ...,
        description="Mean continuous stance score grouped by occupation cohorts"
    )
    cohort_heterogeneity: Dict[str, float] = Field(
        ...,
        description="Stance variance within each occupation cohort"
    )
    stance_distribution: Dict[StanceType, int] = Field(
        ...,
        description="Count of agents per stance category"
    )
    skewness: float = Field(..., description="Sample skewness (gamma) of stances")
    kurtosis: float = Field(..., description="Sample Pearson kurtosis (kappa) of stances")
    agent_count: int = Field(..., description="Total number of evaluated agents")
    edge_count: int = Field(..., description="Total number of social network edges evaluated")


# Request & Response contracts for API endpoints
class TickRequest(BaseModel):
    """Request payload to advance the simulation by one tick."""
    model_config = ConfigDict(extra="ignore")

    run_id: Optional[int] = Field(default=None, description="Optional target simulation run ID")
    policy_shock_description: Optional[str] = Field(
        default="Standard policy evaluation round",
        description="Description or directive of the policy shock"
    )
    step: Optional[int] = Field(default=None, description="Explicit target step index (auto-increments if None)")


class RecallRequest(BaseModel):
    """Request payload for graph-aware agent memory recall."""
    model_config = ConfigDict(extra="ignore")

    query: str = Field(..., description="Search query or contextual cue for memory retrieval")
    k: int = Field(default=3, ge=1, le=20, description="Number of deduplicated memories to return")
    lambda_mmr: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="MMR diversity trade-off (1.0 = pure relevance, 0.0 = maximal diversity)"
    )
    current_tick: Optional[int] = Field(
        default=None,
        description="Current simulation tick for exponential recency decay calculation"
    )


class ScoredMemoryResponse(BaseModel):
    """Scored memory item returned from MMR retrieval with composite metric breakdown."""
    model_config = ConfigDict(extra="ignore")

    memory: MemoryItem = Field(..., description="The recalled memory item")
    score: float = Field(..., description="Composite graph-aware retrieval score")
    relevance_score: float = Field(..., description="Cosine semantic similarity score")
    recency_score: float = Field(..., description="Exponential recency decay score")
    importance_score_norm: float = Field(..., description="Normalized importance score [0.1, 1.0]")
    graph_score: float = Field(..., description="Network proximity score [0.0, 1.0]")


class RecallResponse(BaseModel):
    """API response model for agent memory recall."""
    model_config = ConfigDict(extra="ignore")

    agent_id: str = Field(..., description="Agent whose memory stream was queried")
    query: str = Field(..., description="Original search query")
    current_tick: int = Field(..., description="Reference simulation tick used for decay")
    memories: List[ScoredMemoryResponse] = Field(..., description="Ranked, deduplicated memory results")
