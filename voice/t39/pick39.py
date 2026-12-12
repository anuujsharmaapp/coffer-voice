"""Test 39 - the final voice (Shubh enhi_ads, pace 1.2): for every line, keep the takes the Hindi read-back heard word for word, then
pick the most expressive one - the widest pitch range and most pitch movement and loudness contrast (Anuj 9:25 PM: "emotion
excitement enunciation and convincing and influencing ... completley human"), staying close to the voice's usual pitch so the
reel sounds like one person. Writes pick39.json."""
import glob, json, re, sys
import numpy as np, parselmouth
sys.argv = ['x']
exec(open('/home/claude/t39/score39.py').read().split("if __name__ == '__main__':")[0])
IGN = re.compile(r'^(pay|december->डिसंबर)$')
real = lambda sl: [s for s in sl if not IGN.match(s)]
T = {l['id']: l['text'] for l in json.load(open('/home/claude/coffer-voice/voice/sarvam_final_t39.json'))['lines']}
RB = {}
for f in glob.glob('/home/claude/t39/rb/*.json'):
    RB.update(json.load(open(f)))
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
                loud=float(np.percentile(db, 90) - np.percentile(db, 10)) if len(db) else 0.0, dur=s.duration)
rows = {}
for f, heard in RB.items():
    m = re.search(r'-(t\d+)_(S\d\d)(x?)-(\d)\.wav$', f)
    if not m:
        continue
    lid = f'{m.group(2)}{m.group(3)}-{m.group(4)}'
    sc, sl = score(T[lid], heard)
    sl = real(sl)
    mm = measure('/home/claude/t39/lines/' + f)
    rows.setdefault(m.group(2), []).append(dict(file=f, t=m.group(1), slips=sl, heard=heard, **mm))
allmed = np.median([r['med'] for v in rows.values() for r in v])
pick, report = {}, []
for sid in sorted(rows):
    R = rows[sid]
    for k in ('rng', 'mv', 'loud'):
        a = np.array([r[k] for r in R]); sd = a.std() or 1
        for r in R:
            r['z_' + k] = (r[k] - a.mean()) / sd
    for r in R:
        r['excite'] = r['z_rng'] + r['z_mv'] + 0.5 * r['z_loud'] - 0.3 * max(0, abs(r['med'] - allmed) - 2.0)
    clean = [r for r in R if not r['slips']]
    best = max(clean or R, key=lambda r: (r['excite'] if clean else -len(r['slips'])))
    pick[sid] = best['file']
    report.append(f"{sid}: {len(clean)}/{len(R)} clean -> {best['file'].split('ads-')[1]} excite {best['excite']:+.2f} range {best['rng']:.1f} move {best['mv']:.2f} {best['dur']:.2f}s {'SLIPS ' + str(best['slips']) if best['slips'] else ''}")
json.dump(pick, open('/home/claude/t39/pick39.json', 'w'), indent=0)
json.dump(rows, open('/home/claude/t39/rows39.json', 'w'), ensure_ascii=False, indent=0, default=float)
print('\n'.join(report))
