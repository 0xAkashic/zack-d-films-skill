---
name: house_3d_video
description: The house end-to-end pipeline for realistic Zack D Films-style 3D story shorts — topic catalog-check, fact-checked script, voice (recorded or cloned), VIDEO-PLAN, Blender code package (common.py + stages 00-07), local stage builds, gate stills with visual QA, fix rounds, stage-06 finalize with packed-texture probe, full frame render, frame collect with magenta scan, assembly (captions + SFX + voice), delivery with title pack. Use when making a new realistic 3D short in this pipeline, or continuing/fixing/rendering one already in it. Setup: see references/INSTALL.md. Worked example: see example/.
---

# House 3D video pipeline (Zack-style realistic shorts)

The complete way to make these videos, distilled from four finished builds.
This skill is the process; pair it with a Blender technique pack for MPFB2
characters (rigs, ARKit expressions, painted clothing prints, room sets) and
with the stills-QA rules in `references/HOUSE-RULES.md`.

## STEP 0: ask first (always, before any work)

Ask in ONE message and wait for the answers:

1. **Channel brand name:** what is the channel's brand name? The AI asks
   this FIRST, before any other work. The brand goes
   on the characters' clothing as a FRONT print only, and into the title
   pack. Never hardcode a brand from an earlier video — ask every time.
   Never use "Why & How 3D" as a default — that was only the example
   video's brand.
2. **Topic / niche:** what is this video about? If they have no topic, offer
   5 catalog-checked ideas (Phase 1) and let them pick.
3. **Length:** how long? (The duration stated for THIS video wins over any
   default.)
4. **Script:** do they already have one? A pasted script alone is NOT a
   build order — confirm before building.

Only after these answers: plan characters, set and shots.

## Setup

Install everything in `references/INSTALL.md` first (Blender 5.2.0 LTS, MPFB2 +
system assets, ffmpeg, Python + numpy/scipy/pillow, DejaVu Sans). The kit
also holds the code-writer brief (`references/HOUSE-RULES.md`), small tools
(`templates/scripts/`), the assembly scripts (`templates/assembly/`), and a complete
worked project (`example/standup-dizzy/`).

## The binding quality bar

- **Fully realistic, no compromise.** Every beat is a realistic scene of the
  thing actually happening. Internal things are shown as the real
  organ/process — never icons, rings, labels, diagram panels, X-ray
  cutaways, plug metaphors or glowing text.
- **Explanation through visual action**, like Zack does. Text graphics must
  NOT carry the explanation — captions only.
- If a beat can't be shown realistically, re-stage it. Judge every gate
  still by one question: **does this look real?**
- One single narrator throughout.

## Phase 1 — Topic: catalog-check first

- Before offering or accepting a topic, search Zack D Films' OWN channel
  for it (strict channel match). He has already done: brain freeze,
  wrinkled fingers, knuckle cracking, swallowed gum, goosebumps, hypnic
  jerk, ears pop on plane, photic sneeze, stomach growling, déjà vu,
  hiccups mechanism, rock paper scissors, arm wrestling, tug of war.
  Never propose a topic he has done.
- Single-pass catalog checks are FALLIBLE. Re-verify the CHOSEN topic with
  a targeted search immediately before writing the script.

## Phase 2 — Script

- Zack D Films style: narrator-driven hype voiceover, ~2.7 words/second
  (30 s ≈ 80 words; 45 s ≈ 125 words).
- Fact-check every load-bearing claim BEFORE writing; no invented numbers.
  If a fact-check correction changes a line, confirm it before voice.
- The script is approved before any voice or build work.
- If the narrator will record the voice themselves, hand them the script
  as ONE continuous paragraph, not lines.

## Phase 3 — Voice

- **The voiceover must be supplied by the user of this skill.** No voice,
  no voice recording and no voice clone is included in this repo — the
  example's voice WAV is not included either (only its `timing.json`).
  Per video, decide the route: (a) a human recording (master the WAV:
  loudness ≈ −15 LUFS, true peak ≤ −2), or (b) a voice clone built by the
  user from their own voice (see references/INSTALL.md §4).
- Produce line by line with 0.25 s gaps; write `voice/timing.json`
  (per-line start/end/text). Final timing comes ONLY from the final voice.
