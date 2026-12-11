"""Read Hinglish takes back with Whisper large-v3-turbo (faster-whisper, int8, CPU) in Hindi (11 Dec 2026, Test 32).
usage: python voice/readback.py <clips dir> <file name regex> <out.json> [<language, default hi>]
The read-back models on the workspace are English ones; this one knows Hindi, so a Hinglish take can be checked word by word."""
import json
import os
import re
import sys

from faster_whisper import WhisperModel


def main():
    src, pattern, outp = sys.argv[1], sys.argv[2], sys.argv[3]
    lang = sys.argv[4] if len(sys.argv) > 4 else "hi"
    model = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    rows = {}
    for f in sorted(os.listdir(src)):
        if not f.endswith(".wav") or not re.search(pattern, f):
            continue
        segs, info = model.transcribe(os.path.join(src, f), language=lang, beam_size=5, vad_filter=False,
                                      condition_on_previous_text=False)
        rows[f] = " ".join(s.text.strip() for s in segs)
        print(f, rows[f], flush=True)
    json.dump(rows, open(outp, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
