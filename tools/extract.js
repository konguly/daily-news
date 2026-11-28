// Print the English reading text of one issue page, per level, in the same
// order the page reads it aloud: title, subtitle, lead, then each section's
// English heading and paragraph, plus the vocabulary words (key "vocab") and their example sentences (key "examples"). Usage: node tools/extract.js issues/DATE.html
const fs = require('fs'), vm = require('vm');
const h = fs.readFileSync(process.argv[2], 'utf8');
const strip = s => s.replace(/<[^>]+>/g, '')
  .replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
  .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&nbsp;/g, ' ').trim();
const pick = re => { const m = h.match(re); if (!m) throw new Error('missing ' + re); return strip(m[1]); };
const hl = pick(/id="hl"[^>]*>([\s\S]*?)<\/h2>/);
const sub = pick(/id="sub"[^>]*>([\s\S]*?)<\/p>/);
const m = h.match(/const L=(\{[\s\S]*?\n\});\s*\nconst V=/);
if (!m) throw new Error('content object L not found');
const L = vm.runInNewContext('(' + m[1] + ')');
const G = s => s.replace(/\[\[([^|\]]+)\|([^\]]+)\]\]/g, '$1');
const out = {};
for (const k of Object.keys(L)) {
  const d = L[k];
  out[k] = [hl, sub, d.lead, ...d.secs.flatMap(s => [s[0], G(s[2])])];
}
const mv = h.match(/const V=(\[[\s\S]*?\]);\s*\nconst GR=/);
if (mv) {
  const V = vm.runInNewContext('(' + mv[1] + ')');
  out.vocab = V.map(v => String(v[0]));
  out.examples = V.map(v => String(v[6] || '').replace(/[{}]/g, ''));
}
process.stdout.write(JSON.stringify(out));
