# Sales Report Reconciler

Your daily export repeats yesterday's sale and another transaction arrives with two different totals. A report should not count either incorrectly.

This Python tool combines exports into daily sales and refund totals by location **and currency**, while accounting for every input row.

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
