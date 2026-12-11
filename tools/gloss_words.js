// For one issue, list every word a reader can tap, with up to two sentences from the page where it is used.
// The English meaning box (shown when Chinese notes are off) needs one gloss per word in gloss/DATE.json.
// Usage: node tools/gloss_words.js issues/DATE.html [gloss/DATE.json]
//   prints JSON {key: ["sentence", ...]} for the keys that the gloss file (if given) does not have yet.
const fs = require('fs'), vm = require('vm');
const f = process.argv[2], rd = p => { try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch (e) { return {}; } };
const have = Object.assign(rd(require('path').join(__dirname, '..', 'gloss', 'common.json')), rd(process.argv[3]));
const h = fs.readFileSync(f, 'utf8');
const key = w => w.replace(/’/g, "'").toLowerCase().replace(/'s$/, '').replace(/'$/, '');
const plain = s => String(s).replace(/\[\[([^|\]]+)\|[^\]]*\]\]/g, '$1').replace(/<[^>]+>/g, ' ').replace(/&[a-z]+;/g, ' ').replace(/[{}]/g, '').replace(/\s+/g, ' ').trim();
const segs = [];
const walk = v => { if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === 'object') Object.values(v).forEach(walk); else if (typeof v === 'string' && !/^\/.*\/$/.test(v)) segs.push(plain(v)); };
for (const re of [/const L=(\{[\s\S]*?\n\});\s*\nconst V=/, /const V=(\[[\s\S]*?\]);\s*\nconst GR=/, /const GR=(\{[\s\S]*?\]\]\});/]) {
  const m = h.match(re); if (m) walk(vm.runInNewContext('(' + m[1] + ')'));
}
const body = h.slice(h.indexOf('<body'), h.indexOf('<script>')).replace(/<a\b[\s\S]*?<\/a>/g, ' ').replace(/<(small|span) class="zh[^"]*"[^>]*>[\s\S]*?<\/\1>/g, ' ').replace(/<small>[\s\S]*?<\/small>/g, ' ');
for (const part of body.split(/<\/(?:p|li|div|h[1-6]|b|span|td|th|button)>/)) { const t = plain(part); if (/[A-Za-z]/.test(t)) segs.push(t); }
const out = {};
for (const s of segs) {
  for (const sent of s.split(/(?<=[.!?])\s+/)) {
    for (const m of sent.matchAll(/[A-Za-z][A-Za-z0-9’'\-]*/g)) {
      if (m.index > 0 && /[0-9]/.test(sent[m.index - 1])) continue;
      const w = m[0].replace(/[’'\-]+$/, '');
      if (!/[a-z]{1,}/i.test(w) || /\d/.test(w) || /[㐀-鿿]/.test(w)) continue;
      const k = key(w);
      if (have[k] != null) continue;
      const a = out[k] || (out[k] = []);
      if (a.length < 2 && !a.includes(sent)) a.push(sent.length > 220 ? sent.slice(0, 220) + '…' : sent);
    }
  }
}
process.stdout.write(JSON.stringify(out, null, 1) + '\n');
