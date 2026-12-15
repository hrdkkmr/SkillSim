#!/usr/bin/env python3
"""
probe_analysis.py — SkillSim offline analysis
===============================================

Analyses constraint-probe session data:
  - Per-probe effect sizes (Cohen's d vs baseline)
  - How often each probe was the winner
  - How often the stopping rule fired (vs max-rounds cap)
  - Confounding: how much did non-targeted variables change during each probe?

Usage:
    python probe_analysis.py --data exports/
    python probe_analysis.py --data exports/ --out results/
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import scipy.stats as stats

PROBE_TYPES = ["speed", "angle", "distance", "baseline", "washout"]
COVERAGE_PRIMARY = "coverage_fraction"


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def load_probe_data(data_dir: str) -> pd.DataFrame:
    """Load all probe_sessions_*.csv files."""
    data_path = Path(data_dir)
    files = list(data_path.rglob("probe_sessions*.csv"))
    if not files:
        raise FileNotFoundError(
            f"No probe_sessions CSV files found in {data_dir}. "
            "Export a session that includes probe rounds."
        )
    dfs = [pd.read_csv(f) for f in files]
    df = pd.concat(dfs, ignore_index=True)
    print(f"Loaded {len(df)} probe strokes from {len(dfs)} file(s).")
    return df


# ---------------------------------------------------------------------------
# Effect-size analysis
# ---------------------------------------------------------------------------

def cohens_d(a: np.ndarray, b: np.ndarray) -> float:
    """Cohen's d: (mean_b - mean_a) / pooled_std."""
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    pooled = np.sqrt((np.std(a, ddof=1) ** 2 + np.std(b, ddof=1) ** 2) / 2)
    if pooled == 0:
        return float("nan")
    return float((np.mean(b) - np.mean(a)) / pooled)


def analyse_sessions(df: pd.DataFrame) -> dict:
    """
    For each probe session, compute per-probe effect sizes, winner,
    and whether the stopping rule fired.
    Returns a summary dict.
    """
    if "session_id" not in df.columns or "probe_condition" not in df.columns:
        print("[WARN] Expected 'session_id' and 'probe_condition' columns.")
        return {}

    results = {
        "per_probe_effect_sizes": {},
        "winner_counts": {},
        "stopping_rule_fired": 0,
        "max_rounds_cap": 0,
        "total_sessions": 0,
        "confounds": {},
    }

    for session_id, grp in df.groupby("session_id"):
        baseline = grp[grp["probe_condition"] == "baseline"][COVERAGE_PRIMARY].dropna().values
        if len(baseline) == 0:
            continue
        results["total_sessions"] += 1

        probe_improvements = {}
        for probe in ["speed", "angle", "distance"]:
            probe_strokes = grp[grp["probe_condition"] == probe][COVERAGE_PRIMARY].dropna().values
            if len(probe_strokes) == 0:
                continue
            d = cohens_d(baseline, probe_strokes)
            probe_improvements[probe] = float(np.mean(probe_strokes) - np.mean(baseline))
            # Accumulate
            results["per_probe_effect_sizes"].setdefault(probe, []).append(d)

        if probe_improvements:
            winner = max(probe_improvements, key=probe_improvements.get)
            results["winner_counts"][winner] = results["winner_counts"].get(winner, 0) + 1

        # Did stopping rule fire?
        if "stopping_rule_outcome" in grp.columns:
            outcome = grp["stopping_rule_outcome"].iloc[0]
            if outcome == "threshold_met":
                results["stopping_rule_fired"] += 1
            elif outcome == "max_rounds":
                results["max_rounds_cap"] += 1

        # Confounds: change in non-targeted variables during each probe
        if "probe_condition" in grp.columns:
            for probe in ["speed", "angle", "distance"]:
                probe_rows = grp[grp["probe_condition"] == probe]
                base_rows = grp[grp["probe_condition"] == "baseline"]
                for feat in ["speed_mean", "pitch_mean", "distance_mean"]:
                    if feat not in grp.columns:
                        continue
                    if len(base_rows[feat].dropna()) < 1:
                        continue
                    delta = (probe_rows[feat].mean() - base_rows[feat].mean())
                    key = f"{probe}/{feat}"
                    results["confounds"].setdefault(key, []).append(float(delta))

    # Summarise effect sizes
    for probe, ds in results["per_probe_effect_sizes"].items():
        ds_arr = [d for d in ds if not np.isnan(d)]
        results["per_probe_effect_sizes"][probe] = {
            "mean_d": float(np.mean(ds_arr)) if ds_arr else float("nan"),
            "std_d": float(np.std(ds_arr, ddof=1)) if len(ds_arr) > 1 else float("nan"),
            "n_sessions": len(ds_arr),
            "raw": ds_arr,
        }

    return results


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------

