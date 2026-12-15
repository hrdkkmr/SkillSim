#!/usr/bin/env python3
"""
motion_vs_coverage.py — SkillSim offline analysis
===================================================

Tests how well stroke motion features predict coverage metrics using
cross-validated regression on exported session data.

Outputs:
  - Cross-validated R² per coverage metric (printed + saved to results/)
  - Feature-importance bar chart (mean |coefficient| over folds)
  - Scatter plots: predicted vs actual for each metric
  - results/motion_vs_coverage.json — machine-readable summary

Usage:
    python motion_vs_coverage.py --data exports/
    python motion_vs_coverage.py --data exports/ --out results/ --folds 10
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import r2_score, mean_absolute_error

# ---------------------------------------------------------------------------
# Column names (must match the app's CSV export format)
# ---------------------------------------------------------------------------

FEATURE_COLS = [
    "speed_mean", "speed_std",
    "speed_third1", "speed_third2", "speed_third3",
    "distance_mean", "distance_std",
    "pitch_mean", "pitch_drift", "pitch_std",
    "yaw_mean", "yaw_drift", "yaw_std",
    "straightness",
    "jerk",
    "steadiness",
    "start_smoothness", "stop_smoothness",
    "overlap_prev",
    "tracking_quality",
]

COVERAGE_COLS = [
    "coverage_fraction",
    "gap_count",
    "gap_fraction",
    "uniformity_cv",
    "edge_sharpness",
]

METADATA_COLS = ["stroke_id", "session_id", "timestamp", "quality_score", "excluded"]


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

def load_exports(data_dir: str) -> pd.DataFrame:
    """
    Load all strokes_*.csv files from the data directory (recursive).
    Returns a combined DataFrame with features and coverage metrics.
    """
    data_path = Path(data_dir)
    csv_files = list(data_path.rglob("strokes_*.csv"))
    if not csv_files:
        # Also try a flat strokes.csv
        csv_files = list(data_path.rglob("strokes.csv"))
    if not csv_files:
        raise FileNotFoundError(
            f"No strokes CSV files found in {data_dir}. "
            "Export a session from the app first."
        )

    dfs = []
    for f in csv_files:
        try:
            df = pd.read_csv(f)
            df["_source_file"] = str(f)
            dfs.append(df)
            print(f"  Loaded {len(df)} rows from {f.name}")
        except Exception as e:
            print(f"  [WARN] Could not load {f}: {e}")

    combined = pd.concat(dfs, ignore_index=True)
    print(f"Total: {len(combined)} rows from {len(dfs)} file(s)")
    return combined


def preprocess(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Filter excluded strokes, check for required columns, return (X, Y).
    """
    if "excluded" in df.columns:
        n_before = len(df)
        df = df[df["excluded"] == 0].copy()
        print(f"Excluded {n_before - len(df)} low-quality strokes.")

    # Check columns
    missing_feat = [c for c in FEATURE_COLS if c not in df.columns]
    missing_cov = [c for c in COVERAGE_COLS if c not in df.columns]
    if missing_feat:
        print(f"[WARN] Missing feature columns: {missing_feat}")
    if missing_cov:
        print(f"[WARN] Missing coverage columns: {missing_cov}")

    feat_cols = [c for c in FEATURE_COLS if c in df.columns]
    cov_cols = [c for c in COVERAGE_COLS if c in df.columns]

    X = df[feat_cols].dropna()
    Y = df[cov_cols].loc[X.index].dropna()
    X = X.loc[Y.index]

    print(f"Analysis set: {len(X)} strokes, {len(feat_cols)} features, "
          f"{len(cov_cols)} coverage metrics.")
    return X, Y


# ---------------------------------------------------------------------------
# Cross-validated analysis
# ---------------------------------------------------------------------------

def run_cv_analysis(
    X: pd.DataFrame,
    Y: pd.DataFrame,
    n_folds: int = 5,
) -> Dict:
    """
    For each coverage metric: fit a Ridge pipeline with CV, compute R²,
    MAE, and feature importances.

    Returns a results dict suitable for JSON serialisation.
    """
    results = {}
    kf = KFold(n_splits=n_folds, shuffle=True, random_state=42)
    alphas = np.logspace(-3, 3, 50)

    for metric in Y.columns:
        y = Y[metric].values
        pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("ridge", RidgeCV(alphas=alphas, cv=5)),
        ])

        y_pred = cross_val_predict(pipe, X.values, y, cv=kf)
        r2 = r2_score(y, y_pred)
        mae = mean_absolute_error(y, y_pred)

        # Feature importances: fit on full data to get coefficients
        pipe.fit(X.values, y)
        coef = pipe.named_steps["ridge"].coef_
        scaler = pipe.named_steps["scaler"]
        # Un-scale for interpretability (effect per 1-std change in feature)
        importance = np.abs(coef) * scaler.scale_

        results[metric] = {
            "r2": float(r2),
            "mae": float(mae),
            "n_strokes": int(len(y)),
            "n_folds": n_folds,
            "feature_importances": {
                col: float(imp)
                for col, imp in zip(X.columns, importance)
            },
            "y_true": y.tolist(),
            "y_pred": y_pred.tolist(),
        }
        print(f"  {metric:25s}  R²={r2:+.3f}  MAE={mae:.4f}")

    return results


