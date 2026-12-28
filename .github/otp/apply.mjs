// Fetches a password change that was approved by email code, checks its shape, and swaps the lock.
// Everything handled here is already encrypted. No password or key passes through.
import fs from 'node:fs';
const html = fs.readFileSync('index.html', 'utf8'), KRE = /const K=(\{[^{}]*\}),E=/;
const url = (html.match(/const G="(https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec)"/) || [])[1] || process.env.OTP_TEST_URL;
if (!url) { console.log('No code service set'); process.exit(0); }
const get = async a => (await fetch(url + '?a=' + a)).json();
const out = s => { console.log(s); if (process.env.GITHUB_OUTPUT) fs.appendFileSync(process.env.GITHUB_OUTPUT, s + '\n'); };
if (process.argv[2] === 'check') {
  const want = JSON.parse(fs.readFileSync('version.json', 'utf8')).v, site = process.env.SITE_TEST_URL || 'https://patelalgo.github.io/';
  for (let i = 0; i < 40; i++) {
    const v = await fetch(site + 'version.json?t=' + Date.now()).then(r => r.json()).then(j => j.v).catch(() => '');
    if (v === want) break;
    await new Promise(r => setTimeout(r, 10000));
  }
  await get('check'); process.exit(0);
}
let p; try { p = await get('pending'); } catch { console.log('Code service did not answer'); process.exit(0); }
if (!p.ok || p.none || !p.K) { console.log('Nothing to do'); process.exit(0); }
const cur = JSON.parse(fs.readFileSync('version.json', 'utf8')).v;
out('pending=yes');
if (cur !== p.base) { console.log('Site version moved on, skipped'); process.exit(0); }
const B = /^[A-Za-z0-9+/]+={0,2}$/, good = (o, k) => o && Object.keys(o).sort().join() === k && Object.values(o).every(x => typeof x === 'string' && B.test(x));
if (!good(p.K, 'i,k,p,s') || !good(p.app, 'd,i,w') || !/^\d{14}$/.test(p.v) || p.v <= cur || !KRE.test(html)) throw Error('Bad data');
const { K, app, v } = p;
fs.writeFileSync('index.html', html.replace(KRE, () => 'const K=' + JSON.stringify({ s: K.s, i: K.i, k: K.k, p: K.p }) + ',E='));
fs.writeFileSync('app.json', JSON.stringify({ v, i: app.i, w: app.w, d: app.d }));
fs.writeFileSync('version.json', JSON.stringify({ v }));
out('changed=yes');
