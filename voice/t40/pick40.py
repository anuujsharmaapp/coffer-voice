"""Test 40 - voice B told the way Shubh tells it (13 Dec 2026). Anuj 12:01 AM: "Can you not replicate as much possible from shubh to
our voice B ? And then share it with me."

Shubh's audio is never a model input (Sarvam's licence bars using its output to make a rival voice; we never clone a voice). It is used
here only as numbers: for every line, how long Shubh takes to say it and how lively he says it (pitch range, pitch movement, loudness
contrast - the same Praat measure pick39.py used to choose his takes). For every voice B take:
  1. the Hindi read-back must hear every word (factory slips.py against Shubh's own line - the same words; voice B's line only spells
     some English words in Devanagari);
  2. among the clean takes, the liveliest (pick39's score) that can be brought to Shubh's pace with at most a 25% speed-up wins (a take that adds made-up words after the line is not clean);
then build40 cuts every pause inside a line to 0.16 s (Shubh's are short), speeds each part to Shubh's length (never more than 1.25x), joins them with Shubh's own gaps (build39's GAPS) and compares.

usage: python3 pick40.py <clips dir> <read-back dir> <out dir>
"""
import glob, json, os, re, subprocess, sys
import numpy as np, parselmouth, soundfile as sf, pyloudnorm as pyln

sys.path.insert(0, '/home/claude/luxmiles-club-central/ops/reel-factory')
import slips  # noqa: E402

CLIPS, RBDIR, OUT = sys.argv[1:4]
os.makedirs(OUT, exist_ok=True)
T39 = json.load(open('/home/claude/coffer-voice/voice/sarvam_final_t39.json'))['lines']
STEXT = {}
for l in T39:
    STEXT.setdefault(l['id'].rsplit('-', 1)[0], l['text'])
IGN = re.compile(r'^(pay|december->डिसंबर)$')
GAPS = '0.32,0.40,0.30,0.36,0.40,0.27,0.40,0.30,0.40,0.27,0.40,0.36'      # Shubh's final voice (build39.py)
TOOLS = '/home/claude/content-generator/reel-kit/v8/tools'
MAX_TEMPO = 1.25


PAUSE_KEEP = 0.16          # Shubh's internal pauses are short: any pause inside a voice B line is cut down to this


def tighten(y, sr, keep=PAUSE_KEEP, thr_db=-40.0):
    """shorten every pause inside the line to `keep` seconds (half kept at each edge, 10 ms crossfades)"""
    hop = int(sr * 0.01); n = len(y) // hop
    if n < 3:
        return y
    e = np.sqrt(np.array([np.mean(y[i * hop:(i + 1) * hop] ** 2) for i in range(n)]) + 1e-12)
    sil = 20 * np.log10(e / e.max()) < thr_db
    cuts, i = [], 0
    while i < n:
        if sil[i]:
            j = i
            while j < n and sil[j]:
                j += 1
            if i > 0 and j < n and (j - i) * 0.01 > keep:
                half = int(keep / 2 * sr)
                cuts.append((i * hop + half, j * hop - half))
            i = j
        else:
            i += 1
    if not cuts:
        return y
    out, last, fade = [], 0, int(0.01 * sr)
    for a, b in cuts:
        seg = y[last:a].copy()
        if out and len(seg) > fade:
            seg[:fade] *= np.linspace(0, 1, fade)
        if len(seg) > fade:
            seg[-fade:] *= np.linspace(1, 0, fade)
        out.append(seg); last = b
    seg = y[last:].copy()
    if len(seg) > fade:
        seg[:fade] *= np.linspace(0, 1, fade)
    out.append(seg)
    return np.concatenate(out)


def norm_words(t):
    t = re.sub(r'[\u093c]', '', t)                      # nukta
    t = re.sub(r'[^\w\u0900-\u097f ]+', ' ', t.lower())
    return [w for w in t.split() if w]


def tail_ok(expected, heard):
    """the take must END where the line ends: Chatterbox sometimes adds made-up words after the line"""
    from difflib import SequenceMatcher
    e, h = norm_words(expected), norm_words(heard)
    if not e or not h:
        return False
    last = e[-1]
    snd = getattr(slips, 'roman', None)
    def same(a, b):
        if SequenceMatcher(None, a, b).ratio() >= 0.6:
            return True
        if snd:                                      # by sound: ऑफ / ओफ, लूँगा / लूंगा
            ra, rb = snd(a), snd(b)
            return bool(ra) and SequenceMatcher(None, ra, rb).ratio() >= 0.6
        return False
    return any(same(last, w) for w in h[-2:])


def measure(p):
    s = parselmouth.Sound(p)
    pi = s.to_pitch_ac(time_step=0.01, pitch_floor=70, pitch_ceiling=400)
    f = pi.selected_array['frequency']; v = f > 0
    st = 12 * np.log2(f[v] / 100.0)
    d = np.abs(np.diff(12 * np.log2(np.where(v, f, np.nan) / 100.0)))
    it = s.to_intensity(time_step=0.01)
    db = np.array([it.get_value(t) or np.nan for t in pi.xs()])[v[:len(pi.xs())]] if len(pi.xs()) else np.array([0])
    db = db[~np.isnan(db)]
    return dict(rng=float(np.percentile(st, 95) - np.percentile(st, 5)), mv=float(np.nanmean(d) * 10), med=float(np.median(st)),
                loud=float(np.percentile(db, 90) - np.percentile(db, 10)) if len(db) else 0.0)


