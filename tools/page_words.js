// Print every distinct English word that a reader can see in the given issue pages (one per line).
// Usage: node tools/page_words.js issues/*.html
const fs = require('fs'), vm = require('vm');
const out = new Set();
const add = s => { for (const m of String(s).replace(/<[^>]+>/g, ' ').replace(/&[a-z]+;/g, ' ').matchAll(/[A-Za-z][A-Za-z0-9’'\-]*/g)) out.add(m[0].replace(/[’'\-]+$/, '')); };
const walk = v => { if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === 'object') Object.values(v).forEach(walk); else if (typeof v === 'string' && !/^\/.*\/$/.test(v)) add(v.replace(/\[\[([^|\]]+)\|[^\]]*\]\]/g, '$1')); };
for (const f of process.argv.slice(2)) {
  const h = fs.readFileSync(f, 'utf8');
  const body = h.slice(h.indexOf('<body'), h.indexOf('<script>'));
  add(body.replace(/<a\b[\s\S]*?<\/a>/g, ' '));
  for (const [re, name] of [[/const L=(\{[\s\S]*?\n\});\s*\nconst V=/, 'L'], [/const V=(\[[\s\S]*?\]);\s*\nconst GR=/, 'V'], [/const GR=(\{[\s\S]*?\}\]?\]?\});/, 'GR']]) {
    const m = h.match(re); if (m) { try { walk(vm.runInNewContext('(' + m[1] + ')')); } catch (e) {} }
  }
}
process.stdout.write([...out].sort().join('\n') + '\n');
