"""Generate the synthetic retail inventory dataset for the AIDA 1141 final project.

All data is invented. No real store, supplier, or customer records are used.
The fixed random seed means every run produces exactly the same files.

Outputs (written next to this script):
    products.csv     one row per product: category, supplier, stock, min stock, MOQ, lead time
    daily_sales.csv  one row per product per day: units sold

Run from the course folder:
    python src/generate_synthetic_data.py
"""

import csv
import math
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 1141
START_DATE = date(2026, 3, 1)
NUM_DAYS = 182  # about six months of history, ending 2026-08-29
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

CATEGORIES = {
    "Beverages": ["Sparkling Water 12pk", "Cold Brew Coffee", "Orange Juice 1L", "Iced Tea 6pk", "Energy Drink 4pk"],
    "Snacks": ["Kettle Chips", "Trail Mix", "Granola Bars 6pk", "Pretzels", "Rice Crackers"],
    "Household": ["Paper Towels 6pk", "Dish Soap", "Laundry Pods", "Trash Bags 40ct", "All-Purpose Cleaner"],
    "Personal Care": ["Toothpaste", "Shampoo", "Hand Soap", "Sunscreen SPF 50", "Lip Balm"],
    "Seasonal": ["BBQ Charcoal", "Patio Citronella Candle", "Pool Noodle", "Bug Spray", "Ice Pack Cooler"],
}

SUPPLIERS = {
    "Beverages": ("Prairie Beverage Co.", 5),
    "Snacks": ("Northline Foods", 4),
    "Household": ("CleanPath Supply", 7),
    "Personal Care": ("Aspen Wellness Dist.", 6),
    "Seasonal": ("Summit Seasonal Goods", 10),
}


def daily_demand(pattern, base, day_index, rng):
    """Return units sold on one day for a product with the given pattern."""
    progress = day_index / (NUM_DAYS - 1)
    if pattern == "steady":
        mean = base
    elif pattern == "trending_up":
        mean = base * (0.6 + 0.8 * progress)
    elif pattern == "trending_down":
        mean = base * (1.4 - 0.8 * progress)
    elif pattern == "seasonal_summer":
        # Peaks around late June / July (about day 120 of the window).
        mean = base * (0.3 + 1.4 * math.exp(-((day_index - 120) / 35) ** 2))
    elif pattern == "intermittent":
        # Most days sell nothing; some days sell a batch.
        if rng.random() > 0.18:
            return 0
        return max(0, round(rng.gauss(base * 5, base * 1.5)))
    else:
        raise ValueError(f"Unknown pattern: {pattern}")
    # Weekend lift for every non-intermittent product.
    weekday = (START_DATE + timedelta(days=day_index)).weekday()
    if weekday >= 5:
        mean *= 1.25
    return max(0, round(rng.gauss(mean, max(0.5, mean * 0.3))))


def build_dataset(seed=SEED):
    rng = random.Random(seed)
    products = []
    sales = []
    product_number = 1
    for category, names in CATEGORIES.items():
        supplier, lead_time = SUPPLIERS[category]
        for position, name in enumerate(names):
            product_id = f"P{product_number:03d}"
            product_number += 1
            if category == "Seasonal":
                pattern = "seasonal_summer"
            else:
                # Each non-seasonal category gets one product of each pattern, plus one extra steady product.
                pattern = ["steady", "trending_up", "trending_down", "intermittent", "steady"][position]
            base = rng.choice([2, 3, 4, 6, 8, 10, 12])
            history = [daily_demand(pattern, base, d, rng) for d in range(NUM_DAYS)]
            for d, units in enumerate(history):
                sales.append({
                    "date": (START_DATE + timedelta(days=d)).isoformat(),
                    "product_id": product_id,
                    "units_sold": units,
                })
            # Store's existing minimum stock rule: set from the base rate and lead time, rounded to 5.
            # The multiplier means some minimums are too low and some generous, as in a real store.
            min_stock = max(5, int(round(base * lead_time * rng.choice([0.6, 1.0, 1.0, 1.5]) / 5.0) * 5))
            # Supplier MOQ in cases of 12: from about a week to about three months of base demand.
            moq = max(12, int(math.ceil(base * rng.choice([7, 14, 21, 30, 60, 90]) / 12.0) * 12))
            # Stock on hand at the end of the history, as days of base demand: some nearly out, some overstocked.
            stock = max(0, int(round(base * rng.choice([0.5, 2, 4, 6, 9, 14, 25, 45]))) + rng.randint(-2, 2))
            products.append({
                "product_id": product_id,
                "product_name": name,
                "category": category,
                "supplier": supplier,
                "stock_on_hand": stock,
                "min_stock_level": min_stock,
                "moq": moq,
                "lead_time_days": lead_time,
                "unit_cost": round(rng.uniform(1.5, 18.0), 2),
                "demand_pattern": pattern,  # kept for analysis checks; a real store would not have this label
            })
    return products, sales


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    products, sales = build_dataset()
    write_csv(DATA_DIR / "products.csv", products)
    write_csv(DATA_DIR / "daily_sales.csv", sales)
    last_day = START_DATE + timedelta(days=NUM_DAYS - 1)
    print(f"Wrote {len(products)} products and {len(sales)} daily sales rows "
          f"({START_DATE.isoformat()} to {last_day.isoformat()}), seed {SEED}.")


if __name__ == "__main__":
    main()
