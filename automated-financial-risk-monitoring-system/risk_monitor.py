"""Automated Financial Risk Monitoring System (base project).

Reads holdings, price history and transactions from CSV files, measures risk,
and raises alerts when limits are crossed.

Run once:        python risk_monitor.py
Keep watching:   python risk_monitor.py --watch 60
Needs Python 3.8 or newer. No external libraries.
"""

import argparse
import csv
import math
import statistics
import time
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Risk limits. Change these to suit your own policy.
LIMITS = {
    "var_pct": 2.5,            # 1-day Value at Risk, % of portfolio value
    "volatility_pct": 30.0,    # yearly volatility of one asset, %
    "drawdown_pct": 10.0,      # fall of one asset from its highest price, %
    "concentration_pct": 40.0, # share of one asset in the portfolio, %
    "amount_multiple": 5.0,    # transaction vs the account's usual (median) amount
}
CONFIDENCE = 0.95
TRADING_DAYS = 252


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def positive(text, field):
    value = float(text)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{field} must be a positive number, got {text!r}")
    return value


def load_data(folder):
    holdings = {r["asset"]: positive(r["quantity"], "quantity")
                for r in read_csv(folder / "holdings.csv")}
    price_rows = sorted(read_csv(folder / "prices.csv"), key=lambda r: r["date"])
    if len(price_rows) < 31:
        raise ValueError("At least 31 days of prices are needed")
    if not holdings:
        raise ValueError("holdings.csv is empty")
    prices = {}
    for asset in holdings:
        if asset not in price_rows[0]:
            raise ValueError(f"No prices for {asset}")
        prices[asset] = [positive(r[asset], f"price of {asset}") for r in price_rows]
    return holdings, prices, read_csv(folder / "transactions.csv")


# ------------------------------------------------------------- Risk measures

def returns(series):
    return [(new - old) / old for old, new in zip(series, series[1:])]


def volatility_pct(series):
    return statistics.stdev(returns(series)) * math.sqrt(TRADING_DAYS) * 100


def drawdown_pct(series):
    peak = max(series)
    return (peak - series[-1]) / peak * 100


def value_at_risk(holdings, prices, confidence=CONFIDENCE):
    """Historical VaR: the 1-day loss exceeded on about 5% of past days.

    Today's holdings are applied to each past day's price changes.
    """
    changes = {a: returns(p) for a, p in prices.items()}
    values = {a: holdings[a] * prices[a][-1] for a in holdings}
    days = len(next(iter(changes.values())))
    losses = sorted(
        -sum(values[a] * changes[a][d] for a in holdings) for d in range(days))
    index = min(days - 1, math.ceil(confidence * days) - 1)
    return max(0.0, losses[index])


# ------------------------------------------------------------------- Checks

def check_portfolio(holdings, prices):
    values = {a: holdings[a] * prices[a][-1] for a in holdings}
    total = sum(values.values())
    var = value_at_risk(holdings, prices)
    alerts, assets = [], []

    var_pct = var / total * 100
    if var_pct > LIMITS["var_pct"]:
        alerts.append(("HIGH", "Portfolio",
                       f"VaR {var_pct:.2f}% is above {LIMITS['var_pct']}%"))

    for asset in holdings:
        row = {"asset": asset, "value": values[asset],
               "weight": values[asset] / total * 100,
               "volatility": volatility_pct(prices[asset]),
               "drawdown": drawdown_pct(prices[asset])}
        assets.append(row)
        for key, limit_name, label, level in [
                ("volatility", "volatility_pct", "Volatility", "MEDIUM"),
                ("drawdown", "drawdown_pct", "Drawdown", "HIGH"),
                ("weight", "concentration_pct", "Concentration", "MEDIUM")]:
            if row[key] > LIMITS[limit_name]:
                alerts.append((level, asset,
                               f"{label} {row[key]:.1f}% is above "
                               f"{LIMITS[limit_name]}%"))
    return total, var, assets, alerts


def check_transactions(transactions):
    """Flag amounts far above what is usual for the same account."""
    history, alerts = {}, []
    for t in transactions:
        try:
            amount = positive(t["amount"], "amount")
        except ValueError as error:
            alerts.append(("LOW", t["txn_id"], f"Bad record: {error}"))
            continue
        past = history.setdefault(t["account"], [])
        # Compare only with earlier transactions, as in live monitoring.
        if len(past) >= 5:
            usual = statistics.median(past)
            if amount > LIMITS["amount_multiple"] * usual:
                alerts.append(("HIGH", t["txn_id"],
                               f"{t['account']}: amount {amount:,.0f} is "
                               f"{amount / usual:.0f}x the usual {usual:,.0f}"))
        past.append(amount)
    return alerts


# ------------------------------------------------------------------- Report

def run(folder=BASE_DIR):
    folder = Path(folder)
    holdings, prices, transactions = load_data(folder)
    total, var, assets, alerts = check_portfolio(holdings, prices)
    alerts += check_transactions(transactions)
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    alerts.sort(key=lambda a: order[a[0]])

    print(f"\n=== Risk report {datetime.now():%Y-%m-%d %H:%M:%S} ===")
    print(f"Portfolio value : {total:,.2f}")
    print(f"1-day VaR (95%) : {var:,.2f} ({var / total * 100:.2f}%)")
    print(f"\n{'Asset':<10}{'Value':>14}{'Weight %':>10}"
          f"{'Volatility %':>14}{'Drawdown %':>12}")
    for a in assets:
        print(f"{a['asset']:<10}{a['value']:>14,.2f}{a['weight']:>10.1f}"
              f"{a['volatility']:>14.1f}{a['drawdown']:>12.1f}")
    print(f"\n=== Alerts ({len(alerts)}) ===")
    for level, subject, message in alerts:
        print(f"[{level:<6}] {subject}: {message}")
    if not alerts:
        print("No limits crossed.")

    with open(folder / "alerts.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["level", "subject", "message"])
        writer.writerows(alerts)
    print("\nAlerts saved to alerts.csv")
    return alerts


def main():
    parser = argparse.ArgumentParser(description="Financial risk monitor")
    parser.add_argument("--watch", type=int, metavar="SECONDS",
                        help="repeat the check at this interval")
    args = parser.parse_args()
    if args.watch is not None and args.watch <= 0:
        parser.error("--watch must be more than zero")
    try:
        while True:
            try:
                run()
            except (OSError, ValueError, KeyError, TypeError) as error:
                print(f"Error: {error}")
            if args.watch is None:
                break
            time.sleep(args.watch)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
