#!/usr/bin/env python3
"""Magenta scan — catch unpacked-texture renders before assembly.

A .blend rendered with unpacked (missing) textures comes back with pure
magenta surfaces. Scan every PNG in a folder and report the worst frame.

Usage: python3 magenta_scan.py <frames_folder> [threshold_fraction]
Exit code 1 if any frame exceeds the threshold (default 0.001 = 0.1%).
"""
import glob
import os
import sys

from PIL import Image


def magenta_fraction(path):
    im = Image.open(path).convert("RGB").resize((72, 128))
    px = list(im.getdata())
    mag = sum(1 for r, g, b in px if r > 150 and b > 150 and g < 110)
    return mag / len(px)


def main():
    folder = sys.argv[1]
    threshold = float(sys.argv[2]) if len(sys.argv) > 2 else 0.001
    files = sorted(glob.glob(os.path.join(folder, "*.png")))
    if not files:
        print("no PNGs found in", folder)
        return 1
    worst, worst_file = 0.0, None
    for f in files:
        frac = magenta_fraction(f)
        if frac > worst:
            worst, worst_file = frac, f
    print(f"scanned {len(files)} frames; worst: {os.path.basename(worst_file)} "
          f"at {worst:.4%} magenta (threshold {threshold:.4%})")
    if worst > threshold:
        print("FAIL: magenta detected — textures were unpacked in the render blend.")
        return 1
    print("OK: no magenta.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
