"""
agents/cube_operations.py
Agent 2 — Cube Operations Agent
Handles: Slice, Dice, Pivot
"""

import pandas as pd
from data_layer import load_data, aggregate, format_table


class CubeOperationsAgent:
    """
    Inputs  : operation ('slice' | 'dice' | 'pivot'), filter dict, group_by list
    Outputs : filtered/pivoted DataFrame + markdown table + narrative
    """

    def __init__(self):
        self.df = load_data()

    # ── Public interface ────────────────────────────────────────────────────

    def run(self, operation: str, filters: dict | None = None,
            group_by: list[str] | None = None,
            pivot_index: str | None = None,
            pivot_columns: str | None = None,
            pivot_values: str = "revenue") -> dict:
        """
        operation     : 'slice' | 'dice' | 'pivot'
        filters       : {"region": "Europe", "year": 2024, ...}
        group_by      : columns to aggregate by after filtering
        pivot_index   : row dimension for pivot
        pivot_columns : column dimension for pivot
        pivot_values  : measure for pivot (default 'revenue')
        """
        filters   = filters or {}
        group_by  = group_by or []

        if operation == "slice":
            return self._slice(filters, group_by)
        elif operation == "dice":
            return self._dice(filters, group_by)
        elif operation == "pivot":
            return self._pivot(filters, pivot_index, pivot_columns, pivot_values)
        else:
            raise ValueError(f"Unknown operation '{operation}'. Choose: slice, dice, pivot")

    # ── Operations ──────────────────────────────────────────────────────────

    def _slice(self, filters: dict, group_by: list[str]) -> dict:
        """Filter on exactly ONE dimension value."""
        if len(filters) != 1:
            raise ValueError("Slice requires exactly 1 filter. Use 'dice' for multiple filters.")
        df = self._apply_filters(self.df, filters)
        result_df = aggregate(df, group_by) if group_by else df
        return self._build_result("slice", filters, group_by, result_df)

    def _dice(self, filters: dict, group_by: list[str]) -> dict:
        """Filter on multiple dimension values (sub-cube)."""
        if len(filters) < 2:
            raise ValueError("Dice requires at least 2 filters. Use 'slice' for a single filter.")
        df = self._apply_filters(self.df, filters)
        result_df = aggregate(df, group_by) if group_by else df
        return self._build_result("dice", filters, group_by, result_df)

    def _pivot(self, filters: dict, index: str, columns: str, values: str) -> dict:
        """Rotate: put 'columns' dimension as columns, 'index' as rows."""
        if not index or not columns:
            raise ValueError("Pivot requires both pivot_index and pivot_columns.")
        df = self._apply_filters(self.df, filters)
        pivot_df = df.pivot_table(
            index=index, columns=columns,
            values=values, aggfunc="sum"
        ).round(2)
        pivot_df.columns.name = None
        pivot_df = pivot_df.reset_index()
        narrative = (
            f"Pivoted '{values}' with '{index}' as rows and '{columns}' as columns. "
            f"Filters: {filters or 'none'}."
        )
        return {
            "operation": "pivot",
            "filters": filters,
            "pivot_index": index,
            "pivot_columns": columns,
            "pivot_values": values,
            "data": pivot_df,
            "table": format_table(pivot_df),
            "narrative": narrative,
            "row_count": len(pivot_df),
        }

    # ── Helpers ─────────────────────────────────────────────────────────────

    def _apply_filters(self, df: pd.DataFrame, filters: dict) -> pd.DataFrame:
        for col, val in filters.items():
            if isinstance(val, list):
                df = df[df[col].isin(val)]
            else:
                df = df[df[col] == val]
        return df

    def _build_result(self, op: str, filters: dict, group_by: list[str],
                      result_df: pd.DataFrame) -> dict:
        filter_str = ", ".join(f"{k}={v}" for k, v in filters.items())
        group_str  = ", ".join(group_by) if group_by else "raw rows"
        op_label   = op.capitalize()
        narrative  = (
            f"{op_label}: filtered to [{filter_str}] → "
            f"grouped by [{group_str}]. "
            f"{len(result_df)} rows returned."
        )
        return {
            "operation": op,
            "filters": filters,
            "group_by": group_by,
            "data": result_df,
            "table": format_table(result_df),
            "narrative": narrative,
            "row_count": len(result_df),
        }


# ── Quick test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    agent = CubeOperationsAgent()

    print("=== SLICE: 2024 only, by region ===")
    r = agent.run("slice", filters={"year": 2024}, group_by=["region"])
    print(r["narrative"]); print(r["table"])

    print("\n=== DICE: Electronics in Europe, by subcategory ===")
    r = agent.run("dice", filters={"category": "Electronics", "region": "Europe"},
                  group_by=["subcategory"])
    print(r["narrative"]); print(r["table"])

    print("\n=== PIVOT: Revenue by Region × Year ===")
    r = agent.run("pivot", pivot_index="region", pivot_columns="year",
                  pivot_values="revenue")
    print(r["narrative"]); print(r["table"])
