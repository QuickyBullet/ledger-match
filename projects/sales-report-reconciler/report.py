"""Create a traceable daily sales and refund report from repeated CSV exports."""
import argparse
import csv
import html
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

FIELDS = ("transaction_id", "date", "location", "currency", "kind", "amount")
CURRENCIES = {"USD", "EUR", "GBP", "BRL"}


def money(cents):
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def to_cents(value):
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,9})\.[0-9]{2}", value):
        raise ValueError("Use positive amount with exactly two decimal places")
    a, b = value.split(".")
    result = int(a) * 100 + int(b)
    if result == 0:
        raise ValueError("Zero transaction amount")
    return result


MAX_ROWS = 50_000
MAX_FILES = 5
MAX_BYTES = 25_000_000
MAX_COLUMNS = 30


def read_exports(paths):
    paths = list(map(Path, paths))
    if not 1 <= len(paths) <= MAX_FILES:
        raise ValueError("Choose 1 to 5 exports")
    if sum(p.stat().st_size for p in paths) > MAX_BYTES:
        raise ValueError("Exports exceed 25 MB combined")
    rows = []
    layout = None
    for source, path in enumerate(paths, 1):
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.reader(f, strict=True)
            names = tuple(next(reader, ()))
            if (len(names) > MAX_COLUMNS or not set(FIELDS).issubset(names)
                    or len(set(names)) != len(names) or any(not n.strip() for n in names)):
                raise ValueError(f"Export {source}: check required fields and unique headers (30 columns max)")
            if layout is not None and names != layout:
                raise ValueError(f"Export {source}: use the same headers in the same order")
            layout = names
            indices = [names.index(k) for k in FIELDS]
            extra = [i for i, name in enumerate(names) if name not in FIELDS]
            for row in reader:
                if len(rows) >= MAX_ROWS:
                    raise ValueError("Exports exceed 50,000 total data rows")
                if len(row) != len(names):
                    raise ValueError(f"Export {source}, line {reader.line_num}: wrong column count")
                rows.append({"source": source, "line": reader.line_num,
                             "_extra": tuple(row[i] for i in extra),
                             **{k: row[i] for k, i in zip(FIELDS, indices)}})
    return rows


def validate(row):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", row["transaction_id"]):
        raise ValueError("INVALID_ID")
    try:
        dt = date.fromisoformat(row["date"])
        if dt.isoformat() != row["date"]:
            raise ValueError()
    except ValueError:
        raise ValueError("INVALID_DATE") from None
    loc = row["location"]
    if not loc or loc != loc.strip() or len(loc) > 80 or any(ord(x) < 32 for x in loc):
        raise ValueError("INVALID_LOCATION")
    if row["currency"] not in CURRENCIES:
        raise ValueError("INVALID_CURRENCY")
    if row["kind"] not in {"sale", "refund"}:
        raise ValueError("INVALID_KIND")
    try:
        return to_cents(row["amount"])
    except ValueError:
        raise ValueError("INVALID_AMOUNT") from None


def reconcile(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["transaction_id"]].append(row)
    daily = defaultdict(lambda: [0, 0, 0, 0])
    audit = []
    for tid, group in sorted(groups.items()):
        group = sorted(group, key=lambda r: (r["source"], r["line"]))
        signatures = {(tuple(r[k] for k in FIELDS), r.get("_extra", ())) for r in group}
        if len(signatures) > 1:
            for r in group:
                audit.append({**r, "status": "review", "reason": "ID_CONFLICT"})
            continue
        try:
            cents = validate(group[0])
        except ValueError as e:
            for r in group:
                audit.append({**r, "status": "review", "reason": str(e)})
            continue
        r = group[0]
        summary = daily[(r["date"], r["location"], r["currency"])]
        # Separate sales/refunds; net is gross minus refunds.
        if r["kind"] == "sale":
            summary[0] += cents
            summary[2] += 1
        else:
            summary[1] += cents
            summary[3] += 1
        audit.append({**r, "status": "accepted", "reason": ""})
        for duplicate in group[1:]:
            audit.append({**duplicate, "status": "duplicate", "reason": "EXACT_REPLAY"})
    report = []
    for (day, location, currency), (gross, refund, sale_count, refund_count) in sorted(daily.items()):
        report.append({"date": day, "location": location, "currency": currency, "gross": gross,
                       "refunds": refund, "net": gross - refund, "sale_count": sale_count,
                       "refund_count": refund_count})
    return report, sorted(audit, key=lambda r: (r["source"], r["line"]))


def fmt(value):
    s = str(value)
    if s.lstrip()[:1] in ("=", "+", "-", "@") or s[:1] in ("\t", "\r", "\n"):
        return "'" + s
    return s


