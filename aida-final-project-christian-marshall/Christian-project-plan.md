# Project plan: Retail Inventory Reordering and MOQ Analysis

AIDA 1141 Final Professional Project · Christian Marshall · last updated 2026-11-30

Enrolled course: **AIDA 1141** only. Course contribution map: [Christian-course-contribution-map.md](Christian-course-contribution-map.md).

## 1. Problem and user

**Current situation.** A retail store reorders using a fixed rule: when a product drops below its minimum stock level, order the supplier's minimum order quantity (MOQ). The rule ignores how fast each product is selling and how long a delivery takes. Fast sellers can run out before the next delivery while still above their minimum. For some products the supplier's MOQ is months of stock, which ties up cash and space.

**Intended user and decision.**

| Role | Who | What they do with the result |
|---|---|---|
| Intended user | Store or inventory/purchasing staff | Run the analysis or the checker page and review the flagged products |
| Decision owner | Store manager or purchasing manager | Decides which products to reorder, how many, and whether to accept the supplier's MOQ or negotiate |
| Action | A reviewed purchase order | Placed by the manager. The project never places orders |

**Question (from the approved proposal, unchanged).** Using approved historical inventory and sales data, can we identify retail products that are likely to require reordering and determine whether a minimum order quantity is appropriate for meeting expected demand while avoiding unnecessary excess stock?

## 2. Proposed solution

A Python analysis (`src/reorder_analysis.py`) that:
1. checks the data, and summarises it, before the method is applied;
2. flags products that need reordering and suggests a quantity;
3. checks each order against the supplier's MOQ (enough, more needed, or likely excess);
4. shows the store rule's decision next to each suggestion;
5. evaluates the demand estimate and the rule against the store rule, with a changed-setting check and a named failure case.

A small browser page (`app/reorder-checker.html`) applies the same rule to products entered by hand, so a manager can try it. It is an inspectable demo, not an inventory system.

## 3. Data and permission

Synthetic data generated for this project by `src/generate_synthetic_data.py` (fixed seed 1141): 25 products, 5 categories, 5 suppliers, 182 days of daily sales. It describes no real store, supplier or customer. No API or database is used. Details, fields and limits are in [Christian-data-sources.md](Christian-data-sources.md). The instructor confirmed (2026-11-23 review) that the data, lead-time input and method can be refined without another scope approval, provided they are explained.

## 4. Scope and exclusions

**Included:** the 25 products and 182 days above; one store; the product as the unit of analysis; inputs of stock on hand, minimum stock level, MOQ, supplier lead time and sales history.

| Excluded | Reason |
|---|---|
| Automatic ordering, supplier communication, payments, deliveries | The manager owns the decision; an automatic order from a simulated rule would be unsafe |
| A full inventory or purchasing system | Not needed to answer the question, and not achievable in the time available |
| Seasonal forecasting (same period last year) | Six months of data cannot show a full season; named as a failure case instead |
| Safety stock and service-level settings | Tried in the first version; removed to keep the rule explainable and matching the proposal (see Changes) |
| Real store, customer or supplier data | Not permitted; synthetic data only |
| Case-pack multiples and price breaks | Not in the data; MOQ is treated as a minimum only |

## 5. Success criterion

The result is useful to the manager if all three hold, checked in [Christian-evaluation.md](Christian-evaluation.md):

1. **Better demand estimates than the baseline.** The demand estimate used for recommendations has a lower MAE than the full-history average on held-back sales.
2. **Fewer stockouts than the store's current rule.** In a replay of recent sales from the same starting stock, the data-driven rule loses fewer sales than the store rule.
3. **The cost is visible and traceable.** The extra stock needed for (2) is reported, and any recommendation can be traced to its numbers (shown for Hand Soap in [Christian-demo-plan.md](Christian-demo-plan.md)).

These measures were written down on 2026-11-02, after the first results. The proposal named the evidence (predicted vs actual demand, forecast error, comparison with a baseline) but not a pass mark.

## 6. Alternatives considered

