// List English words in an issue that the tap-to-translate dictionary cannot explain.
// Usage: node tools/dict_missing.js issues/DATE.html
// Add a gloss for each real word or name it prints to dict/extra.json ("word":"n. 中文（說明）"), keys in lowercase.
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const root = path.join(__dirname, '..');
const words = execFileSync('node', [path.join(__dirname, 'page_words.js'), ...process.argv.slice(2)], { encoding: 'utf8' }).split('\n').filter(Boolean);
const extra = JSON.parse(fs.readFileSync(path.join(root, 'dict/extra.json'), 'utf8'));
const files = {};
const look = k => {
  if (extra[k] != null) return true;
  const f = /^[a-z]/.test(k) ? k[0] : '_';
  if (!(f in files)) { try { files[f] = JSON.parse(fs.readFileSync(path.join(root, 'dict', f + '.json'), 'utf8')); } catch (e) { files[f] = {}; } }
  return files[f][k] != null;
};
const SUF = [[/ies$/, 'y'], [/ied$/, 'y'], [/ves$/, 'f'], [/es$/, ''], [/s$/, ''], [/([a-z])\1ed$/, '$1'], [/ed$/, 'e'], [/ed$/, ''], [/([a-z])\1ing$/, '$1'], [/ing$/, 'e'], [/ing$/, ''], [/ier$/, 'y'], [/iest$/, 'y'], [/er$/, ''], [/est$/, ''], [/ly$/, '']];
const ok = k => look(k) || SUF.some(([re, to]) => re.test(k) && k.replace(re, to).length > 1 && look(k.replace(re, to))) || (k.includes('-') && k.split('-').filter(Boolean).every(ok));
const miss = new Set();
for (const w of words) {
  if (!/[a-z]{2,}/i.test(w) || /\d/.test(w)) continue;
  const k = w.replace(/’/g, "'").toLowerCase().replace(/'s$/, '').replace(/'$/, '');
  if (!ok(k)) miss.add(k);
}
process.stdout.write([...miss].sort().join('\n') + (miss.size ? '\n' : ''));