def render(report, audit):
    esc = lambda v: html.escape(str(v))
    totals = defaultdict(lambda: [0, 0, 0])
    for r in report:
        for i, k in enumerate(("gross", "refunds", "net")):
            totals[r["currency"]][i] += r[k]
    cards = "".join(f'<div class="card"><span>{esc(c)} · net</span><b>{money(v[2])}</b><small>Sales {money(v[0])} · Refunds {money(v[1])}</small></div>' for c, v in sorted(totals.items()))
    rows = "".join("<tr>" + "".join(f"<td>{esc(v)}</td>" for v in
                    (r["date"], r["location"], r["currency"], money(r["gross"]), money(r["refunds"]), money(r["net"]))) + "</tr>" for r in report)
    exceptions = "".join("<tr>" + "".join(f"<td>{esc(r[k])}</td>" for k in
                         ("source", "line", "transaction_id", "status", "reason")) + "</tr>" for r in audit if r["status"] != "accepted")
    counts = {s: sum(r["status"] == s for r in audit) for s in ("accepted", "duplicate", "review")}
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Daily sales report</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f7fb;color:#1c3147;font:16px/1.5 system-ui,sans-serif}}main{{max-width:1050px;margin:auto;padding:38px 20px}}h1{{font-size:clamp(30px,5vw,48px);line-height:1.1;margin:0}}h2{{margin:28px 0 12px}}p,small,span{{color:#52677c}}.cards{{display:flex;flex-wrap:wrap;gap:12px;margin:22px 0}}.card{{background:#fff;border:1px solid #dee5ee;border-radius:12px;padding:17px;flex:1;min-width:200px}}.card b{{font-size:32px;display:block}}.row{{overflow:auto}}table{{border-collapse:collapse;width:100%;background:#fff}}td,th{{padding:11px;text-align:left;border-bottom:1px solid #e1e6ef;white-space:nowrap}}th{{background:#223e5b;color:#fff}}.note{{background:#e5eef7;border-radius:8px;padding:15px}}footer{{font-size:13px;color:#52677c}}
</style><main><h1>Daily sales &amp; refunds</h1><p>Repeated exports checked. Conflicts excluded pending review. Currency totals stay separate.</p><div class="cards">{cards}</div>
<p class="note">{len(audit)} source rows · {counts['accepted']} accepted · {counts['duplicate']} exact replays · {counts['review']} need review.</p>
<h2>Daily results by location</h2><div class="row"><table><thead><tr><th>Date</th><th>Location</th><th>Currency</th><th>Sales</th><th>Refunds</th><th>Net</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>Excluded source rows</h2><div class="row"><table><thead><tr><th>Export</th><th>Line</th><th>Transaction</th><th>Decision</th><th>Reason</th></tr></thead><tbody>{exceptions}</tbody></table></div>
<footer><p>Amounts reflect accepted input transactions only. Reconcile the held rows and compare with your authoritative records before financial use.</p></footer></main></html>"""


def monthly(report):
    buckets = defaultdict(lambda: [0, 0, 0, 0, 0])
    for r in report:
        bucket = buckets[r["date"][:7], r["currency"]]
        for i, key in enumerate(("gross", "refunds", "net", "sale_count", "refund_count")):
            bucket[i] += r[key]
    for (month, currency), (gross, refunds, net, sales, returns) in sorted(buckets.items()):
        yield month, currency, money(gross), money(refunds), money(net), sales, returns


def write(out, report, audit):
    out.mkdir(parents=True)
    cols = ("date", "location", "currency", "gross", "refunds", "net", "sale_count", "refund_count")
    with (out / "daily.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in report:
            w.writerow([money(r[k]) if k in ("gross", "refunds", "net") else fmt(r[k]) for k in cols])
    with (out / "monthly.csv").open("x", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(("month", "currency", "gross", "refunds", "net", "sale_count", "refund_count"))
        w.writerows(monthly(report))
    cols = ("source", "line", *FIELDS, "status", "reason")
    with (out / "audit.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows([fmt(r[k]) for k in cols] for r in audit)
    (out / "report.html").write_text(render(report, audit), encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("exports", nargs="+", type=Path)
    p.add_argument("--out", type=Path, default=Path("output"))
    args = p.parse_args(argv)
    try:
        if args.out.exists():
            raise ValueError("Choose a fresh output folder")
        report, audit = reconcile(read_exports(args.exports))
        write(args.out, report, audit)
    except (OSError, csv.Error, ValueError) as e:
        print(f"Cannot create report: {e}", file=sys.stderr)
        return 2
    print(f"{len(audit)} source rows; {sum(r['status']=='accepted' for r in audit)} accepted; {len(report)} daily groups")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
