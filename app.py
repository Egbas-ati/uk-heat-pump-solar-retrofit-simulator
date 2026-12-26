"""Streamlit dashboard for the UK Heat Pump & Solar Retrofit Simulator."""
from pathlib import Path
import sys
import math
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from retrofit_simulator.model import (OPTIONS, RetrofitInputs, assumptions_register,
    benchmark_checks, compare_options, monthly_simulation, monte_carlo, peak_heat_load_kw,
    recommended_heat_pump_kw, sensitivity_analysis)
from retrofit_simulator.reporting import build_excel_report, build_pdf_report
from retrofit_simulator.visualisation import house_energy_figure

st.set_page_config(page_title="UK Heat Pump & Solar Retrofit Simulator", page_icon="🏠", layout="wide")
st.title("UK Heat Pump & Solar Retrofit Simulator")
st.caption("Transparent monthly screening for fabric, air-source heat pump, solar PV and battery options · Atigbi Egbaseimokumor")
st.warning("Screening only — not RdSAP/SBEM, not an MCS design, survey or quotation. Grant eligibility and savings are not guaranteed.")

hero_jpg = ROOT / "assets" / "uk_retrofit_hero.jpg"
hero_svg = ROOT / "assets" / "uk_retrofit_hero.svg"
if hero_jpg.exists():
    st.image(str(hero_jpg), caption="Illustrative photorealistic render of a UK brick semi-detached retrofit with rooftop solar PV and an air-source heat pump.", use_container_width=True)
elif hero_svg.exists():
    st.image(str(hero_svg), caption="Illustrative UK retrofit visual.", use_container_width=True)

with st.sidebar:
    st.header("Property & demand")
    property_type = st.selectbox("Property type", ["3-bed semi-detached", "Detached", "Terraced", "Flat", "Bungalow"])
    location = st.text_input("Location", "Crewe / North West England")
    floor_area = st.number_input("Floor area (m²)", 30.0, 400.0, 95.0, 1.0)
    space_heat = st.number_input("Useful space heat (kWh/year)", 1000.0, 40000.0, 9300.0, 100.0)
    hot_water = st.number_input("Useful hot-water heat (kWh/year)", 0.0, 10000.0, 2200.0, 50.0)
    hlc = st.number_input("Heat-loss coefficient (W/K)", 50.0, 800.0, 185.0, 5.0)
    fabric = st.slider("Fabric improvement (% space-heat reduction)", 0.0, 70.0, 20.0, 1.0)
    indoor = st.number_input("Indoor design temperature (°C)", 16.0, 25.0, 21.0, 0.5)
    design_out = st.number_input("Design outdoor temperature (°C)", -10.0, 5.0, -3.0, 0.5)
    household = st.number_input("Household electricity (kWh/year)", 500.0, 15000.0, 2700.0, 50.0)
    st.header("Heating & solar")
    boiler_eff = st.slider("Boiler seasonal efficiency", 0.60, 0.98, 0.88, 0.01)
    scop = st.slider("Heat-pump SCOP at 45°C flow", 2.0, 5.0, 3.2, 0.05)
    flow = st.slider("Flow temperature (°C)", 30.0, 65.0, 45.0, 1.0)
    solar_kwp = st.number_input("Solar PV (kWp)", 0.5, 20.0, 4.0, 0.1)
    yield_kwh = st.number_input("Specific yield before losses (kWh/kWp/year)", 500.0, 1300.0, 850.0, 10.0)
    azimuth = st.slider("Roof azimuth (180° = south)", 0.0, 360.0, 180.0, 5.0)
    tilt = st.slider("Roof tilt (°)", 0.0, 70.0, 35.0, 1.0)
    shading = st.slider("Shading loss (%)", 0.0, 60.0, 5.0, 1.0)
    battery = st.number_input("Battery nameplate (kWh)", 0.5, 30.0, 5.0, 0.5)
    batt_eff = st.slider("Battery round-trip efficiency", 0.60, 0.98, 0.88, 0.01)
    st.header("Tariffs & finance")
    elec_p = st.number_input("Electricity price (p/kWh)", 0.0, 100.0, 32.69, 0.01) / 100
    gas_p = st.number_input("Gas price (p/kWh)", 0.0, 50.0, 10.96, 0.01) / 100
    export_p = st.number_input("Export price (p/kWh)", 0.0, 50.0, 15.0, 0.5) / 100
    elec_sc = st.number_input("Electricity standing charge (p/day)", 0.0, 150.0, 54.77, 0.01) / 100
    gas_sc = st.number_input("Gas standing charge (p/day)", 0.0, 150.0, 29.65, 0.01) / 100
    fabric_capex = st.number_input("Fabric CAPEX (£)", 0.0, 50000.0, 4500.0, 100.0)
    hp_capex = st.number_input("Heat-pump installed CAPEX (£)", 0.0, 50000.0, 13500.0, 100.0)
    solar_capex = st.number_input("Solar CAPEX (£)", 0.0, 50000.0, 6500.0, 100.0)
    battery_capex = st.number_input("Battery CAPEX (£)", 0.0, 30000.0, 4500.0, 100.0)
    grant = st.number_input("Grant (£, if eligible)", 0.0, 20000.0, 7500.0, 100.0)
    horizon = st.slider("Appraisal horizon (years)", 5, 30, 20)
    discount = st.slider("Discount rate (%)", 0.0, 10.0, 3.5, 0.1) / 100
    escalation = st.slider("Energy-price escalation (%/year)", -2.0, 8.0, 2.0, 0.1) / 100

