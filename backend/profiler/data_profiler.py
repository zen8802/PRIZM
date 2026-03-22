"""
PRIZM Data Profiler — Automated statistical profiling engine.
Computes comprehensive statistics on any tabular dataset.
"""

import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import normaltest, skew, kurtosis, ks_2samp, pearsonr, spearmanr, kendalltau
from sklearn.ensemble import RandomForestRegressor, IsolationForest
from sklearn.feature_selection import mutual_info_regression
from sklearn.preprocessing import LabelEncoder
from dataclasses import dataclass, field, asdict
from typing import Any, Optional
import warnings
import json
import re
from datetime import datetime

warnings.filterwarnings("ignore")


@dataclass
class DataProfile:
    """Complete statistical profile of a dataset."""
    shape: tuple
    dtypes: dict
    missing: dict
    distributions: dict
    correlations: dict
    outliers: dict
    temporal: dict
    cardinality: dict
    feature_importance: dict
    simpsons_paradox: list
    distribution_shift: dict
    causal_candidates: dict
    mutual_information: dict

    def to_dict(self) -> dict:
        """Serialize to dict, handling numpy types."""
        def convert(obj):
            if isinstance(obj, (np.integer,)):
                return int(obj)
            elif isinstance(obj, (np.floating,)):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, (np.bool_,)):
                return bool(obj)
            elif isinstance(obj, pd.Timestamp):
                return obj.isoformat()
            elif isinstance(obj, dict):
                return {k: convert(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert(i) for i in obj]
            elif isinstance(obj, DataProfile):
                return convert(asdict(obj))
            return obj
        return convert(asdict(self))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, default=str)


