# Assembly kit — frames + voice → finished MP4

Layout expected by the scripts (one folder per video):

```
<project>/
  collect/frames/     f_0001.png ... f_NNNN.png   (your rendered frames)
  voice/vo.wav        final voice master (48 kHz)
  voice/timing.json   per-line start/end/text (drives the captions)
  assembly/           prep.py + encode.sh live here; outputs land here too
```

## Steps
1. **Verify the frames first.** Exact count, no gaps, and run
   `kit/tools/magenta_scan.py collect/frames` — a single magenta frame means
   the render blend had unpacked textures; fix that before anything else.
2. **Edit the CONFIG lines in prep.py** (NFRAMES, COLLECT_FRAMES, DUR) and
   the ACCENT word list (punch words that get coloured captions:
   red = danger, yellow = sensation, green = good news).
3. **Rewrite the SFX cues in prep.py for your story.** The shipped cues are
   the worked example from a real video (room tone, a crackle burst, a
   rising buzz, footsteps) — the synth helpers (`env_noise`, `tone`, `filt`,
   `add`) are the reusable part; the cue times/gains are per-video.
4. Run `python3 assembly/prep.py` → links `assembly/seq/`, writes
   `captions.ass` (word chunks of ~3 words timed from timing.json, DejaVu
   Sans bold 68, white/black outline, bottom margin 300 at 1080×1920) and
   `sfx.wav` (peak 0.5).
5. **Edit encode.sh CONFIG** (OUTFILE, DURATION, VOLUME_DB), run it →
   mixes voice+SFX, upscales to 1080×1920 (lanczos + light unsharp), burns
   captions, encodes libx264 crf 17 / AAC 192k / faststart.
6. **Verify the MP4**: resolution 1080×1920, duration = frames/30, loudness
   ≈ −15 LUFS with true peak ≤ −2 dB, and a full decode pass with no errors.
   Adjust VOLUME_DB and re-encode if the loudness is off — measure, never
   guess, and never use `alimiter` as a ceiling (it auto-levels UP).
