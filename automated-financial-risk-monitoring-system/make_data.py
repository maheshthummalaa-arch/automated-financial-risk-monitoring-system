"""Creates made-up (synthetic) sample data for the project."""

import csv
import random
from datetime import date, timedelta

rng = random.Random(7)

assets = {"BANK": (500, 0.012), "TECH": (1200, 0.025), "GOLD": (6000, 0.006)}
days = []
day = date(2026, 1, 1)
while len(days) < 200:
    if day.weekday() < 5:
        days.append(day.isoformat())
    day += timedelta(days=1)

price = {a: float(start) for a, (start, _) in assets.items()}
with open("prices.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["date", *assets])
    for i, d in enumerate(days):
        for a, (_, swing) in assets.items():
            drift = -0.012 if a == "TECH" and i > 180 else 0.0003  # late fall
            price[a] *= 1 + rng.gauss(drift, swing)
        writer.writerow([d, *(round(price[a], 2) for a in assets)])

with open("holdings.csv", "w", newline="") as f:
    csv.writer(f).writerows(
        [["asset", "quantity"], ["BANK", 400], ["TECH", 300], ["GOLD", 20]])

with open("transactions.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["txn_id", "account", "amount"])
    for n in range(1, 61):
        account = rng.choice(["ACC101", "ACC102", "ACC103"])
        amount = round(rng.uniform(1000, 5000), 2)
        if n in (45, 58):       # unusual transactions added on purpose
            amount *= 20
        writer.writerow([f"T{n:03}", account, round(amount, 2)])
