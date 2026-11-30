# =====================================================================================
#  STAGE 04  -  animation, timed EXACTLY to the final voice (frames 1..1242 voice + 45 tail = 1287)
#     * the man: sofa -> stands FAST (f6-34) -> sways, left hand grabs the armchair rail (f44-66) ... lets go (f1040-64),
#                breathes out, sits back down slowly (f1085-1157), relieved head-shake in the settle tail
#                planted IK feet (never float, never slide), hands on the rail / thighs, face + eye flutter, blinks
#     * interiors: pooling veins, thinning flow + dimming brain, starving retina + stuttering optic-nerve beads, carotid sensor
#                  + sinus-nerve beads, heart beating then slamming, vasoconstriction
#     * 10 cameras (one per shot), bound to timeline markers at each cut, varied moves (not every shot a push-in)
#  Run:  blender -b --python 04_animation.py        (reads build/03_anatomy.blend)    Out: build/04_animated.blend
#  Env:  WH3D_ALLOW_MISS=1  continue even if the hand misses the rail (the QA gate will still fail that beat)
# =====================================================================================
import os, sys, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import bpy
from mathutils import Vector, Matrix, noise

X, Y, Z = C.X, C.Y, C.Z
TAU = 2 * math.pi
UP0, UP_DUR = 6, 28                  # stand up FAST (28 frames ~ 0.93 s)
SIT0, SIT_DUR = 1064, 56             # sit back down (starts as the grip releases; fully seated by f1120 so the f1130 gate frame shows him ON the cushion, not hovering mid-descent)
GRIP0, GRIP_DUR = 44, 22             # left hand travels to the chair rail
REL0, REL_DUR = 1040, 24             # lets go of the chair
ENV_ON0, ENV_ON_DUR = 20, 30         # dizziness sway builds
ENV_OFF0, ENV_OFF_DUR = 1003, 32     # ...and fades as vision returns (L6 starts at 1011)
S = lambda x: C.smooth(x)

def need(name):
    o = bpy.data.objects.get(name)
    if o is None: C.die(f"object '{name}' not found - stage 03 (or 02/01) did not build it. Re-run the earlier stages in order.")
    return o
def mat_node(mat, node):
    m = bpy.data.materials.get(mat)
    if m is None or m.node_tree is None or node not in m.node_tree.nodes: C.die(f"material node {mat}/{node} missing - re-run 03_anatomy.py")
    return m.node_tree.nodes[node]

# =====================================================================================  timelines (pure functions of the frame)
def stand_prog(f):
    if f < UP0: return 0.0, "seat"
    if f < UP0 + UP_DUR: return S((f - UP0) / UP_DUR), "up"
    if f < SIT0: return 1.0, "hold"
    if f < SIT0 + SIT_DUR: return 1 - S((f - SIT0) / SIT_DUR), "down"
    return 0.0, "seat"
def sway_env(f): return S((f - ENV_ON0) / ENV_ON_DUR) * (1 - S((f - ENV_OFF0) / ENV_OFF_DUR))
def grip_k(f): return S((f - GRIP0) / GRIP_DUR) * (1 - S((f - REL0) / REL_DUR))
def arm_ks(f):                                   # 1 = hands resting on thighs (seated), 0 = arms hanging
    if f < UP0: return 1.0
    if f < 30: return 1 - S((f - UP0) / 24)
    if f < 1095: return 0.0
    return S((f - 1095) / 55)
ANCH = [(1, "neutral"), (14, "neutral"), (36, "woozy"), (600, "woozy"), (700, "strain"), (1003, "strain"), (1030, "woozy"),
        (1045, "neutral"), (1058, "exhale"), (1078, "neutral"), (1190, "neutral"), (1235, "relieved"), (1287, "relieved")]
