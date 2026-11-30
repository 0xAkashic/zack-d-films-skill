# =====================================================================================
#  STAGE 06  -  FINALIZE the render package (house rule 11). Runs only AFTER the gate stills are approved.
#     * refuses to run until gate_stills/APPROVED.txt exists (you create it when every beat is pass)
#     * requires the FINAL voice file and re-checks the frame count against it (rule 12)
#     * packs ALL textures into the .blend, re-opens the saved file and proves ZERO unpacked images
#     * prints the probe:  SETUP OK CYCLES 16 DENOISE True 720 1280 FPS 30   and the frame range
#  Run:  blender -b --python 06_finalize.py        Out: build/WhyAndHow3D_stars_FINAL.blend
# =====================================================================================
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import bpy

def main():
    ok = os.path.join(C.GATE_DIR, "APPROVED.txt")
    if not os.path.exists(ok):
        C.die(f"{ok} not found. The gate stills must be approved first: look at every still, restage failures, re-run 05 for the changed shots, "
              "then create that file (any text, e.g. the date and 'all 10 beats pass').")
    C.check_voice(required=True)
    C.open_blend(C.build_path("04_animated.blend")); sc = C.setup_scene(); C.probe(sc)
    cams = [m for m in sc.timeline_markers if m.camera]
    if len(cams) != len(C.SHOTS): C.die(f"{len(cams)} camera markers but {len(C.SHOTS)} shots - re-run 04_animation.py")
    final = C.build_path("WhyAndHow3D_stars_FINAL.blend"); C.save(final, pack=True)
    C.open_blend(final); sc = bpy.context.scene            # prove it from the SAVED file
    left = C.unpacked_images()
    if left: C.die("unpacked textures remain in the saved file: " + ", ".join(left))
    print(f"PACK OK: {sum(1 for i in bpy.data.images if i.packed_file)} images packed, 0 unpacked", flush=True)
    C.probe(sc)
    with open(C.build_path("final_manifest.json"), "w") as fh:
        json.dump(dict(blend=final, frames=[sc.frame_start, sc.frame_end], fps=sc.render.fps, voice_seconds=C.VOICE_SECONDS, shots=C.SHOTS), fh, indent=1)
    print("FINAL OK", final, flush=True)

C.stage("06 finalize render package", main)
