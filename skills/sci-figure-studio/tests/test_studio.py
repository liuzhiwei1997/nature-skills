"""Meaningful integrity/transport/export regression tests; no credentials or network."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pandas as pd
from PIL import Image
from pypdf import PdfReader
import figure_studio as studio
from demo import design, fixtures


class IntegrityTests(unittest.TestCase):
    def test_preserves_identifiers_and_na_category(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.csv"
            path.write_text("id,category,value\n0001,NA,1\n0002,A,\n")
            data = studio.read_csv(path)
            self.assertEqual(data.loc[0, "id"], "0001")
            self.assertEqual(data.loc[0, "category"], "NA")
            self.assertTrue(pd.isna(data.loc[1, "value"]))

    def test_no_raw_rows_or_levels_in_shared_profile(self):
        data = pd.DataFrame({"patient": ["private-person-a", "private-person-b"], "value": [93271, 83272]})
        summary = json.dumps(studio.profile(data))
        for value in ["private-person-a", "private-person-b", "93271", "83272"]:
            self.assertNotIn(value, summary)

    def test_incomplete_pairs_fail(self):
        data = pd.DataFrame({"subject": ["a", "a", "b"], "condition": ["pre", "post", "pre"], "response": [1, 2, 3]})
        with self.assertRaisesRegex(ValueError, "Incomplete pairs"):
            studio.prepare(data, design("paired", subject="subject", order=["pre", "post"]))

    def test_duplicate_observations_are_not_silently_averaged(self):
        data = pd.DataFrame({"x": [1, 1], "y": [2, 3]})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            studio.prepare(data, design("trend", "x", "y"))

    def test_infinite_values_fail(self):
        with self.assertRaisesRegex(ValueError, "Infinite"):
            studio.prepare(pd.DataFrame({"x": [1], "y": [float("inf")]}), design("scatter", "x", "y"))

    def test_missing_trend_y_is_preserved(self):
        data = pd.DataFrame({"x": [0, 1, 2], "y": [1, None, 3]})
        prepared, notes = studio.prepare(data, design("trend", "x", "y"))
        self.assertTrue(pd.isna(prepared.loc[1, "y"]))
        self.assertIn("no imputation", notes[0])

    def test_missing_heatmap_cells_remain_missing(self):
        data = pd.DataFrame({"x": ["A", "B", "A"], "y": ["R1", "R1", "R2"], "v": [1, None, 3]})
        fig, prepared, _, _ = studio.make_figure(data, design("heatmap", "x", "y", value="v"))
        self.assertTrue(fig.axes[0].images[0].get_array().mask[0, 1])
        self.assertTrue(fig.axes[0].images[0].get_array().mask[1, 1])
        import matplotlib.pyplot as plt
        plt.close(fig)

    def test_unknown_column_fails(self):
        with self.assertRaisesRegex(ValueError, "Unknown column"):
            studio.validate_design(design("scatter", "x", "fake"), pd.DataFrame({"x": [1], "y": [2]}))

    def test_distribution_has_no_points_or_lines(self):
        from matplotlib.collections import PathCollection
        name,df,d=next(fixtures());fig,*_=studio.make_figure(df,d)
        self.assertEqual(len(fig.axes[0].lines),0)
        self.assertFalse(any(isinstance(x,PathCollection) for x in fig.axes[0].collections))
        import matplotlib.pyplot as plt
        plt.close(fig)

    def test_exports_real_dimensions_fonts_and_raster(self):
        # Allowed paths export; historical point/line plans are rejected.
        for name, df, d in fixtures():
            if name in ['paired','scatter','trend']:
                with self.subTest(chart=name), self.assertRaisesRegex(ValueError,'Forbidden by owner'):
                    studio.make_figure(df,d)
                continue
            with self.subTest(chart=name), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "out"
                report = studio.export(df, {"designs": [d], "source_sha256": "synthetic"}, out,
                                       width_mm=120, height_mm=85, dpi=300)
                self.assertEqual(report["machine_findings"], [])
                self.assertAlmostEqual(report["pdf_size_mm"][0], 120, places=3)
                self.assertAlmostEqual(report["pdf_size_mm"][1], 85, places=3)
                self.assertEqual(report["visual_review"], "pending")
                with Image.open(out / "figure.tiff") as image:
                    self.assertEqual(image.mode, "RGB")
                    self.assertEqual(image.size, (1417, 1003))
                    self.assertAlmostEqual(image.info["dpi"][0], 300)
                self.assertIn("<text", (out / "figure.svg").read_text())
                fonts = PdfReader(out / "figure.pdf").pages[0]["/Resources"]["/Font"]
                for font in fonts.values():
                    font = font.get_object()
                    self.assertEqual(font["/Subtype"], "/Type0")
                    descriptor = font["/DescendantFonts"][0].get_object()["/FontDescriptor"].get_object()
                    self.assertIn("/FontFile2", descriptor)
                with self.assertRaisesRegex(ValueError, "new or empty"):
                    studio.export(df, {"designs": [d]}, out)


class ApiTests(unittest.TestCase):
    def call_with(self, result):
        captured = {}
        def opener(req, timeout):
            captured["url"] = req.full_url
            captured["payload"] = json.loads(req.data)
            return io.BytesIO(json.dumps(result).encode())
        result = studio.request_designs({"rows": 2, "columns": []}, "brief", "test-model", "TEST-ONLY", opener)
        return result, captured

    def test_transport_and_provenance(self):
        plan = {"designs": [design("heatmap", "x", "y", value='v')]}
        result, captured = self.call_with({"id": "response-test", "model": "test-model", "status": "completed",
            "output": [{"type": "message", "content": [{"type": "output_text", "text": json.dumps(plan)}]}]})
        self.assertEqual(captured["url"], "https://api.openai.com/v1/responses")
        self.assertFalse(captured["payload"]["store"])
        self.assertTrue(captured["payload"]["text"]["format"]["strict"])
        self.assertNotIn("TEST-ONLY", json.dumps(captured["payload"]))
        self.assertEqual(result[1]["response_id"], "response-test")

    def test_refusals_and_incomplete_responses_fail(self):
        for result in [{"status": "incomplete"}, {"status": "completed", "output": [{"content": [{"type": "refusal"}]}]}]:
            with self.subTest(result=result), self.assertRaises(ValueError):
                self.call_with(result)

    def test_http_error_does_not_leak_body(self):
        def opener(req, timeout):
            raise urllib.error.HTTPError(req.full_url, 401, "unsafe-secret-detail", {}, io.BytesIO(b"secret"))
        with self.assertRaisesRegex(ValueError, "OpenAI HTTP 401") as error:
            studio.request_designs({}, "brief", "test", "TEST-ONLY", opener)
        self.assertNotIn("unsafe-secret-detail", str(error.exception))


if __name__ == "__main__":
    unittest.main()
