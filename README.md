# Ledger Match

Two payments claim the same invoice. Which one should close it? Ledger Match holds both for review, keeps the invoice open and tells the reviewer why.

**[Explore all automation projects](https://github.com/QuickyBullet/webhook-relay-lab/blob/main/PORTFOLIO.md)** · [Sales Report Reconciler](projects/sales-report-reconciler)

![Nine sample payments split into three matches, five for review and one unmatched](docs/overview.svg)

**[Inspect all nine decisions](examples/decisions.csv)** · [Open invoices](examples/open_invoices.csv) · [Matching rules](ledger_match.py) · [Tests](test_ledger.py)

## What this means for your reconciliation workflow

If payment exceptions are consuming hours of manual spreadsheet work, the risky part is often deciding which rows may be matched automatically. This demonstration separates safe matches from exceptions, explains each decision, and gives reviewers a control total that accounts for every payment.

**Verified locally:** all 11 tests passed on Python 3.13, covering exact cents, currency separation, conflicting references, input safety and row-order independence. The numbers below are from a fictional example, not a client engagement.

## Run the sample

Use Python 3.11 or newer from the repository root. Everything runs locally with the standard library.

```sh
python ledger_match.py
python -m unittest -v
```

Open **`output/review.html`** in a browser. Select **Review**, then search for **INV-106**. Both €320 payments appear. The totals at the top stay fixed so you can compare the filtered rows with the full batch.

| Evidence in the sample | Decision | Reason |
| --- | --- | --- |
| PAY-01 quotes INV-101 for €1,240.00 | Matched | One claimant, same currency and exact amount |
| PAY-02 has no reference and two €86.50 candidates | Review | Either invoice could fit |
| PAY-03 pays €525.00 against a €530.00 invoice | Review | The €5.00 difference needs an explanation |
| PAY-05 and PAY-06 both quote INV-106 | Review both | File order cannot decide which payment wins |
| PAY-07 quotes an unknown invoice | Unmatched | An explicit reference takes priority over amount |

The sample accounts for all **€3,265.49** received. Three matches total €1,579.99, five payments under review total €1,656.50 and one unmatched payment accounts for €29.00. Five of the eight invoices remain open.

## Use another pair of exports

```sh
python ledger_match.py --invoices examples/invoices.csv --payments examples/payments.csv --out audit
```

Use a dedicated output directory. A successful run replaces the three report files there. A validation error stops the run before writing reports. If a prior run exists, its files remain in place.

| File | Required header, in order |
| --- | --- |
| [Invoices](examples/invoices.csv) | `invoice_id,currency,amount` |
| [Payments](examples/payments.csv) | `payment_id,currency,amount,reference` |

- Use UTF-8 comma-separated files. A byte order mark is accepted. Identifiers are unique within each file and compared case-sensitively after trimming surrounding whitespace.
- An ID starts with an ASCII letter or digit and may include dots, slashes, underscores and hyphens. Maximum length is 64 characters. The reference field may be blank.
- Use positive amounts with exactly two decimals, up to 12 digits before the decimal point. EUR, USD, GBP and BRL are supported. Calculations use integer cents. Each currency has separate totals.
- `decisions.csv` records every payment, its original reference, candidates and reason. `open_invoices.csv` retains every invoice without an exact match. The HTML view has no remote dependencies.

## Why two passes matter

The [matching function](ledger_match.py) counts every explicit claim before considering a payment. A claimed invoice is reserved even when its amount or currency conflicts. Only unclaimed invoices can be suggested for a blank reference. Even a single amount-only candidate needs a human decision.

The [test suite](test_ledger.py) tries all 24 orderings of a four-payment conflict, checks currency separation and compares the exports against the checked-in examples. Try changing PAY-09's blank reference to `INV-108` in a copy. One €405.00 payment moves from review to matched while the total received stays fixed.

## Scope

Designed for small, one-to-one export reviews that fit in memory. Candidate lists can grow quickly when many invoices share an amount. Split payments, refunds, exchange rates and bank fees need separate rules. The program produces review files only. It never posts ledger entries, sends messages or edits accounting records.

This independent demo uses fictional data.
