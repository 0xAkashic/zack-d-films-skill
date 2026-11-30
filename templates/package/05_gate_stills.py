# =====================================================================================
#  STAGE 05  -  GATE STILLS (this runs BEFORE any full render; house rule 10)
#  One still per shot at the shot's key frame, 720x1280, Cycles 16 samples, OIDN denoise, named by frame number:
#      gate_stills/gate_0070.png   gate_0132.png   gate_0290.png ...  (+ gate_1270_extra.png for the settle tail)
#  Also writes gate_report.md / gate_report.json (AUTO-CHECKS from the stills-QA checklist) and a contact sheet.
#
#  Run:   blender -b --python 05_gate_stills.py                      (all shots)
#         blender -b --python 05_gate_stills.py -- 1,2,5             (only shots 1, 2 and 5: re-check changed beats)
#         blender -b --python 05_gate_stills.py -- build/04_animated.blend 3     (explicit .blend first, then shots)
#
#  RENDER STABILITY (added after a SIGSEGV in Cycles/libtbb on a 1.5-vCPU / 7.7 GB container):
#    * every still is rendered in its OWN Blender process, so a native crash loses one still, never the whole stage, and
#      the parent keeps no big scene in memory while a render runs
#    * threads are pinned to the CPU QUOTA the container really has (cgroup / affinity), not the host's core count
#      (Blender sizes Cycles + TBB + OIDN thread pools from the host CPU count; on a fractional-vCPU box that is dozens of threads)
#    * a pre-render scan checks the evaluated geometry at the key frame for NaN/inf vertices (a classic BVH-build crash)
#    * crash ladder per still:  L0 pinned threads + 256 px tiles  ->  L1 + motion blur OFF + spatial splits OFF  ->
#                               L2 1 thread + 128 px tiles + motion blur OFF.   The level used is written into the report.
#    * house rules are never relaxed: Cycles, 16 samples, OIDN denoise ON, 720x1280.  (Only motion blur may be dropped at L1/L2,
#      and the report says so.)
#  Env:   WH3D_THREADS=n   force the thread count        WH3D_STILL_TIMEOUT=sec   per-attempt limit (default 3000)
#         WH3D_CONTINUE=1  keep going after a still fails every level (default: stop and explain)
#         WH3D_DIAG=nodenoise   DIAGNOSTIC ONLY: render shot(s) with denoise OFF to test whether OIDN is the crasher.
#                               Output is named gate_XXXX_DEBUG_nodenoise.png and is NOT a gate result.
#
#  AUTO-CHECKS measure what a script can measure (hand-on-rail distance, foot contact, bowed face, cropped limbs,
#  visible pulses, cream bead colour). "pass" here does NOT mean "looks real": LOOK at every still and judge it with the
#  one question -  does this look real?  -  then give each beat pass / fix / fail with the rule it broke.
# =====================================================================================
import os, sys, math, json, time, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

EXPECT_GRIP = {1, 2}                    # shots where the left hand must be ON the chair rail at the key frame
FACE_SHOTS = {1, 2, 5, 10}              # shots where the face must be readable (not bowed / hidden)
WIDE_SHOTS = {1, 10}                    # whole body in frame: no cropped limbs
LADDER = [(0, "threads pinned, 256 px tiles, motion blur as saved"),
          (1, "motion blur OFF, spatial splits OFF (threads pinned, 256 px tiles)"),
          (2, "1 thread, 128 px tiles, motion blur OFF, spatial splits OFF")]
CRASH_CODES = {-11, -6, -9, -4, -7, 139, 134, 137, 132, 135, -999}      # SIGSEGV, SIGABRT, SIGKILL, SIGILL, SIGBUS, their shell forms, timeout

def parse_args():
    a = C.script_args(); blend = C.build_path("04_animated.blend"); only = None
    for x in a:
        if x.endswith(".blend"): blend = os.path.abspath(x)
        elif x.strip():
            only = [int(v) for v in x.split(",") if v.strip()]
    return blend, only

def main():
    a = C.script_args()
    if a and a[0] == "--render": return worker_render(a[1:])
    if a and a[0] == "--scan": return worker_scan(a[1:])
    return parent()

