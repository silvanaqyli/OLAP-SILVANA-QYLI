"""
generate_dataset.py
Generates the Global Retail Sales dataset (10,000 transactions, 2022-2024)
for the OLAP Capstone Project.
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

random.seed(42)
np.random.seed(42)

# ─── Lookup tables ────────────────────────────────────────────────────────────
REGIONS_COUNTRIES = {
    "North America": ["United States", "Canada", "Mexico"],
    "Europe":        ["Germany", "France", "United Kingdom", "Italy", "Spain"],
    "Asia Pacific":  ["Japan", "China", "Australia", "India", "South Korea"],
    "Latin America": ["Brazil", "Argentina", "Colombia", "Chile"],
}

CATEGORIES_SUBCATEGORIES = {
    "Electronics":    ["Smartphones", "Laptops", "Tablets", "Accessories"],
    "Furniture":      ["Chairs", "Desks", "Shelves", "Lighting"],
    "Office Supplies":["Paper", "Pens", "Organizers", "Printers"],
    "Clothing":       ["Tops", "Bottoms", "Footwear", "Outerwear"],
}

SEGMENTS = ["Consumer", "Corporate", "Home Office"]

BASE_PRICES = {
    "Smartphones": 800, "Laptops": 1200, "Tablets": 600, "Accessories": 80,
    "Chairs": 350, "Desks": 500, "Shelves": 200, "Lighting": 150,
    "Paper": 30, "Pens": 15, "Organizers": 50, "Printers": 400,
    "Tops": 60, "Bottoms": 75, "Footwear": 120, "Outerwear": 200,
}

MARGIN_RATE = {
    "Electronics": 0.25, "Furniture": 0.40,
    "Office Supplies": 0.50, "Clothing": 0.45,
}

# ─── Date generation ──────────────────────────────────────────────────────────
start = datetime(2022, 1, 1)
end   = datetime(2024, 12, 31)
days  = (end - start).days

rows = []
for i in range(10_000):
    order_date = start + timedelta(days=random.randint(0, days))
    region     = random.choice(list(REGIONS_COUNTRIES))
    country    = random.choice(REGIONS_COUNTRIES[region])
    category   = random.choice(list(CATEGORIES_SUBCATEGORIES))
    subcat     = random.choice(CATEGORIES_SUBCATEGORIES[category])
    segment    = random.choice(SEGMENTS)

    base_price = BASE_PRICES[subcat]
    unit_price = round(base_price * random.uniform(0.85, 1.15), 2)
    quantity   = random.randint(1, 10)
    revenue    = round(unit_price * quantity, 2)
    margin     = MARGIN_RATE[category]
    cost       = round(revenue * (1 - margin), 2)
    profit     = round(revenue - cost, 2)
    profit_margin = round(profit / revenue * 100, 2)

    rows.append({
        "order_id":       f"ORD-{i+1:05d}",
        "order_date":     order_date.strftime("%Y-%m-%d"),
        "year":           order_date.year,
        "quarter":        f"Q{(order_date.month - 1)//3 + 1}",
        "month":          order_date.month,
        "month_name":     order_date.strftime("%B"),
        "region":         region,
        "country":        country,
        "category":       category,
        "subcategory":    subcat,
        "customer_segment": segment,
        "quantity":       quantity,
        "unit_price":     unit_price,
        "revenue":        revenue,
        "cost":           cost,
        "profit":         profit,
        "profit_margin":  profit_margin,
    })

df = pd.DataFrame(rows)
df.sort_values("order_date", inplace=True)
df.to_csv("data/global_retail_sales.csv", index=False)
print(f"Dataset generated: {len(df):,} rows → data/global_retail_sales.csv")
print(df.head(3))
