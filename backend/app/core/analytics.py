"""
KRATOS Simulation Analytics Module
Implements formal mathematical metrics to rigorously separate true bimodal polarization
from simple variance or unimodal dispersion:
1. Continuous Numeric Stance Mapping: [-2.0, +2.0]
2. Sarle's Bimodality Coefficient (BC) with finite-sample bias correction
3. Newman's Continuous Attribute Assortativity Coefficient across network edges
4. Demographic Occupation Cohort breakdowns and within-cohort heterogeneity.
"""

from typing import List, Dict, Tuple, Optional, Any, Union
import numpy as np
from scipy import stats

from app.schemas import (
    StanceType,
    AgentState,
    SimulationAnalytics,
    SimulationTickOutput
)


# Numeric Stance Mapping Contract
STANCE_TO_NUMERIC: Dict[StanceType, float] = {
    StanceType.STRONG_OPPOSE: -2.0,
    StanceType.LEAN_OPPOSE: -1.0,
    StanceType.NEUTRAL: 0.0,
    StanceType.LEAN_SUPPORT: 1.0,
    StanceType.STRONG_SUPPORT: 2.0,
}

NUMERIC_TO_STANCE_THRESHOLDS = [
    (-1.5, StanceType.STRONG_OPPOSE),
    (-0.5, StanceType.LEAN_OPPOSE),
    (0.5, StanceType.NEUTRAL),
    (1.5, StanceType.LEAN_SUPPORT),
    (float("inf"), StanceType.STRONG_SUPPORT),
]


def map_stance_to_numeric(stance: Union[StanceType, str, float]) -> float:
    """Maps a categorical StanceType or approval value to continuous float [-2.0, +2.0]."""
    if isinstance(stance, (int, float)):
        # If passed 0-100 approval:
        if 0.0 <= stance <= 100.0 and stance not in [-2.0, -1.0, 0.0, 1.0, 2.0]:
            return float((stance - 50.0) / 25.0)
        return float(stance)

    if isinstance(stance, str):
        try:
            stance = StanceType(stance)
        except ValueError:
            return 0.0

    return STANCE_TO_NUMERIC.get(stance, 0.0)


def map_numeric_to_stance(value: float) -> StanceType:
    """Maps a continuous score [-2.0, +2.0] into discrete StanceType."""
    for threshold, stance in NUMERIC_TO_STANCE_THRESHOLDS:
        if value <= threshold:
            return stance
    return StanceType.STRONG_SUPPORT


def compute_sarle_bimodality_coefficient(
    stances: Union[np.ndarray, List[float]]
) -> Tuple[float, bool, float, float]:
    r"""
    Computes Sarle's Bimodality Coefficient (BC):

    $$BC = \frac{\gamma^2 + 1}{\kappa + 3 \cdot \frac{(N-1)^2}{(N-2)(N-3)}}$$

    Where:
    - \gamma is the sample skewness (3rd standardized moment).
    - \kappa is the sample excess kurtosis (4th standardized moment - 3), such that
      \kappa + 3 * (N-1)^2 / ((N-2)(N-3)) represents the uncentered Pearson kurtosis with
      finite-sample correction.
    - If BC > 0.555 (5/9, the theoretical coefficient of a uniform distribution),
      the population has bifurcated into opposing attractor basins (is_polarized = True).
    - If BC <= 0.555, the dispersion represents simple variance or unimodal consensus (is_polarized = False).

    Returns:
        (bimodality_coefficient, is_polarized, skewness, kurtosis)
    """
    arr = np.asarray(stances, dtype=np.float64)
    N = len(arr)

    if N < 4:
        return 0.0, False, 0.0, 0.0

    variance = float(np.var(arr, ddof=1))
    if variance <= 1e-12:
        # Uniform point mass has no variance or polarization
        return 0.0, False, 0.0, 0.0

    # Calculate skewness gamma and excess kurtosis using unbiased sample statistics
    gamma = float(stats.skew(arr, bias=False))
    k_excess = float(stats.kurtosis(arr, fisher=True, bias=False))

    # Pearson uncentered kurtosis (without sample bias correction)
    m2 = np.mean((arr - np.mean(arr)) ** 2)
    m4 = np.mean((arr - np.mean(arr)) ** 4)
    kappa_pearson = float(m4 / (m2 ** 2)) if m2 > 0 else 3.0

    # Finite sample correction factor for uncentered kurtosis denominator
    sample_correction = 3.0 * ((N - 1) ** 2) / ((N - 2) * (N - 3))
    denominator = k_excess + sample_correction

    # Theoretical lower bound of kurtosis is gamma^2 + 1
    if denominator <= 0.0:
        bc = 1.0
    else:
        bc = (gamma ** 2 + 1.0) / denominator

    # Clamp BC within theoretical mathematical domain [0.0, 1.0]
    bc = max(0.0, min(1.0, float(bc)))
    is_polarized = bool(bc > 0.555)

    return bc, is_polarized, gamma, kappa_pearson