inputs = RetrofitInputs(
    property_type=property_type, location=location, floor_area_m2=floor_area,
    annual_space_heat_kwh=space_heat, annual_hot_water_kwh=hot_water,
    heat_loss_coefficient_w_per_k=hlc, fabric_improvement_percent=fabric,
    indoor_temp_c=indoor, design_outdoor_temp_c=design_out,
    household_electricity_kwh=household, boiler_efficiency=boiler_eff,
    heat_pump_scop_at_45c=scop, flow_temperature_c=flow, solar_kwp=solar_kwp,
    solar_specific_yield_kwh_per_kwp=yield_kwh, roof_azimuth_degrees=azimuth,
    roof_tilt_degrees=tilt, shading_loss_percent=shading, battery_kwh=battery,
    battery_round_trip_efficiency=batt_eff, electricity_price_gbp_per_kwh=elec_p,
    gas_price_gbp_per_kwh=gas_p, export_price_gbp_per_kwh=export_p,
    electricity_standing_charge_gbp_per_day=elec_sc,
    gas_standing_charge_gbp_per_day=gas_sc, fabric_capex_gbp=fabric_capex,
    heat_pump_capex_gbp=hp_capex, solar_capex_gbp=solar_capex,
    battery_capex_gbp=battery_capex, grant_gbp=grant, horizon_years=horizon,
    discount_rate=discount, energy_price_escalation=escalation)

results = compare_options(inputs)
df = pd.DataFrame(results)
selected_name = st.selectbox("Inspect option in detail", [o.name for o in OPTIONS], index=4)
selected_option = next(o for o in OPTIONS if o.name == selected_name)
selected = next(r for r in results if r["key"] == selected_option.key)
monthly = pd.DataFrame(monthly_simulation(inputs, selected_option))

c1,c2,c3,c4 = st.columns(4)
c1.metric("Peak heat load after fabric", f"{peak_heat_load_kw(inputs, True):.2f} kW")
c2.metric("Indicative heat-pump size", f"{recommended_heat_pump_kw(inputs):.1f} kW")
c3.metric("Selected annual bill", f"£{float(selected['annual_bill_gbp']):,.0f}")
c4.metric("Selected CO₂e", f"{float(selected['operational_co2_kg']):,.0f} kg/year")
st.caption("Indicative size = peak load + 10%, rounded up to 0.5 kW. It does not replace room-by-room heat-loss, emitter, cylinder, noise, planning or electrical-capacity checks.")

