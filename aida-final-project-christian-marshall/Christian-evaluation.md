# Evaluation

All numbers come from `evidence/run-output.txt` and the tables in `evidence/tables/`, produced by `python src/reorder_analysis.py`. There are 33 unit tests, and all pass (`evidence/test-output.txt`).

## Data check (before any results)

Before anything is analysed, the script checks the raw files (`evidence/tables/data_quality_check.csv`, section 0 of the run output). It looks for:
- blank values;
- negative or non-numeric numbers;
- duplicate products or sales days;
- sales for unknown products;
- products missing a sales row for any day;
- a zero MOQ or lead time;
- products with no sales in the last 4 weeks.

All checks pass on this data: 25 products, 4,550 sales rows, and every product has a row for all 182 days.

**Why it matters:** the loader would treat a missing sales day as 0 units sold. That would make a product look slower than it is, so it would be reordered late. The check stops the run on any gap instead of filling it with 0, following the habit from Lab 7. A product with no recent sales is shown as "no recent sales" rather than given an invented rate. Tests feed the check broken data (a blank, a negative, a missing day, a duplicate, a zero MOQ) and confirm it catches each one.

## Baseline and chosen method

| | Baseline | Chosen method |
|---|---|---|
| When to reorder | Store rule: stock below the minimum stock level | Stock at or below average daily sales × lead time, or the minimum, whichever is higher |
| How much | Always exactly the MOQ | Enough for lead time + 30 days, never less than the MOQ |
| Demand estimate | Full-history average | Average of the last 4 weeks. A scikit-learn `LinearRegression` trend model is also tested |

## Measures

- **Demand estimate error:** MAE in units per day. Each estimate is made from sales before 2026-08-02 and compared with the actual average over the last 28 days, which no estimate sees.
- **Replay:** the last 84 days of real sales are replayed under both rules. Both start from the same stock (14 days of demand). Measured: units of sales lost, fill rate, orders placed and average stock held. Lost sales are not backordered, and one order can be outstanding at a time.
- **Order timing.** An order is placed on the day stock falls to its trigger (below the minimum for the store rule, at or below the reorder point for the data-driven rule). It arrives after the lead time, plus any delivery delay in that run.
- **Average stock.** The mean of end-of-day stock over the 84 days, summed across all 25 products, in units.
- **Changed-setting check:** each run changes one setting and repeats the recommendations, replay and demand error.

## Results

### 1. Which products get flagged

![MOQ check](evidence/figures/fig1_moq_check.png)

- **Flagged:** 12 of 25 products need reordering. The store rule catches 9 of them and flags nothing extra.
- **Missed by the store rule:** Cold Brew Coffee, Hand Soap and Pool Noodle are above their minimum, but their stock won't last until a delivery arrives.
- **MOQ check, for the 12 flagged:** the MOQ is enough for 3, more than the MOQ is needed for 6, and ordering the MOQ likely creates excess for 3. Those are Kettle Chips (84 days of stock after ordering), Hand Soap (141 days) and Ice Pack Cooler (153 days).

### 2. Demand estimate: is machine learning needed?

![Demand error by pattern](evidence/figures/fig2_demand_error_by_pattern.png)

| Products | n | Full-history average | 4-week average (used) | scikit-learn regression |
|---|---|---|---|---|
| All | 25 | 1.62 | 1.55 | **1.32** |
| Steady | 8 | **0.20** | 0.29 | 0.55 |
| Trending up | 4 | 3.89 | 1.85 | **1.04** |
| Trending down | 4 | 2.36 | 0.78 | **0.40** |
| Intermittent | 4 | 1.51 | **1.38** | 2.00 |
| Seasonal (summer) | 5 | **1.54** | 4.11 | 2.97 |

MAE in units per day; lowest in each row in bold.

The regression model has the lowest error overall and is clearly best on trending products. It is worse on steady and intermittent products, where it reads random ups and downs as a trend. **So ML helps for some products but is not needed for all of them.** The recommendations keep the 4-week average: it beats the baseline (success measure 1), a manager can check it by hand, and it lets the checker page match the script exactly.

### 3. Replay against the store rule

![Replay comparison](evidence/figures/fig3_replay_comparison.png)

| | Store rule | Data-driven rule | Change |
|---|---|---|---|
| Units of sales lost | 947 | 232 | −75% |
| Fill rate | 92.3% | 98.1% | +5.8 points |
| Stockout product-days | 139 | 38 | −73% |
| Orders placed | 87 | 59 | −32% |
| Average stock held (units) | 3,029 | 3,727 | +23% |

The data-driven rule loses about 75% fewer sales and places fewer orders, which meets success measure 2. It does this by holding about 23% more stock on average. That trade-off is reported rather than hidden (success measure 3).

## Failure case: seasonal products

![Seasonal failure case](evidence/figures/fig5_seasonal_failure_case.png)

Ice Pack Cooler is the worst case. Its estimates were made at the cutoff on 2026-08-02, just after the summer peak:
- **4-week average:** 13.9 units per day.
- **Regression model:** 12.2 units per day.
- **What actually sold:** 5.9 units per day.

Both recent estimates look back at the peak and overestimate by more than double. Across all 5 seasonal products, the 4-week average (MAE 4.11) is worse than even the full-history average (1.54). **The rule should not be trusted for seasonal products near the end of their season.** Six months of data is not enough to learn "same time last year".

## Changed-setting check

![Changed-setting check](evidence/figures/fig4_changed_setting_check.png)

