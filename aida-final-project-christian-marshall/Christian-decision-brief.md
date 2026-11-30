# Decision brief

**For:** store manager or purchasing manager · **From:** Christian Marshall · AIDA 1141 final project

## Finding

A simple rule finds products that need reordering earlier than the store's current rule does. It uses each product's sales from the last 4 weeks and its supplier lead time. It also shows when a supplier's MOQ would leave the store with too much stock.

- **Flagged:** 12 of 25 products need reordering now. The current rule ("reorder when below minimum") catches only 9. The other 3 are above their minimum but will run out before a delivery arrives.
- **Excess risk:** for 3 of the 12, ordering the MOQ would leave 84 to 153 days of stock.
- **Replay of the last 84 days:** the rule lost 232 units of sales against 947 for the current rule (about 75% fewer), with 59 orders against 87. The cost is about 23% more stock on the shelves on average.

## Recommendation

1. **Use the flagged list as a review list, not an order list.** Check each flagged product before placing an order.
2. **Order at least the suggested quantity** for products marked *Order more than MOQ*. The current rule would order only the MOQ and run short again soon.
3. **Talk to the supplier before ordering** products marked *MOQ likely creates excess*: Hand Soap, Ice Pack Cooler and Kettle Chips. Options are a smaller MOQ, a shared order, or accepting the extra stock on purpose.
4. **Decide the stockout vs stock trade-off per product.** Fewer lost sales costs more shelf space and cash. The 30-day cover can be lowered to hold less.

## Uncertainty

- **Lead times.** The rule has no safety stock, so it depends on lead times being right. With every delivery 3 days late, it lost 980 units in the replay; the store rule lost 1,932 under the same delay.

- **Synthetic data.** The results come from synthetic data. They show how the method behaves, not what a real store would save. The 75% figure should not be expected in a real store without testing.
- **Settings.** The result holds across every setting tested, so it does not depend on one lucky choice. The size of the gain does depend on settings: a 2-week sales window lost 171 units in the replay, and an 8-week window lost 364.

## When to pause, reject or revise the result

| Situation | What to do |
|---|---|
| Seasonal product near the end of its season | **Do not trust the quantity.** Recent sales overestimate demand (Ice Pack Cooler: estimated 13.9 a day, actual 5.9). Use last year's sales or judgment |
| Promotion, price change or event coming up | Revise by hand. The rule only sees past sales |
| Product has less than 4 weeks of sales history | Pause. The average is unreliable |
| Lead time has changed or a supplier is late | Update the lead time first, then rerun. If every delivery came 3 days late, lost sales in the replay rose from 232 to 980, so use realistic lead times, not best cases |
| Suggested quantity looks far off what the store usually orders | Check the inputs (stock count, sales total) before ordering |
| Real store data is used for the first time | Rerun the evaluation on that data before relying on it |
