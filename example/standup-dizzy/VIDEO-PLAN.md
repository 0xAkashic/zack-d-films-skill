# VIDEO PLAN — "Why You See Stars When You Stand Up Too Fast"
Why & How 3D · Zack style · script APPROVED · voice FINAL (Dan clone)

## Locked format
- 720×1280, 30 fps, Cycles 16 samples, OIDN denoise ON, Blender 5.2, MPFB2
- Probe must print: SETUP OK CYCLES 16 DENOISE True 720 1280 FPS 30
- Voice: voice/vo.wav = 41.385 s → animation frames 1–1242, plus 45-frame settle tail → **total 1,287 frames**
- ALL textures packed into the .blend before delivery (zero unpacked images)

## Voice timing (final — animation must match exactly)
| Line | Time (s) | Frames |
|---|---|---|
| L1 stand up / room goes black / stars | 0.000–5.454 | 1–164 |
| L2 gravity yanks blood into legs | 5.704–11.341 | 172–340 |
| L3 none climbs back to the brain | 11.591–15.720 | 348–472 |
| L4 eyes starve / retina misfires = stars | 15.970–23.490 | 480–705 |
| L5 alarm: neck sensors, heart overdrive, vessels squeeze | 23.740–33.426 | 713–1003 |
| L6 stars fade / vision returns / faint warning | 33.676–41.385 | 1011–1242 |
| settle tail (no narration) | 41.385–42.900 | 1243–1287 |

## Cast — ONE new character (do NOT reuse Mom/Kid or Pins)
- New MPFB man, early 30s, average build, short dark hair, light stubble
- Maroon tee with "Why & How 3D" FRONT print only, dark shorts, barefoot (at home)

## Set — one living room (complete, lived-in)
Sofa (he starts seated/lying on it), armchair with a solid back he can grab, coffee table, rug, floor lamp, wall pictures, window light. Nothing floating, nothing cropped at frame edges in gate stills.

## Shots (every beat REALISTIC — real anatomy interiors, no icons/diagrams/glowing text)
1. L1 wide: on sofa → stands up FAST, camera pushes in slightly.
2. L1 close: his face — eyes flutter, sway; camera rolls a few degrees; his hand grabs the armchair back. Contact: hand ON the chair, feet planted.
3. L2 INTERIOR (real anatomy, Charley-Horse-beat-3 style): inside the leg — veins filling, blood pooling downward, calf vein swelling slightly.
4. L3 INTERIOR: the vessel path up to the brain, flow thinning to a trickle; brain tissue dimming as flow drops.
5. L4 exterior: extreme close on his eyes — gaze unfocused, lids heavy.
6. L4 INTERIOR: the retina at the back of the eye — its blood supply flickering; scrambled light pulses stuttering along the optic nerve (pulses INSIDE real tissue, pale cream, never abstract stripes filling the frame).
7. L5 INTERIOR: neck — the carotid wall sensor region firing a signal upward (pulse inside the nerve, same visual language as shot 6).
8. L5 INTERIOR: the heart — real anatomical heart, beating, then SLAMMING faster and harder.
9. L5 INTERIOR/leg: vessel walls squeezing (vasoconstriction), blood pushed back upward.
10. L6 exterior wide: colour and balance return — he lets go of the chair, breathes out, sits back down slowly and carefully. Settle tail: small relieved head-shake. (The faint stays verbal — do NOT stage a faint.)

## Camera
Varied moves — push-in, low angle, close-ups, interior tracking along the vessel. NOT every shot a slow push-in.

## Deliverable from Claude (per locked rules)
- One package: common.py (shared helpers) + stage scripts (character, set, animation, gate-stills/render), each runnable headless: blender -b --python script.py, cross-platform paths, clear progress prints, hard stop with error message on failure.
- Gate-stills mode FIRST: one still per shot at the shot's key frame, 720×1280, Cycles 16, OIDN, named by frame number.
- A README: what each file does, assets needed, exact run order.
- NO full render yet — stills gate first.