def speech_len(p, tight=False):
    y, sr = sf.read(p)
    if y.ndim > 1:
        y = y.mean(1)
    if tight:
        y = tighten(y, sr)
    a = np.abs(y); thr = max(a.max() * 0.02, 1e-4)
    i = np.where(a > thr)[0]
    return float((i[-1] - i[0]) / sr) if len(i) else len(y) / sr


# Shubh, as numbers only: his picked take per line
pick39 = json.load(open('/home/claude/coffer-voice/voice/t39/pick39.json'))
SH = {}
for sid, f in pick39.items():
    p = '/home/claude/t39/lines/' + f
    SH[sid] = dict(len=speech_len(p), **measure(p))

RB = {}
for f in glob.glob(os.path.join(RBDIR, '*.json')):
    RB.update(json.load(open(f)))

rows = {}
for p in sorted(glob.glob(os.path.join(CLIPS, 'mtl_*_B??_s*.wav'))):
    f = os.path.basename(p)
    m = re.search(r'_(B\d\d)_s(\d+)\.wav$', f)
    bid = m.group(1); sid = 'S' + bid[1:]
    heard = RB.get(f)
    if heard is None:
        continue
    _, sl = slips.score(STEXT[sid], heard)
    sl = [s for s in sl if not IGN.match(s)]
    if not tail_ok(STEXT[sid], heard):
        sl.append('extra words at the end')
    mm = measure(p)
    ln = speech_len(p, tight=True)
    rows.setdefault(bid, []).append(dict(file=f, slips=sl, heard=heard, len=ln, need=ln / SH[sid]['len'], **mm))

allmed = np.median([r['med'] for v in rows.values() for r in v]) if rows else 0
pick, report = {}, []
for bid in sorted(rows):
    R = rows[bid]
    for k in ('rng', 'mv', 'loud'):
        a = np.array([r[k] for r in R]); sd = a.std() or 1
        for r in R:
            r['z_' + k] = (r[k] - a.mean()) / sd
    for r in R:
        r['score'] = (r['z_rng'] + r['z_mv'] + 0.5 * r['z_loud'] - 0.3 * max(0, abs(r['med'] - allmed) - 2.0)
                      - 3.0 * max(0.0, r['need'] - MAX_TEMPO))
    clean = [r for r in R if not r['slips']]
    best = max(clean, key=lambda r: r['score']) if clean else min(R, key=lambda r: (len(r['slips']), -r['score']))
    sh = SH['S' + bid[1:]]
    pick[bid] = dict(file=best['file'], tempo=round(min(MAX_TEMPO, max(1.0, best['need'])), 3), slips=best['slips'])
    report.append(f"{bid}: {len(clean)}/{len(R)} clean -> {best['file']} | B range {best['rng']:.1f} move {best['mv']:.2f} "
                  f"{best['len']:.2f}s | Shubh range {sh['rng']:.1f} move {sh['mv']:.2f} {sh['len']:.2f}s | speed x{pick[bid]['tempo']}"
                  + (f" SLIPS {best['slips']}" if best['slips'] else ''))
json.dump(pick, open(os.path.join(OUT, 'pick40.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(rows, open(os.path.join(OUT, 'rows40.json'), 'w'), ensure_ascii=False, indent=0, default=float)
print('\n'.join(report))

# build: trim, -16 LUFS, speed to Shubh's length (<= 1.15x), Shubh's gaps
parts = []
for i, bid in enumerate(sorted(pick), 1):
    src = os.path.join(CLIPS, pick[bid]['file'])
    tr = os.path.join(OUT, f'{i:02d}_t.wav')
    subprocess.run([sys.executable, f'{TOOLS}/trimtail.py', src, tr], check=True, capture_output=True)
    y0, sr0 = sf.read(tr, dtype='float64')
    if y0.ndim > 1:
        y0 = y0.mean(1)
    sf.write(tr, tighten(y0, sr0).astype('float32'), sr0)
    tp = pick[bid]['tempo']
    sp = os.path.join(OUT, f'{i:02d}_s.wav')
    if tp > 1.005:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tr, '-filter:a', f'atempo={tp}', sp], check=True)
    else:
        sp = tr
    y, sr = sf.read(sp, dtype='float64')
    if y.ndim > 1:
        y = y.mean(1)
    y = pyln.normalize.loudness(y, pyln.Meter(sr).integrated_loudness(y), -16.0)
    pk = np.max(np.abs(y))
    if pk > 0.89:
        y *= 0.89 / pk
    n = os.path.join(OUT, f'{i:02d}_n.wav'); sf.write(n, y.astype('float32'), sr); parts.append(n)
final = os.path.join(OUT, 'voiceB_shubh_style.wav')
subprocess.run([sys.executable, f'{TOOLS}/humanize.py', '--natural', f'--gaps={GAPS}', final] + parts, check=True, capture_output=True)
whole_b, whole_s = measure(final), measure('/home/claude/t39/shubh_final.wav')
print(f"\nvoice B (Shubh's way): {sf.info(final).duration:.1f} s, range {whole_b['rng']:.1f} st, move {whole_b['mv']:.2f}, "
      f"loudness contrast {whole_b['loud']:.1f} dB")
print(f"Shubh final voice:     {sf.info('/home/claude/t39/shubh_final.wav').duration:.1f} s, range {whole_s['rng']:.1f} st, "
      f"move {whole_s['mv']:.2f}, loudness contrast {whole_s['loud']:.1f} dB")
