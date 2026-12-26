"""Run the default Crewe/North-West semi-detached scenario."""
from pathlib import Path
import csv, sys
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/"src"))
from retrofit_simulator.model import RetrofitInputs, compare_options, monthly_simulation, OPTIONS

def main():
    inputs=RetrofitInputs(); results=compare_options(inputs)
    print("UK Heat Pump & Solar Retrofit Simulator — default scenario")
    print(f"{inputs.property_type}, {inputs.location}, {inputs.floor_area_m2:g} m²")
    print(f"{'Option':42} {'Bill £/yr':>10} {'Saving £/yr':>12} {'CO2e kg/yr':>11} {'NPV £':>10}")
    for r in results:
        print(f"{r['option']:42} {r['annual_bill_gbp']:10,.0f} {r['annual_saving_vs_existing_gbp']:12,.0f} {r['operational_co2_kg']:11,.0f} {r['npv_gbp']:10,.0f}")
    out=ROOT/"examples"/"default_scenario_results.csv"
    with out.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(results[0].keys())); writer.writeheader(); writer.writerows(results)
    monthly=monthly_simulation(inputs,OPTIONS[-1])
    out2=ROOT/"examples"/"default_monthly_heat_pump_solar_battery.csv"
    with out2.open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(monthly[0].keys())); writer.writeheader(); writer.writerows(monthly)
    print(f"Wrote {out} and {out2}")
if __name__=="__main__": main()
