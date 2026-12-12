"""Add iron shoes beneath the two Night Wagon ramps without changing their tread."""
import os
from pathlib import Path
import bpy
import bmesh

root = Path(os.environ["LEAF_RAIL_WAGON_BUILD_DIR"])
scene = bpy.context.scene
collection = next(c for c in scene.collection.children
                  if any(o.name.startswith("Worn iron toe") for o in c.objects))
toe = next(o for o in collection.objects if o.name.startswith("Worn iron toe"))
steel = toe.data.materials[0]

# Profiles: longitudinal position, inner/outer edge, tread-side elevation,
# and depth. The narrow upper seam is under the existing iron toe. The
# wider bottom lands on the original rail or tie, spanning different gauges.
profiles = [
    (-4.840, .733, 1.135, -.012, .075),
    (-4.765, .709, 1.148, .005, .133),
    (-4.550, .705, 1.105, .039, .179),
    (-4.325, .726, .944, .090, .113),
    (-4.180, .731, .822, .118, .025),
]
for label, side in (("left", -1), ("right", 1)):
    verts = []
    faces = []
    for y, inner, outer, z, depth in profiles:
        upper_out = min(outer, .815)
        verts.extend([(side * inner, y, z), (side * upper_out, y, z),
                      (side * outer, y, z-depth), (side * inner, y, z-depth)])
    faces.append((3, 2, 1, 0))
    for base in range(0, len(verts)-4, 4):
        for i in range(4):
            j = (i+1) % 4
            faces.append((base+i, base+j, base+j+4, base+i+4))
    faces.append(tuple(range(len(verts)-4, len(verts))))
    mesh = bpy.data.meshes.new("Rail landing shoe " + label)
    mesh.from_pydata(verts, [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    uv = mesh.uv_layers.new()
    for poly in mesh.polygons:
        for i in poly.loop_indices:
            x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
            uv.data[i].uv = ((y+4.84)*1.1, abs(x)+z*.55)
    obj = bpy.data.objects.new(mesh.name, mesh)
    mesh.materials.append(steel)
    collection.objects.link(obj)
    bevel = obj.modifiers.new("Dressed casting edges", "BEVEL")
    bevel.width = .003
    bevel.segments = 2
    bevel.limit_method = "ANGLE"
    bpy.context.view_layer.update()

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(root / "NightWagon.blend"), compress=True)
