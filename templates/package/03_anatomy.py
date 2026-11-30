# =====================================================================================
#  STAGE 03  -  the REAL-ANATOMY interiors (house rules 1 + 8: real organs / real tissue, never icons, rings, panels or glowing text)
#     leg      : calf with deep vein + artery between muscle bellies, fascia, fat, tributaries   (shots 3 and 9)
#     brain    : artery climbing to a folded brain with surface arteries                            (shot 4)
#     eye      : half-sectioned eyeball - sclera / choroid / retina with vessels, disc, macula,
#                optic nerve with nerve fibres                                                      (shot 6)
#     neck     : carotid artery + sinus bulge, jugular vein, vagus, sinus nerve, trachea, muscle    (shot 7)
#     heart    : anatomical heart (chambers, aorta, pulmonary trunk, cava, coronaries, fat)         (shot 8)
#  Each interior sits at its own far-away origin (common.INT_ORIGIN) with its own lights.
#  Nerve pulses = pale-cream BEADS that sit PROUD of a real nerve fibre (bead radius > fibre radius); animated in stage 04.
#
#  REALISM NOTE: everything here is procedural so the package runs with zero downloads. For the final look, drop a real
#  anatomical model in ./assets and set  WH3D_HEART_ASSET=/path/heart.glb  and/or  WH3D_BRAIN_ASSET=/path/brain.glb
#  (.glb .gltf .obj .fbx .blend). The procedural parts then stay hidden and the imported mesh is used.
#
#  Run:  blender -b --python 03_anatomy.py        (reads build/02_set.blend)      Out: build/03_anatomy.blend
# =====================================================================================
import os, sys, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C
import bpy, bmesh
from mathutils import Vector, Quaternion, noise

O = {k: Vector(v) for k, v in C.INT_ORIGIN.items()}
V = Vector

# ------------------------------------------------------------------ small material kit
def vnode(nt, name, val, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeValue"); n.name = name; n.label = name; n.outputs[0].default_value = val; n.location = loc; return n
def math_(nt, op, a=None, b=None, c=None):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None: continue
        if isinstance(v, (int, float)): n.inputs[i].default_value = v
        else: nt.links.new(v, n.inputs[i])
    return n
def mix_shader(nt, fac, s1, s2):
    n = nt.nodes.new("ShaderNodeMixShader")
    if isinstance(fac, (int, float)): n.inputs[0].default_value = fac
    else: nt.links.new(fac, n.inputs[0])
    nt.links.new(s1, n.inputs[1]); nt.links.new(s2, n.inputs[2]); return n
def to_output(nt, shader_socket):
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None) or nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(shader_socket, out.inputs["Surface"])

def fibre_bump(m, scale=30, stretch=0.10, strength=0.35):
    """muscle-fibre striations: noise stretched along Z, used as bump"""
    nt = m.node_tree; b = C.bsdf_of(m)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, stretch)
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = scale; ns.inputs["Detail"].default_value = 6
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = strength
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"]); return ns

def tissue(name, rgb, rough=0.38, sss=0.35, coat=0.45, bump=(40, 0.10, 0.3), **kw):
    m = C.new_mat(name, rgb, rough, sss=sss, coat=coat, coat_rough=0.12, **kw)
    C.setp(C.bsdf_of(m), sss_rad=(rgb[0] * 1.2, rgb[1] * 0.35, rgb[2] * 0.3), sss_scale=0.02)
    if bump: fibre_bump(m, *bump)
    return m
def translucent(name, rgb, opacity, rough=0.25, ring_value=None):
    """thin vessel/organ wall: Mix(Transparent, Principled). ring_value -> node 'Tension' makes smooth-muscle ring bands show"""
    m = C.new_mat(name, rgb, rough, coat=0.5, coat_rough=0.08, sss=0.2); nt = m.node_tree; b = C.bsdf_of(m)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); op = vnode(nt, "Opacity", opacity)
    mx = mix_shader(nt, op.outputs[0], tr.outputs[0], b.outputs[0]); to_output(nt, mx.outputs[0])
    if ring_value is not None:
        t = vnode(nt, "Tension", 0.0); tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ")
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"; wv.inputs["Scale"].default_value = 160
        wv.inputs["Distortion"].default_value = 1.2; sm = math_(nt, "MULTIPLY", wv.outputs["Fac"], t.outputs[0])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6
        nt.links.new(tc.outputs["Object"], wv.inputs["Vector"]); nt.links.new(sm.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m
def blood(name, rgb=(0.42, 0.02, 0.03), level=False, plasma=(0.55, 0.22, 0.10)):
    """blood in a lumen: red-cell speckle streaming along Z. Animated value nodes (stage 04):  Density (cells), Offset (flow position),
    LevelZ (blood column top, only when level=True: transparent above it so the empty vein shows)"""
    m = C.new_mat(name, rgb, 0.3, coat=0.5, sss=0.4); nt = m.node_tree; b = C.bsdf_of(m)
    dens = vnode(nt, "Density", 1.0); off = vnode(nt, "Offset", 0.0)
    tc = nt.nodes.new("ShaderNodeTexCoord"); cb = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(off.outputs[0], cb.inputs["Z"])
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 0.16)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(cb.outputs[0], mp.inputs["Location"])
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 420; ns.inputs["Detail"].default_value = 2; nt.links.new(mp.outputs["Vector"], ns.inputs["Vector"])
    thr = math_(nt, "MULTIPLY_ADD", dens.outputs[0], -0.30, 0.78); thr2 = math_(nt, "ADD", thr.outputs[0], 0.10)
    mr = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
    nt.links.new(thr.outputs[0], mr.inputs["From Min"]); nt.links.new(thr2.outputs[0], mr.inputs["From Max"])
    mix = C.mix_into_base(nt, b, rgb, fac_socket=mr.outputs["Result"]); mix.inputs[6].default_value = (*plasma, 1.0)   # plasma where no cells
    C.setp(b, emit=rgb, emit_str=0.25)
    if level:
        lv = vnode(nt, "LevelZ", 9.0); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
        mr2 = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(sp.outputs["Z"], mr2.inputs["Value"]); nt.links.new(lv.outputs[0], mr2.inputs["From Min"])
        add = math_(nt, "ADD", lv.outputs[0], 0.03); nt.links.new(add.outputs[0], mr2.inputs["From Max"])
        mr2.inputs["To Min"].default_value = 1.0; mr2.inputs["To Max"].default_value = 0.0
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = mix_shader(nt, mr2.outputs["Result"], tr.outputs[0], b.outputs[0]); to_output(nt, mx.outputs[0])
    return m