| Option | What it would do | Decision and reason |
|---|---|---|
| Store rule only (baseline) | Reorder below the minimum; always order the MOQ | Kept as the **baseline**. It is what the store does now |
| **4-week average rule (selected)** | Average daily sales from the last 4 weeks, compared with lead-time demand; order for lead time + 30 days, at least the MOQ | **Selected.** A manager can check it by hand, it uses only data the store has, and it beats the baseline on error and lost sales |
| scikit-learn linear regression for demand | Fit a trend to the last 8 weeks per product | **Evaluated, not used for recommendations.** Lowest error overall (1.32) but worse on steady and intermittent products; kept as evidence of where the average falls short |
| Rule with safety stock and service level | Extra buffer based on sales variability | **Tried, then removed.** Fewer stockouts, but harder to explain and beyond the proposal outline |
| Full forecasting model (seasonal) | Model weekly and yearly seasonality | **Excluded.** Needs more than six months of history |
| Checker page only | A web tool without the analysis | **Rejected.** The evidence comes from the script; the page is a demo of the same rule |

## 7. Method and why it fits

**The rule.**
1. Average daily sales = units sold in the last 4 weeks ÷ 28.
2. Reorder when stock on hand is at or below average × lead time, or at or below the minimum stock level if that is higher.
3. Suggested order = enough for the lead time plus 30 days (never below the minimum), and never less than the MOQ.
4. MOQ check: *more than MOQ* if the need is larger; *likely excess* if ordering the MOQ leaves more than 60 days of stock; otherwise *MOQ is enough*.

**Why it fits the decision.** The manager's decision is per product, made now, and needs to be checked by a person. A rule based on recent sales and lead time answers "will this run out before a delivery arrives?" directly, in units the manager already uses (days of stock). Comparing by days of stock rather than raw stock is the "pressure, not volume" idea from Lab 7.

**How well it fits each demand pattern** (MAE in units/day on the held-back last 4 weeks; see the evaluation):

| Pattern (n) | What the data looks like | 4-week average | Regression | Baseline | Fit of the selected method |
|---|---|---|---|---|---|
| Steady (8) | Flat; about 0% change from first to last 4 weeks | 0.29 | 0.55 | **0.20** | **Good.** Error is small whichever estimate is used |
| Trending up (4) | Sales up about 115% over six months | 1.85 | **1.04** | 3.89 | **Acceptable, but lags.** Far better than the baseline; the regression follows the trend more closely, so a fast-rising product deserves a manual look |
| Trending down (4) | Sales down about 54% | 0.78 | **0.40** | 2.36 | **Acceptable, but lags.** Slightly overestimates; risk is modest overstock |
| Intermittent (4) | About 80% of days have zero sales, then a batch | **1.38** | 2.00 | 1.51 | **Weak.** Best of the three, but a single batch can swing the average; review before ordering |
| Seasonal (5) | Summer peak in late June to July | 4.11 | 2.97 | **1.54** | **Poor at the end of a season.** Recent sales overestimate falling demand; do not trust the quantity near season end |

## 8. Lead time: assumptions and what happens if they are wrong

- **Where the numbers come from.** One lead time per supplier, fixed in the synthetic data: Snacks 4 days, Beverages 5, Personal Care 6, Household 7, Seasonal 10. In a real store these would come from the supplier or recent delivery records.
- **Assumptions.** The lead time is known, the same for every order, and every delivery arrives complete on that day. One order is outstanding at a time.
- **Why it matters.** The reorder point is average daily sales × lead time, so each extra day of lead time adds one day of sales to the reorder point. If the real lead time is longer than the planned one, the order is placed too late.
- **Tested.** In the changed-setting check, every delivery arrives 3 days late: lost sales rise from 232 to 980. The store rule under the same delay loses 1,932, so the data-driven rule still loses about half as much, but the rule has no buffer for late deliveries.
- **What the manager should do.** Use the longest lead time a supplier realistically delivers in, not the best case. Recheck after any late delivery.

## 9. Functional requirements

Fifteen testable requirements, with tests, expected and actual results, status and evidence, are in [Christian-functional-requirements.md](Christian-functional-requirements.md). They are checked by `python src/check_requirements.py`.

## 10. Risks, assumptions and dependencies

