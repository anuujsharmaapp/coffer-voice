"""Test 42 - tune Shaunak (13 Dec 2026). Anuj 11:30 AM: "Tune it more / It is still sounding robotic / Make it more human /
Make it more emotional / Exciting / Convincing / Friendly / Influencing / And ensure the pronounciations are perfectly fine".

Takes are whole breath groups (C1-C7), not single lines. Per voice, per chunk:
  1. the Hindi read-back must hear every word (factory slips.py), end on the chunk's last word, add no words, and never say
     a style cue out loud ([excited] -> "excited");
  2. among the clean takes: the liveliest (pitch range, pitch movement, loudness contrast) and the brisker one (Anuj: keep the
     pace and excitement), minus long stalls inside the chunk, minus a voice that drifts from the voice's usual pitch.
Also prints, per style/temperature family, how often it was clean and how lively it was, so the next run learns from this one.

usage: python3 pick42.py <clips dir> <read-back dir> <out dir> [voice,voice...] [style,style...]
"""
import glob, json, os, re, sys
from difflib import SequenceMatcher
import numpy as np, parselmouth, soundfile as sf

sys.path.insert(0, '/home/claude/luxmiles-club-central/ops/reel-factory')
import slips  # noqa: E402

CLIPS, RBDIR, OUT = sys.argv[1:4]
ONLY = set(sys.argv[4].split(',')) if len(sys.argv) > 4 and sys.argv[4] else None
STYLES = set(sys.argv[5].split(',')) if len(sys.argv) > 5 and sys.argv[5] else None   # e.g. mix,dev (no style cues)
os.makedirs(OUT, exist_ok=True)
JOBS = json.load(open('/home/claude/coffer-voice/voice/m2_jobs.json'))
LINES = {l['id']: l for l in JOBS['lines']}
IGN = re.compile(r'^(pay|december->डिसंबर|laptop->लैपटोप|laptop->लैप्टोप)$')   # spelling only, same sound
# Anuj: "ensure the pronounciations are perfectly fine" - the read-back writes what it heard, so a wrong vowel shows up in its
# spelling. HARD = the word came out wrong (never used); SOFT = a little off (used only when nothing better exists).
STRICT = [
    ('laptop', r'ला(?:प|प्)टॉ?प|लाप', 'HARD', 'laptop said "laaptop"'),
    ('Lenovo', r'लिनो|लेनो(?!वो)|नोगो|लेनवो', 'HARD', 'Lenovo said wrong'),
    ('ThinkPad', r'पैट', 'HARD', 'ThinkPad said "-pat"'),
    ('credit card', r'क्रेडिट\s*कार्ट', 'HARD', 'credit card said "cart"'),
    ('thirty first', r'^(?!.*(?:31st|first|फ़र्स्ट|फर्स्ट))', 'HARD', 'thirty first not clearly heard'),
    ('online', r'उनलाइन|ओनलाइन', 'SOFT', 'online vowel off'),
    ('Legion', r'लीजिन|लिजन|लीज़िन', 'SOFT', 'Legion said "leejin"'),
    ('checkout', r'चेकाउट', 'SOFT', 'checkout run together'),
    ('laptop', r'लैप्?टाप', 'SOFT', 'laptop vowel off'),
]


def strict(expected, heard):
    hard, soft = [], []
    for key, bad, kind, label in STRICT:
        if key in expected and re.search(bad, heard):
            (hard if kind == 'HARD' else soft).append(label)
    # "पे" (as people talk) said as bookish "पर"
    if heard.count('पर ') > expected.count('पर '):
        soft.append('पे said as पर')
    return hard, soft


CUE_WORDS = re.compile(r'(excited|exciting|cheerful|serious|happy|एक्साइटेड|एक्साइटिड|चीयरफुल|चियरफुल|सीरियस|हैप्पी|हेप्पी)', re.I)


def norm_words(t):
    t = re.sub(r'[़]', '', t)
    t = re.sub(r'[^\wऀ-ॿ ]+', ' ', t.lower())
    return [w for w in t.split() if w]


