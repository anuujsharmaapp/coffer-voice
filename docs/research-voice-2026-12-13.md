# Voice research - 13 Dec 2026 (for COFFER reels)

## The ask (Anuj, 13 Dec 2:53 PM, verbatim)
"No it's still not fine. Do a deep research on all the sounds in sarvam and every other way you can. Do it and then
Put all of that into our voices. Make sure it becomes completley human and make it perfect for our reels. It has to be
influencing exciting and convincing"

## Bottom line
1. Every free open Indian voice model we tried (9 Nov - 13 Dec: Supertonic, Piper rohan, Kokoro, AI4Bharat FastPitch,
   Indic Parler Rohit/Aman, Veena, Svara, Maya1, Maya 2 Shaunak/Nakul/Satvik/Abhay/Akshat/Ritvik, Chatterbox "voice B")
   came back robotic or South Indian. Their Hindi training audio is mostly recorded in South India, and the synthetic
   voices are flat. New open models found today do not change that (see the table at the end).
2. The voices Anuj liked (Shubh, Ratan, Mohit) are Sarvam's. Sarvam's licence lets us use the audio in reels but forbids
   using it to build or train another voice and forbids impersonation, so a Sarvam voice cannot be copied into ours.
3. The most human voice technology available today is Google's Gemini 3.8 Flash TTS: first on Hume AI's quality index
   and voice-design benchmark (also best at accents), first on the Artificial Analysis / Magic Hour board (2 Dec), and in
   VoiceArena's 44,000-vote test Gemini won about 9 of every 10 decisive matchups (ElevenLabs 2nd, Sarvam Bulbul v3 3rd).
   It speaks Hindi (130 languages) and its Voice design makes a brand-new voice from a written description (age, accent,
   timbre) - a voice that is COFFER's own, copied from nobody.
4. Recommendation: design the COFFER voice in Gemini (free: 10 requests a day; one request = one whole reel read), keep
   Sarvam's untried reels/ads personas as the paid backup.

## Sarvam - every voice and control (Bulbul v4 Flash)
- 200+ persona voices (222 IDs), named <name>_<language>_<style>; "enhi" = English + Hindi (Hinglish). Any persona takes
  any language_code. bulbul:v3 has 37 named speakers.
