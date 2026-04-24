#!/usr/bin/env python
# Generated SALOME script — two-disk friction turbine fluid domain.
#
# Geometry (all lengths in metres, origin at bottom-centre of housing,
# +Z = axial):
#   housing cylinder:  r < R_h, 0 <= z <= H
#   bottom disk solid: r < R,   0 <= z <= t_d
#   top disk solid:    r_i < r < R, t_d + g <= z <= H = 2*t_d + g
#   fluid domain = housing - bottom_disk - top_disk  (single connected region)
#
# The fluid domain is three connected chunks: the disk-gap slab, an outer
# annular sleeve between disk rims and housing wall, and a column through
# the top disk hole.

import sys

import salome
salome.salome_init()

import GEOM
from salome.geom import geomBuilder
import SMESH
from salome.smesh import smeshBuilder

geompy = geomBuilder.New()
smesh = smeshBuilder.New()

# ----- Parameters (injected by Jinja) -----
R         = 0.1
t_d       = 0.003
g         = 0.002
r_i       = 0.015
wall_gap  = 0.01
max_sz    = 0.003
min_sz    = 0.0005
fineness  = 3
output    = r"C:/Users/Dominic/Documents/disk-flow/out/smoke/mesh.med"

R_h = R + wall_gap
H   = 2.0 * t_d + g

# ----- Geometry -----
O  = geompy.MakeVertex(0.0, 0.0, 0.0)
OZ = geompy.MakeVectorDXDYDZ(0.0, 0.0, 1.0)

housing = geompy.MakeCylinder(O, OZ, R_h, H)
bottom_disk = geompy.MakeCylinder(O, OZ, R, t_d)

top_origin = geompy.MakeVertex(0.0, 0.0, t_d + g)
top_outer = geompy.MakeCylinder(top_origin, OZ, R, t_d)
top_hole  = geompy.MakeCylinder(top_origin, OZ, r_i, t_d)
top_disk  = geompy.MakeCut(top_outer, top_hole)

fluid = geompy.MakeCut(housing, bottom_disk)
fluid = geompy.MakeCut(fluid, top_disk)
geompy.addToStudy(fluid, "fluid_domain")

# ----- Face classification -----
# Classify each face of the fluid solid by its centroid (and implicit
# normal) and assign it to a named geom group.

TOL_R = max(1e-7, 1e-4 * R_h)
TOL_Z = max(1e-7, 1e-4 * H)

z_bot  = 0.0
z_mid0 = t_d           # top face of bottom disk
z_mid1 = t_d + g       # bottom face of top disk
z_top  = H             # top face of top disk / housing top

GROUP_NAMES = [
    "inlet",
    "outlet",
    "housing_top",
    "housing_bottom",
    "disk_bottom_face",
    "disk_top_face",
    "disk_top_hole",
    "disk_bottom_rim",
    "disk_top_rim",
]
groups = {name: [] for name in GROUP_NAMES}


def _centroid(face):
    return geompy.PointCoordinates(geompy.MakeCDG(face))


def _classify(face):
    x, y, z = _centroid(face)
    rc = (x * x + y * y) ** 0.5

    if abs(z - z_top) < TOL_Z:
        if rc < r_i - TOL_R:
            return "inlet"
        if rc > R + TOL_R:
            return "housing_top"
        return None  # interior to top-disk top face, not a fluid face

    if abs(z - z_bot) < TOL_Z:
        if rc > R + TOL_R:
            return "housing_bottom"
        return None

    if abs(z - z_mid0) < TOL_Z:
        if rc < R + TOL_R:
            return "disk_bottom_face"
        return None

    if abs(z - z_mid1) < TOL_Z:
        if r_i - TOL_R < rc < R + TOL_R:
            return "disk_top_face"
        return None

    if abs(rc - R_h) < TOL_R:
        return "outlet"
    if abs(rc - r_i) < TOL_R and z > z_mid1 - TOL_Z:
        return "disk_top_hole"
    if abs(rc - R) < TOL_R:
        if z < z_mid0 + TOL_Z:
            return "disk_bottom_rim"
        if z > z_mid1 - TOL_Z:
            return "disk_top_rim"
    return None


all_faces = geompy.SubShapeAll(fluid, geompy.ShapeType["FACE"])
for f in all_faces:
    key = _classify(f)
    if key is not None:
        groups[key].append(f)

face_group_objs = {}
for name, faces_list in groups.items():
    if not faces_list:
        continue
    grp = geompy.CreateGroup(fluid, geompy.ShapeType["FACE"])
    ids = [geompy.GetSubShapeID(fluid, f) for f in faces_list]
    geompy.UnionIDs(grp, ids)
    geompy.addToStudyInFather(fluid, grp, name)
    face_group_objs[name] = grp

missing = [name for name in GROUP_NAMES if name not in face_group_objs]
if missing:
    sys.stderr.write("WARNING: no faces classified into: " + ", ".join(missing) + "\n")

# ----- Mesh (NETGEN 1D-2D-3D tets) -----
mesh = smesh.Mesh(fluid, "friction_turbine_mesh")
algo = mesh.Tetrahedron(algo=smeshBuilder.NETGEN_1D2D3D)
params = algo.Parameters()
params.SetMaxSize(max_sz)
params.SetMinSize(min_sz)
params.SetFineness(fineness)
params.SetSecondOrder(False)
params.SetOptimize(True)

ok = mesh.Compute()
if not ok:
    sys.stderr.write("SMESH Compute() failed\n")
    sys.exit(1)

for name, grp in face_group_objs.items():
    mesh.GroupOnGeom(grp, name, SMESH.FACE)

# ----- Export -----
mesh.ExportMED(output, 0)

info = mesh.GetMeshInfo()
nodes = info.get(SMESH.Entity_Node, 0)
tets  = info.get(SMESH.Entity_Tetra, 0)
print("OK: wrote {path}  nodes={n}  tets={t}".format(path=output, n=nodes, t=tets))
sys.exit(0)