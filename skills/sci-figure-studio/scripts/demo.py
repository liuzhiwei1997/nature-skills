#!/usr/bin/env python3
"""Network-free synthetic fixtures. These are not research results or API output."""
from pathlib import Path
import argparse
import json
import numpy as np
import pandas as pd

from figure_studio import export, sha, write_json


def design(chart, x="condition", y="response", **kw):
    d = {"chart": chart, "style": "editorial", "x": x, "y": y,
         "group": None, "subject": None, "value": None,
         "title": "SYNTHETIC DEMO", "xlabel": "Condition", "ylabel": "Response (a.u.)",
         "colorbar_label": "Value (a.u.)", "rationale": "Synthetic renderer verification only.",
         "order": [], "caption_notes": ["SYNTHETIC DEMO; not research data."],
         "review_flags": ["No target journal has been selected."]}
    d.update(kw)
    return d


def fixtures():
    rng = np.random.default_rng(20261202)
    df = pd.DataFrame({"condition": np.repeat(["Control", "Treatment"], 12),
                       "response": np.r_[rng.normal(3, .5, 12), rng.normal(4, .8, 12)]})
    yield "distribution", df, design("distribution", order=["Control", "Treatment"])
    df = pd.DataFrame({"subject": np.tile([f"S{i:02d}" for i in range(8)], 2),
                       "condition": np.repeat(["Before", "After"], 8),
                       "response": np.r_[np.linspace(1, 4, 8), np.linspace(1, 4, 8) + rng.normal(.6, .3, 8)]})
    yield "paired", df, design("paired", subject="subject", order=["Before", "After"], style="clinical")
    df = pd.DataFrame({"x": np.tile(np.arange(12), 2), "y": rng.normal(0, 1, 24),
                       "group": np.repeat(["A", "B"], 12)})
    yield "scatter", df, design("scatter", "x", "y", group="group", xlabel="Predictor (a.u.)",
                                ylabel="Outcome (a.u.)", style="clinical")
    df = pd.DataFrame({"dose": np.tile(np.arange(7), 2),
                       "response": [1, 2, float("nan"), 3, 4, 5, 6, 1, 1.5, 2, 2.5, 3, 3.5, 4],
                       "group": np.repeat(["A", "B"], 7)})
    yield "trend", df, design("trend", "dose", "response", group="group", xlabel="Dose (Gy)", style="technical")
    df = pd.DataFrame({"method": np.tile(["A", "B", "C"], 3),
                       "region": np.repeat(["Region 1", "Region 2", "Region 3"], 3),
                       "value": [1, 2, 3, 4, float("nan"), 6, 7, 8, 9]})
    yield "heatmap", df, design("heatmap", "method", "region", value="value",
                                xlabel="Method", ylabel="Region", style="technical")


def main():
    raise ValueError('Source-free demo gallery is retired. Use source_layout_examples.py and its exact published reference ledger.')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", required=True)
    args = p.parse_args()
    root = Path(args.out)
    root.mkdir(parents=True, exist_ok=True)
    reports = []
    for name, df, d in fixtures():
        if name not in ['distribution','heatmap']:
            continue  # Historical fixtures remain for data-integrity tests only.
        csv = root / f"{name}.csv"
        if csv.exists():
            raise ValueError("Demo files already exist; choose a new directory.")
        df.to_csv(csv, index=False)
        plan = {"designs": [d], "source_sha256": sha(csv),
                "api": {"provider": None, "status": "not_called_synthetic_demo"}}
        write_json(root / f"{name}-plan.json", plan)
        report = export(df, plan, root / name, width_mm=120, height_mm=85, dpi=300)
        reports.append({"chart": name, "machine_findings": report["machine_findings"],
                        "pdf_size_mm": report["pdf_size_mm"], "png_pixels": report["png_pixels"]})
    write_json(root / "demo-report.json", reports)
    print(json.dumps(reports, ensure_ascii=False))


if __name__ == "__main__":
    main()
