import bpy, sys
argv = sys.argv[sys.argv.index("--")+1:]
frame, camname, keep, out = int(argv[0]), argv[1], argv[2], argv[3]
sc = bpy.context.scene
for cn in ("INT_leg","INT_brain","INT_eye","INT_neck","INT_heart"):
    if cn in bpy.data.collections: bpy.data.collections[cn].hide_render = (cn != keep)
sc.camera = bpy.data.objects[camname]
sc.frame_set(frame)
sc.render.resolution_percentage = 40
sc.cycles.samples = 6
sc.cycles.use_denoising = False
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("TESTRENDER_OK", out, flush=True)
