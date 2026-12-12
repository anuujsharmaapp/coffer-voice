"""Hinglish in voice B's sound with IndicF5 (12 Dec 2026, Test 34). AI4Bharat IndicF5 (MIT): F5-TTS trained on 1,417 hours
of speech in 11 Indian languages; it copies a voice from a short reference clip and its transcript.

usage: python voice/gen_f5.py <ref key> <out dir> [<line id prefixes, comma separated>]
Settings, refs and lines: voice/f5_jobs.json. The model is gated on Hugging Face (HF_TOKEN)."""
import json
import os
import random
import sys
import time

import numpy as np
import soundfile as sf
import torch
from transformers import AutoModel


def main():
    ref_key, out = sys.argv[1], sys.argv[2]
    only = [x for x in (sys.argv[3].split(",") if len(sys.argv) > 3 else []) if x]
    jobs = json.load(open("voice/f5_jobs.json"))
    ref = jobs["refs"][ref_key]
    os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 4)
    t0 = time.time()
    model = AutoModel.from_pretrained("ai4bharat/IndicF5", trust_remote_code=True)
    print(f"model loaded in {time.time() - t0:.0f} s; ref {ref_key}", flush=True)
    rows = []
    for seed in jobs["seeds"]:
        for line in jobs["lines"]:
            if only and not any(line["id"].startswith(o) for o in only):
                continue
            torch.manual_seed(seed)
            random.seed(seed)
            np.random.seed(seed)
            t = time.time()
            audio = model(line["text"], ref_audio_path=ref["audio"], ref_text=ref["text"])
            audio = np.asarray(audio)
            if audio.dtype == np.int16:
                audio = audio.astype(np.float32) / 32768.0
            name = f"f5_{ref_key}_{line['id']}_s{seed}.wav"
            sf.write(os.path.join(out, name), np.array(audio, dtype=np.float32), 24000)
            secs = len(audio) / 24000
            rows.append({"file": name, "line": line["id"], "seed": seed, "ref": ref_key, "seconds": round(secs, 2),
                         "took": round(time.time() - t, 1)})
            print(f"{name}: {secs:.1f} s in {time.time() - t:.0f} s", flush=True)
    json.dump(rows, open(os.path.join(out, f"f5_{ref_key}.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