# ------------------------------------------------------------------ machine facts
def detect_threads():
    """threads this container can really use: WH3D_THREADS, else min(affinity, cgroup CPU quota, 8)"""
    env = os.environ.get("WH3D_THREADS")
    if env: return max(1, int(env))
    n = len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else (os.cpu_count() or 1)
    quota = None
    try:                                                                   # cgroup v2
        q, per = open("/sys/fs/cgroup/cpu.max").read().split()[:2]
        if q != "max": quota = float(q) / float(per)
    except Exception: pass
    if quota is None:
        try:                                                               # cgroup v1
            q = float(open("/sys/fs/cgroup/cpu/cpu.cfs_quota_us").read()); per = float(open("/sys/fs/cgroup/cpu/cpu.cfs_period_us").read())
            if q > 0: quota = q / per
        except Exception: pass
    lim = max(1, math.ceil(quota)) if quota else n
    C.log(f"CPU: {n} visible cores, cgroup quota {quota if quota else 'none'} -> using {max(1, min(n, lim, 8))} render thread(s)")
    return max(1, min(n, lim, 8))
def mem_report():
    try:
        mi = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
        C.log(f"memory: {mi['MemTotal'] / 1048576:.1f} GB total, {mi['MemAvailable'] / 1048576:.1f} GB available")
    except Exception: pass
    for p in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            v = open(p).read().strip()
            if v.isdigit() and int(v) < 1 << 50: C.log(f"cgroup memory limit: {int(v) / 1073741824:.1f} GB")
            break
        except Exception: pass

# ------------------------------------------------------------------ isolated workers (each runs in its own Blender process)
def run_blender(args, logpath, threads, timeout):
    exe = bpy.app.binary_path
    cmd = [exe, "-b", "--factory-startup", "-t", str(threads), "--python", os.path.abspath(__file__), "--"] + [str(x) for x in args]
    env = dict(os.environ, MALLOC_ARENA_MAX="2", OIDN_NUM_THREADS=str(threads), OMP_NUM_THREADS=str(threads))
    os.makedirs(os.path.dirname(logpath), exist_ok=True)
    with open(logpath, "w") as fh:
        try: return subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, timeout=timeout).returncode
        except subprocess.TimeoutExpired: return -999
def tail(path, n=28):
    try:
        for l in open(path, errors="replace").read().splitlines()[-n:]: print("    | " + l, flush=True)
    except Exception: pass

