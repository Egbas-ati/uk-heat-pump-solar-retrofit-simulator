# Methodology

## Purpose and status

This simulator is a transparent monthly screening model for comparing retrofit packages. It is not RdSAP/SBEM, an MCS design, a heat-loss survey, an electrical/structural assessment, a quotation or a grant-eligibility check.

## Evidence classes

- **Measured/user inputs:** ideally annual heat/electricity demand from bills or meters, floor area, tariffs and quoted CAPEX.
- **Published factors:** dated Ofgem tariff defaults, DESNZ carbon factors and Boiler Upgrade Scheme grant defaults.
- **Assumed parameters:** monthly weather/solar profiles, COP-curve shape, solar coincidence, embodied carbon, maintenance and escalation.
- **Calculated outputs:** bills, emissions, payback, NPV and other results. These are not measured performance.

## Monthly heat demand

Annual useful space heat is distributed across months in proportion to heating degree-days relative to a 15.5°C base, using illustrative North-West monthly mean temperatures. Fabric improvement reduces space heat only. Hot-water demand is distributed by days in month.

Peak heat load is:

`peak kW = heat-loss coefficient (W/K) × fabric factor × (indoor − design outdoor temperature) / 1000`

Indicative heat-pump capacity adds 10% and rounds up to the nearest 0.5 kW. This does not replace room-by-room heat-loss and emitter design.

## Boiler and heat pump

Gas use is useful heat divided by seasonal boiler efficiency.

Monthly heat-pump COP is a screening curve increasing with outdoor temperature, scaled by the user's SCOP at 45°C and reduced as flow temperature rises (about 2.2% per °C). Hot-water COP is reduced by 0.35 to reflect higher cylinder temperatures. Effective SCOP is calculated as annual useful heat divided by annual heat-pump electricity; it will not exactly equal the input SCOP because monthly weighting differs.

## Solar PV and battery

Annual solar generation is:

`kWp × specific yield × orientation factor × tilt factor × (1 − shading loss)`

South-facing (180°) and 35° tilt are the reference. Monthly generation follows an illustrative UK seasonal profile.

Direct self-consumption is the lesser of monthly generation and demand multiplied by a coincidence factor (default 0.55). This is a monthly simplification: it cannot capture hour-by-hour matching. Battery charging is limited by surplus, usable capacity, days in month and maximum cycles/day. Discharge is limited by remaining demand and round-trip efficiency; losses are explicitly reported. Export is generation not directly used or charged into the battery. Grid import is demand not met directly or by battery discharge.

The monthly energy balance is:

`solar + grid import = electricity demand + export + battery losses`

## Bills and carbon

Annual bill includes grid import, gas, electricity and gas standing charges where applicable, maintenance and export income. Heat-pump options assume the gas connection/standing charge is removed; users retaining gas should adjust the model inputs or interpretation.

Operational CO₂e uses DESNZ 2026 factors: electricity 0.13096 kgCO₂e/kWh and natural gas 0.18231 kgCO₂e/kWh gross calorific value. Exported electricity is credited at the same grid factor. That convention is why a battery can show slightly higher operational CO₂e than solar-only: charging reduces credited export and introduces losses. Lifecycle CO₂e adds embodied-carbon allowances and applies an editable annual grid-decarbonisation rate.

## Finance

Net CAPEX is gross measure cost less the editable grant for heat-pump options. Annual saving is versus the existing gas boiler. Savings escalate at the selected energy-price escalation rate. Replacement allowances are included incrementally: avoided boiler replacement for heat-pump options, heat-pump replacement at its lifetime and battery replacement at its lifetime, where these fall inside the horizon. NPV discounts annual cash flows; IRR is solved by bisection where a sign change exists; ROI is total undiscounted net cash flow divided by net CAPEX. Simple and discounted payback are reported, with values beyond the horizon shown as such rather than forced.

## Dated defaults

- Ofgem January–March 2027 average Direct Debit price cap: electricity 32.69p/kWh, standing charge 54.77p/day; gas 10.96p/kWh, standing charge 29.65p/day. Averages only; temporary VAT treatment applies in that period; replace with the household tariff.
- DESNZ 2026 carbon factors as above.
- Boiler Upgrade Scheme England/Wales standard air-to-water heat-pump grant £7,500; eligible off-gas oil/LPG £9,000 until 31 March 2027. Eligibility is not guaranteed.
- Export price 15p/kWh is an assumption, not a published universal rate.

## Sensitivity and Monte Carlo

Sensitivity varies one parameter at a time. Monte Carlo samples heat/hot-water demand, SCOP, solar yield, electricity/gas prices and CAPEX from clipped normal distributions and reports P10/P50/P90 for saving, NPV, bill, emissions and import. These are scenario ranges under chosen distributions, not forecasts or confidence intervals from measured data.

## Limitations

Monthly resolution; illustrative weather; no defrost/cycling; no hourly tariff optimisation; no emitter, pipework, cylinder, noise, planning, DNO, structural or roof-condition checks; embodied carbon not product-specific; finance excludes tax, borrowing, property value, comfort and health effects. Calibrate with metered data, a heat-loss survey, manufacturer performance data and installer quotations before making an investment decision.


## Data provenance

See `docs/data_sources.md` for the full source register, access date, licence notes, benchmark checks and calibration guidance. Monthly temperature, solar and household profiles in the code are representative screening assumptions, not measured data.
