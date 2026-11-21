# Methodology: Physical Conservation, Control Lag, and Governance Scoring

## 1. Physical and Electronics Conservation (`models/physics.py`)

To deliver net grid capacity `GW_net` across an electrical network with average technical transmission and distribution loss fraction `l`, gross generation required is:

```text
GW_gross = GW_net / (1 - l)
```

Total implied copper demand (kilotonnes) over the 7-year horizon sums three engineering components:

1. **Generation copper:** `GW_gross * copper_tonnes_per_mw(generation_mix)`
2. **Transmission copper:** `(transmission_km * copper_tonnes_per_km_hv) / 1000`
3. **Transformer copper:** `(GW_gross * mva_per_gw * copper_tonnes_per_mva) / 1000`

Net primary copper demand adjusts total copper demand by the documented secondary scrap recovery fraction `s`:

```text
Copper_primary_kt = Copper_total_kt * (1 - s)
```

Large Power Transformer (LPT) manufacturing deficit ratio measures the share of required transformer MVA over the 7-year horizon that domestic factory capacity cannot fulfill without external imports.

## 2. Control-Theory Dead-Time and Political Feedback (`models/control_lag.py`)

Sovereign infrastructure responds to announcements after four sequential or partially overlapping delays:

```text
tau_total = tau_permit + tau_hardware * (1 - overlap_factor) + tau_construction + tau_litigation
```

To incorporate political psychology and utility governance directly into capital execution, pre-election electricity tariff freeze risk is modeled with a logistic function of real household electricity squeeze (`electricity_cpi_yoy_pct - median_wage_growth_yoy_pct`), election proximity (months to next national election), and historical freeze count over the past 10 years. Higher freeze probability reduces effective budget execution.

Because national grids operate as continuous multi-year queues with projects already in flight rather than cold-start single builds, realizable capacity over the 7-year horizon follows a steady-state queuing throughput transfer function coupled with a public-private fiscal execution factor:

```text
time_realization = T_ideal / (T_ideal + damping * delay_beyond_base)
fiscal_factor    = (1 - public_weight) + public_weight * effective_budget_ratio
realizable_share = clip(time_realization * fiscal_factor, 0.15, 1.00)
```

With `damping = 0.50` and `public_weight = 0.50` stored transparently in `models/assumptions.json`, countries with severe permitting and transformer delays continue energizing previously permitted projects at a reduced throughput rate rather than collapsing unrealistically to zero, while private generation investment partially offsets public grid budget shortfalls.

## 3. Composite Execution Lag Score (`models/calculate_index.py`)

Each indicator is mapped linearly onto `[0, 100]` using explicit bounds stored in `models/assumptions.json`. The composite score weights four independent constraint domains:

```text
Execution_Lag_Score = 0.30 * P_phys + 0.30 * G_reg + 0.20 * F_budget + 0.20 * S_social
```

* `P_phys` (30%): Transformer lead times, grid queue non-completion rate, and LPT capacity deficit ratio.
* `G_reg` (30%): Median statutory permitting duration plus active mineral or equipment export control penalty.
* `F_budget` (20%): Shortfall between announced grid budgets and effective capital disbursement.
* `S_social` (20%): Documented community disruption incidents, household electricity price squeeze, and logistic tariff-freeze probability.

## 4. Scenario Stress Tests and Monte Carlo Uncertainty

The engine evaluates three deterministic regimes (`baseline`, `tight_policy`, `social_fiscal_backlash`) and executes 1,000 reproducible Monte Carlo draws (fixed seed in `models/assumptions.json`) across permitting lag, hardware lead times, and effective budget execution to output `P10`, `P50`, and `P90` realizable capacity bounds.
