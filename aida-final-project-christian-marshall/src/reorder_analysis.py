"""AIDA 1141 Final Project: Retail Inventory Reordering and MOQ Analysis.

Research question (approved proposal):
    Using approved historical inventory and sales data, can we identify retail products that
    are likely to require reordering and determine whether a minimum order quantity is
    appropriate for meeting expected demand while avoiding unnecessary excess stock?

What this script does:
    1. Recommendations: average daily sales = units sold in the last 4 weeks / 28. A product needs
       reordering when its stock is at or below the sales expected during the lead time (or its
       minimum stock level, if higher). The order covers the lead time plus 30 days and is checked
       against the supplier MOQ: MOQ is enough, order more than MOQ, or MOQ likely creates excess.
    2. Demand check: estimates demand before a cutoff date and compares three estimates with the
       sales that actually happened in the last 28 days (MAE): the 4-week average used above, a
       scikit-learn LinearRegression trend model, and a simple full-history baseline.
    3. Policy comparison: replays the last 84 days with the store's current rule
       ("below minimum stock -> order the MOQ") and with the data-driven rule, and compares
       stockouts and leftover stock.

The output supports a manager's review. It does not place orders.

    0. Data check: before any analysis, checks the raw files for blanks, negative or non-numeric
       values, duplicates, missing sales days and products with no recent sales, and stops if it
       finds a problem instead of filling gaps with 0 (the habit from Lab 7).
    0b. Exploratory summary: per-product sales summaries (average, spread, zero-sales days, change
       from the first to the last 4 weeks, weekend lift, days of stock on hand) and a figure of
       weekly sales by demand pattern, to understand the data before the method is applied.
    4. Changed-setting check: reruns 1 and 3 with one setting changed at a time and records
       what moves.
    5. Figures: writes the charts used in Christian-evaluation.md to evidence/figures/.

Run from the project folder (the repository root):
    pip install -r requirements.txt
    python src/generate_synthetic_data.py   (only needed if the CSVs in data/ are missing)
    python src/reorder_analysis.py
"""

import csv
import math
import statistics
from collections import defaultdict
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import numpy as np
from sklearn.linear_model import LinearRegression

BASE_DIR = Path(__file__).resolve().parent.parent   # the project folder
DATA_DIR = BASE_DIR / "data"
TABLES_DIR = BASE_DIR / "evidence" / "tables"
FIGURES_DIR = BASE_DIR / "evidence" / "figures"

# Settings. Change one at a time and rerun to see how sensitive the results are.
RECENT_WINDOW_DAYS = 28      # days of recent sales used to estimate average daily sales (4 weeks)
HOLDOUT_DAYS = 28            # last days of history kept back to check the estimate
COVER_DAYS = 30              # an order should cover the lead time plus this many days
EXCESS_COVER_DAYS = 60      # stock covering more days than this after an order counts as likely excess
BACKTEST_DAYS = 84           # days replayed in the policy comparison (about three months)
START_COVER_DAYS = 14        # assumed starting stock for the replay, in days of recent demand
START_ESTIMATE_DAYS = 28     # days used to size that starting stock; fixed so every changed-setting run starts the same
TREND_FIT_DAYS = 56          # days of recent sales the regression trend model is trained on (8 weeks)
DELIVERY_DELAY_DAYS = 0      # replay only: days each delivery arrives AFTER the planned lead time (0 = on time)

# Changed-setting check: each run changes ONE setting from the defaults above.
SENSITIVITY_RUNS = [
    ("Default settings", {}),
    ("Sales window 2 weeks", {"RECENT_WINDOW_DAYS": 14}),
    ("Sales window 8 weeks", {"RECENT_WINDOW_DAYS": 56}),
    ("Cover lead time + 14 days", {"COVER_DAYS": 14}),
    ("Cover lead time + 45 days", {"COVER_DAYS": 45}),
    ("Excess limit 45 days", {"EXCESS_COVER_DAYS": 45}),
    ("Excess limit 90 days", {"EXCESS_COVER_DAYS": 90}),
    ("Deliveries 3 days late", {"DELIVERY_DELAY_DAYS": 3}),
]


@contextmanager
def settings(**overrides):
    """Temporarily change module settings, e.g. `with settings(COVER_DAYS=14): ...`."""
    g = globals()
    old = {k: g[k] for k in overrides}
    g.update(overrides)
    try:
        yield
    finally:
        g.update(old)


# ---------------------------------------------------------------- loading