def nerve_mats():
    fibre = C.new_mat("NERVE_Fibre", (0.92, 0.86, 0.68), 0.35, sss=0.3, coat=0.3, coat_rough=0.15)
    bead = C.new_mat("NERVE_Bead", (0.98, 0.93, 0.74), 0.25, coat=0.4); C.setp(C.bsdf_of(bead), emit=(1.0, 0.94, 0.72), emit_str=1.1)   # pale cream, NOT orange
    return fibre, bead

def spindle(n, r_max, r_end=0.004, p=0.6): return [max(r_end, r_max * math.sin(math.pi * i / (n - 1)) ** p) for i in range(n)]
def light(coll, name, loc, tgt, energy, color, size=0.15, kind="AREA"):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = color
    if kind == "AREA": l.size = size
    else: l.shadow_soft_size = size
    ob = bpy.data.objects.new(name, l); ob.location = Vector(loc); ob.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); C.link(ob, coll); return ob
def import_asset(path):
    ext = os.path.splitext(path)[1].lower(); before = set(bpy.data.objects)
    if not os.path.exists(path): C.die(f"asset not found: {path}")
    if ext in (".glb", ".gltf"): bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".obj": bpy.ops.wm.obj_import(filepath=path)
    elif ext == ".fbx": bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".blend":
        with bpy.data.libraries.load(path) as (src, dst): dst.objects = list(src.objects)
        for o in dst.objects:
            if o is not None: bpy.context.scene.collection.objects.link(o)
    else: C.die(f"unsupported asset type {ext}")
    new = [o for o in bpy.data.objects if o not in before]
    if not any(o.type == "MESH" for o in new): C.die(f"no mesh found in asset {path}")
    return new
def fit_asset(objs, target_size, origin, keep_mat, mat):
    """join-free: parent to an empty, scale so the largest dimension = target_size, centre at origin"""
    meshes = [o for o in objs if o.type == "MESH"]; C.update()
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    k = target_size / max((hi - lo)); root = bpy.data.objects.new("ASSET_root", None); C.link(root); root.location = origin - (lo + hi) / 2 * k; root.scale = (k, k, k)
    for o in objs:
        if o.parent is None: o.parent = root
        if o.type == "MESH" and not keep_mat: C.assign(o, mat)
    return root

# =====================================================================================  LEG (shots 3 + 9)
def build_leg():
    o = O["leg"]; coll = C.collection("INT_leg"); log = C.log
    wall = translucent("LEG_VeinWall", (0.25, 0.08, 0.16), 0.55, ring_value=True)   # was pale lavender (0.30,0.22,0.40) @ 0.42 opacity: blew out candy-pink on camera -> deep venous maroon, less transparent (tungtung fix)
    bl = blood("LEG_Blood", level=True)
    art_m = tissue("LEG_Artery", (0.62, 0.10, 0.08), 0.3, sss=0.25, bump=None)
    mus = tissue("LEG_Muscle", (0.38, 0.045, 0.04), 0.40, bump=(36, 0.08, 0.35)); mus2 = tissue("LEG_MuscleDeep", (0.30, 0.035, 0.035), 0.42, bump=(30, 0.08, 0.35))
    fas = translucent("LEG_Fascia", (0.92, 0.84, 0.78), 0.55); fat = tissue("LEG_Fat", (0.95, 0.72, 0.28), 0.28, sss=0.5, bump=None)
    tend = tissue("LEG_Tendon", (0.93, 0.88, 0.80), 0.3, sss=0.15, bump=(70, 0.05, 0.25)); small = translucent("LEG_SmallVein", (0.24, 0.09, 0.18), 0.75)
    N = 49; zs = [0.34 - i * 0.01 for i in range(N)]
    pts = [(0.004 * math.sin(z * 28), 0.003 * math.cos(z * 19), z) for z in zs]
    valve = lambda z: sum(0.10 * math.exp(-((z - zc) / 0.012) ** 2) for zc in (0.22, 0.07, -0.06))
    base = [(0.0092 - 0.0014 * C.smooth((0.34 - z) / 0.48)) * (1 + valve(z)) for z in zs]
    pooled = [r * (1 + 0.95 * C.smooth((0.30 - z) / 0.40)) * (1 + 1.3 * valve(z)) for r, z in zip(base, zs)]       # swollen with pooled blood
    squeezed = [r * 0.52 for r in base]                                                                         # vasoconstriction
    C.tube_obj("LEG_Vein", pts, base, wall, 18, True, coll, {"Pooled": pooled, "Squeezed": squeezed}, o)
    C.tube_obj("LEG_Blood", pts, [r * 0.86 for r in base], bl, 18, True, coll, {"Pooled": [r * 0.86 for r in pooled], "Squeezed": [r * 0.86 for r in squeezed]}, o)
    apts = [(0.026 + 0.003 * math.sin(z * 22), 0.002, z) for z in zs]
    C.tube_obj("LEG_Artery", apts, [0.0052] * N, art_m, 16, True, coll, None, o)
    rnd = random.Random(5)
    for i in range(6):                                                                                            # tributary veins fanning out
        k = rnd.randrange(6, 42); sx = rnd.choice((-1, 1)); p0 = Vector(pts[k]); d = Vector((sx * rnd.uniform(0.6, 1.0), rnd.uniform(0.2, 0.9), rnd.uniform(-0.3, 0.3))).normalized()
        P = [p0, p0 + d * 0.025 + V((0, 0, 0.004)), p0 + d * 0.055 + V((0, 0.004, -0.006)), p0 + d * 0.085 + V((0, 0.006, -0.010))]
        P = C.resample(P, 6); C.tube_obj(f"LEG_Tributary_{i}", P, [0.0024 - 0.0014 * j / (len(P) - 1) for j in range(len(P))], small, 10, True, coll, None, o)
    for nm, a, b, rr, mt in (("MuscleL", (-0.088, 0.034, 0.30), (-0.072, 0.038, -0.10), 0.040, mus), ("MuscleR", (0.090, 0.034, 0.30), (0.078, 0.042, -0.12), 0.040, mus),
                             ("MuscleBack", (0.0, 0.100, 0.33), (0.0, 0.092, -0.16), 0.062, mus2)):
        A, B = V(a), V(b); n = 28; P = [A.lerp(B, i / (n - 1)) + V((0.004 * math.sin(i * 0.7), 0.003 * math.cos(i * 0.5), 0)) for i in range(n)]
        C.tube_obj("LEG_" + nm, P, spindle(n, rr, 0.012), mt, 22, True, coll, None, o)
    C.tube_obj("LEG_Achilles", [(0.0, 0.082, 0.00), (0.0, 0.078, -0.07), (0.0, 0.074, -0.17)], [0.016, 0.012, 0.010], tend, 16, True, coll, None, o)
    for i in range(16):                                                                                           # connective strands bridging vein <-> muscle
        k = rnd.randrange(2, 46); sx = rnd.choice((-1, 1)); a = V(pts[k]) + V((sx * 0.008, 0, 0)); b = V((sx * rnd.uniform(0.046, 0.05), rnd.uniform(0.02, 0.05), zs[k] + rnd.uniform(-0.02, 0.02)))
        mid = a.lerp(b, 0.5) + V((0, -0.004, -0.004)); C.tube_obj(f"LEG_Strand_{i}", C.resample([a, mid, b], 5), 0.0006, fas, 6, True, coll, None, o)
    for i in range(55):                                                                                           # fat globules
        sx = rnd.choice((-1, 1)); p = V((sx * rnd.uniform(0.040, 0.060), rnd.uniform(-0.002, 0.040), rnd.uniform(-0.13, 0.31))); r = rnd.uniform(0.0035, 0.009)
        C.sphere(f"LEG_Fat_{i}", r, p + o, fat, coll, (1, 1, rnd.uniform(0.8, 1.1)), 14, 8)
    light(coll, "LEG_Key", o + V((-0.17, -0.26, 0.10)), o + V((0, 0, 0.05)), 17, (1.0, 0.86, 0.72), 0.16)   # 26 -> 17: the vein core blew out (tungtung fix)
    light(coll, "LEG_Rim", o + V((0.20, 0.10, 0.14)), o + V((0, 0.02, 0.05)), 12, (0.80, 0.55, 0.60), 0.12)
    light(coll, "LEG_Low", o + V((0.0, -0.22, -0.20)), o + V((0, 0, -0.05)), 6, (1.0, 0.8, 0.7), 0.15)
    log("leg interior built")

