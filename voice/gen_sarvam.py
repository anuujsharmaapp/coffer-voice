"""Sarvam Bulbul text-to-speech (api.sarvam.ai, paid per character; first credits free) - 12 Dec 2026.
Anuj 10:57 AM: "Make the voice completley North Indian person speaking and fix pronounciations and excitements". Every free
Indian model we have tried learned from South Indian recordings; Sarvam's Hindi / English+Hindi voices are made for Hinglish.
Reads the key from the SARVAM_API_KEY environment variable only (a GitHub secret); never prints it.

usage: python voice/gen_sarvam.py <jobs.json> <model> <speakers comma list> <pace[,pace..]> <temperature[,t..]> <out dir> [whole|lines|both]

12 Dec 2026 ~8:50 PM (Anuj 8:45 PM: "Ratan Mohit and shubh are great voices ... Just a little speed up is needed / Can you not creat a
lot of samples from these and tune and tweak these voices"): pace and temperature take comma lists (every combination is made),
file names carry them (sarvam_<model>-<speaker>-p120-t60_<line>.wav), WORKERS (env, default 1) requests run at once, and a 429
waits longer before the next try."""
import base64
import json
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import requests

URL = 'https://api.sarvam.ai/text-to-speech'


def say(key, text, model, speaker, pace, temperature):
    body = {'text': text, 'target_language_code': 'hi-IN', 'speaker': speaker, 'model': model, 'pace': pace,
            'temperature': temperature, 'speech_sample_rate': 24000}
    for attempt in range(8):
        try:
            r = requests.post(URL, headers={'api-subscription-key': key, 'Content-Type': 'application/json'}, json=body, timeout=120)
        except requests.RequestException as e:
            time.sleep(min(30, 3 * 2 ** attempt) + random.random())
            last = f'net {type(e).__name__}'
            continue
        if r.status_code == 200:
            return b''.join(base64.b64decode(a) for a in r.json()['audios']), None
        if r.status_code in (429, 500, 502, 503):
            time.sleep(min(30, 3 * 2 ** attempt) + random.random())
            last = f'{r.status_code} {r.text[:300]}'
            continue
        return None, f'{r.status_code} {r.text[:1500]}'
    return None, last


def main():
    jobs_p, model, speakers, paces, temps, out = sys.argv[1:7]
    what = sys.argv[7] if len(sys.argv) > 7 else 'both'
    key = os.environ.get('SARVAM_API_KEY', '')
    if not key:
        print('SARVAM_API_KEY not set - nothing to do')
        return
    jobs = json.load(open(jobs_p))
    os.makedirs(out, exist_ok=True)
    tag = model.replace('bulbul:', '').replace('-', '').replace('.', '')
    grid = [(p, t) for p in paces.split(',') if p.strip() for t in temps.split(',') if t.strip()]
    one = len(grid) == 1   # a single pace/temperature keeps the old names (pickers read them)
    tasks = []
    for spk in [s.strip() for s in speakers.split(',') if s.strip()]:
        items = []
        if what in ('whole', 'both') and jobs.get('whole'):
            items.append(('WHOLE', jobs['whole']))
        if what in ('lines', 'both'):
            items += [(ln['id'], ln['text']) for ln in jobs['lines']]
        for p, t in grid:
            cfg = '' if one else f'-p{round(float(p) * 100)}-t{round(float(t) * 100)}'
            for lid, text in items:
                tasks.append((spk, cfg, float(p), float(t), lid, text))
    bad_spk = set()

    def run(task):
        spk, cfg, p, t, lid, text = task
        if spk in bad_spk:
            return 'skip'
        wav, err = say(key, text, model, spk, p, t)
        if err:
            if err[:3] in ('400', '401', '403'):
                bad_spk.add(spk)
            return f'{spk}{cfg} {lid}: {err}'
        name = f'sarvam_{tag}-{spk}{cfg}_{lid}.wav'
        open(os.path.join(out, name), 'wb').write(wav)
        print(f'{name} {len(text)} chars', flush=True)
        return 'ok'

    with ThreadPoolExecutor(max_workers=int(os.environ.get('WORKERS', '1'))) as ex:
        res = list(ex.map(run, tasks))
    errors = [e for e in res if e not in ('ok', 'skip')]
    for e in errors:
        print('error', e[:200], flush=True)
    if errors:
        open(os.path.join(out, 'sarvam_errors.txt'), 'w').write('\n'.join(errors) + '\n')
    print(f"{res.count('ok')} of {len(tasks)} made, {res.count('skip')} skipped (speaker refused)", flush=True)


if __name__ == '__main__':
    main()
