# Sales Report Reconciler

**$256.00 or $230.50?** One $25.50 sale appears in two files. See both copies, the amount counted and the rows still waiting for a decision.

[Download the interactive sales dashboard](https://github.com/QuickyBullet/ledger-match/raw/refs/heads/main/projects/sales-report-reconciler/dashboard.html) · [Inspect the source](dashboard.html)

Save the HTML file, then open it in a modern browser with JavaScript enabled. The fictional sample is built in. No sign-in, server or Python installation is needed for the dashboard.

| Try this | Expected result |
| --- | --- |
| Select USD and all locations | Four sales, $240.50 gross, $10.00 refunds and $230.50 net |
| Select North | $150.50 net. Counting both copies of T-102 would show $176.00 |
| Clear filters and select EUR | €45.00 net with no repeated transactions |
| Look up T-106 | Both amounts stay out of totals until the conflict is resolved |

Select two matching UTF-8 CSVs together to refresh locally. Use the exact six headers and order in [file one](examples/export-01.csv) and [file two](examples/export-02.csv). The browser version accepts up to 500 rows and 2 MB per file. Use a distinct ID per transaction, including refunds. A transaction count only equals an order count when each order has one sale transaction. The source log always includes all locations and currencies. Print the filtered summary without the log.

Use the Python utility below for Excel-readable CSVs and a separate audit file. Run `node test_dashboard.cjs` with Node 18+ to check the offline calculations and sample decisions against the CSV audit.

[Browse all eight projects](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md) · [Automated checks](https://github.com/QuickyBullet/ledger-match/actions/workflows/sales-report-reconciler.yml)

## What did the duplicate change?

[Compare the two totals](examples/repeat-impact.csv). Counting a repeated sale would put the USD net at **256.00**. Counting it once gives **230.50**. The EUR total stays at **45.00**. Both calculations exclude rows on hold. Repeated refunds lower the net instead of raising it.

Run this from the project folder to get the usual reports plus a separate CSV showing the difference by currency.

```sh
python replay_impact.py examples/export-01.csv examples/export-02.csv --out comparison
```

## Run a real example

Python 3.11+, no dependencies.

From the repository root, enter the project folder first.

```sh
cd projects/sales-report-reconciler
python report.py examples/export-01.csv examples/export-02.csv --out output
python -m unittest -v
```

Open the [sample report](examples/report.html) locally, or download [the daily totals](examples/daily.csv) and [source-row log](examples/audit.csv) to view them in a spreadsheet.

The fictional sample contains 11 source rows: seven accepted, one exact replay and three held for review. USD net is 230.50; EUR net is 45.00. The conflicting transaction counts zero until reviewed. Every accepted amount is computed as integer cents; currencies are not converted or summed together.

## Input and output

Each source uses the documented columns: transaction ID, ISO date, location, USD/EUR/GBP/BRL currency, sale/refund kind and positive amount to two decimals. Repeat exports must carry a stable transaction ID. Exact repeats count once; inconsistent rows with the same ID are all held.

The script outputs `daily.csv`, `audit.csv` and an offline HTML report. It requires a fresh output folder and never edits the source exports. This is a reviewable sales summary, not accounting advice or a financial ledger; it does not perform currency conversion, chargeback matching, tax calculation or accounting-system posting. Review excluded rows against the authoritative system.

This independent demonstration uses fictional sales and locations.
