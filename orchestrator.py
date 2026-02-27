"""
orchestrator.py
Planner / Orchestrator — the "brain" of the Multi-Agent BI Platform.

Responsibilities:
  1. Parse natural-language queries (via keyword heuristics + optional Claude API)
  2. Select the right agent(s)
  3. Chain agents when multi-step analysis is needed
  4. Aggregate results → Report Generator
  5. Manage conversation context
"""

import sys, os, re
sys.path.insert(0, os.path.dirname(__file__))

from agents.dimension_navigator import DimensionNavigatorAgent
from agents.cube_operations      import CubeOperationsAgent
from agents.kpi_calculator       import KPICalculatorAgent
from agents.report_generator     import ReportGeneratorAgent
from data_layer                  import load_data


# ─── Intent patterns ──────────────────────────────────────────────────────────

INTENT_PATTERNS = {
    "yoy_growth":    [r"year.?over.?year", r"yoy", r"growth by year", r"annual growth"],
    "mom_change":    [r"month.?over.?month", r"mom", r"monthly trend", r"monthly change"],
    "top_n":         [r"top \d+", r"best \d+", r"highest", r"top performing", r"ranking"],
    "comparison":    [r"compare", r"vs\.?", r"versus", r"contrast", r"\d{4} vs \d{4}"],
    "profit_margin": [r"margin", r"profit margin", r"most profitable"],
    "drill_down":    [r"drill.?down", r"break down", r"breakdown", r"detail", r"by month", r"by quarter"],
    "roll_up":       [r"roll.?up", r"aggregate", r"summarise", r"summarize", r"total"],
    "slice":         [r"show only", r"filter to", r"only \d{4}", r"just \d{4}"],
    "dice":          [r"in europe", r"in asia", r"in north america", r"in latin",
                      r"corporate segment", r"consumer segment", r"home office"],
    "pivot":         [r"pivot", r"rotate", r"as columns", r"as rows"],
    "report":        [r"report", r"executive summary", r"full analysis", r"overview"],
}

DIMENSION_MAP = {
    "region":    ["region", "regions", "geography"],
    "country":   ["country", "countries"],
    "category":  ["category", "categories", "product type"],
    "subcategory":["subcategory", "subcategories", "sub-category"],
    "year":      ["year", "annual", "yearly"],
    "quarter":   ["quarter", "quarterly", "q1","q2","q3","q4"],
    "month":     ["month", "monthly"],
    "customer_segment": ["segment", "segments", "customer segment"],
}

YEAR_RE    = re.compile(r"\b(202[2-4])\b")
QUARTER_RE = re.compile(r"\b(Q[1-4])\b", re.IGNORECASE)
TOP_N_RE   = re.compile(r"top\s+(\d+)", re.IGNORECASE)


