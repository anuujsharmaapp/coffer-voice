"""phon.py with timings (11 Dec 2026, Test 31): each sound with its start and end (20 ms frames, CTC greedy), so the length
and pitch of each syllable of a word can be measured afterwards (e.g. "thousand": THOU long and high, -sand short, as in
standard and North Indian English).

usage: python voice/phon2.py <clips dir> <file name regex> <out.json>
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
    blank = proc.tokenizer.pad_token_id
    rows = {}
    for f in sorted(os.listdir(src)):
        if not f.endswith(".wav") or not re.search(pattern, f):
            continue
        y, _ = librosa.load(os.path.join(src, f), sr=16000, mono=True)
        x = proc(y, sampling_rate=16000, return_tensors="pt").input_values
        with torch.no_grad():
            logits = model(x).logits[0]
        ids = torch.argmax(logits, dim=-1).tolist()
        sec = len(y) / 16000 / max(1, len(ids))
        segs, prev = [], None
        for i, t in enumerate(ids):
            if t != prev and t != blank:
                segs.append([proc.tokenizer.convert_ids_to_tokens(t), i, i + 1])
            elif t == prev and t != blank and segs:
                segs[-1][2] = i + 1
            prev = t
        rows[f] = [{"p": p, "s": round(a * sec, 3), "e": round(b * sec, 3)} for p, a, b in segs]
        print(f, " ".join(s["p"] for s in rows[f]), flush=True)
    json.dump(rows, open(outp, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