def compute_network_assortativity(
    stances: Union[np.ndarray, List[float]],
    adj_matrix: np.ndarray
) -> float:
    r"""
    Computes Newman's continuous attribute assortativity coefficient (r) across network edges:
    Quantifies the degree to which connected peers share similar policy stances (echo chambers).

    r = \frac{\sum_{i,j} A_{ij} (x_i - \mu_x)(x_j - \mu_y)}{\sqrt{\sum_{i,j} A_{ij}(x_i - \mu_x)^2 \sum_{i,j} A_{ij}(x_j - \mu_y)^2}}

    Returns:
        float r in [-1.0, +1.0], where:
        r > 0: Assortative mixing (agents form ideological echo chambers with like-minded peers).
        r = 0: Random mixing across edges.
        r < 0: Disassortative mixing (opposing viewpoints linked).
    """
    x = np.asarray(stances, dtype=np.float64)
    N = len(x)

    if adj_matrix is None or N <= 1:
        return 0.0

    adj = np.asarray(adj_matrix, dtype=np.float64)
    if adj.shape != (N, N):
        raise ValueError(f"Adjacency matrix shape {adj.shape} does not match agent count {N}")

    rows, cols = np.where(adj > 0)
    if len(rows) == 0:
        return 0.0

    weights = adj[rows, cols]
    total_w = np.sum(weights)
    if total_w <= 0:
        return 0.0

    x_i = x[rows]
    x_j = x[cols]

    # Weighted expectations
    mu_x = np.sum(weights * x_i) / total_w
    mu_y = np.sum(weights * x_j) / total_w

    dev_x = x_i - mu_x
    dev_y = x_j - mu_y

    var_x = np.sum(weights * (dev_x ** 2)) / total_w
    var_y = np.sum(weights * (dev_y ** 2)) / total_w

    if var_x <= 1e-12 or var_y <= 1e-12:
        return 0.0

    covariance = np.sum(weights * dev_x * dev_y) / total_w
    r = covariance / np.sqrt(var_x * var_y)

    return float(max(-1.0, min(1.0, r)))


def compute_society_analytics(
    agents: List[AgentState],
    adj_matrix: np.ndarray
) -> SimulationAnalytics:
    """
    Computes comprehensive mathematical, statistical, and topological analytics for the society:
    1. Continuous Stance Vector
    2. Variance & Mean
    3. Sarle's Bimodality Coefficient (BC) & Polarization Flag (BC > 0.555)
    4. Newman's Network Assortativity Coefficient
    5. Demographic Occupation Cohort Mean Stance and Heterogeneity (variance).
    """
    if not agents:
        empty_dist = {s: 0 for s in StanceType}
        return SimulationAnalytics(
            mean_stance=0.0,
            variance=0.0,
            bimodality_coefficient=0.0,
            is_polarized=False,
            network_assortativity=0.0,
            cohort_breakdown={},
            cohort_heterogeneity={},
            stance_distribution=empty_dist,
            skewness=0.0,
            kurtosis=3.0,
            agent_count=0,
            edge_count=0
        )

    # 1. Map all agent stances to continuous scores [-2.0, +2.0]
    stance_vals = np.array([a.current_stance.to_numeric() for a in agents], dtype=np.float64)
    N = len(agents)

    mean_stance = float(np.mean(stance_vals))
    variance = float(np.var(stance_vals, ddof=1)) if N > 1 else 0.0

    # 2. Sarle's Bimodality Coefficient
    bc, is_polarized, skewness, kurtosis = compute_sarle_bimodality_coefficient(stance_vals)

    # 3. Newman's Network Assortativity
    if adj_matrix is not None and adj_matrix.shape == (N, N):
        assortativity = compute_network_assortativity(stance_vals, adj_matrix)
        edge_count = int(np.count_nonzero(adj_matrix))
    else:
        assortativity = 0.0
        edge_count = 0

    # 4. Demographic Cohort Groupings
    cohort_stances: Dict[str, List[float]] = {}
    for agent, score in zip(agents, stance_vals):
        cohort = getattr(agent.profile, "occupation_cohort", "general")
        cohort_stances.setdefault(cohort, []).append(score)

    cohort_breakdown: Dict[str, float] = {}
    cohort_heterogeneity: Dict[str, float] = {}

    for cohort, vals in cohort_stances.items():
        arr_c = np.array(vals, dtype=np.float64)
        cohort_breakdown[cohort] = float(np.mean(arr_c))
        cohort_heterogeneity[cohort] = float(np.var(arr_c, ddof=1)) if len(arr_c) > 1 else 0.0

    # 5. Categorical Stance Distribution
    stance_distribution: Dict[StanceType, int] = {s: 0 for s in StanceType}
    for a in agents:
        stance_distribution[a.current_stance] = stance_distribution.get(a.current_stance, 0) + 1

    return SimulationAnalytics(
        mean_stance=round(mean_stance, 4),
        variance=round(variance, 4),
        bimodality_coefficient=round(bc, 4),
        is_polarized=is_polarized,
        network_assortativity=round(assortativity, 4),
        cohort_breakdown={k: round(v, 4) for k, v in cohort_breakdown.items()},
        cohort_heterogeneity={k: round(v, 4) for k, v in cohort_heterogeneity.items()},
        stance_distribution=stance_distribution,
        skewness=round(skewness, 4),
        kurtosis=round(kurtosis, 4),
        agent_count=N,
        edge_count=edge_count
    )


def build_tick_output(
    tick_number: int,
    policy_shock_description: str,
    analytics: SimulationAnalytics
) -> SimulationTickOutput:
    """Helper to convert SimulationAnalytics into SimulationTickOutput."""
    return SimulationTickOutput(
        tick_number=tick_number,
        policy_shock_description=policy_shock_description,
        stance_distribution=analytics.stance_distribution,
        variance=analytics.variance,
        bimodality_coefficient=analytics.bimodality_coefficient,
        is_polarized=analytics.is_polarized,
        network_assortativity=analytics.network_assortativity,
        cohort_heterogeneity=analytics.cohort_heterogeneity
    )
