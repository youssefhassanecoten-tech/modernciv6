"""Headless Blender test: import a FreeCAD STL and export a Civ VI .fgx via Civ6ModelTool."""
import os
import sys
import bpy

ROOT = r"C:\Users\yousef\Game dev\civ6 x broken arrow"
STL = os.path.join(ROOT, "build", "cad", "himars.stl")
PROJ = os.path.join(ROOT, "build", "civ6_export", "HIMARS_Test")
os.makedirs(os.path.join(PROJ, "Assets"), exist_ok=True)
os.makedirs(os.path.join(PROJ, "Geometries"), exist_ok=True)

bpy.ops.preferences.addon_enable(module="CivModelTool")
# clear default scene objects
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
# import STL
bpy.ops.wm.stl_import(filepath=STL)
mesh = bpy.context.active_object
mesh.name = "HIMARS_Geo_Mesh"
print("IMPORTED", mesh.name, "verts", len(mesh.data.vertices), "polys", len(mesh.data.polygons))
# material
mat = bpy.data.materials.new("HIMARS_Mat")
mat.use_nodes = True
mesh.data.materials.clear()
mesh.data.materials.append(mat)
# UV unwrap
bpy.context.view_layer.objects.active = mesh
mesh.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
try:
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
except Exception as e:
    print("UV smart_project failed:", e)
    bpy.ops.uv.cube_project(cube_size=1.0)
bpy.ops.object.mode_set(mode="OBJECT")
print("UV layers", [l.name for l in mesh.data.uv_layers])
# armature
bpy.ops.object.armature_add(enter_editmode=True, location=(0, 0, 0))
arm = bpy.context.active_object
arm.name = "HIMARS_Rig"
eb = arm.data.edit_bones[0]
eb.name = "Root"
bpy.ops.object.mode_set(mode="OBJECT")
mesh.parent = arm
mod = mesh.modifiers.new("Armature", "ARMATURE")
mod.object = arm
# CMT export settings
data = bpy.context.scene.CMT.ExporterSettings
data.ProjectPath = PROJ
data.UVCount = 1
data.IsTriangulation = True
data.IsExportModel = True
data.IsExportAnimation = False
data.IsGenerateRef = False
data.IsExportAst = False
data.IsExportMaterial = False
data.IsExportArtdef = False
g = data.GeoList.add()
g.FileName = "HIMARS_Geo"
g.Class = "Unit"
gs = g.Geometries.add()
gs.value = mesh
print("GEO READY", g.FileName, g.Class, [p.identifier for p in g.bl_rna.properties])
res = bpy.ops.cmt.exporter_ot_export()
print("EXPORT RESULT", res)
for dp, dn, fns in os.walk(PROJ):
    for fn in fns:
        p = os.path.join(dp, fn)
        print("OUT", os.path.relpath(p, PROJ), os.path.getsize(p))
