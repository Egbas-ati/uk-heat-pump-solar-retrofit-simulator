# UK Heat Pump & Solar Retrofit Simulator

An interactive, transparent **monthly screening tool** comparing fabric improvements, an air-source heat pump, rooftop solar PV and a home battery for a UK house.

Built by **Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer** as a portfolio project linking renewable-energy engineering, building-energy knowledge (including RdSAP/SBEM awareness) and Python modelling.

![Illustrative UK retrofit house with solar PV, heat pump and battery](assets/uk_retrofit_hero.svg)

*The repository uses this SVG so the visual renders after a text-based GitHub upload. The local dashboard prefers the photorealistic HD JPG in `assets/uk_retrofit_hero.jpg` when present. Both are illustrative renders, not photographs of a real installation.*



**▶ Watch the narrated HD project presentation — professional audio explains the engineering work, methods and headline results.**

https://github.com/user-attachments/assets/392da73d-87f9-44b1-adc9-15dded343da8



> **Important:** This is a first-pass screening model. It is **not** an RdSAP/SBEM assessment, MCS heat-pump design, structural/electrical survey, quotation, or guarantee of savings or grant eligibility.

## What it compares

1. Existing gas boiler
2. Fabric improvements + gas boiler
3. Fabric improvements + air-source heat pump
4. Heat pump + solar PV
5. Heat pump + solar PV + battery

## Features

- Monthly (12-month) simulation of space heat, hot water, heat-pump COP, solar generation, self-consumption, battery charge/discharge/losses, grid import and export
- Property, floor-area, heat-demand, heat-loss, fabric, boiler, SCOP/flow-temperature, solar orientation/tilt/shading, battery, tariff, CAPEX, grant, maintenance, lifetime, discount and escalation inputs
- Peak heat-load estimate and indicative heat-pump capacity
- Annual bills including unit rates, standing charges, maintenance and export income
- Operational and lifecycle CO₂e, including screening embodied-carbon allowances and grid decarbonisation
- Simple/discounted payback, NPV, IRR and ROI, including replacement allowances
- One-at-a-time sensitivity analysis and Monte Carlo P10/P50/P90 ranges
- Scenario comparison, assumptions register and monthly CSV export
- Downloadable PDF and Excel engineering reports
- Rotatable illustrative 3D house/energy-flow visualisation
- 26 automated unit tests

## Engineering credibility approach

The dashboard and reports separate four evidence classes:

| Class | Meaning |
|---|---|
| User input | Property/demand values that should ideally come from bills, meter data or a survey |
| Published factor | Dated tariff, carbon or policy defaults that can be edited |
| Assumed parameter | Screening values such as COP curve shape, solar coincidence and embodied carbon |
| Calculated output | Model results — not measured performance |

## Default scenario

Default property: **3-bed semi-detached house in Crewe / North West England, 95 m²**, 9,300 kWh/year useful space heat, 2,200 kWh/year useful hot-water heat, 2,700 kWh/year household electricity, 20% fabric improvement, heat-pump SCOP 3.2 at 45°C flow, 4 kWp solar PV at 850 kWh/kWp/year before orientation/tilt/shading adjustments, and a 5 kWh battery.

Calculated peak heat load falls from **4.44 kW** before fabric work to **3.55 kW** after; the indicative heat-pump size is **4.0 kW** after a 10% screening allowance and rounding. Solar generation is **3,230 kWh/year** after the default 5% shading loss.

| Option | Gas kWh/yr | Grid import kWh/yr | Export kWh/yr | Bill £/yr | Saving £/yr | CO₂e kg/yr | Net CAPEX £ | Simple payback | NPV £ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Existing gas boiler | 13,068 | 2,700 | 0 | 2,803 | — | 2,736 | 0 | — | — |
| Fabric + gas boiler | 10,955 | 2,700 | 0 | 2,571 | 232 | 2,351 | 4,500 | 19.4 yr | -589 |
| Fabric + heat pump | 0 | 5,651 | 0 | 2,267 | 536 | 740 | 10,500 | 19.6 yr | -4,840 |
| Heat pump + solar PV | 0 | 4,212 | 1,792 | 1,608 | 1,195 | 317 | 17,000 | 14.2 yr | -217 |
| Heat pump + solar + battery | 0 | 3,192 | 632 | 1,489 | 1,314 | 335 | 21,500 | 16.4 yr | -5,013 |

![Animated illustrative retrofit energy flows](assets/animated_energy_flow.svg)

![Default scenario annual bill and operational carbon](assets/default_scenario_results.svg)

### Honest interpretation

