"""Show how much exact repeats would change net sales, by currency."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from report import read_exports, reconcile, to_cents, money, write


def impact(daily, audit):
    totals = defaultdict(lambda: [0, 0, 0, 0])
    for row in daily:
        totals[row['currency']][0] += row['net']
    for row in audit:
        if row['status'] == 'duplicate':
            data = totals[row['currency']]
            data[1 if row['kind'] == 'sale' else 2] += to_cents(row['amount'])
            data[3] += 1
    for currency, (net, sales, refunds, count) in sorted(totals.items()):
        yield (currency, count, money(sales), money(refunds), money(net + sales - refunds),
               money(net), money(sales - refunds))


def generate(files, out):
    daily, audit = reconcile(read_exports(files))
    write(out, daily, audit)
    with (out / 'repeat-impact.csv').open('x', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(('currency', 'repeat_rows', 'repeat_sales', 'repeat_refunds',
                    'net_if_repeats_counted', 'net_counted_once', 'net_difference'))
        w.writerows(impact(daily, audit))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files', type=Path, nargs='+')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    try:
        generate(args.files, args.out)
    except (OSError, csv.Error, ValueError) as exc:
        parser.error(str(exc))