def parent():
    blend, only = parse_args()
    if not os.path.exists(blend): C.die(f"input .blend not found: {blend}  (run stage 04 first)")
    os.makedirs(C.GATE_DIR, exist_ok=True); logdir = os.path.join(C.GATE_DIR, "logs")
    todo = [(s["n"], s["name"], s["key"], f"gate_{s['key']:04d}.png") for s in C.SHOTS if (only is None or s["n"] in only)]
    todo += [(n, nm, f, f"gate_{f:04d}_extra.png") for (n, f, nm) in C.EXTRA_STILLS if (only is None or n in only)]
    if not todo: C.die(f"no shots selected (valid: 1..{len(C.SHOTS)})")
    threads = detect_threads(); mem_report(); timeout = int(os.environ.get("WH3D_STILL_TIMEOUT", "3000"))
    diag = os.environ.get("WH3D_DIAG", "").lower()
    if diag and diag != "nodenoise": C.die("WH3D_DIAG only supports: nodenoise")
    rendered = {}                                                     # fname -> (level, threads)
    failed = []
    for n, name, frame, fname in todo:
        out = os.path.join(C.GATE_DIR, fname if not diag else fname.replace(".png", "_DEBUG_nodenoise.png"))
        # 1) scan the evaluated geometry at the key frame for NaN/inf (BVH builds segfault on these)
        rc = run_blender(["--scan", blend, n, frame], os.path.join(logdir, f"scan_S{n:02d}.txt"), 1, 900)
        if rc == 3:
            tail(os.path.join(logdir, f"scan_S{n:02d}.txt"))
            C.die(f"shot {n}: NON-FINITE (NaN/inf) vertices in the evaluated scene at frame {frame} - listed above. Cycles can segfault on these. "
                  "Fix the stage that built/animated that object (usually 04: a zero-length bone/aim, or 03: a degenerate tube) and rebuild.")
        elif rc != 0: C.warn(f"scan worker for shot {n} exited with code {rc} (see {logdir}/scan_S{n:02d}.txt) - continuing to the render")
        else: tail(os.path.join(logdir, f"scan_S{n:02d}.txt"), 3)
        # 2) render in an isolated process, walking the crash ladder
        done = None
        for lvl, desc in (LADDER[:1] if diag else LADDER):
            th = 1 if lvl == 2 else threads
            if os.path.exists(out): os.remove(out)
            t0 = time.time(); lp = os.path.join(logdir, f"render_S{n:02d}_L{lvl}.txt")
            C.log(f"shot {n:02d} {name} frame {frame}: render attempt L{lvl} - {desc} ({th} thread(s))")
            rc = run_blender(["--render", blend, n, frame, out, lvl, th, diag or "-"], lp, th, timeout)
            if rc == 0 and os.path.exists(out) and os.path.getsize(out) > 0:
                done = (lvl, th); C.log(f"STILL shot {n:02d} {name} frame {frame} -> {out}  ({time.time() - t0:.0f}s, level L{lvl})"); break
            C.warn(f"attempt L{lvl} failed with exit code {rc}" + (" (TIMEOUT)" if rc == -999 else " (native crash)" if rc in CRASH_CODES else ""))
            tail(lp)
            if rc not in CRASH_CODES:
                C.die(f"render worker failed with a normal error (exit {rc}), not a crash - read the log lines above / {lp}")
        if done is None:
            failed.append((n, name, frame))
            if os.environ.get("WH3D_CONTINUE") != "1":
                C.die(f"shot {n} crashed at every level. Logs: {logdir}. Next steps: (1) run  WH3D_DIAG=nodenoise blender -b --python 05_gate_stills.py -- {n}  "
                      "to test whether OIDN is the crasher; (2) send me the render_S*_L*.txt logs (the Python faulthandler stack is in them); "
                      "(3) free memory (close other jobs) or move to a machine with >=2 vCPU / 8 GB.")
            continue
        rendered[fname] = done
    if diag:
        print(f"DIAG nodenoise done: {len(rendered)} rendered / {len(failed)} failed. These files are DEBUG only, not gate stills.", flush=True); return

    # ---- phase B: only now load the scene in this process (no render is ever started here), run the auto-checks
    C.open_blend(blend); sc = C.setup_scene(); C.probe(sc)
    M = C.load_measures(); L = C.layout(M)
    if "wh3d_grip" in sc and "wh3d_wrist" in sc:      # judge against the same true-rail targets stage 04 aimed at
        L["grip"] = Vector(sc["wh3d_grip"]); L["wrist"] = Vector(sc["wh3d_wrist"])
    arm = bpy.data.objects.get("Man_rig"); rail = bpy.data.objects.get("Chair_Rail")
    if arm is None or rail is None: C.die("Man_rig / Chair_Rail missing - run stages 01-04 first")
    report = []; shots_done = []
    for n, name, frame, fname in todo:
        if fname not in rendered: report.append(dict(shot=n, name=name, frame=frame, file=fname, auto_verdict="fail", issues=["fail: RENDER CRASHED at every level"], notes=[], render=None)); continue
        cam = bpy.data.objects.get(f"CAM_S{n:02d}")
        if cam is None: C.die(f"camera CAM_S{n:02d} missing - re-run 04_animation.py")
        sc.camera = cam; sc.frame_set(frame); C.update()
        issues, notes = check_shot(sc, cam, n, frame, arm, rail, L, M)
        lvl, th = rendered[fname]
        if lvl > 0: issues.append(("fix", f"rendered at fallback level L{lvl} ({LADDER[lvl][1]}): motion blur is OFF in this still, so judge motion-related blur only in the full render"))
        verdict = "pass" if not issues else ("fix" if all(sev == "fix" for sev, _ in issues) else "fail")
        report.append(dict(shot=n, name=name, frame=frame, file=fname, auto_verdict=verdict, issues=[f"{sev}: {msg}" for sev, msg in issues], notes=notes,
                           render=dict(level=lvl, threads=th, settings=LADDER[lvl][1])))
        shots_done.append(os.path.join(C.GATE_DIR, fname))
    write_report(report, only is None)
    try: contact_sheet(shots_done)
    except Exception as e: C.warn("contact sheet skipped:", e)
    c = {v: sum(1 for r in report if r["auto_verdict"] == v) for v in ("pass", "fix", "fail")}
    print(f"GATE STILLS DONE: {len(report)} rendered | AUTO-CHECK pass {c['pass']} fix {c['fix']} fail {c['fail']}", flush=True)
    print("NEXT: look at every still, give the final per-beat verdict, restage failures, re-run only the changed shots (-- 3,5).\n"
          "      NO full render until you approve: create gate_stills/APPROVED.txt, then run 06_finalize.py and 07_render_full.py.", flush=True)