class Orchestrator:
    def __init__(self):
        self.nav    = DimensionNavigatorAgent()
        self.cube   = CubeOperationsAgent()
        self.kpi    = KPICalculatorAgent()
        self.report = ReportGeneratorAgent()
        self.history: list[dict] = []          # conversation context
        self.last_filters: dict  = {}

    # ── Main entry point ────────────────────────────────────────────────────

    def ask(self, query: str) -> str:
        """Process a natural-language query and return a markdown report."""
        query_lower = query.lower()
        print(f"\n[Orchestrator] Query: {query}")

        intents = self._detect_intents(query_lower)
        filters = self._extract_filters(query_lower)
        dimension = self._extract_dimension(query_lower)

        # Remember context across turns
        if filters:
            self.last_filters.update(filters)
        elif not filters:
            filters = {}

        results = []

        # ── Route to agents ──────────────────────────────────────────────
        if "yoy_growth" in intents:
            print(f"  → KPI: yoy_growth (dim={dimension})")
            results.append(self.kpi.run("yoy_growth", dimension=dimension or "region"))

        if "mom_change" in intents:
            year = filters.get("year")
            print(f"  → KPI: mom_change (year={year})")
            results.append(self.kpi.run("mom_change", year=year))

        if "profit_margin" in intents:
            print(f"  → KPI: profit_margin (dim={dimension})")
            results.append(self.kpi.run("profit_margin", dimension=dimension or "category"))

        if "top_n" in intents:
            n = self._extract_top_n(query_lower)
            print(f"  → KPI: top_n (n={n}, dim={dimension})")
            results.append(self.kpi.run("top_n", n=n, dimension=dimension or "country",
                                         measure="revenue", filters=filters or None))

        if "comparison" in intents:
            years = YEAR_RE.findall(query)
            if len(years) >= 2:
                print(f"  → KPI: comparison ({years[0]} vs {years[1]})")
                results.append(self.kpi.run(
                    "comparison", dim_col="year",
                    val_a=int(years[0]), val_b=int(years[1]),
                    group_by=[dimension or "region"]
                ))
            else:
                # Fallback: compare segments
                results.append(self.kpi.run("comparison", dim_col="customer_segment",
                                             val_a="Consumer", val_b="Corporate",
                                             group_by=["region"]))

        if "drill_down" in intents:
            hier, current_level = self._detect_hierarchy(query_lower)
            print(f"  → DimNav: drill_down (hier={hier}, from={current_level}, filters={filters})")
            try:
                results.append(self.nav.run("drill_down", hier, current_level, filters))
            except ValueError as e:
                print(f"  [Warning] {e}")

        if "roll_up" in intents:
            hier, current_level = self._detect_hierarchy(query_lower)
            print(f"  → DimNav: roll_up (hier={hier})")
            try:
                results.append(self.nav.run("roll_up", hier, current_level, filters))
            except ValueError as e:
                print(f"  [Warning] {e}")

        if "slice" in intents and not results:
            group_cols = [dimension] if dimension else ["region"]
            print(f"  → CubeOps: slice (filters={filters}, group_by={group_cols})")
            if filters:
                try:
                    results.append(self.cube.run("slice", filters=filters, group_by=group_cols))
                except ValueError:
                    results.append(self.cube.run("dice", filters=filters, group_by=group_cols))

        if "dice" in intents:
            group_cols = [dimension] if dimension else ["subcategory"]
            if len(filters) >= 2:
                print(f"  → CubeOps: dice (filters={filters})")
                results.append(self.cube.run("dice", filters=filters, group_by=group_cols))

        if "pivot" in intents:
            print(f"  → CubeOps: pivot")
            results.append(self.cube.run("pivot", filters=filters,
                                          pivot_index=dimension or "region",
                                          pivot_columns="year", pivot_values="revenue"))

        # Fallback: overview report
        if not results:
            print("  → Fallback: overview by region")
            from data_layer import aggregate
            df = load_data()
            if filters:
                for col, val in filters.items():
                    if col in df.columns:
                        df = df[df[col] == val]
            overview = {"operation": "overview",
                        "narrative": f"Overview of all data{' (filtered)' if filters else ''}.",
                        "data": aggregate(df, ["region"])}
            results.append(overview)

        # ── Build report ─────────────────────────────────────────────────
        report = self.report.run(results, report_title=f"OLAP Report: {query[:60]}")

        # Save to history
        self.history.append({"query": query, "intents": intents, "filters": filters})

        return report["report_markdown"]

    # ── Extraction helpers ──────────────────────────────────────────────────

    def _detect_intents(self, q: str) -> list[str]:
        found = []
        for intent, patterns in INTENT_PATTERNS.items():
            for p in patterns:
                if re.search(p, q):
                    found.append(intent)
                    break
        return list(dict.fromkeys(found))   # preserve order, dedupe

    def _extract_filters(self, q: str) -> dict:
        filters = {}
        # Years
        years = YEAR_RE.findall(q)
        if len(years) == 1:
            filters["year"] = int(years[0])
        # Quarters
        quarters = QUARTER_RE.findall(q)
        if len(quarters) == 1:
            filters["quarter"] = quarters[0].upper()
        # Named regions
        for region in ["North America", "Europe", "Asia Pacific", "Latin America"]:
            if region.lower() in q:
                filters["region"] = region
        # Named categories
        for cat in ["Electronics", "Furniture", "Office Supplies", "Clothing"]:
            if cat.lower() in q:
                filters["category"] = cat
        # Segments
        for seg in ["Consumer", "Corporate", "Home Office"]:
            if seg.lower() in q:
                filters["customer_segment"] = seg
        return filters

    def _extract_dimension(self, q: str) -> str | None:
        for dim, keywords in DIMENSION_MAP.items():
            for kw in keywords:
                if kw in q:
                    return dim
        return None

    def _extract_top_n(self, q: str) -> int:
        m = TOP_N_RE.search(q)
        return int(m.group(1)) if m else 5

    def _detect_hierarchy(self, q: str) -> tuple[str, str | None]:
        """Return (hierarchy, current_level)."""
        if any(w in q for w in ["month", "monthly", "week"]):
            if "quarter" in q:
                return "time", "quarter"
            return "time", "year"
        if "quarter" in q:
            return "time", "year"
        if any(w in q for w in ["country", "countries"]):
            return "geo", "region"
        if "subcategor" in q:
            return "product", "category"
        # default
        return "time", "year"


# ── CLI Demo ─────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    orc = Orchestrator()

    demo_queries = [
        "Show me total revenue by region for 2024",
        "Compare 2023 vs 2024 revenue by region",
        "Drill down Q4 2024 by month",
        "Top 5 countries by revenue",
        "Show Electronics in Europe by subcategory",
        "What is the profit margin by category?",
        "Year-over-year growth by region",
        "Pivot revenue by region and year",
    ]

    for q in demo_queries:
        print("\n" + "="*70)
        print(f"QUERY: {q}")
        print("="*70)
        result = orc.ask(q)
        # Print first 40 lines
        lines = result.split("\n")
        print("\n".join(lines[:40]))
        if len(lines) > 40:
            print(f"... [{len(lines)-40} more lines]")
