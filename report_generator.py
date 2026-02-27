"""
agents/report_generator.py
Agent 4 — Report Generator Agent
Takes results from other agents and produces:
  - Formatted markdown tables with totals
  - Executive summaries (narrative text)
  - Conditional formatting hints (highest/lowest flagged)
"""

import pandas as pd
from data_layer import load_data, aggregate, format_table


class ReportGeneratorAgent:
    """
    Inputs  : one or more agent result dicts (from any of the 3 other agents)
    Outputs : consolidated markdown report with executive summary
    """

    def __init__(self):
        self.df = load_data()

    def run(self, results: list[dict], report_title: str = "OLAP Analysis Report",
            include_totals: bool = True) -> dict:
        """
        results      : list of result dicts from DimensionNavigator / CubeOps / KPI agents
        report_title : title shown at the top of the report
        include_totals: append a totals row when applicable
        """
        sections = []
        executive_bullets = []

        for i, res in enumerate(results, 1):
            section_md = self._format_section(i, res, include_totals)
            sections.append(section_md)
            bullet = self._executive_bullet(res)
            if bullet:
                executive_bullets.append(bullet)

        exec_summary = self._executive_summary(executive_bullets, report_title)
        full_report  = self._assemble(report_title, exec_summary, sections)

        return {
            "report_title": report_title,
            "report_markdown": full_report,
            "executive_summary": exec_summary,
            "section_count": len(sections),
        }

    # ── Internal helpers ────────────────────────────────────────────────────

    def _format_section(self, idx: int, res: dict, include_totals: bool) -> str:
        op        = res.get("operation") or res.get("kpi", "result")
        narrative = res.get("narrative", "")
        df        = res.get("data")

        lines = [f"### Section {idx}: {op.replace('_', ' ').title()}", ""]
        lines.append(f"_{narrative}_")
        lines.append("")

        if df is not None and not df.empty:
            # Conditional formatting: mark max/min revenue row
            annotated = df.copy()
            if "revenue" in annotated.columns:
                max_idx = annotated["revenue"].idxmax()
                min_idx = annotated["revenue"].idxmin()
                # Add flag column
                annotated["flag"] = ""
                annotated.loc[max_idx, "flag"] = "⬆ HIGH"
                annotated.loc[min_idx, "flag"] = "⬇ LOW"

            lines.append(format_table(annotated))
            lines.append("")

            # Totals row
            if include_totals and "revenue" in df.columns:
                total_rev  = df["revenue"].sum()
                total_prof = df["profit"].sum() if "profit" in df.columns else None
                lines.append(
                    f"**Totals →** Revenue: **${total_rev:,.2f}**"
                    + (f" | Profit: **${total_prof:,.2f}**" if total_prof is not None else "")
                )
                lines.append("")

        return "\n".join(lines)

    def _executive_bullet(self, res: dict) -> str | None:
        df  = res.get("data")
        op  = res.get("operation") or res.get("kpi", "")
        if df is None or df.empty:
            return None

        if "revenue" in df.columns:
            best_col = [c for c in df.columns if c not in ["revenue", "profit", "cost",
                                                             "quantity", "profit_margin",
                                                             "flag", "calc_margin_%",
                                                             "MoM_%", "delta_revenue", "delta_%"]]
            if best_col:
                best_row = df.loc[df["revenue"].idxmax()]
                top_label = f"{best_col[0]}={best_row[best_col[0]]}"
                return (
                    f"**{op.replace('_', ' ').title()}**: "
                    f"Top performer — {top_label} with revenue "
                    f"${best_row['revenue']:,.2f}."
                )
        return None

    def _executive_summary(self, bullets: list[str], title: str) -> str:
        lines = ["## Executive Summary", ""]
        lines.append(
            f"This report covers **{title}** and synthesises {len(bullets)} analytical section(s)."
        )
        lines.append("")
        for b in bullets:
            lines.append(f"- {b}")
        lines.append("")
        return "\n".join(lines)

    def _assemble(self, title: str, exec_summary: str, sections: list[str]) -> str:
        parts = [
            f"# {title}",
            "",
            exec_summary,
            "---",
            "## Detailed Analysis",
            "",
        ] + sections
        return "\n".join(parts)


# ── Quick test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    sys.path.insert(0, "..")
    sys.path.insert(0, ".")
    from data_layer import load_data, aggregate

    df = load_data()
    # Simulate a result dict as if from cube_operations
    from data_layer import aggregate, format_table
    fake_result = {
        "operation": "slice",
        "narrative": "Revenue by region for 2024.",
        "data": aggregate(df[df["year"] == 2024], ["region"]),
    }
    agent = ReportGeneratorAgent()
    r = agent.run([fake_result], report_title="Q4 2024 Executive Summary")
    print(r["report_markdown"])
