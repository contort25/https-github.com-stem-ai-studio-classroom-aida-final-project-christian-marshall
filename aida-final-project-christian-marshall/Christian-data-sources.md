# Data sources, preparation and exploratory analysis

AIDA 1141 Final Professional Project · Christian Marshall. Covers deliverables 2 (prepared data) and 3 (exploratory analysis).

## Source and permission

| | |
|---|---|
| Status | **Synthetic.** Generated for this project by `src/generate_synthetic_data.py` |
| Permission | No permission is needed: the data describes no real store, supplier, product or customer. The brief allows synthetic data. Jomis still needs to confirm this dataset |
| Reproducible | Yes. A fixed random seed (1141) produces identical files every run (checked by regenerating and comparing file hashes) |
| Personal or restricted data | None |
| Size | `products.csv` 25 rows (2 KB); `daily_sales.csv` 4,550 rows (87 KB). Both are included in `data/` |

## Files, row meaning and fields

**`data/products.csv`:** one row = one product as of the last sales day (2026-08-29).

| Field | Meaning |
|---|---|
| `product_id` | P001 to P025 |
| `product_name`, `category`, `supplier` | 5 categories, each with one supplier |
| `stock_on_hand` | Units in stock on the last sales day |
| `min_stock_level` | The store's existing minimum stock rule (units) |
| `moq` | Supplier minimum order quantity (units, in cases of 12) |
| `lead_time_days` | Days from order to delivery (4 to 10, set per supplier) |
| `unit_cost` | Cost per unit in dollars (synthetic). Used only to show order value |
| `demand_pattern` | steady, trending_up, trending_down, intermittent or seasonal_summer. **Used only to group results.** The reorder logic never reads it, because a real store would not have this label |

**`data/daily_sales.csv`:** one row = units of one product sold on one day.

| Field | Meaning |
|---|---|
| `date` | 2026-03-01 to 2026-08-29 (182 days) |
| `product_id` | Links to `products.csv` |
| `units_sold` | Units sold that day (0 or more) |

## How the data was made

- **Patterns:** each non-seasonal category has one steady, one rising, one falling and one intermittent product, plus a second steady one. All five Seasonal products peak in late June to July.
- **Sales:** daily sales are random around the pattern's expected level. Weekends sell 25% more for every pattern except intermittent.
- **Minimum stock:** set from the product's base sales rate and lead time, with a random multiplier. Some minimums are too low and some generous, as in a real store.
- **MOQ:** between about one week and three months of base demand, rounded to cases of 12.
- **Stock on hand:** between half a day and 45 days of base demand, so some products are nearly out and some overstocked.

## APIs and databases

None. The project reads two CSV files from `data/`. No keys, passwords, connection details or personal information are used or stored.

## Preparation

No cleaning is needed: the generator writes complete rows with no missing values. This is checked on every run, not assumed. The analysis first runs a data check on the raw files (section 0 of `evidence/run-output.txt`, saved in `evidence/tables/data_quality_check.csv`). It stops if it finds a blank, a negative or non-numeric value, a duplicate, a sales row for an unknown product, a missing sales day, or a zero MOQ or lead time. Gaps are never filled with 0, because a missing sales day read as 0 would make a product look slower than it is. The analysis turns sales into one daily series per product, oldest first. For the demand check, the last 28 days are held back and never used to make an estimate.

## Exploratory analysis

Run as section 0b of `python src/reorder_analysis.py`, before the method is applied. Per-product results are in `evidence/tables/exploratory_summary.csv`.

![Weekly sales by demand pattern, and days of stock on hand](evidence/figures/fig0_exploratory_sales_and_stock.png)

| Pattern | Products | Mean units/day | Day-to-day SD | Zero-sales days | Change, first to last 4 weeks |
|---|---|---|---|---|---|
| Steady | 8 | 5.89 | 1.89 | 0.4% | +0% |
| Trending up | 4 | 7.67 | 3.15 | 0.1% | +115% |
| Trending down | 4 | 5.36 | 2.27 | 0.0% | −54% |
| Intermittent | 4 | 3.32 | 7.05 | 80.5% | +76% |
| Seasonal (summer) | 5 | 4.39 | 3.20 | 5.7% | +84% |

The same summary as text, for readers who cannot see the figure:
- **Distributions.** Steady products vary little from day to day (SD about a third of the mean). Intermittent products sell nothing on about 80% of days and then sell a batch, so their spread (SD 7.05) is about twice their mean.
- **Trends.** Trending products change by about half or more over six months. Seasonal products rise to a peak in late June to July, then fall through August, so the last 4 weeks before the cutoff are still close to the peak.
- **Weekly cycle.** Non-intermittent products sell about 23% more on weekends.
- **Missing values.** None: the data check found no blanks and a row for every product on every day.
- **Stock now.** 2 products are out of stock (Kettle Chips, Lip Balm). 7 hold more than three times their minimum. The right-hand chart shows days of stock at the recent sales rate: 13 products have under a week, including the 2 that are out.
- **Unusual cases.** Single-day spikes (for example Cold Brew Coffee sold 38 in one day, against an average of about 13) and intermittent batches. These can move a 4-week average, which is one reason intermittent products need review.

**What this means for the method.** A 4-week average should suit steady products and follow trends with some lag. It is likely to struggle with intermittent and seasonal products. The evaluation confirms this, see `Christian-evaluation.md`.

## Limits

- **Not real data.** Results show how the method behaves on known patterns, not how a real store would perform.
- **No stock history.** The file holds only today's stock, so the 84-day replay has to assume a starting stock (14 days of demand).
- **Too short for seasons.** Six months is not enough to see a full seasonal cycle, so no estimate can learn "same time last year".
- **Simplified world.** There are no promotions, price changes, supplier delays or stock lost to damage.
- **Lead times are fixed** for each supplier, and MOQ is a minimum only (no case-pack multiples).
