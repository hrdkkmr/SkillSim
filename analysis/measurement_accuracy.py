#!/usr/bin/env python3
"""
measurement_accuracy.py — SkillSim offline analysis
=====================================================

Compares app-measured distance, angle and speed readings against manually
recorded ground truth (ruler, protractor, stopwatch).

The ground truth CSV template is provided alongside this script as
ground_truth_template.csv. Fill it in during a measurement session:
- Set up the sprayer at a fixed, measured distance and angle.
- Record the app reading and the manual measurement for each stroke.

Outputs:
  - Bland-Altman plots (bias and limits of agreement) per measurement
  - Error distribution histograms
  - results/measurement_accuracy.json — bias, LOA, RMSE per measurement

Usage:
    python measurement_accuracy.py --gt ground_truth.csv
    python measurement_accuracy.py --gt ground_truth.csv --out results/
"""

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

# ---------------------------------------------------------------------------
# Expected columns in the ground truth CSV
# ---------------------------------------------------------------------------

MEASUREMENTS = {
    "distance_mm": {
        "app_col": "app_distance_mm",
        "gt_col": "gt_distance_mm",
        "unit": "mm",
        "label": "Distance to paper",
    },
    "pitch_deg": {
        "app_col": "app_pitch_deg",
        "gt_col": "gt_pitch_deg",
        "unit": "°",
        "label": "Spray angle (pitch)",
    },
    "yaw_deg": {
        "app_col": "app_yaw_deg",
        "gt_col": "gt_yaw_deg",
        "unit": "°",
        "label": "Spray angle (yaw)",
    },
    "speed_mm_s": {
        "app_col": "app_speed_mm_s",
        "gt_col": "gt_speed_mm_s",
        "unit": "mm/s",
        "label": "Stroke speed",
    },
}


def bland_altman_stats(app: np.ndarray, gt: np.ndarray):
    """Return bias, std_diff, lower_loa, upper_loa, rmse."""
    diff = app - gt
    mean_val = (app + gt) / 2
    bias = np.mean(diff)
    std_diff = np.std(diff, ddof=1)
    lower_loa = bias - 1.96 * std_diff
    upper_loa = bias + 1.96 * std_diff
    rmse = float(np.sqrt(np.mean(diff ** 2)))
    return {
        "bias": float(bias),
        "std": float(std_diff),
        "lower_loa_95": float(lower_loa),
        "upper_loa_95": float(upper_loa),
        "rmse": rmse,
        "n": int(len(diff)),
    }


def run_analysis(df: pd.DataFrame, out_dir: str) -> dict:
    os.makedirs(out_dir, exist_ok=True)
    results = {}

    n_meas = sum(1 for m in MEASUREMENTS.values()
                 if m["app_col"] in df.columns and m["gt_col"] in df.columns)
    if n_meas == 0:
        print("[ERROR] No matching measurement columns found in the CSV.")
        return results

    ncols = min(2, n_meas)
    nrows = -(-n_meas // ncols)  # ceiling division
    fig_ba = plt.figure(figsize=(7 * ncols, 5 * nrows))
    gs_ba = gridspec.GridSpec(nrows, ncols, figure=fig_ba, hspace=0.5, wspace=0.4)
    fig_ba.suptitle("Bland-Altman: App vs manual ground truth", fontsize=13)

    fig_hist = plt.figure(figsize=(7 * ncols, 4 * nrows))
    gs_hist = gridspec.GridSpec(nrows, ncols, figure=fig_hist, hspace=0.5, wspace=0.4)
    fig_hist.suptitle("Measurement error distribution", fontsize=13)

    idx = 0
    for key, info in MEASUREMENTS.items():
        if info["app_col"] not in df.columns or info["gt_col"] not in df.columns:
            continue

        sub = df[[info["app_col"], info["gt_col"]]].dropna()
        app_vals = sub[info["app_col"]].values.astype(float)
        gt_vals = sub[info["gt_col"]].values.astype(float)
        stats = bland_altman_stats(app_vals, gt_vals)
        results[key] = stats

        mean_val = (app_vals + gt_vals) / 2
        diff = app_vals - gt_vals

        # Bland-Altman
        ax_ba = fig_ba.add_subplot(gs_ba[idx // ncols, idx % ncols])
        ax_ba.scatter(mean_val, diff, alpha=0.6, s=30)
        ax_ba.axhline(stats["bias"], color="red", linestyle="--",
                      label=f"Bias = {stats['bias']:.2f}{info['unit']}")
        ax_ba.axhline(stats["upper_loa_95"], color="orange", linestyle=":",
                      label=f"+1.96σ = {stats['upper_loa_95']:.2f}{info['unit']}")
        ax_ba.axhline(stats["lower_loa_95"], color="orange", linestyle=":",
                      label=f"-1.96σ = {stats['lower_loa_95']:.2f}{info['unit']}")
        ax_ba.set_xlabel(f"Mean ({info['unit']})")
        ax_ba.set_ylabel(f"App − GT ({info['unit']})")
        ax_ba.set_title(info["label"])
        ax_ba.legend(fontsize=7)

        # Histogram
        ax_h = fig_hist.add_subplot(gs_hist[idx // ncols, idx % ncols])
        ax_h.hist(diff, bins=max(5, len(diff) // 3), color="#3498db", edgecolor="white")
        ax_h.axvline(0, color="black", linestyle="--", linewidth=1)
        ax_h.axvline(stats["bias"], color="red", linestyle="--",
                     label=f"Bias={stats['bias']:.2f}{info['unit']}")
        ax_h.set_xlabel(f"App − GT ({info['unit']})")
        ax_h.set_ylabel("Count")
        ax_h.set_title(f"{info['label']}  RMSE={stats['rmse']:.2f}{info['unit']}")
        ax_h.legend(fontsize=7)

        print(f"  {info['label']:30s}  "
              f"bias={stats['bias']:+.2f}{info['unit']}  "
              f"LOA=[{stats['lower_loa_95']:.2f}, {stats['upper_loa_95']:.2f}]  "
              f"RMSE={stats['rmse']:.2f}{info['unit']}  "
              f"n={stats['n']}")
        idx += 1

    fig_ba.savefig(os.path.join(out_dir, "bland_altman.png"), dpi=150,
                   bbox_inches="tight")
    fig_hist.savefig(os.path.join(out_dir, "error_histograms.png"), dpi=150,
                     bbox_inches="tight")
    plt.close("all")

    json_path = os.path.join(out_dir, "measurement_accuracy.json")
    with open(json_path, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nResults saved to {out_dir}/")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--gt", required=True,
                        help="Ground truth CSV file (use ground_truth_template.csv)")
    parser.add_argument("--out", default="results",
                        help="Output directory (default: results)")
    args = parser.parse_args()

    if not os.path.exists(args.gt):
        print(f"[ERROR] File not found: {args.gt}")
        print("Copy and fill in ground_truth_template.csv first.")
        sys.exit(1)

    df = pd.read_csv(args.gt)
    print(f"Loaded {len(df)} rows from {args.gt}")
    run_analysis(df, args.out)


if __name__ == "__main__":
    main()