def same(a, b):
    if SequenceMatcher(None, a, b).ratio() >= 0.6:
        return True
    ra, rb = slips.roman(a), slips.roman(b)
    if ra and rb and SequenceMatcher(None, ra, rb).ratio() >= 0.6:
        return True
    sa = slips.sound(a) if re.match(r'^[a-z]', a) else ra
    sb = slips.sound(b) if re.match(r'^[a-z]', b) else rb
    return bool(sa) and bool(sb) and SequenceMatcher(None, sa, sb).ratio() >= 0.6


def tail_ok(expected, heard):
    e, h = norm_words(expected), norm_words(heard)
    return bool(e and h) and any(same(e[-1], w) for w in h[-2:])


def measure(p):
    s = parselmouth.Sound(p)
    pi = s.to_pitch_ac(time_step=0.01, pitch_floor=70, pitch_ceiling=400)
    f = pi.selected_array['frequency']; v = f > 0
    if v.sum() < 5:
        return dict(rng=0.0, mv=0.0, med=0.0, loud=0.0)
    st = 12 * np.log2(f[v] / 100.0)
    d = np.abs(np.diff(12 * np.log2(np.where(v, f, np.nan) / 100.0)))
    it = s.to_intensity(time_step=0.01)
    db = np.array([it.get_value(t) or np.nan for t in pi.xs()])[v[:len(pi.xs())]]
    db = db[~np.isnan(db)]
    return dict(rng=float(np.percentile(st, 95) - np.percentile(st, 5)), mv=float(np.nanmean(d) * 10), med=float(np.median(st)),
                loud=float(np.percentile(db, 90) - np.percentile(db, 10)) if len(db) else 0.0)


