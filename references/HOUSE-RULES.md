# House Rules for ALL Blender code you write for us

Channel: [YOUR BRAND — the AI asks the user for it first, see SKILL.md STEP 0, and uses it for THIS video only] — Zack D Films-style realistic 3D Shorts (vertical 720×1280, 30 fps, Cycles 16 samples, OIDN denoise ON, Blender 5.2, MPFB2 characters).

## THE REALISM BAR (binding — overrides any shortcut)
1. FULLY realistic. Every beat is a realistic scene of the thing actually happening. Internal processes are shown as the REAL organ/anatomy (e.g. an actual beating heart, a real nerve fibre inside real tissue) — never icons, rings, diagram panels, X-ray cutaway gimmicks, plug/socket metaphors, glowing text, labels, stamps, speech bubbles or title cards.
2. Text NEVER carries the explanation. Explanation happens through visual action/demonstration, like Zack D Films. On-screen text = captions only.
3. Judge every shot by one question: "Does this look real?" If a beat cannot be shown realistically, RE-STAGE it — never cover it with graphics.

## CHARACTERS
4. Characters are NOT locked to any fixed cast. Design NEW MPFB characters per video, as the story needs — cast size can be 2, 4, 5, 6, even 10.
5. Clothing carries the channel brand name the user gave for THIS video — painted texture, FRONT print ONLY. Never use "Why & How 3D" or any earlier brand as a default — that was only the example video's brand. A back print renders mirrored (known defect) — never put print on the back.
6. Poses must respect the rig's real limits: MPFB arms are short (~0.50 m reach). Never key a pose the rig cannot physically reach (e.g. seated toe-pull with both hands). Feet must touch the ground/surface with matching contact shadow — no floating limbs. Faces must not be bowed/hidden when the beat is about the expression.

## SETS & STAGING
7. Sets must be complete and lived-in: bed = thick mattress with sheet + pillow UNDER the head + blanket lying ON the body. No stray cloth fragments, no floating props, no cropped limbs at frame edges.
8. Nerve/signal visuals: pulses travel INSIDE a real-looking nerve fibre as visible beads proud of the surface, pale cream colour — not deep orange, not abstract stripes.

## WORKFLOW (never skip)
9. Script first, in Zack style: single narrator, hype voiceover, one idea per sentence, fact-checked, no invented numbers. Script is approved BEFORE any scene code is finalised.
10. Code must produce GATE STILLS first (one still per beat, named by frame). NO full render before the stills are approved.
11. Before any render package is finalised: pack ALL textures into the .blend (zero unpacked images — unpacked textures render MAGENTA on other machines) and verify with a probe: `SETUP OK CYCLES 16 DENOISE True 720 1280 FPS 30`, correct frame range.
12. Voice timing drives the frame count: total frames = voice seconds × 30. Re-time animation to the FINAL voice, never the other way round.

## HOW TO DELIVER CODE
13. One self-contained Python script per stage (character, set, animation, render), runnable headless with Blender 5.2: `blender -b --python script.py`. No Windows-only paths. Print clear progress lines and STOP with a clear error message on failure instead of silently continuing.
14. When you finish a code package, list: what each file does, what assets it needs, and the exact run order.
