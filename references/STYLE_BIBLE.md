# Style bible — the measured house formula

Everything below is a value or rule measured from finished, approved
builds — not taste. When a build disagrees with this file, the build is
wrong until proven otherwise.

## Format lock
- Render: **720×1280, 30 fps, Cycles, 16 samples, OpenImageDenoise ON**
- Probe line (must appear in every stage/render log):
  `SETUP OK CYCLES 16 DENOISE True 720 1280 FPS 30`
- Delivery: **1080×1920** (lanczos upscale + light unsharp at assembly),
  libx264 crf 17, AAC 192k, faststart
- Audio: **≈ −15 LUFS, true peak ≤ −2 dB**, 48 kHz. Measure the finished
  MP4; never guess, and never use ffmpeg's `alimiter` as a ceiling
  (it auto-levels UP — loudnorm + pure gain trims only)

## Script formula
- Narrator-driven hype voiceover, **~2.7 words/second**
  (30 s ≈ 80 words · 40 s ≈ 110 words · 45 s ≈ 125 words)
- One narrator, start to finish. Hook in line 1 (the phenomenon, stated
  as it feels), mechanism in the middle lines, rescue/reversal, and a
  closer that raises the stakes ("…and you faint")
- Every number must be a real, checkable value (e.g. standing pools
  ~500–800 mL of blood in the legs). No invented statistics, ever
- Fact-check first; the script is approved before voice

## Visual formula
- **Fully realistic scenes of the thing happening.** Interiors are the
  real organ in its real context: heart inside a chest (lungs, ribs,
  diaphragm, dark cavity), eye inside a dark head cavity, vessels inside
  muscle. No icons, diagrams, X-ray panels, labels or glowing text —
  captions are the only text
- New MPFB characters per video; brand name as a **front-only** clothing
  print (back prints render mirrored)
- Living-room exposure stack that survives close-ups: Window 360,
  Ceiling_Fill 80, Front_Fill 45, Lamp 22, world 0.13, Khronos PBR
  Neutral. (A dead-on front fill is what whites out faces.)
- Interior materials after the anti-candy clamp: base ×0.68, roughness
  ≥ 0.52, coat ≤ 0.05, subsurface ≤ 0.25, alpha ≥ 0.85

## Captions
- Word chunks of ~3 words, timed proportionally from the voice timing
- DejaVu Sans bold 68 at 1080×1920, white, black outline 7, bottom
  margin 300
- Accent colours on punch words only: red = danger, yellow = sensation,
  green = good news

## The gate
- 11 stills at FINAL settings (one key frame per shot + settle tail)
- Judge by eye: contact + shadow, nothing floating, nothing cropped,
  hand ON its target, face readable, interiors tissue not plastic
- Auto metrics are advisory only — a wrist metric read 36 mm in three
  straight rounds while the photos showed the grip. **Eyes decide.**

## Defect library (each one cost a real round)
1. MPFB garment mask hides the legs when the garment is cut → unmask
   below the hem + thigh-band self-check in stage 01
2. Tube builder resamples path but not the radius list → corrupt mesh,
   stage 05 SIGSEGV with no error → interpolate radii; bisect with bmesh
3. Bone location not keyframed → solved reach lost on save → key
   location AND rotation in `key_bones`
4. Aim points guessed from layout → hand misses by centimetres → stage
   02 stores the TRUE built targets as scene props; 04/05 read them
5. Sit animation still mid-air at the gate frame → finish the sit
   before the gate frame
6. Translucent + SSS interiors glow candy-pink → the clamp above
7. Vessel ends hovering outside the heart muscle → start vessels
   inside the muscle; descending aorta reaches the diaphragm
8. Unpacked textures → magenta frames → stage-06 pack probe +
   magenta scan before assembly