def speech_and_stalls(p, stall=0.45):
    """speech length (first to last loud sample) and the number of silences inside it longer than `stall` s"""
    y, sr = sf.read(p)
    if y.ndim > 1:
        y = y.mean(1)
    hop = int(sr * 0.01); n = len(y) // hop
    if n < 5:
        return len(y) / sr, 0, 0.0
    e = 20 * np.log10(np.sqrt((y[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9)
    voiced = e > (np.percentile(e, 95) - 40)
    idx = np.where(voiced)[0]
    if not len(idx):
        return len(y) / sr, 0, 0.0
    a, b = idx[0], idx[-1]
    runs, longest, i = 0, 0.0, a
    while i <= b:
        if not voiced[i]:
            j = i
            while j <= b and not voiced[j]:
                j += 1
            L = (j - i) * 0.01
            longest = max(longest, L)
            runs += int(L > stall)
            i = j
        else:
            i += 1
    return (b - a) * 0.01, runs, longest


def syllables(text):
    """rough syllable count of the spoken line (mix form): Devanagari vowel signs/letters + Latin vowel groups"""
    t = re.sub(r'\[[a-z _]+\]', '', text)
    dev = len(re.findall(r'[अ-औ]|[क-ह]़?(?:्[क-ह]़?)*[ा-ौ]?', t))
    lat = sum(max(1, len(re.findall(r'[aeiouy]+', w))) for w in re.findall(r'[A-Za-z]+', t.lower()))
    return dev + lat


RB = {}
for f in glob.glob(os.path.join(RBDIR, '*.json')):
    RB.update(json.load(open(f)))
GEN = {}
for f in glob.glob(os.path.join(CLIPS, 'm2_*.json')):
    for r in json.load(open(f)):
        GEN[r['file']] = r

PAT = re.compile(r'm2_([a-z]+)-([a-zA-Z]+)(?:-t(\d+))?_(C\d)_s(\d+)\.wav$')
groups, fam = {}, {}
for p in sorted(glob.glob(os.path.join(CLIPS, 'm2_*_C?_s*.wav'))):
    f = os.path.basename(p)
    m = PAT.match(f)
    if not m:
        continue
    voice, style, temp, cid, seed = m.groups()
    if ONLY and voice not in ONLY:
        continue
    if STYLES and style not in STYLES:
        continue
    heard = RB.get(f)
    if heard is None:
        continue
    expected = LINES[cid]['mix']                     # every style is scored against the mix words (no cue)
    share, sl = slips.score(expected, heard)
    sl = [s for s in sl if not IGN.match(s)]
    if not tail_ok(expected, heard):
        sl.append('extra words at the end')
    hard, soft = strict(expected, heard)
    sl += hard
    if CUE_WORDS.search(heard) and not CUE_WORDS.search(expected):
        sl.append('said the style cue out loud')
    if len(norm_words(heard)) > len(norm_words(expected)) + 3:
        sl.append(f'extra words ({len(norm_words(heard))} heard vs {len(norm_words(expected))})')
    g = GEN.get(f, {})
    if g and g.get('frames', 0) > 1.7 * max(1.0, g.get('exp_frames', 1)) + 8:
        sl.append('far longer than expected')
    if g and g.get('stop') == 'cap':
        sl.append('never stopped (cap)')
    ln, stalls, longest = speech_and_stalls(p)
    rate = syllables(expected) / max(ln, 0.3)
    row = dict(file=f, voice=voice, style=style, temp=temp or '', seed=seed, slips=sl, soft=soft, heard=heard, share=share, len=ln,
               rate=rate, stalls=stalls, longest=longest, **measure(p))
    groups.setdefault(voice, {}).setdefault(cid, []).append(row)
    fam.setdefault(f'{voice}-{style}-t{temp}', []).append(row)

print('FAMILIES (clean = every word heard, nothing extra)')
for k in sorted(fam):
    R = fam[k]
    print(f"  {k:24s} clean {sum(not r['slips'] for r in R):2d}/{len(R):2d}  range {np.mean([r['rng'] for r in R]):5.1f}  "
          f"move {np.mean([r['mv'] for r in R]):4.2f}  loud {np.mean([r['loud'] for r in R]):4.1f}  "
          f"syl/s {np.mean([r['rate'] for r in R]):4.2f}  stalls {sum(r['stalls'] for r in R)}  "
          f"pitch {np.median([r['med'] for r in R]):5.1f} st")

summary = {}
for voice in sorted(groups):
    rows = groups[voice]
    allmed = np.median([r['med'] for v in rows.values() for r in v])
    pick, rep = {}, []
    for cid in sorted(rows):
        R = rows[cid]
        for k in ('rng', 'mv', 'loud', 'rate'):
            a = np.array([r[k] for r in R]); sd = a.std() or 1
            for r in R:
                r['z_' + k] = (r[k] - a.mean()) / sd
        for r in R:
            r['score'] = (r['z_rng'] + 1.2 * r['z_mv'] + 0.5 * r['z_loud'] + 0.8 * r['z_rate'] - 0.8 * r['stalls']
                          - 0.4 * max(0, abs(r['med'] - allmed) - 1.5) - 1.5 * len(r['soft']))
        clean = [r for r in R if not r['slips']]
        spotless = [r for r in clean if not r['soft']]          # every word exactly right beats a livelier take with a near-miss
        best = max(spotless or clean, key=lambda r: r['score']) if clean else min(R, key=lambda r: (len(r['slips']), -r['score']))
        pick[cid] = dict(file=best['file'], slips=best['slips'], soft=best['soft'], heard=best['heard'], clean=f"{len(clean)}/{len(R)}",
                         rng=round(best['rng'], 1), mv=round(best['mv'], 2), rate=round(best['rate'], 2),
                         len=round(best['len'], 2), stalls=int(best['stalls']), style=best['style'], temp=best['temp'])
        rep.append(f"  {cid}: {len(clean)}/{len(R)} clean -> {best['file']} range {best['rng']:.1f} move {best['mv']:.2f} "
                   f"syl/s {best['rate']:.2f} {best['len']:.2f}s stalls {best['stalls']}"
                   + (f" soft {best['soft']}" if best['soft'] else '')
                   + (f" SLIPS {best['slips']} | heard: {best['heard']}" if best['slips'] else ''))
    json.dump(pick, open(os.path.join(OUT, f'pick42_{voice}.json'), 'w'), ensure_ascii=False, indent=1)
    print(voice)
    print('\n'.join(rep))
    summary[voice] = dict(chunks=len(pick), clean=sum(not v['slips'] for v in pick.values()),
                          secs=round(sum(v['len'] for v in pick.values()), 1))
json.dump(summary, open(os.path.join(OUT, 'summary42.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(summary, indent=1))
