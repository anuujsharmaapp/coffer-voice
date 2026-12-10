# COFFER's own free AI video (started 10 Dec 2026)

Anuj, 10 Dec 2026 5:16 PM: "ensure the GitHub things come after lovable" (the open-source alternatives to Higgsfield).
Open video models run on Hugging Face's free GPU minutes (ZeroGPU) through public Spaces, called with Anuj's own Hugging Face
account (repo secret HF_TOKEN, made 9 Nov; never printed). A free account gets about 5 GPU minutes a day.

- video/now first line: `probe` (list a Space's inputs, no GPU used) or `make` (render video/jobs.json) -> .github/workflows/video.yml
  -> clips + report.json on branch video-out.
- Test 1 (Lightricks/ltx-video-distilled, 512x704, 4 s): ~7 s of GPU a clip; hands, room and bag looked real, the "card" came
  out like a phone, little motion.
- Test 2 (Lightricks/LTX-2-3 = LTX-2.3 22B distilled, 1024x1536, 4 s, 24 fps): ~60-75 s a clip (so ~4 a day free); looks like
  phone footage - a man on a sofa reading his phone and smiling, hands unpacking groceries, a card tap at a shop counter (two
  people appear in that one). Product labels and the bag carry made-up brand text - prompts must keep asking for plain packs.
  Licence: LTX-2 community licence, free for companies under USD 10M a year (COFFER qualifies).
- zerogpu-aoti/wan2-2-fp8da-aoti (Wan 2.2 14B text-to-video) answered RUNTIME_ERROR on 10 Dec; zerogpu-aoti/wan2-2-fp8da-aoti-faster
  is Wan 2.2 14B image-to-video (needs an input image).
- Realistic AI video in a reel is marked as AI in the caption ("AI visuals") and on YouTube (isAiGenerated), as the platforms ask.