- Total frames = ceil(voice_seconds × 30) + ~45-frame settle tail.

## Phase 4 — Video plan

Write `VIDEO-PLAN.md` and settle it before code:
- Locked format: **720×1280, 30 fps, Cycles, 16 samples, OpenImageDenoise
  ON**, probe line `SETUP OK CYCLES 16 DENOISE True 720 1280 FPS 30`.
- **New MPFB characters for every video** — cast size varies (2, 4, 5, 6,
  even 10); never locked to a fixed family. Clothing carries the brand
  name as a **FRONT print only** (a back print renders mirrored —
  confirmed defect).
- Shot table: one shot per beat; interiors are real anatomy in real tissue
  (organ inside its body context — heart inside a chest with lungs/ribs/
  diaphragm, eye inside a dark head cavity, vessels inside muscle).
  No void backgrounds behind interiors.
- Varied camera moves; the plan's shot table becomes `SHOTS` in common.py.

## Phase 5 — Code package

- Recommended route: a code-writer chat trained for this work — give it
  `references/HOUSE-RULES.md`, this SKILL.md and your technique pack, then order
  each video's package from it (see the example's VIDEO-PLAN → package).
  Writing the code directly also works; the example package is the
  reference either way.
- Package shape: `common.py` + stages `00_paint_tee.py` …
  `07_render_full.py`. House rules baked in: shared common.py,
  cross-platform path auto-detect, probe line, ALL textures packed,
  **stages 06/07 refuse to run without `gate_stills/APPROVED.txt`**,
  resumable range render in 07, self-contained stages that stop loudly
  on error.
- Blender 5.2 only (the scenes cannot open in 4.x).

## Phase 6 — Local stage builds

- Run stages in order (00 paint → 01 character → 02 set → 03 anatomy →
  04 animation). Verify each stage's OK line and output blend ON DISK.
- **If anything errors, stop and surface it** — which stage/frame and what
  error. Never silently retry.
- Quick test renders to verify a fix: 40% resolution, 6 samples, no
  denoise, hide the other INT_* collections, use the shot's camera
  (`templates/scripts/test_render.py`). Test renders are for checking only —
  never present them as the quality to expect.

## Phase 7 — Gate stills (the approval gate)

- Render the gate stills (one key frame per shot + a settle-tail extra) at
  FINAL quality (720×1280, 16 samples, OIDN) with stage 05. On a slow
  machine render them wherever you render frames — but always at final
  settings; a cheap still hides exactly the defects the gate exists for.
- QA every still YOURSELF before showing anyone: contact + matching shadow
  (no floating), no cropped limbs, face not hidden/bowed, hand visibly ON
  its target, no mirrored print, no stray cloth, interiors real tissue not
  candy plastic, exposure not blown.
- Auto-check numbers can lie (a wrist metric read 36 mm in every round
  while the photos showed the hand gripping the rail — the solver targeted
  the wrist head, the checker measured the tail). **Eyes decide.**
- Present per-beat pass/fix/fail verdicts honestly, name the weakest
  shots, and wait for approval. No full render before approval.

## Phase 8 — Fix rounds (known defect library)

- **Vanishing legs:** the MPFB mask modifier (`Delete.<garment>`) matches
  the ORIGINAL full-length garment; if stage 01 cuts the garment (shorts),
  unmask every body vertex below the hem in stage 01 + add a thigh-band
  face-count self-check that dies loudly if it fails.
- **Blown exposure:** the living-room set has THREE area lights (Window +
  Ceiling_Fill + Front_Fill) plus world. The dead-on Front_Fill is what
  whites out face close-ups. Proven good stack: Window 360, Ceiling_Fill
  80, Front_Fill 45, Lamp 22, world strength 0.13 (Khronos PBR Neutral).
- **Candy interiors:** translucent + SSS materials glow pale under
  interior lights. Clamp in stage 03 main() over LEG_/NECK_/HEART_/BRAIN_/
  EYE_ materials: base colour ×0.68 (unlinked sockets), roughness ≥ 0.52,
  coat ≤ 0.05, subsurface weight ≤ 0.25, alpha ≥ 0.85 when translucent.