# =====================================================================================  BRAIN (shot 4)
def build_brain():
    o = O["brain"]; coll = C.collection("INT_brain")
    tis = C.new_mat("BRAIN_Tissue", (0.62, 0.33, 0.31), 0.36, sss=0.55, coat=0.55, coat_rough=0.12); nt = tis.node_tree; b = C.bsdf_of(tis)
    C.setp(b, sss_rad=(0.9, 0.3, 0.25), sss_scale=0.01)
    perf = vnode(nt, "Perfusion", 1.0); mix = C.mix_into_base(nt, b, (0.62, 0.33, 0.31), fac_socket=perf.outputs[0])   # base=pale/hypoperfused, mix colour=healthy
    mix.inputs[6].default_value = (0.19, 0.15, 0.17, 1.0)
    cb = tissue("BRAIN_Cerebellum", (0.55, 0.30, 0.28), 0.4, bump=None); stem = tissue("BRAIN_Stem", (0.78, 0.60, 0.52), 0.4, sss=0.3, bump=None)
    wall = tissue("BRAIN_ArteryWall", (0.60, 0.12, 0.10), 0.3, sss=0.25, bump=None)
    pial = blood("BRAIN_SurfaceBlood", rgb=(0.50, 0.03, 0.04)); lum = blood("BRAIN_Blood")
    wm = translucent("BRAIN_VesselWall", (0.62, 0.20, 0.18), 0.40)
    asset = os.environ.get("WH3D_BRAIN_ASSET")
    cen = V((0, 0.0, 0.088)); rx, ry, rz = 0.072, 0.088, 0.060
    if asset:
        objs = import_asset(asset); fit_asset(objs, 0.17, o + cen, os.environ.get("WH3D_ASSET_KEEP_MATERIALS") == "1", tis); C.log("brain: imported asset", asset)
    else:
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=6, radius=1.0)
        warp = lambda p: V(noise.noise_vector(p * 1.7)) * 0.35
        for v in bm.verts:
            p = v.co.copy(); q = (p + warp(p)) * 6.4
            d = noise.voronoi(q)[0]; edge = d[1] - d[0]; sulcus = 1.0 - C.smooth(edge / 0.24)
            fiss = math.exp(-(p.x / 0.035) ** 2) * C.smooth((p.z + 0.1) / 0.5) * 0.17        # longitudinal fissure
            r = 1.0 - 0.065 * sulcus - fiss + 0.012 * noise.noise(p * 3.0)
            v.co = p * r
            if v.co.z < 0: v.co.z *= 0.52                                                    # flat base
            v.co = V((v.co.x * rx, v.co.y * ry, v.co.z * rz))
        me = bpy.data.meshes.new("BRAIN_Cerebrum"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(tis)
        ob = bpy.data.objects.new("BRAIN_Cerebrum", me); ob.location = o + cen; C.link(ob, coll)
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)         # cerebellum: fine parallel folia
        for v in bm.verts:
            p = v.co.copy(); r = 1.0 - 0.05 * (0.5 + 0.5 * math.sin(p.z * 44 + 2.5 * noise.noise(p * 2))); v.co = V((p.x * 0.052 * r, p.y * 0.034 * r, p.z * 0.026 * r))
        me = bpy.data.meshes.new("BRAIN_Cerebellum"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(cb)
        ob = bpy.data.objects.new("BRAIN_Cerebellum", me); ob.location = o + V((0, 0.078, 0.040)); C.link(ob, coll)
        C.tube_obj("BRAIN_Stem", [(0, 0.030, 0.062), (0, 0.034, 0.030), (0, 0.040, -0.010)], [0.016, 0.014, 0.012], stem, 20, True, coll, None, o)
        # surface (pial) arteries hugging the cortex
        rnd = random.Random(21)
        def on_brain(dirv, lift=0.0035):
            d = dirv.normalized(); return cen + V((d.x * rx, d.y * ry, d.z * rz if d.z > 0 else d.z * rz * 0.52)) * 1.0 + d * lift
        for i in range(16):
            a0 = rnd.uniform(0, 2 * math.pi); a1 = a0 + rnd.uniform(-0.9, 0.9); n = 14; P = []
            for j in range(n):
                t = j / (n - 1); ang = C.lerp(a0, a1, t) + 0.12 * math.sin(t * 9 + i); el = C.lerp(-0.25, 1.15, t) + 0.05 * math.sin(t * 7)
                P.append(on_brain(V((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el)))))
            P = C.resample(P, 3); C.tube_obj(f"BRAIN_PialArtery_{i}", P, [0.0034 - 0.0022 * k / (len(P) - 1) for k in range(len(P))], wm, 8, True, coll, None, o)
    # the long feeding artery: used by the camera and by the flow animation in stage 04
    n = 46; zs = [-0.46 + i * (0.50 / (n - 1)) for i in range(n)]
    ap = [(0.02 * math.sin(z * 9), 0.012 * math.cos(z * 7) - 0.004, z) for z in zs]
    ar = [0.0125 - 0.0020 * i / (n - 1) for i in range(n)]
    C.tube_obj("BRAIN_Artery", ap, ar, wm, 20, True, coll, None, o)
    C.tube_obj("BRAIN_ArteryBlood", ap, [r * 0.86 for r in ar], lum, 20, True, coll, None, o)
    for sx in (-1, 1):                                                                                           # arteries fanning onto the base of the brain
        P = C.resample([ap[-1], V((sx * 0.012, 0.0, 0.052)), V((sx * 0.030, -0.010, 0.060)), V((sx * 0.046, -0.022, 0.072))], 6)
        C.tube_obj(f"BRAIN_BaseArtery_{sx}", P, [0.0068 - 0.0030 * k / (len(P) - 1) for k in range(len(P))], wm, 14, True, coll, None, o)
    light(coll, "BRAIN_Key", o + V((-0.22, -0.30, 0.20)), o + V((0, 0.0, 0.08)), 34, (1.0, 0.88, 0.76), 0.2)
    light(coll, "BRAIN_Rim", o + V((0.26, 0.25, 0.22)), o + V((0, 0.0, 0.08)), 14, (0.75, 0.62, 0.70), 0.2)
    light(coll, "BRAIN_ArteryLight", o + V((-0.14, -0.20, -0.25)), o + V((0, 0, -0.2)), 12, (1.0, 0.85, 0.75), 0.15)
    C.log("brain interior built")

