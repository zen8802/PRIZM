"""
PRIZM Advanced Statistics — Causal discovery, power analysis,
bootstrap confidence intervals, and distribution shift detection.
"""

import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import ks_2samp
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.feature_selection import mutual_info_regression
from typing import Optional, Callable
import warnings

warnings.filterwarnings("ignore")


class AdvancedStatistics:
    """Extended statistical analysis beyond basic profiling."""

    def causal_discovery(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """
        Causal discovery using PC algorithm approximation.
        Uses conditional independence testing via partial correlations.
        """
        if len(numeric_cols) < 3:
            return {"edges": [], "error": "need_3+_numeric_columns"}

        cols = numeric_cols[:12]
        sub = df[cols].dropna()
        if len(sub) < 30:
            return {"edges": [], "error": "insufficient_data"}

        n = len(sub)
        corr = sub.corr().values
        col_names = list(sub.columns)
        p = len(col_names)

        # Start with complete graph
        adj = np.ones((p, p), dtype=bool)
        np.fill_diagonal(adj, False)
        sep_sets = {}

        # Level 0: Remove edges with insignificant marginal correlation
        for i in range(p):
            for j in range(i + 1, p):
                r = corr[i, j]
                # Fisher z-transform for significance
                z = np.arctanh(r) * np.sqrt(n - 3)
                p_val = 2 * (1 - stats.norm.cdf(abs(z)))
                if p_val > 0.05:
                    adj[i, j] = adj[j, i] = False
                    sep_sets[(i, j)] = set()

        # Level 1: Condition on single variables
        for i in range(p):
            for j in range(i + 1, p):
                if not adj[i, j]:
                    continue
                neighbors = [k for k in range(p) if k != i and k != j and (adj[i, k] or adj[j, k])]
                for k in neighbors:
                    # Partial correlation of i,j given k
                    r_ij = corr[i, j]
                    r_ik = corr[i, k]
                    r_jk = corr[j, k]
                    denom = np.sqrt((1 - r_ik**2) * (1 - r_jk**2))
                    if denom < 1e-10:
                        continue
                    partial_r = (r_ij - r_ik * r_jk) / denom
                    z = np.arctanh(partial_r) * np.sqrt(n - 4)
                    p_val = 2 * (1 - stats.norm.cdf(abs(z)))
                    if p_val > 0.05:
                        adj[i, j] = adj[j, i] = False
                        sep_sets[(min(i, j), max(i, j))] = {k}
                        break

        # Orient edges using v-structures
        oriented = {}  # (i,j) -> "i->j" or "i<->j"
        for i in range(p):
            for j in range(i + 1, p):
                if not adj[i, j]:
                    continue
                # Check for v-structures: i -> k <- j where i and j not adjacent
                for k in range(p):
                    if k == i or k == j:
                        continue
                    if adj[i, k] and adj[j, k] and not adj[i, j]:
                        sep = sep_sets.get((min(i, j), max(i, j)), set())
                        if k not in sep:
                            oriented[(i, k)] = f"{col_names[i]}->{col_names[k]}"
                            oriented[(j, k)] = f"{col_names[j]}->{col_names[k]}"

        # Build edge list
        edges = []
        for i in range(p):
            for j in range(i + 1, p):
                if adj[i, j]:
                    direction = "undirected"
                    if (i, j) in oriented:
                        direction = oriented[(i, j)]
                    elif (j, i) in oriented:
                        direction = oriented[(j, i)]

                    edges.append({
                        "from": col_names[i],
                        "to": col_names[j],
                        "correlation": round(float(corr[i, j]), 4),
                        "direction": direction,
                        "edge_type": "directed" if direction != "undirected" else "undirected",
                    })

        return {
            "edges": edges,
            "n_edges": len(edges),
            "n_directed": sum(1 for e in edges if e["edge_type"] == "directed"),
            "method": "PC_algorithm_approximation",
        }

    def simpsons_paradox_detector(self, df: pd.DataFrame) -> list:
        """Thorough Simpson's paradox detection."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()[:8]
        categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()[:5]

        findings = []
        for i, col_a in enumerate(numeric_cols):
            for col_b in numeric_cols[i+1:]:
                clean = df[[col_a, col_b]].dropna()
                if len(clean) < 20:
                    continue
                try:
                    agg_corr, agg_p = stats.pearsonr(clean[col_a], clean[col_b])
                except Exception:
                    continue

                if abs(agg_corr) < 0.05:
                    continue

                for cat_col in categorical_cols:
                    if df[cat_col].nunique() < 2 or df[cat_col].nunique() > 10:
                        continue

                    reversals = 0
                    total_groups = 0
                    group_details = {}

                    for name, group in df.groupby(cat_col):
                        sub = group[[col_a, col_b]].dropna()
                        if len(sub) < 10:
                            continue
                        total_groups += 1
                        try:
                            sub_corr, sub_p = stats.pearsonr(sub[col_a], sub[col_b])
                        except Exception:
                            continue

                        group_details[str(name)] = {
                            "correlation": round(float(sub_corr), 4),
                            "p_value": round(float(sub_p), 4),
                            "n": len(sub),
                        }

                        if (agg_corr > 0 and sub_corr < -0.1) or (agg_corr < 0 and sub_corr > 0.1):
                            reversals += 1

                    if total_groups >= 2 and reversals >= max(2, total_groups // 2):
                        findings.append({
                            "variables": [col_a, col_b],
                            "confounding_variable": cat_col,
                            "aggregate_correlation": round(float(agg_corr), 4),
                            "aggregate_p_value": round(float(agg_p), 4),
                            "reversal_count": reversals,
                            "total_groups": total_groups,
                            "group_details": group_details,
                            "severity": "high" if reversals == total_groups else "medium",
                        })

        return findings

    def distribution_shift_detector(self, df: pd.DataFrame, time_col: str, window_size: int = None) -> dict:
        """Detect regime changes using rolling KS tests."""
        if time_col not in df.columns:
            return {"error": "time_column_not_found"}

        try:
            df_sorted = df.sort_values(time_col).reset_index(drop=True)
        except Exception:
            return {"error": "cannot_sort"}

        numeric_cols = df_sorted.select_dtypes(include=[np.number]).columns.tolist()[:10]
        n = len(df_sorted)

        if window_size is None:
            window_size = max(20, n // 5)

        change_points = {}
        for col in numeric_cols:
            series = df_sorted[col].values
            col_changes = []

            step = max(1, window_size // 4)
            for i in range(window_size, n - window_size, step):
                window_before = series[i - window_size:i]
                window_after = series[i:i + window_size]

                # Remove NaNs
                wb = window_before[~np.isnan(window_before)]
                wa = window_after[~np.isnan(window_after)]

                if len(wb) < 5 or len(wa) < 5:
                    continue

                ks_stat, p_val = ks_2samp(wb, wa)
                if p_val < 0.01:  # Stricter threshold for rolling test
                    col_changes.append({
                        "index": int(i),
                        "ks_statistic": round(float(ks_stat), 4),
                        "p_value": float(p_val),
                        "mean_before": round(float(np.nanmean(wb)), 4),
                        "mean_after": round(float(np.nanmean(wa)), 4),
                    })

            # Merge nearby change points
            if col_changes:
                merged = [col_changes[0]]
                for cp in col_changes[1:]:
                    if cp["index"] - merged[-1]["index"] < window_size:
                        if cp["ks_statistic"] > merged[-1]["ks_statistic"]:
                            merged[-1] = cp
                    else:
                        merged.append(cp)
                change_points[col] = merged

        return {
            "change_points": change_points,
            "n_columns_with_shifts": len(change_points),
            "window_size": window_size,
        }

    def power_analysis(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Assess statistical power — is the dataset large enough?"""
        n = len(df)
        results = {}

        for col in numeric_cols[:10]:
            series = df[col].dropna()
            if len(series) < 10:
                continue

            std = series.std()
            mean = series.mean()

            if std == 0:
                continue

            # Minimum detectable effect size (Cohen's d) at 80% power
            # Using approximation: d = 2.8 / sqrt(n) for two-sample t-test
            min_effect_d = 2.8 / np.sqrt(len(series))
            min_effect_raw = min_effect_d * std

            # For correlation: minimum detectable r at 80% power
            # r_min ≈ sqrt(7.85 / n)
            min_r = np.sqrt(7.85 / len(series)) if len(series) > 8 else 1.0

            results[col] = {
                "n": len(series),
                "min_detectable_effect_d": round(float(min_effect_d), 4),
                "min_detectable_effect_raw": round(float(min_effect_raw), 4),
                "min_detectable_correlation": round(float(min(min_r, 1.0)), 4),
                "power_assessment": "high" if min_effect_d < 0.2 else "medium" if min_effect_d < 0.5 else "low",
            }

        return {
            "sample_size": n,
            "columns": results,
            "overall_power": "high" if n > 1000 else "medium" if n > 100 else "low",
        }

    def bootstrap_confidence_intervals(self, data: np.ndarray, stat_func: Callable = np.mean,
                                        n_bootstrap: int = 1000, confidence: float = 0.95) -> dict:
        """Non-parametric bootstrap confidence intervals."""
        data = data[~np.isnan(data)]
        if len(data) < 5:
            return {"error": "insufficient_data"}

        observed = float(stat_func(data))
        boot_stats = []

        rng = np.random.RandomState(42)
        for _ in range(n_bootstrap):
            sample = rng.choice(data, size=len(data), replace=True)
            boot_stats.append(float(stat_func(sample)))

        boot_stats = np.array(boot_stats)
        alpha = 1 - confidence
        ci_lower = float(np.percentile(boot_stats, alpha / 2 * 100))
        ci_upper = float(np.percentile(boot_stats, (1 - alpha / 2) * 100))

        return {
            "observed": round(observed, 6),
            "ci_lower": round(ci_lower, 6),
            "ci_upper": round(ci_upper, 6),
            "confidence": confidence,
            "n_bootstrap": n_bootstrap,
            "std_error": round(float(boot_stats.std()), 6),
            "bias": round(float(boot_stats.mean() - observed), 6),
        }
