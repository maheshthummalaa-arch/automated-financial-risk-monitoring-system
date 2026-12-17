# Automated Financial Risk Monitoring System

A base project that checks a portfolio and a list of transactions for risk and raises alerts automatically.

## How to run

1. Install Python 3.8 or newer.
2. Open a terminal in the project folder.
3. Run `python risk_monitor.py` for one check.
4. Run `python risk_monitor.py --watch 60` to repeat every 60 seconds (Ctrl+C stops it). The files are re-read each time.

## Files

| File | Purpose |
|---|---|
| risk_monitor.py | Risk calculations, checks and alerts |
| holdings.csv | Quantity held of each asset |
| prices.csv | Daily price history |
| transactions.csv | Account transactions, oldest first |
| make_data.py | Recreates the sample data |
| alerts.csv | Output, created when you run the program |

## Risk measures

- **Value at Risk (VaR, 95%, 1 day):** historical method; the loss that was exceeded on about 5% of past days.
- **Volatility:** standard deviation of daily returns, scaled to one year.
- **Drawdown:** fall from the highest price in the data.
- **Concentration:** share of one asset in the portfolio value.
- **Unusual transaction:** more than 5 times the median of that account's earlier transactions (checked after 5 earlier ones).

The limits are at the top of `risk_monitor.py`. They are examples, not regulatory or investment standards.

## Limitations

All data is made up. The rules are fixed thresholds, not machine learning, and past prices do not predict future losses. This is not for real investment decisions.

## Possible extensions

Live price API, email alerts, web dashboard, database storage, machine learning fraud detection.
