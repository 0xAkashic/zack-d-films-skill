# House 3D Video

A free skill for making **realistic Zack D Films-style 3D story shorts** in
real Blender — no AI video generator. New MPFB characters per video, real
anatomy interiors, a script → voice → build → gate-stills → render →
assembly pipeline with a visual QA gate before any full render.

Proven on **Why Your Foot Falls Asleep** (33.6 s) and **Why You See Stars
When You Stand Up Too Fast** (42.9 s, 1,287 frames) — the second one is
included here as the worked example.

## What's inside

| Path | What it is |
| --- | --- |
| `SKILL.md` | The skill: STEP 0 (asks the channel brand name first), the full pipeline, every rule, every fix |
| `templates/package/` | The full Blender stage code of the example short: `common.py` + stages 00–07 (paint, character, set, anatomy, animation, gate stills, finalize, render) |
| `templates/assembly/` | Captions (word-chunk ASS with accent colours), synthesized SFX, voice mix and the final 1080×1920 encode |
| `templates/scripts/` | Helpers: magenta scan (catches unpacked-texture renders) and the quick test renderer |
| `references/STYLE_BIBLE.md` | The measured house formula: format lock, script pace, caption/audio values, the defect library |
| `references/HOUSE-RULES.md` | The brief used to train a code-writer chat to produce the stage packages |
| `references/INSTALL.md` | Everything to install: Blender 5.2, MPFB2, ffmpeg, Python libs, fonts, voice options |
| `references/frames/` | Full-size final gate stills (720×1280) to compare your stills against |
| `references/sheets/` | The gate contact sheet of the example short |
| `example/standup-dizzy/` | The proven example's script (with fact basis), VIDEO-PLAN and voice timing |

## Install

1. Copy this folder to `~/.claude/skills/house-3d-video/` (clone it there,
   or download the ZIP and unzip it there).
2. Install the tools in `references/INSTALL.md` (Blender 5.2.0 LTS + MPFB2
   are the two that matter most).
3. In your agent, say: *"Use the house 3D video skill and make a short
   about …"*.

The skill then follows `SKILL.md`: it asks your channel brand name, checks
the topic against Zack's own channel, writes and fact-checks the script,
gets the voice, plans the shots, builds the code package, renders gate
stills for your approval, and only then renders and assembles the video.

## Notes

- **Voiceover is supplied by you.** Record it yourself or provide your
  own per-line WAVs + `voice/timing.json`. No voice, recording or clone
  is included in this repo.
- **Textures must be packed.** Stage 06 refuses to finalize until the
  saved .blend proves 0 unpacked images — an unpacked render comes back
  with magenta walls. Run `templates/scripts/magenta_scan.py` on any
  collected frames before assembly.
- **The gate is the point.** Three of the example's defects (vanishing
  legs, a hand missing its rail, a floating heart) were caught by gate
  stills, not by code checks. Look at the stills; numbers can lie.
- Story, characters and voice should always be your own. Use the
  references for the process and the look, not the content.

## License

MIT License — see [LICENSE](LICENSE). The example's stills are included for style study.