def plot_results(results: dict, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)

    probes = [p for p in ["speed", "angle", "distance"]
              if p in results["per_probe_effect_sizes"]]
    if not probes:
        print("[WARN] No probe data to plot.")
        return

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle("Constraint probe analysis", fontsize=13)

    # Effect size bar chart
    ax = axes[0]
    means = [results["per_probe_effect_sizes"][p]["mean_d"] for p in probes]
    stds = [results["per_probe_effect_sizes"][p]["std_d"] for p in probes]
    stds = [s if not np.isnan(s) else 0 for s in stds]
    colours = ["#3498db", "#e67e22", "#2ecc71"][:len(probes)]
    bars = ax.bar(probes, means, yerr=stds, capsize=5, color=colours, alpha=0.8)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.axhline(0.5, color="green", linestyle=":", alpha=0.5, label="d=0.5 (medium)")
    ax.set_ylabel("Cohen's d vs baseline")
    ax.set_title("Per-probe effect size (coverage fraction)")
    ax.legend()

    # Winner pie chart
    ax2 = axes[1]
    winner_counts = results.get("winner_counts", {})
    if winner_counts:
        labels = list(winner_counts.keys())
        sizes = [winner_counts[k] for k in labels]
        ax2.pie(sizes, labels=labels, autopct="%1.0f%%",
                colors=["#3498db", "#e67e22", "#2ecc71"][:len(labels)])
        stopped = results.get("stopping_rule_fired", 0)
        capped = results.get("max_rounds_cap", 0)
        total = results.get("total_sessions", 0)
        ax2.set_title(
            f"Winning probe distribution\n"
            f"(stopping rule: {stopped}/{total} sessions, "
            f"capped: {capped}/{total})"
        )
    else:
        ax2.text(0.5, 0.5, "No winner data", ha="center", va="center")
        ax2.axis("off")

    plt.tight_layout()
    fig.savefig(os.path.join(out_dir, "probe_analysis.png"), dpi=150)
    plt.close(fig)
    print(f"Plot saved to {out_dir}/probe_analysis.png")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True,
                        help="Directory containing exported session CSVs")
    parser.add_argument("--out", default="results",
                        help="Output directory (default: results)")
    args = parser.parse_args()

    df = load_probe_data(args.data)
    results = analyse_sessions(df)

    if not results:
        print("No probe sessions found.")
        sys.exit(0)

    print(f"\nTotal probe sessions: {results['total_sessions']}")
    print(f"Stopping rule fired:  {results['stopping_rule_fired']}")
    print(f"Max-rounds cap hit:   {results['max_rounds_cap']}")
    print("\nPer-probe effect sizes (Cohen's d vs baseline):")
    for probe, info in results["per_probe_effect_sizes"].items():
        print(f"  {probe:12s}  d={info['mean_d']:+.3f} ± {info['std_d']:.3f}  "
              f"(n={info['n_sessions']} sessions)")

    os.makedirs(args.out, exist_ok=True)
    json_path = os.path.join(args.out, "probe_analysis.json")
    # Remove raw arrays before saving
    save_results = json.loads(json.dumps(results))
    for p in save_results.get("per_probe_effect_sizes", {}).values():
        p.pop("raw", None)
    with open(json_path, "w") as f:
        json.dump(save_results, f, indent=2)
    print(f"\nResults saved to {json_path}")

    plot_results(results, args.out)


if __name__ == "__main__":
    main()
