const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

(async () => {
  const root = path.join(__dirname, '..');
  const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
  const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
  const elements = Object.fromEntries(['refresh','gen','stamp','list','q'].map(
    id => ['#' + id, {innerHTML:'', textContent:'', addEventListener(){}}]));
  const date = '2099-12-31';
  const rows = [
    {n:'Wrong next-case link', d:date, p:'See site', w:'Unsafe source', u:'https://claimwatch.org/settlements/another-settlement'},
    {n:'Other source', d:date, p:'See site', w:'Check terms', u:'https://example.com/settlement'},
    {n:'Curated with no URL', d:date, p:'See site', w:'Check terms'},
  ];
  const context = vm.createContext({
    document:{querySelector:s=>elements[s]},
    fetch:async()=>({ok:true,json:async()=>({items:rows,generated_at:new Date().toISOString()})}),
  });
  // The script calls load() at startup; await that same promise.
  await vm.runInContext(script, context);
  assert.doesNotMatch(elements['#list'].innerHTML, /Wrong next-case link/);
  assert.match(elements['#list'].innerHTML, /Other source/);
  assert.match(elements['#list'].innerHTML, /Curated with no URL/);
  assert.match(html, /ClaimWatch: no-proof settlements \(manual verification only\)/);
  console.log('Stale snapshot guard passed');
})().catch(err => { console.error(err); process.exitCode=1; });
