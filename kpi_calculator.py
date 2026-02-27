"""
agents/kpi_calculator.py
Agent 3 — KPI Calculator Agent
Handles: YoY growth, MoM change, profit margins, Top-N rankings,
         period-over-period comparisons.
"""

import pandas as pd
import numpy as np
from data_layer import load_data, aggregate, format_table


class KPICalculatorAgent:
    """
    Inputs  : kpi_type, optional dimension/filter params
    Outputs : computed KPI DataFrame + narrative
    """

    def __init__(self):
        self.df = load_data()

    def run(self, kpi_type: str, **kwargs) -> dict:
        """
        kpi_type options:
          'yoy_growth'   – year-over-year revenue growth by dimension
          'mom_change'   – month-over-month revenue change
          'profit_margin'– margin by dimension
          'top_n'        – top N by measure
          'comparison'   – compare two period values side by side
        """
        dispatch = {
            "yoy_growth":    self._yoy_growth,
            "mom_change":    self._mom_change,
            "profit_margin": self._profit_margin,
            "top_n":         self._top_n,
            "comparison":    self._comparison,
        }
        if kpi_type not in dispatch:
            raise ValueError(f"Unknown KPI '{kpi_type}'. Options: {list(dispatch)}")
        return dispatch[kpi_type](**kwargs)

    # ── KPI implementations ─────────────────────────────────────────────────

    def _yoy_growth(self, dimension: str = "region", filters: dict | None = None) -> dict:
        df = self._apply_filters(self.df, filters or {})
        agg = aggregate(df, ["year", dimension])
        pivot = agg.pivot_table(index=dimension, columns="year", values="revenue").round(2)
        years = sorted(pivot.columns.tolist())
        for i in range(1, len(years)):
            y_prev, y_curr = years[i - 1], years[i]
            col_name = f"YoY_{y_prev}_{y_curr}_%"
            pivot[col_name] = ((pivot[y_curr] - pivot[y_prev]) / pivot[y_prev] * 100).round(2)
        pivot = pivot.reset_index()
        pivot.columns.name = None
        narrative = (
            f"Year-over-year revenue growth by '{dimension}'. "
            f"Growth % = (current year - prior year) / prior year × 100."
        )
        return {"kpi": "yoy_growth", "dimension": dimension,
                "data": pivot, "table": format_table(pivot), "narrative": narrative}

    def _mom_change(self, year: int | None = None, dimension: str | None = None,
                    filters: dict | None = None) -> dict:
        df = self._apply_filters(self.df, filters or {})
        if year:
            df = df[df["year"] == year]
        group_by = ["year", "month", "month_name"]
        if dimension:
            group_by.append(dimension)
        agg = aggregate(df, group_by).sort_values(["year", "month"])
        agg["prev_revenue"] = agg["revenue"].shift(1)
        agg["MoM_%"] = ((agg["revenue"] - agg["prev_revenue"]) / agg["prev_revenue"] * 100).round(2)
        agg = agg.drop(columns=["prev_revenue"])
        narrative = (
            f"Month-over-month revenue change"
            f"{f' for {year}' if year else ''}. "
            f"MoM % = (current month - prior month) / prior month × 100."
        )
        return {"kpi": "mom_change", "data": agg, "table": format_table(agg), "narrative": narrative}

    def _profit_margin(self, dimension: str = "category", filters: dict | None = None) -> dict:
        df = self._apply_filters(self.df, filters or {})
        agg = aggregate(df, [dimension], ["revenue", "profit", "profit_margin"])
        agg["calc_margin_%"] = (agg["profit"] / agg["revenue"] * 100).round(2)
        agg = agg.sort_values("calc_margin_%", ascending=False)
        narrative = (
            f"Profit margin analysis by '{dimension}'. "
            f"Sorted descending by margin %."
        )
        return {"kpi": "profit_margin", "dimension": dimension,
                "data": agg, "table": format_table(agg), "narrative": narrative}

    def _top_n(self, n: int = 5, measure: str = "revenue",
               dimension: str = "country", filters: dict | None = None) -> dict:
        df = self._apply_filters(self.df, filters or {})
        agg = aggregate(df, [dimension], [measure])
        top = agg.nlargest(n, measure)
        narrative = (
            f"Top {n} '{dimension}' by {measure}"
            f"{' (filtered)' if filters else ''}."
        )
        return {"kpi": "top_n", "n": n, "measure": measure, "dimension": dimension,
                "data": top, "table": format_table(top), "narrative": narrative}

    def _comparison(self, dim_col: str, val_a, val_b,
                    group_by: list[str] | None = None,
                    filters: dict | None = None) -> dict:
        """Compare two values of dim_col side by side."""
        df = self._apply_filters(self.df, filters or {})
        group_by = group_by or [dim_col]
        df_a = aggregate(df[df[dim_col] == val_a], group_by)
        df_b = aggregate(df[df[dim_col] == val_b], group_by)
        merged = df_a.merge(df_b, on=group_by, suffixes=(f"_{val_a}", f"_{val_b}"), how="outer")
        rev_a = f"revenue_{val_a}"
        rev_b = f"revenue_{val_b}"
        if rev_a in merged.columns and rev_b in merged.columns:
            merged["delta_revenue"] = (merged[rev_b] - merged[rev_a]).round(2)
            merged["delta_%"]       = ((merged["delta_revenue"] / merged[rev_a]) * 100).round(2)
        narrative = (
            f"Comparison of '{val_a}' vs '{val_b}' across dimension '{dim_col}', "
            f"grouped by {group_by}."
        )
        return {"kpi": "comparison", "data": merged, "table": format_table(merged),
                "narrative": narrative}

    def _apply_filters(self, df: pd.DataFrame, filters: dict) -> pd.DataFrame:
        for col, val in filters.items():
            df = df[df[col] == val]
        return df


# ── Quick test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    agent = KPICalculatorAgent()

    print("=== YoY Growth by Region ===")
    r = agent.run("yoy_growth", dimension="region")
    print(r["narrative"]); print(r["table"])

    print("\n=== Top 5 Countries by Profit ===")
    r = agent.run("top_n", n=5, measure="profit", dimension="country")
    print(r["narrative"]); print(r["table"])

    print("\n=== Comparison: 2023 vs 2024 ===")
    r = agent.run("comparison", dim_col="year", val_a=2023, val_b=2024, group_by=["region"])
    print(r["narrative"]); print(r["table"])
