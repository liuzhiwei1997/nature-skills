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
    rng = np.random.default_rng(SEED)
    xx, yy, ct, reference, candidate, rois = phantom()
    archive = out / "analytic-dose-phantom.npz"
    np.savez_compressed(archive, x=xx, y=yy, ct_hu=ct, reference_gy=reference,
                        candidate_gy=candidate, **rois)
    n = 72
    baseline = rng.normal(67.4, 1.0, n)
    data = pd.DataFrame({"subject": [f"SIM-{i:03d}" for i in range(n)],
                         "reference_d95_gy": baseline,
                         "candidate_d95_gy": baseline + rng.normal(.55, .6, n),
                         "bladder_delta_dmean_gy": rng.normal(-3.2, 1.5, n),
                         "rectum_delta_dmean_gy": rng.normal(-2.4, 1.2, n),
                         "femur_delta_dmax_gy": rng.normal(-.5, .85, n)})
    csv = out / "dose-cohort-simulated.csv"
    data.to_csv(csv, index=False)
    dose_grid = np.linspace(0, 80, 321)
    dvh = []
    with plt.rc_context(RC):
        fig = plt.figure(figsize=(183 / 25.4, 146 / 25.4))
        layout = fig.add_gridspec(2, 1, left=.075, right=.985, top=.925,
                                  bottom=.16, height_ratios=[1.02, 1], hspace=.5)
        top = layout[0].subgridspec(1, 4, wspace=.09)
        for j, title in enumerate(["Planning CT", "Reference plan", "Candidate plan", "Dose difference"]):
            ax = fig.add_subplot(top[j])
            ax.imshow(ct, origin="lower", extent=[-140, 140, -110, 110], cmap="gray", vmin=-160, vmax=240)
            if j in [1, 2]:
                dose = reference if j == 1 else candidate
                im = ax.imshow(np.ma.masked_less(dose, 5), origin="lower", extent=[-140, 140, -110, 110],
                               cmap="inferno", vmin=0, vmax=75, alpha=.70)
                for roi in ["target", "bladder", "rectum"]:
                    ax.contour(xx, yy, rois[roi], levels=[.5], colors=[COLORS[roi]], linewidths=.6)
            if j == 3:
                diff = candidate - reference
                im = ax.imshow(np.ma.masked_where(ct < -500, diff), origin="lower",
                               extent=[-140, 140, -110, 110], cmap="RdBu_r", vmin=-20, vmax=20)
            ax.set_title(title, fontsize=7.4, pad=6)
            if j == 0:
                ax.text(-.14, 1.13, "a", transform=ax.transAxes, fontsize=10, weight="bold")
                scale_bar(ax)
                ax.text(-130, 92, "W/L 400/40 HU", color="white", fontsize=5.4)
            if j in [2, 3]:
                cbar = fig.colorbar(im, ax=ax, location="bottom", fraction=.075, pad=.07,
                                    ticks=([0, 35, 70] if j == 2 else [-20, 0, 20]))
                cbar.set_label("Dose (Gy)" if j == 2 else "$\\Delta$ dose (Gy)", size=6.5, labelpad=1)
                cbar.ax.tick_params(labelsize=5.8, length=2)
                cbar.outline.set_linewidth(.4)
            ax.set_axis_off()
        bottom = layout[1].subgridspec(1, 3, width_ratios=[1.18, .80, 1.12], wspace=.65)
        ax = fig.add_subplot(bottom[0])
        for roi in ["target", "bladder", "rectum"]:
            for method, field, ls in [("Reference", reference, "--"), ("Candidate", candidate, "-")]:
                volume = (field[rois[roi]][:, None] >= dose_grid).mean(axis=0) * 100
                ax.plot(dose_grid, volume, color=COLORS[roi], lw=1.1, ls=ls,
                        marker={"target": "o", "bladder": "s", "rectum": "^"}[roi],
                        markevery=40, ms=2.3, markerfacecolor="white", markeredgewidth=.5)
                dvh.extend({"roi": roi, "method": method, "dose_gy": float(d), "volume_pct": float(v)} for d, v in zip(dose_grid, volume))
        panel(ax, "b", "Dose–volume relationship")
        ax.set(xlim=(0, 80), ylim=(0, 103), xlabel="Dose (Gy)", ylabel="Volume (%)")
        ax.set_xticks([0, 20, 40, 60, 80]);ax.set_yticks([0, 25, 50, 75, 100])
        handles = [Line2D([], [], color=COLORS[k], label=k.capitalize(),
                         marker={"target": "o", "bladder": "s", "rectum": "^"}[k],
                         ms=2.5, markerfacecolor="white") for k in ["target", "bladder", "rectum"]]
        handles += [Line2D([], [], color="#555555", ls=ls, label=label) for ls, label in [("--", "Reference"), ("-", "Candidate")]]
        ax.legend(handles=handles, loc="lower left", fontsize=5.5, handlelength=1.6, labelspacing=.45)
        ax = fig.add_subplot(bottom[1])
        for i in range(n):
            ax.plot([0, 1], [data.iloc[i].reference_d95_gy, data.iloc[i].candidate_d95_gy], color="#A4ABB0", alpha=.25, lw=.45)
        for k, field in enumerate(["reference_d95_gy", "candidate_d95_gy"]):
            values = data[field].to_numpy()
            color = [COLORS["reference"], COLORS["candidate"]][k]
            ax.scatter(k + rng.uniform(-.065, .065, n), values, s=3.5, color=color, alpha=.45, lw=0)
            mean, ci = mean_ci(values, rng)
            ax.errorbar(k, mean, yerr=[[mean - ci[0]], [ci[1] - mean]], color="#111111",
                        fmt="o", ms=3, capsize=3, lw=1.1, zorder=5)
        panel(ax, "c", "Target coverage")
        ax.set(xlim=(-.35, 1.35), ylim=(64, 72), ylabel="$D_{95}$ (Gy)")
        ax.set_xticks([0, 1], ["Reference", "Candidate"], rotation=25, ha="right")
        ax.set_yticks([64, 66, 68, 70, 72])
        ax.text(.03, .96, "72 simulated subjects", transform=ax.transAxes, fontsize=5.6, va="top")
        ax = fig.add_subplot(bottom[2])
        ax.axvline(0, color="#969CA1", lw=.65, ls="--")
        endpoints = [("Bladder $D_{mean}$", "bladder_delta_dmean_gy"),
                     ("Rectum $D_{mean}$", "rectum_delta_dmean_gy"),
                     ("Femur $D_{max}$", "femur_delta_dmax_gy")]
        summary = []
        for i, (label, field) in enumerate(endpoints):
            mean, ci = mean_ci(data[field], rng)
            ax.errorbar(mean, i, xerr=[[mean - ci[0]], [ci[1] - mean]], fmt="s", ms=4,
                        color=COLORS["candidate"], capsize=2.5, lw=1.1)
            summary.append({"endpoint": field, "mean": mean, "ci_low": float(ci[0]), "ci_high": float(ci[1])})
        panel(ax, "d", "Organ-at-risk sparing")
        ax.set_yticks(range(3), [p[0] for p in endpoints], fontsize=6.2)
        ax.set(xlim=(-4.5, 1), ylim=(2.65, -.65), xlabel="$\\Delta$ dose (Gy)")
        ax.set_xticks([-4, -2, 0])
        ax.text(.02, .03, "Candidate − reference", transform=ax.transAxes, fontsize=5.7, color="#666666")
        ax.spines["left"].set_visible(False);ax.tick_params(axis="y", length=0)
        footer(fig, "Original layout study • voxel-derived DVH; simulated cohort is separate • means with subject-bootstrap 95% CIs")
        dvh_csv = out / "phantom-dvh.csv";pd.DataFrame(dvh).to_csv(dvh_csv, index=False)
        write_json(out / "dose-endpoint-summary.json", summary)
        caption = ("SIMULATED DATA, NOT CLINICAL EVIDENCE. (a) Analytic phantom with fixed W/L 400/40 HU. "
                   "Both plans use a shared 0–75 Gy display; overlay below 5 Gy is masked. Difference is candidate minus reference, "
                   "shown on a symmetric ±20 Gy scale. Scale bar 30 mm. "
                   "(b) Cumulative DVHs computed from phantom voxels and ROI masks; colors/markers encode anatomy, line styles encode plans. "
                   "(c,d) Separate simulated cohort of 72 independent subjects: paired target coverage and subject-level dose differences. "
                   "Squares/black dots show arithmetic means; intervals are 95% percentile bootstrap CIs, 2000 subject resamples, seed 20261202. "
                   "No p values or clinical thresholds are claimed. Layout reference: Nature Medicine 2021, doi:10.1038/s41591-021-01359-w, Fig.4; no published panel or data copied.")
        return save_figure(fig, out, "radiotherapy-composite", caption, [archive, csv, dvh_csv])


