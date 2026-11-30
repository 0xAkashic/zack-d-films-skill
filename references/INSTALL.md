# Install — what you need for this pipeline

Everything here is free. Install in this order.

## 1. Blender 5.2.0 LTS (required, exact major version)
The character/scene files are Blender-5 format; Blender 4.x cannot open them.
- Download the portable build for your OS:
  https://download.blender.org/release/Blender5.2/blender-5.2.0-linux-x64.tar.xz
  (Windows/macOS builds of 5.2.0 LTS work the same way.)
- No GPU is required — Cycles on CPU works, just slower. A GPU or a second
  machine only changes render time, never the process.

## 2. MPFB2 (required — the human characters)
- In Blender: Edit → Preferences → Get Extensions → search "MPFB" → Install.
  Or: https://extensions.blender.org/add-ons/mpfb/
- Also install the MPFB **system assets** pack when MPFB offers it (base
  meshes, skin, eyes, teeth). Without it, stage 01 dies with
  "none of the MPFB assets are installed".

## 3. Set/props assets (as needed per video)
- Poly Haven (CC0): HDRIs, textures, models — https://polyhaven.com
  Download what the video's VIDEO-PLAN.md lists; stage 06 packs everything
  into the .blend, so assets only need to exist at build time.

## 4. Voice (pick one route — you supply the voice)
- **Record it yourself** — any mic; master to ≈ −15 LUFS, true peak ≤ −2 dB.
- **Voice clone (optional, your own voice only):** VoiceStudio (open source) with the OmniVoice
  model gives a consistent narrator clone:
  https://github.com/debpalash/VoiceStudio — model downloads on first run
  (~3.3 GB, CC-BY-NC). Any other TTS/clone tool works too; the pipeline only
  needs per-line WAVs + a `timing.json` (see the example project).
  No voice, recording or clone is included in this repo.

## 5. ffmpeg (required — assembly)
- ffmpeg 8.x recommended: https://ffmpeg.org/download.html
- Check: `ffmpeg -version`. The assembly uses libx264, AAC and the
  `subtitles` filter (libass) — distro builds include them.

## 6. Python 3.10+ (assembly prep + tools)
```
pip install numpy scipy pillow
```
- numpy/scipy: SFX synthesis + audio mixing in `kit/assembly/prep.py`
- pillow: `kit/tools/magenta_scan.py`

## 7. Font for captions (required)
- **DejaVu Sans** (bold) — the caption style in prep.py names it.
  Most Linux distros ship it; otherwise: https://dejavu-fonts.github.io

## 8. A code-writer chat (recommended)
The Blender stage code is long. The house workflow uses a Claude chat
trained for it: give the chat `kit/HOUSE-RULES.md`, this skill's SKILL.md,
the stills-QA rules, and the technique pack you use — then order each
video's package (common.py + stages 00–07) from it. You can also write the
code yourself; the example project is a complete working reference.

## Sanity checks after install
- `blender --version` → 5.2.0 LTS
- Open the example's stage scripts and read `common.py` — every stage prints
  a probe line: `SETUP OK CYCLES 16 DENOISE True 720 1280 FPS 30`.
  If your probe line differs, your scene settings are wrong; fix them
  before rendering anything.