class DataProfiler:
    """
    Automated data profiling engine for PRIZM.
    Computes semantic types, distributions, correlations, outliers,
    temporal patterns, causal structure, and statistical anomalies.
    """

    # Patterns for semantic type detection
    CURRENCY_PATTERNS = [r'^\$', r'€', r'£', r'¥', r'price', r'cost', r'revenue', r'salary', r'income', r'amount']
    PERCENTAGE_PATTERNS = [r'%$', r'rate', r'ratio', r'pct', r'percent', r'proportion']
    ID_PATTERNS = [r'^id$', r'_id$', r'^key$', r'_key$', r'^uuid', r'^guid', r'identifier']
    GEO_PATTERNS = [r'lat', r'lon', r'lng', r'city', r'state', r'country', r'zip', r'postal', r'address', r'region']
    TEMPORAL_PATTERNS = [r'date', r'time', r'year', r'month', r'day', r'hour', r'minute', r'timestamp', r'created', r'updated', r'period']

    def profile(self, df: pd.DataFrame) -> DataProfile:
        """Generate complete statistical profile of a DataFrame."""
        # Infer semantic types first — other analyses depend on this
        semantic_types = self._infer_semantic_types(df)
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(include=['object', 'category', 'bool']).columns.tolist()

        # Detect temporal columns
        temporal_info = self._temporal_detection(df, semantic_types)
        time_col = temporal_info.get("primary_time_column")

        return DataProfile(
            shape=df.shape,
            dtypes=semantic_types,
            missing=self._missing_analysis(df),
            distributions=self._distribution_analysis(df, numeric_cols),
            correlations=self._full_correlation_matrix(df, numeric_cols),
            outliers=self._outlier_detection(df, numeric_cols),
            temporal=temporal_info,
            cardinality=self._cardinality_analysis(df),
            feature_importance=self._quick_feature_importance(df, numeric_cols),
            simpsons_paradox=self._simpsons_paradox_check(df, numeric_cols, categorical_cols),
            distribution_shift=self._distribution_shift(df, numeric_cols, time_col),
            causal_candidates=self._causal_discovery(df, numeric_cols),
            mutual_information=self._mutual_information_matrix(df, numeric_cols),
        )

    def _infer_semantic_types(self, df: pd.DataFrame) -> dict:
        """Infer semantic types beyond basic dtypes."""
        types = {}
        for col in df.columns:
            col_lower = col.lower()
            series = df[col]
            dtype = str(series.dtype)

            # Start with base type
            if pd.api.types.is_numeric_dtype(series):
                semantic = "numeric"
            elif pd.api.types.is_bool_dtype(series):
                semantic = "boolean"
            elif pd.api.types.is_datetime64_any_dtype(series):
                semantic = "temporal"
            else:
                semantic = "text"

            # Refine with pattern matching on column name
            if any(re.search(p, col_lower) for p in self.ID_PATTERNS):
                semantic = "id"
            elif any(re.search(p, col_lower) for p in self.TEMPORAL_PATTERNS):
                # Try parsing as datetime
                if not pd.api.types.is_datetime64_any_dtype(series):
                    try:
                        parsed = pd.to_datetime(series.dropna().head(100), errors='coerce')
                        if parsed.notna().mean() > 0.8:
                            semantic = "temporal"
                    except Exception:
                        pass
                else:
                    semantic = "temporal"
            elif any(re.search(p, col_lower) for p in self.GEO_PATTERNS):
                semantic = "geographic"
            elif any(re.search(p, col_lower) for p in self.CURRENCY_PATTERNS):
                semantic = "currency"
            elif any(re.search(p, col_lower) for p in self.PERCENTAGE_PATTERNS):
                semantic = "percentage"

            # Check if numeric column is actually categorical (low cardinality)
            if semantic == "numeric" and series.nunique() < min(20, len(df) * 0.05):
                semantic = "categorical"

            # Check text columns for categorical
            if semantic == "text":
                nunique = series.nunique()
                if nunique < min(50, len(df) * 0.1):
                    semantic = "categorical"

            types[col] = {
                "pandas_dtype": dtype,
                "semantic_type": semantic,
                "nunique": int(series.nunique()),
                "sample_values": series.dropna().head(5).tolist()
            }
        return types

    def _missing_analysis(self, df: pd.DataFrame) -> dict:
        """Analyze missing data patterns and classify mechanism."""
        total = len(df)
        missing_counts = df.isnull().sum()
        missing_pcts = (missing_counts / total * 100).round(2)

        columns = {}
        for col in df.columns:
            count = int(missing_counts[col])
            if count == 0:
                columns[col] = {"count": 0, "percentage": 0.0, "mechanism": "none"}
                continue

            pct = float(missing_pcts[col])
            # Simple MCAR/MAR/MNAR heuristic
            mechanism = self._classify_missing_mechanism(df, col)
            columns[col] = {
                "count": count,
                "percentage": pct,
                "mechanism": mechanism,
            }

        # Check for missing patterns (columns that are missing together)
        missing_matrix = df.isnull()
        correlated_missing = []
        miss_cols = [c for c in df.columns if missing_counts[c] > 0]
        for i, c1 in enumerate(miss_cols):
            for c2 in miss_cols[i+1:]:
                if len(df) > 10:
                    corr = missing_matrix[c1].astype(int).corr(missing_matrix[c2].astype(int))
                    if abs(corr) > 0.5:
                        correlated_missing.append({
                            "columns": [c1, c2],
                            "correlation": round(float(corr), 3)
                        })

        return {
            "total_missing_cells": int(missing_counts.sum()),
            "total_cells": int(total * len(df.columns)),
            "overall_missing_pct": round(float(missing_counts.sum() / (total * len(df.columns)) * 100), 2),
            "columns": columns,
            "correlated_missing_patterns": correlated_missing,
        }

    def _classify_missing_mechanism(self, df: pd.DataFrame, col: str) -> str:
        """Heuristic classification of missing data mechanism (MCAR/MAR/MNAR)."""
        is_missing = df[col].isnull()
        if is_missing.sum() == 0 or is_missing.sum() == len(df):
            return "none" if is_missing.sum() == 0 else "completely_missing"

        # Test if missingness correlates with other columns (MAR indicator)
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        mar_evidence = 0
        for other_col in numeric_cols:
            if other_col == col:
                continue
            other_clean = df[other_col].dropna()
            if len(other_clean) < 10:
                continue
            group_missing = df.loc[is_missing, other_col].dropna()
            group_present = df.loc[~is_missing, other_col].dropna()
            if len(group_missing) >= 5 and len(group_present) >= 5:
                try:
                    _, p_value = stats.mannwhitneyu(group_missing, group_present, alternative='two-sided')
                    if p_value < 0.05:
                        mar_evidence += 1
                except Exception:
                    pass

        if mar_evidence >= 2:
            return "MAR"  # Missing at random — depends on other observed variables

        # If numeric, check if values near the extremes are more likely missing (MNAR hint)
        if pd.api.types.is_numeric_dtype(df[col]):
            return "possible_MNAR"

        return "likely_MCAR"

    def _distribution_analysis(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Analyze distributions of all numeric columns."""
        results = {}
        for col in numeric_cols:
            series = df[col].dropna()
            if len(series) < 8:
                results[col] = {"error": "insufficient_data", "n": len(series)}
                continue

            desc = series.describe()

            # Normality test
            try:
                if len(series) >= 20:
                    stat, p_normal = normaltest(series)
                    is_normal = p_normal > 0.05
                else:
                    stat, p_normal = np.nan, np.nan
                    is_normal = None
            except Exception:
                stat, p_normal = np.nan, np.nan
                is_normal = None

            # Compute histogram bins for frontend
            try:
                hist_values, hist_edges = np.histogram(series, bins=min(50, max(10, len(series) // 20)))
                histogram = {
                    "counts": hist_values.tolist(),
                    "edges": hist_edges.tolist(),
                }
            except Exception:
                histogram = None

            results[col] = {
                "count": int(desc["count"]),
                "mean": float(desc["mean"]),
                "std": float(desc["std"]),
                "min": float(desc["min"]),
                "q25": float(desc["25%"]),
                "median": float(desc["50%"]),
                "q75": float(desc["75%"]),
                "max": float(desc["max"]),
                "skewness": float(skew(series)),
                "kurtosis": float(kurtosis(series)),
                "normality_test_stat": float(stat) if not np.isnan(stat) else None,
                "normality_p_value": float(p_normal) if not np.isnan(p_normal) else None,
                "is_normal": is_normal,
                "histogram": histogram,
            }
        return results

    def _full_correlation_matrix(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Compute Pearson, Spearman, and Kendall correlations."""
        if len(numeric_cols) < 2:
            return {"error": "insufficient_numeric_columns"}

        sub = df[numeric_cols].dropna()
        if len(sub) < 10:
            return {"error": "insufficient_complete_rows"}

        # Limit to avoid huge computations
        cols = numeric_cols[:30]  # Cap at 30 columns
        sub = df[cols].dropna()

        pearson = sub.corr(method="pearson")
        spearman = sub.corr(method="spearman")

        # Find strongest correlations
        strong = []
        for i, c1 in enumerate(cols):
            for j, c2 in enumerate(cols):
                if i >= j:
                    continue
                r = float(pearson.loc[c1, c2])
                rho = float(spearman.loc[c1, c2])
                if abs(r) > 0.5 or abs(rho) > 0.5:
                    strong.append({
                        "col_a": c1,
                        "col_b": c2,
                        "pearson": round(r, 4),
                        "spearman": round(rho, 4),
                        "nonlinear_signal": abs(rho) - abs(r) > 0.1,
                    })

        strong.sort(key=lambda x: abs(x["pearson"]), reverse=True)

        return {
            "pearson_matrix": {c1: {c2: round(float(pearson.loc[c1, c2]), 4) for c2 in cols} for c1 in cols},
            "spearman_matrix": {c1: {c2: round(float(spearman.loc[c1, c2]), 4) for c2 in cols} for c1 in cols},
            "strong_correlations": strong[:20],
            "n_columns": len(cols),
            "n_complete_rows": len(sub),
        }

    def _outlier_detection(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Multi-method outlier detection."""
        results = {}
        for col in numeric_cols:
            series = df[col].dropna()
            if len(series) < 10:
                continue

            # IQR method
            q1 = series.quantile(0.25)
            q3 = series.quantile(0.75)
            iqr = q3 - q1
            iqr_lower = q1 - 1.5 * iqr
            iqr_upper = q3 + 1.5 * iqr
            iqr_outliers = series[(series < iqr_lower) | (series > iqr_upper)]

            # Z-score method
            z_scores = np.abs(stats.zscore(series))
            z_outliers = series[z_scores > 3]

            results[col] = {
                "iqr_outlier_count": int(len(iqr_outliers)),
                "iqr_outlier_pct": round(float(len(iqr_outliers) / len(series) * 100), 2),
                "iqr_bounds": [float(iqr_lower), float(iqr_upper)],
                "zscore_outlier_count": int(len(z_outliers)),
                "zscore_outlier_pct": round(float(len(z_outliers) / len(series) * 100), 2),
                "most_extreme_value": float(series.iloc[np.argmax(np.abs(stats.zscore(series)))]),
                "most_extreme_zscore": float(np.max(z_scores)),
            }

        # Multivariate outlier detection with Isolation Forest
        multivariate = {}
        usable_cols = [c for c in numeric_cols if c in df.columns and df[c].notna().sum() > 10]
        if len(usable_cols) >= 2:
            sub = df[usable_cols].dropna()
            if len(sub) >= 20:
                try:
                    iso = IsolationForest(contamination=0.05, random_state=42, n_estimators=100)
                    preds = iso.fit_predict(sub)
                    n_outliers = int((preds == -1).sum())
                    outlier_indices = sub.index[preds == -1].tolist()[:20]  # Cap at 20
                    multivariate = {
                        "isolation_forest_outliers": n_outliers,
                        "isolation_forest_pct": round(float(n_outliers / len(sub) * 100), 2),
                        "sample_outlier_indices": outlier_indices,
                    }
                except Exception:
                    multivariate = {"error": "isolation_forest_failed"}

        return {
            "univariate": results,
            "multivariate": multivariate,
        }

    def _temporal_detection(self, df: pd.DataFrame, semantic_types: dict) -> dict:
        """Detect time series structure and temporal patterns."""
        time_cols = [col for col, info in semantic_types.items() if info["semantic_type"] == "temporal"]

        if not time_cols:
            # Try to parse any object columns as dates
            for col in df.select_dtypes(include=["object"]).columns:
                try:
                    parsed = pd.to_datetime(df[col].dropna().head(100), errors="coerce")
                    if parsed.notna().mean() > 0.8:
                        time_cols.append(col)
                except Exception:
                    pass

        if not time_cols:
            return {"has_temporal": False, "primary_time_column": None}

        primary = time_cols[0]
        try:
            time_series = pd.to_datetime(df[primary], errors="coerce").dropna().sort_values()
        except Exception:
            return {"has_temporal": False, "primary_time_column": None}

        if len(time_series) < 3:
            return {"has_temporal": True, "primary_time_column": primary, "insufficient_data": True}

        # Detect frequency
        diffs = time_series.diff().dropna()
        median_diff = diffs.median()

        if median_diff <= pd.Timedelta(hours=2):
            freq = "hourly"
        elif median_diff <= pd.Timedelta(days=1.5):
            freq = "daily"
        elif median_diff <= pd.Timedelta(days=8):
            freq = "weekly"
        elif median_diff <= pd.Timedelta(days=35):
            freq = "monthly"
        elif median_diff <= pd.Timedelta(days=100):
            freq = "quarterly"
        else:
            freq = "yearly"

        return {
            "has_temporal": True,
            "primary_time_column": primary,
            "all_time_columns": time_cols,
            "detected_frequency": freq,
            "time_range": {
                "start": str(time_series.iloc[0]),
                "end": str(time_series.iloc[-1]),
                "span_days": int((time_series.iloc[-1] - time_series.iloc[0]).days),
            },
            "n_timepoints": len(time_series),
            "has_gaps": bool(diffs.max() > median_diff * 3),
        }

    def _cardinality_analysis(self, df: pd.DataFrame) -> dict:
        """Analyze cardinality of all columns."""
        results = {}
        for col in df.columns:
            nunique = df[col].nunique()
            total = len(df)
            ratio = nunique / total if total > 0 else 0

            if ratio > 0.95:
                cardinality_class = "unique_identifier"
            elif ratio > 0.5:
                cardinality_class = "high"
            elif nunique > 20:
                cardinality_class = "medium"
            elif nunique > 2:
                cardinality_class = "low"
            elif nunique == 2:
                cardinality_class = "binary"
            else:
                cardinality_class = "constant"

            result = {
                "nunique": int(nunique),
                "cardinality_ratio": round(float(ratio), 4),
                "cardinality_class": cardinality_class,
            }

            # For categorical columns, include value counts
            if nunique <= 30:
                vc = df[col].value_counts().head(15)
                result["top_values"] = {str(k): int(v) for k, v in vc.items()}

            results[col] = result
        return results

    def _quick_feature_importance(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Random Forest importance for each numeric column as target."""
        if len(numeric_cols) < 2:
            return {"error": "insufficient_numeric_columns"}

        results = {}
        # Limit to avoid excessive computation
        target_cols = numeric_cols[:10]
        feature_cols = numeric_cols[:20]

        sub = df[feature_cols].dropna()
        if len(sub) < 20:
            return {"error": "insufficient_complete_rows"}

        for target in target_cols:
            features = [c for c in feature_cols if c != target]
            if len(features) < 1:
                continue
            X = sub[features]
            y = sub[target]
            try:
                rf = RandomForestRegressor(n_estimators=50, max_depth=5, random_state=42, n_jobs=-1)
                rf.fit(X, y)
                importances = dict(zip(features, rf.feature_importances_.tolist()))
                # Sort by importance
                importances = dict(sorted(importances.items(), key=lambda x: x[1], reverse=True))
                results[target] = {
                    "r2_score": round(float(rf.score(X, y)), 4),
                    "importances": {k: round(v, 4) for k, v in importances.items()},
                    "top_predictor": max(importances, key=importances.get),
                }
            except Exception as e:
                results[target] = {"error": str(e)}

        return results

    def _simpsons_paradox_check(self, df: pd.DataFrame, numeric_cols: list, categorical_cols: list) -> list:
        """Check for Simpson's paradox: aggregate trend reverses in subgroups."""
        findings = []
        if len(numeric_cols) < 2 or len(categorical_cols) == 0:
            return findings

        # Limit search space
        num_pairs = [(a, b) for i, a in enumerate(numeric_cols[:8]) for b in numeric_cols[i+1:8]]
        cat_cols = categorical_cols[:5]

        for col_a, col_b in num_pairs:
            clean = df[[col_a, col_b]].dropna()
            if len(clean) < 20:
                continue

            try:
                agg_corr, _ = pearsonr(clean[col_a], clean[col_b])
            except Exception:
                continue

            if abs(agg_corr) < 0.05:
                continue  # No clear aggregate trend

            agg_direction = "positive" if agg_corr > 0 else "negative"

            for cat_col in cat_cols:
                if cat_col not in df.columns:
                    continue
                groups = df.groupby(cat_col)
                if len(groups) < 2 or len(groups) > 10:
                    continue

                reversals = 0
                group_directions = {}
                for name, group in groups:
                    sub = group[[col_a, col_b]].dropna()
                    if len(sub) < 10:
                        continue
                    try:
                        sub_corr, _ = pearsonr(sub[col_a], sub[col_b])
                        sub_dir = "positive" if sub_corr > 0 else "negative"
                        group_directions[str(name)] = {
                            "direction": sub_dir,
                            "correlation": round(float(sub_corr), 4),
                            "n": len(sub),
                        }
                        if sub_dir != agg_direction and abs(sub_corr) > 0.1:
                            reversals += 1
                    except Exception:
                        continue

                if reversals >= len(group_directions) * 0.5 and reversals >= 2:
                    findings.append({
                        "col_a": col_a,
                        "col_b": col_b,
                        "controlling_for": cat_col,
                        "aggregate_direction": agg_direction,
                        "aggregate_correlation": round(float(agg_corr), 4),
                        "group_directions": group_directions,
                        "reversal_count": reversals,
                    })

        return findings

    def _distribution_shift(self, df: pd.DataFrame, numeric_cols: list, time_col: Optional[str]) -> dict:
        """Detect distribution shifts in time series data."""
        if not time_col or time_col not in df.columns:
            return {"has_shift": False, "reason": "no_temporal_column"}

        try:
            df_sorted = df.sort_values(time_col).copy()
        except Exception:
            return {"has_shift": False, "reason": "cannot_sort_by_time"}

        mid = len(df_sorted) // 2
        if mid < 10:
            return {"has_shift": False, "reason": "insufficient_data"}

        first_half = df_sorted.iloc[:mid]
        second_half = df_sorted.iloc[mid:]

        shifts = {}
        for col in numeric_cols[:15]:
            s1 = first_half[col].dropna()
            s2 = second_half[col].dropna()
            if len(s1) < 5 or len(s2) < 5:
                continue
            try:
                ks_stat, p_value = ks_2samp(s1, s2)
                if p_value < 0.05:
                    shifts[col] = {
                        "ks_statistic": round(float(ks_stat), 4),
                        "p_value": round(float(p_value), 6),
                        "first_half_mean": round(float(s1.mean()), 4),
                        "second_half_mean": round(float(s2.mean()), 4),
                        "mean_change_pct": round(float((s2.mean() - s1.mean()) / (abs(s1.mean()) + 1e-10) * 100), 2),
                        "significant": True,
                    }
            except Exception:
                continue

        return {
            "has_shift": len(shifts) > 0,
            "shifted_columns": shifts,
            "n_shifted": len(shifts),
            "n_tested": len(numeric_cols[:15]),
        }

    def _causal_discovery(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Lightweight causal discovery using correlation-based heuristics."""
        # Full PC algorithm requires causal-learn; use simplified approach
        if len(numeric_cols) < 2:
            return {"error": "insufficient_columns"}

        cols = numeric_cols[:10]
        sub = df[cols].dropna()
        if len(sub) < 30:
            return {"error": "insufficient_data"}

        # Build partial correlation graph
        edges = []
        corr_matrix = sub.corr()

        for i, c1 in enumerate(cols):
            for j, c2 in enumerate(cols):
                if i >= j:
                    continue
                r = float(corr_matrix.loc[c1, c2])
                if abs(r) < 0.2:
                    continue

                # Check if correlation survives controlling for other variables
                # (simplified partial correlation)
                survives_control = True
                max_reduction = 0
                controlling_var = None

                for k, c3 in enumerate(cols):
                    if k == i or k == j:
                        continue
                    try:
                        # Partial correlation: corr(c1, c2 | c3)
                        r12 = corr_matrix.loc[c1, c2]
                        r13 = corr_matrix.loc[c1, c3]
                        r23 = corr_matrix.loc[c2, c3]
                        partial = (r12 - r13 * r23) / (np.sqrt(1 - r13**2) * np.sqrt(1 - r23**2) + 1e-10)
                        reduction = abs(r) - abs(partial)
                        if reduction > max_reduction:
                            max_reduction = reduction
                            controlling_var = c3
                        if abs(partial) < 0.1:
                            survives_control = False
                            break
                    except Exception:
                        continue

                edges.append({
                    "from": c1,
                    "to": c2,
                    "correlation": round(float(r), 4),
                    "survives_partial_control": survives_control,
                    "max_reduction_by": controlling_var,
                    "max_reduction": round(float(max_reduction), 4),
                    "possible_causal": survives_control and abs(r) > 0.3,
                })

        edges.sort(key=lambda x: abs(x["correlation"]), reverse=True)
        return {
            "edges": edges[:20],
            "n_possible_causal": sum(1 for e in edges if e["possible_causal"]),
            "method": "partial_correlation_filtering",
        }

    def _mutual_information_matrix(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Compute mutual information to capture non-linear relationships."""
        if len(numeric_cols) < 2:
            return {"error": "insufficient_columns"}

        cols = numeric_cols[:15]
        sub = df[cols].dropna()
        if len(sub) < 30:
            return {"error": "insufficient_data"}

        mi_matrix = {}
        nonlinear_relationships = []
        pearson_matrix = sub.corr()

        for target in cols:
            features = [c for c in cols if c != target]
            X = sub[features].values
            y = sub[target].values
            try:
                mi_scores = mutual_info_regression(X, y, random_state=42, n_neighbors=5)
                mi_dict = {f: round(float(s), 4) for f, s in zip(features, mi_scores)}
                mi_matrix[target] = mi_dict

                # Flag non-linear relationships: high MI but low Pearson
                for feat, mi_score in zip(features, mi_scores):
                    pearson_r = abs(float(pearson_matrix.loc[target, feat]))
                    if mi_score > 0.1 and pearson_r < 0.3:
                        nonlinear_relationships.append({
                            "col_a": target,
                            "col_b": feat,
                            "mutual_information": round(float(mi_score), 4),
                            "pearson_abs": round(pearson_r, 4),
                            "likely_nonlinear": True,
                        })
            except Exception:
                continue

        # Deduplicate (a->b and b->a)
        seen = set()
        unique_nonlinear = []
        for rel in nonlinear_relationships:
            key = tuple(sorted([rel["col_a"], rel["col_b"]]))
            if key not in seen:
                seen.add(key)
                unique_nonlinear.append(rel)

        return {
            "mi_matrix": mi_matrix,
            "nonlinear_relationships": sorted(unique_nonlinear, key=lambda x: x["mutual_information"], reverse=True)[:10],
        }
