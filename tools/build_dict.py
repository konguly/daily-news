"""Build the tap-to-translate dictionary in dict/ from ECDICT (MIT licence).

Usage:
  npm pack ecdict && tar xzf ecdict-*.tgz        # gives package/assets/ecdict.csv
  node tools/page_words.js issues/*.html > words.txt
  python tools/build_dict.py package/assets/ecdict.csv words.txt

Writes dict/<letter>.json: {word: entry}. An entry is either
  "gloss"                    a short Traditional Chinese gloss, lines joined by "\n"
  "@lemma|form-label|gloss"  an inflected form: show the lemma's entry (gloss = the form's own senses, may be empty)
Hand-made glosses (names, abbreviations, overrides) go in dict/extra.json; tools/dict_missing.js lists what still needs one.
"""
import csv, json, re, sys, os
from collections import defaultdict
import opencc

cc = opencc.OpenCC('s2twp')
csv.field_size_limit(10**9)
src, words_file = sys.argv[1], sys.argv[2]
page_words = [w.strip() for w in open(words_file, encoding='utf8') if w.strip()]

rows = {}
for r in csv.DictReader(open(src, encoding='utf8')):
    w = r['word']
    if ' ' in w or not re.fullmatch(r"[A-Za-z][A-Za-z'\-]*", w):
        continue
    rows.setdefault(w, r)

def rank(r):
    v = [int(r[k]) for k in ('bnc', 'frq') if r[k] and int(r[k]) > 0]
    return min(v) if v else 10**9

INFL = re.compile(r'的(名词|动词|形容词)?(过去式|过去分词|现在分词|第三人称单数|复数|比较级|最高级)')
LABEL2 = lambda t: '／'.join(LABEL[c] for c in ('p', 'd', 'i', '3', 's', 'r', 't') if c in t)
LABEL = {'p': '過去式', 'd': '過去分詞', 'i': '現在分詞', '3': '第三人稱單數', 's': '複數', 'r': '比較級', 't': '最高級'}

def clean(tr):
    if not tr:
        return ''
    tr = tr.replace('\\r', '').replace('\r', '')
    lines = [l.strip() for l in tr.replace('\\n', '\n').split('\n') if l.strip()]
    keep = [l for l in lines if not l.startswith('[') and not INFL.search(l)]
    if not keep:
        keep = [re.sub(r'^\[[^\]]*\]\s*', '', l) for l in lines if not INFL.search(l)][:1]
    keep = [re.sub(r'\s*[（(][^（）()]*的(名词|动词|形容词)?(过去式|过去分词|现在分词|第三人称单数|复数|比较级|最高级)[^（）()]*[)）]', '', l) for l in keep]
    out = []
    for l in keep[:3]:
        m = re.match(r'^((?:[a-z]+\.\s*)+)(.*)$', l)
        pos, body = (m.group(1).strip() + ' ', m.group(2)) if m else ('', l)
        senses = [s.strip() for s in re.split(r'[,，;；]\s*', body) if s.strip()]
        if not senses:
            continue
        out.append(pos + '；'.join(senses[:5]))
    res = []
    for line in cc.convert('\n'.join(out)).split('\n'):
        m = re.match(r'^((?:[a-z]+\.\s*)*)(.*)$', line)
        seen = []
        for s in m.group(2).split('；'):
            if s and s not in seen:
                seen.append(s)
        res.append(m.group(1) + '；'.join(seen[:4]))
    return '\n'.join(res)

def look(w):
    for k in (w, w.lower(), w.capitalize()):
        if k in rows:
            return rows[k]
    return None

# which lemma (if any) a form belongs to, using each lemma's exchange field
form_of = {}
for w, r in rows.items():
    for part in (r['exchange'] or '').split('/'):
        if ':' not in part:
            continue
        t, f = part.split(':', 1)
        if t in LABEL and f and f != w:
            old = form_of.get(f.lower())
            if old is not None and old[0] == w and old[1] != t:
                form_of[f.lower()] = (w, ''.join(sorted(set(old[1] + t))))
            elif old is None or rank(rows[old[0]]) > rank(r):
                form_of[f.lower()] = (w, t)

LAB2 = {'过去式': '過去式', '过去分词': '過去分詞', '现在分词': '現在分詞', '第三人称单数': '第三人稱單數', '复数': '複數', '比较级': '比較級', '最高级': '最高級'}
for w, r in rows.items():
    if w.lower() in form_of:
        continue
    m = re.search(r'(?:^|\n)\s*([A-Za-z]+)的(?:名词|动词|形容词)?(过去式|过去分词|现在分词|第三人称单数|复数|比较级|最高级)', (r['translation'] or '').replace('\\n', '\n'))
    if m and m.group(1) in rows and m.group(1).lower() != w.lower():
        form_of[w.lower()] = (m.group(1), [k for k, v in LABEL.items() if v == LAB2[m.group(2)]][0])

# headwords: common words plus everything that appears in the issues
want = set()
for w, r in rows.items():
    if rank(r) <= 30000 or r['collins'] or r['oxford'] or r['tag']:
        want.add(w)
for w in page_words:
    for cand in (w.replace('’', "'"), w.replace('’', "'").split("'")[0]):
        r = look(cand)
        if r:
            want.add(r['word'])
        elif cand.lower() in form_of:
            want.add(cand.lower())

for w in [x for x in list(want) if x in rows]:
    for part in (rows[w]['exchange'] or '').split('/'):
        if ':' in part:
            tt, f = part.split(':', 1)
            if tt in LABEL and f and re.fullmatch(r"[A-Za-z'\-]+", f):
                want.add(f)

entries, missing = {}, []
def entry(w):
    r = rows.get(w)
    own = clean(r['translation']) if r else ''
    fo = form_of.get(w.lower())
    if fo and (not own or not r or rank(rows[fo[0]]) < rank(r) or (r and INFL.search(r['translation'] or ''))):
        if set(fo[1]) <= {'s', '3'}:
            own = ''
        return '@%s|%s|%s' % (fo[0].lower(), LABEL2(fo[1]), own.split('\n')[0])
    return own

need = set(w.lower() for w in want)
lem = set()
for k in list(need):
    rr = look(k)
    e = entry(rr['word'] if rr else k)
    if e:
        entries[k] = e
        if e.startswith('@'):
            lem.add(e[1:].split('|')[0])
for k in lem - set(entries):
    r = look(k)
    e = clean(r['translation']) if r else ''
    if e:
        entries[k] = e

for w in page_words:
    k = w.replace('’', "'").lower()
    base = k.split("'")[0]
    if k not in entries and base not in entries and not ('-' in k and all(p in entries for p in k.split('-') if p)):
        missing.append(w)

os.makedirs('dict', exist_ok=True)
by = defaultdict(dict)
for k, v in sorted(entries.items()):
    by[k[0] if k[0].isalpha() else '_'][k] = v
for l, d in by.items():
    with open('dict/%s.json' % l, 'w', encoding='utf8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
with open(os.devnull, 'w', encoding='utf8') as f:
    f.write('\n'.join(sorted(set(missing), key=str.lower)) + '\n')
print(len(entries), 'entries;', len(set(missing)), 'page words missing')
