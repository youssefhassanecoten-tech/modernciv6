"""Generic headless Blender unit exporter (FreeCAD STL -> Civ VI .fgx/.ast/.mtl/.dds + IDLE/RUN/DEATH).
Usage: blender --background --python tools\\cad\\blender_export_unit.py -- <name> <texture_file> <ClassPrefix>
Example: ... -- mbt mbt_basecolor.png MBT
"""
import os
import sys
import bpy

ROOT = r"C:\Users\yousef\Game dev\civ6 x broken arrow"
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["himars", "himars_basecolor.png", "HIMARS"]
NAME, TEXNAME, PREFIX = args[0], args[1], args[2]
STL = os.path.join(ROOT, "build", "cad", NAME + ".stl")
TEX = os.path.join(ROOT, "build", "cad", "textures", TEXNAME)
PROJ = os.path.join(ROOT, "build", "civ6_export", PREFIX + "_Test")
for d in ("Assets", "Geometries", "Animations", "Materials", "Textures", "ArtDefs"):
    os.makedirs(os.path.join(PROJ, d), exist_ok=True)

bpy.ops.preferences.addon_enable(module="CivModelTool")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.stl_import(filepath=STL)
mesh = bpy.context.active_object
mesh.name = PREFIX + "_Geo_Mesh"
mat = bpy.data.materials.new(PREFIX + "_Mat")
mat.use_nodes = True
nt = mat.node_tree
bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
img = bpy.data.images.load(TEX)
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
if bsdf is not None:
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
mesh.data.materials.clear()
mesh.data.materials.append(mat)
bpy.context.view_layer.objects.active = mesh
mesh.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
arm = bpy.context.active_object
arm.name = PREFIX + "_Rig"
arm.data.edit_bones[0].name = "Root"
bpy.ops.object.mode_set(mode="OBJECT")
mesh.parent = arm
mod = mesh.modifiers.new("Armature", "ARMATURE")
mod.object = arm

arm.animation_data_create()
pb = arm.pose.bones["Root"]
pb.rotation_mode = "XYZ"


def make_action(name, keys):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    for frame, loc, rot in keys:
        pb.location = loc
        pb.rotation_euler = rot
        pb.keyframe_insert("location", frame=frame)
        pb.keyframe_insert("rotation_euler", frame=frame)
    try:
        if arm.animation_data.action_slot is None and len(act.slots):
            arm.animation_data.action_slot = act.slots[0]
    except Exception as e:
        print("action slot note:", e)
    return act


lower = PREFIX.lower() + "_ast"
idle = make_action(lower + "_idle_a", [(1, (0, 0, 0), (0, 0, 0)), (24, (0, 0, 0.015), (0, 0, 0)), (48, (0, 0, 0), (0, 0, 0))])
run = make_action(lower + "_run_a", [(1, (0, 0, 0), (0, 0, 0)), (7, (0, 0, 0.05), (0, 0, 0)), (14, (0, 0, -0.02), (0, 0, 0)), (21, (0, 0, 0.05), (0, 0, 0)), (28, (0, 0, 0), (0, 0, 0))])
death = make_action(lower + "_death_a", [(1, (0, 0, 0), (0, 0, 0)), (30, (0, 0, -0.45), (0.0, 0.55, 0.0))])
arm.animation_data.action = None

data = bpy.context.scene.CMT.ExporterSettings
data.ProjectPath = PROJ
data.UVCount = 1
data.IsTriangulation = True
data.IsExportModel = True
data.IsExportMaterial = True
data.IsExportAnimation = True
data.IsExportAst = True
data.IsGenerateRef = True
data.IsExportArtdef = False
g = data.GeoList.add()
g.FileName = PREFIX + "_Geo"
g.Class = "Unit"
g.Geometries.add().value = mesh
m = data.MaterialList.add()
m.FileName = PREFIX + "_Mat"
for t in m.Textures:
    if t.text == "BaseColor":
        t.value = img.name
        t.Channel = "BaseColor"
for act in (idle, run, death):
    an = data.AnimationList.add()
    an.value = act
    an.Class = "Unit"
a = data.AstList.add()
a.FileName = PREFIX + "_Ast"
a.Class = "Unit"
a.DSG = "Standard_Biped"
a.Geometries.add().value = PREFIX + "_Geo"
for slot in a.Animations:
    for act in (idle, run, death):
        if slot.text.lower() in act.name.lower():
            slot.value = act
res = bpy.ops.cmt.exporter_ot_export()
print("EXPORT", PREFIX, res)
for fn in sorted(os.listdir(os.path.join(PROJ, "Geometries"))):
    print("  GEO", fn, os.path.getsize(os.path.join(PROJ, "Geometries", fn)))
for fn in sorted(os.listdir(os.path.join(PROJ, "Animations"))):
    print("  ANM", fn, os.path.getsize(os.path.join(PROJ, "Animations", fn)))
