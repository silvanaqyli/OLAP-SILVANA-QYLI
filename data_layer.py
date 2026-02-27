"""
data_layer.py
Data Access Layer — loads the star-schema CSV into memory and exposes
reusable query helpers used by every agent.
"""

import pandas as pd
import numpy as np
from functools import lru_cache
from pathlib import Path

DATA_PATH = Path(__file__).parent / "data" / "global_retail_sales.csv"

@lru_cache(maxsize=1)
def load_data() -> pd.DataFrame:
    """Load and cache the dataset once per process."""
    df = pd.read_csv(DATA_PATH, parse_dates=["order_date"])
    df["quarter_num"] = df["quarter"].str.extract(r"Q(\d)").astype(int)
    return df

# ─── Dimension helpers ────────────────────────────────────────────────────────

def dim_date(df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = df if df is not None else load_data()
    return df[["year", "quarter", "quarter_num", "month", "month_name"]].drop_duplicates()

def dim_geography(df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = df if df is not None else load_data()
    return df[["region", "country"]].drop_duplicates()

def dim_product(df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = df if df is not None else load_data()
    return df[["category", "subcategory"]].drop_duplicates()

def dim_customer(df: pd.DataFrame | None = None) -> pd.DataFrame:
    df = df if df is not None else load_data()
    return df[["customer_segment"]].drop_duplicates()

# ─── Aggregation helper ───────────────────────────────────────────────────────

MEASURES = ["quantity", "revenue", "cost", "profit", "profit_margin"]

def aggregate(df: pd.DataFrame, group_by: list[str], measures: list[str] | None = None) -> pd.DataFrame:
    """Group df by group_by columns and sum (or mean for margin) selected measures."""
    measures = measures or ["revenue", "profit", "quantity"]
    agg_dict = {}
    for m in measures:
        if m == "profit_margin":
            agg_dict[m] = "mean"
        else:
            agg_dict[m] = "sum"
    result = df.groupby(group_by).agg(agg_dict).reset_index()
    for col in ["revenue", "profit", "cost"]:
        if col in result.columns:
            result[col] = result[col].round(2)
    if "profit_margin" in result.columns:
        result["profit_margin"] = result["profit_margin"].round(2)
    return result

def format_table(df: pd.DataFrame, max_rows: int = 20) -> str:
    """Return a markdown-formatted table string."""
    return df.head(max_rows).to_markdown(index=False, floatfmt=",.2f")
