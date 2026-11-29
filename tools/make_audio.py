"""Record a British-English narration for each 今日新知 issue, with word timings.

For every issues/YYYY-MM-DD.html that has no audio yet, this writes
  audio/YYYY-MM-DD-A.mp3 + .json   (小六版)
  audio/YYYY-MM-DD-B.mp3 + .json   (國二版)
  audio/YYYY-MM-DD-C.mp3 + .json   (進階版)
  audio/YYYY-MM-DD-vocab.mp3 + .json  (each vocabulary word, read a bit slower)
  audio/YYYY-MM-DD-examples.mp3 + .json  (each vocabulary example sentence)
The .json holds [word, start_seconds, end_seconds] for every spoken word, which
the page uses to move the highlight exactly with the voice, and "blocks":
[start, end] for each text block (used to play one vocabulary word).

Voice: Kokoro-82M (open-weight, Apache-2.0), British female voice bf_emma.
Usage: python tools/make_audio.py [--force] [DATE ...]
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf
from kokoro import KPipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent
VOICE = "bf_emma"
VOICE_LABEL = "Emma (UK)"
SR = 24000
GAP = 0.45  # seconds of silence between title, lead, headings and paragraphs
LEAD = 0.35  # seconds of silence before each trimmed vocabulary word


def extract(page: pathlib.Path) -> dict:
    out = subprocess.run(["node", str(ROOT / "tools" / "extract.js"), str(page)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def to_np(a):
    if a is None:
        return np.zeros(0, dtype=np.float32)
    if hasattr(a, "detach"):
        a = a.detach().cpu().numpy()
    return np.asarray(a, dtype=np.float32).reshape(-1)


def narrate(pipe, blocks, speed=1.0, trim_lead=False):
    chunks, words, spans, t = [], [], [], 0.0
    for text in blocks:
        b0 = t
        text = text.replace("’", "'").replace("‘", "'")
        if not text.strip():
            spans.append([round(t, 3), round(t, 3)])
            continue
        for r in pipe(text, voice=VOICE, speed=speed):
            audio = to_np(getattr(r, "audio", None))
            toks = getattr(r, "tokens", None) or []
            shift = 0.0
            if trim_lead:
                # Kokoro voices a short schwa ("uh") before a word read on its own.
                # Cut everything before the first timed word (keeping 5 ms) and fade in.
                starts = [tk.start_ts for tk in toks
                          if getattr(tk, "start_ts", None) is not None and re.search(r"\w", tk.text or "")]
                if starts and starts[0] > 0.03:
                    shift = starts[0] - 0.005
                    audio = audio[int(shift * SR):].copy()
                    n = min(len(audio), int(0.008 * SR))
                    audio[:n] *= np.linspace(0.0, 1.0, n, dtype=np.float32)
                    # Lead-in silence: phone browsers often start a seeked clip ~0.1 s late,
                    # which would swallow a soft first sound (the /ɪk/ of "extreme").
                    audio = np.concatenate([np.zeros(int(LEAD * SR), dtype=np.float32), audio])
                    shift -= LEAD
            dur = len(audio) / SR
            got = False
            for tk in toks:
                s, e = getattr(tk, "start_ts", None), getattr(tk, "end_ts", None)
                if s is None or e is None or not re.search(r"\w", tk.text or ""):
                    continue
                words.append([tk.text, round(t + s - shift, 3), round(t + e - shift, 3)])
                got = True
            if not got and dur > 0:  # no timestamps: spread words by length
                ws = (getattr(r, "graphemes", "") or "").split()
                total = sum(len(w) + 1 for w in ws) or 1
                c = 0
                for w in ws:
                    words.append([w, round(t + c / total * dur, 3),
                                  round(t + (c + len(w)) / total * dur, 3)])
                    c += len(w) + 1
            chunks.append(audio)
            t += dur
        spans.append([round(b0, 3), round(t, 3)])
        chunks.append(np.zeros(int(SR * GAP), dtype=np.float32))
        t += GAP
    return np.concatenate(chunks), words, spans, round(t, 3)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    force = "--force" in sys.argv
    pages = sorted((ROOT / "issues").glob("*.html"))
    if args:
        pages = [p for p in pages if p.stem in args]
    (ROOT / "audio").mkdir(exist_ok=True)
    pipe = None
    for page in pages:
        date = page.stem
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            continue
        try:
            levels = extract(page)
        except subprocess.CalledProcessError as e:
            print(f"skip {date}: could not read text ({e.stderr.strip()[:200]})")
            continue
        for level, blocks in levels.items():
            js = ROOT / "audio" / f"{date}-{level}.json"
            mp3 = ROOT / "audio" / f"{date}-{level}.mp3"
            src = hashlib.sha1("\n".join(blocks).encode()).hexdigest()[:12]
            if js.exists() and mp3.exists() and not force:
                try:
                    old = json.loads(js.read_text())
                except ValueError:
                    old = {}
                same = old.get("src") == src if "src" in old else (
                    len(old.get("blocks", blocks)) == len(blocks))
                if same:
                    continue
            if pipe is None:
                pipe = KPipeline(lang_code="b", repo_id="hexgrad/Kokoro-82M")
            wav, words, spans, dur = narrate(pipe, blocks, {"vocab": 0.85, "examples": 0.95}.get(level, 1.0),
                                             trim_lead=(level == "vocab"))
            with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
                sf.write(tmp.name, wav, SR)
                subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp.name,
                                "-ac", "1", "-b:a", "48k", str(mp3)], check=True)
            js.write_text(json.dumps({"voice": VOICE, "voice_label": VOICE_LABEL,
                                      "duration": dur, "words": words, "blocks": spans,
                                      "src": src},
                                     ensure_ascii=False))
            print(f"{date}-{level}: {dur:.1f}s, {len(words)} timed words")


if __name__ == "__main__":
    main()
