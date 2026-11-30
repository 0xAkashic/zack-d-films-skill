#!/usr/bin/env python3
"""Assembly prep: verify+link frames, build captions (ASS), synthesize SFX. (Worked example from a real build — adapt the CONFIG block and the SFX cues to your video.)
Adapted from the High Place / plane-window recipe."""
import glob, json, os, re, sys
import numpy as np
from scipy.signal import butter, sosfilt
from scipy.io import wavfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASM = os.path.join(ROOT, "assembly")
SEQ = os.path.join(ASM, "seq")
COLLECT_FRAMES = os.path.join(ROOT, "collect", "frames")   # CONFIG: folder holding your rendered f_*.png
os.makedirs(SEQ, exist_ok=True)
NFRAMES = 1287   # CONFIG: total frames of YOUR video (frames are named f_0001.png ... f_NNNN.png)

# ---------- 1) link frames (must already be verified complete) ----------
found = {}
for p in glob.glob(os.path.join(COLLECT_FRAMES, "f_*.png")):
    n = int(os.path.basename(p)[2:6])
    assert n not in found, f"duplicate frame {n}"
    found[n] = p
missing = [n for n in range(1, NFRAMES + 1) if n not in found]
assert not missing, f"missing frames: {missing[:20]}"
assert len(found) == NFRAMES, f"expected {NFRAMES}, found {len(found)}"
for n in range(1, NFRAMES + 1):
    dst = os.path.join(SEQ, f"f_{n:04d}.png")
    if os.path.islink(dst) or os.path.exists(dst):
        os.remove(dst)
    os.symlink(found[n], dst)
print(f"sequence: {NFRAMES} frames linked")

# ---------- 2) captions ----------
timing = json.load(open(os.path.join(ROOT, "voice", "timing.json")))
ACCENT = {  # word -> ASS color (BGR hex): red=danger, yellow=sensation, green=good news
    "dead": "0000FF", "explode": "0000FF", "squeezes": "0000FF", "disconnected": "0000FF",
    "needles": "00FFFF", "numb": "00FFFF", "buzzing": "00FFFF",
    "good": "00FF00", "online": "00FF00",
}
def colorize(chunk):
    out = []
    for w in chunk.split():
        key = re.sub(r"[^a-z]", "", w.lower())
        if key in ACCENT:
            out.append(r"{\c&H" + ACCENT[key] + "&}" + w + r"{\c&HFFFFFF&}")
        else:
            out.append(w)
    return " ".join(out)

def ts(sec):
    h = int(sec // 3600); m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"

events = []
for line in timing["lines"]:
    words = line["text"].replace("—", " — ").split()
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 3:
            chunks.append(" ".join(cur)); cur = []
    if cur:
        chunks.append(" ".join(cur))
    total_words = sum(len(c.split()) for c in chunks)
    t = line["start"]
    for c in chunks:
        dur = (line["end"] - line["start"]) * len(c.split()) / total_words
        events.append((t, t + dur, colorize(c)))
        t += dur

ass = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,68,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,2,2,40,40,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
for a, b, txt in events:
    ass += f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{txt}\n"
open(os.path.join(ASM, "captions.ass"), "w").write(ass)
print(f"captions: {len(events)} chunks")

# ---------- 3) SFX (synthesized, 48 kHz to match voice master) ----------
SR = 48000
DUR = NFRAMES / 30.0   # CONFIG: video duration in seconds
N = int(SR * DUR)
track = np.zeros(N)
rng = np.random.default_rng(7)
white = rng.standard_normal(N)

def filt(sig, kind, freq, order=4):
    sos = butter(order, freq, btype=kind, fs=SR, output="sos")
    return sosfilt(sos, sig)

def add(sig, t0, gain=1.0):
    i = int(t0 * SR)
    j = min(N, i + len(sig))
    track[i:j] += gain * sig[: j - i]

def env_noise(dur, kind, freq, attack=0.05, decay_pow=1.0):
    n = int(dur * SR)
    s = filt(white[:n], kind, freq)
    t = np.linspace(0, 1, n)
    e = np.minimum(t / max(attack, 1e-4), 1.0) * (1 - t) ** decay_pow
    return s * e / (np.max(np.abs(s)) + 1e-9)

def tone(freq, dur, decay=6.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * freq * t) * np.exp(-decay * t)

def norm(s):
    return s / (np.max(np.abs(s)) + 1e-9)

# --- living-room ambience: soft room tone + muffled TV murmur under the sofa scenes (0-19.4s) ---
n = int(19.4 * SR)
room = filt(white[:n], "lowpass", 240)
room *= np.minimum(np.arange(n) / (SR * 1.0), 1.0) * np.minimum((n - np.arange(n)) / (SR * 1.5), 1.0)
add(norm(room), 0.0, 0.10)
# TV murmur: bandpassed noise with slow syllabic-ish amplitude wobble, no intelligible content
tv = filt(white[:n], "bandpass", (400, 1200))
wob = 0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * np.arange(n) / SR) * np.sin(2 * np.pi * 0.23 * np.arange(n) / SR)
tv = tv * wob
tv *= np.minimum(np.arange(n) / (SR * 0.8), 1.0) * np.minimum((n - np.arange(n)) / (SR * 2.0), 1.0)
add(norm(tv), 0.0, 0.055)

# --- crackle burst when the needles EXPLODE (line 2, ~8.3s) ---
add(env_noise(0.45, "highpass", 2800, attack=0.002, decay_pow=2.5), 8.3, 0.30)
n = int(0.45 * SR)
zap = np.sin(2 * np.pi * 95 * np.arange(n) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 43 * np.arange(n) / SR))
zap *= np.exp(-6 * np.arange(n) / SR)
add(zap, 8.3, 0.18)

# --- rising electric buzz through the pins-and-needles beats (19.4-29s), resolving by ~31s ---
b0, b1 = 19.4, 31.0
n = int((b1 - b0) * SR)
tt = np.arange(n) / SR
rise = np.clip((tt - 0.0) / 6.0, 0, 1)            # builds over line 5
fall = np.clip((b1 - b0 - tt) / 2.0, 0, 1)        # resolves at the end of line 6's opening
env = rise * fall
freq = 85 + 55 * rise                              # pitch climbs 85 -> 140 Hz
phase = 2 * np.pi * np.cumsum(freq) / SR
buzz = np.sin(phase) * (0.55 + 0.45 * np.sin(2 * np.pi * 31 * tt))   # harsh AM shimmer
buzz += 0.5 * np.sin(2 * phase) * (0.5 + 0.5 * np.sin(2 * np.pi * 47 * tt))
crackle = filt(white[:n], "highpass", 3200) * (rng.random(n) > 0.93) * rise * fall
sig = (buzz / 1.5 + 0.6 * crackle) * env
add(sig, b0, 0.30)

# --- soft footstep thuds in the walk-off tail (31.2-33.4s), easing away ---
for t0, g in [(31.25, 0.34), (31.85, 0.30), (32.45, 0.25), (33.05, 0.19)]:
    add(tone(68, 0.20, decay=15), t0, g)
    add(env_noise(0.10, "bandpass", (700, 2400), attack=0.004, decay_pow=2.0), t0, g * 0.35)

peak = np.max(np.abs(track))
track = track / peak * 0.5
stereo = np.stack([track, track], axis=1).astype(np.float32)
wavfile.write(os.path.join(ASM, "sfx.wav"), SR, stereo)
print("sfx.wav written, peak normalized 0.5")
