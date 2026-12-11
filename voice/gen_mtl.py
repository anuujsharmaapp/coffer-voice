"""Hinglish in voice B (11 Dec 2026, Test 32). Chatterbox Multilingual (Resemble AI, MIT; 23 languages incl. Hindi).

usage: python voice/gen_mtl.py <ref key> <variant key> <out dir> [<line id prefixes, comma separated>] [<accent ref key>]

Anuj 11 Dec 11:22 PM: "Voice is perfect. Let's finalise this one. Now let's turn up the notch for hinglish and start making the
voice and script in hinglish". Voice B = the sound of f2 (S3Gen reference) with the words and rhythm steered by the n1 clip
(T3 conditioning) - the same split as gen_cb.py, here with the multilingual T3 and language "hi". Hinglish lines are written
in Devanagari (English words spelt the way Hindi writes them, e.g. "लैपटॉप"), so the Hindi model says them as an Indian does;
a few lines also come with English words in Latin letters (ids X..) to compare. Settings, refs and lines: voice/mtl_jobs.json.
"""
import json
import os
import random
import sys
import time

import numpy as np
import torch
import torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS, Conditionals


def main():
    ref_key, var_key, out = sys.argv[1], sys.argv[2], sys.argv[3]
    only = [x for x in (sys.argv[4].split(",") if len(sys.argv) > 4 else []) if x]
    acc_key = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] else None
    jobs = json.load(open("voice/mtl_jobs.json"))
    lang = jobs.get("language", "hi")
    ref = jobs["refs"][ref_key]
    acc = jobs["refs"][acc_key] if acc_key else None
    v = jobs["variants"][var_key]
    os.makedirs(out, exist_ok=True)
    torch.set_num_threads(os.cpu_count() or 4)
    t0 = time.time()
    model = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    print(f"model loaded in {time.time() - t0:.0f} s; ref {ref}; accent {acc}; variant {var_key} {v}; language {lang}", flush=True)
    tag = f"{ref_key}{var_key}" + (f"-{acc_key}" if acc_key else "")
    model.prepare_conditionals(acc or ref, exaggeration=v["exaggeration"])
    if acc:
        t3_acc = model.conds.t3
        model.prepare_conditionals(ref, exaggeration=v["exaggeration"])
        model.conds = Conditionals(t3_acc, model.conds.gen)
    rows = []
    for seed in jobs["seeds"]:
        for line in jobs["lines"]:
            if only and not any(line["id"].startswith(o) for o in only):
                continue
            torch.manual_seed(seed)
            random.seed(seed)
            np.random.seed(seed)
            t = time.time()
            wav = model.generate(
                line["text"],
                language_id=lang,
                exaggeration=v["exaggeration"],
                cfg_weight=v["cfg_weight"],
                temperature=v["temperature"],
            )
            name = f"mtl_{tag}_{line['id']}_s{seed}.wav"
            ta.save(os.path.join(out, name), wav, model.sr)
            secs = wav.shape[-1] / model.sr
            took = time.time() - t
            rows.append({"file": name, "line": line["id"], "text": line["text"], "seed": seed, "ref": ref_key,
                         "accent": acc_key, "variant": var_key, "settings": v, "seconds": round(secs, 2),
                         "took": round(took, 1)})
            print(f"{name}: {secs:.1f} s of speech in {took:.0f} s", flush=True)
    json.dump(rows, open(os.path.join(out, f"mtl_{tag}.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
