# data

Synthetic data generated for this project by `src/generate_synthetic_data.py` (fixed seed 1141). It describes no real store, supplier or customer, and contains no personal or restricted data. Running the generator again produces identical files.

- `products.csv`: 25 products, one row per product as of 2026-08-29 (stock on hand, minimum stock level, MOQ, lead time, unit cost, category, supplier).
- `daily_sales.csv`: 4,550 rows, units sold per product per day, 2026-03-01 to 2026-08-29.

Every run checks this data before analysing it. Full details and the exploratory analysis are in `Christian-data-sources.md`.