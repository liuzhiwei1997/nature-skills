import io
import json
from pathlib import Path
import sys
import unittest
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from literature_design import eligible_journal, eligible_sources, propose, SCHEMA
from publication_examples import mean_ci, phantom


class LiteraturePolicyTests(unittest.TestCase):
    def test_gate_rejects_other_schemes_ranks_and_unknown_sources(self):
        good = {"scheme": "CAS", "edition": 2025, "scope": "large_category", "rank": 1,
                "top": True, "verified": True, "source_url": "https://library.example.edu/list"}
        self.assertTrue(eligible_journal(good))
        self.assertTrue(eligible_journal({**good, "rank": 2}))
        for change in [{"scheme": "JCR"}, {"rank": 2, "top": False}, {"rank": 3},
                       {"rank": 4}, {"verified": False}, {"edition": 2026}, {"scope": "small_category"}]:
            self.assertFalse(eligible_journal({**good, **change}), change)
        self.assertFalse(eligible_journal({}))

    def plan(self, journal="Nature Medicine", doi="10.1038/s41591-021-01359-w"):
        plan = {key: "proposal" for key in SCHEMA["properties"]}
        plan.update({"source_template_id":"clinical-grouped-bars","width_mm": 183, "height_mm": 83,
                     "references": [{"journal": journal, "doi": doi, "figure_number": "3",
                        "access_scope": "notes-only", "observed_design_principle": "paired evidence",
                        "adaptation_for_this_task": "original composition"}],
                     "panels": [{"source_doi":doi,"source_figure_panel":"3a","preserved_layout":["two grouped bar axes"],"deviations":["simulated data"],"label": "a", "question": "binary endpoints", "encoding": "grouped vertical bars",
                        "position_and_relative_area": "top half", "required_data": ["real imaging"],
                        "statistics_and_independent_unit": "patient", "consistency_checks": ["shared window"]}],
                     "visual_decisions": [], "do_not_imitate": [], "unresolved_questions": []})
        return plan

    def call(self, plan):
        captured = {}
        def opener(request, timeout):
            captured.update(json.loads(request.data))
            return io.BytesIO(json.dumps({"status": "completed", "id": "mock-only", "model": "test",
                "output": [{"content": [{"type": "output_text", "text": json.dumps(plan)}]}]}).encode())
        return propose("brief", "notes", [], "test", "TEST-ONLY", opener), captured

    def test_api_receives_only_eligible_reference_records(self):
        result, payload = self.call(self.plan())
        user = json.loads(payload["input"][0]["content"][0]["text"])
        self.assertEqual(user["only_permitted_style_sources"], eligible_sources())
        self.assertFalse(payload["store"])
        self.assertTrue(payload["text"]["format"]["strict"])
        self.assertEqual(result["scientific_review"], "pending")

    def test_model_cannot_sneak_in_disallowed_journals(self):
        with self.assertRaisesRegex(ValueError, "disallowed journal"):
            self.call(self.plan("Unknown Journal", "10.0000/fake"))

    def test_owner_preference_overrides_eligible_paper_style(self):
        plan=self.plan();plan['panels'][0]['encoding']='forest plot with confidence intervals'
        with self.assertRaisesRegex(ValueError,'Forbidden by owner'):
            self.call(plan)

    def test_invented_or_unattributed_layout_is_rejected(self):
        for change in ['unknown-template','missing-panel-source','invented-subpanel']:
            plan=self.plan()
            if change=='unknown-template':plan['source_template_id']='new-creative-chart'
            elif change=='missing-panel-source':plan['panels'][0]['source_doi']=''
            else:plan['panels'][0]['source_figure_panel']='3z'
            with self.subTest(change=change), self.assertRaisesRegex(ValueError,'reviewed source template'):
                self.call(plan)

    def test_unattributed_images_are_rejected_before_network(self):
        with self.assertRaisesRegex(ValueError, "eligible source DOI"):
            propose("brief", "notes", ["not-opened.png"], "test", "TEST-ONLY")


class ScientificExampleTests(unittest.TestCase):
    def test_subject_bootstrap_respects_translation(self):
        values = np.arange(1, 16, dtype=float)
        a, ci_a = mean_ci(values, np.random.default_rng(1))
        b, ci_b = mean_ci(values + 5, np.random.default_rng(1))
        self.assertAlmostEqual(b - a, 5)
        np.testing.assert_allclose(ci_b - ci_a, 5)

    def test_phantom_dvh_is_measured_and_monotone(self):
        xx, yy, ct, reference, candidate, masks = phantom()
        self.assertEqual(xx.shape, ct.shape)
        self.assertTrue(np.all(reference >= 0))
        for mask in masks.values():
            self.assertGreater(mask.sum(), 0)
            for dose in [reference, candidate]:
                dvh = (dose[mask][:, None] >= np.linspace(0, 80, 100)).mean(axis=0)
                self.assertEqual(dvh[0], 1)
                self.assertEqual(dvh[-1], 0)
                self.assertTrue(np.all(np.diff(dvh) <= 0))


if __name__ == "__main__":
    unittest.main()
