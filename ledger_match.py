"""Conservative one-to-one reconciliation for positive, two-decimal amounts."""
import argparse
import csv
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from report import render


@dataclass(frozen=True)
class Row:
    key: str
    currency: str
    cents: int
    reference: str = ""


@dataclass(frozen=True)
class Decision:
    payment: Row
    reason: str
    candidates: tuple[str, ...]

    @property
    def status(self):
        if self.reason == "Exact reference":
            return "Matched"
        return "Review" if self.candidates else "Unmatched"


def money(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def read_rows(path, source):
    columns = ["invoice_id" if source == "invoice" else "payment_id", "currency", "amount"]
    if source == "payment":
        columns.append("reference")
    rows = []
    seen = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, strict=True)
        if next(reader, None) != columns:
            raise ValueError(f"{path}: expected columns {columns}")
        for line in reader:
            where = f"{path} line {reader.line_num}"
            if len(line) != len(columns):
                raise ValueError(f"{where}: wrong column count")
            key, currency, amount, *rest = [value.strip() for value in line]
            ref = rest[0] if rest else ""
            for token in (key, *([ref] if ref else [])):
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,63}", token):
                    raise ValueError(f"{where}: invalid identifier")
            if key in seen:
                raise ValueError(f"{where}: duplicate ID {key}")
            seen.add(key)
            if currency not in {"EUR", "USD", "GBP", "BRL"}:
                raise ValueError(f"{where}: unsupported currency")
            if not re.fullmatch(r"[0-9]{1,12}\.[0-9]{2}", amount):
                raise ValueError(f"{where}: expected a positive amount like 12.50")
            cents = int(amount.replace(".", ""))
            if cents == 0:
                raise ValueError(f"{where}: zero amount")
            rows.append(Row(key, currency, cents, ref))
    return rows


def reconcile(invoices, payments):
    """An explicit reference blocks weaker claims, even when its amount differs."""
    by_id = {row.key: row for row in invoices}
    claims = Counter(p.reference for p in payments if p.reference)
    available = defaultdict(list)
    for inv in invoices:
        if inv.key not in claims:
            available[inv.currency, inv.cents].append(inv.key)
    for keys in available.values():
        keys.sort()

    results = []
    for p in sorted(payments, key=lambda row: row.key):
        if not p.reference:
            candidates = tuple(available[p.currency, p.cents])
            reason = ("No candidate" if not candidates else
                      "Missing reference" if len(candidates) == 1 else "Ambiguous amount")
        elif p.reference not in by_id:
            reason, candidates = "Unknown reference", ()
        else:
            inv = by_id[p.reference]
            candidates = (inv.key,)
            if claims[inv.key] > 1:
                reason = "Competing payments"
            elif inv.currency != p.currency:
                reason = "Currency conflict"
            elif inv.cents != p.cents:
                reason = "Amount conflict"
            else:
                reason = "Exact reference"
        results.append(Decision(p, reason, candidates))
    return results


def export(invoices, results, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    settled = {d.candidates[0] for d in results if d.status == "Matched"}
    with (out / "decisions.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["payment_id", "currency", "amount", "reference", "status", "reason", "candidate_invoices"])
        for d in results:
            p = d.payment
            writer.writerow([p.key, p.currency, money(p.cents), p.reference,
                             d.status, d.reason, " | ".join(d.candidates)])
    with (out / "open_invoices.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["invoice_id", "currency", "amount"])
        for inv in sorted(invoices, key=lambda row: row.key):
            if inv.key not in settled:
                writer.writerow([inv.key, inv.currency, money(inv.cents)])
    (out / "review.html").write_text(render(results, len(invoices) - len(settled)), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--invoices", type=Path, default=Path("examples/invoices.csv"))
    parser.add_argument("--payments", type=Path, default=Path("examples/payments.csv"))
    parser.add_argument("--out", type=Path, default=Path("output"))
    args = parser.parse_args()
    targets = { (args.out / name).resolve() for name in ("decisions.csv", "open_invoices.csv", "review.html") }
    if targets & {args.invoices.resolve(), args.payments.resolve()}:
        parser.error("Use a separate output folder to preserve the input files.")
    try:
        invoices = read_rows(args.invoices, "invoice")
        payments = read_rows(args.payments, "payment")
        results = reconcile(invoices, payments)
        export(invoices, results, args.out)
    except (ValueError, OSError, csv.Error) as exc:
        parser.error(str(exc))
    print(dict(Counter(d.status for d in results)))
    print((args.out / "review.html").resolve())


if __name__ == "__main__":
    main()