def expr_at(f):
    for (a, na), (b, nb) in zip(ANCH, ANCH[1:]):
        if a <= f <= b:
            k = S((f - a) / max(1, b - a)); A, B = C.EXPR[na], C.EXPR[nb]
            return {u: C.lerp(A.get(u, 0), B.get(u, 0), k) for u in set(A) | set(B)}
    return C.EXPR["relieved"]
_rnd = random.Random(7); BLINKS = []; _t = 32.0
while _t < C.TOTAL_FRAMES - 10: BLINKS.append(int(_t)); _t += _rnd.uniform(2.0, 3.6) * C.FPS
BLINK_CURVE = [0, .35, .8, 1, 1, .8, .5, .2, 0]
def blink_at(f):
    v = 0.0
    for b in BLINKS:
        if 0 <= f - b < len(BLINK_CURVE): v = max(v, BLINK_CURVE[f - b])
    return v
def eye_extra(f):
    """eyelid flutter (shot 2), heavy unfocused lids (shot 5), blinks, eyes rolling up and drifting"""
    t = f / C.FPS; lid = blink_at(f); up = 0.0; drift = 0.0
    if 36 <= f <= 167:  lid = max(lid, S((f - 36) / 40) * (0.10 + 0.45 * (0.5 + 0.5 * math.sin(TAU * f / 9.0)) * S((f - 90) / 30))); up = 0.55 * S((f - 60) / 30); drift = 0.5
    if 476 <= f <= 590: lid = max(lid, 0.50 + 0.12 * math.sin(TAU * t * 0.35)); up = 0.30 + 0.2 * math.sin(TAU * t * 0.2); drift = 0.7
    if 1007 <= f <= 1040: lid = max(lid, 0.3 * (1 - S((f - 1007) / 33)))
    x = {"eyeBlinkLeft": lid, "eyeBlinkRight": lid, "eyeLookUpLeft": up, "eyeLookUpRight": up}
    s = math.sin(TAU * t * 0.4) * drift
    if s > 0: x.update(eyeLookInLeft=s, eyeLookOutRight=s)
    else: x.update(eyeLookOutLeft=-s, eyeLookInRight=-s)
    return x

# heartbeat (interiors)
HR_TBL = [(1, 72), (850, 72), (905, 152), (935, 152), (1006, 120), (1287, 80)]
AMP_TBL = [(1, 0.045), (850, 0.045), (895, 0.11), (935, 0.11), (1006, 0.07), (1287, 0.05)]
PH = {}; _p = 0.0
for _f in range(1, C.TOTAL_FRAMES + 1): _p += C.interp_table(HR_TBL, _f) / 60.0 / C.FPS; PH[_f] = _p
def systole(f):
    ph = PH[f] % 1.0
    return min(1.0, math.exp(-((ph - 0.06) / 0.06) ** 2) + 0.55 * math.exp(-((ph - 0.36) / 0.07) ** 2))