# =====================================================================================  EYE (shot 6)
def half_shell(name, r_in, r_out, th0, mat, coll, loc, nth=40, nph=44):
    """x<=0 half of a spherical shell (a section cut at x=0). axis = Z, cornea toward +Z, back pole at -Z. polar th0..pi"""
    P = lambda r, th, ph: (r * math.sin(th) * math.cos(ph), r * math.sin(th) * math.sin(ph), r * math.cos(th))
    verts = []; faces = []
    for r in (r_out, r_in):
        for i in range(nth + 1):
            th = th0 + (math.pi - th0) * i / nth
            for j in range(nph + 1): verts.append(P(r, th, math.pi / 2 + math.pi * j / nph))
    oi = lambda i, j: i * (nph + 1) + j; off = (nth + 1) * (nph + 1); ii = lambda i, j: off + i * (nph + 1) + j
    for i in range(nth):
        for j in range(nph):
            faces.append((oi(i, j), oi(i + 1, j), oi(i + 1, j + 1), oi(i, j + 1)))
            faces.append((ii(i, j), ii(i, j + 1), ii(i + 1, j + 1), ii(i + 1, j)))
    for i in range(nth):
        for j in (0, nph): faces.append((oi(i, j), oi(i + 1, j), ii(i + 1, j), ii(i, j)))
    for j in range(nph): faces.append((oi(0, j), oi(0, j + 1), ii(0, j + 1), ii(0, j)))
    return C.mesh_obj(name, verts, faces, loc, mat, coll)