def read_raw(path):
    """Read a CSV as a list of dicts of strings, with nothing converted or filled in."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def check_data(product_rows, sales_rows, window_days=None):
    """Check the raw data before analysis. Returns rows of {check, result, detail}.

    result is "pass", "problem" (the run must stop) or "note" (handled, but worth knowing).
    Nothing is filled in or corrected here: a blank stays a problem, because treating an
    unknown value as 0 would make a product look like it sold nothing (Lab 7).
    """
    window_days = window_days or RECENT_WINDOW_DAYS
    rows = []

    def add(check, problems, ok_detail, result_if_found="problem"):
        if problems:
            shown = "; ".join(problems[:5]) + (f"; and {len(problems) - 5} more" if len(problems) > 5 else "")
            rows.append({"check": check, "result": result_if_found, "detail": shown})
        else:
            rows.append({"check": check, "result": "pass", "detail": ok_detail})

    product_fields = ["product_id", "product_name", "category", "supplier", "stock_on_hand",
                      "min_stock_level", "moq", "lead_time_days", "unit_cost"]
    number_fields = ["stock_on_hand", "min_stock_level", "moq", "lead_time_days", "unit_cost"]
    rows.append({"check": "Records", "result": "note",
                 "detail": f"{len(product_rows)} products, {len(sales_rows)} daily sales rows"})

    # Blanks
    blanks = [f"{r.get('product_id') or 'row ' + str(i + 2)}: {k}" for i, r in enumerate(product_rows)
              for k in product_fields if not (r.get(k) or "").strip()]
    blanks += [f"sales row {i + 2}: {k}" for i, r in enumerate(sales_rows)
               for k in ("date", "product_id", "units_sold") if not (r.get(k) or "").strip()]
    add("Missing values", blanks, "no blank values in either file")

    # Numbers: readable and not negative
    bad = []
    for r in product_rows:
        for k in number_fields:
            v = (r.get(k) or "").strip()
            if not v:
                continue
            try:
                if float(v) < 0:
                    bad.append(f"{r['product_id']}: {k} = {v}")
            except ValueError:
                bad.append(f"{r['product_id']}: {k} = '{v}' is not a number")
    for i, r in enumerate(sales_rows):
        v = (r.get("units_sold") or "").strip()
        if not v:
            continue
        try:
            if float(v) < 0:
                bad.append(f"sales row {i + 2}: units_sold = {v}")
        except ValueError:
            bad.append(f"sales row {i + 2}: units_sold = '{v}' is not a number")
    add("Negative or non-numeric values", bad, "every number is readable and 0 or more")

    # Duplicates
    ids = [r.get("product_id") for r in product_rows]
    dup_ids = sorted({i for i in ids if ids.count(i) > 1})
    add("Duplicate products", [f"{i} appears more than once" for i in dup_ids], "every product_id is unique")
    seen, dup_days = set(), []
    for r in sales_rows:
        key = (r.get("date"), r.get("product_id"))
        if key in seen:
            dup_days.append(f"{key[1]} on {key[0]}")
        seen.add(key)
    add("Duplicate sales days", dup_days, "one sales row per product per day")

    # Every sales row belongs to a known product, and every product has a row for every day
    known = set(ids)
    unknown = sorted({r.get("product_id") for r in sales_rows if r.get("product_id") not in known})
    add("Sales for unknown products", [f"{u} is not in products.csv" for u in unknown], "every sales row matches a product")
    dates = sorted({r.get("date") for r in sales_rows if (r.get("date") or "").strip()})
    have = {(r.get("product_id"), r.get("date")) for r in sales_rows}
    missing_days = [f"{pid} on {d}" for pid in ids for d in dates if (pid, d) not in have]
    add("Missing sales days", missing_days,
        f"all {len(ids)} products have a row for all {len(dates)} days ({dates[0] if dates else '?'} to {dates[-1] if dates else '?'})")

    # Settings that would break the rule
    zero = [f"{r['product_id']}: {k} is 0" for r in product_rows for k in ("moq", "lead_time_days")
            if (r.get(k) or "").strip() in ("0", "0.0")]
    add("Zero MOQ or lead time", zero, "every product has an MOQ and a lead time above 0")

    # No recent sales: handled (shown as "no recent sales", no rate invented), but flagged
    by_pid = defaultdict(list)
    for r in sales_rows:
        by_pid[r.get("product_id")].append(r)
    quiet = []
    for pid in ids:
        recent = sorted(by_pid.get(pid, []), key=lambda r: r.get("date") or "")[-window_days:]
        if recent and all(float((r.get("units_sold") or "0").strip() or 0) == 0 for r in recent):
            quiet.append(f"{pid} sold nothing in the last {window_days} days")
    add("Products with no recent sales", quiet,
        f"every product sold something in the last {window_days} days", result_if_found="note")
    return rows


def load_products(path):
    products = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            products.append({
                "product_id": row["product_id"],
                "product_name": row["product_name"],
                "category": row["category"],
                "supplier": row["supplier"],
                "stock_on_hand": int(row["stock_on_hand"]),
                "min_stock_level": int(row["min_stock_level"]),
                "moq": int(row["moq"]),
                "lead_time_days": int(row["lead_time_days"]),
                "unit_cost": float(row["unit_cost"]),
                "demand_pattern": row.get("demand_pattern", ""),
            })
    return products


def load_sales(path):
    """Return {product_id: [units for each day, oldest first]} and the sorted list of dates."""
    by_product = defaultdict(dict)
    all_dates = set()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            d = date.fromisoformat(row["date"])
            by_product[row["product_id"]][d] = int(row["units_sold"])
            all_dates.add(d)
    dates = sorted(all_dates)
    series = {pid: [days.get(d, 0) for d in dates] for pid, days in by_product.items()}
    return series, dates


# ---------------------------------------------------------------- core logic

def estimate_daily_demand(history, window=None):
    """Average daily sales over the most recent `window` days (default RECENT_WINDOW_DAYS)."""
    if not history:
        raise ValueError("history must contain at least one day")
    recent = history[-(window or RECENT_WINDOW_DAYS):]
    return sum(recent) / len(recent)


def trend_model_estimate(history, horizon_days, fit_days=None):
    """Average daily sales predicted by a scikit-learn LinearRegression trend model.

    The model is trained on the last `fit_days` of `history` with one feature, the day number,
    so it learns whether sales are rising or falling. It then predicts each of the next
    `horizon_days` and returns their average. Predictions below 0 are set to 0.
    Only `history` is used, so no future sales leak into the estimate.
    """
    if not history:
        raise ValueError("history must contain at least one day")
    recent = history[-(fit_days or TREND_FIT_DAYS):]
    if len(recent) < 2:
        return float(recent[0])
    x_train = np.arange(len(recent)).reshape(-1, 1)
    y_train = np.array(recent, dtype=float)
    model = LinearRegression().fit(x_train, y_train)
    x_future = np.arange(len(recent), len(recent) + horizon_days).reshape(-1, 1)
    predictions = np.clip(model.predict(x_future), 0, None)
    return float(predictions.mean())


def baseline_daily_demand(history):
    """Baseline estimate: the average over all available history."""
    if not history:
        raise ValueError("history must contain at least one day")
    return sum(history) / len(history)


def reorder_point(mean_daily, lead_time_days, min_stock_level):
    """Reorder when stock is at or below this: the sales expected before a delivery arrives,
    or the store's minimum stock level, whichever is higher."""
    return max(float(min_stock_level), mean_daily * lead_time_days)