def worker_scan(a):
    """child process: open the scene at the key frame and look for non-finite geometry"""
    import faulthandler; faulthandler.enable()
    import numpy as np
    blend, n, frame = a[0], int(a[1]), int(a[2])
    C.open_blend(blend); sc = bpy.context.scene; sc.frame_set(frame); C.update()
    dg = bpy.context.evaluated_depsgraph_get(); bad = []; nobj = nvert = 0
    for ob in sc.objects:
        if ob.type != "MESH": continue
        if not all(math.isfinite(v) for row in ob.matrix_world for v in row): bad.append(f"{ob.name}: non-finite object matrix"); continue
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); k = len(me.vertices); nobj += 1; nvert += k
        if k:
            arr = np.empty(k * 3, np.float32); me.vertices.foreach_get("co", arr)
            if not np.isfinite(arr).all(): bad.append(f"{ob.name}: {int((~np.isfinite(arr)).sum())} non-finite vertex coordinates")
            elif float(np.abs(arr).max()) > 1e5: bad.append(f"{ob.name}: absurd vertex coordinate {float(np.abs(arr).max()):.3g}")
        ev.to_mesh_clear()
    print(f"SCAN shot {n} frame {frame}: {nobj} mesh objects, {nvert:,} evaluated vertices, {len(sc.objects)} objects, {len(bpy.data.lights)} lights", flush=True)
    if bad:
        for b in bad: print("NONFINITE", b, flush=True)
        sys.exit(3)
    print("SCAN OK: all evaluated vertices finite", flush=True)

def worker_render(a):
    """child process: render exactly one still with the settings of the given ladder level"""
    import faulthandler; faulthandler.enable()                                  # a native crash prints the Python stack into the log
    blend, n, frame, out, level, threads, diag = a[0], int(a[1]), int(a[2]), a[3], int(a[4]), int(a[5]), a[6]
    C.open_blend(blend); sc = C.setup_scene(); C.probe(sc)                       # house rules + probe line, exactly as before
    bad = [p for p in (bpy.path.abspath(i.filepath) for i in bpy.data.images if i.source == "FILE" and not i.packed_file) if not os.path.exists(p)]
    if bad: C.die("missing texture files (they would render MAGENTA): " + ", ".join(bad))
    r = sc.render; c = sc.cycles
    r.threads_mode = "FIXED"; r.threads = threads; r.use_persistent_data = False
    try: c.use_auto_tile = True; c.tile_size = 128 if level >= 2 else 256
    except Exception as e: C.warn("tile settings not applied:", e)
    if level >= 1:
        r.use_motion_blur = False
        try: c.debug_use_spatial_splits = False
        except Exception: pass
    if diag == "nodenoise": c.use_denoising = False                              # diagnostic only (parent names the file DEBUG)
    cam = bpy.data.objects.get(f"CAM_S{n:02d}")
    if cam is None: C.die(f"camera CAM_S{n:02d} missing - re-run 04_animation.py")
    sc.camera = cam; sc.frame_set(frame); C.update(); r.filepath = out
    print(f"RENDER shot {n} frame {frame} level L{level} threads {threads} motion_blur {r.use_motion_blur} denoise {c.use_denoising} samples {c.samples}", flush=True)
    bpy.ops.render.render(write_still=True)
    if not os.path.exists(out) or os.path.getsize(out) == 0: C.die(f"render finished but {out} was not written")
    print("WORKER RENDER OK", out, flush=True)

