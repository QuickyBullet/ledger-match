# Sales Report Reconciler

**Five files. 50,000 rows. Would you report $500,000 or $490,000?**

Click **Try 50,000 rows** in the offline dashboard. It builds five fictional 30-column exports on your device. File five repeats 1,000 sales from file one. Each sale is $10. The result is 49,000 accepted sales and $490,000 net. Search **TX-0** in the source log to compare both copies. Download the monthly summary to check that January and February each contribute $245,000.

This is a reproducible test using fictional transactions. You can also click **Restore sample** to explore refunds and conflicting amounts.

[Download the interactive sales dashboard](https://github.com/QuickyBullet/ledger-match/raw/refs/heads/main/projects/sales-report-reconciler/dashboard.html) · [Inspect the source](dashboard.html)

Save the HTML file, then open it in a modern browser with JavaScript enabled. The fictional sample is built in. No sign-in, server or Python installation is needed for the dashboard.

| Try this | Expected result |
| --- | --- |
| Select USD and all locations | Four sales, $240.50 gross, $10.00 refunds and $230.50 net |
| Select North | $150.50 net. Counting both copies of T-102 would show $176.00 |
| Clear filters and select EUR | €45.00 net with no repeated transactions |
| Look up T-106 | Both amounts stay out of totals until the conflict is resolved |

## Use your own files

Choose **1–5 UTF-8 CSVs** together, with at most **50,000 total data rows, 30 columns per file and 25 MB combined**. Use the six required header names in [file one](examples/export-01.csv) and [file two](examples/export-02.csv) in any order. All exports must share the same headers in the same order. Extra columns are compared for exact repeats. Only the six sales fields are reported. Use one ID namespace across files. A changed field on the same ID holds all copies for review.

Use a distinct ID per transaction, including refunds. A transaction count only equals an order count when each order has one sale transaction. The source log always includes all locations and currencies. Print the filtered summary without the log.

Export monthly totals by currency and the full row audit from the browser. These downloads include the entire dataset regardless of filters. The source log shows 100 rows per page. Charts show the first 100 groups, while totals use every matching row. For more than 200 locations, enter the exact location name. The Python utility also writes daily CSVs by location and a separate repeat-impact comparison when run through `replay_impact.py`. Run `node test_dashboard.cjs` with Node 18+ to check the offline calculations and sample decisions against the CSV audit.

[Browse the full project portfolio](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md) · [Automated checks](https://github.com/QuickyBullet/ledger-match/actions/workflows/sales-report-reconciler.yml)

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

Each source uses the documented columns: transaction ID, ISO date, location, USD/EUR/GBP/BRL currency, sale/refund kind and positive amount to two decimals. Repeat exports must carry a stable transaction ID. Exact repeats count once. Inconsistent rows with the same ID are all held.

The script outputs `daily.csv`, `monthly.csv`, `audit.csv` and an offline HTML report. It requires a fresh output folder and never edits the source exports. This is a reviewable sales summary, not accounting advice or a financial ledger. It does not perform currency conversion, chargeback matching, tax calculation or accounting-system posting. Review excluded rows against the authoritative system.

This independent demonstration uses fictional sales and locations.
