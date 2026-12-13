# coffer-voice

Free voice-overs for COFFER (coffer.gold) reels, made on GitHub's free servers with open Indian text-to-speech models
(no paid services, no credits). Scripts go in, audio files come out; the reel is then edited from the audio.

## THE REEL VOICE: COFFER Dost (13 Dec 2026, Anuj 3:59 PM "Dost iş done. An we will keep improving it")
- Gemini 3.8 Flash TTS with a voice DESIGNED for COFFER from words (voice_icytaespwwbc; nobody's voice copied). Secret
  GEMINI_API_KEY (free tier: 10 speak requests a day, 3 a minute, resets 1:30 PM IST; designs are free).
- Lane: voice/gemini_jobs.json -> voice-gemini.yml (whole reel in ONE request; gemout/ -> branch voice-out-<run>) ->
  readback.yml (Whisper large-v3-turbo, Hindi, in pieces) + listen-gemini.yml (Gemini listener). A slip counts when BOTH
  listeners agree; a slipped word can be cut out at its own sound boundaries (19 Dec reel) or the reel retaken.
- How to write for Dost: voice/dost_words.json (Devanagari for brand words, numbers in English words, no sound tags,
  patterns that made it slip). First reel: 19 Dec SBI Card (Content-Generator ce81c6f).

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
