"""Sarvam Bulbul text-to-speech (api.sarvam.ai, paid per character; first credits free) - 12 Dec 2026.
Anuj 10:57 AM: "Make the voice completley North Indian person speaking and fix pronounciations and excitements". Every free
Indian model we have tried learned from South Indian recordings; Sarvam's Hindi / English+Hindi voices are made for Hinglish.
Reads the key from the SARVAM_API_KEY environment variable only (a GitHub secret); never prints it.

usage: python voice/gen_sarvam.py <jobs.json> <model> <speakers comma list> <pace> <temperature> <out dir> [whole|lines|both]"""
import base64
import json
import os
import sys
import time

import requests

URL = 'https://api.sarvam.ai/text-to-speech'


def say(key, text, model, speaker, pace, temperature):
    body = {'text': text, 'target_language_code': 'hi-IN', 'speaker': speaker, 'model': model, 'pace': pace,
            'temperature': temperature, 'speech_sample_rate': 24000}
    for attempt in range(3):
        r = requests.post(URL, headers={'api-subscription-key': key, 'Content-Type': 'application/json'}, json=body, timeout=120)
        if r.status_code == 200:
            return b''.join(base64.b64decode(a) for a in r.json()['audios']), None
        if r.status_code in (429, 500, 502, 503):
            time.sleep(5 * (attempt + 1))
            continue
        return None, f'{r.status_code} {r.text[:1500]}'
    return None, f'{r.status_code} {r.text[:300]}'


def main():
    jobs_p, model, speakers, pace, temperature, out = sys.argv[1:7]
    what = sys.argv[7] if len(sys.argv) > 7 else 'both'
    key = os.environ.get('SARVAM_API_KEY', '')
    if not key:
        print('SARVAM_API_KEY not set - nothing to do')
        return
    jobs = json.load(open(jobs_p))
    os.makedirs(out, exist_ok=True)
    errors = []
    tag = model.replace('bulbul:', '').replace('-', '').replace('.', '')
    for spk in [s.strip() for s in speakers.split(',') if s.strip()]:
        items = []
        if what in ('whole', 'both'):
            items.append(('WHOLE', jobs['whole']))
        if what in ('lines', 'both'):
            items += [(ln['id'], ln['text']) for ln in jobs['lines']]
        for lid, text in items:
            wav, err = say(key, text, model, spk, float(pace), float(temperature))
            if err:
                errors.append(f'{spk} {lid}: {err}')
                print(f'{spk} {lid}: error {err[:200]}', flush=True)
                if err.startswith('400') or err.startswith('403') or err.startswith('401'):
                    break
                continue
            name = f'sarvam_{tag}-{spk}_{lid}.wav'
            open(os.path.join(out, name), 'wb').write(wav)
            print(f'{name} {len(text)} chars', flush=True)
    if errors:
        open(os.path.join(out, 'sarvam_errors.txt'), 'w').write('\n'.join(errors) + '\n')


if __name__ == '__main__':
    main()