- The heat pump cuts operational CO₂e by about **73%** versus the existing gas boiler in the default case; heat pump + solar cuts it by about **88%**.
- Solar PV produces the strongest improvement in annual bill and brings NPV close to break-even over 20 years under the stated assumptions.
- The battery raises solar self-consumption from about **45% to 76%** and reduces the bill further, but its CAPEX and replacement allowance make NPV materially worse under a flat import tariff.
- The battery option has slightly higher modelled operational CO₂e than solar-only because exported solar is credited at the grid carbon factor and battery round-trip losses are included. A time-of-use tariff, backup value or different export-carbon convention could change the conclusion.
- Negative NPVs are reported rather than hidden: under these defaults, carbon and comfort benefits are clearer than a purely financial return.

## Data sources, benchmarks and calibration

Full source register: [`docs/data_sources.md`](docs/data_sources.md). It records publisher, URL, access date (2026-12-26), value used, geography/period, licence/notes and classification for Ofgem, DESNZ, Boiler Upgrade Scheme, Energy Saving Trust, MCS, PVGIS and Met Office calibration routes.

Benchmark checks are built into the dashboard. In the default case, household electricity is 8% above Ofgem's current 2,500 kWh/year medium TDCV and existing gas input is about 38% above the 9,500 kWh/year medium gas TDCV, so this is a higher-heat-demand case rather than the current Ofgem typical household. Input SCOP 3.2 / calculated effective SCOP about 3.27 sits within Energy Saving Trust's broad three-to-four guidance, and £13,500 heat-pump CAPEX sits within the GOV.UK advice typical range. Monthly profiles are representative screening assumptions, not measured data; calibrate solar yield with PVGIS and demand with meter/bill data.

## Dated UK defaults and sources

All values are editable in the dashboard.

- **Tariffs:** Ofgem January–March 2027 average Direct Debit price-cap defaults — electricity **32.69p/kWh** and **54.77p/day** standing charge; gas **10.96p/kWh** and **29.65p/day**. These are averages, not a household-specific tariff, and the period includes temporary VAT treatment, so users should replace them with their actual tariff.
- **Carbon factors:** DESNZ 2026 conversion factors — electricity **0.13096 kgCO₂e/kWh**; natural gas **0.18231 kgCO₂e/kWh** gross calorific value.
- **Grant:** Boiler Upgrade Scheme in England and Wales — standard air-to-water heat-pump grant default **£7,500**. Eligible off-gas oil/LPG replacements may receive **£9,000 until 31 March 2027**. Eligibility, installer and property requirements must be checked; the grant is editable and not guaranteed.
- **Export price:** 15p/kWh screening assumption; actual Smart Export Guarantee / supplier rates vary.

## Run the dashboard

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Run the example and tests

```bash
PYTHONPATH=src python examples/run_example.py
PYTHONPATH=src python -m unittest discover -s tests -v
```

The example writes default annual and monthly CSV files under `examples/`.

## Project structure

```text
.
├── app.py
├── assets/
│   ├── uk_retrofit_hero.jpg          # photorealistic HD dashboard visual
│   ├── uk_retrofit_hero.svg          # GitHub-safe README visual
│   ├── animated_energy_flow.svg      # animated illustrative flow diagram
│   ├── default_scenario_results.svg
│   └── default_scenario_results_hd.png
├── docs/methodology.md
├── docs/data_sources.md
├── examples/
│   ├── run_example.py
│   ├── generate_assets.py
│   └── default_scenario_results.csv
├── src/retrofit_simulator/
│   ├── model.py                      # monthly energy, carbon and finance model
│   ├── reporting.py                  # PDF/Excel reports
│   └── visualisation.py              # illustrative 3D house
└── tests/
```

## Limitations and next steps

- Monthly profiles cannot represent hourly heat-pump cycling, defrost, solar coincidence, battery dispatch or time-of-use tariffs accurately.
- Heat demand and heat-loss coefficient are inputs, not a room-by-room survey; emitter sizing, pipework, cylinder, noise, planning, DNO/electrical capacity and structural checks are excluded.
- COP is a calibrated screening curve, not manufacturer data at the property's design conditions.
- Solar yield uses orientation/tilt/shading factors, not a horizon survey or hourly irradiance model.
- Embodied carbon values are allowances, not product-specific environmental product declarations.
- Finance excludes tax, financing structure, property-value change, comfort/health value and future policy changes except through editable escalation/grant inputs.

Next-stage improvements would include hourly weather/tariff simulation, manufacturer COP maps, room-by-room heat loss, emitter checks, battery tariff optimisation and calibration against metered household data.

## Author and licence

Atigbi Egbaseimokumor — Marine & Renewable Energy Engineer.

MIT Licence — see `LICENSE`.
