#!/usr/bin/env python3
"""Original field-specific figure studies using simulated cohorts and analytic phantoms.

Layout principles were studied in the papers listed in references/literature-atlas.md.
No patient images, published panels, or published numerical results are reproduced.
"""
from pathlib import Path
import argparse
import json
import os
os.environ.setdefault("MPLCONFIGDIR", "/tmp/sci-figure-studio-mpl")
os.environ.setdefault("XDG_CACHE_HOME", "/tmp/sci-figure-studio-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd
from PIL import Image
from pypdf import PdfReader

from figure_studio import sha, write_json

SEED = 20261202
COLORS = {"reference": "#696E76", "baseline": "#9A87B2", "candidate": "#147E85",
          "target": "#BC4E56", "bladder": "#267F91", "rectum": "#8C70A3"}
RC = {"font.family": "DejaVu Sans", "font.size": 7,
      "axes.labelsize": 7, "axes.titlesize": 8, "xtick.labelsize": 6.5,
      "ytick.labelsize": 6.5, "axes.linewidth": .6, "lines.linewidth": 1,
      "axes.spines.top": False, "axes.spines.right": False,
      "xtick.major.size": 2.5, "ytick.major.size": 2.5,
      "xtick.major.width": .6, "ytick.major.width": .6,
      "pdf.fonttype": 42, "svg.fonttype": "none", "text.usetex": False,
      "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white"}


def mean_ci(values, rng, repeats=2000):
    """Percentile bootstrap of independent simulated subject-level observations."""
    values = np.asarray(values, dtype=float)
    draws = rng.choice(values, (repeats, len(values)), replace=True).mean(axis=1)
    return float(values.mean()), np.quantile(draws, [.025, .975])


def phantom():
    x = np.linspace(-140, 140, 256)
    y = np.linspace(-110, 110, 224)
    xx, yy = np.meshgrid(x, y)
    body = (xx / 124) ** 2 + (yy / 95) ** 2 < 1
    rng = np.random.default_rng(SEED)
    ct = np.full(xx.shape, -1000., dtype=float)
    ct[body] = 35 + rng.normal(0, 9, body.sum())
    inner = (xx / 112) ** 2 + (yy / 84) ** 2 < 1
    ct[body & ~inner] = -95 + rng.normal(0, 6, (body & ~inner).sum())
    # Analytic tissue shapes, not a generated or acquired patient scan.
    for center in [-76, 76]:
        outer = ((xx - center) / 20) ** 2 + ((yy + 20) / 25) ** 2 < 1
        marrow = ((xx - center) / 14) ** 2 + ((yy + 20) / 18) ** 2 < 1
        ct[outer] = 850 + rng.normal(0, 40, outer.sum())
        ct[marrow] = 120 + rng.normal(0, 18, marrow.sum())
    angle = np.arctan2(yy + 13, xx)
    radius = np.sqrt((xx / 26) ** 2 + ((yy + 13) / 22) ** 2)
    target = radius < 1 + .05 * np.sin(5 * angle)
    bladder = (xx / 32) ** 2 + ((yy - 37) / 22) ** 2 < 1
    rectum = (xx / 16) ** 2 + ((yy + 56) / 14) ** 2 < 1
    ct[target] = 65 + rng.normal(0, 5, target.sum())
    ct[bladder] = 12 + rng.normal(0, 4, bladder.sum())
    ct[rectum] = 45 + rng.normal(0, 8, rectum.sum())
    reference = 72 * np.exp(-.5 * ((xx / 53) ** 4 + ((yy + 12) / 48) ** 4))
    candidate = 72.5 * np.exp(-.5 * ((xx / 48) ** 4 + ((yy + 12) / 43) ** 4))
    notch = 4 * np.exp(-.5 * ((xx / 28) ** 2 + ((yy - 39) / 14) ** 2))
    candidate = np.clip(candidate - notch, 0, None)
    reference[~body] = 0
    candidate[~body] = 0
    return xx, yy, ct, reference, candidate, {"target": target, "bladder": bladder, "rectum": rectum}


def panel(ax, letter, title):
    ax.set_title(title, loc="left", pad=9, fontweight="medium")
    ax.text(-.16, 1.07, letter, transform=ax.transAxes, fontsize=10,
            fontweight="bold", va="bottom", ha="left")


def footer(fig, text):
    fig.text(.06, .022, "SIMULATED DATA  /  ANALYTIC PHANTOM", fontsize=6,
             color="#555B62", weight="bold")
    fig.text(.06, .006, text, fontsize=5.7, color="#555B62")


def scale_bar(ax, length=30, x=75, y=-86):
    ax.plot([x, x + length], [y, y], lw=1.8, color="white", solid_capstyle="butt")
    ax.text(x + length / 2, y + 6, f"{length} mm", color="white", ha="center", fontsize=5.8)


def save_figure(fig, out, name, caption, source_files):
    """Export a fixed page; require human visual review in addition to these checks."""
    out = Path(out)
    with plt.rc_context(RC):
        fig.savefig(out / f"{name}.pdf", facecolor="white", bbox_inches=None)
        fig.savefig(out / f"{name}.svg", facecolor="white", bbox_inches=None)
        fig.savefig(out / f"{name}.png", dpi=400, facecolor="white", bbox_inches=None)
        fig.savefig(out / f"{name}-preview.png", dpi=180, facecolor="white", bbox_inches=None)
    with Image.open(out / f"{name}.png") as im:
        im.convert("RGB").save(out / f"{name}.tiff", compression="tiff_lzw", dpi=(400, 400))
        im.convert("L").save(out / f"{name}-grayscale.png", dpi=(400, 400))
    (out / f"{name}-caption.txt").write_text(caption + "\n", encoding="utf-8")
    box = PdfReader(out / f"{name}.pdf").pages[0].mediabox
    manifest = {"kind": "original_synthetic_layout_study", "seed": SEED,
                "api_called": False, "patient_data_used": False,
                "published_images_reproduced": False,
                "pdf_size_mm": [float(box.width) * 25.4 / 72, float(box.height) * 25.4 / 72],
                "font_pt": 7, "raster_dpi": 400,
                "bootstrap": ("subject-level percentile bootstrap, 2000 repetitions" if name == "radiotherapy-composite" else None),
                "sources": {p.name: sha(p) for p in source_files},
                "script_sha256": sha(__file__), "visual_review": "pending",
                "journal_compliance": "pending", "literature": "references/literature-atlas.md"}
    write_json(out / f"{name}-manifest.json", manifest)
    plt.close(fig)
    return manifest


def dose_study(out):
    raise ValueError('Legacy point/line layout forbidden by owner preference; use preference_examples.py.')


def segmentation_study(out):
    raise ValueError('Legacy point/line layout forbidden by owner preference; use preference_examples.py.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    out = Path(args.out)
    if out.exists() and any(out.iterdir()):
        parser.error("Choose a new or empty output directory; examples are never overwritten.")
    out.mkdir(parents=True, exist_ok=True)
    reports = {"radiotherapy": dose_study(out), "imaging": segmentation_study(out)}
    write_json(out / "publication-examples-report.json", reports)
    print(json.dumps({k: v["pdf_size_mm"] for k, v in reports.items()}))


if __name__ == "__main__":
    main()
