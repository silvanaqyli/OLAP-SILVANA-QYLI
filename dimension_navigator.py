"""
agents/dimension_navigator.py
Agent 1 — Dimension Navigator
Handles drill-down and roll-up operations across the three hierarchies:
  Time:      Year → Quarter → Month
  Geography: Region → Country
  Product:   Category → Subcategory
"""

from data_layer import load_data, aggregate, format_table
import pandas as pd

# Hierarchy definitions
TIME_HIERARCHY      = ["year", "quarter", "month"]
GEO_HIERARCHY       = ["region", "country"]
PRODUCT_HIERARCHY   = ["category", "subcategory"]

class DimensionNavigatorAgent:
    """
    Inputs  : operation ('drill_down' | 'roll_up'), dimension hierarchy,
              current level, optional filters dict
    Outputs : aggregated DataFrame + markdown table + narrative explanation
    """

    def __init__(self):
        self.df = load_data()

    # ── Public interface ────────────────────────────────────────────────────

    def run(self, operation: str, hierarchy: str,
            current_level: str | None = None,
            filters: dict | None = None) -> dict:
        """
        operation    : 'drill_down' or 'roll_up'
        hierarchy    : 'time' | 'geo' | 'product'
        current_level: the level we are AT right now (e.g. 'year')
        filters      : e.g. {"year": 2024, "quarter": "Q4"}
        """
        filters = filters or {}
        hier_cols = self._hierarchy_cols(hierarchy)

        # Apply any existing filters
        df = self._apply_filters(self.df, filters)

        # Determine target level
        target_level = self._target_level(operation, hier_cols, current_level)

        # Columns to group by = all hierarchy cols up to & including target
        group_cols = hier_cols[: hier_cols.index(target_level) + 1]
        result_df  = aggregate(df, group_cols)

        # Sort sensibly
        result_df = result_df.sort_values(group_cols)

        narrative = self._narrative(operation, current_level, target_level, filters)

        return {
            "operation":     operation,
            "hierarchy":     hierarchy,
            "from_level":    current_level,
            "to_level":      target_level,
            "group_by":      group_cols,
            "filters_applied": filters,
            "data":          result_df,
            "table":         format_table(result_df),
            "narrative":     narrative,
            "row_count":     len(result_df),
        }

    # ── Helpers ─────────────────────────────────────────────────────────────

    def _hierarchy_cols(self, hierarchy: str) -> list[str]:
        mapping = {
            "time":    TIME_HIERARCHY,
            "geo":     GEO_HIERARCHY,
            "product": PRODUCT_HIERARCHY,
        }
        if hierarchy not in mapping:
            raise ValueError(f"Unknown hierarchy '{hierarchy}'. Choose: time, geo, product")
        return mapping[hierarchy]

    def _target_level(self, operation: str, hier_cols: list[str],
                      current_level: str | None) -> str:
        if current_level is None:
            current_level = hier_cols[0]

        idx = hier_cols.index(current_level)
        if operation == "drill_down":
            if idx == len(hier_cols) - 1:
                raise ValueError(f"Already at the lowest level '{current_level}'.")
            return hier_cols[idx + 1]
        elif operation == "roll_up":
            if idx == 0:
                raise ValueError(f"Already at the highest level '{current_level}'.")
            return hier_cols[idx - 1]
        else:
            raise ValueError(f"Unknown operation '{operation}'. Use 'drill_down' or 'roll_up'.")

    def _apply_filters(self, df: pd.DataFrame, filters: dict) -> pd.DataFrame:
        for col, val in filters.items():
            if col in df.columns:
                df = df[df[col] == val]
        return df

    def _narrative(self, operation: str, from_level: str | None,
                   to_level: str, filters: dict) -> str:
        filter_str = ", ".join(f"{k}={v}" for k, v in filters.items()) if filters else "no filters"
        action = "Drilled down" if operation == "drill_down" else "Rolled up"
        return (
            f"{action} from '{from_level}' → '{to_level}' "
            f"(filters: {filter_str}). "
            f"Results are grouped by {to_level}."
        )


# ── Quick test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    agent = DimensionNavigatorAgent()

    print("=== DRILL DOWN: Year → Quarter ===")
    r = agent.run("drill_down", "time", "year", {"year": 2024})
    print(r["narrative"])
    print(r["table"])

    print("\n=== DRILL DOWN: Quarter → Month ===")
    r = agent.run("drill_down", "time", "quarter", {"year": 2024, "quarter": "Q4"})
    print(r["narrative"])
    print(r["table"])

    print("\n=== GEO DRILL DOWN: Region → Country ===")
    r = agent.run("drill_down", "geo", "region", {"region": "Europe"})
    print(r["narrative"])
    print(r["table"])
