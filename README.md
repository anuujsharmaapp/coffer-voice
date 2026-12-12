# coffer-voice

Free voice-overs for COFFER (coffer.gold) reels, made on GitHub's free servers with open Indian text-to-speech models
(no paid services, no credits). Scripts go in, audio files come out; the reel is then edited from the audio.

## Hinglish in voice B (12 Dec 2026, Test 34)
Anuj 9:19 AM: Hinglish pronunciation bad, robotic - make it human, use open GitHub tools.
- Speaker: Veena (maya-research/Veena, Apache-2.0) says Hinglish like Indian speakers - English words English, Hindi Hindi
  (voice.yml, jobs.json V = mixed script, W = all Devanagari; W with "एक सेकंड... रुको!" keeps "ruko").
- Its own voices are high (197-264 Hz) and were turned down on 9 Dec, so every take is turned into voice B:
  vc.yml (Chatterbox VC - closest to voice B, 0.915), vc-seed.yml (Seed-VC, pinned, 0.88), vc-knn.yml (kNN-VC, pinned, swaps
  each 20 ms for real voice B pieces from branch pool-b, 0.89, 16 kHz), vc-ov.yml (OpenVoice, 0.81 - not used).
- Each conversion changes a few sounds (likha -> nikha, kholo -> khulo); readback.yml (Hindi Whisper) on every take and pick per
  line. Lenovo H3: whole-voice read-back near word-perfect.
- Branch tmp-noop was pushed by mistake on 12 Dec (points at a main commit) - safe to delete.
