"""
PRIZM Outlier Forensics — Don't just flag outliers, investigate them.
"""

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import IsolationForest
from typing import Optional


class OutlierForensics:
    """Deep outlier investigation beyond simple flagging."""

    def investigate(self, df: pd.DataFrame, numeric_cols: list = None, max_outliers: int = 50) -> dict:
        """Full outlier forensic analysis."""
        if numeric_cols is None:
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        if len(numeric_cols) < 2:
            return {"error": "need_2+_numeric_columns"}

        sub = df[numeric_cols].dropna()
        if len(sub) < 20:
            return {"error": "insufficient_data"}

        # Multivariate outlier detection
        iso = IsolationForest(contamination=0.05, random_state=42, n_estimators=100)
        scores = iso.fit_predict(sub)
        anomaly_scores = iso.decision_function(sub)

        outlier_mask = scores == -1
        outlier_indices = sub.index[outlier_mask].tolist()[:max_outliers]

        # For each outlier, determine WHY it's an outlier
        outlier_reports = []
        for idx in outlier_indices:
            row = sub.loc[idx]
            report = self._investigate_single_outlier(row, sub, numeric_cols)
            report["index"] = int(idx)
            report["anomaly_score"] = round(float(anomaly_scores[sub.index.get_loc(idx)]), 4)
            outlier_reports.append(report)

        # Sort by anomaly score (most anomalous first)
        outlier_reports.sort(key=lambda x: x["anomaly_score"])

        # Cluster outliers to find patterns
        outlier_clusters = self._cluster_outliers(sub, outlier_mask, numeric_cols)

        return {
            "total_outliers": int(outlier_mask.sum()),
            "total_rows": len(sub),
            "outlier_percentage": round(float(outlier_mask.sum() / len(sub) * 100), 2),
            "outlier_reports": outlier_reports,
            "outlier_clusters": outlier_clusters,
        }

    def _investigate_single_outlier(self, row: pd.Series, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Determine which features make this point an outlier."""
        extreme_features = []

        for col in numeric_cols:
            val = row[col]
            col_data = df[col]
            z_score = (val - col_data.mean()) / (col_data.std() + 1e-10)
            percentile = stats.percentileofscore(col_data, val)

            if abs(z_score) > 2:
                extreme_features.append({
                    "column": col,
                    "value": round(float(val), 4),
                    "z_score": round(float(z_score), 4),
                    "percentile": round(float(percentile), 2),
                    "column_mean": round(float(col_data.mean()), 4),
                    "column_std": round(float(col_data.std()), 4),
                    "direction": "high" if z_score > 0 else "low",
                })

        extreme_features.sort(key=lambda x: abs(x["z_score"]), reverse=True)

        n_extreme = len(extreme_features)
        if n_extreme == 0:
            outlier_type = "multivariate_only"
        elif n_extreme == 1:
            outlier_type = "univariate"
        elif n_extreme <= 3:
            outlier_type = "few_dimensions"
        else:
            outlier_type = "global_outlier"

        return {
            "outlier_type": outlier_type,
            "n_extreme_features": n_extreme,
            "extreme_features": extreme_features[:5],
            "original_values": {col: round(float(row[col]), 4) for col in numeric_cols},
        }

    def _cluster_outliers(self, df: pd.DataFrame, outlier_mask: np.ndarray, numeric_cols: list) -> list:
        """Group outliers to find systematic patterns."""
        outlier_df = df[outlier_mask]
        if len(outlier_df) < 3:
            return []

        # Check which columns are most commonly extreme among outliers
        col_extreme_counts = {}
        for col in numeric_cols:
            mean = df[col].mean()
            std = df[col].std()
            if std < 1e-10:
                continue
            z_scores = np.abs((outlier_df[col] - mean) / std)
            n_extreme = int((z_scores > 2).sum())
            if n_extreme > 0:
                col_extreme_counts[col] = {
                    "n_extreme": n_extreme,
                    "pct_of_outliers": round(float(n_extreme / len(outlier_df) * 100), 1),
                    "avg_z_score": round(float(z_scores[z_scores > 2].mean()), 2) if n_extreme > 0 else 0,
                }

        # Sort by frequency
        sorted_cols = sorted(col_extreme_counts.items(), key=lambda x: x[1]["n_extreme"], reverse=True)

        patterns = []
        if sorted_cols:
            top_col = sorted_cols[0][0]
            top_info = sorted_cols[0][1]

            outlier_vals = outlier_df[top_col]
            normal_vals = df[~outlier_mask][top_col]

            direction = "high" if outlier_vals.mean() > normal_vals.mean() else "low"

            patterns.append({
                "pattern": f"Most outliers have extreme {top_col} values ({direction})",
                "primary_column": top_col,
                "direction": direction,
                "details": top_info,
            })

        return patterns


class TemporalOutlierAnalysis:
    """Specialized outlier analysis for time series data."""

    def analyze(self, df: pd.DataFrame, time_col: str, value_col: str) -> dict:
        """Analyze outliers in temporal context."""
        try:
            df_sorted = df.sort_values(time_col).copy()
        except Exception:
            return {"error": "cannot_sort_by_time"}

        series = df_sorted[value_col].values
        times = df_sorted[time_col].values

        if len(series) < 20:
            return {"error": "insufficient_data"}

        # Rolling statistics for context
        window = max(5, len(series) // 20)
        rolling_mean = pd.Series(series).rolling(window=window, center=True).mean().values
        rolling_std = pd.Series(series).rolling(window=window, center=True).std().values

        # Contextual outliers: points that are outliers relative to their local context
        contextual_outliers = []
        for i in range(len(series)):
            if np.isnan(series[i]) or np.isnan(rolling_mean[i]) or np.isnan(rolling_std[i]):
                continue
            if rolling_std[i] < 1e-10:
                continue

            local_z = (series[i] - rolling_mean[i]) / rolling_std[i]
            if abs(local_z) > 3:
                # Is it a one-time spike or start of a new trend?
                # Check if next few points are also elevated
                lookahead = series[i+1:i+1+window]
                lookahead = lookahead[~np.isnan(lookahead)]

                if len(lookahead) >= 3:
                    next_mean = np.mean(lookahead)
                    if abs(next_mean - rolling_mean[i]) / (rolling_std[i] + 1e-10) > 2:
                        event_type = "regime_change"
                    else:
                        event_type = "spike"
                else:
                    event_type = "spike"

                contextual_outliers.append({
                    "index": int(i),
                    "value": round(float(series[i]), 4),
                    "local_mean": round(float(rolling_mean[i]), 4),
                    "local_z_score": round(float(local_z), 4),
                    "event_type": event_type,
                })

        return {
            "n_contextual_outliers": len(contextual_outliers),
            "contextual_outliers": contextual_outliers[:30],
            "window_size": window,
            "regime_changes": sum(1 for o in contextual_outliers if o["event_type"] == "regime_change"),
            "spikes": sum(1 for o in contextual_outliers if o["event_type"] == "spike"),
        }