- Male Hindi / Hinglish personas by style (docs voices page; gender inferred from names except featured ones):
  - Hinglish: shubh_enhi_ads (the API default; Anuj's pick 11 Dec at pace 1.2), shubh_enhi_companion ("low, lively,
    expressive"), shubh_enhi_banking, sunny_enhi_customer
  - Ads / sales: shubh_hi_ads, sunny_hi_ads, aryaman_hi_ads, mukul_hi_ads, aditya_hi_sales, tarun_hi_sales
  - Reels / social: sunny_hi_reels, rehan_hi_social, chirag_hi_social, vaibhav_hi_social, vipul_hi_social,
    ratan_hi_social, shubh_hi_stories_mixed
  - News / sports: ashok_hi_news, anand_hi_news, ratan_hi_sports
  - Conversational: aayan, amit, ashutosh, kabir, manan, rahul, sumit, aditya, mani, mohit, tarun (_hi_conversational)
  - Customer: shubh_hi_customer, shubh_hi_ecomm, ratan_hi_customer_expressive, ratan_hi_latenight(_warm)
  - Narration / stories: anand/mahesh/ratan_hi_documentary, shubh_hi_stories_dramatic, mukul_hi_suspense
  - Also devotional, character, recovery and kids personas.
- Tried 11-12 Dec: shubh_enhi_ads, shubh_hi_ads, shubh_hi_stories_dramatic, shubh_enhi_companion, ratan_hi_social,
  ratan_hi_sports, ratan_hi_customer_expressive, mohit_hi_conversational, anand_hi_news (+ v3 shubh/anand/ratan/mohit).
- NEVER tried (prepared in coffer-voice voice/sarvam_reels_t43.json): sunny_hi_reels, sunny_hi_ads, aryaman_hi_ads,
  mukul_hi_ads, aditya_hi_sales, tarun_hi_sales, rehan/chirag/vaibhav/vipul_hi_social, shubh_hi_stories_mixed.
  Sarvam's own expert rankings cover sales, collections and support only - not ads or reels.
- Controls: pace 0.5-2.0 (default 1.0); pitch -0.5 to 0.5; loudness 0.1-2.5; temperature 0.01-1.0 (default 0.6,
  "controls expressiveness"); enable_preprocessing for numbers/dates/rupees; a pronunciation dictionary (dict_id) for
  brand names instead of respelling. No SSML, no emotion tags. Changing a persona's STYLE (e.g. _customer -> _reels)
  "often works better than switching voice".
- Writing: Indic words in Devanagari, English words in Latin (romanised Hindi "degrades quality"); "!" = emphasis and
  pause; "..." only rarely (choppy); short sentences; split long text only at sentence ends.
- Price: v4 Flash Rs 20 per 10,000 characters (a 730-character reel = about Rs 1.5 a take); v3 Rs 30; voice cloning
  (beta) Rs 30. Our Rs 100 sign-up credit is used up (402 since 11 Dec). Daily reel, best of 4 takes: ~Rs 200 a month.

## Every other way
| Way | Human? (evidence) | Hindi / Hinglish | Cost | Our voice? |
|---|---|---|---|---|
| Gemini 3.8 Flash TTS + Voice design | #1 Hume quality index, #1 voice design, best accents; VoiceArena ~9 of 10 wins | Hindi + auto language; earlier Gemini TTS rated Hinglish clean at language switches | Free 10 requests/day (3/min, since 3 Nov); paid $9 per 1M audio tokens (~Rs 0.85 per 45 s), $18 from 1 Jan 2027 | Yes - designed from words, stored a year (200 per project) |
| Sarvam Bulbul v4 Flash | Anuj liked Shubh / Ratan / Mohit; VoiceArena 3rd overall | Made for Hinglish | Rs 1.5 a take | No - Sarvam's personas |
| ElevenLabs v3 / v4 | VoiceArena 2nd; standard for Indian faceless channels | Hindi + Hinglish | Starter $5 a month (commercial licence; free plan is not commercial) | Library or cloned voices |
| OpenAI gpt-4o-mini-tts, Inworld TTS-2, Cartesia, Smallest Lightning, Commotion | Behind Gemini / ElevenLabs in the 2026 tests | Varies | Paid | No |
| Free open models (Dhvani TTS, Pocket TTS Hindi, Indic-Mio, Hinglish TTS on IndicF5, XTTS-v2 Hinglish, Maya 2 ...) | Robotic / South Indian for us | Some Hinglish | Free | One fixed voice or cloning; licences unclear for some |

Gemini details: Interactions API (POST /v1beta/interactions, model gemini-3.8-flash-tts, text + speech_metadata "style"
for delivery, speech_config voice = a prebuilt name or a designed voice_... id); answer is a 24 kHz WAV. Voice design:
POST /v1beta/voices {store: true, voice: {type "prompted", gender, language_code, prompted.input = 1-2 sentences of
permanent traits}} returns the id plus a sample. Keep emotion in "style", keep accent in the design. Inline tags use
angle brackets (<short pause>, <long pause>; never <sigh> / <laugh> - Anuj hated the sigh). Free-tier text is used by
Google to improve its products (paid tier: not); our reel scripts are public anyway.

## How professionals make an AI voiceover sound human (and where we stand)
- Write for the ear: short lines, contractions, questions, friend talk - done (Test 42 script, same facts).
- Speak whole sentences or the whole reel in one go, not line by line glued together - done (Test 42; Gemini reads the
  whole reel in one request).
- Direct the delivery: curious hook, conviction on the offer, lean in on warnings, warm close - in the Gemini style note.
- Make several takes and keep only takes where every word is right - done (Hindi read-back + strict checks for laptop,
  Lenovo, ThinkPad, credit card, thirty first, coffer dot gold).
- Finish the whole read once: one loudness (-14 LUFS), light EQ and compression, short natural beats, no per-line
  levelling - done (build42).
- The very top method for "completely human" is speech-to-speech: a real person performs the lines and the voice is
  re-voiced - it needs a human performance, so it is not used.

## Built (coffer-voice)
- .github/workflows/voice-gemini.yml + voice/gen_gemini.py + voice/gemini_jobs.json: designs three COFFER voices
  (Dost - warm late-20s Delhi creator; Bhai - charismatic early-30s, slightly deep; Josh - energetic mid-20s), plus
  prebuilt Fenrir ("excitable"), each reading the whole Lenovo x Axis reel in one go, then the Hindi read-back. It also
  lists Google's voice library for any Hindi / Indian voices. Waits for the repository secret GEMINI_API_KEY; at most 9
  requests a run, 22 s apart.
- voice/sarvam_reels_t43.json: Sarvam's 11 untried reels / ads personas + shubh_enhi_ads, whole read, pace 1.2,
  temperature 0.7 and 0.9 (~Rs 35) - needs a top-up.

## Sources
- Sarvam: docs.sarvam.ai voices, best practices (v4 Flash), writing guide, pricing; sarvam.ai/apis/text-to-speech
- Gemini: ai.google.dev models/gemini-3.8-flash-tts, voice-design, speech-generation; aistudio.google.com/docs/pricing;
  blog.google "Gemini 3.8 text-to-speech says hello"; deepmind.google speech generation (Hume benchmarks);
  discuss.ai.google.dev (free tier 3 RPM / 10 RPD since 3 Nov; Tier 1 100 RPD)
- Rankings: voicearena-tts-2026-benchmark-blog.vercel.app (June 2026, 44,000 votes); magichour.ai leaderboard (2 Dec 2026)
- ElevenLabs pricing (elevenlabs.io/pricing/api); techstackups.com blind TTS test; respeecher.com and capcut.com guides
