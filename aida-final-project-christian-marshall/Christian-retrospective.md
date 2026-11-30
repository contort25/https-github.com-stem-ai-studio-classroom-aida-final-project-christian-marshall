## What I learned

- **A simple method can be the right choice even when ML scores better.** The scikit-learn regression model had the lowest error overall (1.32 vs 1.55), but it was worse on steady and intermittent products. Choosing the simpler method was a decision I had to justify, not a default.
- **Looking at results by group shows more than one overall number.** The overall MAE hid that the 4-week average fails badly on seasonal products (4.11 against 1.54 for the baseline).
- **Changing one setting at a time shows what actually drives the result.** The sales window mattered most. The excess limit only changed labels.
- **Not tuning on the data used to judge.** The 2-week window looked best, but switching to it would have meant tuning on the same data I was using to judge the method.

## One challenge and my response

**Challenge:** the first version of the method and the checker page did more than my proposal outlined. It had safety stock, a service-level setting, a review period, CSV import and export, and a settings panel. It was harder to explain and harder for a manager to use.

**Response:** I went back to my proposal's outline and asked for only what it described. That meant the proposal's inputs plus lead time, one simple rule, one results table and dropdowns for names. I then updated the script so it used the same simpler rule as the page, and recorded the change in my plan. The results changed (lost sales in the replay went from 104 to 232 units without safety stock), and I reported the new numbers instead of keeping the better-looking old ones.

## What I would do next

- Test the 2-week sales window on a second synthetic dataset, or on real data with permission.
- Try a seasonal estimate (same period last year) once there is a full year of history.
- Check a few flagged products with someone who orders stock for a real store.
