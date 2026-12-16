"""Static, offline audit view. The source data never leaves the browser."""
from collections import Counter
from html import escape


def fmt(cents):
    return f"{cents // 100:,}.{cents % 100:02d}"


def render(results, open_count):
    rows = []
    totals = Counter()
    counts = Counter()
    for d in results:
        p = d.payment
        totals[p.currency, d.status] += p.cents
        counts[d.status] += 1
        cells = [p.key, p.reference or "—", f"{p.currency} {fmt(p.cents)}",
                 " · ".join(d.candidates) or "—", d.reason]
        values = "".join(f"<td>{escape(value)}</td>" for value in cells)
        rows.append(f'<tr data-state="{d.status}">{values}<td><b>{d.status}</b></td></tr>')
    summaries = []
    for c in sorted({d.payment.currency for d in results}):
        paid, review, missing = (totals[c, s] for s in ("Matched", "Review", "Unmatched"))
        summaries.append(f"""<section><div>Total received<strong>{c} {fmt(paid+review+missing)}</strong></div>
        <div>Matched<strong>{fmt(paid)}</strong></div><div>Review<strong>{fmt(review)}</strong></div>
        <div>Unmatched<strong>{fmt(missing)}</strong></div></section>""")
    filters = "".join(f'<button aria-pressed="{str(i == 0).lower()}" data-filter="{s}">{s} · {n}</button>'
                      for i, (s, n) in enumerate([("All", len(results))] +
                      [(s, counts[s]) for s in ["Review", "Unmatched", "Matched"]]))
    return HEAD + f"""
    <main><header><span>◩ &nbsp; LEDGER MATCH</span><span>LOCAL REPORT &nbsp; / &nbsp; {open_count} OPEN INVOICES</span></header>
    <h1>Payment reconciliation</h1>
    <p>Only unique references with matching amounts and currencies qualify for a match.</p>
    {''.join(summaries)}
    <nav>{filters}<input type="search" placeholder="Search ID or reason" aria-label="Search payments"></nav>
    <div class="scroll"><table><thead><tr><th>Payment</th><th>Reference</th><th>Amount</th>
    <th>Candidate invoices</th><th>Reason</th><th>Decision</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table></div>
    <footer><output aria-live="polite"></output> · Totals include every payment. No accounting entries were posted.</footer>
    </main>""" + SCRIPT


HEAD = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ledger Match | Payment reconciliation</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#132f39;background:#f6f6f1;font:15px/1.5 system-ui,sans-serif}
main{margin:auto;max-width:1170px;padding:3.5vw 3vw}
header,nav,section{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
header{justify-content:space-between;font:700 12px monospace;letter-spacing:1px;color:#106955}
header span:last-child{color:#54626a;font-size:11px}
h1{font-size:clamp(30px,4vw,49px);letter-spacing:-.055em;line-height:1.12;margin:34px 0 6px}
p,footer{color:#516067;margin:0 0 26px}footer{margin-top:16px;font-size:13px}
section{background:#113943;color:#bcdbdc;border-radius:14px;padding:24px;margin:10px 0;font-size:13px}
section div{flex:1;min-width:140px}section div:first-child{flex:1.5;min-width:195px}
strong{display:block;color:white;font-size:25px;font-variant-numeric:tabular-nums}
section div:nth-child(2) strong{color:#88ebbf}section div:nth-child(3) strong{color:#ffda8d}
nav{margin:30px 0 14px;gap:6px}
input,button{font:600 13px system-ui;border:1px solid #d6dcda;padding:10px 14px;background:white;border-radius:8px;color:inherit}
button{cursor:pointer}button[aria-pressed=true]{color:white;background:#136450;border-color:#136450}
input{margin-left:auto;font-weight:400;min-width:180px}
.scroll{overflow:auto;border:1px solid #d9e0df;border-radius:12px}
table{border-collapse:collapse;background:white;width:100%;text-align:left;font-size:14px}
th,td{padding:13px 15px;border-bottom:1px solid #e4e9e7;white-space:nowrap}
th{background:#e8edea;color:#546569;font-size:12px}td:nth-child(3),th:nth-child(3){text-align:right;font-variant-numeric:tabular-nums}
td:first-child{font:600 13px monospace}tr:hover{background:#fafbf6}
b{display:inline-block;color:#17604a;background:#dcf6e9;font-size:12px;border-radius:6px;padding:4px 9px}
[data-state=Review] b{background:#fff0d2;color:#764500}[data-state=Unmatched] b{background:#f9e1df;color:#932e30}
@media(max-width:680px){input{width:100%}main{padding:22px 12px}section{padding:14px}strong{font-size:20px}}
</style>"""

SCRIPT = """<script>
const controls=document.querySelectorAll('button'), search=document.querySelector('input');
let state='All';
function update(){
  let shown=0;
  for(const row of document.querySelectorAll('tbody tr')){
    row.hidden=(state!=='All' && row.dataset.state!==state) ||
      !row.textContent.toLowerCase().includes(search.value.trim().toLowerCase());
    if(!row.hidden)shown++;
  }
  document.querySelector('output').textContent=shown+' shown';
}
controls.forEach(btn=>btn.onclick=()=>{
  state=btn.dataset.filter;
  controls.forEach(other=>other.setAttribute('aria-pressed',String(other===btn)));
  update();
});
search.oninput=update;
update();
</script></html>"""