def target_stock(mean_daily, lead_time_days, min_stock_level):
    """Stock an order should bring the product up to: enough for the lead time plus COVER_DAYS,
    and never less than the store's minimum stock level."""
    return max(float(min_stock_level), mean_daily * (lead_time_days + COVER_DAYS))


def assess_moq(needed_qty, moq, stock_on_hand, mean_daily):
    """Return (order_qty, days_of_cover_after_order, assessment label)."""
    if needed_qty <= 0:
        cover = stock_on_hand / mean_daily if mean_daily > 0 else math.inf
        return 0, cover, "No order needed"
    order_qty = max(needed_qty, moq)
    cover = (stock_on_hand + order_qty) / mean_daily if mean_daily > 0 else math.inf
    if needed_qty > moq:
        label = "Order more than MOQ"
    elif cover > EXCESS_COVER_DAYS:
        label = "MOQ likely creates excess"
    else:
        label = "MOQ is enough"
    return order_qty, cover, label


def recommend(product, history):
    """Build one recommendation row for a product using its full sales history."""
    mean = estimate_daily_demand(history)
    stock = product["stock_on_hand"]
    rop = reorder_point(mean, product["lead_time_days"], product["min_stock_level"])
    needs_reorder = stock <= rop
    needed = math.ceil(target_stock(mean, product["lead_time_days"], product["min_stock_level"]) - stock) if needs_reorder else 0
    needed = max(needed, 0)
    if needs_reorder and needed == 0:
        needed = 1  # at or below the reorder point but target already met: smallest possible order
    order_qty, cover, label = assess_moq(needed, product["moq"], stock, mean)
    return {
        "product_id": product["product_id"],
        "product_name": product["product_name"],
        "category": product["category"],
        "supplier": product["supplier"],
        "stock_on_hand": stock,
        "min_stock_level": product["min_stock_level"],
        "below_min_stock": stock < product["min_stock_level"],
        "expected_daily_demand": round(mean, 2),
        "days_of_stock_left": "no recent sales" if mean == 0 else round(stock / mean, 1),
        "reorder_point": round(rop, 1),
        "needs_reorder": needs_reorder,
        "needed_qty": needed,
        "moq": product["moq"],
        "suggested_order_qty": order_qty,
        "days_cover_after_order": "no recent sales" if math.isinf(cover) else round(cover, 1),
        "moq_assessment": label,
        "order_value": round(order_qty * product["unit_cost"], 2),
    }


def mean_absolute_error(pairs):
    pairs = list(pairs)
    if not pairs:
        raise ValueError("no values to compare")
    return sum(abs(a - b) for a, b in pairs) / len(pairs)


def simulate_policy(product, history, start_index, start_stock, policy):
    """Replay history[start_index:] day by day under one ordering policy.

    policy "baseline": the store's current rule. When stock falls below min_stock_level, order exactly the MOQ.
    policy "data_driven": when stock falls to the reorder point, order up to the target (at least the MOQ).
        The demand estimate on each day uses only the RECENT_WINDOW_DAYS before that day (no look-ahead).
    One order can be outstanding at a time; it arrives after lead_time_days (plus DELIVERY_DELAY_DAYS, normally 0). Unmet demand is lost.
    """
    if start_index < 1:
        raise ValueError("start_index must leave at least one day of earlier history")
    stock = start_stock
    lead = product["lead_time_days"]
    pending = None  # (arrival_day, qty)
    units_short = 0
    stockout_days = 0
    orders = 0
    stock_levels = []
    for day in range(start_index, len(history)):
        demand = history[day]
        if pending and pending[0] == day:
            stock += pending[1]
            pending = None
        sold = min(stock, demand)
        if demand > stock:
            units_short += demand - stock
            stockout_days += 1
        stock -= sold
        stock_levels.append(stock)
        if pending is None:
            if policy == "baseline":
                if stock < product["min_stock_level"]:
                    pending = (day + lead + DELIVERY_DELAY_DAYS, product["moq"])
                    orders += 1
            elif policy == "data_driven":
                mean_daily = estimate_daily_demand(history[:day + 1])
                rop = reorder_point(mean_daily, lead, product["min_stock_level"])
                if stock <= rop:
                    needed = max(1, math.ceil(target_stock(mean_daily, lead, product["min_stock_level"]) - stock))
                    pending = (day + lead + DELIVERY_DELAY_DAYS, max(needed, product["moq"]))
                    orders += 1
            else:
                raise ValueError(f"Unknown policy: {policy}")
    return {
        "units_short": units_short,
        "stockout_days": stockout_days,
        "orders_placed": orders,
        "ending_stock": stock,
        "average_stock": round(sum(stock_levels) / len(stock_levels), 1),
    }