def segmentation_study(out):
    rng = np.random.default_rng(SEED + 1)
    xx, yy, ct, _, _, rois = phantom()
    cohort_rows, roi_rows = [], []
    for center, n, shift in [("Internal", 48, 0), ("External A", 40, -.025), ("External B", 36, -.045)]:
        for i in range(n):
            baseline = np.clip(rng.normal(.83 + shift, .055), .5, .99)
            candidate = np.clip(baseline + rng.normal(.045, .025), .5, .995)
            volume = np.exp(rng.uniform(np.log(2), np.log(230)))
            prediction = volume * np.exp(rng.normal(.015, .12))
            sid = f"{center.replace(' ', '-')}-{i:03d}"
            cohort_rows.append({"subject": sid, "center": center, "baseline_dice": baseline,
                                "candidate_dice": candidate, "reference_volume_ml": volume,
                                "candidate_volume_ml": prediction})
            for organ in ["Target", "Bladder", "Rectum", "Femur"]:
                roi_rows.append({"subject": sid, "center": center, "organ": organ,
                                 "delta_dice": rng.normal({"Target": .045, "Bladder": .025, "Rectum": .055, "Femur": .015}[organ] + shift * .3, .025)})
    data = pd.DataFrame(cohort_rows);roi_data = pd.DataFrame(roi_rows)
    csv = out / "segmentation-cohort-simulated.csv";data.to_csv(csv, index=False)
    roi_csv = out / "organ-deltas-simulated.csv";roi_data.to_csv(roi_csv, index=False)
    with plt.rc_context(RC):
        fig = plt.figure(figsize=(183 / 25.4, 157 / 25.4))
        grid = fig.add_gridspec(2, 1, left=.075, right=.98, top=.925, bottom=.16,
                               height_ratios=[1.02, 1], hspace=.43)
        plate = grid[0].subgridspec(2, 3, hspace=.07, wspace=.07)
        masks = []
        for row in range(2):
            angle = np.arctan2(yy + 13, xx)
            radius = np.sqrt((xx / (26 - row * 4)) ** 2 + ((yy + 13) / (22 + row * 2)) ** 2)
            truth = radius < 1 + .05 * np.sin(5 * angle)
            baseline = np.sqrt(((xx + 3 + row * 2) / (25 - row * 3)) ** 2 + ((yy + 11) / 21) ** 2) < 1 + .12 * np.cos(3 * angle)
            candidate = np.sqrt(((xx + .8) / (26 - row * 4)) ** 2 + ((yy + 12.5) / (22 + row * 2)) ** 2) < 1 + .045 * np.sin(5 * angle)
            masks.append({"truth": truth, "baseline": baseline, "candidate": candidate})
            for col, (label, mask, color) in enumerate([
                ("Reference contour", truth, "#F5D572"),
                ("Baseline", baseline, "#B4A0CD"),
                ("Candidate", candidate, "#56C6B7")]):
                ax = fig.add_subplot(plate[row, col])
                ax.imshow(ct, origin="lower", extent=[-140, 140, -110, 110], cmap="gray", vmin=-160, vmax=240)
                if col:
                    ax.contour(xx, yy, truth, levels=[.5], colors=["#F5D572"], linewidths=.6, linestyles="--")
                ax.contour(xx, yy, mask, levels=[.5], colors=[color], linewidths=.95)
                ax.set(xlim=(-58, 58), ylim=(-49, 24));ax.set_axis_off()
                if row == 0:
                    ax.set_title(label, fontsize=7.4, pad=6)
                if col == 0:
                    ax.text(-53, 18, f"Phantom {row + 1:02d}", color="white", fontsize=6)
                    scale_bar(ax, 20, x=27, y=-42)
                    if row == 0:
                        ax.text(-.12, 1.14, "a", transform=ax.transAxes, fontsize=10, weight="bold")
                else:
                    dice = 2 * (mask & truth).sum() / (mask.sum() + truth.sum())
                    ax.text(-53, -46, f"Dice {dice:.3f}", color="white", fontsize=6)
        bottom = grid[1].subgridspec(1, 3, width_ratios=[1.14, 1, 1], wspace=.63)
        ax = fig.add_subplot(bottom[0])
        sites = ["Internal", "External A", "External B"]
        counts = []
        for j, site in enumerate(sites):
            subset = data[data.center == site];counts.append(len(subset))
            for k, field in enumerate(["baseline_dice", "candidate_dice"]):
                values = subset[field].to_numpy();pos = j + (k - .5) * .31
                color = [COLORS["baseline"], COLORS["candidate"]][k]
                violin = ax.violinplot(values, positions=[pos], widths=.28, showextrema=False)
                for body in violin["bodies"]:
                    body.set_facecolor(color);body.set_alpha(.18);body.set_edgecolor("none")
                ax.scatter(pos + rng.uniform(-.065, .065, len(values)), values, s=2.2, color=color, alpha=.4, lw=0)
                q1, median, q3 = np.quantile(values, [.25, .5, .75])
                ax.plot([pos, pos], [q1, q3], color=color, lw=2)
                ax.scatter(pos, median, s=8, c="white", edgecolors=color, linewidths=.8, zorder=4)
        panel(ax, "b", "Case-level performance")
        ax.set(ylabel="Dice coefficient", ylim=(.58, 1.025), xlim=(-.5, 2.5))
        ax.set_xticks(range(3), [f"{s}\n$n$ = {n}" for s, n in zip(sites, counts)], fontsize=5.8)
        ax.set_yticks([.6, .7, .8, .9, 1])
        ax.legend(handles=[Line2D([], [], color=COLORS[k], marker="o", ms=3, lw=0, label=k.capitalize()) for k in ["baseline", "candidate"]],
                  loc="upper center", ncol=2, fontsize=5.8, handletextpad=.35, columnspacing=.7)
        ax = fig.add_subplot(bottom[1])
        table = roi_data.groupby(["organ", "center"])["delta_dice"].median().unstack().reindex(
            index=["Target", "Bladder", "Rectum", "Femur"], columns=sites)
        cmap = LinearSegmentedColormap.from_list("clinical_delta", ["#B46B50", "#FAFAF8", "#177F86"])
        image = ax.imshow(table, cmap=cmap, norm=TwoSlopeNorm(vmin=-.08, vcenter=0, vmax=.08), aspect="auto")
        for i in range(4):
            for j in range(3):
                ax.text(j, i, f"{table.iloc[i, j]:+.3f}", ha="center", va="center", fontsize=6.2,
                        color=("white" if table.iloc[i, j] > .048 else "#30363A"))
        panel(ax, "c", "Transfer across sites")
        ax.set_xticks(range(3), ["Internal", "Ext. A", "Ext. B"], fontsize=6)
        ax.set_yticks(range(4), table.index, fontsize=6.3)
        ax.tick_params(length=0);ax.spines[:].set_visible(False)
        cbar = fig.colorbar(image, ax=ax, location="bottom", fraction=.065, pad=.18, ticks=[-.08, 0, .08])
        cbar.ax.tick_params(labelsize=5.8, length=2);cbar.outline.set_visible(False)
        cbar.set_label("Median paired $\\Delta$ Dice", size=6.2, labelpad=2)
        ax = fig.add_subplot(bottom[2])
        for j, site in enumerate(sites):
            subset = data[data.center == site]
            ax.scatter(subset.reference_volume_ml, subset.candidate_volume_ml, s=9,
                       marker=["o", "s", "^"][j], facecolors="none", edgecolors="#426C79", alpha=.75, lw=.55, label=site)
        ax.plot([1, 300], [1, 300], lw=.75, color="#7C8287", ls="--", zorder=0)
        ax.set(xscale="log", yscale="log", xlim=(1, 300), ylim=(1, 300),
               xlabel="Reference volume (ml)", ylabel="Candidate volume (ml)")
        ax.set_aspect("equal", adjustable="box")
        ax.set_anchor("N")
        ax.set_xticks([1, 10, 100], ["1", "10", "100"])
        ax.set_yticks([1, 10, 100], ["1", "10", "100"])
        ax.minorticks_off();panel(ax, "d", "Volume agreement")
        ax.legend(loc="upper left", fontsize=5.4, handletextpad=.2, borderpad=.1)
        ax.text(.98, .03, "124 simulated subjects", transform=ax.transAxes, ha="right", fontsize=5.4, color="#666666")
        footer(fig, "Original layout study • matched phantom views and case-level estimates • simulated cohorts are separate from the image plate")
        archive = out / "segmentation-phantom.npz"
        np.savez_compressed(archive, x=xx, y=yy, ct_hu=ct,
                            **{f"case{i + 1}_{key}": val for i, case in enumerate(masks) for key, val in case.items()})
        caption = ("SIMULATED DATA, NOT CLINICAL EVIDENCE. (a) Two analytic mask examples on the same synthetic CT plane, "
                   "identical crop and W/L 400/40 HU. Yellow dashed contours indicate the reference; method contours are solid. "
                   "Dice values are computed from the shown binary masks; 20 mm scale bars. (b) Separate simulated cohorts, "
                   "48/40/36 independent subjects; each point is one simulated subject, violin shows KDE, vertical line IQR and white dot median. "
                   "(c) Median subject-level candidate-minus-baseline Dice by region and site, symmetric color scale centered on zero. "
                   "(d) Paired simulated volumes with a y=x identity line and equal log axes; markers encode site. "
                   "No causal, clinical, or significance claim. Composition references: MedSAM Nat Commun 2024 Fig.3/4 and "
                   "Radiology 2025 doi:10.1148/radiol.233029 Fig.3/4 captions; no published panels or numerical results copied.")
        return save_figure(fig, out, "imaging-composite", caption, [csv, roi_csv, archive])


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
