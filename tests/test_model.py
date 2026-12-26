import math, sys, unittest
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from retrofit_simulator.model import *

class ModelTests(unittest.TestCase):
    def setUp(self): self.inputs=RetrofitInputs(); self.results=compare_options(self.inputs)
    def test_five_options(self): self.assertEqual(len(self.results),5)
    def test_monthly_heat_totals(self):
        rows=monthly_simulation(self.inputs,OPTIONS[0]); self.assertAlmostEqual(sum(r["useful_heat_kwh"] for r in rows),11500,places=6)
    def test_fabric_reduces_space_heat_only(self):
        r=self.results[1]; self.assertAlmostEqual(r["useful_heat_kwh"],9640,places=6)
    def test_gas_efficiency(self): self.assertAlmostEqual(self.results[0]["gas_kwh"],11500/0.88,places=6)
    def test_peak_load(self): self.assertAlmostEqual(peak_heat_load_kw(self.inputs,True),3.552,places=6)
    def test_recommended_size(self): self.assertEqual(recommended_heat_pump_kw(self.inputs),4.0)
    def test_solar_generation(self): self.assertAlmostEqual(annual_solar_generation_kwh(self.inputs),3230,places=6)
    def test_orientation_south_best(self): self.assertGreater(orientation_factor(180),orientation_factor(90)); self.assertGreater(orientation_factor(90),orientation_factor(0))
    def test_tilt_optimum(self): self.assertGreater(tilt_factor(35),tilt_factor(0))
    def test_cop_warmer_and_lower_flow_better(self):
        self.assertGreater(monthly_cop(15,self.inputs),monthly_cop(0,self.inputs))
        self.assertGreater(monthly_cop(7,self.inputs),monthly_cop(7,replace(self.inputs,flow_temperature_c=55)))
    def test_effective_scop_near_default(self): self.assertTrue(3.0 < self.results[2]["effective_scop"] < 3.5)
    def test_energy_balance_monthly(self):
        for r in monthly_simulation(self.inputs,OPTIONS[-1]):
            lhs=r["solar_generation_kwh"]+r["grid_import_kwh"]
            rhs=r["electricity_demand_kwh"]+r["grid_export_kwh"]+r["battery_losses_kwh"]
            self.assertAlmostEqual(lhs,rhs,places=6)
    def test_battery_increases_self_consumption(self):
        self.assertGreater(self.results[4]["solar_self_consumption_kwh"],self.results[3]["solar_self_consumption_kwh"])
        self.assertLess(self.results[4]["grid_export_kwh"],self.results[3]["grid_export_kwh"])
    def test_battery_losses_positive(self): self.assertGreater(self.results[4]["battery_losses_kwh"],0)
    def test_heat_pump_cuts_carbon(self): self.assertLess(self.results[2]["operational_co2_kg"],self.results[0]["operational_co2_kg"]*0.35)
    def test_grant_only_heat_pump_options(self):
        self.assertEqual(self.results[1]["grant_gbp"],0); self.assertEqual(self.results[2]["grant_gbp"],7500)
    def test_net_capex(self): self.assertEqual(self.results[4]["net_capex_gbp"],21500)
    def test_honest_negative_npv_default_battery(self): self.assertLess(self.results[4]["npv_gbp"],0)
    def test_sensitivity_sorted(self):
        rows=sensitivity_analysis(self.inputs); self.assertEqual(rows[0]["npv_range_gbp"],max(r["npv_range_gbp"] for r in rows))
    def test_monte_carlo_ordering(self):
        mc=monte_carlo(self.inputs,samples=100,seed=1)
        for v in mc.values(): self.assertLessEqual(v["p10"],v["p50"]); self.assertLessEqual(v["p50"],v["p90"])
    def test_validation(self):
        with self.assertRaises(ValueError): replace(self.inputs,boiler_efficiency=1.2).validate()
    def test_assumptions_categories(self):
        cats={r["category"] for r in assumptions_register(self.inputs)}
        self.assertTrue(any("Published" in c for c in cats)); self.assertTrue(any("Calculated" in c for c in cats))
    def test_benchmark_checks(self):
        rows=benchmark_checks(self.inputs); self.assertEqual(len(rows),5)
        self.assertIn("TDCV",rows[0]["check"]); self.assertIn("PVGIS",rows[-1]["assessment"])
    def test_higher_electricity_price_hurts_heat_pump_saving(self):
        changed=replace(self.inputs,electricity_price_gbp_per_kwh=0.45)
        self.assertLess(compare_options(changed)[2]["annual_saving_vs_existing_gbp"],self.results[2]["annual_saving_vs_existing_gbp"])
if __name__=="__main__": unittest.main()
