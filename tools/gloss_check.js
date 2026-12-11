// Check gloss/DATE.json against the issue page: every tappable word needs a gloss, and each gloss must be well-formed.
// Usage: node tools/gloss_check.js issues/DATE.html gloss/DATE.json
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const [page, file] = process.argv.slice(2);
let g;
try { g = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { console.log('BAD JSON: ' + e.message); process.exit(1); }
const need = JSON.parse(execFileSync('node', [path.join(__dirname, 'gloss_words.js'), page, '/dev/null'], { encoding: 'utf8' }));
const missing = Object.keys(need).filter(k => g[k] == null);
const bad = Object.entries(g).filter(([k, v]) => typeof v !== 'string' || !/^[a-z][a-z .\/-]*\. \S/.test(v) || v.length > 160 || /[㐀-鿿]/.test(v) || k !== k.toLowerCase());
const extra = Object.keys(g).filter(k => need[k] == null);
console.log(Object.keys(need).length + ' words, ' + missing.length + ' missing, ' + bad.length + ' badly formed, ' + extra.length + ' not on the page');
if (missing.length) console.log('missing: ' + missing.join(' '));
if (bad.length) console.log('bad: ' + bad.map(([k, v]) => k + ' = ' + JSON.stringify(v)).join('\n     '));
if (extra.length) console.log('not on page (ok to keep): ' + extra.join(' '));
process.exit(missing.length || bad.length ? 1 : 0);