# ------------------------------------------------------------------ auto-checks
def check_shot(sc, cam, n, frame, arm, rail, L, M):
    issues, notes = [], []
    dg = bpy.context.evaluated_depsgraph_get(); ae = arm.evaluated_get(dg); P = ae.pose.bones; W = ae.matrix_world
    wp = lambda v: W @ v
    inframe = lambda co: (lambda v: -0.0 <= v.x <= 1.0 and 0.0 <= v.y <= 1.0 and v.z > 0)(world_to_camera_view(sc, cam, co))
    if n in EXPECT_GRIP:
        hand = wp(P["finger3-1.L"].head) if "finger3-1.L" in P else wp(P["wrist.L"].tail)
        wr = wp(P["wrist.L"].tail); d = (hand - rail.matrix_world.translation).length; dw = (wr - L["wrist"]).length
        notes.append(f"hand-to-rail {d * 1000:.0f} mm, wrist-to-target {dw * 1000:.0f} mm")
        if dw > 0.03: issues.append(("fail", f"HAND MISSES ITS TARGET: wrist {dw * 1000:.0f} mm from the rail target (need visible hand contact on the rail)"))
        elif d > 0.09: issues.append(("fix", f"fingers {d * 1000:.0f} mm from the rail centre - check the hand wraps the rail"))
    if n in {1, 2, 10}:
        for s in ("L", "R"):
            ank = wp(P["foot." + s].head); tgt = bpy.data.objects.get("IK_" + s)
            if tgt and (ank - tgt.location).length > 0.02: issues.append(("fail", f"FOOT {s} FLOATS: ankle {(ank - tgt.location).length * 1000:.0f} mm from its planted target"))
            toe = wp(P["foot." + s].tail).z
            if toe < -0.01: issues.append(("fail", f"foot {s} sinks {abs(toe) * 1000:.0f} mm below the floor"))
            if toe > 0.10 and frame < 1085: issues.append(("fix", f"foot {s} tail {toe * 1000:.0f} mm above the floor - check the contact shadow"))
    if n in FACE_SHOTS:
        up = (wp(P["head"].tail) - wp(P["head"].head)).normalized(); ang = math.degrees(math.acos(max(-1, min(1, up.dot(Vector((0, 0, 1)))))))
        notes.append(f"head tilt from vertical {ang:.0f} deg")
        if ang > 32: issues.append(("fail", f"FACE BOWED/HIDDEN: head tilted {ang:.0f} deg from vertical (face must turn to the camera)"))
        eyes = (wp(P["eye.L"].head) + wp(P["eye.R"].head)) / 2
        if not inframe(eyes): issues.append(("fail", "eyes are outside the frame"))
    if n in WIDE_SHOTS:
        for nm in ("head", "wrist.L", "wrist.R", "foot.L", "foot.R"):
            pt = wp(P[nm].tail if nm.startswith(("wrist", "foot")) else P[nm].tail)
            if not inframe(pt): issues.append(("fail", f"LIMB CROPPED: {nm} is outside the frame"))
    if n == 2:
        for nm in ("wrist.L",):
            if not inframe(wp(P[nm].tail)): issues.append(("fix", "gripping hand is cropped out of the close shot - widen S02 framing"))
    if n in (6, 7):
        pre = "BEAD_EYE_" if n == 6 else "BEAD_NECK_"
        beads = [o for o in bpy.data.objects if o.name.startswith(pre)]
        vis = [b for b in beads if b.scale.x > 0.5 and inframe(b.matrix_world.translation)]
        notes.append(f"{len(vis)}/{len(beads)} pulse beads visible")
        if len(vis) < 2: issues.append(("fail", "pulses not visible: fewer than 2 beads in frame at the key frame"))
        bm = bpy.data.materials.get("NERVE_Bead")
        if bm:
            c = C.bsdf_of(bm).inputs["Base Color"].default_value
            if not (c[0] > 0.9 and c[1] > 0.85): issues.append(("fail", "bead colour is not pale cream"))
    if n in (3, 4, 6, 7, 8, 9):
        notes.append("interior: judge by eye - real tissue (not a diagram), no labels/icons, exposure not blown or black")
    return issues, notes

def write_report(report, full):
    lines = ["# Gate-stills report", "", "Auto-checks only. Final verdict per beat (pass / fix / fail) comes from LOOKING at the still: does this look real?", ""]
    for r in report:
        lines += [f"## Shot {r['shot']:02d} {r['name']}  (frame {r['frame']}, {r['file']})", f"- auto verdict: **{r['auto_verdict']}**"]
        if r.get("render"): lines.append(f"- render: level L{r['render']['level']} - {r['render']['settings']} ({r['render']['threads']} thread(s)); Cycles 16 samples, OIDN ON, 720x1280")
        lines += [f"- {i}" for i in r["issues"]] + [f"- note: {x}" for x in r["notes"]] + ["- visual verdict: ______  (pass / fix / fail + rule broken)", ""]
    with open(os.path.join(C.GATE_DIR, "gate_report.md"), "w") as fh: fh.write("\n".join(lines))
    with open(os.path.join(C.GATE_DIR, "gate_report.json"), "w") as fh: json.dump(report, fh, indent=1)
    C.log("report written:", os.path.join(C.GATE_DIR, "gate_report.md"))

def contact_sheet(paths):
    import numpy as np
    if len(paths) < 2: return
    k = 4; thumbs = []
    for p in paths:
        im = bpy.data.images.load(p); w, h = im.size; a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::k, ::k]; thumbs.append(a); bpy.data.images.remove(im)
    th, tw = thumbs[0].shape[:2]; cols = 5; rows = (len(thumbs) + cols - 1) // cols
    sheet = np.zeros((rows * th, cols * tw, 4), np.float32); sheet[..., 3] = 1
    for i, a in enumerate(thumbs):
        r, c = divmod(i, cols); y0 = (rows - 1 - r) * th; sheet[y0:y0 + th, c * tw:(c + 1) * tw] = a
    out = bpy.data.images.new("gate_sheet", cols * tw, rows * th); out.pixels.foreach_set(sheet.ravel()); out.filepath_raw = os.path.join(C.GATE_DIR, "gate_contact_sheet.jpg")
    out.file_format = "JPEG"; out.save(); C.log("contact sheet:", out.filepath_raw)

C.stage("05 gate stills", main)
