"""Headless Blender export test #2: HIMARS model + material + .ast reference via Civ6ModelTool."""
import os
import bpy

ROOT = r"C:\Users\yousef\Game dev\civ6 x broken arrow"
STL = os.path.join(ROOT, "build", "cad", "himars.stl")
TEX = os.path.join(ROOT, "build", "cad", "textures", "himars_basecolor.png")
PROJ = os.path.join(ROOT, "build", "civ6_export", "HIMARS_Test")
for d in ("Assets", "Geometries", "Animations", "Materials", "Textures", "ArtDefs"):
    os.makedirs(os.path.join(PROJ, d), exist_ok=True)

bpy.ops.preferences.addon_enable(module="CivModelTool")
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.stl_import(filepath=STL)
mesh = bpy.context.active_object
mesh.name = "HIMARS_Geo_Mesh"
# material with basecolor texture
mat = bpy.data.materials.new("HIMARS_Mat")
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
# UV
bpy.context.view_layer.objects.active = mesh
mesh.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
# armature
bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
arm = bpy.context.active_object
arm.name = "HIMARS_Rig"
arm.data.edit_bones[0].name = "Root"
bpy.ops.object.mode_set(mode="OBJECT")
mesh.parent = arm
mod = mesh.modifiers.new("Armature", "ARMATURE")
mod.object = arm

data = bpy.context.scene.CMT.ExporterSettings
data.ProjectPath = PROJ
data.UVCount = 1
data.IsTriangulation = True
data.IsExportModel = True
data.IsExportMaterial = True
data.IsExportAst = True
data.IsGenerateRef = True
data.IsExportAnimation = False
data.IsExportArtdef = False
g = data.GeoList.add()
g.FileName = "HIMARS_Geo"
g.Class = "Unit"
g.Geometries.add().value = mesh
# material
m = data.MaterialList.add()
m.FileName = "HIMARS_Mat"
print("MAT CLASS", m.Class)
print("MAT SLOTS", [t.text for t in m.Textures])
for t in m.Textures:
    if t.text == "BaseColor":
        try:
            t.value = img.name
            t.Channel = "BaseColor"
        except Exception as e:
            print("tex assign err", e)
# ast
a = data.AstList.add()
a.FileName = "HIMARS_Ast"
a.Class = "Unit"
a.DSG = "Standard_Biped"
print("AST SLOTS", [x.text for x in a.Animations])
gs = a.Geometries.add()
try:
    gs.value = "HIMARS_Geo"
except Exception as e:
    print("ast geo assign err", e)
res = bpy.ops.cmt.exporter_ot_export()
print("EXPORT RESULT", res)
for dp, dn, fns in os.walk(PROJ):
    for fn in fns:
        p = os.path.join(dp, fn)
        print("OUT", os.path.relpath(p, PROJ), os.path.getsize(p))