# ---------------------------------------------------------------------------
# Plotting
# ---------------------------------------------------------------------------

def plot_results(results: Dict, X: pd.DataFrame, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    sns.set_theme(style="whitegrid", font_scale=1.1)

    metrics = list(results.keys())
    n = len(metrics)

    # --- R² bar chart ---
    fig, ax = plt.subplots(figsize=(max(6, n * 1.5), 4))
    r2_vals = [results[m]["r2"] for m in metrics]
    colours = ["#2ecc71" if v >= 0.6 else "#e74c3c" if v < 0.3 else "#f39c12"
               for v in r2_vals]
    bars = ax.bar(metrics, r2_vals, color=colours)
    ax.axhline(0.6, linestyle="--", color="#2ecc71", linewidth=1, label="target R²=0.6")
    ax.set_ylim(-0.1, 1.05)
    ax.set_ylabel("Cross-validated R²")
    ax.set_title("Motion → Coverage: cross-validated R² per metric")
    ax.legend()
    for bar, v in zip(bars, r2_vals):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02,
                f"{v:.2f}", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    fig.savefig(os.path.join(out_dir, "r2_summary.png"), dpi=150)
    plt.close(fig)

    # --- Feature importance heatmap ---
    imp_df = pd.DataFrame({
        m: results[m]["feature_importances"] for m in metrics
    })
    # Normalise each column for heatmap readability
    imp_norm = imp_df.div(imp_df.max(axis=0), axis=1).fillna(0)
    fig, ax = plt.subplots(figsize=(max(8, n * 2), max(6, len(X.columns) * 0.5)))
    sns.heatmap(imp_norm, annot=False, cmap="YlOrRd", ax=ax,
                linewidths=0.3, cbar_kws={"label": "Relative |coeff| × std"})
    ax.set_title("Feature importance (normalised per metric)")
    ax.set_xlabel("Coverage metric")
    ax.set_ylabel("Stroke feature")
    plt.tight_layout()
    fig.savefig(os.path.join(out_dir, "feature_importance.png"), dpi=150)
    plt.close(fig)

    # --- Predicted vs actual scatter (one subplot per metric) ---
    ncols = min(3, n)
    nrows = math.ceil(n / ncols)
    fig = plt.figure(figsize=(5 * ncols, 4 * nrows))
    gs = gridspec.GridSpec(nrows, ncols, figure=fig, hspace=0.4, wspace=0.4)

    for idx, m in enumerate(metrics):
        ax = fig.add_subplot(gs[idx // ncols, idx % ncols])
        y_true = np.array(results[m]["y_true"])
        y_pred = np.array(results[m]["y_pred"])
        ax.scatter(y_true, y_pred, alpha=0.5, s=20, edgecolors="none")
        lo = min(y_true.min(), y_pred.min())
        hi = max(y_true.max(), y_pred.max())
        ax.plot([lo, hi], [lo, hi], "k--", linewidth=1)
        ax.set_xlabel("Actual")
        ax.set_ylabel("Predicted")
        ax.set_title(f"{m}\nR²={results[m]['r2']:.3f}")

    fig.suptitle("Predicted vs actual coverage metrics", fontsize=13)
    fig.savefig(os.path.join(out_dir, "predicted_vs_actual.png"), dpi=150)
    plt.close(fig)

    print(f"Plots saved to {out_dir}/")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    import math  # needed inside plot_results

    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True,
                        help="Directory containing exported session CSVs")
    parser.add_argument("--out", default="results",
                        help="Output directory for plots and JSON (default: results)")
    parser.add_argument("--folds", type=int, default=5,
                        help="Number of CV folds (default: 5)")
    args = parser.parse_args()

    print(f"Loading data from {args.data}...")
    df = load_exports(args.data)
    X, Y = preprocess(df)

    if len(X) < args.folds * 2:
        print(f"[ERROR] Need at least {args.folds * 2} strokes for {args.folds}-fold CV. "
              f"Got {len(X)}.")
        sys.exit(1)

    print(f"\nRunning {args.folds}-fold cross-validated Ridge regression...")
    results = run_cv_analysis(X, Y, n_folds=args.folds)

    os.makedirs(args.out, exist_ok=True)
    json_path = os.path.join(args.out, "motion_vs_coverage.json")
    # Strip y_true/y_pred from JSON (too large)
    json_results = {
        m: {k: v for k, v in d.items() if k not in ("y_true", "y_pred")}
        for m, d in results.items()
    }
    with open(json_path, "w") as f:
        json.dump(json_results, f, indent=2)
    print(f"\nResults saved to {json_path}")

    print("\nGenerating plots...")
    # Import math here too so the function can use it
    import math as _math
    globals()["math"] = _math
    plot_results(results, X, args.out)

    # Summary
    print("\n--- Summary ---")
    for m, d in results.items():
        status = "GOOD" if d["r2"] >= 0.6 else ("POOR" if d["r2"] < 0.3 else "FAIR")
        top_feat = max(d["feature_importances"], key=d["feature_importances"].get)
        print(f"  {m:25s}  R²={d['r2']:+.3f}  [{status}]  top feature: {top_feat}")


if __name__ == "__main__":
    main()