def build_eye():
    o = O["eye"]; coll = C.collection("INT_eye"); R = 0.080; rnd = random.Random(8)
    cavm = tissue("EYE_Cavity", (0.13, 0.025, 0.025), 0.95, sss=0.05, coat=0.0, bump=None)
    C.sphere("EYE_Cavity", 1.0, o, cavm, coll, scale=(0.45, 0.45, 0.45))   # dark inside-head shell: round-2 eye still floated on a grey void (tungtung fix round 3)
    scl = tissue("EYE_Sclera", (0.88, 0.84, 0.80), 0.40, sss=0.4, coat=0.3, bump=(120, 0.2, 0.08))
    cho = tissue("EYE_Choroid", (0.22, 0.05, 0.04), 0.45, sss=0.2, bump=None)
    ret = C.new_mat("EYE_Retina", (0.80, 0.30, 0.15), 0.30, sss=0.45, coat=0.5, coat_rough=0.08); rn = ret.node_tree
    flick = vnode(rn, "Glow", 0.0); C.setp(C.bsdf_of(ret), emit=(1.0, 0.92, 0.70), emit_str=0.0)
    mm = math_(rn, "MULTIPLY", flick.outputs[0], 0.9); rn.links.new(mm.outputs[0], C.bsdf_of(ret).inputs["Emission Strength"])
    vessel = C.new_mat("EYE_Vessel", (0.40, 0.03, 0.04), 0.3, coat=0.6, coat_rough=0.05, sss=0.3); vb = C.bsdf_of(vessel)
    pf = vnode(vessel.node_tree, "Perfusion", 1.0)       # animated: vessel colour drains when the supply fails
    C.mix_into_base(vessel.node_tree, vb, (0.40, 0.03, 0.04), fac_socket=pf.outputs[0]).inputs[6].default_value = (0.62, 0.40, 0.32, 1.0)
    disc = C.new_mat("EYE_Disc", (0.93, 0.66, 0.38), 0.4, sss=0.4); mac = C.new_mat("EYE_Macula", (0.45, 0.14, 0.06), 0.4, sss=0.2)
    sheath = translucent("EYE_NerveSheath", (0.93, 0.88, 0.80), 0.42, rough=0.35); fibre, bead = nerve_mats()
    cut = math.radians(38)
    half_shell("EYE_Sclera", R - 0.0045, R, cut, scl, coll, o); half_shell("EYE_Choroid", R - 0.0062, R - 0.0045, cut, cho, coll, o)
    half_shell("EYE_Retina", R - 0.0085, R - 0.0062, cut, ret, coll, o)
    Rv = R - 0.0085 - 0.0004                                                                # vessels sit just proud of the retina surface
    def sph(th, ph, r=Rv): return V((r * math.sin(th) * math.cos(ph), r * math.sin(th) * math.sin(ph), r * math.cos(th)))
    th_d, ph_d = math.radians(8), math.pi                                                   # optic disc near the back pole, on the visible side (x<0)
    dpos = sph(th_d, ph_d, R - 0.0085 - 0.0002)
    d = C.sphere("EYE_DiscMesh", 0.0058, dpos + o, disc, coll, (1, 1, 0.16), 24, 12); d.rotation_euler = dpos.to_track_quat("Z", "Y").to_euler()
    mpos = sph(math.radians(26), ph_d, R - 0.0085 - 0.0002); m_ = C.sphere("EYE_MaculaMesh", 0.0055, mpos + o, mac, coll, (1.2, 1, 0.12), 24, 12); m_.rotation_euler = mpos.to_track_quat("Z", "Y").to_euler()
    # retinal vessel arcades: great-circle-ish walks away from the disc on the visible hemisphere, 3 branch levels
    def walk(th, ph, head, steps, step, wig, r0, depth=0):
        P = []; rad = []
        for s in range(steps):
            P.append(sph(th, ph)); rad.append(r0 * (1 - 0.55 * s / steps))
            th += step * math.cos(head) * 1.0; ph += step * math.sin(head) / max(0.25, math.sin(th)) ; head += wig * math.sin(s * 0.9 + rnd.random() * 6)
            th = min(max(th, 0.12), math.pi - 0.12); ph = min(max(ph, math.pi / 2 + 0.05), 3 * math.pi / 2 - 0.05)
            if depth < 2 and s in (steps // 3, 2 * steps // 3) and rnd.random() < 0.9:
                walk(th, ph, head + rnd.choice((-1, 1)) * rnd.uniform(0.5, 0.9), int(steps * 0.55), step * 0.8, wig * 1.2, r0 * 0.55, depth + 1)
        if len(P) > 3:
            idx = len([x for x in bpy.data.objects if x.name.startswith("EYE_RetVessel")])
            C.tube_obj(f"EYE_RetVessel_{idx:03d}", P, rad, vessel, 8, True, coll, None, o)
    heads = [math.radians(a) for a in (-70, -35, 130, 175, 215, 250)]
    for h in heads: walk(th_d + 0.02, ph_d, h, 26, 0.030, 0.10, 0.0016)
    # optic nerve: sheath, parallel fibres, central retinal artery/vein, and 3 signal fibres that start out on the retina
    n = 36; zs = [dpos.z - 0.001 - i * (0.30 / (n - 1)) for i in range(n)]
    cx = [dpos.x + 0.012 * math.sin(i * 0.22) for i in range(n)]
    npts = [(x, dpos.y + 0.006 * math.sin(i * 0.17), z) for i, (x, z) in enumerate(zip(cx, zs))]
    rn_ = 0.0105
    C.tube_obj("EYE_NerveSheath", npts, [rn_ * (1 + 0.04 * math.sin(i * 0.5)) for i in range(n)], sheath, 22, True, coll, None, o)
    for i in range(20):
        a = 2 * math.pi * i / 20; rr = 0.0048 * (0.6 + 0.4 * rnd.random())
        P = [(p[0] + rr * math.cos(a + k * 0.08), p[1] + rr * math.sin(a + k * 0.08), p[2]) for k, p in enumerate(npts)]
        C.tube_obj(f"EYE_NerveBundle_{i:02d}", P, 0.0011, fibre, 8, True, coll, None, o)
    C.tube_obj("EYE_CentralArtery", [(p[0] + 0.0012, p[1], p[2]) for p in npts], 0.0017, vessel, 10, True, coll, None, o)
    C.tube_obj("EYE_CentralVein", [(p[0] - 0.0016, p[1] + 0.0006, p[2]) for p in npts], 0.0020, C.new_mat("EYE_CentralVeinMat", (0.22, 0.10, 0.30), 0.3, coat=0.4), 10, True, coll, None, o)
    for i, (th0_, ph0_) in enumerate(((math.radians(58), math.radians(210)), (math.radians(50), math.radians(150)), (math.radians(70), math.radians(180)))):
        arc = [sph(C.lerp(th0_, th_d, t), C.lerp(ph0_, ph_d, t), R - 0.0085 + 0.0003 - 0.0008 * math.sin(t * 3)) for t in [k / 14 for k in range(15)]]
        offs = V((0.0016 * (i - 1), 0.0016 * (1 - i % 2), 0))
        down = [V(p) + offs * 0.5 for p in npts[1:]]; P = C.resample(arc + down, 3)
        ob = C.tube_obj(f"EYE_SignalFibre_{i}", P, 0.0012, fibre, 10, True, coll, None, o)
        bd = C.make_beads(f"BEAD_EYE_{i}", 7, 0.0020, bead, coll)                           # beads 0.0020 > fibre 0.0012 -> proud of the surface
        for b_ in bd: b_.location = o
    light(coll, "EYE_Key", o + V((0.30, -0.12, 0.16)), o + V((-0.02, 0, -0.04)), 34, (1.0, 0.88, 0.75), 0.18)
    light(coll, "EYE_Rim", o + V((0.12, 0.28, -0.06)), o + V((-0.02, 0, -0.06)), 14, (0.9, 0.7, 0.65), 0.15)
    light(coll, "EYE_NerveFill", o + V((0.25, -0.2, -0.28)), o + V((0, 0, -0.2)), 14, (1.0, 0.9, 0.8), 0.15)
    C.log("eye interior built")

# =====================================================================================  NECK (shot 7)
def build_neck():
    o = O["neck"]; coll = C.collection("INT_neck"); rnd = random.Random(31)
    art = tissue("NECK_Artery", (0.64, 0.11, 0.09), 0.28, sss=0.3, bump=None); artw = translucent("NECK_ArteryWall", (0.66, 0.14, 0.12), 0.88, rough=0.22)
    jug = translucent("NECK_Jugular", (0.28, 0.18, 0.42), 0.55); jb = blood("NECK_JugularBlood", rgb=(0.20, 0.03, 0.10)); ab = blood("NECK_ArteryBlood", rgb=(0.55, 0.03, 0.04))
    mus = tissue("NECK_Muscle", (0.40, 0.05, 0.045), 0.4, bump=(34, 0.08, 0.35)); fas = translucent("NECK_Fascia", (0.92, 0.84, 0.76), 0.5)
    tra = tissue("NECK_Trachea", (0.86, 0.72, 0.64), 0.32, sss=0.25, bump=None); fat = tissue("NECK_Fat", (0.95, 0.74, 0.30), 0.3, sss=0.5, bump=None)
    fibre, bead = nerve_mats(); vag = tissue("NECK_Vagus", (0.95, 0.88, 0.66), 0.35, sss=0.3, bump=None)
    zs = [-0.15 + i * 0.01 for i in range(32)]
    # common carotid -> sinus bulge -> internal carotid; external carotid branches off. Shape key 'Pulse' = systolic expansion (stage 04 keys it with the heartbeat)
    cc = [(-0.028, 0.0 + 0.002 * math.sin(z * 30), z) for z in zs if z <= 0.03]
    ic = [(-0.028 + 0.004 * (z - 0.03) / 0.12, 0.0, z) for z in [0.03 + i * 0.01 for i in range(1, 13)]]
    pts = cc + ic; zz = [p[2] for p in pts]
    sinus = lambda z: 0.55 * math.exp(-((z - 0.042) / 0.016) ** 2)
    base = [0.0046 * (1 + sinus(z)) for z in zz]; pulse = [r * (1.10 + 0.5 * sinus(z) * 0.5) for r, z in zip(base, zz)]
    C.tube_obj("NECK_Carotid", pts, base, artw, 20, True, coll, {"Pulse": pulse}, o)
    C.tube_obj("NECK_CarotidBlood", pts, [r * 0.85 for r in base], ab, 20, True, coll, {"Pulse": [r * 0.85 for r in pulse]}, o)
    ext = C.resample([(-0.028, 0.0, 0.03), (-0.030, -0.010, 0.050), (-0.034, -0.020, 0.075), (-0.040, -0.026, 0.100)], 6)
    C.tube_obj("NECK_ExternalCarotid", ext, [0.0034 - 0.0016 * i / (len(ext) - 1) for i in range(len(ext))], artw, 14, True, coll, None, o)
    jp = [(-0.047 + 0.002 * math.sin(z * 24), 0.002, z) for z in zs + [0.17, 0.18]]
    C.tube_obj("NECK_Jugular", jp, [0.0078] * len(jp), jug, 20, True, coll, None, o); C.tube_obj("NECK_JugularBlood", jp, [0.0066] * len(jp), jb, 20, True, coll, None, o)
    vp = [(-0.0375 + 0.0008 * math.sin(z * 31), 0.004, z) for z in zs + [0.17, 0.18]]
    C.tube_obj("NECK_Vagus", vp, [0.0017] * len(vp), vag, 12, True, coll, None, o)
    # sinus nerve (Hering): leaves the sinus wall and runs up/back. Beads travel UP inside it, proud of the surface.
    sn = C.resample([(-0.0275, 0.0035, 0.044), (-0.0300, 0.010, 0.058), (-0.0330, 0.012, 0.082), (-0.0365, 0.008, 0.105), (-0.0372, 0.005, 0.135)], 8)
    sno = C.tube_obj("NECK_SinusNerve", sn, 0.0014, fibre, 12, True, coll, None, o)
    bd = C.make_beads("BEAD_NECK", 8, 0.0021, bead, coll)
    for b in bd: b.location = o
    for i in range(14):                                                                                           # baroreceptor nerve endings: fine branches on the sinus wall
        z = rnd.uniform(0.032, 0.054); a = rnd.uniform(0, 2 * math.pi); p0 = V((-0.028 + 0.0052 * math.cos(a) * 0.5, 0.0052 * math.sin(a), z)); p1 = p0 + V((0.0035 * math.cos(a), 0.0035 * math.sin(a), 0.004 + 0.002 * rnd.random()))
        C.tube_obj(f"NECK_Ending_{i}", C.resample([p0, p1, V(sn[min(len(sn) - 1, 4)])], 3), 0.0004, fibre, 6, True, coll, None, o)
    # trachea (cartilage rings), muscle strap, fascia, fat
    tp = [(0.010, 0.040, z) for z in (-0.16, 0.19)]
    C.tube_obj("NECK_Trachea", tp, [0.021, 0.021], tra, 28, True, coll, None, o)
    for i in range(14): C.tube_obj(f"NECK_Ring_{i}", [(0.010, 0.040, -0.14 + i * 0.022), (0.010, 0.040, -0.136 + i * 0.022)], [0.0225, 0.0225], tra, 28, True, coll, None, o)
    n = 26; A, B = V((-0.075, -0.030, 0.19)), V((-0.050, -0.016, -0.16)); P = [A.lerp(B, i / (n - 1)) + V((0.002 * math.sin(i), 0, 0)) for i in range(n)]
    C.tube_obj("NECK_MuscleSCM", P, spindle(n, 0.026, 0.01), mus, 22, True, coll, None, o)
    C.tube_obj("NECK_MuscleDeep", [(-0.010, 0.075, 0.18), (-0.014, 0.072, -0.16)], [0.034, 0.034], mus, 22, True, coll, None, o)
    for i in range(18):
        a = V((rnd.uniform(-0.060, -0.040), rnd.uniform(-0.002, 0.010), rnd.uniform(-0.14, 0.17))); b = a + V((rnd.uniform(0.02, 0.05), rnd.uniform(0.0, 0.03), rnd.uniform(-0.02, 0.02)))
        C.tube_obj(f"NECK_Strand_{i}", C.resample([a, a.lerp(b, 0.5) + V((0, -0.003, -0.003)), b], 4), 0.0006, fas, 6, True, coll, None, o)
    for i in range(40):
        p = V((rnd.uniform(-0.062, -0.020), rnd.uniform(-0.008, 0.030), rnd.uniform(-0.14, 0.17)))
        if abs(p.x + 0.028) < 0.010 and abs(p.y) < 0.012: continue
        C.sphere(f"NECK_Fat_{i}", rnd.uniform(0.0025, 0.0065), p + o, fat, coll, (1, 1, 0.9), 12, 8)
    light(coll, "NECK_Key", o + V((-0.14, -0.16, 0.10)), o + V((-0.03, 0.0, 0.05)), 18, (1.0, 0.87, 0.74), 0.12)
    light(coll, "NECK_Rim", o + V((0.08, 0.14, 0.12)), o + V((-0.03, 0.0, 0.05)), 8, (0.75, 0.6, 0.65), 0.1)
    light(coll, "NECK_Low", o + V((-0.05, -0.14, -0.10)), o + V((-0.03, 0, 0.0)), 5, (1.0, 0.82, 0.7), 0.12)
    C.log("neck interior built")

def _converted_mesh(orig, before):
    """find the mesh object that bpy.ops.object.convert(target='MESH') produced from the metaball `orig`.
    Order: the original object if it is now a mesh -> the active object -> any new mesh object -> a mesh named like the original."""
    try:
        if orig.type == "MESH": return orig                                   # converted in place (name/identity unchanged)
    except ReferenceError: pass                                               # original was replaced and freed
    act = bpy.context.view_layer.objects.active
    if act is not None and act.type == "MESH": return act
    new = [o for o in bpy.data.objects if o.type == "MESH" and o not in before]
    if new: return new[0]
    named = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("HEART_Muscle")]
    if named: return named[0]
    C.die("metaball conversion produced no mesh object. Use a real model instead: WH3D_HEART_ASSET=/path/heart.glb")

