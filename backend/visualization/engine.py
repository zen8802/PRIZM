"""
PRIZM 2D Visualization Engine — Professional chart specifications.
Every chart must be screenshot-ready, presentation-quality, and
immediately interpretable by a non-technical executive.
"""

import numpy as np
import pandas as pd
from scipy import stats
from typing import Any, Optional


class VisualizationEngine:
    """Generates professional 2D chart specs from data and Architect decisions."""

    # ── Semantic Variable Classification ──────────────────────
    @staticmethod
    def classify_columns(df: pd.DataFrame) -> dict:
        """Classify every column by semantic type, not just data type."""
        sem = {}
        for col in df.columns:
            s = df[col]
            nunique = s.nunique()
            dtype = str(s.dtype)
            name = col.lower()

            # Identifiers — high cardinality strings, IDs
            if nunique > len(df) * 0.8 and not pd.api.types.is_numeric_dtype(s):
                sem[col] = "identifier"
                continue
            if any(w in name for w in ["_id", "id", "uuid", "guid", "key"]) and nunique > len(df) * 0.5:
                sem[col] = "identifier"
                continue
            if col.lower() in ("name", "player", "customer", "email", "username"):
                sem[col] = "identifier"
                continue

            # Temporal
            if pd.api.types.is_datetime64_any_dtype(s):
                sem[col] = "temporal"
                continue
            if any(w in name for w in ["date", "time", "timestamp", "year", "month", "day", "created", "updated"]):
                try:
                    parsed = pd.to_datetime(s.dropna().head(50), errors="coerce")
                    if parsed.notna().mean() > 0.8:
                        sem[col] = "temporal"
                        continue
                except Exception:
                    pass

            # Non-numeric categorical
            if not pd.api.types.is_numeric_dtype(s):
                if nunique == 2:
                    sem[col] = "binary"
                elif nunique <= 20:
                    sem[col] = "categorical_nominal"
                else:
                    sem[col] = "identifier"  # too many categories to be useful
                continue

            # Numeric types
            # Binary: only 0/1 or two unique numeric values
            unique_vals = set(s.dropna().unique())
            if unique_vals <= {0, 1} or (nunique == 2 and len(unique_vals) == 2):
                sem[col] = "binary"
                continue

            # Percentage: column name hints or values in [0,1] range
            if any(w in name for w in ["pct", "percent", "rate", "ratio", "proportion"]):
                sem[col] = "percentage"
                continue
            if s.dropna().between(0, 1).all() and nunique > 5 and "id" not in name:
                sem[col] = "percentage"
                continue

            # Categorical ordinal: small set of integers (like Pclass 1/2/3, rating 1-5)
            if nunique <= 7 and pd.api.types.is_integer_dtype(s):
                sem[col] = "categorical_ordinal"
                continue

            # Continuous integers: ages, years, quantities with wide range
            if pd.api.types.is_integer_dtype(s) and nunique > 7:
                # If column name suggests continuous measurement, classify as continuous
                if any(w in name for w in ["age", "year", "price", "fare", "salary", "income", "weight", "height", "score"]):
                    sem[col] = "continuous"
                    continue
                # Otherwise treat non-negative integers as counts
                if (s.dropna() >= 0).all():
                    sem[col] = "count"
                    continue

            # Default: continuous
            sem[col] = "continuous"

        return sem

    @staticmethod
    def _validate_chart(sem: dict, viz_config: dict) -> dict:
        """Hard gate: block illegal chart type + semantic type combinations.
        Returns corrected config, or adds 'error' key if unfixable."""
        chart_type = viz_config.get("type", "")
        x_col = viz_config.get("x_col")
        y_col = viz_config.get("y_col")
        x_sem = sem.get(x_col, "continuous")
        y_sem = sem.get(y_col, "continuous")

        # Scatter with binary on either axis → convert to box_plot
        if chart_type in ("scatter", "scatter_plot", "bubble"):
            if x_sem == "binary" or y_sem == "binary":
                corrected = dict(viz_config)
                if x_sem == "binary":
                    corrected["type"] = "box_plot"
                    corrected["group_col"] = x_col
                    corrected["y_col"] = y_col
                    corrected["x_col"] = x_col
                else:
                    corrected["type"] = "box_plot"
                    corrected["group_col"] = y_col
                    corrected["y_col"] = x_col
                    corrected["x_col"] = y_col
                print(f"[PRIZM] Auto-corrected scatter({x_col} vs {y_col}) -> box_plot (binary variable detected)")
                return corrected

        # Histogram of ordinal/binary/categorical → convert to bar_chart (count)
        if chart_type in ("histogram", "distribution"):
            col = viz_config.get("column") or x_col
            col_sem = sem.get(col, "continuous")
            if col_sem in ("binary", "categorical_ordinal", "categorical_nominal", "identifier"):
                corrected = dict(viz_config)
                corrected["type"] = "bar_chart"
                corrected["x_col"] = col
                corrected.pop("column", None)
                print(f"[PRIZM] Auto-corrected histogram({col}) -> bar_chart ({col_sem} variable)")
                return corrected

        return viz_config

    def render(self, df: pd.DataFrame, architect_output: dict, profile: dict = None) -> list:
        specs = []
        visualizations = architect_output.get("visualizations", [])
        sem = self.classify_columns(df)
        for viz in visualizations:
            # Validate and auto-correct before rendering
            viz = self._validate_chart(sem, viz)
            viz_type = viz.get("type", "")
            generator = getattr(self, f"_gen_{viz_type}", None)
            try:
                if generator is None:
                    spec = self._auto_generate(df, viz)
                else:
                    spec = generator(df, viz, profile)
            except Exception as e:
                cols = [viz.get("x_col"), viz.get("y_col"), viz.get("column")]
                cols_str = ", ".join(c for c in cols if c)
                spec = {"type": viz_type, "error": f"{str(e)} (columns: {cols_str})", "attempted_config": viz}
                print(f"[PRIZM] Chart error: {viz_type} with {cols_str}: {e}")
            spec.setdefault("title", viz.get("title", viz_type.replace("_", " ").title()))
            spec.setdefault("insight_hypothesis", viz.get("insight_hypothesis", ""))
            spec["agent_annotations"] = []
            spec.setdefault("data_note", f"Source: uploaded dataset, n={len(df):,}")
            specs.append(spec)
        return specs

    # ── Target Variable Detection ─────────────────────────────
    @staticmethod
    def _detect_target(df: pd.DataFrame, sem: dict) -> Optional[str]:
        """Identify the likely target variable — the outcome everything else predicts."""
        TARGET_KEYWORDS = [
            'attrition', 'churn', 'churned', 'fraud', 'is_fraud', 'default', 'defaulted',
            'survived', 'survival', 'converted', 'conversion', 'purchased', 'purchase',
            'outcome', 'target', 'label', 'result', 'left', 'quit', 'retained',
            'completed', 'approved', 'rejected', 'clicked', 'responded',
        ]
        # Check binary columns first — most targets are binary
        for col, stype in sem.items():
            if stype == "binary" and any(kw in col.lower() for kw in TARGET_KEYWORDS):
                return col
        # Fallback: any binary numeric column with a target-like name
        for col in df.columns:
            if any(kw in col.lower() for kw in TARGET_KEYWORDS):
                if df[col].nunique() <= 5:
                    return col
        return None

    def render_auto(self, df: pd.DataFrame, profile: dict) -> list:
        """Semantically-aware, target-driven auto-dashboard generation."""
        specs = []
        sem = self.classify_columns(df)
        n = len(df)

        # Detect target variable
        target = self._detect_target(df, sem)
        target_is_numeric_binary = (
            target and sem.get(target) == "binary"
            and pd.api.types.is_numeric_dtype(df[target])
        )

        # Group columns by semantic type
        binary_cols = [c for c, t in sem.items() if t == "binary"]
        continuous_cols = [c for c, t in sem.items() if t == "continuous"]
        count_cols = [c for c, t in sem.items() if t == "count"]
        pct_cols = [c for c, t in sem.items() if t == "percentage"]
        ordinal_cols = [c for c, t in sem.items() if t == "categorical_ordinal"]
        nominal_cols = [c for c, t in sem.items() if t == "categorical_nominal"]
        temporal_cols = [c for c, t in sem.items() if t == "temporal"]
        chartable_continuous = continuous_cols + count_cols

        # Predictors = everything except identifiers and the target itself
        predictor_binary = [c for c in binary_cols if c != target]
        predictor_nominal = [c for c in nominal_cols]
        predictor_ordinal = [c for c in ordinal_cols]
        predictor_continuous = [c for c in chartable_continuous if c != target]

        # 1. Smart KPI cards
        kpi_cols = continuous_cols[:3] + pct_cols[:2] + binary_cols[:2]
        if kpi_cols:
            specs.append(self._gen_kpi_cards(df, {"columns": kpi_cols[:6]}, profile))

        # ── TARGET-DRIVEN CHARTS ──
        # If we have a numeric binary target, build charts showing
        # how each predictor relates to the target
        if target_is_numeric_binary:
            target_display = target.replace("_", " ").title()
            overall_rate = float(df[target].mean())

            # Binary predictors vs target → rate comparison
            for pred in predictor_binary[:3]:
                if pd.api.types.is_numeric_dtype(df[pred]):
                    continue  # skip numeric binary, use rate_by_category below
                # String binary (like "Yes"/"No") — show target rate per value
                specs.append(self._gen_rate_by_category_string(df, target, pred, overall_rate))

            # Numeric binary predictors vs target → rate comparison
            for pred in predictor_binary[:3]:
                if not pd.api.types.is_numeric_dtype(df[pred]):
                    continue
                specs.append(self._gen_rate_by_category(df, target, pred))

            # Categorical/ordinal predictors vs target → rate comparison
            for pred in (predictor_ordinal + predictor_nominal)[:3]:
                if df[pred].nunique() <= 15:
                    specs.append(self._gen_rate_by_category(df, target, pred))

            # Continuous predictors vs target → box plot
            for pred in predictor_continuous[:2]:
                specs.append(self._gen_box_plot(df, {"y_col": pred, "group_col": target}, profile))

        else:
            # ── NO TARGET: Distribution-focused charts ──
            for cat_col in nominal_cols[:2]:
                if 2 <= df[cat_col].nunique() <= 30:
                    specs.append(self._gen_bar_chart(df, {"x_col": cat_col}, profile))

            for ord_col in ordinal_cols[:2]:
                specs.append(self._gen_bar_chart(df, {"x_col": ord_col}, profile))

            # Binary outcome vs categorical
            numeric_binary_for_rate = [c for c in binary_cols if pd.api.types.is_numeric_dtype(df[c])]
            groupable_cats = nominal_cols + ordinal_cols
            if numeric_binary_for_rate and groupable_cats:
                outcome = numeric_binary_for_rate[0]
                for group_by in groupable_cats[:2]:
                    if df[group_by].nunique() <= 15:
                        specs.append(self._gen_rate_by_category(df, outcome, group_by))

            # Binary vs continuous → box plot
            if binary_cols and chartable_continuous:
                outcome = binary_cols[0]
                for cont_col in chartable_continuous[:2]:
                    specs.append(self._gen_box_plot(df, {
                        "y_col": cont_col,
                        "group_col": outcome,
                    }, profile))

        # ── COMMON CHARTS (always generated) ──

        # Histograms for continuous columns
        for col in continuous_cols[:2]:
            specs.append(self._gen_histogram(df, {"column": col}, profile))

        # 7. Correlation heatmap (continuous only, exclude binary/ordinal)
        if len(chartable_continuous) >= 3:
            specs.append(self._gen_correlation_heatmap(df, {"columns": chartable_continuous[:12]}, profile))

        # 8. Scatter for top correlation (only between truly continuous vars)
        if profile and len(chartable_continuous) >= 2:
            strong = profile.get("correlations", {}).get("strong_correlations", [])
            for pair in strong[:3]:
                a, b = pair["col_a"], pair["col_b"]
                # Only scatter two continuous variables
                if sem.get(a) in ("continuous", "count") and sem.get(b) in ("continuous", "count"):
                    specs.append(self._gen_scatter(df, {"x_col": a, "y_col": b}, profile))
                    break

        # 9. Time series
        if temporal_cols and chartable_continuous:
            time_col = temporal_cols[0]
            value_cols = chartable_continuous[:3]
            specs.append(self._gen_line_chart(df, {"x_col": time_col, "y_cols": value_cols}, profile))

        # 10. Funnel if multiple numeric binary stages (0/1 only, not string binary)
        numeric_binary = [c for c in binary_cols if pd.api.types.is_numeric_dtype(df[c])]
        if len(numeric_binary) >= 2:
            stages = sorted(numeric_binary, key=lambda c: df[c].mean(), reverse=True)
            specs.append(self._gen_funnel(df, {"stages": stages}, profile))

        for spec in specs:
            spec.setdefault("data_note", f"Source: uploaded dataset, n={n:,}")
            spec.setdefault("agent_annotations", [])
        return specs

    # ── Rate by Category (binary outcome vs categorical) ──────
    def _gen_rate_by_category(self, df: pd.DataFrame, outcome_col: str, group_col: str) -> dict:
        """Grouped bar showing rate of binary outcome per category."""
        n_total = len(df)
        groups = df.groupby(group_col)[outcome_col].agg(["mean", "sum", "count"]).reset_index()
        groups = groups.sort_values("mean", ascending=False)
        overall_rate = float(df[outcome_col].mean())

        outcome_label = outcome_col.replace("_", " ").title()
        group_label = group_col.replace("_", " ").title()

        # Convert binary labels: 0/1 → readable
        bars = []
        for _, row in groups.iterrows():
            rate = float(row["mean"]) * 100
            count = int(row["sum"])
            total = int(row["count"])
            cat = str(row[group_col])
            bars.append({
                "category": cat,
                "value": round(rate, 1),
                "raw_count": count,
                "group_total": total,
                "is_top": rate == groups["mean"].max() * 100,
                "tooltip": f"{cat}\n{outcome_label} rate: {rate:.1f}%\n{count:,} of {total:,} in this group\nOverall rate: {overall_rate*100:.1f}%",
            })

        top = bars[0] if bars else {}
        orientation = "horizontal" if len(bars) > 5 else "vertical"

        return {
            "type": "bar_chart",
            "title": f"{outcome_label} Rate by {group_label} — {top.get('category', '')} Highest at {top.get('value', 0):.1f}%",
            "subtitle": f"Percentage that {outcome_label.lower()} in each {group_label.lower()} group. Overall rate: {overall_rate*100:.1f}%. Bar shows rate, not count.",
            "x_col": group_col,
            "y_col": outcome_col,
            "x_label": group_label,
            "y_label": f"{outcome_label} Rate (%)",
            "bars": bars,
            "series_keys": ["value"],
            "orientation": orientation,
            "agg": "rate",
            "average_line": round(overall_rate * 100, 1),
            "average_label": f"Overall: {overall_rate*100:.1f}%",
            "n_categories": len(bars),
            "total_n": n_total,
            "data_note": f"Source: uploaded dataset, n={n_total:,}. Showing {outcome_label.lower()} rate (%) per group.",
        }

    # ── Rate by Category for String Binary predictors ──────────
    def _gen_rate_by_category_string(self, df: pd.DataFrame, target_col: str, predictor_col: str, overall_rate: float) -> dict:
        """Show target rate for each value of a string binary predictor (e.g., Overtime Yes/No)."""
        n_total = len(df)
        target_label = target_col.replace("_", " ").title()
        pred_label = predictor_col.replace("_", " ").title()

        bars = []
        for val in sorted(df[predictor_col].dropna().unique(), key=str):
            mask = df[predictor_col] == val
            group = df.loc[mask, target_col]
            if not pd.api.types.is_numeric_dtype(group):
                continue
            group_n = len(group)
            if group_n == 0:
                continue
            rate = float(group.mean()) * 100
            count = int(group.sum())
            bars.append({
                "category": f"{val} (n={group_n:,})",
                "value": round(rate, 1),
                "is_top": rate > overall_rate * 100 * 1.2,
                "tooltip": f"{pred_label}: {val}\n{target_label} rate: {rate:.1f}%\n{count:,} of {group_n:,}\nOverall rate: {overall_rate*100:.1f}%",
            })

        bars.sort(key=lambda x: x["value"], reverse=True)
        top = bars[0] if bars else {}
        bottom = bars[-1] if len(bars) > 1 else {}
        ratio = round(top.get("value", 0) / max(bottom.get("value", 0.1), 0.1), 1) if len(bars) > 1 else 0

        return {
            "type": "bar_chart",
            "title": f"{pred_label}: {target_label} Rate Comparison" + (f" — {ratio}x Difference" if ratio > 1.5 else ""),
            "subtitle": f"{target_label} rate for each {pred_label.lower()} group. " + (f"{top.get('category', '').split(' (')[0]} has {top.get('value', 0):.1f}% vs {bottom.get('category', '').split(' (')[0]} at {bottom.get('value', 0):.1f}%." if len(bars) > 1 else ""),
            "x_col": predictor_col,
            "y_col": target_col,
            "x_label": pred_label,
            "y_label": f"{target_label} Rate (%)",
            "bars": bars,
            "series_keys": ["value"],
            "orientation": "vertical",
            "agg": "rate",
            "average_line": round(overall_rate * 100, 1),
            "average_label": f"Overall: {overall_rate*100:.1f}%",
            "n_categories": len(bars),
            "total_n": n_total,
            "data_note": f"Source: uploaded dataset, n={n_total:,}. Showing {target_label.lower()} rate (%) by {pred_label.lower()}.",
        }

    # ── KPI Cards (Insight-Driven) ──────────────────────────────
    def _gen_kpi_cards(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        requested = config.get("columns", df.select_dtypes(include=[np.number]).columns.tolist()[:6])
        columns = [c for c in requested if c in df.columns and pd.api.types.is_numeric_dtype(df[c])]
        if not columns:
            columns = df.select_dtypes(include=[np.number]).columns.tolist()[:6]

        sem = self.classify_columns(df)
        cards = []
        n = len(df)

        for col in columns:
            series = df[col].dropna()
            if len(series) == 0:
                continue

            col_type = sem.get(col, "continuous")
            display = col.replace("_", " ").title()
            unit = self._guess_unit(col, series)

            if col_type == "identifier":
                continue

            if col_type == "binary":
                rate = float(series.mean()) * 100
                count_yes = int(series.sum())
                count_no = len(series) - count_yes
                cards.append({
                    "column": col, "display_name": display, "semantic_type": "binary",
                    "value": round(rate, 1),
                    "formatted_value": f"{rate:.1f}%",
                    "context_line": f"{count_yes:,} yes vs {count_no:,} no (of {len(series):,})",
                    "insights": [],
                    "mini_histogram": [],
                    "footer": f"n={len(series):,}",
                })

            elif col_type == "categorical_ordinal":
                vc = series.value_counts().sort_index()
                mode_val = series.mode().iloc[0] if len(series.mode()) > 0 else "N/A"
                dist_parts = [f"{int(v)}: {c:,} ({c/len(series)*100:.0f}%)" for v, c in vc.items()]
                cards.append({
                    "column": col, "display_name": display, "semantic_type": "categorical_ordinal",
                    "value": mode_val,
                    "formatted_value": f"Most common: {mode_val}",
                    "context_line": " | ".join(dist_parts),
                    "insights": [],
                    "mini_histogram": [],
                    "footer": f"n={len(series):,}",
                })

            elif col_type == "percentage":
                mean_val = float(series.mean())
                median_val = float(series.median())
                is_01 = series.max() <= 1.0
                dm = mean_val * 100 if is_01 else mean_val
                dmed = median_val * 100 if is_01 else median_val
                # Threshold insight
                threshold = 50
                above = int((series * (100 if is_01 else 1) >= threshold).sum())
                insights = [f"Above {threshold}%: {above} ({above/len(series)*100:.0f}%)"]
                cards.append({
                    "column": col, "display_name": display, "semantic_type": "percentage",
                    "value": round(dm, 1),
                    "formatted_value": f"{dm:.1f}%",
                    "context_line": f"Median: {dmed:.1f}%",
                    "insights": insights,
                    "mini_histogram": self._mini_hist(series * (100 if is_01 else 1)),
                    "footer": f"n={len(series):,} | Range: {series.min()*(100 if is_01 else 1):.1f}%–{series.max()*(100 if is_01 else 1):.1f}%",
                })

            else:
                # Continuous / Count
                mean_val = float(series.mean())
                median_val = float(series.median())
                std_val = float(series.std())
                q75 = float(series.quantile(0.75))
                q25 = float(series.quantile(0.25))
                p90 = float(series.quantile(0.90))

                # Decide main number: median if skewed, mean if symmetric
                is_skewed = median_val != 0 and abs(mean_val - median_val) / (abs(median_val) + 1e-10) > 0.15
                if is_skewed:
                    main_val = median_val
                    main_label = "median"
                    context = f"Mean: {self._fmt(mean_val)}{unit} (skewed distribution)"
                else:
                    main_val = mean_val
                    main_label = "average"
                    context = f"Median: {self._fmt(median_val)}{unit}"

                # Generate contextual insights
                insights = []
                # Top tier insight
                top_threshold = p90
                top_count = int((series >= top_threshold).sum())
                if top_count > 0 and top_count < len(series):
                    insights.append(f"Top 10% ({self._fmt(top_threshold)}+{unit}): {top_count:,} records")
                # Middle range
                mid_count = int(((series >= q25) & (series <= q75)).sum())
                mid_pct = mid_count / len(series) * 100
                insights.append(f"Middle 50%: {self._fmt(q25)}–{self._fmt(q75)}{unit}")

                cards.append({
                    "column": col, "display_name": display, "semantic_type": col_type,
                    "value": round(main_val, 2),
                    "formatted_value": f"{self._fmt(main_val)}{unit}",
                    "main_label": main_label,
                    "context_line": context,
                    "insights": insights[:2],
                    "mini_histogram": self._mini_hist(series),
                    "footer": f"n={len(series):,} | Range: {self._fmt(series.min())}–{self._fmt(series.max())}{unit}",
                })

        return {
            "type": "kpi_cards",
            "title": f"Dataset Overview — {n:,} Records",
            "subtitle": "Key metrics with contextual insights. Each card answers: what is typical, and what stands out?",
            "cards": cards,
            "data_note": f"Source: uploaded dataset, n={n:,}",
        }

    @staticmethod
    def _mini_hist(series: pd.Series, n_bins: int = 16) -> list:
        """Generate a compact histogram for embedding in KPI cards."""
        clean = series.dropna().astype(float)
        if len(clean) < 5:
            return []
        counts, _ = np.histogram(clean, bins=n_bins)
        max_c = counts.max() if counts.max() > 0 else 1
        return [round(float(c / max_c), 3) for c in counts]

    # ── Bar Chart ─────────────────────────────────────────────
    def _gen_bar_chart(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        x_col = config.get("x_col")
        y_col = config.get("y_col")
        # If y_col is same as x_col or not numeric, fall back to count mode
        if y_col and y_col == x_col:
            y_col = None
        if y_col and y_col in df.columns and not pd.api.types.is_numeric_dtype(df[y_col]):
            y_col = None
        agg = config.get("agg", "mean" if y_col else "count")
        # "rate" is not a valid pandas agg — handle it specially
        if agg == "rate":
            if y_col and y_col in df.columns and pd.api.types.is_numeric_dtype(df[y_col]):
                return self._gen_rate_by_category(df, y_col, x_col)
            else:
                agg = "count"
                y_col = None
        group_col = config.get("group_col")
        n_total = len(df)

        if not x_col:
            return {"type": "bar_chart", "error": "need x_col"}

        # Count-based bar chart (most common case)
        if not y_col or y_col not in df.columns:
            counts = df[x_col].value_counts().head(30)
            n_cats = len(counts)
            orientation = "horizontal" if n_cats > 5 else "vertical"

            top_cat = counts.index[0]
            top_val = int(counts.iloc[0])
            avg_val = float(counts.mean())

            bars = []
            for cat, count in counts.items():
                bars.append({
                    "category": str(cat),
                    "value": int(count),
                    "percentage": round(float(count / n_total * 100), 1),
                    "is_top": str(cat) == str(top_cat),
                    "tooltip": f"{cat}\nCount: {int(count):,} ({count/n_total*100:.1f}% of {n_total:,} total)\nDataset avg: {avg_val:.1f} per category",
                })

            # Build insight title
            if n_cats <= 3:
                title = f"{x_col.replace('_', ' ').title()} Breakdown — {top_cat} Leads with {top_val:,}"
            else:
                title = f"{top_cat} Leads with {top_val:,} — {x_col.replace('_', ' ').title()} Distribution Across {n_cats} Categories"

            # Only show average reference line if there are enough categories
            # for the average to be a meaningful benchmark (6+)
            show_avg = n_cats >= 6

            return {
                "type": "bar_chart",
                "title": title,
                "subtitle": f"Number of records per {x_col.replace('_', ' ').lower()}. Sorted by count, descending. Total dataset: {n_total:,} records.",
                "x_col": x_col,
                "y_col": "count",
                "x_label": x_col.replace("_", " ").title(),
                "y_label": "Number of Records",
                "bars": bars,
                "series_keys": ["value"],
                "orientation": orientation,
                "agg": "count",
                "average_line": round(avg_val, 1) if show_avg else None,
                "average_label": f"Avg: {avg_val:.1f} per category" if show_avg else None,
                "n_categories": n_cats,
                "total_n": n_total,
                "data_note": f"Source: uploaded dataset, n={n_total:,}. Showing top {min(n_cats, 30)} of {df[x_col].nunique()} categories.",
            }

        # Aggregation-based bar chart
        if group_col and group_col in df.columns:
            grouped = df.groupby([x_col, group_col])[y_col].agg(agg).reset_index()
            groups = sorted(df[group_col].dropna().unique().tolist())
            cats = df.groupby(x_col)[y_col].agg(agg).sort_values(ascending=False).index.tolist()
            bars = []
            for cat in cats[:30]:
                bar = {"category": str(cat)}
                for g in groups:
                    mask = (grouped[x_col] == cat) & (grouped[group_col] == g)
                    vals = grouped.loc[mask, y_col]
                    bar[str(g)] = round(float(vals.iloc[0]), 2) if len(vals) > 0 else 0
                bars.append(bar)
            series_keys = [str(g) for g in groups]
        else:
            try:
                agg_data = df.groupby(x_col)[y_col].agg(agg).reset_index()
            except (AttributeError, TypeError) as e:
                # Fallback: if agg fails, try mean, then count
                try:
                    agg_data = df.groupby(x_col)[y_col].mean().reset_index()
                    agg = "mean"
                except Exception:
                    return self._gen_bar_chart(df, {"x_col": x_col}, profile)
            agg_data = agg_data.sort_values(y_col, ascending=False)
            avg_val = float(agg_data[y_col].mean())
            cats = agg_data[x_col].tolist()
            bars = []
            for _, row in agg_data.head(30).iterrows():
                val = float(row[y_col])
                bars.append({
                    "category": str(row[x_col]),
                    "value": round(val, 2),
                    "is_top": str(row[x_col]) == str(cats[0]),
                    "tooltip": f"{row[x_col]}\n{agg.title()} {y_col}: {val:,.2f}\nOverall {agg}: {avg_val:,.2f}",
                })
            series_keys = ["value"]

        n_cats = len(bars)
        orientation = "horizontal" if n_cats > 5 else "vertical"
        top = bars[0] if bars else {}
        unit = self._guess_unit(y_col, df[y_col]) if y_col in df.columns else ""

        return {
            "type": "bar_chart",
            "title": f"{top.get('category', '')} Leads — {agg.title()} {y_col.replace('_', ' ').title()} by {x_col.replace('_', ' ').title()}",
            "subtitle": f"{agg.title()} of {y_col.replace('_', ' ').lower()}{unit} for each {x_col.replace('_', ' ').lower()}, sorted by value.",
            "x_col": x_col,
            "y_col": y_col,
            "x_label": x_col.replace("_", " ").title(),
            "y_label": f"{agg.title()} {y_col.replace('_', ' ').title()}{unit}",
            "bars": bars,
            "series_keys": series_keys,
            "orientation": orientation,
            "agg": agg,
            "n_categories": n_cats,
            "total_n": n_total,
            "data_note": f"Source: uploaded dataset, n={n_total:,}. Aggregation: {agg}.",
        }

    # ── Histogram ─────────────────────────────────────────────
    def _gen_histogram(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        col = config.get("column") or config.get("x_col")
        if not col:
            return {"type": "histogram", "error": "need column"}

        # Ordinal/binary/categorical should be bar charts, not histograms
        sem = self.classify_columns(df)
        if sem.get(col) in ("binary", "categorical_ordinal", "categorical_nominal"):
            return self._gen_bar_chart(df, {"x_col": col}, profile)

        series = df[col].dropna().astype(float)
        if len(series) < 5:
            return {"type": "histogram", "error": "insufficient data"}

        n_bins = config.get("bins", min(50, max(10, int(np.sqrt(len(series))))))
        counts, edges = np.histogram(series, bins=n_bins)
        mean_val = float(series.mean())
        median_val = float(series.median())
        unit = self._guess_unit(col, series)

        bars = []
        for i in range(len(counts)):
            bc = (edges[i] + edges[i + 1]) / 2
            bars.append({
                "bin_start": round(float(edges[i]), 4),
                "bin_end": round(float(edges[i + 1]), 4),
                "bin_center": round(float(bc), 4),
                "count": int(counts[i]),
                "tooltip": f"Range: {self._fmt(edges[i])} – {self._fmt(edges[i+1])}{unit}\nCount: {int(counts[i]):,} records ({counts[i]/len(series)*100:.1f}% of {len(series):,})",
            })

        # KDE
        kde_points = []
        try:
            kde = stats.gaussian_kde(series)
            x_range = np.linspace(float(series.min()), float(series.max()), 100)
            y_kde = kde(x_range) * len(series) * float(edges[1] - edges[0])
            kde_points = [{"x": round(float(x), 4), "y": round(float(y), 4)} for x, y in zip(x_range, y_kde)]
        except Exception:
            pass

        stat_info = {
            "mean": round(mean_val, 4),
            "median": round(median_val, 4),
            "std": round(float(series.std()), 4),
            "skewness": round(float(series.skew()), 4),
            "n": len(series),
        }

        # Build insight title
        skew_desc = ""
        sk = float(series.skew())
        if sk > 1:
            skew_desc = "strongly right-skewed"
        elif sk > 0.3:
            skew_desc = "right-skewed"
        elif sk < -1:
            skew_desc = "strongly left-skewed"
        elif sk < -0.3:
            skew_desc = "left-skewed"
        else:
            skew_desc = "roughly symmetric"

        display = col.replace("_", " ").title()
        title = f"{display} Distribution — Median {self._fmt(median_val)}{unit}, {skew_desc}"

        return {
            "type": "histogram",
            "column": col,
            "title": title,
            "subtitle": f"Distribution of {display.lower()} across {len(series):,} records. The mean ({self._fmt(mean_val)}) and median ({self._fmt(median_val)}) are marked.",
            "x_label": f"{display}{unit}",
            "y_label": "Number of Records",
            "bars": bars,
            "kde": kde_points,
            "stats": stat_info,
            "mean_line": round(mean_val, 4),
            "median_line": round(median_val, 4),
            "data_note": f"Source: uploaded dataset. {len(series):,} non-null values, {int(df[col].isna().sum()):,} missing.",
        }

    # ── Correlation Heatmap ───────────────────────────────────
    def _gen_correlation_heatmap(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        columns = config.get("columns", df.select_dtypes(include=[np.number]).columns.tolist()[:15])
        if len(columns) < 2:
            return {"type": "correlation_heatmap", "error": "need 2+ numeric columns"}

        sub = df[columns].dropna()
        if len(sub) < 10:
            return {"type": "correlation_heatmap", "error": "insufficient data"}

        corr = sub.corr(method="pearson")
        display_names = [c.replace("_", " ").title() for c in columns]

        cells = []
        strongest = {"pair": "", "r": 0}
        for i, row_col in enumerate(columns):
            for j, col_col in enumerate(columns):
                r = float(corr.loc[row_col, col_col])
                cells.append({
                    "row": display_names[i],
                    "col": display_names[j],
                    "row_raw": row_col,
                    "col_raw": col_col,
                    "value": round(r, 4),
                    "row_idx": i,
                    "col_idx": j,
                })
                if i < j and abs(r) > abs(strongest["r"]):
                    strongest = {"pair": f"{display_names[i]} & {display_names[j]}", "r": r}

        r_desc = "positive" if strongest["r"] > 0 else "negative"
        title = f"Correlation Matrix — Strongest: {strongest['pair']} (r={strongest['r']:.2f}, {r_desc})"

        return {
            "type": "correlation_heatmap",
            "title": title,
            "subtitle": f"Pearson correlations between {len(columns)} numeric variables. Blue = negative, red = positive. Based on {len(sub):,} complete rows.",
            "columns": display_names,
            "columns_raw": columns,
            "cells": cells,
            "n_rows": len(sub),
            "data_note": f"Source: uploaded dataset. Pearson correlation on {len(sub):,} rows with no missing values.",
        }

    # ── Scatter Plot ──────────────────────────────────────────
    def _gen_scatter(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        x_col = config.get("x_col")
        y_col = config.get("y_col")
        color_col = config.get("color_col")
        size_col = config.get("size_col")

        if not x_col or not y_col:
            return {"type": "scatter", "error": "need x_col and y_col"}

        # Hard gate: never scatter binary variables
        sem = self.classify_columns(df)
        if sem.get(x_col) == "binary" or sem.get(y_col) == "binary":
            # Auto-substitute with box_plot
            binary_col = x_col if sem.get(x_col) == "binary" else y_col
            numeric_col = y_col if binary_col == x_col else x_col
            return self._gen_box_plot(df, {"y_col": numeric_col, "group_col": binary_col}, profile)

        # Both axes must be numeric
        for c in [x_col, y_col]:
            if c in df.columns and not pd.api.types.is_numeric_dtype(df[c]):
                return {"type": "scatter", "error": f"Column '{c}' is not numeric — scatter requires numeric axes"}

        cols = [c for c in [x_col, y_col, color_col, size_col] if c and c in df.columns]
        sub = df[cols].dropna()
        if len(sub) < 5:
            return {"type": "scatter", "error": "insufficient data"}
        if len(sub) > 3000:
            sub = sub.sample(3000, random_state=42)

        x_unit = self._guess_unit(x_col, sub[x_col])
        y_unit = self._guess_unit(y_col, sub[y_col])
        x_display = x_col.replace("_", " ").title()
        y_display = y_col.replace("_", " ").title()

        points = []
        for _, row in sub.iterrows():
            p = {
                "x": round(float(row[x_col]), 4),
                "y": round(float(row[y_col]), 4),
                "tooltip": f"{x_display}: {self._fmt(row[x_col])}{x_unit}\n{y_display}: {self._fmt(row[y_col])}{y_unit}",
            }
            if color_col and color_col in row.index:
                p["color"] = self._serialize_value(row[color_col])
                p["tooltip"] += f"\n{color_col.replace('_', ' ').title()}: {row[color_col]}"
            if size_col and size_col in row.index:
                p["size"] = round(float(row[size_col]), 4)
            points.append(p)

        # Regression
        x_vals = sub[x_col].values.astype(float)
        y_vals = sub[y_col].values.astype(float)
        slope, intercept, r_value, p_value, _ = stats.linregress(x_vals, y_vals)
        r_sq = r_value ** 2
        x_min, x_max = float(x_vals.min()), float(x_vals.max())

        regression = {
            "slope": round(float(slope), 6),
            "intercept": round(float(intercept), 6),
            "r_squared": round(float(r_sq), 4),
            "p_value": round(float(p_value), 6),
            "line_start": {"x": round(x_min, 4), "y": round(float(slope * x_min + intercept), 4)},
            "line_end": {"x": round(x_max, 4), "y": round(float(slope * x_max + intercept), 4)},
        }

        strength = "strong" if r_sq > 0.5 else "moderate" if r_sq > 0.2 else "weak"
        direction = "positive" if slope > 0 else "negative"
        title = f"{y_display} vs {x_display} — {strength.title()} {direction} relationship (R²={r_sq:.3f})"

        return {
            "type": "scatter",
            "title": title,
            "subtitle": f"Each dot is one record. The trend line shows a {strength} {direction} correlation. {f'p < 0.001' if p_value < 0.001 else f'p = {p_value:.4f}'}.",
            "x_col": x_col,
            "y_col": y_col,
            "color_col": color_col,
            "size_col": size_col,
            "x_label": f"{x_display}{x_unit}",
            "y_label": f"{y_display}{y_unit}",
            "points": points,
            "regression": regression,
            "n_points": len(points),
            "data_note": f"Source: uploaded dataset. {len(points):,} data points shown" + (f" (sampled from {len(df):,})" if len(sub) < len(df) else "."),
        }

    # ── Line Chart ────────────────────────────────────────────
    def _gen_line_chart(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        x_col = config.get("x_col")
        y_cols = config.get("y_cols", [])
        if isinstance(y_cols, str):
            y_cols = [y_cols]
        # Accept y_col (singular) as fallback
        if not y_cols and config.get("y_col"):
            y_cols = [config["y_col"]]
        # Accept z_col too
        if config.get("z_col") and config["z_col"] not in y_cols:
            y_cols.append(config["z_col"])

        # Filter to columns that actually exist in the dataframe
        y_cols = [c for c in y_cols if c in df.columns]

        # Auto-detect x_col if not provided or doesn't exist
        if not x_col or x_col not in df.columns:
            sem = self.classify_columns(df)
            # Prefer temporal columns
            temporal = [c for c, t in sem.items() if t == "temporal"]
            if temporal:
                x_col = temporal[0]
            else:
                # Use first column as x if it looks like an index
                x_col = df.columns[0]

        # Auto-detect y_cols if empty
        if not y_cols:
            sem = self.classify_columns(df)
            y_cols = [c for c, t in sem.items() if t in ("continuous", "count", "percentage") and c != x_col][:3]

        if not x_col or not y_cols:
            return {"type": "line_chart", "error": "need x_col and y_cols"}

        try:
            df_sorted = df.sort_values(x_col).copy()
        except Exception:
            df_sorted = df.copy()

        data_points = []
        for _, row in df_sorted.iterrows():
            point = {"x": self._serialize_value(row[x_col])}
            for yc in y_cols:
                val = row.get(yc)
                point[yc] = round(float(val), 4) if pd.notna(val) else None
            data_points.append(point)

        # Confidence intervals
        confidence_bands = {}
        for yc in y_cols:
            series = df_sorted[yc].dropna()
            if len(series) >= 10:
                window = max(5, len(series) // 10)
                rolling = series.rolling(window=window, center=True, min_periods=3)
                mean = rolling.mean()
                std = rolling.std()
                se = std / np.sqrt(window)
                confidence_bands[yc] = {
                    "upper": [round(float(v), 4) if pd.notna(v) else None for v in (mean + 1.96 * se)],
                    "lower": [round(float(v), 4) if pd.notna(v) else None for v in (mean - 1.96 * se)],
                }

        display_cols = [c.replace("_", " ").title() for c in y_cols]
        x_display = x_col.replace("_", " ").title()

        return {
            "type": "line_chart",
            "title": f"{', '.join(display_cols)} Over {x_display}",
            "subtitle": f"Trend of {', '.join(display_cols).lower()} across {len(data_points):,} data points. Shaded bands show 95% confidence intervals.",
            "x_col": x_col,
            "y_cols": y_cols,
            "x_label": x_display,
            "y_label": display_cols[0] if len(display_cols) == 1 else "Value",
            "data": data_points[:2000],
            "confidence_bands": confidence_bands,
            "show_confidence": bool(confidence_bands),
            "data_note": f"Source: uploaded dataset, n={len(df):,}.",
        }

    # ── Box Plot ──────────────────────────────────────────────
    def _gen_box_plot(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        value_col = config.get("column") or config.get("y_col")
        group_col = config.get("group_col") or config.get("x_col")
        if not value_col:
            return {"type": "box_plot", "error": "need value column"}

        unit = self._guess_unit(value_col, df[value_col]) if value_col in df.columns else ""
        display = value_col.replace("_", " ").title()
        boxes = []

        if group_col and group_col in df.columns:
            # Sort groups by median descending
            group_medians = df.groupby(group_col)[value_col].median().sort_values(ascending=False)
            for g in group_medians.index[:15]:
                series = df.loc[df[group_col] == g, value_col].dropna().astype(float)
                if len(series) >= 5:
                    boxes.append(self._compute_box(series, str(g)))
        else:
            series = df[value_col].dropna().astype(float)
            if len(series) >= 5:
                boxes.append(self._compute_box(series, display))

        group_display = group_col.replace("_", " ").title() if group_col else ""
        top_box = boxes[0] if boxes else {}

        return {
            "type": "box_plot",
            "title": f"{display} by {group_display} — {top_box.get('label', '')} Has Highest Median ({self._fmt(top_box.get('median', 0))}{unit})" if group_col else f"{display} Distribution — Median {self._fmt(top_box.get('median', 0))}{unit}",
            "subtitle": f"Box shows IQR (25th–75th percentile), line is median, diamond is mean. Dots are outliers beyond 1.5×IQR.",
            "column": value_col,
            "group_col": group_col,
            "y_label": f"{display}{unit}",
            "x_label": group_display,
            "boxes": boxes,
            "data_note": f"Source: uploaded dataset, n={len(df):,}.",
        }

    def _compute_box(self, series: pd.Series, label: str) -> dict:
        q1 = float(series.quantile(0.25))
        q2 = float(series.median())
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        whisker_low = float(series[series >= q1 - 1.5 * iqr].min())
        whisker_high = float(series[series <= q3 + 1.5 * iqr].max())
        outliers = series[(series < q1 - 1.5 * iqr) | (series > q3 + 1.5 * iqr)]
        return {
            "label": label,
            "min": whisker_low,
            "q1": round(q1, 4),
            "median": round(q2, 4),
            "q3": round(q3, 4),
            "max": whisker_high,
            "mean": round(float(series.mean()), 4),
            "outliers": [round(float(v), 4) for v in outliers.head(50)],
            "n": len(series),
        }

    # ── Feature Importance ────────────────────────────────────
    def _gen_feature_importance(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        target = config.get("target") or config.get("y_col")
        if not target:
            return {"type": "feature_importance", "error": "need target column"}
        if profile and "feature_importance" in profile:
            fi = profile["feature_importance"].get(target, {})
            if "importances" in fi:
                bars = [{"feature": k.replace("_", " ").title(), "feature_raw": k, "importance": round(v, 4)} for k, v in fi["importances"].items()]
                bars.sort(key=lambda x: x["importance"], reverse=True)
                top = bars[0] if bars else {}
                return {
                    "type": "feature_importance",
                    "target": target,
                    "title": f"What Predicts {target.replace('_', ' ').title()}? — {top.get('feature', '')} Is Most Important",
                    "subtitle": f"Random Forest feature importance scores. R² = {fi.get('r2_score', 0):.3f}. Higher bars = stronger predictors.",
                    "x_label": "Importance Score",
                    "y_label": "Feature",
                    "bars": bars[:20],
                    "r2_score": fi.get("r2_score"),
                    "data_note": f"Source: uploaded dataset, n={len(df):,}. Model: Random Forest (50 trees, max depth 5).",
                }
        return {"type": "feature_importance", "error": "no importance data available"}

    # ── Sankey / Flow ─────────────────────────────────────────
    def _gen_sankey(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        source_col = config.get("source_col") or config.get("x_col")
        target_col = config.get("target_col") or config.get("y_col")
        if not source_col or not target_col:
            cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
            if len(cat_cols) >= 2:
                source_col, target_col = cat_cols[0], cat_cols[1]
            else:
                return {"type": "sankey", "error": "need 2 categorical columns"}

        flows = df.groupby([source_col, target_col]).size().reset_index(name="value")
        total = int(flows["value"].sum())
        sources = sorted(df[source_col].dropna().unique().tolist())
        targets = sorted(df[target_col].dropna().unique().tolist())

        nodes = [{"id": f"s_{s}", "label": str(s)} for s in sources] + \
                [{"id": f"t_{t}", "label": str(t)} for t in targets]
        links = []
        for _, row in flows.iterrows():
            v = int(row["value"])
            links.append({
                "source": f"s_{row[source_col]}",
                "target": f"t_{row[target_col]}",
                "value": v,
                "percentage": round(float(v / total * 100), 1),
            })
        links.sort(key=lambda x: x["value"], reverse=True)

        return {
            "type": "sankey",
            "title": f"Flow from {source_col.replace('_',' ').title()} to {target_col.replace('_',' ').title()}",
            "subtitle": f"How {total:,} records flow from {len(sources)} {source_col.replace('_',' ')} categories to {len(targets)} {target_col.replace('_',' ')} categories.",
            "nodes": nodes,
            "links": links[:50],
            "total": total,
            "data_note": f"Source: uploaded dataset, n={total:,}.",
        }

    # ── Funnel ────────────────────────────────────────────────
    def _gen_funnel(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        stages = config.get("stages", [])
        if not stages:
            bool_cols = [(c, df[c].mean()) for c in df.columns if df[c].nunique() == 2 and df[c].dtype in ['int64', 'float64', 'bool'] and 0 < df[c].mean() < 1]
            bool_cols.sort(key=lambda x: x[1], reverse=True)
            stages = [c[0] for c in bool_cols[:6]]
        if len(stages) < 2:
            return {"type": "funnel", "error": "need 2+ stage columns"}

        n_total = len(df)
        steps = []
        for col in stages:
            count = int(df[col].sum())
            steps.append({
                "stage": col.replace("_", " ").title(),
                "column": col,
                "count": count,
                "percentage": round(float(count / n_total * 100), 1),
                "tooltip": f"{col.replace('_', ' ').title()}\n{count:,} of {n_total:,} ({count/n_total*100:.1f}%)",
            })
        for i in range(1, len(steps)):
            if steps[i - 1]["count"] > 0:
                steps[i]["conversion_rate"] = round(float(steps[i]["count"] / steps[i - 1]["count"] * 100), 1)
                steps[i]["drop_off"] = steps[i - 1]["count"] - steps[i]["count"]
            else:
                steps[i]["conversion_rate"] = 0
                steps[i]["drop_off"] = 0

        biggest_drop_idx = max(range(1, len(steps)), key=lambda i: steps[i].get("drop_off", 0)) if len(steps) > 1 else 0
        biggest_drop_name = steps[biggest_drop_idx]["stage"] if biggest_drop_idx > 0 else ""

        return {
            "type": "funnel",
            "title": f"Conversion Funnel — Biggest Drop at {biggest_drop_name}" if biggest_drop_name else "Conversion Funnel",
            "subtitle": f"Progression through {len(steps)} stages. Starting with {n_total:,} records, {steps[-1]['count']:,} ({steps[-1]['percentage']}%) reach the final stage.",
            "steps": steps,
            "total": n_total,
            "data_note": f"Source: uploaded dataset, n={n_total:,}.",
        }

    # ── Treemap ───────────────────────────────────────────────
    def _gen_treemap(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        category_col = config.get("category_col") or config.get("x_col")
        value_col = config.get("value_col") or config.get("y_col")
        if not category_col:
            return {"type": "treemap", "error": "need category column"}

        if value_col and value_col in df.columns:
            agg = df.groupby(category_col)[value_col].sum().reset_index()
            agg.columns = ["category", "value"]
        else:
            agg = df[category_col].value_counts().reset_index()
            agg.columns = ["category", "value"]

        total = float(agg["value"].sum())
        nodes = []
        for _, row in agg.head(30).iterrows():
            v = float(row["value"])
            nodes.append({
                "name": str(row["category"]),
                "value": round(v, 2),
                "percentage": round(v / total * 100, 1) if total > 0 else 0,
                "tooltip": f"{row['category']}\nValue: {v:,.1f}\nShare: {v/total*100:.1f}% of {total:,.0f} total",
            })

        return {
            "type": "treemap",
            "title": f"{category_col.replace('_', ' ').title()} Breakdown — {nodes[0]['name']} Leads at {nodes[0]['percentage']}%" if nodes else "Treemap",
            "subtitle": f"Proportional size of each {category_col.replace('_', ' ').lower()}. Larger rectangles = larger share.",
            "nodes": nodes,
            "total": round(total, 2),
            "data_note": f"Source: uploaded dataset, n={len(df):,}.",
        }

    # ── Waterfall ─────────────────────────────────────────────
    def _gen_waterfall(self, df: pd.DataFrame, config: dict, profile: dict = None) -> dict:
        category_col = config.get("x_col")
        value_col = config.get("y_col")
        if not category_col or not value_col:
            return {"type": "waterfall", "error": "need x_col and y_col"}

        agg = df.groupby(category_col)[value_col].sum().reset_index()
        agg = agg.sort_values(value_col, ascending=False)
        unit = self._guess_unit(value_col, df[value_col])
        steps = []
        running = 0
        for _, row in agg.head(15).iterrows():
            val = float(row[value_col])
            steps.append({
                "category": str(row[category_col]),
                "value": round(val, 2),
                "start": round(running, 2),
                "end": round(running + val, 2),
                "is_positive": val >= 0,
                "tooltip": f"{row[category_col]}\nContribution: {'+' if val >= 0 else ''}{val:,.1f}{unit}\nRunning total: {running + val:,.1f}{unit}",
            })
            running += val
        steps.append({
            "category": "Total",
            "value": round(running, 2),
            "start": 0,
            "end": round(running, 2),
            "is_total": True,
        })

        return {
            "type": "waterfall",
            "title": f"{value_col.replace('_', ' ').title()} Waterfall by {category_col.replace('_', ' ').title()} — Net {self._fmt(running)}{unit}",
            "subtitle": f"How each {category_col.replace('_', ' ').lower()} contributes to the total.",
            "steps": steps,
            "data_note": f"Source: uploaded dataset, n={len(df):,}.",
        }

    # ── Auto-generate (fallback) ──────────────────────────────
    def _auto_generate(self, df: pd.DataFrame, viz_config: dict) -> dict:
        viz_type = viz_config.get("type", "")
        type_map = {
            "line": "_gen_line_chart", "line_chart": "_gen_line_chart",
            "annotated_line": "_gen_line_chart", "multi_series_line": "_gen_line_chart",
            "bar": "_gen_bar_chart", "bar_chart": "_gen_bar_chart",
            "grouped_bar": "_gen_bar_chart", "stacked_bar": "_gen_bar_chart",
            "horizontal_bar": "_gen_bar_chart",
            "scatter": "_gen_scatter", "scatter_plot": "_gen_scatter", "bubble": "_gen_scatter",
            "histogram": "_gen_histogram", "distribution": "_gen_histogram",
            "correlation_heatmap": "_gen_correlation_heatmap", "heatmap": "_gen_correlation_heatmap",
            "box_plot": "_gen_box_plot", "box": "_gen_box_plot", "violin": "_gen_box_plot",
            "kpi": "_gen_kpi_cards", "kpi_cards": "_gen_kpi_cards",
            "sankey": "_gen_sankey", "flow": "_gen_sankey",
            "funnel": "_gen_funnel", "treemap": "_gen_treemap", "waterfall": "_gen_waterfall",
            "feature_importance": "_gen_feature_importance",
            # Legacy 3D
            "correlation_constellation": "_gen_correlation_heatmap",
            "temporal_helix": "_gen_line_chart",
            "distribution_landscape": "_gen_histogram",
            "segment_archipelago": "_gen_scatter",
            "anomaly_skyline": "_gen_bar_chart",
            "scatter_volume": "_gen_scatter",
            "flow_river": "_gen_sankey",
            "surface_terrain": "_gen_scatter",
        }
        method_name = type_map.get(viz_type)
        if method_name:
            gen = getattr(self, method_name, None)
            if gen:
                config = dict(viz_config)
                if "x_col" in config and "y_col" in config and method_name == "_gen_line_chart":
                    config.setdefault("y_cols", [config["y_col"]])
                return gen(df, config, None)
        return {"type": viz_type, "error": f"Unknown chart type: {viz_type}"}

    # ── Helpers ───────────────────────────────────────────────
    @staticmethod
    def _format_number(val: float) -> str:
        abs_val = abs(val)
        if abs_val >= 1_000_000_000: return f"{val / 1e9:,.1f}B"
        if abs_val >= 1_000_000: return f"{val / 1e6:,.1f}M"
        if abs_val >= 1_000: return f"{val:,.0f}"
        if abs_val < 1 and abs_val > 0: return f"{val:.3f}"
        if val == int(val): return f"{int(val):,}"
        return f"{val:,.1f}"

    @staticmethod
    def _fmt(val) -> str:
        """Short format for inline use."""
        if isinstance(val, (int, np.integer)):
            return f"{int(val):,}"
        val = float(val)
        if abs(val) >= 1000:
            return f"{val:,.0f}"
        if abs(val) < 1 and val != 0:
            return f"{val:.3f}"
        if val == int(val):
            return f"{int(val):,}"
        return f"{val:.1f}"

    @staticmethod
    def _guess_unit(col_name: str, series: pd.Series = None) -> str:
        """Guess the display unit from column name."""
        name = col_name.lower()
        if any(w in name for w in ["price", "cost", "revenue", "salary", "income", "amount", "fare"]):
            return " ($)"
        if any(w in name for w in ["pct", "percent", "rate", "ratio", "proportion"]):
            return " (%)"
        if any(w in name for w in ["weight", "mass"]):
            return " (kg)"
        if any(w in name for w in ["height", "distance"]):
            return " (m)"
        if any(w in name for w in ["age"]):
            return " (years)"
        if any(w in name for w in ["minutes", "time", "duration"]):
            return " (min)"
        return ""

    @staticmethod
    def _serialize_value(val) -> Any:
        if pd.isna(val): return None
        if isinstance(val, (np.integer,)): return int(val)
        if isinstance(val, (np.floating,)): return round(float(val), 4)
        if isinstance(val, pd.Timestamp): return val.isoformat()
        return str(val)
