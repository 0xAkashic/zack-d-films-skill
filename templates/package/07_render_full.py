# =====================================================================================
#  STAGE 07  -  FULL RENDER (PNG sequence). Locked: Cycles, 16 samples, OIDN denoise, 720x1280, 30 fps, frames 1..1287.
#  Refuses to run until the gate stills are approved AND the finalized .blend exists. Resumable (skips frames already on disk).
#  Run:  blender -b build/WhyAndHow3D_stars_FINAL.blend --python 07_render_full.py
#        blender -b build/WhyAndHow3D_stars_FINAL.blend --python 07_render_full.py -- 1-300      (a range, for splitting across machines)
#  Then mux with the FINAL voice, e.g.:
#        ffmpeg -framerate 30 -i frames/k_%04d.png -i voice/vo.wav -c:v libx264 -pix_fmt yuv420p -crf 16 -c:a aac -shortest why_you_see_stars.mp4
# =====================================================================================
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import bpy

def main():
    if not os.path.exists(os.path.join(C.GATE_DIR, "APPROVED.txt")): C.die("gate stills are not approved (gate_stills/APPROVED.txt missing). No full render before the stills are approved.")
    if not os.path.exists(C.build_path("final_manifest.json")): C.die("run 06_finalize.py first (pack + probe).")
    sc = bpy.context.scene; C.probe(sc); left = C.unpacked_images()
    if left: C.die("unpacked textures in this .blend - open build/WhyAndHow3D_stars_FINAL.blend: " + ", ".join(left))
    a = C.script_args(); f0, f1 = 1, C.TOTAL_FRAMES
    if a and "-" in a[0]: f0, f1 = (int(v) for v in a[0].split("-"))
    if not (1 <= f0 <= f1 <= C.TOTAL_FRAMES): C.die(f"bad frame range {f0}-{f1}")
    os.makedirs(C.FRAME_DIR, exist_ok=True); done = 0
    for f in range(f0, f1 + 1):
        p = os.path.join(C.FRAME_DIR, f"k_{f:04d}.png")
        if os.path.exists(p): continue
        t = time.time(); sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); done += 1
        print(f"FRAME {f}/{f1}  {time.time() - t:.1f}s", flush=True)
    print(f"RENDER DONE {f0}-{f1}: {done} new frames in {C.FRAME_DIR}", flush=True)

C.stage("07 full render", main)