# =====================================================================================  HEART (shot 8)
def build_heart():
    o = O["heart"]; coll = C.collection("INT_heart")
    myo = tissue("HEART_Myocardium", (0.33, 0.038, 0.038), 0.52, sss=0.25, coat=0.0, bump=(55, 0.35, 0.18)); nt = myo.node_tree; b = C.bsdf_of(myo)   # darker + less SSS: round-2 still read bubblegum-pink (tungtung fix round 3)
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sp.inputs[0])
    ns = nt.nodes.new("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 28; nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    zm = math_(nt, "MULTIPLY_ADD", sp.outputs["Z"], 16.0, -0.15); nz = math_(nt, "MULTIPLY", zm.outputs[0], ns.outputs["Fac"])
    cl = math_(nt, "MULTIPLY", nz.outputs[0], 1.4); cl.use_clamp = True
    C.mix_into_base(nt, b, (0.92, 0.72, 0.30), fac_socket=cl.outputs[0])                      # epicardial fat toward the base
    ves = tissue("HEART_Vessel", (0.55, 0.10, 0.09), 0.42, sss=0.3, coat=0.05, bump=None); veinm = tissue("HEART_Vein", (0.36, 0.11, 0.15), 0.42, sss=0.3, coat=0.05, bump=None)   # vein was purple plastic (0.30,0.14,0.30) -> deep venous red
    cor = tissue("HEART_Coronary", (0.62, 0.08, 0.07), 0.38, sss=0.2, coat=0.05, bump=None); fat = tissue("HEART_Fat", (0.95, 0.76, 0.34), 0.3, sss=0.55, bump=(90, 0.5, 0.2))
    root = bpy.data.objects.new("HEART_Root", None); root.location = o; C.link(root, coll)
    asset = os.environ.get("WH3D_HEART_ASSET")
    if asset:
        objs = import_asset(asset); r = fit_asset(objs, 0.13, o, os.environ.get("WH3D_ASSET_KEEP_MATERIALS") == "1", myo); r.parent = root; r.location = (0, 0, 0)
        C.log("heart: imported asset", asset)
    else:
        mb = bpy.data.metaballs.new("HeartMB"); mb.resolution = 0.0035; mb.threshold = 0.55; mb.render_resolution = 0.0035
        def el(co, size, st=2.0):
            e = mb.elements.new(type="ELLIPSOID"); e.co = co; e.radius = 1.0; e.size_x, e.size_y, e.size_z = size; e.stiffness = st
        # one tapered ventricle mass + a smaller atria slab, LOW stiffness so the elements blend into a
        # single heart silhouette instead of separate glossy balloons (tungtung fix)
        el((0.006, -0.004, -0.012), (0.040, 0.034, 0.052), 1.15); el((-0.016, -0.016, -0.006), (0.030, 0.024, 0.042), 1.15)   # ventricle mass + RV front
        el((0.020, -0.014, -0.034), (0.026, 0.023, 0.030), 1.15); el((0.030, -0.020, -0.048), (0.015, 0.013, 0.016), 1.15)   # toward the apex + apex tip
        el((0.000, 0.006, 0.026), (0.038, 0.028, 0.020), 1.15)                                                              # atria base slab
        el((-0.034, 0.002, 0.020), (0.018, 0.018, 0.022), 1.15); el((0.026, 0.024, 0.024), (0.017, 0.015, 0.016), 1.15)      # RA, LA
        mo = bpy.data.objects.new("HEART_Muscle", mb); C.link(mo, coll); C.update()
        for o_ in bpy.context.view_layer.objects: o_.select_set(False)
        bpy.context.view_layer.objects.active = mo; mo.select_set(True)
        before_ = set(bpy.data.objects)
        try: bpy.ops.object.convert(target="MESH")
        except Exception as e: C.die(f"metaball conversion failed ({e}). Use a real model instead: WH3D_HEART_ASSET=/path/heart.glb")
        mo = _converted_mesh(mo, before_)            # the converted object may be renamed, replaced, or the same object: capture it robustly
        mo.name = "HEART_Muscle"
        if mo.type != "MESH" or len(mo.data.vertices) < 300: C.die("procedural heart came out empty. Set WH3D_HEART_ASSET=/path/to/an/anatomical/heart.glb and re-run.")
        zs_ = [v.co.z for v in mo.data.vertices]; k = 0.112 / (max(zs_) - min(zs_)); mo.scale = (k, k, k); C.update()   # calibrate to a ~11 cm heart
        mo.data.shade_smooth(); mo.data.materials.append(myo); mo.parent = root
        tx = bpy.data.textures.new("HeartNoise", type="CLOUDS"); tx.noise_scale = 0.008; tx.noise_depth = 2
        dp = mo.modifiers.new("Organic", "DISPLACE"); dp.texture = tx; dp.strength = 0.0035; dp.mid_level = 0.5   # organic surface unevenness, ~+-1.5 mm
        ov = max(zs_) * k
        def tube(name, P, rad, mt, sides=16, res=6):
            P = C.resample(P, res)
            if hasattr(rad, "__len__"):
                # FIX (tungtung, 2026-11-30): the radius list was written for the ORIGINAL path
                # length, but P was just resampled to a different length. tube_obj builds faces
                # for len(P) rings while tube_verts zips to the shortest sequence, so a shorter
                # radius list produced faces pointing past the vertex array = corrupt mesh that
                # segfaulted Cycles/bmesh (HEART_Aorta/LAD/RCA/LCx). Interpolate radii onto P.
                m = len(rad); n = len(P)
                if m != n:
                    fixed = []
                    for i in range(n):
                        t = i * (m - 1) / max(1, n - 1); lo = int(t); hi = min(m - 1, lo + 1); fr = t - lo
                        fixed.append(rad[lo] * (1 - fr) + rad[hi] * fr)
                    rad = fixed
            ob = C.tube_obj(name, P, rad if hasattr(rad, "__len__") else [rad] * len(P), mt, sides, True, coll, None, (0, 0, 0)); ob.parent = root; return ob
        top = ov * 0.80
        # first point of every great vessel starts INSIDE the muscle so the vessel visibly emerges from
        # the heart instead of floating above it (tungtung fix)
        tube("HEART_Aorta", [(0.003, 0.002, top - 0.032), (0.003, -0.004, top + 0.020), (0.014, 0.002, top + 0.040), (0.036, 0.016, top + 0.030), (0.050, 0.028, top + 0.002), (0.052, 0.034, top - 0.035), (0.054, 0.040, top - 0.088)], [0.0128, 0.0120, 0.0115, 0.0112, 0.0110, 0.0108, 0.0104], ves, 20, 7)   # descending limb extended to the diaphragm: round-2 still ended mid-air (tungtung fix round 3)
        tube("HEART_PulmonaryTrunk", [(0.004, -0.022, top - 0.032), (0.006, -0.026, top + 0.010), (-0.006, -0.012, top + 0.032), (-0.030, 0.002, top + 0.036)], 0.0105, ves, 18, 6)
        tube("HEART_SVC", [(-0.040, 0.004, top - 0.032), (-0.040, 0.006, top + 0.050)], 0.0100, veinm, 18, 4)
        tube("HEART_IVC", [(-0.036, 0.012, -ov * 0.30), (-0.036, 0.014, -ov * 0.95)], 0.0105, veinm, 18, 4)
        # coronary arteries: points projected onto the muscle surface, lifted 1.4 mm so they lie ON the heart
        def onsurf(p):
            ok, loc, nrm, _ = mo.closest_point_on_mesh(mo.matrix_world.inverted() @ Vector(p))
            return (mo.matrix_world @ loc) + (mo.matrix_world.to_3x3() @ nrm).normalized() * 0.0016
        C.update()
        for nm, path in (("LAD", [(0.010, -0.026, top - 0.012), (0.016, -0.030, top * 0.35), (0.018, -0.030, -ov * 0.2), (0.016, -0.024, -ov * 0.65), (0.012, -0.014, -ov * 0.93)]),
                         ("RCA", [(-0.006, -0.018, top - 0.012), (-0.030, -0.024, top * 0.45), (-0.050, -0.006, top * 0.10), (-0.048, 0.016, -ov * 0.15), (-0.030, 0.026, -ov * 0.55)]),
                         ("LCx", [(0.012, -0.012, top - 0.012), (0.036, -0.008, top * 0.40), (0.046, 0.014, top * 0.10), (0.036, 0.032, -ov * 0.15)])):
            P = [onsurf(p) for p in path]; tube("HEART_" + nm, P, [0.0030 - 0.0014 * i / (len(P) - 1) for i in range(len(P))], cor, 10, 6)
            tube("HEART_Fat_" + nm, [p + V((0, 0, 0)) for p in P], 0.0052, fat, 12, 6)
        for i, (a, bb) in enumerate((((0.026, -0.026, -ov * 0.10), (0.026, -0.030, -ov * 0.55)), ((-0.020, -0.028, -ov * 0.10), (-0.016, -0.030, -ov * 0.55)))):
            tube(f"HEART_Branch_{i}", [onsurf(a), onsurf(V(a).lerp(V(bb), 0.5) + V((0.008 * (1 if i == 0 else -1), 0, 0))), onsurf(bb)], 0.0016, cor, 8, 5)
    # ---- chest cavity (tungtung fix, user order): the heart sits INSIDE a chest — lungs either side,
    # ribs arcing around the back, diaphragm below, dark tissue shell instead of the grey void.
    # NOT parented to HEART_Root: stage 04 pulses the root for the heartbeat and the chest must stay still.
    lungm = tissue("HEART_Lung", (0.30, 0.105, 0.10), 0.62, sss=0.3, coat=0.0, bump=(90, 0.5, 0.25))
    ribm = tissue("HEART_Rib", (0.78, 0.72, 0.64), 0.55, sss=0.15, coat=0.0, bump=None)
    diaph = tissue("HEART_Diaphragm", (0.34, 0.08, 0.07), 0.5, sss=0.35, coat=0.05, bump=None)
    cavm = tissue("HEART_Cavity", (0.15, 0.03, 0.03), 0.9, sss=0.1, coat=0.0, bump=None)
    C.sphere("HEART_Lung_L", 1.0, o + V((0.134, 0.036, 0.002)), lungm, coll, scale=(0.070, 0.082, 0.112))   # nudged out/back: round-2 still showed a lung lump poking through the SVC (tungtung fix round 3)
    C.sphere("HEART_Lung_R", 1.0, o + V((-0.134, 0.036, 0.002)), lungm, coll, scale=(0.070, 0.082, 0.112))
    C.sphere("HEART_Diaphragm", 1.0, o + V((0, 0.008, -0.108)), diaph, coll, scale=(0.175, 0.145, 0.055))
    C.sphere("HEART_Cavity", 1.0, o + V((0, 0.01, 0.0)), cavm, coll, scale=(0.42, 0.40, 0.38))
    for i, zi in enumerate((-0.050, -0.020, 0.010, 0.040, 0.068)):
        rx, ry = 0.105 + 0.004 * i, 0.095 + 0.003 * i
        pts = []
        for a_deg in range(195, -16, -15):
            a = math.radians(a_deg)
            pts.append(o + V((rx * math.cos(a), 0.012 + ry * math.sin(a), zi)))
        C.tube_obj(f"HEART_Rib_{i}", pts, 0.0055, ribm, 10, True, coll, None, (0, 0, 0))
    C.log("chest cavity built (lungs, ribs, diaphragm, shell)")
    light(coll, "HEART_Key", o + V((-0.22, -0.26, 0.22)), o, 26, (1.0, 0.86, 0.72), 0.18)
    light(coll, "HEART_Rim", o + V((0.26, 0.20, 0.16)), o, 16, (0.85, 0.45, 0.45), 0.15)
    light(coll, "HEART_Fill", o + V((0.0, -0.30, -0.18)), o, 8, (1.0, 0.85, 0.8), 0.2)
    C.log("heart interior built")

# =====================================================================================
def main():
    C.open_blend(C.build_path("02_set.blend"))
    for fn in (build_leg, build_brain, build_eye, build_neck, build_heart):
        C.log("building", fn.__name__); fn()
    # FIX ROUND 3 (tungtung): round-2 stills STILL read as glossy candy — the coat/roughness clamp
    # was not enough under the interior lights. Now also: darken every interior base colour x0.68
    # (unlinked sockets only), cap subsurface glow at 0.25, and make translucent walls nearly
    # opaque (alpha >= 0.85) so backlight stops washing them pale. EYE_ included this time.
    n_clamped = 0
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        if m.name.split("_")[0] not in ("LEG", "NECK", "HEART", "BRAIN", "EYE"): continue
        for _, b in C.find_principled(m.node_tree):
            bc = b.inputs["Base Color"]
            if not bc.links:
                c = bc.default_value; bc.default_value = (c[0] * 0.68, c[1] * 0.68, c[2] * 0.68, c[3])
            if "Coat Weight" in b.inputs: b.inputs["Coat Weight"].default_value = min(b.inputs["Coat Weight"].default_value, 0.05)
            if "Subsurface Weight" in b.inputs: b.inputs["Subsurface Weight"].default_value = min(b.inputs["Subsurface Weight"].default_value, 0.25)
            a = b.inputs["Alpha"].default_value
            if 0.0 < a < 1.0: b.inputs["Alpha"].default_value = max(a, 0.85)
            b.inputs["Roughness"].default_value = max(b.inputs["Roughness"].default_value, 0.52); n_clamped += 1
    C.log("interior material clamp v2 applied to", n_clamped, "shaders")
    C.setup_scene(); C.probe()
    n_obj = sum(1 for o in bpy.data.objects if o.name.startswith(("LEG_", "BRAIN_", "EYE_", "NECK_", "HEART_")))
    C.log("interior objects:", n_obj)
    C.save(C.build_path("03_anatomy.blend"))
    print("ANATOMY OK")

C.stage("03 real-anatomy interiors", main)
