"""Test 31 (11 Dec 2026): which sounds a take really says, as IPA phonemes.

usage: python voice/phon.py <clips dir> <file name regex> <out.json>

Anuj 11 Dec 9:23 PM: "B is great, just fix how they say thousand it sounds more like a South Indian. Only thousand isn't fine."
A read-back (Whisper) only says which WORD was heard; this says how it was SAID: wav2vec2 trained to write the sounds it
hears as espeak IPA (facebook/wav2vec2-lv-60-espeak-cv-ft, Apache-2.0). For "thousand" it shows e.g. the middle sound
(z as in standard English, or s) and the second vowel (a reduced "uh", or a full "aa").
"""
import json
import os
import re
import sys

import librosa
import torch
from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor

NAME = "facebook/wav2vec2-lv-60-espeak-cv-ft"


def main():
    src, pattern, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    torch.set_num_threads(os.cpu_count() or 4)
    proc = Wav2Vec2Processor.from_pretrained(NAME)
    model = Wav2Vec2ForCTC.from_pretrained(NAME).eval()
    rows = {}
    for f in sorted(os.listdir(src)):
        if not f.endswith(".wav") or not re.search(pattern, f):
            continue
        y, _ = librosa.load(os.path.join(src, f), sr=16000, mono=True)
        x = proc(y, sampling_rate=16000, return_tensors="pt").input_values
        with torch.no_grad():
            ids = torch.argmax(model(x).logits, dim=-1)
        rows[f] = proc.batch_decode(ids)[0]
        print(f, rows[f], flush=True)
    json.dump(rows, open(outp, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