# ---------------------------------------------------------------- report sections

def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_recommendations(products, series):
    rows = [recommend(p, series[p["product_id"]]) for p in products]
    rows.sort(key=lambda r: (not r["needs_reorder"], r["product_id"]))
    return rows


def run_demand_validation(products, series):
    rows = []
    for p in products:
        history = series[p["product_id"]]
        train, holdout = history[:-HOLDOUT_DAYS], history[-HOLDOUT_DAYS:]
        recent_est = estimate_daily_demand(train)
        trend_est = trend_model_estimate(train, HOLDOUT_DAYS)
        base_est = baseline_daily_demand(train)
        actual = sum(holdout) / len(holdout)
        rows.append({
            "product_id": p["product_id"],
            "product_name": p["product_name"],
            "demand_pattern": p["demand_pattern"],
            "actual_daily_holdout": round(actual, 2),
            "recent_window_estimate": round(recent_est, 2),
            "trend_model_estimate": round(trend_est, 2),
            "full_history_baseline": round(base_est, 2),
            "recent_abs_error": round(abs(recent_est - actual), 2),
            "trend_abs_error": round(abs(trend_est - actual), 2),
            "baseline_abs_error": round(abs(base_est - actual), 2),
        })
    return rows


def run_policy_backtest(products, series):
    """Replay the last BACKTEST_DAYS of sales under both policies.

    The dataset has no stock history, so both policies start from the same assumed stock:
    START_COVER_DAYS of the average demand in the RECENT_WINDOW_DAYS before the replay.
    """
    rows = []
    for p in products:
        history = series[p["product_id"]]
        start_index = len(history) - BACKTEST_DAYS
        mean_before = estimate_daily_demand(history[:start_index], window=START_ESTIMATE_DAYS)
        start_stock = math.ceil(mean_before * START_COVER_DAYS)
        base = simulate_policy(p, history, start_index, start_stock, "baseline")
        data = simulate_policy(p, history, start_index, start_stock, "data_driven")
        rows.append({
            "product_id": p["product_id"],
            "product_name": p["product_name"],
            "demand_pattern": p["demand_pattern"],
            "start_stock": start_stock,
            "units_demanded": sum(history[start_index:]),
            "baseline_units_short": base["units_short"],
            "data_units_short": data["units_short"],
            "baseline_stockout_days": base["stockout_days"],
            "data_stockout_days": data["stockout_days"],
            "baseline_orders": base["orders_placed"],
            "data_orders": data["orders_placed"],
            "baseline_ending_stock": base["ending_stock"],
            "data_ending_stock": data["ending_stock"],
            "baseline_avg_stock": base["average_stock"],
            "data_avg_stock": data["average_stock"],
        })
    return rows


def run_sensitivity(products, series):
    """Rerun the recommendations and the replay with ONE setting changed at a time."""
    rows = []
    for label, overrides in SENSITIVITY_RUNS:
        with settings(**overrides):
            recs = run_recommendations(products, series)
            bt = run_policy_backtest(products, series)
            val = run_demand_validation(products, series)
        avg_mae = mean_absolute_error((r["recent_window_estimate"], r["actual_daily_holdout"]) for r in val)
        flagged = [r for r in recs if r["needs_reorder"]]
        demanded = sum(r["units_demanded"] for r in bt)
        short = sum(r["data_units_short"] for r in bt)
        store_short = sum(r["baseline_units_short"] for r in bt)
        rows.append({
            "run": label,
            "changed_setting": ", ".join(f"{k}={v}" for k, v in overrides.items()) or "none",
            "demand_estimate_mae": round(avg_mae, 2),
            "flagged_for_reorder": len(flagged),
            "moq_is_enough": sum(r["moq_assessment"] == "MOQ is enough" for r in flagged),
            "order_more_than_moq": sum(r["moq_assessment"] == "Order more than MOQ" for r in flagged),
            "moq_likely_excess": sum(r["moq_assessment"] == "MOQ likely creates excess" for r in flagged),
            "replay_units_short": short,
            "replay_fill_rate": round(1 - short / demanded, 4),
            "replay_avg_stock": round(sum(r["data_avg_stock"] for r in bt)),
            "replay_orders": sum(r["data_orders"] for r in bt),
            "store_rule_units_short_same_conditions": store_short,
            "store_rule_fill_rate_same_conditions": round(1 - store_short / demanded, 4),
        })
    # Store rule with on-time deliveries, for reference (it ignores the other settings).
    bt = run_policy_backtest(products, series)
    demanded = sum(r["units_demanded"] for r in bt)
    short = sum(r["baseline_units_short"] for r in bt)
    rows.append({
        "run": "Store rule (for comparison)", "changed_setting": "n/a", "demand_estimate_mae": "",
        "flagged_for_reorder": sum(p["stock_on_hand"] < p["min_stock_level"] for p in products),
        "moq_is_enough": "", "order_more_than_moq": "", "moq_likely_excess": "",
        "replay_units_short": short, "replay_fill_rate": round(1 - short / demanded, 4),
        "replay_avg_stock": round(sum(r["baseline_avg_stock"] for r in bt)),
        "replay_orders": sum(r["baseline_orders"] for r in bt),
        "store_rule_units_short_same_conditions": short, "store_rule_fill_rate_same_conditions": round(1 - short / demanded, 4),
    })
    return rows


