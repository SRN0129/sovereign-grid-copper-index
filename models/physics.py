"""Physical and electrical engineering conservation calculations.

Enforces mass conservation for refined copper demand, electrical transmission
loss adjustments, and transformer MVA manufacturing capacity limits.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PhysicalDemandResult:
    """Physical engineering requirements implied by announced grid expansion targets."""

    gross_generation_required_gw: float
    required_transformer_mva: float
    copper_generation_kt: float
    copper_transmission_kt: float
    copper_transformers_kt: float
    total_copper_demand_kt: float
    net_primary_copper_required_kt: float
    lpt_capacity_deficit_ratio: float


def gross_generation_for_losses(net_target_gw: float, grid_loss_pct: float) -> float:
    """Compute gross generation GW needed to deliver net_target_gw after grid I^2*R losses."""
    if net_target_gw < 0:
        raise ValueError("net_target_gw must be non-negative.")
    if not (0.0 <= grid_loss_pct < 50.0):
        raise ValueError("grid_loss_pct must be between 0 and 50 percent.")
    loss_fraction = grid_loss_pct / 100.0
    return net_target_gw / (1.0 - loss_fraction)


def compute_physical_requirements(
    announced_new_gw: float,
    generation_mix_primary: str,
    announced_transmission_km: float,
    grid_loss_pct: float,
    domestic_lpt_capacity_mva_yr: float,
    horizon_years: int,
    engineering_defaults: dict,
) -> PhysicalDemandResult:
    """Convert announced power targets into copper mass (kt) and transformer MVA requirements."""
    if horizon_years <= 0:
        raise ValueError("horizon_years must be positive.")

    gross_gw = gross_generation_for_losses(announced_new_gw, grid_loss_pct)

    gen_map = engineering_defaults["copper_tonnes_per_mw_generation"]
    mix_key = generation_mix_primary.strip().lower()
    cu_t_per_mw = float(gen_map.get(mix_key, gen_map["mixed_grid"]))
    cu_t_per_km = float(engineering_defaults["copper_tonnes_per_km_hv_transmission"])
    cu_t_per_mva = float(engineering_defaults["copper_tonnes_per_mva_transformer"])
    mva_per_gw = float(engineering_defaults["mva_transformer_per_gw_expansion"])
    scrap_rate = float(engineering_defaults["secondary_scrap_recovery_rate"])

    required_mva = gross_gw * mva_per_gw
    # 1 GW = 1,000 MW; 1 kt = 1,000 metric tonnes -> GW * (tonnes/MW) = kt directly
    cu_gen_kt = gross_gw * cu_t_per_mw
    cu_tx_kt = (announced_transmission_km * cu_t_per_km) / 1000.0
    cu_lpt_kt = (required_mva * cu_t_per_mva) / 1000.0
    total_cu_kt = cu_gen_kt + cu_tx_kt + cu_lpt_kt
    net_primary_cu_kt = total_cu_kt * (1.0 - scrap_rate)

    total_domestic_lpt_mva = max(0.0, domestic_lpt_capacity_mva_yr) * horizon_years
    if required_mva <= 0:
        lpt_deficit_ratio = 0.0
    else:
        shortfall_mva = max(0.0, required_mva - total_domestic_lpt_mva)
        lpt_deficit_ratio = shortfall_mva / required_mva

    return PhysicalDemandResult(
        gross_generation_required_gw=round(gross_gw, 3),
        required_transformer_mva=round(required_mva, 2),
        copper_generation_kt=round(cu_gen_kt, 3),
        copper_transmission_kt=round(cu_tx_kt, 3),
        copper_transformers_kt=round(cu_lpt_kt, 3),
        total_copper_demand_kt=round(total_cu_kt, 3),
        net_primary_copper_required_kt=round(net_primary_cu_kt, 3),
        lpt_capacity_deficit_ratio=round(lpt_deficit_ratio, 4),
    )
