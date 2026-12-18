// Run with Node 18+ from this directory. No packages needed.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const code = fs.readFileSync('dashboard.html','utf8').split('<script>')[1].split('</script>')[0];
new vm.Script(code);
const {check, sample, totals, parse, capacityDemo, monthlyRows, csvCell} = vm.runInNewContext(code.split('const el=id=>')[0]+'\n;({check,sample,totals,parse,capacityDemo,monthlyRows,csvCell})');
const rows = check(sample);
const audit = fs.readFileSync('examples/audit.csv','utf8').trim().split(/\r?\n/).slice(1);
assert.deepEqual(Array.from(rows, r=>r.status), audit.map(line=>line.split(',')[8]));
assert.equal(rows.length, 11);
assert.equal(rows[6].decision, 'Repeat of 1 / 3');
assert.equal(totals(rows,'USD').net,23050n);
assert.equal(totals(rows,'USD').count,4);
assert.equal(totals(rows,'USD').delta,2550n);
assert.equal(totals(rows,'EUR').net,4500n);
assert.equal(totals(rows,'USD','North').net,15050n);
assert.equal(totals(rows,'USD','','2026-12-02','2026-12-02').net,3500n);
const h=sample[0].split('\n')[0]+'\n';
const refund='R,2024-02-29,"Main, ""West""",USD,refund,3.01\n';
const r=check(['\uFEFF'+h+refund,h+refund]);
assert.equal(r[0].location,'Main, "West"');
assert.equal(totals(r,'USD').delta,-301n);
assert.equal(totals(r,'USD').net,-301n);
assert.equal(check([h+refund,h+refund.replace('3.01','3.02')]).filter(i=>i.status==='review').length,2);
assert.equal(check([h+refund.replace('2024','2025'),h])[0].status,'review');
assert.throws(()=>parse('bad\n',1));
assert.throws(()=>parse(h+'"open',1));
const large=h+Array.from({length:500},(_,i)=>i+',2026-01-01,X,USD,sale,9999999999.99\n').join('');
const result=totals(check([large,large]),'USD');
assert.equal(result.net,499999999999500n);
assert.equal(result.delta,result.net);
assert.equal(result.repeats,500);

const files=capacityDemo();
const batch=check(files);
const calc=totals(batch,'USD');
assert.equal(batch.length,50000);
assert.equal(calc.count,49000);
assert.equal(calc.repeats,1000);
assert.equal(calc.net,49000000n);
assert.equal(calc.delta,1000000n);
assert.equal(monthlyRows(batch).length,3);
assert.equal(monthlyRows(batch)[1][4],'245000.00');
assert.throws(()=>check([...files,files[0]]),/1 to 5/);
assert.throws(()=>check([files.join('\n')]),/50,000/);
assert.throws(()=>check([...files.slice(0,4),files[4]+'\n'+files[4].split('\n')[1]]),/50,000/);
const massive=h+Array.from({length:50000},(_,i)=>i+',2026-01-01,X,USD,sale,9999999999.99\n').join('');
assert.equal(totals(check([massive]),'USD').net,49999999999950000n);
assert.equal(monthlyRows(check([h+refund]))[1][4],'-3.01');
assert.equal(csvCell('=1'),'"\'=1"');
const extra='tag,'+h+'one,'+refund;
assert.equal(check([extra,extra.replace('one,','two,')])[0].status,'review');
assert.throws(()=>check([h,extra]),/same headers/);
assert.throws(()=>check(['extra,'+files[0]]),/columns/);
assert.throws(()=>check(['date,'+h]),/headers/);
console.log('Dashboard OK: 50,000 rows, 49,000 accepted, 1,000 repeats, net USD 490,000.00.');
// Exercise UI callbacks with small in-memory test doubles, without network or a browser.
const markup=fs.readFileSync('dashboard.html','utf8').split('<script>')[0];
const controls=new Map();
class Element {
  constructor(){this.value='';this.children=[];this.style={}}
  replaceChildren(...children){this.children=children;this.value=children[0]?.value??''}
  replaceWith(child){controls.set(child.id,child)}
  append(...children){this.children.push(...children)}
  insertRow(){const row=new Element();this.append(row);return row}
  insertCell(){return new Element()}
}
for(const m of markup.matchAll(/\bid="([^"]+)"/g))controls.set(m[1],new Element());
const get=id=>controls.get(id);
vm.runInNewContext(code,{
  document:{getElementById:get,createElement:()=>new Element()},
  Option:class {constructor(label,value){this.value=value}}
});
assert.equal(get('net').textContent,'230.50');
get('stress').onclick();
assert.equal(get('net').textContent,'490,000.00');
assert.equal(get('rows').children.length,100);
get('next').onclick();
assert.match(get('trail').textContent,/101–200/);
get('lookup').value='TX-0';
get('lookup').oninput();
assert.equal(get('rows').children.length,2);
get('reset').onclick();
assert.equal(get('net').textContent,'230.50');
console.log('Controls OK: sample, capacity demo, paging, ID lookup and reset.');