Each run changes one setting. Every run starts the replay from the same stock, so the store rule's result changes only when deliveries are late.

| Run (one change) | Demand MAE | Flagged | MOQ enough / more / excess | Sales lost | Fill rate | Avg stock | Store rule lost, same conditions |
|---|---|---|---|---|---|---|---|
| Default settings | 1.55 | 12 | 3 / 6 / 3 | 232 | 98.1% | 3,727 | 947 |
| Sales window 2 weeks | 1.44 | 12 | 4 / 5 / 3 | 171 | 98.6% | 3,663 | 947 |
| Sales window 8 weeks | 1.81 | 12 | 3 / 6 / 3 | 364 | 97.0% | 3,655 | 947 |
| Cover lead time + 14 days | 1.55 | 12 | 7 / 2 / 3 | 256 | 97.9% | 3,274 | 947 |
| Cover lead time + 45 days | 1.55 | 12 | 0 / 9 / 3 | 179 | 98.6% | 4,326 | 947 |
| Excess limit 45 days | 1.55 | 12 | 2 / 6 / 4 | 232 | 98.1% | 3,727 | 947 |
| Excess limit 90 days | 1.55 | 12 | 4 / 6 / 2 | 232 | 98.1% | 3,727 | 947 |
| Deliveries 3 days late | 1.55 | 12 | 3 / 6 / 3 | 980 | 92.1% | 3,276 | 1,932 |

**What did not change:** the same 12 products are flagged in every run. In every run the data-driven rule loses fewer sales than the store rule under the same conditions. The excess limit only changes the MOQ labels (2 to 4 excess), not what gets ordered.

**What changed:**
- **Late deliveries matter most.** The rule assumes the planned lead time. If every delivery arrives 3 days late, lost sales rise from 232 to 980, about the same as the store rule with on-time deliveries. The store rule suffers too (1,932 lost), so the data-driven rule still loses about half as much. **Without safety stock, the rule is only as good as its lead times** (see "Lead time" in `Christian-project-plan.md`).
- **Sales window.** A 2-week window reacts faster: lower demand error (1.44) and fewer lost sales (171) for about the same stock. An 8-week window lags and is worse on both (1.81, 364).
- **Cover days.** This is a straight stock-for-service trade-off. 14 days holds about 450 fewer units for 24 more lost sales; 45 days holds about 600 more for 53 fewer.

**Why the default was not switched to 2 weeks.** These results are the final test. Choosing the setting that scores best on them would tune the method on the same data used to judge it (the Lab 5 habit), so the reported result would look better than it really is. The 2-week window is also noisier on steady and intermittent products. It is the first setting to test on a second dataset or real data.

**Correction (2026-11-23).** An earlier version of this check sized the replay's starting stock with the sales window being tested, so window runs started from different stock. The 2-week result was reported as 73 lost; with a fixed starting stock it is 171 (8 weeks: 347 corrected to 364). The conclusion is the same. A test now checks that starting stock does not depend on the window.

## Limits of this evaluation

- **Synthetic data.** The data was generated with known patterns, so the results show how the method behaves on those patterns. They are not measured savings for a real store, and the 75% figure should not be expected in a real shop without testing.
- **The replay is a simulation.** The data has no stock history, so both rules start from an assumed 14 days of stock. Lost sales are not carried over (no backorders), only one order can be outstanding, deliveries always arrive complete, and deliveries arrive exactly on the planned lead time unless a run says otherwise.
- **Stock versus service.** Fewer lost sales come from holding more stock (+23% on average). The method does not decide that trade-off; the manager does, product by product, and the cover days setting moves it either way.
- **Small groups.** Each demand pattern has only 4 to 8 products, so differences between patterns show direction, not a precise size.
- **Settings are judgment calls.** The 4-week window, 30 days of cover and 60-day excess limit were set before the results and not tuned on them; the changed-setting check shows how much each matters.
- **One dataset.** Every result comes from one synthetic dataset (seed 1141). The comparisons have not been repeated on other seeds, so the size of the differences could change with another draw of the data.
- **Not compared at matched stock.** The replay gain comes with about 23% more average stock. The store rule was not run at the same average stock, so part of the gain may come from holding more stock rather than from better timing.
- **Changing demand.** The replay uses the sales that actually happened, so it cannot show how the rules would respond to a demand shift that the data does not contain. The seasonal failure case is the closest test in this evaluation.
- **Next test.** Before the 75% figure is used for any real store, repeat this comparison on a later period or on permitted real data.
- **Next steps, not yet done.** Repeat the demand and replay comparisons on several seeds, and compare the data-driven rule with the store rule at matched average stock. Both would show how much of the result depends on this dataset and on the extra stock.

## Interpretation

- **Main result:** the simple rule identifies products likely to need reordering, including 3 the store rule misses. It also shows when an MOQ would leave excess stock (3 of 12), and in replay it cuts lost sales by about 75% for about 23% more stock.
- **Strength of the evidence:** the direction holds across every setting tested, including late deliveries. It is evidence about the method on synthetic data with known patterns, not a measured result for a real store.
- **Where it breaks:** seasonal products at the turn of a season, and any lead time that is longer than planned. The demand estimate can only follow what it has already seen, and the rule has no buffer for late deliveries.

## Functional requirements

All 15 functional requirements in `Christian-functional-requirements.md` are tested by `python src/check_requirements.py`; the latest results are in `evidence/functional_requirements_check.txt`.