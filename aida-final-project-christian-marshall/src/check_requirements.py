"""Functional requirements check: runs a test for each requirement FR-01 to FR-15 and records
the expected result, the actual result and the status.

Run from the project folder (the repository root), after `python src/reorder_analysis.py`:
    python src/check_requirements.py

Writes evidence/functional_requirements_check.txt and evidence/tables/functional_requirements_check.csv.
The register in Christian-functional-requirements.md is filled in from this output.
FR-15 (the checker page) needs Node.js to run automatically; without it, the row says so.
"""

import copy
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import generate_synthetic_data as gen  # noqa: E402
import reorder_analysis as ra  # noqa: E402

RESULTS = []


def record(fr_id, requirement, test, expected, check):
    """Run one check. `check` returns (passed, actual text)."""
    try:
        passed, actual = check()
        status = "In progress" if passed is None else ("Complete" if passed else "Not completed")
    except Exception as exc:  # a crash is a failed requirement, not a crashed script
        passed, actual, status = False, f"error: {exc}", "Not completed"
    RESULTS.append({"id": fr_id, "requirement": requirement, "test": test,
                    "expected": expected, "actual": actual, "status": status})


def main():
    products = ra.load_products(ra.DATA_DIR / "products.csv")
    series, dates = ra.load_sales(ra.DATA_DIR / "daily_sales.csv")
    raw_products = ra.read_raw(ra.DATA_DIR / "products.csv")
    raw_sales = ra.read_raw(ra.DATA_DIR / "daily_sales.csv")
    by_id = {p["product_id"]: p for p in products}
    recs = {r["product_id"]: r for r in ra.run_recommendations(products, series)}

    record("FR-01", "Load the product and daily sales files and report what was loaded.",
           "Load data/products.csv and data/daily_sales.csv.",
           "25 products; 4,550 sales rows; 182 days from 2026-03-01 to 2026-08-29.",
           lambda: (len(products) == 25 and len(raw_sales) == 4550 and len(dates) == 182
                    and str(dates[0]) == "2026-03-01" and str(dates[-1]) == "2026-08-29",
                    f"{len(products)} products; {len(raw_sales):,} sales rows; {len(dates)} days from {dates[0]} to {dates[-1]}."))

    def fr02():
        clean = [c for c in ra.check_data(raw_products, raw_sales) if c["result"] == "problem"]
        # Run the whole analysis on a temporary copy of the data with one sales value blanked.
        tmp = Path(tempfile.mkdtemp())
        old = (ra.DATA_DIR, ra.TABLES_DIR, ra.FIGURES_DIR)
        try:
            shutil.copy(ra.DATA_DIR / "products.csv", tmp / "products.csv")
            broken = copy.deepcopy(raw_sales)
            broken[3]["units_sold"] = ""
            gen.write_csv(tmp / "daily_sales.csv", broken)
            ra.DATA_DIR, ra.TABLES_DIR, ra.FIGURES_DIR = tmp, tmp / "tables", tmp / "figures"
            stopped, message = False, ""
            import contextlib, io
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    ra.main()
                except SystemExit as exc:
                    stopped, message = True, str(exc).strip().splitlines()[0]
            analysed = (tmp / "tables" / "reorder_recommendations.csv").exists()
        finally:
            ra.DATA_DIR, ra.TABLES_DIR, ra.FIGURES_DIR = old
            shutil.rmtree(tmp)
        return (not clean and stopped and not analysed,
                f"Real files: {len(clean)} problems. Copy with one blank: run stopped = {stopped} ('{message}'); recommendations written = {analysed}.")
    record("FR-02", "Detect blank, invalid or missing data and stop instead of filling gaps with 0.",
           "Run the data check on the real files, then run the whole analysis on a copy with one sales value blanked.",
           "Real files: no problems. Blanked copy: the run stops with a message and writes no recommendations.", fr02)

    def fr03():
        eda = {r["product_id"]: r for r in ra.explore(products, series, dates)}
        p004 = eda["P004"]
        return (len(eda) == 25 and "mostly zero-sales days" in p004["unusual"],
                f"{len(eda)} product summaries; P004 Iced Tea 6pk: {p004['zero_sales_days_pct']}% zero-sales days, flagged '{p004['unusual']}'.")
    record("FR-03", "Summarise each product's sales and flag unusual cases before the method is applied.",
           "Run the exploratory summary; look at an intermittent product (P004).",
           "One summary per product (25); P004 flagged as mostly zero-sales days.", fr03)

    def fr04():
        manual = sum(series["P018"][-28:]) / 28
        calc = ra.estimate_daily_demand(series["P018"])
        return (abs(manual - calc) < 1e-9, f"P018 Hand Soap: {sum(series['P018'][-28:])} ÷ 28 = {manual:.2f}; script = {calc:.2f}.")
    record("FR-04", "Calculate average daily sales from the last 4 weeks.",
           "Compare the script's figure for Hand Soap (P018) with a hand calculation from the raw data.",
           "191 ÷ 28 = 6.82 units/day, matching the script.", fr04)

    def fr05():
        flagged = sorted(pid for pid, r in recs.items() if r["needs_reorder"])
        return (len(flagged) == 12 and recs["P018"]["needs_reorder"] and not recs["P018"]["below_min_stock"]
                and not recs["P008"]["needs_reorder"],
                f"{len(flagged)} of 25 flagged. P018 Hand Soap flagged (stock 60, not below minimum 60, reorder point {recs['P018']['reorder_point']}). P008 Granola Bars not flagged ({recs['P008']['days_of_stock_left']} days of stock).")
    record("FR-05", "Flag products that need reordering (stock at or below lead-time demand or the minimum).",
           "Run the recommendations; check a product above its minimum that will run out (P018) and a well-stocked one (P008).",
           "12 of 25 flagged; P018 flagged although not below its minimum; P008 not flagged.", fr05)

    def fr06():
        p18, p10 = recs["P018"], recs["P010"]
        all_ok = all(r["suggested_order_qty"] >= r["moq"] for r in recs.values() if r["needs_reorder"])
        return (p18["needed_qty"] == 186 and p18["suggested_order_qty"] == 900 and p10["suggested_order_qty"] == 377 and all_ok,
                f"P018: needed {p18['needed_qty']}, order {p18['suggested_order_qty']} (MOQ {p18['moq']}). P010: order {p10['suggested_order_qty']} (MOQ {p10['moq']}). Every order ≥ its MOQ: {all_ok}.")
    record("FR-06", "Calculate a suggested order that covers the lead time plus 30 days and is never below the MOQ.",
           "Check Hand Soap (needs less than its MOQ) and Rice Crackers (needs more than its MOQ).",
           "P018 needs 186, orders the MOQ of 900; P010 orders 377 (above MOQ 72); every order ≥ its MOQ.", fr06)

    def fr07():
        got = {pid: recs[pid]["moq_assessment"] for pid in ("P002", "P010", "P018")}
        return (got == {"P002": "MOQ is enough", "P010": "Order more than MOQ", "P018": "MOQ likely creates excess"},
                f"P002: {got['P002']}; P010: {got['P010']}; P018: {got['P018']} ({recs['P018']['days_cover_after_order']} days of cover).")
    record("FR-07", "Label each order: MOQ is enough, order more than MOQ, or MOQ likely creates excess (over 60 days).",
           "Check one product of each kind.",
           "P002 'MOQ is enough'; P010 'Order more than MOQ'; P018 'MOQ likely creates excess' (about 141 days).", fr07)

    def fr08():
        store = [p["product_id"] for p in products if p["stock_on_hand"] < p["min_stock_level"]]
        # Known case: stock 6, minimum 5, MOQ 50, lead time 2 days, sells 5 a day for 6 days.
        # One MOQ order of 50 arrives on day 2, so the end stock is 6 - 5 - 1 + 50 - 4 * 5 = 30.
        test_p = dict(by_id["P010"], min_stock_level=5, moq=50, lead_time_days=2)
        r = ra.simulate_policy(test_p, [0] * 30 + [5] * 6, 30, 6, "baseline")
        return (len(store) == 9 and r["orders_placed"] == 1 and r["ending_stock"] == 30,
                f"Store rule flags {len(store)} products (stock below minimum). Known case: {r['orders_placed']} order, end stock {r['ending_stock']} (expected 30, so the order was exactly the MOQ of 50).")
    record("FR-08", "Apply the store's current rule (below minimum → order the MOQ) to the same products as a baseline.",
           "Count products below their minimum; replay a small known case under the store rule.",
           "9 products flagged; in the known case one order of exactly the MOQ (50) arrives, leaving 30 in stock.", fr08)

    def fr09():
        val = ra.run_demand_validation(products, series)
        maes = {k: ra.mean_absolute_error((r[k], r["actual_daily_holdout"]) for r in val)
                for k in ("full_history_baseline", "recent_window_estimate", "trend_model_estimate")}
        # leakage check: changing the held-back weeks must not change any estimate
        changed = {pid: h[:-28] + [999] * 28 for pid, h in series.items()}
        val2 = ra.run_demand_validation(products, changed)
        same = all(a["recent_window_estimate"] == b["recent_window_estimate"] and a["trend_model_estimate"] == b["trend_model_estimate"]
                   for a, b in zip(val, val2))
        return (len(val) == 25 and same,
                f"MAE on last 28 days, 25 products: baseline {maes['full_history_baseline']:.2f}, 4-week average {maes['recent_window_estimate']:.2f}, regression {maes['trend_model_estimate']:.2f}. Estimates unchanged when held-back weeks are altered: {same}.")
    record("FR-09", "Compare demand estimates (baseline, 4-week average, regression) on held-back sales using MAE.",
           "Run the demand check; then change the held-back weeks to 999 and confirm no estimate changes (no leakage).",
           "Three MAEs on the same 25 products; estimates use only sales before the cutoff.", fr09)

    def fr10():
        bt = ra.run_policy_backtest(products, series)
        b = sum(r["baseline_units_short"] for r in bt)
        d = sum(r["data_units_short"] for r in bt)
        bs = sum(r["baseline_avg_stock"] for r in bt)
        ds = sum(r["data_avg_stock"] for r in bt)
        return (d < b, f"Lost sales: store rule {b}, data-driven {d}. Average stock: store rule {bs:,.0f}, data-driven {ds:,.0f}.")
    record("FR-10", "Replay the last 84 days under both rules and report lost sales and stock held.",
           "Run the replay from the same starting stock for both rules.",
           "Both rules reported; the data-driven rule loses fewer sales and the extra stock it holds is shown.", fr10)

    def fr11():
        sens = ra.run_sensitivity(products, series)
        runs = [r for r in sens if not r["run"].startswith("Store")]
        flagged = {r["flagged_for_reorder"] for r in runs}
        two = next(r for r in runs if r["run"] == "Sales window 2 weeks")
        on_time = [r for r in runs if "DELIVERY" not in r["changed_setting"]]
        fair = len({r["store_rule_units_short_same_conditions"] for r in on_time}) == 1
        late = next(r for r in runs if r["run"] == "Deliveries 3 days late")
        return (len(runs) == 8 and all(r["changed_setting"].count("=") <= 1 for r in runs) and fair,
                f"{len(runs)} runs (default + 7 single changes). Flagged count in every run: {sorted(flagged)}. Store rule identical in every on-time run: {fair}. "
                f"2-week window: {two['replay_units_short']} lost vs {runs[0]['replay_units_short']} default. Deliveries 3 days late: {late['replay_units_short']} lost vs store rule {late['store_rule_units_short_same_conditions']}.")
    record("FR-11", "Rerun the recommendations and replay with one setting changed at a time and report what changes.",
           "Run the changed-setting check (sales window, cover days, excess limit, late deliveries).",
           "Default plus 7 runs, each changing one setting, all from the same starting stock (store rule unchanged except when deliveries are late).", fr11)

    def fr12():
        val = ra.run_demand_validation(products, series)
        seas = [r for r in val if r["demand_pattern"] == "seasonal_summer"]
        m4 = ra.mean_absolute_error((r["recent_window_estimate"], r["actual_daily_holdout"]) for r in seas)
        mb = ra.mean_absolute_error((r["full_history_baseline"], r["actual_daily_holdout"]) for r in seas)
        ice = next(r for r in val if r["product_id"] == "P025")
        return (m4 > mb, f"Seasonal products: 4-week average MAE {m4:.2f} vs baseline {mb:.2f}. P025 Ice Pack Cooler: estimated {ice['recent_window_estimate']}, actual {ice['actual_daily_holdout']} units/day.")
    record("FR-12", "Report estimate error by demand pattern so a failure case can be identified.",
           "Compare errors for seasonal products.",
           "A failure case is visible: seasonal products have higher 4-week-average error than the baseline.", fr12)

    def fr13():
        a, b = gen.build_dataset(), gen.build_dataset()
        tmp = Path(tempfile.mkdtemp())
        try:
            gen.write_csv(tmp / "products.csv", a[0]); gen.write_csv(tmp / "daily_sales.csv", a[1])
            same_disk = all(hashlib.sha256((tmp / f).read_bytes()).digest() == hashlib.sha256((ra.DATA_DIR / f).read_bytes()).digest()
                            for f in ("products.csv", "daily_sales.csv"))
        finally:
            shutil.rmtree(tmp)
        return (a == b and same_disk, f"Two generations identical: {a == b}. Regenerated files identical to data/: {same_disk}.")
    record("FR-13", "Generate the same synthetic dataset every time from the fixed seed (1141).",
           "Generate the data twice and compare with each other and with the files in data/.",
           "Both generations identical, and identical to data/.", fr13)

    def fr14():
        tables = sorted(f.name for f in ra.TABLES_DIR.glob("*.csv") if f.name != "functional_requirements_check.csv")
        figures = sorted(f.name for f in ra.FIGURES_DIR.glob("*.png"))
        return (len(tables) >= 6 and len(figures) >= 6, f"{len(tables)} tables and {len(figures)} figures in evidence/.")
    record("FR-14", "Save the results as tables and figures in evidence/ for inspection.",
           "After `python src/reorder_analysis.py`, list evidence/tables and evidence/figures.",
           "6 tables and 6 figures present.", fr14)

    def fr15():
        node = shutil.which("node")
        if not node:
            return (None, "Not run automatically here: Node.js is not installed. Manual check: open app/reorder-checker.html, press Load examples, and compare each row with evidence/tables/reorder_recommendations.csv.")
        html = (ROOT / "app" / "reorder-checker.html").read_text(encoding="utf-8")
        js = html.split("<script>")[1].split("</script>")[0]
        rule = js[js.index("const WINDOW_DAYS"):js.index("// ---------- page")]
        inputs = [{"id": p["product_id"], "name": p["product_name"], "stock": p["stock_on_hand"], "min": p["min_stock_level"],
                   "moq": p["moq"], "lead": p["lead_time_days"], "sold": sum(series[p["product_id"]][-28:])} for p in products]
        prog = rule + "\nconst inputs = " + json.dumps(inputs) + ";\nconsole.log(JSON.stringify(inputs.map(p => { const r = evaluate(p); return [p.id, r.reorder, r.order, r.check]; })));"
        out = json.loads(subprocess.run([node, "-e", prog], capture_output=True, text=True, check=True).stdout)
        mism = []
        for pid, reorder, order, check in out:
            r = recs[pid]
            label = r["moq_assessment"]
            if reorder != r["needs_reorder"] or order != r["suggested_order_qty"] or check != label:
                mism.append(pid)
        return (not mism, f"Page rule run on all {len(out)} products with Node.js: {len(out) - len(mism)} match the script on reorder, quantity and MOQ label; mismatches: {mism or 'none'}.")
    record("FR-15", "Give the same reorder results on the checker page as the analysis script, for products entered by hand.",
           "Run the page's rule on all 25 products and compare with the script's recommendations.",
           "All 25 products match on reorder decision, suggested order and MOQ label.", fr15)

    # Output
    out_dir = ROOT / "evidence"
    ra.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(ra.TABLES_DIR / "functional_requirements_check.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(RESULTS[0].keys()))
        w.writeheader(); w.writerows(RESULTS)
    lines = [f"Functional requirements check, run {date.today().isoformat()}", ""]
    for r in RESULTS:
        lines += [f"{r['id']}  {r['status'].upper()}", f"  Requirement: {r['requirement']}", f"  Test:        {r['test']}",
                  f"  Expected:    {r['expected']}", f"  Actual:      {r['actual']}", ""]
    done = sum(r["status"] == "Complete" for r in RESULTS)
    lines.append(f"{done} of {len(RESULTS)} requirements complete.")
    (out_dir / "functional_requirements_check.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