| Item | Type | Response |
|---|---|---|
| Synthetic data may not reflect a real store | Risk | Stated in every results document; real data only with permission |
| Lead times longer than planned | Risk | Tested (3 days late); manager uses realistic lead times |
| Seasonal and intermittent products | Risk | Named failure cases; human review before ordering |
| Missing or broken data read as zero sales | Risk | Data check stops the run instead of filling gaps |
| Python 3.10+, scikit-learn, numpy, matplotlib | Dependency | Listed in `requirements.txt` |
| Settings (4 weeks, 30 days, 60 days) | Assumption | Fixed before results; changed-setting check shows their effect |

## 11. Sequence

1. Create permitted (synthetic) data and document it. Done.
2. Check and explore the data. Done.
3. Build the rule, baseline and checker page. Done.
4. Test and evaluate: demand check, replay, changed settings, failure case, functional requirements. Done.
5. Document results, recommendation and responsible use. Done.
6. Respond to instructor feedback (2026-11-23), peer reviews, and practise the demonstration. In progress.

## 12. Course connections

| Lab | What it did | How this project uses it |
|---|---|---|
| Lab 2, campus bookstore restock (Week 5) | Predicted which bookstore items needed restocking and how many, with scikit-learn (decision tree and linear regression) | Same restocking problem, "does it need reordering?" and "how much?", with the supplier MOQ added; scikit-learn `LinearRegression` again, to estimate demand |
| Lab 3, event setup time model (Week 6) | Trained and validated a regression model, measured MAE, wrote a decision note | Demand estimates checked on held-back data with MAE, always against a baseline; results written up for a manager in `Christian-decision-brief.md` |
| Lab 5, rental fleet maintenance triage (Week 9) | Compared a threshold rule with a "top six" rule on cost, chose settings on validation data only, ran a sensitivity check, flagged an unseen class, saved tests and run output as evidence | Data-driven rule compared with the store rule on trade-offs; changed-setting check; defaults not tuned on the evaluation results; seasonal products as the named failure case; unit tests and saved run output in `evidence/` |
| Lab 7, recreation demand | Checked records, missing values and capacity before analysing; did not fill missing values with 0; set a rule for zero capacity; compared locations by pressure (requests per place), not raw counts | A data check runs first and stops on blanks or missing sales days instead of filling them with 0; products with no recent sales get no invented rate. The rule ranks by days of stock left (stock ÷ daily sales), a pressure measure, where the store rule looks only at raw stock against a fixed minimum |

## 13. Changes made

| Date | Change | Reason |
|---|---|---|
| 2026-11-02 | Chose synthetic data and wrote a generator with five demand patterns | No real store data is permitted; the patterns test where the method fails |
| 2026-11-02 | First version used safety stock, a review period and a settings panel | First working analysis |
| 2026-11-02 | Simplified to the 4-week average rule; removed safety stock and extra settings; added lead time as an input | Match the proposal outline. Without lead time the analysis cannot tell whether stock runs out before a delivery |
| 2026-11-02 | Added the scikit-learn regression model to the demand check | Answer the "estimate future demand" part of the question and test whether ML is needed |
| 2026-11-02 | Added the changed-setting check, figures, and the files the final brief requires | Final brief (FP-FINAL) |
| 2026-11-16 | Added a data check that runs before the analysis and stops on bad or missing data | Lab 7: check the data first and never fill missing values with 0 |
| 2026-11-23 | Added an exploratory summary and figure; a late-delivery run in the changed-setting check; a functional requirements register and check script (15 requirements); the course contribution map; renamed documents to the required `Christian-` names; rewrote this plan with alternatives, method fit per pattern and lead-time assumptions | Instructor review on 2026-11-23 and the Final Professional Project requirements |
| 2026-11-23 | Corrected the changed-setting check: the replay's starting stock had depended on the sales window being tested. 2-week window corrected from 73 to 171 lost; 8-week from 347 to 364. Conclusion unchanged; a test now prevents this | Found while adding the late-delivery run |
| 2026-11-30 | Final checks and cleaning up files. Making sure the project matches the rubric and preparing for peer review today |
| 2026-12-01 | Have received feedback from peer review. Have begun to make the amendments needed |
