"""Test 41 - a new reel voice: Maya 2 Native built-in voices (13 Dec 2026). Anuj 1:44 AM: "No I want you to create a voice" +
a voice-director brief (North Indian man, late 20s-mid 30s, confident, sharp, conversational, authoritative; hook in the first
1.5-2 s; human, persuasive, never robotic).

Per voice + style (mix = English words in Latin, dev = all Devanagari), per line:
  1. the Hindi read-back must hear every word (factory slips.py) and the take must end on the line's last word;
  2. among the clean takes: the liveliest (pitch range, pitch movement, loudness contrast) with a nudge to the brisker take
     (Anuj: keep the pace and excitement); a take far longer than the model's own expected length is marked (babble).
Build: trim, the director's per-line pace (only the two "faster, conversational" lines get a light 1.05x), -16 LUFS per part,
humanize --natural with the director's beats as the gaps.

usage: python3 pick41.py <clips dir> <read-back dir> <out dir> [voice-style,voice-style...]
"""
import glob, json, os, re, subprocess, sys
import numpy as np, parselmouth, soundfile as sf, pyloudnorm as pyln

sys.path.insert(0, '/home/claude/luxmiles-club-central/ops/reel-factory')
import slips  # noqa: E402

CLIPS, RBDIR, OUT = sys.argv[1:4]
ONLY = set(sys.argv[4].split(',')) if len(sys.argv) > 4 and sys.argv[4] else None
os.makedirs(OUT, exist_ok=True)
JOBS = json.load(open('/home/claude/coffer-voice/voice/m2_jobs.json'))
LINES = {l['id']: l for l in JOBS['lines']}
TOOLS = '/home/claude/content-generator/reel-kit/v8/tools'
# the director's beats between the 13 lines (hook beat, warning shift, deadline punch ...)
GAPS = '0.30,0.34,0.28,0.36,0.32,0.20,0.42,0.26,0.40,0.24,0.42,0.34'
TEMPO = {'L03': 1.05, 'L06': 1.05}       # [faster, conversational]
IGN = re.compile(r'^(pay|december->डिसंबर|laptop->लैपटोप|laptop->लैप्टोप)$')   # spelling only, same sound


def norm_words(t):
    t = re.sub(r'[़]', '', t)
    t = re.sub(r'[^\wऀ-ॿ ]+', ' ', t.lower())
    return [w for w in t.split() if w]


def tail_ok(expected, heard):
    from difflib import SequenceMatcher
    e, h = norm_words(expected), norm_words(heard)
    if not e or not h:
        return False
    last = e[-1]

    def same(a, b):
        if SequenceMatcher(None, a, b).ratio() >= 0.6:
            return True
        ra, rb = slips.roman(a), slips.roman(b)
        if ra and rb and SequenceMatcher(None, ra, rb).ratio() >= 0.6:
            return True
        sa = slips.sound(a) if re.match(r'^[a-z]', a) else ra
        sb = slips.sound(b) if re.match(r'^[a-z]', b) else rb
        return bool(sa) and bool(sb) and SequenceMatcher(None, sa, sb).ratio() >= 0.6
    return any(same(last, w) for w in h[-2:])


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


def speech_len(p):
    y, sr = sf.read(p)
    if y.ndim > 1:
        y = y.mean(1)
    a = np.abs(y); thr = max(a.max() * 0.02, 1e-4)
    i = np.where(a > thr)[0]
    return float((i[-1] - i[0]) / sr) if len(i) else len(y) / sr


RB = {}
for f in glob.glob(os.path.join(RBDIR, '*.json')):
    RB.update(json.load(open(f)))
GEN = {}
for f in glob.glob(os.path.join(CLIPS, 'm2_*.json')):
    for r in json.load(open(f)):
        GEN[r['file']] = r

groups = {}
for p in sorted(glob.glob(os.path.join(CLIPS, 'm2_*_L??_s*.wav'))):
    f = os.path.basename(p)
    m = re.match(r'm2_([a-z]+-(?:mix|dev))_(L\d\d)_s(\d+)\.wav$', f)
    if not m:
        continue
    vs, lid = m.group(1), m.group(2)
    if ONLY and vs not in ONLY:
        continue
    heard = RB.get(f)
    if heard is None:
        continue
    # every style is scored against the mix line (same words; number words and English words as the read-back writes them)
    expected = LINES[lid]['mix']
    share, sl = slips.score(expected, heard)
    sl = [s for s in sl if not IGN.match(s)]
    if not tail_ok(expected, heard):
        sl.append('extra words at the end')
    g = GEN.get(f, {})
    if g and g.get('frames', 0) > 1.7 * max(1.0, g.get('exp_frames', 1)) + 8:
        sl.append('far longer than expected')
    if g and g.get('stop') == 'cap':
        sl.append('never stopped (cap)')
    ln = speech_len(p)
    rate = len(expected) / max(ln, 0.3)
    groups.setdefault(vs, {}).setdefault(lid, []).append(dict(file=f, slips=sl, heard=heard, share=share, len=ln, rate=rate,
                                                                **measure(p)))

