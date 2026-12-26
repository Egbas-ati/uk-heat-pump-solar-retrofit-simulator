"""Monthly screening model for UK heat-pump, fabric, solar PV and battery retrofits.

This is an auditable first-pass model, not an RdSAP/SBEM assessment or an
MCS heat-pump design.  Inputs, published factors, assumptions and calculated
outputs are kept separate in :func:`assumptions_register`.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import math
import random
from statistics import quantiles
from typing import Dict, Iterable, List

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
# Illustrative North-West England monthly means / profile weights.  They are
# assumptions for screening, not measured weather for a particular address.
OUTDOOR_C = [5.0, 5.5, 7.0, 9.0, 12.0, 15.0, 17.0, 17.0, 14.5, 11.0, 7.5, 5.5]
SOLAR_WEIGHTS = [0.025, 0.045, 0.080, 0.115, 0.140, 0.145, 0.140, 0.120, 0.085, 0.055, 0.030, 0.020]
HOUSEHOLD_WEIGHTS = [0.092, 0.085, 0.087, 0.082, 0.079, 0.076, 0.075, 0.076, 0.080, 0.085, 0.089, 0.094]


@dataclass(frozen=True)
class RetrofitInputs:
    property_type: str = "3-bed semi-detached"
    location: str = "Crewe / North West England"
    floor_area_m2: float = 95.0
    annual_space_heat_kwh: float = 9300.0
    annual_hot_water_kwh: float = 2200.0
    heat_loss_coefficient_w_per_k: float = 185.0
    heating_degree_days: float = 2100.0
    indoor_temp_c: float = 21.0
    design_outdoor_temp_c: float = -3.0
    fabric_improvement_percent: float = 20.0
    boiler_efficiency: float = 0.88
    heat_pump_scop_at_45c: float = 3.20
    flow_temperature_c: float = 45.0
    solar_kwp: float = 4.0
    solar_specific_yield_kwh_per_kwp: float = 850.0
    roof_azimuth_degrees: float = 180.0  # 180 = south
    roof_tilt_degrees: float = 35.0
    shading_loss_percent: float = 5.0
    battery_kwh: float = 5.0
    battery_usable_fraction: float = 0.90
    battery_round_trip_efficiency: float = 0.88
    battery_max_cycles_per_day: float = 1.0
    solar_coincidence_factor: float = 0.55
    household_electricity_kwh: float = 2700.0
    electricity_price_gbp_per_kwh: float = 0.3269
    gas_price_gbp_per_kwh: float = 0.1096
    export_price_gbp_per_kwh: float = 0.15
    electricity_standing_charge_gbp_per_day: float = 0.5477
    gas_standing_charge_gbp_per_day: float = 0.2965
    fabric_capex_gbp: float = 4500.0
    heat_pump_capex_gbp: float = 13500.0
    solar_capex_gbp: float = 6500.0
    battery_capex_gbp: float = 4500.0
    grant_gbp: float = 7500.0
    boiler_replacement_capex_gbp: float = 3000.0
    heat_pump_replacement_capex_gbp: float = 9000.0
    battery_replacement_capex_gbp: float = 3500.0
    gas_maintenance_gbp_per_year: float = 180.0
    heat_pump_maintenance_gbp_per_year: float = 220.0
    solar_maintenance_gbp_per_year: float = 80.0
    battery_maintenance_gbp_per_year: float = 40.0
    horizon_years: int = 20
    discount_rate: float = 0.035
    energy_price_escalation: float = 0.02
    boiler_lifetime_years: int = 12
    heat_pump_lifetime_years: int = 15
    battery_lifetime_years: int = 12
    electricity_carbon_kg_per_kwh: float = 0.13096
    gas_carbon_kg_per_kwh: float = 0.18231
    grid_carbon_annual_reduction: float = 0.02
    embodied_fabric_kgco2e: float = 600.0
    embodied_heat_pump_kgco2e: float = 1200.0
    embodied_solar_kgco2e: float = 1800.0
    embodied_battery_kgco2e: float = 900.0
    embodied_boiler_kgco2e: float = 500.0

    def validate(self) -> None:
        positive = [
            "floor_area_m2", "annual_space_heat_kwh", "annual_hot_water_kwh",
            "heat_loss_coefficient_w_per_k", "heating_degree_days",
            "heat_pump_scop_at_45c", "solar_kwp", "battery_kwh",
            "household_electricity_kwh", "horizon_years",
        ]
        for name in positive:
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")
        fractions = [
            "boiler_efficiency", "battery_usable_fraction",
            "battery_round_trip_efficiency", "solar_coincidence_factor",
        ]
        for name in fractions:
            if not 0 < getattr(self, name) <= 1:
                raise ValueError(f"{name} must be in (0, 1]")
        if not 0 <= self.fabric_improvement_percent < 100:
            raise ValueError("fabric_improvement_percent must be in [0, 100)")
        if not 0 <= self.shading_loss_percent < 100:
            raise ValueError("shading_loss_percent must be in [0, 100)")
        if self.indoor_temp_c <= self.design_outdoor_temp_c:
            raise ValueError("indoor temperature must exceed design outdoor temperature")


@dataclass(frozen=True)
class OptionSpec:
    key: str
    name: str
    fabric: bool
    heat_pump: bool
    solar: bool
    battery: bool


OPTIONS = [
    OptionSpec("existing_gas", "Existing gas boiler", False, False, False, False),
    OptionSpec("fabric_gas", "Fabric improvements + gas boiler", True, False, False, False),
    OptionSpec("heat_pump", "Fabric + air-source heat pump", True, True, False, False),
    OptionSpec("heat_pump_solar", "Heat pump + solar PV", True, True, True, False),
    OptionSpec("heat_pump_solar_battery", "Heat pump + solar PV + battery", True, True, True, True),
]


def orientation_factor(azimuth_degrees: float) -> float:
    """Relative yield factor; 180 degrees is south-facing."""
    deviation = abs((azimuth_degrees - 180.0 + 180.0) % 360.0 - 180.0)
    return max(0.50, 1.0 - 0.0022 * deviation - 0.000012 * deviation**2)


def tilt_factor(tilt_degrees: float) -> float:
    return max(0.70, 1.0 - 0.00007 * (tilt_degrees - 35.0) ** 2)


def annual_solar_generation_kwh(inputs: RetrofitInputs) -> float:
    inputs.validate()
    return (
        inputs.solar_kwp
        * inputs.solar_specific_yield_kwh_per_kwp
        * orientation_factor(inputs.roof_azimuth_degrees)
        * tilt_factor(inputs.roof_tilt_degrees)
        * (1.0 - inputs.shading_loss_percent / 100.0)
    )


def monthly_cop(outdoor_c: float, inputs: RetrofitInputs, hot_water: bool = False) -> float:
    """Seasonal COP curve calibrated so the default effective SCOP is ~3.2."""
    cop = 2.50 + 0.11 * outdoor_c
    cop *= inputs.heat_pump_scop_at_45c / 3.20
    cop *= max(0.55, 1.0 - 0.022 * (inputs.flow_temperature_c - 45.0))
    if hot_water:
        cop -= 0.35  # higher cylinder temperature
    return min(5.5, max(1.4, cop))


def peak_heat_load_kw(inputs: RetrofitInputs, after_fabric: bool = True) -> float:
    inputs.validate()
    factor = 1.0 - inputs.fabric_improvement_percent / 100.0 if after_fabric else 1.0
    return (
        inputs.heat_loss_coefficient_w_per_k
        * factor
        * (inputs.indoor_temp_c - inputs.design_outdoor_temp_c)
        / 1000.0
    )


def recommended_heat_pump_kw(inputs: RetrofitInputs) -> float:
    """Peak load plus 10% screening allowance, rounded up to nearest 0.5 kW."""
    return math.ceil(peak_heat_load_kw(inputs, True) * 1.10 * 2.0) / 2.0


def _normalised(weights: Iterable[float]) -> List[float]:
    values = list(weights)
    total = sum(values)
    return [v / total for v in values]


def monthly_simulation(inputs: RetrofitInputs, option: OptionSpec) -> List[Dict[str, float | str]]:
    inputs.validate()
    fabric_factor = 1.0 - inputs.fabric_improvement_percent / 100.0 if option.fabric else 1.0
    hdd_weights = _normalised(max(15.5 - t, 0.0) * d for t, d in zip(OUTDOOR_C, DAYS))
    solar_weights = _normalised(SOLAR_WEIGHTS)
    household_weights = _normalised(HOUSEHOLD_WEIGHTS)
    annual_solar = annual_solar_generation_kwh(inputs) if option.solar else 0.0
    rows: List[Dict[str, float | str]] = []

    for i, month in enumerate(MONTHS):
        space_heat = inputs.annual_space_heat_kwh * fabric_factor * hdd_weights[i]
        hot_water = inputs.annual_hot_water_kwh * DAYS[i] / 365.0
        useful_heat = space_heat + hot_water
        household_elec = inputs.household_electricity_kwh * household_weights[i]
        gas_kwh = 0.0
        heat_pump_elec = 0.0
        cop = 0.0
        if option.heat_pump:
            cop_space = monthly_cop(OUTDOOR_C[i], inputs, False)
            cop_water = monthly_cop(OUTDOOR_C[i], inputs, True)
            heat_pump_elec = space_heat / cop_space + hot_water / cop_water
            cop = useful_heat / heat_pump_elec if heat_pump_elec else 0.0
        else:
            gas_kwh = useful_heat / inputs.boiler_efficiency

        electricity_demand = household_elec + heat_pump_elec
        solar = annual_solar * solar_weights[i]
        direct_self = min(solar, electricity_demand) * inputs.solar_coincidence_factor
        surplus = solar - direct_self
        remaining_demand = electricity_demand - direct_self
        battery_charge = 0.0
        battery_discharge = 0.0
        if option.battery:
            monthly_charge_cap = (
                inputs.battery_kwh
                * inputs.battery_usable_fraction
                * DAYS[i]
                * inputs.battery_max_cycles_per_day
            )
            battery_charge = min(surplus, monthly_charge_cap)
            battery_discharge = min(
                remaining_demand,
                battery_charge * inputs.battery_round_trip_efficiency,
            )
            # If demand cannot absorb all stored energy, only charge what is used.
            if battery_discharge < battery_charge * inputs.battery_round_trip_efficiency:
                battery_charge = battery_discharge / inputs.battery_round_trip_efficiency
        export = solar - direct_self - battery_charge
        grid_import = electricity_demand - direct_self - battery_discharge
        rows.append({
            "month": month,
            "outdoor_temp_c": OUTDOOR_C[i],
            "space_heat_kwh": space_heat,
            "hot_water_kwh": hot_water,
            "useful_heat_kwh": useful_heat,
            "cop": cop,
            "heat_pump_electricity_kwh": heat_pump_elec,
            "household_electricity_kwh": household_elec,
            "electricity_demand_kwh": electricity_demand,
            "gas_kwh": gas_kwh,
            "solar_generation_kwh": solar,
            "solar_direct_self_consumption_kwh": direct_self,
            "battery_charge_kwh": battery_charge,
            "battery_discharge_kwh": battery_discharge,
            "battery_losses_kwh": battery_charge - battery_discharge,
            "grid_import_kwh": max(0.0, grid_import),
            "grid_export_kwh": max(0.0, export),
        })
    return rows


def _sum(rows: List[Dict[str, float | str]], key: str) -> float:
    return float(sum(float(r[key]) for r in rows))


def option_capex(inputs: RetrofitInputs, option: OptionSpec) -> Dict[str, float]:
    gross = 0.0
    if option.fabric:
        gross += inputs.fabric_capex_gbp
    if option.heat_pump:
        gross += inputs.heat_pump_capex_gbp
    if option.solar:
        gross += inputs.solar_capex_gbp
    if option.battery:
        gross += inputs.battery_capex_gbp
    grant = min(inputs.grant_gbp, gross) if option.heat_pump else 0.0
    return {"gross_capex_gbp": gross, "grant_gbp": grant, "net_capex_gbp": gross - grant}


def annual_maintenance(inputs: RetrofitInputs, option: OptionSpec) -> float:
    total = inputs.heat_pump_maintenance_gbp_per_year if option.heat_pump else inputs.gas_maintenance_gbp_per_year
    if option.solar:
        total += inputs.solar_maintenance_gbp_per_year
    if option.battery:
        total += inputs.battery_maintenance_gbp_per_year
    return total


def embodied_carbon(inputs: RetrofitInputs, option: OptionSpec) -> float:
    total = 0.0
    if option.fabric:
        total += inputs.embodied_fabric_kgco2e
    if option.heat_pump:
        total += inputs.embodied_heat_pump_kgco2e
    else:
        total += inputs.embodied_boiler_kgco2e
    if option.solar:
        total += inputs.embodied_solar_kgco2e
    if option.battery:
        total += inputs.embodied_battery_kgco2e
    return total


def _replacement_cashflows(inputs: RetrofitInputs, option: OptionSpec) -> Dict[int, float]:
    """Incremental replacement cost versus retaining/replacing a gas boiler."""
    flows: Dict[int, float] = {}
    # Baseline boiler replacement avoided by heat-pump options.
    if option.heat_pump and inputs.boiler_lifetime_years <= inputs.horizon_years:
        flows[inputs.boiler_lifetime_years] = flows.get(inputs.boiler_lifetime_years, 0.0) - inputs.boiler_replacement_capex_gbp
        if inputs.heat_pump_lifetime_years <= inputs.horizon_years:
            flows[inputs.heat_pump_lifetime_years] = flows.get(inputs.heat_pump_lifetime_years, 0.0) + inputs.heat_pump_replacement_capex_gbp
    if option.battery and inputs.battery_lifetime_years <= inputs.horizon_years:
        flows[inputs.battery_lifetime_years] = flows.get(inputs.battery_lifetime_years, 0.0) + inputs.battery_replacement_capex_gbp
    return flows


def _npv(rate: float, cashflows: List[float]) -> float:
    return sum(cf / (1.0 + rate) ** year for year, cf in enumerate(cashflows))


def _irr(cashflows: List[float]) -> float | None:
    if not cashflows or cashflows[0] >= 0:
        return None
    lo, hi = -0.90, 2.0
    if _npv(lo, cashflows) * _npv(hi, cashflows) > 0:
        return None
    for _ in range(100):
        mid = (lo + hi) / 2.0
        if _npv(lo, cashflows) * _npv(mid, cashflows) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2.0


def evaluate_option(inputs: RetrofitInputs, option: OptionSpec, baseline_bill: float | None = None) -> Dict[str, float | str]:
    rows = monthly_simulation(inputs, option)
    gas = _sum(rows, "gas_kwh")
    grid_import = _sum(rows, "grid_import_kwh")
    export = _sum(rows, "grid_export_kwh")
    solar = _sum(rows, "solar_generation_kwh")
    direct = _sum(rows, "solar_direct_self_consumption_kwh")
    discharge = _sum(rows, "battery_discharge_kwh")
    maintenance = annual_maintenance(inputs, option)
    bill = (
        grid_import * inputs.electricity_price_gbp_per_kwh
        + gas * inputs.gas_price_gbp_per_kwh
        + 365.0 * inputs.electricity_standing_charge_gbp_per_day
        + (365.0 * inputs.gas_standing_charge_gbp_per_day if not option.heat_pump else 0.0)
        + maintenance
        - export * inputs.export_price_gbp_per_kwh
    )
    operational_co2 = (
        grid_import * inputs.electricity_carbon_kg_per_kwh
        + gas * inputs.gas_carbon_kg_per_kwh
        - export * inputs.electricity_carbon_kg_per_kwh
    )
    capex = option_capex(inputs, option)
    useful_heat = _sum(rows, "useful_heat_kwh")
    hp_elec = _sum(rows, "heat_pump_electricity_kwh")
    result: Dict[str, float | str] = {
        "key": option.key,
        "option": option.name,
        "useful_heat_kwh": useful_heat,
        "gas_kwh": gas,
        "heat_pump_electricity_kwh": hp_elec,
        "effective_scop": useful_heat / hp_elec if hp_elec else 0.0,
        "household_electricity_kwh": _sum(rows, "household_electricity_kwh"),
        "electricity_demand_kwh": _sum(rows, "electricity_demand_kwh"),
        "solar_generation_kwh": solar,
        "solar_self_consumption_kwh": direct + discharge,
        "solar_self_consumption_percent": 100.0 * (direct + discharge) / solar if solar else 0.0,
        "grid_import_kwh": grid_import,
        "grid_export_kwh": export,
        "battery_charge_kwh": _sum(rows, "battery_charge_kwh"),
        "battery_discharge_kwh": discharge,
        "battery_losses_kwh": _sum(rows, "battery_losses_kwh"),
        "annual_bill_gbp": bill,
        "maintenance_gbp": maintenance,
        "operational_co2_kg": operational_co2,
        "embodied_co2_kg": embodied_carbon(inputs, option),
        "peak_heat_load_kw": peak_heat_load_kw(inputs, option.fabric),
        "recommended_heat_pump_kw": recommended_heat_pump_kw(inputs) if option.heat_pump else 0.0,
        **capex,
    }
    # Lifecycle operational emissions with a declining grid factor.  Export is
    # credited at the same grid factor; this convention is stated in docs.
    lifecycle = float(result["embodied_co2_kg"])
    for year in range(inputs.horizon_years):
        grid_factor = inputs.electricity_carbon_kg_per_kwh * (1.0 - inputs.grid_carbon_annual_reduction) ** year
        lifecycle += (grid_import - export) * grid_factor + gas * inputs.gas_carbon_kg_per_kwh
    result["lifecycle_co2_kg"] = lifecycle

    if baseline_bill is not None:
        annual_saving = baseline_bill - bill
        result["annual_saving_vs_existing_gbp"] = annual_saving
        result["simple_payback_years"] = (
            float(result["net_capex_gbp"]) / annual_saving
            if annual_saving > 0 and float(result["net_capex_gbp"]) > 0 else math.inf
        )
        replacements = _replacement_cashflows(inputs, option)
        cashflows = [-float(result["net_capex_gbp"])]
        cumulative_discounted = cashflows[0]
        discounted_payback = math.inf
        for year in range(1, inputs.horizon_years + 1):
            cf = annual_saving * (1.0 + inputs.energy_price_escalation) ** (year - 1)
            cf -= replacements.get(year, 0.0)
            cashflows.append(cf)
            previous = cumulative_discounted
            discounted_cf = cf / (1.0 + inputs.discount_rate) ** year
            cumulative_discounted += discounted_cf
            if discounted_payback == math.inf and previous < 0 <= cumulative_discounted and discounted_cf > 0:
                discounted_payback = (year - 1) + (-previous / discounted_cf)
        result["npv_gbp"] = _npv(inputs.discount_rate, cashflows)
        irr = _irr(cashflows)
        result["irr"] = irr if irr is not None else math.nan
        net_capex = float(result["net_capex_gbp"])
        result["roi_percent"] = 100.0 * sum(cashflows) / net_capex if net_capex > 0 else 0.0
        result["discounted_payback_years"] = discounted_payback
    return result


def compare_options(inputs: RetrofitInputs) -> List[Dict[str, float | str]]:
    baseline = evaluate_option(inputs, OPTIONS[0])
    baseline_bill = float(baseline["annual_bill_gbp"])
    results = []
    for option in OPTIONS:
        result = evaluate_option(inputs, option, baseline_bill)
        result["co2_saving_vs_existing_kg"] = float(baseline["operational_co2_kg"]) - float(result["operational_co2_kg"])
        result["lifecycle_co2_saving_vs_existing_kg"] = float(baseline["lifecycle_co2_kg"]) - float(result["lifecycle_co2_kg"])
        results.append(result)
    return results


def sensitivity_analysis(inputs: RetrofitInputs, option_key: str = "heat_pump_solar_battery") -> List[Dict[str, float | str]]:
    """One-at-a-time sensitivity for NPV and annual saving."""
    option = next(o for o in OPTIONS if o.key == option_key)
    variations = [
        ("Heat demand", "annual_space_heat_kwh", 0.80, 1.20),
        ("Heat-pump SCOP", "heat_pump_scop_at_45c", 0.85, 1.15),
        ("Electricity price", "electricity_price_gbp_per_kwh", 0.80, 1.20),
        ("Gas price", "gas_price_gbp_per_kwh", 0.80, 1.20),
        ("Solar yield", "solar_specific_yield_kwh_per_kwp", 0.85, 1.15),
        ("Heat-pump CAPEX", "heat_pump_capex_gbp", 0.80, 1.20),
        ("Solar + battery CAPEX", "solar_capex_gbp", 0.80, 1.20),
    ]
    rows = []
    for label, field, low_mult, high_mult in variations:
        values = []
        for mult in (low_mult, high_mult):
            changed = replace(inputs, **{field: getattr(inputs, field) * mult})
            if label == "Solar + battery CAPEX":
                changed = replace(changed, battery_capex_gbp=inputs.battery_capex_gbp * mult)
            baseline_bill = float(evaluate_option(changed, OPTIONS[0])["annual_bill_gbp"])
            result = evaluate_option(changed, option, baseline_bill)
            values.append(result)
        rows.append({
            "parameter": label,
            "low_npv_gbp": float(values[0]["npv_gbp"]),
            "high_npv_gbp": float(values[1]["npv_gbp"]),
            "npv_range_gbp": abs(float(values[1]["npv_gbp"]) - float(values[0]["npv_gbp"])),
            "low_annual_saving_gbp": float(values[0]["annual_saving_vs_existing_gbp"]),
            "high_annual_saving_gbp": float(values[1]["annual_saving_vs_existing_gbp"]),
        })
    return sorted(rows, key=lambda r: float(r["npv_range_gbp"]), reverse=True)


def monte_carlo(inputs: RetrofitInputs, samples: int = 500, seed: int = 42,
                option_key: str = "heat_pump_solar_battery") -> Dict[str, Dict[str, float]]:
    if samples < 20:
        raise ValueError("samples must be at least 20")
    rng = random.Random(seed)
    option = next(o for o in OPTIONS if o.key == option_key)
    metrics: Dict[str, List[float]] = {
        "annual_saving_gbp": [], "npv_gbp": [], "operational_co2_kg": [],
        "annual_bill_gbp": [], "grid_import_kwh": [],
    }
    for _ in range(samples):
        def clipped(mean: float, sd: float, lo: float, hi: float) -> float:
            return min(hi, max(lo, rng.gauss(mean, sd)))
        changed = replace(
            inputs,
            annual_space_heat_kwh=inputs.annual_space_heat_kwh * clipped(1.0, 0.12, 0.65, 1.45),
            annual_hot_water_kwh=inputs.annual_hot_water_kwh * clipped(1.0, 0.10, 0.70, 1.35),
            heat_pump_scop_at_45c=inputs.heat_pump_scop_at_45c * clipped(1.0, 0.08, 0.75, 1.25),
            solar_specific_yield_kwh_per_kwp=inputs.solar_specific_yield_kwh_per_kwp * clipped(1.0, 0.08, 0.75, 1.25),
            electricity_price_gbp_per_kwh=inputs.electricity_price_gbp_per_kwh * clipped(1.0, 0.15, 0.55, 1.70),
            gas_price_gbp_per_kwh=inputs.gas_price_gbp_per_kwh * clipped(1.0, 0.18, 0.50, 1.90),
            heat_pump_capex_gbp=inputs.heat_pump_capex_gbp * clipped(1.0, 0.15, 0.60, 1.60),
            solar_capex_gbp=inputs.solar_capex_gbp * clipped(1.0, 0.12, 0.65, 1.50),
            battery_capex_gbp=inputs.battery_capex_gbp * clipped(1.0, 0.15, 0.60, 1.60),
        )
        baseline_bill = float(evaluate_option(changed, OPTIONS[0])["annual_bill_gbp"])
        result = evaluate_option(changed, option, baseline_bill)
        metrics["annual_saving_gbp"].append(float(result["annual_saving_vs_existing_gbp"]))
        metrics["npv_gbp"].append(float(result["npv_gbp"]))
        metrics["operational_co2_kg"].append(float(result["operational_co2_kg"]))
        metrics["annual_bill_gbp"].append(float(result["annual_bill_gbp"]))
        metrics["grid_import_kwh"].append(float(result["grid_import_kwh"]))
    summary: Dict[str, Dict[str, float]] = {}
    for name, values in metrics.items():
        q = quantiles(values, n=100, method="inclusive")
        summary[name] = {"p10": q[9], "p50": q[49], "p90": q[89]}
    return summary


def assumptions_register(inputs: RetrofitInputs) -> List[Dict[str, str]]:
    d = asdict(inputs)
    rows: List[Dict[str, str]] = []
    def add(category: str, item: str, value: object, unit: str, basis: str) -> None:
        rows.append({"category": category, "item": item, "value": str(value), "unit": unit, "basis": basis})
    add("User input / property", "Property", f"{inputs.property_type}, {inputs.location}", "-", "Editable default; replace with survey data")
    add("User input / property", "Floor area", inputs.floor_area_m2, "m²", "Editable default")
    add("User input / demand", "Annual useful space heat", inputs.annual_space_heat_kwh, "kWh/year", "Editable; ideally from bills or heat-loss survey")
    add("User input / demand", "Annual useful hot-water heat", inputs.annual_hot_water_kwh, "kWh/year", "Editable assumption")
    add("User input / demand", "Household electricity", inputs.household_electricity_kwh, "kWh/year", "Editable; ideally metered")
    add("Assumed parameter", "Heat-loss coefficient", inputs.heat_loss_coefficient_w_per_k, "W/K", "Screening assumption; not a room-by-room survey")
    add("Assumed parameter", "Fabric improvement", inputs.fabric_improvement_percent, "% space-heat reduction", "Scenario assumption")
    add("Assumed parameter", "Boiler seasonal efficiency", inputs.boiler_efficiency, "fraction", "Editable assumption")
    add("Assumed parameter", "Heat-pump SCOP at 45°C", inputs.heat_pump_scop_at_45c, "-", "Editable; actual SCOP depends on design and weather")
    add("Assumed parameter", "Solar specific yield before orientation/tilt/shading", inputs.solar_specific_yield_kwh_per_kwp, "kWh/kWp/year", "North-West screening assumption")
    add("Assumed parameter", "Solar coincidence factor", inputs.solar_coincidence_factor, "fraction", "Monthly-model simplification")
    add("Published factor / tariff default", "Electricity unit price", inputs.electricity_price_gbp_per_kwh, "£/kWh", "Ofgem Jan-Mar 2027 average Direct Debit price cap default; editable")
    add("Published factor / tariff default", "Gas unit price", inputs.gas_price_gbp_per_kwh, "£/kWh", "Ofgem Jan-Mar 2027 average Direct Debit price cap default; editable")
    add("Published factor / tariff default", "Electricity standing charge", inputs.electricity_standing_charge_gbp_per_day, "£/day", "Ofgem Jan-Mar 2027 average Direct Debit price cap default; editable")
    add("Published factor / tariff default", "Gas standing charge", inputs.gas_standing_charge_gbp_per_day, "£/day", "Ofgem Jan-Mar 2027 average Direct Debit price cap default; editable")
    add("Published factor", "Electricity carbon factor", inputs.electricity_carbon_kg_per_kwh, "kgCO₂e/kWh", "DESNZ 2026 conversion factor")
    add("Published factor", "Natural-gas carbon factor", inputs.gas_carbon_kg_per_kwh, "kgCO₂e/kWh gross CV", "DESNZ 2026 conversion factor")
    add("Policy default", "Heat-pump grant", inputs.grant_gbp, "£", "Boiler Upgrade Scheme standard ASHP default; eligibility not guaranteed")
    add("Financial assumption", "Discount rate", inputs.discount_rate, "fraction/year", "Editable appraisal assumption")
    add("Financial assumption", "Energy-price escalation", inputs.energy_price_escalation, "fraction/year", "Editable appraisal assumption")
    add("Assumed parameter", "Embodied carbon values", "See inputs", "kgCO₂e", "Screening allowances, not product-specific EPDs")
    add("Calculated output", "Bills, energy, CO₂e, NPV, payback", "Model results", "various", "Calculated from the above; not measured performance")
    return rows


def benchmark_checks(inputs: RetrofitInputs) -> List[Dict[str, str]]:
    """Plausibility checks against published benchmarks; not validation."""
    results = compare_options(inputs)
    existing, heat_pump = results[0], results[2]
    solar_effective = annual_solar_generation_kwh(inputs) / inputs.solar_kwp
    return [
        {"check": "Household electricity vs Ofgem medium TDCV (2,500 kWh/yr)",
         "model": f"{inputs.household_electricity_kwh:,.0f} kWh/yr",
         "assessment": f"{100*(inputs.household_electricity_kwh/2500-1):+.0f}% versus benchmark"},
        {"check": "Existing gas input vs Ofgem medium TDCV (9,500 kWh/yr)",
         "model": f"{float(existing['gas_kwh']):,.0f} kWh/yr",
         "assessment": f"{100*(float(existing['gas_kwh'])/9500-1):+.0f}% versus benchmark; higher-demand case"},
        {"check": "Heat-pump SCOP vs Energy Saving Trust broad 3–4 guidance",
         "model": f"input {inputs.heat_pump_scop_at_45c:.2f}; calculated effective {float(heat_pump['effective_scop']):.2f}",
         "assessment": "Within broad guidance" if 3 <= float(heat_pump['effective_scop']) <= 4 else "Outside broad guidance — review design assumptions"},
        {"check": "Heat-pump CAPEX vs GOV.UK advice typical £10,500–£15,500",
         "model": f"£{inputs.heat_pump_capex_gbp:,.0f}",
         "assessment": "Within published typical range" if 10500 <= inputs.heat_pump_capex_gbp <= 15500 else "Outside published typical range — obtain quotations"},
        {"check": "Solar specific yield after orientation/tilt/shading",
         "model": f"{solar_effective:,.0f} kWh/kWp/yr",
         "assessment": "Calibrate with PVGIS for exact coordinates and roof geometry"},
    ]