# ---------------------------------------------------------------- exploratory summary

def explore(products, series, dates):
    """One row per product describing its sales before any method is applied.

    Flags unusual cases: mostly zero-sales days, single-day spikes, large changes between the
    first and last 4 weeks, and stock far above or below the store's minimum.
    """
    rows = []
    for p in products:
        h = series[p["product_id"]]
        mean = sum(h) / len(h)
        sd = statistics.pstdev(h)
        first, last = sum(h[:28]) / 28, sum(h[-28:]) / 28
        weekend = [u for u, d in zip(h, dates) if d.weekday() >= 5]
        weekday = [u for u, d in zip(h, dates) if d.weekday() < 5]
        wk_lift = (sum(weekend) / len(weekend)) / (sum(weekday) / len(weekday)) - 1 if sum(weekday) else 0.0
        zero_share = sum(u == 0 for u in h) / len(h)
        change = (last / first - 1) if first else math.inf
        days_of_stock = p["stock_on_hand"] / last if last else math.inf
        notes = []
        if zero_share > 0.5:
            notes.append("mostly zero-sales days")
        if sd and max(h) > mean + 4 * sd:
            notes.append(f"spike: {max(h)} in one day")
        if math.isfinite(change) and abs(change) >= 0.4:
            notes.append(f"last 4 weeks {change:+.0%} vs first 4")
        if p["stock_on_hand"] == 0:
            notes.append("out of stock now")
        elif p["stock_on_hand"] > 3 * max(p["min_stock_level"], 1):
            notes.append("stock over 3x the minimum")
        rows.append({
            "product_id": p["product_id"], "product_name": p["product_name"], "category": p["category"],
            "demand_pattern": p["demand_pattern"],
            "mean_daily": round(mean, 2), "sd_daily": round(sd, 2), "max_day": max(h),
            "zero_sales_days_pct": round(100 * zero_share, 1),
            "first_4wk_mean": round(first, 2), "last_4wk_mean": round(last, 2),
            "change_first_to_last": "" if not math.isfinite(change) else round(change, 3),
            "weekend_lift": round(wk_lift, 3),
            "stock_on_hand": p["stock_on_hand"], "min_stock_level": p["min_stock_level"],
            "days_of_stock_now": "no recent sales" if not math.isfinite(days_of_stock) else round(days_of_stock, 1),
            "unusual": "; ".join(notes),
        })
    return rows


# ---------------------------------------------------------------- figures

