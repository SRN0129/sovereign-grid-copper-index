"""Control-theory transport dead-time and political feedback lag model.

Treats sovereign grid and mineral expansion as a delayed response system:
1. Administrative permitting queue delay (tau_permit)
2. Power-equipment manufacturing queue delay (tau_hardware)
3. Physical construction duration (tau_construction)
4. Social litigation expected delay (tau_litigation)
5. Pre-election electricity tariff freeze feedback dampening
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ControlLagResult:
    """Outputs of the control-theory delay and political feedback calculation."""

    tariff_freeze_probability: float
    effective_budget_execution_ratio: float
    total_delivery_time_months: float
    expected_delay_beyond_base_months: float
    physically_realizable_share: float


def logistic_tariff_freeze_probability(
    electricity_cpi_yoy_pct: float,
    median_wage_growth_yoy_pct: float,
    months_to_election: float,
    historical_freeze_count_10yr: int,
    params: dict,
) -> float:
    """Estimate probability of a politically motivated utility tariff freeze or cap.

    When household electricity inflation exceeds median wage growth inside the
    pre-election window, governments with prior freeze history face a sharply
    higher probability of capping utility revenues, reducing grid capital spend.
    """
    real_power_squeeze = electricity_cpi_yoy_pct - median_wage_growth_yoy_pct
    k = float(params["tariff_freeze_logistic_k"])
    threshold = float(params["tariff_freeze_cpi_threshold_pct"])
    window = float(params["election_window_months"])

    election_proximity_boost = 1.0 if 0.0 <= months_to_election <= window else 0.35
    history_boost = min(1.5, 0.25 * max(0, historical_freeze_count_10yr))
    exponent = -k * ((real_power_squeeze - threshold) * election_proximity_boost + history_boost)
    prob = 1.0 / (1.0 + math.exp(exponent))
    return round(min(max(prob, 0.0), 1.0), 4)


def compute_control_lag(
    median_permitting_months: float,
    transformer_lead_time_months: float,
    base_construction_months: float,
    court_injunction_active: bool,
    raw_budget_execution_ratio: float,
    electricity_cpi_yoy_pct: float,
    median_wage_growth_yoy_pct: float,
    months_to_election: float,
    historical_freeze_count_10yr: int,
    horizon_months: float,
    params: dict,
) -> ControlLagResult:
    """Compute effective dead-time lag and realizable delivery share over the horizon."""
    freeze_prob = logistic_tariff_freeze_probability(
        electricity_cpi_yoy_pct=electricity_cpi_yoy_pct,
        median_wage_growth_yoy_pct=median_wage_growth_yoy_pct,
        months_to_election=months_to_election,
        historical_freeze_count_10yr=historical_freeze_count_10yr,
        params=params,
    )

    capex_penalty = float(params["tariff_freeze_capex_penalty_pct"])
    effective_budget_ratio = max(
        0.10, min(1.0, raw_budget_execution_ratio * (1.0 - freeze_prob * capex_penalty))
    )

    overlap = float(params["hardware_overlap_factor"])
    litigation_months = (
        float(params["court_injunction_expected_delay_months"])
        if court_injunction_active
        else 0.0
    )

    # Hardware manufacturing can partially overlap with permitting/construction
    effective_hardware_delay = transformer_lead_time_months * (1.0 - overlap)
    total_delivery_months = (
        max(0.0, median_permitting_months)
        + max(0.0, effective_hardware_delay)
        + max(0.0, base_construction_months)
        + litigation_months
    )

    # Expected delay beyond an idealized frictionless baseline (12m permit + 12m hw*overlap + base)
    ideal_months = 12.0 + 12.0 * (1.0 - overlap) + base_construction_months
    delay_beyond_base = max(0.0, total_delivery_months - ideal_months)

    # Steady-state queuing throughput attenuation for an active multi-year pipeline:
    # Projects already in flight continue energizing while added dead-time throttles
    # delivery velocity according to T_ideal / (T_ideal + damping * delay_beyond_base).
    # Private capital absorbs part of generation spend when public grid budgets lag.
    if horizon_months <= 0:
        raise ValueError("horizon_months must be positive.")
    damping = float(params.get("queuing_delay_damping", 0.50))
    pub_weight = float(params.get("public_budget_share_weight", 0.50))

    time_realization = ideal_months / (ideal_months + damping * delay_beyond_base)
    fiscal_factor = (1.0 - pub_weight) + pub_weight * effective_budget_ratio
    physically_realizable_share = round(
        max(0.15, min(1.0, time_realization * fiscal_factor)), 4
    )

    return ControlLagResult(
        tariff_freeze_probability=freeze_prob,
        effective_budget_execution_ratio=round(effective_budget_ratio, 4),
        total_delivery_time_months=round(total_delivery_months, 2),
        expected_delay_beyond_base_months=round(delay_beyond_base, 2),
        physically_realizable_share=physically_realizable_share,
    )