summary = {}
for vs in sorted(groups):
    rows = groups[vs]
    allmed = np.median([r['med'] for v in rows.values() for r in v])
    pick, rep = {}, []
    for lid in sorted(rows):
        R = rows[lid]
        for k in ('rng', 'mv', 'loud', 'rate'):
            a = np.array([r[k] for r in R]); sd = a.std() or 1
            for r in R:
                r['z_' + k] = (r[k] - a.mean()) / sd
        for r in R:
            r['score'] = (r['z_rng'] + r['z_mv'] + 0.5 * r['z_loud'] + 0.5 * r['z_rate']
                          - 0.3 * max(0, abs(r['med'] - allmed) - 2.0))
        clean = [r for r in R if not r['slips']]
        best = max(clean, key=lambda r: r['score']) if clean else min(R, key=lambda r: (len(r['slips']), -r['score']))
        pick[lid] = dict(file=best['file'], slips=best['slips'], heard=best['heard'], clean=f"{len(clean)}/{len(R)}",
                         rng=round(best['rng'], 1), mv=round(best['mv'], 2), len=round(best['len'], 2))
        rep.append(f"  {lid}: {len(clean)}/{len(R)} clean -> {best['file']} range {best['rng']:.1f} move {best['mv']:.2f} "
                   f"{best['len']:.2f}s" + (f" SLIPS {best['slips']} | heard: {best['heard']}" if best['slips'] else ''))
    json.dump(pick, open(os.path.join(OUT, f'pick41_{vs}.json'), 'w'), ensure_ascii=False, indent=1)
    print(vs)
    print('\n'.join(rep))
    if len(pick) < len(LINES):
        summary[vs] = dict(lines=len(pick), clean=sum(1 for v in pick.values() if not v['slips']))
        continue
    parts = []
    work = os.path.join(OUT, vs)
    os.makedirs(work, exist_ok=True)
    for i, lid in enumerate(sorted(pick), 1):
        src = os.path.join(CLIPS, pick[lid]['file'])
        tr = os.path.join(work, f'{i:02d}_t.wav')
        subprocess.run([sys.executable, f'{TOOLS}/trimtail.py', src, tr], check=True, capture_output=True)
        sp = tr
        if TEMPO.get(lid, 1.0) > 1.005:
            sp = os.path.join(work, f'{i:02d}_s.wav')
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', tr, '-filter:a', f'atempo={TEMPO[lid]}', sp], check=True)
        y, sr = sf.read(sp, dtype='float64')
        if y.ndim > 1:
            y = y.mean(1)
        y = pyln.normalize.loudness(y, pyln.Meter(sr).integrated_loudness(y), -16.0)
        pk = np.max(np.abs(y))
        if pk > 0.89:
            y *= 0.89 / pk
        n = os.path.join(work, f'{i:02d}_n.wav'); sf.write(n, y.astype('float32'), sr); parts.append(n)
    final = os.path.join(OUT, f'{vs}.wav')
    subprocess.run([sys.executable, f'{TOOLS}/humanize.py', '--natural', f'--gaps={GAPS}', final] + parts, check=True,
                   capture_output=True)
    w = measure(final)
    summary[vs] = dict(lines=len(pick), clean=sum(1 for v in pick.values() if not v['slips']),
                       secs=round(sf.info(final).duration, 1), rng=round(w['rng'], 1), mv=round(w['mv'], 2),
                       loud=round(w['loud'], 1), file=final)
    print(f"  => {final}: {summary[vs]['secs']} s, clean lines {summary[vs]['clean']}/13, range {w['rng']:.1f} st, "
          f"move {w['mv']:.2f}, loudness contrast {w['loud']:.1f} dB")
json.dump(summary, open(os.path.join(OUT, 'summary41.json'), 'w'), ensure_ascii=False, indent=1)
