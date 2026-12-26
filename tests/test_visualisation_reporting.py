import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from retrofit_simulator.model import RetrofitInputs, compare_options
from retrofit_simulator.visualisation import house_energy_figure
from retrofit_simulator.reporting import build_excel_report

class VisualisationReportingTests(unittest.TestCase):
    def test_3d_figure_has_traces(self):
        fig=house_energy_figure(compare_options(RetrofitInputs())[-1])
        self.assertGreater(len(fig.data),10)
        self.assertIn("Illustrative",fig.layout.title.text)
    def test_excel_report_bytes(self):
        data=build_excel_report(RetrofitInputs(),compare_options(RetrofitInputs()))
        self.assertTrue(data.startswith(b"PK")); self.assertGreater(len(data),5000)
if __name__=="__main__": unittest.main()