tab1,tab2,tab3,tab4,tab5 = st.tabs(["Compare options", "Monthly & 3D", "Sensitivity & uncertainty", "Assumptions", "Reports"])
with tab1:
    show = df[["option","gas_kwh","grid_import_kwh","grid_export_kwh","solar_generation_kwh","annual_bill_gbp",
               "annual_saving_vs_existing_gbp","operational_co2_kg","net_capex_gbp","simple_payback_years",
               "discounted_payback_years","npv_gbp","irr","lifecycle_co2_kg"]].copy()
    show.columns = ["Option","Gas kWh/yr","Import kWh/yr","Export kWh/yr","Solar kWh/yr","Bill £/yr","Saving £/yr",
                    "CO₂e kg/yr","Net CAPEX £","Simple payback yr","Discounted payback yr","NPV £","IRR","Lifecycle CO₂e kg"]
    st.dataframe(show, use_container_width=True, hide_index=True)
    st.plotly_chart(px.bar(df, x="option", y=["annual_bill_gbp"], title="Annual bill including standing charges and maintenance (£/year)"), use_container_width=True)
    st.plotly_chart(px.bar(df, x="option", y="operational_co2_kg", title="Operational CO₂e (kg/year; export credited at grid factor)"), use_container_width=True)
    st.info("A battery can slightly increase modelled operational CO₂e versus solar-only when exported solar is credited at the grid factor and battery losses are included. Its value may instead be tariff arbitrage, resilience or higher self-consumption.")

with tab2:
    animated = ROOT / "assets" / "animated_energy_flow.svg"
    if animated.exists():
        st.image(str(animated), caption="Animated illustrative energy-flow diagram (not to scale).", use_container_width=True)
    st.plotly_chart(house_energy_figure(selected), use_container_width=True)
    fig = go.Figure()
    for col,name in [("useful_heat_kwh","Useful heat"),("solar_generation_kwh","Solar generation"),
                     ("grid_import_kwh","Grid import"),("grid_export_kwh","Grid export"),("gas_kwh","Gas")]:
        fig.add_trace(go.Bar(x=monthly["month"], y=monthly[col], name=name))
    fig.update_layout(barmode="group", title=f"Monthly energy balance — {selected_name}", yaxis_title="kWh/month")
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(monthly, use_container_width=True, hide_index=True)
    st.download_button("Download monthly CSV", monthly.to_csv(index=False), "monthly_retrofit_results.csv", "text/csv")

with tab3:
    sens = pd.DataFrame(sensitivity_analysis(inputs, selected_option.key if selected_option.heat_pump else "heat_pump_solar_battery"))
    st.subheader("One-at-a-time NPV sensitivity")
    st.dataframe(sens, use_container_width=True, hide_index=True)
    st.plotly_chart(px.bar(sens, x="npv_range_gbp", y="parameter", orientation="h", title="NPV range across tested low/high values (£)"), use_container_width=True)
    samples = st.slider("Monte Carlo samples", 100, 2000, 500, 100)
    if st.button("Run Monte Carlo"):
        mc = monte_carlo(inputs, samples=samples, option_key=selected_option.key if selected_option.heat_pump else "heat_pump_solar_battery")
        st.dataframe(pd.DataFrame(mc).T.rename(columns={"p10":"P10","p50":"P50","p90":"P90"}), use_container_width=True)
        st.caption("P10/P50/P90 reflect sampled demand, SCOP, solar yield, tariffs and CAPEX. They are scenario ranges, not forecasts.")

with tab4:
    st.dataframe(pd.DataFrame(assumptions_register(inputs)), use_container_width=True, hide_index=True)
    st.subheader("Published-benchmark plausibility checks")
    st.dataframe(pd.DataFrame(benchmark_checks(inputs)), use_container_width=True, hide_index=True)
    st.caption("Benchmarks are not validation against a monitored property. See docs/data_sources.md for sources, dates and calibration guidance.")
    st.markdown("**Evidence classes:** user inputs should ideally come from bills/survey; published factors are dated defaults; assumed parameters are screening values; calculated outputs are model results, not measured performance.")

with tab5:
    st.download_button("Download PDF engineering report", build_pdf_report(inputs, results),
                       "uk_retrofit_engineering_report.pdf", "application/pdf")
    st.download_button("Download Excel engineering report", build_excel_report(inputs, results),
                       "uk_retrofit_engineering_report.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.download_button("Download option comparison CSV", df.to_csv(index=False), "retrofit_option_comparison.csv", "text/csv")