def make_figures(recs, val, bt, sens, series, products):
    """Write the charts used in Christian-evaluation.md. Uses matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    green, light, grey, red, amber, blue = "#1D6B57", "#9BC9B7", "#55645E", "#A3332B", "#C98A12", "#2F5C8A"
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    written = []

    # 0. Exploratory: weekly sales by demand pattern, and days of stock on hand now
    by_pattern = defaultdict(list)
    for p in products:
        by_pattern[p["demand_pattern"]].append(series[p["product_id"]])
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), gridspec_kw={"width_ratios": [1.3, 1]})
    ax = axes[0]
    colors = {"steady": grey, "trending_up": green, "trending_down": blue, "intermittent": amber, "seasonal_summer": red}
    n_weeks = len(next(iter(series.values()))) // 7
    for pattern, hs in sorted(by_pattern.items()):
        weekly = [sum(sum(h[w * 7:(w + 1) * 7]) for h in hs) / len(hs) for w in range(n_weeks)]
        ax.plot(range(1, n_weeks + 1), weekly, color=colors.get(pattern, grey), lw=2,
                label=f"{pattern.replace('_', ' ')} (n={len(hs)})")
    ax.set_xlabel("Week (from 1 March 2026)"); ax.set_ylabel("Units per product per week")
    ax.set_title("Weekly sales by demand pattern (average per product)", loc="left", fontsize=11)
    ax.legend(frameon=False, fontsize=8)
    ax = axes[1]
    pts = sorted(((p["stock_on_hand"] / (sum(series[p["product_id"]][-28:]) / 28)) if sum(series[p["product_id"]][-28:]) else 0,
                  p["product_id"]) for p in products)
    vals = [min(v, 120) for v, _ in pts]
    ax.barh([pid for _, pid in pts], vals, color=[red if v < 7 else (amber if v < 30 else green) for v in vals])
    ax.set_xlabel("Days of stock on hand at recent sales rate (capped at 120)")
    ax.set_title("Days of stock on hand now (red under 7, amber 7-30, green over 30)", loc="left", fontsize=10)
    ax.tick_params(axis="y", labelsize=7)
    fig.tight_layout(); path = FIGURES_DIR / "fig0_exploratory_sales_and_stock.png"; fig.savefig(path, dpi=150); plt.close(fig); written.append(path)

    # 1. MOQ check for flagged products
    flagged = [r for r in recs if r["needs_reorder"]]
    labels = ["MOQ is enough", "Order more than MOQ", "MOQ likely creates excess"]
    counts = [sum(r["moq_assessment"] == l for r in flagged) for l in labels]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    bars = ax.barh(labels[::-1], counts[::-1], color=[amber, blue, green])
    ax.bar_label(bars, padding=4)
    ax.set_xlabel("Products")
    ax.set_title(f"MOQ check for the {len(flagged)} products flagged for reorder", loc="left")
    ax.set_xlim(0, max(counts) + 1.5)
    fig.tight_layout(); path = FIGURES_DIR / "fig1_moq_check.png"; fig.savefig(path, dpi=150); plt.close(fig); written.append(path)

    # 2. Demand estimate error by pattern
    def mae(rows, key):
        return mean_absolute_error((r[key], r["actual_daily_holdout"]) for r in rows)
    groups = [("All products", val)]
    for pattern in ["steady", "trending_up", "trending_down", "intermittent", "seasonal_summer"]:
        groups.append((pattern.replace("_", " ").replace("summer", "(summer)"), [r for r in val if r["demand_pattern"] == pattern]))
    methods = [("Full-history average (baseline)", "full_history_baseline", grey),
               ("4-week average (used)", "recent_window_estimate", light),
               ("scikit-learn regression", "trend_model_estimate", green)]
    fig, ax = plt.subplots(figsize=(9, 4))
    width = 0.26
    for j, (name, key, col) in enumerate(methods):
        xs = [i + (j - 1) * width for i in range(len(groups))]
        ys = [mae(rows, key) for _, rows in groups]
        b = ax.bar(xs, ys, width, label=name, color=col)
        ax.bar_label(b, fmt="%.2f", fontsize=8, padding=2)
    ax.set_xticks(range(len(groups)), [g for g, _ in groups])
    ax.set_ylabel("MAE (units/day, lower is better)")
    ax.set_title("Demand estimate error on the held-back last 4 weeks", loc="left")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout(); path = FIGURES_DIR / "fig2_demand_error_by_pattern.png"; fig.savefig(path, dpi=150); plt.close(fig); written.append(path)

    # 3. Replay: lost sales and stock held
    def total(key):
        return sum(r[key] for r in bt)
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.4))
    for ax, (title, b_key, d_key) in zip(axes, [("Units of sales lost", "baseline_units_short", "data_units_short"),
                                                 ("Average stock held (units)", "baseline_avg_stock", "data_avg_stock")]):
        vals = [total(b_key), total(d_key)]
        b = ax.bar(["Store rule", "Data-driven rule"], vals, color=[grey, green])
        ax.bar_label(b, labels=[f"{v:,.0f}" for v in vals], padding=3)
        ax.set_title(title, loc="left"); ax.set_ylim(0, max(vals) * 1.2); ax.set_yticks([])
        ax.spines["left"].set_visible(False)
    fig.suptitle(f"Replay of the last {BACKTEST_DAYS} days, same starting stock", x=0.02, ha="left", fontsize=12)
    fig.tight_layout(); path = FIGURES_DIR / "fig3_replay_comparison.png"; fig.savefig(path, dpi=150); plt.close(fig); written.append(path)

    # 4. Changed-setting check: lost sales vs stock held
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for r in sens:
        if r["run"].startswith("Excess limit"):
            continue  # the excess limit only changes MOQ labels, not ordering, so its replay equals the default
        is_store = r["run"].startswith("Store rule")
        is_default = r["run"] == "Default settings"
        col = grey if is_store else (red if is_default else green)
        label = "Default settings (also excess limit 45 or 90 days)" if is_default else r["run"]
        if r["run"].startswith("Deliveries"):
            label += f" (store rule, same delay: {r['store_rule_units_short_same_conditions']:,} lost)"
        if is_store:
            label = "Store rule, deliveries on time"
        ax.scatter(r["replay_avg_stock"], r["replay_units_short"], s=70 if (is_store or is_default) else 45, color=col, zorder=3)
        ax.annotate(label, (r["replay_avg_stock"], r["replay_units_short"]), textcoords="offset points",
                    xytext=(6, -14) if is_store else (6, 4), fontsize=8.5)
    ax.set_xlabel("Average stock held in the replay (units)")
    ax.set_ylabel("Units of sales lost")
    ax.set_title("Changed-setting check: each point changes one setting", loc="left")
    ax.grid(alpha=0.25)
    fig.tight_layout(); path = FIGURES_DIR / "fig4_changed_setting_check.png"; fig.savefig(path, dpi=150); plt.close(fig); written.append(path)

    # 5. Failure case: the seasonal product with the largest 4-week-average error
    seasonal = [r for r in val if r["demand_pattern"] == "seasonal_summer"]
    worst = max(seasonal, key=lambda r: r["recent_abs_error"])
    hist = series[worst["product_id"]]
    cut = len(hist) - HOLDOUT_DAYS
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.plot(range(len(hist)), hist, color=light, lw=1.2, label="Daily units sold")
    ax.axvline(cut, color=grey, ls="--", lw=1)
    ax.text(cut + 1, max(hist) * 0.95, "cutoff: estimates made here", fontsize=8.5, color=grey)
    for name, key, col in [("4-week average", "recent_window_estimate", red), ("scikit-learn regression", "trend_model_estimate", blue),
                           ("Actual average, last 4 weeks", "actual_daily_holdout", green)]:
        ax.hlines(worst[key], cut, len(hist) - 1, color=col, lw=2.2, label=f"{name}: {worst[key]:.1f}/day")
    ax.set_xlabel("Day (1 March to 29 August 2026)"); ax.set_ylabel("Units per day")
    ax.set_title(f"Failure case: {worst['product_name']} after the summer peak", loc="left")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    fig.tight_layout(); path = FIGURES_DIR / "fig5_seasonal_failure_case.png"; fig.savefig(path, dpi=150); plt.close(fig); written.append(path)
    return written


def main():
    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    # 0. Data check: before anything is converted or analysed
    checks = check_data(read_raw(DATA_DIR / "products.csv"), read_raw(DATA_DIR / "daily_sales.csv"))
    write_csv(TABLES_DIR / "data_quality_check.csv", checks)
    print("AIDA 1141 Final Project: Retail Inventory Reordering and MOQ Analysis")
    print("\n0. Data check (raw files, nothing filled in)")
    for c in checks:
        print(f"   {c['result'].upper():7} {c['check']}: {c['detail']}")
    problems = [c for c in checks if c["result"] == "problem"]
    if problems:
        raise SystemExit(f"\nStopped: {len(problems)} data problem(s). Fix the data files; "
                         "nothing has been filled in or analysed. Details in evidence/tables/data_quality_check.csv")

    products = load_products(DATA_DIR / "products.csv")
    series, dates = load_sales(DATA_DIR / "daily_sales.csv")
    missing = [p["product_id"] for p in products if p["product_id"] not in series]
    if missing:
        raise ValueError(f"Products with no sales history: {missing}")

    print(f"\nProducts: {len(products)}; sales days: {len(dates)} ({dates[0]} to {dates[-1]})")

    # 0b. Exploratory summary
    eda = explore(products, series, dates)
    write_csv(TABLES_DIR / "exploratory_summary.csv", eda)
    print("\n0b. Exploratory summary (before any method is applied)")
    print(f"   {'Pattern':16} {'n':>3} {'Mean/day':>9} {'SD/day':>7} {'Zero days':>10} {'First->last 4 wk':>17}")
    groups = defaultdict(list)
    for r in eda:
        groups[r["demand_pattern"]].append(r)
    for pattern, rows in sorted(groups.items()):
        n = len(rows)
        ch = [r["change_first_to_last"] for r in rows if r["change_first_to_last"] != ""]
        print(f"   {pattern:16} {n:3} {sum(r['mean_daily'] for r in rows) / n:9.2f} {sum(r['sd_daily'] for r in rows) / n:7.2f} "
              f"{sum(r['zero_sales_days_pct'] for r in rows) / n:9.1f}% {sum(ch) / len(ch):+16.0%}")
    lifts = [r["weekend_lift"] for r in eda if r["demand_pattern"] != "intermittent"]
    print(f"   Weekend lift (non-intermittent products): {sum(lifts) / len(lifts):+.0%} on average")
    print(f"   Out of stock now: {sum(1 for r in eda if r['stock_on_hand'] == 0)} products; "
          f"stock over 3x the minimum: {sum(1 for r in eda if 'over 3x' in r['unusual'])} products")
    print("   Unusual cases:")
    for r in eda:
        if r["unusual"]:
            print(f"     {r['product_id']} {r['product_name'][:24]:24} {r['unusual']}")
    print(f"Settings: recent window {RECENT_WINDOW_DAYS} d, holdout {HOLDOUT_DAYS} d, "
          f"order covers lead time + {COVER_DAYS} d, excess cover {EXCESS_COVER_DAYS} d")

    # 1. Recommendations
    recs = run_recommendations(products, series)
    write_csv(TABLES_DIR / "reorder_recommendations.csv", recs)
    flagged = [r for r in recs if r["needs_reorder"]]
    below_min = [r for r in recs if r["below_min_stock"]]
    print("\n1. Reorder recommendations (as of the last sales day)")
    print(f"   Flagged for reorder: {len(flagged)} of {len(recs)} "
          f"(store rule 'below minimum stock' flags {len(below_min)})")
    only_data = sorted(r["product_id"] for r in flagged if not r["below_min_stock"])
    only_rule = sorted(r["product_id"] for r in below_min if not r["needs_reorder"])
    print(f"   Flagged by data only: {only_data or 'none'}; by store rule only: {only_rule or 'none'}")
    counts = defaultdict(int)
    for r in flagged:
        counts[r["moq_assessment"]] += 1
    for label in ["MOQ is enough", "Order more than MOQ", "MOQ likely creates excess"]:
        print(f"   {label}: {counts[label]}")
    print(f"   {'ID':5} {'Product':24} {'Stock':>5} {'ROP':>6} {'Need':>5} {'MOQ':>4} {'Order':>5} {'Cover':>6}  Assessment")
    for r in flagged:
        cover = r["days_cover_after_order"]
        cover_text = f"{cover:6.1f}" if isinstance(cover, float) else f"{'n/a':>6}"
        print(f"   {r['product_id']:5} {r['product_name'][:24]:24} {r['stock_on_hand']:5} {r['reorder_point']:6.1f} "
              f"{r['needed_qty']:5} {r['moq']:4} {r['suggested_order_qty']:5} {cover_text}  {r['moq_assessment']}")

    # 2. Demand estimate check
    val = run_demand_validation(products, series)
    write_csv(TABLES_DIR / "demand_estimate_validation.csv", val)
    def mae(rows, key):
        return mean_absolute_error((r[key], r["actual_daily_holdout"]) for r in rows)
    print(f"\n2. Demand estimate check (estimate before {dates[-HOLDOUT_DAYS]}, compared with the last {HOLDOUT_DAYS} days)")
    for label, key in [("4-week average (used for recommendations)", "recent_window_estimate"),
                       (f"LinearRegression trend model ({TREND_FIT_DAYS}-day fit)", "trend_model_estimate"),
                       ("Full-history average (baseline)", "full_history_baseline")]:
        print(f"   MAE, {label:44} {mae(val, key):.2f} units/day")
    by_pattern = defaultdict(list)
    for r in val:
        by_pattern[r["demand_pattern"] or "unlabelled"].append(r)
    print(f"   {'Pattern':16} {'n':>3} {'4-week avg':>11} {'Trend model':>12} {'Baseline':>9}")
    for pattern, rows in sorted(by_pattern.items()):
        print(f"   {pattern:16} {len(rows):3} {mae(rows, 'recent_window_estimate'):11.2f} "
              f"{mae(rows, 'trend_model_estimate'):12.2f} {mae(rows, 'full_history_baseline'):9.2f}")

    # 3. Policy comparison
    bt = run_policy_backtest(products, series)
    write_csv(TABLES_DIR / "policy_backtest.csv", bt)
    def total(key):
        return sum(r[key] for r in bt)
    demanded = total("units_demanded")
    print(f"\n3. Policy comparison: replay of the last {BACKTEST_DAYS} days "
          f"(simulated; start stock = {START_COVER_DAYS} days of demand; lost sales not backordered)")
    print(f"   Units demanded across all products: {demanded}")
    print(f"   {'':24} {'Store rule':>11} {'Data-driven':>12}")
    for label, key in [("Units short", "units_short"), ("Stockout product-days", "stockout_days"),
                       ("Orders placed", "orders"), ("Ending stock (units)", "ending_stock")]:
        print(f"   {label:24} {total('baseline_' + key):11} {total('data_' + key):12}")
    b_fill = 1 - total("baseline_units_short") / demanded
    d_fill = 1 - total("data_units_short") / demanded
    print(f"   {'Fill rate':24} {b_fill:11.1%} {d_fill:12.1%}")
    b_avg = sum(r["baseline_avg_stock"] for r in bt)
    d_avg = sum(r["data_avg_stock"] for r in bt)
    print(f"   {'Average stock held':24} {b_avg:11.0f} {d_avg:12.0f}")

    # 4. Changed-setting check
    sens = run_sensitivity(products, series)
    write_csv(TABLES_DIR / "changed_setting_check.csv", sens)
    print("\n4. Changed-setting check (one setting changed per run; recommendations + replay)")
    print(f"   {'Run':28} {'MAE':>5} {'Flagged':>7} {'Enough':>6} {'>MOQ':>5} {'Excess':>6} {'Lost':>6} {'Fill':>6} {'Avg stock':>9} {'Store rule lost':>16}")
    for r in sens:
        fill = f"{r['replay_fill_rate']:.1%}"
        print(f"   {r['run']:28} {str(r['demand_estimate_mae']):>5} {r['flagged_for_reorder']:>7} {str(r['moq_is_enough']):>6} {str(r['order_more_than_moq']):>5} "
              f"{str(r['moq_likely_excess']):>6} {r['replay_units_short']:>6} {fill:>6} {r['replay_avg_stock']:>9} "
              f"{r['store_rule_units_short_same_conditions']:>16}")
    print("   'Store rule lost' = the store rule under the same conditions (it only changes when deliveries are late).")

    # 5. Figures
    figs = make_figures(recs, val, bt, sens, series, products)

    print("\nTables written to evidence/tables/: data_quality_check.csv, exploratory_summary.csv, reorder_recommendations.csv, demand_estimate_validation.csv, "
          "policy_backtest.csv, changed_setting_check.csv")
    print("Figures written to evidence/figures/: " + ", ".join(f.name for f in figs))
    print("These results support a manager's review; they do not place orders.")


if __name__ == "__main__":
    main()