# =====================================================================================  the man
def animate_man(L, arm, body):
    P = arm.pose.bones; W = arm.matrix_world; sc = bpy.context.scene
    wp = lambda v: arm.matrix_world @ v
    C.clear_anim(arm); C.clear_anim(body.data.shape_keys)
    for o in list(bpy.data.objects):
        if o.name.startswith(("IK_", "FootRot_", "IKPole_")): bpy.data.objects.remove(o, do_unlink=True)
    for pb in P:
        for c in list(pb.constraints): pb.constraints.remove(c)
        pb.matrix_basis.identity()
    arm.location = (0, 0, 0); arm.rotation_mode = "XYZ"; arm.rotation_euler = (0, 0, 0); C.update()
    hip0 = L["hip0"]
    # reach sanity BEFORE animating (house rule 6: never key a pose the rig cannot physically reach)
    sh = L["shoulder_world"]; dist = (L["wrist"] - sh).length; lim = 0.93 * L["arm_len"]
    C.log(f"grip wrist target is {dist:.3f} m from the shoulder; arm length {L['arm_len']:.3f} m (limit 93% = {lim:.3f})")
    if dist > lim and not os.environ.get("WH3D_ALLOW_MISS"):
        C.die(f"the chair rail is {dist:.3f} m from his shoulder but his arm only reaches {lim:.3f} m. Reduce the offsets in common.layout() "
              "(grip = shoulder + (0.13, -0.10, -0.40)) or set WH3D_ALLOW_MISS=1.")
    # ---- planted IK feet
    foot_rest = {s: (W @ P["foot." + s].matrix).to_3x3().normalized() for s in ("L", "R")}
    helpers = C.collection("Rig_Helpers"); TGT, ROT, POLE = {}, {}, {}
    for s, sx in (("L", 1), ("R", -1)):
        for nm, d in (("IK_", TGT), ("FootRot_", ROT), ("IKPole_", POLE)):
            e = bpy.data.objects.new(nm + s, None); C.link(e, helpers); d[s] = e
        c = P["lowerleg02." + s].constraints.new("IK"); c.target = TGT[s]; c.pole_target = POLE[s]; c.chain_count = 4; c.use_stretch = False; c.use_tail = True
        cr = P["foot." + s].constraints.new("COPY_ROTATION"); cr.target = ROT[s]; cr.owner_space = "WORLD"; cr.target_space = "WORLD"
        TGT[s].location = (L["stand"].x + sx * L["foot_x"], L["feet_y"], L["ankle"].z)
        ROT[s].rotation_euler = (C.Rz(sx * 5.0) @ foot_rest[s]).to_euler()                      # toes a little outward
        POLE[s].location = (L["stand"].x + sx * 0.14, L["stand"].y - 1.2, 0.45)
    arm.location = L["hip_seat"] - hip0; C.update()                                           # calibrate the knee pole angle on the seated pose
    for s in ("L", "R"):
        c = P["lowerleg02." + s].constraints[0]; best = None
        for a in range(-180, 180, 10):
            c.pole_angle = math.radians(a); C.update()
            k = wp(P["lowerleg01." + s].head); h = wp(P["upperleg01." + s].head); score = k.y + 2 * abs(k.x - h.x) - 0.5 * k.z
            if best is None or score < best[0]: best = (score, a)
        c.pole_angle = math.radians(best[1]); C.log("knee pole angle", s, best[1])

    names = C.ARM_KEY_BONES + [f"{b}.{s}" for b in ("lowerarm02", "wrist") for s in ("L", "R")] + \
            ["spine05", "spine04", "spine03", "spine02", "spine01", "neck01", "neck02", "neck03", "head", "jaw"] + \
            [f"finger{f}-{j}.{s}" for f in "12345" for j in (1, 2, 3) for s in ("L", "R")]
    POSE_BONES = [n for n in names if n in P]
    POLE_L = Vector((0.4, 0.8, -0.3))
    def hands_on_thighs(yaw, k):
        C.update(); back = C.Rz(yaw) @ Vector((0, 1, 0))
        for sd, sx in (("L", 1), ("R", -1)):
            H = wp(P["upperleg01." + sd].head); K = wp(P["lowerleg01." + sd].head); side = C.Rz(yaw) @ Vector((sx, 0, 0))
            ax = (K - H).normalized(); nrm = ax.cross(side).normalized()
            if nrm.z + nrm.dot(-back) < 0: nrm = -nrm
            T = H + (K - H) * 0.6 + nrm * 0.14 + side * 0.035; Wt = T + (H - K).normalized() * 0.07 + nrm * 0.02
            C.reach_wrist(arm, sd, Wt, back * 0.8 + side * 0.6, k)
            wb = P["wrist." + sd]; cur = wp(wb.tail) - wp(wb.head)
            C.aim(arm, wb, C._blend(cur, (K - H).normalized() + Vector((0, 0, -0.35)) - side * 0.15, k))

    EYES, HEADP, GRIPERR = {}, {}, {}
    frames = sorted(set(range(1, 168)) | set(range(1007, C.TOTAL_FRAMES + 1)) | set(range(168, 1007, 6)) | set(range(476, 591, 2)) | {167, 168, 1006})
    C.log(f"solving the man on {len(frames)} frames (every frame on screen, sparse while off-screen)")
    with C.interp("LINEAR"):
        for n_, f in enumerate(frames):
            sc.frame_set(f); p, mode = stand_prog(f); env = sway_env(f); t = f / C.FPS; kk = p
            if mode == "down": ky = S(min(1, p * 1.1)); kz = S(p / 0.95)
            else: ky = S(min(1, p * 1.3)); kz = S((p - 0.12) / 0.88)
            hs, ht = L["hip_seat"], L["hip_stand"]; hip = Vector((C.lerp(hs.x, ht.x, ky), C.lerp(hs.y, ht.y, ky), C.lerp(hs.z, ht.z, kz)))
            g_env = env * (1 - 0.35 * grip_k(f))                                              # holding the chair steadies him a little
            dx = 0.016 * g_env * kk * math.sin(TAU * t * 0.55); dy = 0.010 * g_env * kk * math.sin(TAU * t * 0.40 + 1)
            dz = -0.022 * g_env * kk * max(0.0, math.sin(TAU * t * 0.8 + 0.5)); yaw = 3.0 * g_env * kk * math.sin(TAU * t * 0.35 + 2)
            arm.location = hip - hip0 + Vector((dx, dy, dz)); arm.rotation_euler = (0, 0, math.radians(yaw))
            for n in POSE_BONES: P[n].matrix_basis.identity()
            C.update()
            s_ = 1 - p; lean = (30 * math.sin(math.pi * min(1, s_ / 0.85)) ** 1.2 * (1 - S((s_ - 0.6) / 0.4)) + 4 * S(s_)) if s_ > 0 else 0.0
            fwd = C.Rz(yaw) @ X
            if lean: C.rot_world(arm, P["spine05"], fwd, lean * 0.55); C.rot_world(arm, P["spine03"], fwd, lean * 0.45); C.rot_world(arm, P["neck02"], fwd, -lean * 0.6)
            roll = 5.0 * g_env * kk * math.sin(TAU * t * 0.45 + 0.7); pitch = 3.0 * g_env * kk * math.sin(TAU * t * 0.6 + 2.1)
            C.rot_world(arm, P["spine05"], Y, roll * 0.4); C.rot_world(arm, P["spine03"], Y, roll * 0.6); C.rot_world(arm, P["spine03"], X, pitch)
            C.rot_world(arm, P["neck02"], Z, 6 * g_env * kk * math.sin(TAU * t * 0.5 + 0.3)); C.rot_world(arm, P["neck02"], Y, 5 * g_env * kk * math.sin(TAU * t * 0.38 + 1.4))
            C.rot_world(arm, P["head"], X, 3 * g_env * kk * math.sin(TAU * t * 0.7 + 0.9))
            if 1040 <= f <= 1080: C.rot_world(arm, P["neck02"], X, 7 * math.sin(math.pi * (f - 1040) / 40))             # head tips back on the exhale (leaning is X-axis, + = forward)
            if f >= 1243:  C.rot_world(arm, P["neck02"], Z, 9 * math.sin(TAU * (f - 1243) / 22.0) * S((1287 - f) / 14))   # small relieved head-shake
            if "jaw" in P and 1044 <= f <= 1075: C.rot_world(arm, P["jaw"], C.Rz(yaw) @ X, 9 * math.sin(math.pi * (f - 1044) / 31))
            C.rot_world(arm, P["spine03"], fwd, 0.7 * math.sin(TAU * t / 3.6))                                           # breathing
            ks = arm_ks(f); kh = S((ks - 0.25) / 0.75); swR = 6 * env * kk * math.sin(TAU * t * 0.55 + 1)
            C.relaxed_hands(arm, twist=C.lerp(35, 75, ks))
            C.pose_arms(arm, yaw_deg=yaw, swing_L=-swR, swing_R=swR, elbow=12, up_fwd=C.lerp(0, 24, ks), fore_fwd=C.lerp(0, 38, ks), out=C.lerp(0.16, 0.10, ks), fore_out=C.lerp(0.10, -0.12, ks))
            if kh > 0: hands_on_thighs(yaw, kh)
            kg = grip_k(f)
            if kg > 0.001:
                C.relaxed_hands(arm, twist=35, curl=1 + 1.2 * kg, sides=("L",))
                err = C.reach_wrist(arm, "L", L["wrist"], POLE_L, kg)
                if kg > 0.99: GRIPERR[f] = err
            arm.keyframe_insert("location", frame=f); arm.keyframe_insert("rotation_euler", frame=f); C.key_bones(arm, POSE_BONES, f)
            C.face_set(body, expr_at(f), eye_extra(f)); C.face_key(body, f)
            C.update(); EYES[f] = (wp(P["eye.L"].head) + wp(P["eye.R"].head)) / 2; HEADP[f] = wp(P["head"].head)
            if n_ % 100 == 0: C.log(f"  man solved {n_}/{len(frames)} (frame {f})")
    if GRIPERR:
        worst = max(GRIPERR.values())
        C.log(f"hand-to-rail residual while gripping: max {worst * 1000:.1f} mm over {len(GRIPERR)} frames")
        if worst > 0.025 and not os.environ.get("WH3D_ALLOW_MISS"):
            C.die(f"the left wrist misses its rail target by {worst * 1000:.0f} mm - the hand would not touch the chair (QA: 'hand misses its target'). "
                  "The arm cannot reach: lower grip offsets in common.layout() or set WH3D_ALLOW_MISS=1 to inspect it.")
    return EYES, HEADP