- **Heart:** one tapered metaball muscle (stiffness ~1.15) + displace
  noise, deep-red matte (0.33, 0.038, 0.038), SSS 0.25. Great vessels must
  START INSIDE the muscle (first point ≈ top −0.032) and the descending
  aorta must run down to the diaphragm — a vessel end hovering in air is
  a fail. Keep lungs nudged out/back so they don't poke through the SVC.
  Chest cavity: lungs, 5 rib arcs, diaphragm, dark shell — NOT parented
  to the pulsing heart root.
- **Hand misses its target:** (a) aim at the TRUE built position — stage
  02 stores scene props (`wh3d_grip`/`wh3d_wrist`) from the actual rail;
  stage 04 and 05 read them. Never trust layout guesses (a 0.12 m error
  hid inside a 0.20 m tolerance). (b) `key_bones` must keyframe bone
  LOCATION as well as rotation, or the solved pose loses its reach on
  save.
- **Floating sit:** time the sit so it COMPLETES before the gate frame
  (check hips-on-cushion at the still's frame, not the shot's start).
- **Corrupt tube meshes (stage 05 SIGSEGV root cause):** a tube builder
  that resamples the path must interpolate the radius list to the new
  length — faces pointing past the vertex array segfault Cycles/bmesh
  with no error message. Bisect suspect objects with bmesh.from_mesh.
- Metaball conversion renames objects — look objects up by prefix after
  conversion, never by exact name.

## Phase 9 — Finalize (stage 06)

- Create `gate_stills/APPROVED.txt` only after approval.
- Stage 06 re-checks the voice, packs ALL textures, re-opens the saved
  FINAL blend and must print `PACK OK: N images packed, 0 unpacked` +
  the probe line.
- **MAGENTA LESSON:** a render made from a blend with unpacked textures
  comes back with magenta walls/floors. Probe BEFORE rendering; after
  rendering, magenta-scan every frame BEFORE assembly
  (`templates/scripts/magenta_scan.py`).

## Phase 10 — Full render

- Render the finalized blend's full frame range with stage 07 (it takes a
  range argument and skips frames already on disk, so ranges can be split
  across machines/time and resumed safely).
- **Test batch first, always:** render frames 1–25, require the probe
  line `SETUP OK CYCLES 16 DENOISE True 720 1280 FPS 30` in the log and
  25/25 frames on disk that look right. Only then commit to the full run.
- Budget honestly: at 16 samples a frame takes ~30–60 s of CPU; a
  1,287-frame short is hours, not minutes. Plan the render window before
  promising a delivery time.

## Phase 11 — Collect + assemble

- Gather all rendered PNGs into one folder and verify the count ON DISK:
  exactly N/N frames, no gaps, no duplicates. Then the magenta scan.
  Only then assemble.
- Assembly = `templates/assembly/` (read its README): prep.py links the frame
  sequence, builds word-chunk captions from timing.json (accent-coloured
  punch words), synthesizes the SFX track; encode.sh mixes voice + SFX,
  upscales to 1080×1920, burns captions, encodes the final MP4.
- Verify the MP4: 1080×1920, duration = frames/30, loudness ≈ −15 LUFS /
  true peak ≤ −2 (measure; this ffmpeg's `alimiter` AUTO-LEVELS UP —
  never use it as a ceiling), full decode clean.

## Phase 12 — Delivery

- Deliver the MP4 plus a title pack: 3–4 title options with one marked
  recommended, a copy-paste description grounded in the RECORDED script
  (with any science fixes applied — never describe the pre-fix version),
  tags, a pinned comment, and thumbnail text. Thumbnails are original
  art, never a frame from the video.
- Report honestly: final file specs (resolution, seconds, frames,
  LUFS/TP) and anything that stayed weak. An accepted-but-weak delivery
  is recorded as a lesson, not a success.

## Standing rules (all phases)

- Ask the brand name first (Step 0). New characters every video. Front
  print only. One narrator.
- Script approval → voice → plan → code → stills approval → render.
  Never skip a gate because a previous video passed it.
- If it errors, say so at once, with the stage/frame and the error.
- Progress claims come from disk (file sizes, frame counts, log lines),
  never from a dispatch receipt or a spinner.
- Character-quality ceiling: MPFB skin/hands are the known weak point
  (short arms, coarse fingers — some poses are geometrically impossible;
  measure reach before promising a pose).