# =====================================================================================  interiors
def ramp_keys(f0, f1, fn, step=2):
    for f in list(range(f0, f1 + 1, step)) + ([f1] if (f1 - f0) % step else []): fn(f)
def animate_interiors():
    O = {k: Vector(v) for k, v in C.INT_ORIGIN.items()}
    with C.interp("LINEAR"):
        # ---------------- LEG (shots 3 + 9): pooling, then vasoconstriction
        vein, blood_ob = need("LEG_Vein"), need("LEG_Blood")
        lvl, dens, offn = mat_node("LEG_Blood", "LevelZ"), mat_node("LEG_Blood", "Density"), mat_node("LEG_Blood", "Offset")
        ten = mat_node("LEG_VeinWall", "Tension"); UNIT = 0.16 / C.FPS
        state = {"off": 0.0}
        def leg(f):
            pool = S((f - 175) / 150); sq = S((f - 931) / 62)
            pooled_v = pool * (1 - 0.35 * sq)
            for ob in (vein, blood_ob): C.key_shape(ob, "Pooled", f, pooled_v); C.key_shape(ob, "Squeezed", f, sq)
            C.key_value_node(lvl, f, C.lerp(0.05, 0.28, S((f - 175) / 150))); C.key_value_node(dens, f, 1.0 - 0.35 * sq)
            C.key_value_node(ten, f, sq)
            sp = 0.03 * (1 if f < 343 else 0) - 0.24 * S((f - 931) / 40) * (1 if f >= 931 else 0)        # + = downward drift, - = pushed up
            state["off"] += sp * UNIT * 2; C.key_value_node(offn, f, state["off"])
        leg(1)
        ramp_keys(168, 343, leg); ramp_keys(344, 930, leg, 586); ramp_keys(931, 1007, leg)
        # ---------------- BRAIN (shot 4): flow thins to a trickle, tissue dims
        bd, bo, bp = mat_node("BRAIN_Blood", "Density"), mat_node("BRAIN_Blood", "Offset"), mat_node("BRAIN_Tissue", "Perfusion"); st = {"off": 0.0}
        def brain(f):
            k = S((f - 344) / 130); C.key_value_node(bd, f, C.lerp(1.0, 0.22, k)); C.key_value_node(bp, f, C.lerp(1.0, 0.28, S((f - 350) / 125)))
            st["off"] += -C.lerp(0.34, 0.04, k) * UNIT * 2; C.key_value_node(bo, f, st["off"])        # upward = offset decreasing
        C.key_value_node(bd, 1, 1.0); C.key_value_node(bp, 1, 1.0); C.key_value_node(bo, 1, 0.0)
        ramp_keys(344, 475, brain); C.key_value_node(bd, 1006, 0.22); C.key_value_node(bp, 1006, 0.28)
        # ---------------- EYE (shot 6): starving retina, stuttering pulses on the optic nerve
        glow, pf = mat_node("EYE_Retina", "Glow"), mat_node("EYE_Vessel", "Perfusion")
        def retina(f):
            fl = 0.5 + 0.5 * noise.noise(Vector((f * 0.42, 0.3, 0.7)))
            C.key_value_node(pf, f, max(0.0, C.lerp(1.0, 0.30, S((f - 591) / 105)) + 0.30 * (fl - 0.5) * S((f - 591) / 25)))
            C.key_value_node(glow, f, 0.9 * max(0.0, noise.noise(Vector((f * 0.55, 1.7, 0.2))) * 1.6 - 0.2) * S((f - 591) / 20))
        C.key_value_node(pf, 1, 1.0); C.key_value_node(glow, 1, 0.0); ramp_keys(591, 708, retina, 1); C.key_value_node(pf, 1006, 0.30); C.key_value_node(glow, 1006, 0.0)
        for i in range(3):
            fib = need(f"EYE_SignalFibre_{i}"); beads = [need(f"BEAD_EYE_{i}_{j:02d}") for j in range(7)]
            hold = lambda f, i=i: 0.0 if (f // 5 + i * 2) % 3 == 0 else (1.5 if (f // 5 + i * 2) % 5 == 1 else 0.55)          # scrambled: stop, burst, stop
            C.animate_beads(beads, C.path_from(fib), O["eye"], 591, 708, lambda f: 0.0105, i / 3.0, stutter=hold)
        # ---------------- NECK (shot 7): pulsing carotid, sinus-nerve beads run UP
        car, carb = need("NECK_Carotid"), need("NECK_CarotidBlood"); nbd, nbo = mat_node("NECK_ArteryBlood", "Density"), mat_node("NECK_ArteryBlood", "Offset"); st2 = {"off": 0.0}
        def neck(f):
            c = systole(f)
            for ob in (car, carb): C.key_shape(ob, "Pulse", f, 0.9 * c)
            C.key_value_node(nbd, f, 1.0); st2["off"] += -0.20 * UNIT; C.key_value_node(nbo, f, st2["off"])
        for ob in (car, carb): C.key_shape(ob, "Pulse", 1, 0.0)
        ramp_keys(700, 825, neck, 1)
        nbeads = [need(f"BEAD_NECK_{j:02d}") for j in range(8)]
        C.animate_beads(nbeads, C.path_from(need("NECK_SinusNerve")), O["neck"], 700, 825, lambda f: 0.006 + 0.016 * systole(f), 0.0)
        # ---------------- HEART (shot 8): beats, then SLAMS
        root = need("HEART_Root")
        root.scale = (1, 1, 1); root.keyframe_insert("scale", frame=811); root.rotation_euler = (0, 0, 0); root.keyframe_insert("rotation_euler", frame=811)
        for f in range(812, 937):
            A = C.interp_table(AMP_TBL, f); c = systole(f)
            root.scale = (1 - 1.0 * A * c, 1 - 0.8 * A * c, 1 - 1.25 * A * c); root.rotation_euler = (0, 0, math.radians(2.5 * A / 0.045 * c))
            root.keyframe_insert("scale", frame=f); root.keyframe_insert("rotation_euler", frame=f)
        root.scale = (1, 1, 1); root.rotation_euler = (0, 0, 0); root.keyframe_insert("scale", frame=937); root.keyframe_insert("rotation_euler", frame=937)
    C.log("interior animation keyed")

# =====================================================================================  cameras
def build_cameras(L, EYES, HEADP):
    sc = bpy.context.scene; O = {k: Vector(v) for k, v in C.INT_ORIGIN.items()}; cams = {}
    for s in C.SHOTS:
        c = C.new_camera(f"CAM_S{s['n']:02d}", 50, fstop=None if s["n"] in (1, 10) else 4.0, clip=(0.005, 300)); cams[s["n"]] = c
        c.rotation_mode = "XYZ"
    st = L["stand"]; ctr = Vector((st.x, st.y, 0.95))
    # S01 wide: push in while he rises (frame height = 36*d/lens = 2.6 m at d=2.5, lens 35)
    c = cams[1]; c.data.lens = 35
    C.cam_key(c, 1, (ctr.x + 0.25, ctr.y - 2.65, 1.12), ctr + Vector((0, 0, 0.0)), 35); C.cam_key(c, 40, (ctr.x + 0.12, ctr.y - 2.50, 1.16), ctr + Vector((0.05, 0, 0.10)), 35)
    C.cam_key(c, 95, (ctr.x + 0.02, ctr.y - 2.30, 1.20), ctr + Vector((0.10, 0, 0.14)), 35)
    # S02 close: head + gripping hand + rail, roll a few degrees as the room tilts (H = 1.05 m at lens 85 -> d = 2.5 m)
    c = cams[2]; tg = Vector((st.x + 0.15, st.y, 1.30))
    for f, roll, d, dx in ((96, 0.0, 2.55, 0.12), (115, 3.0, 2.48, 0.10), (132, 6.0, 2.42, 0.07), (150, 3.5, 2.36, 0.05), (167, 1.0, 2.32, 0.04)):
        C.cam_key(c, f, (tg.x + dx, tg.y - d, 1.38), tg, 85, roll=roll)
    # S05 extreme close on the eyes: tracks them, drifts sideways (frame height 0.20 m at lens 85 -> d = 0.47 m), shallow focus
    c = cams[5]
    for f in sorted(k for k in EYES if 476 <= k <= 590 and (k - 476) % 4 == 0) + [590]:
        e = EYES[f]; k = (f - 476) / 114.0; ang = math.radians(C.lerp(14, -10, S(k))); d = C.lerp(0.50, 0.42, S(k))
        C.cam_key(c, f, e + Vector((math.sin(-ang) * d, -math.cos(ang) * d, 0.012)), e, 85)
    # S10 recovery: low-angle wide, then eases back as he sits (lens 35)
    c = cams[10]
    for f, loc, tgt in ((1007, (ctr.x + 0.55, st.y - 2.55, 0.62), (st.x, st.y, 1.00)), (1070, (ctr.x + 0.42, st.y - 2.45, 0.78), (st.x, st.y, 0.98)),
                        (1180, (ctr.x + 0.20, st.y - 2.55, 0.95), (st.x, st.y, 0.82)), (1287, (ctr.x + 0.05, st.y - 2.70, 1.02), (st.x, st.y, 0.85))):
        C.cam_key(c, f, loc, tgt, 35)
    # ---- interiors
    o = O["leg"]; c = cams[3]                                        # S03: from the knee down to the ankle, tilting down the vein, drifting sideways
    for f, z, x in ((168, 0.22, 0.06), (230, 0.12, 0.03), (290, 0.04, -0.01), (343, -0.04, -0.05)):
        C.cam_key(c, f, o + Vector((x, -0.21, z + 0.025)), o + Vector((0.0, 0.0, z)), 50)
    c = cams[9]                                                       # S09: low angle from the other side, climbing up the vein with the pushed blood
    for f, z, x, y in ((931, -0.12, -0.10, -0.15), (965, 0.02, -0.09, -0.15), (1006, 0.17, -0.07, -0.16)):
        C.cam_key(c, f, o + Vector((x, y, z - 0.04)), o + Vector((0.0, 0.0, z + 0.02)), 50)
    o = O["brain"]; c = cams[4]; ar = C.path_from(need("BRAIN_Artery"))   # S04: tracking along the artery, then pulling back to see the dimming brain
    for f in range(344, 446, 6):
        u = 0.02 + 0.78 * S((f - 344) / 100.0); pos, tan = ar.at(u); ahead, _ = ar.at(min(1.0, u + 0.07))
        C.cam_key(c, f, o + pos + Vector((0.075, -0.095, 0.02)), o + ahead, 40)
    for f, loc, tgt in ((460, (0.16, -0.30, 0.10), (0, 0, 0.08)), (475, (0.20, -0.42, 0.13), (0, 0, 0.085))): C.cam_key(c, f, o + Vector(loc), o + Vector(tgt), 40)
    o = O["eye"]; c = cams[6]                                         # S06: retina -> down the optic nerve, slow orbit (frame height ~0.28 m at lens 50 -> d = 0.39)
    for f, z, a in ((591, -0.030, 8), (630, -0.075, 2), (670, -0.140, -6), (708, -0.190, -12)):
        r = math.radians(a); C.cam_key(c, f, o + Vector((0.40 * math.cos(r), -0.40 * math.sin(r) - 0.02, z + 0.01)), o + Vector((0, 0, z)), 50)
    o = O["neck"]; c = cams[7]                                        # S07: low angle, rising up the carotid to the sinus (frame height ~0.09 m at lens 60 -> d = 0.15)
    for f, z, x in ((709, -0.005, 0.05), (750, 0.020, 0.03), (790, 0.045, 0.0), (820, 0.062, -0.03)):
        C.cam_key(c, f, o + Vector((-0.028 + x, -0.15, z - 0.03)), o + Vector((-0.030, 0.003, z)), 60)
    o = O["heart"]; c = cams[8]                                       # S08: orbit that tightens as the heart slams
    for f, a, d, z in ((821, 28, 0.34, 0.03), (870, 10, 0.31, 0.02), (905, -6, 0.26, 0.01), (930, -14, 0.24, 0.01)):
        r = math.radians(a); C.cam_key(c, f, o + Vector((d * math.sin(-r), -d * math.cos(r), z)), o + Vector((0, 0, 0.0)), 50)
    # ---- markers: the active camera follows the shot table
    for m in list(sc.timeline_markers): sc.timeline_markers.remove(m)
    for s in C.SHOTS:
        mk = sc.timeline_markers.new(f"S{s['n']:02d}_{s['name']}", frame=s["f0"]); mk.camera = cams[s["n"]]
    sc.camera = cams[1]
    return cams

def main():
    C.open_blend(C.build_path("03_anatomy.blend")); C.check_voice(); sc = C.setup_scene()
    M = C.load_measures(); L = C.layout(M)
    if "wh3d_grip" in sc and "wh3d_wrist" in sc:      # aim at the rail stage 02 actually built, not the layout guess
        L["grip"] = Vector(sc["wh3d_grip"]); L["wrist"] = Vector(sc["wh3d_wrist"]); C.log("grip/wrist from scene props (true rail):", list(L["grip"]), list(L["wrist"]))
    arm = need("Man_rig"); body = need("Man_body")
    EYES, HEADP = animate_man(L, arm, body)
    animate_interiors()
    cams = build_cameras(L, EYES, HEADP)
    sc.frame_set(1); sc.frame_current = 1
    C.probe(sc)
    with open(C.build_path("shots.json"), "w") as fh: json.dump({"shots": C.SHOTS, "extra": C.EXTRA_STILLS}, fh, indent=1)
    C.save(C.build_path("04_animated.blend")); print("ANIMATION OK frames 1", C.TOTAL_FRAMES)

C.stage("04 animation (timed to the final voice)", main)
