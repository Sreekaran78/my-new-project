"""How this folder's answer key was made. grade.py never runs this script: it only reads the STEP
files it wrote, one reference solid for each size in the family table, named <part number>.step.

Each solid is built here by constructive solid geometry with plain OpenCascade calls: boxes for
the legs, a quarter of a tube for the bend, cutters for the corner radii and cylinders for the
holes. That's a different route from the reference solution's FreeCAD outline, extrusion and
fillets, so a mistake in either one shows up as a failed oracle run instead of being copied into
both. In your own task, make the answer key however suits you, such as exporting STEP from your
own CAD model, as long as it doesn't share code with solution/.

To write the STEP files again, from the top of the task folder:
  docker build -t cad-grader tests
  docker run --rm -v "$PWD/tests:/tests" -w /tests cad-grader python3 reference/make_reference.py
"""

from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from OCP.IFSelect import IFSelect_RetDone
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Writer
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer

HERE = Path(__file__).resolve().parent

# The rows of environment/data/family_table.csv: part number, A, B, W, T and bolt size.
SIZES = [
    ("BRK-101", 40.0, 50.0, 40.0, 3.0, "M5"),
    ("BRK-102", 60.0, 45.0, 90.0, 4.0, "M6"),
    ("BRK-103", 70.0, 80.0, 150.0, 5.0, "M8"),
]
# ES-114 Table 1: clearance hole diameters, ISO 273 medium series.
CLEARANCE = {"M4": 4.5, "M5": 5.5, "M6": 6.6, "M8": 9.0}
MAX_SPACING = 50.0

X_AXIS, Y_AXIS, Z_AXIS = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def box(corner, opposite):
    return BRepPrimAPI_MakeBox(gp_Pnt(*corner), gp_Pnt(*opposite)).Shape()


def cylinder(base, axis, radius, length):
    return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*base), gp_Dir(*axis)), radius, length).Shape()


def boolean(operation, a, b):
    result = operation(a, b)
    if not result.IsDone():
        raise RuntimeError(f"{operation.__name__} failed")
    return result.Shape()


def hole_ys(width, diameter):
    """ES-114 section 3, read literally: the fewest holes, at least 2, spaced 50 or less."""
    edge = 2 * diameter
    count = 2
    while (width - 2 * edge) / (count - 1) > MAX_SPACING:
        count += 1
    spacing = (width - 2 * edge) / (count - 1)
    return [edge + i * spacing for i in range(count)]


def bracket(a, b, w, t, d):
    r = 2 * t  # ES-114 section 4: corner radius

    # 1. The section: the flats of both legs, joined by a quarter of a tube, inside radius T and
    #    outside radius 2T, about the line x = 2T, z = 2T.
    leg_a = box((2 * t, 0, 0), (a, w, t))
    leg_b = box((0, 0, 2 * t), (t, w, b))
    tube = boolean(
        BRepAlgoAPI_Cut,
        cylinder((2 * t, 0, 2 * t), Y_AXIS, 2 * t, w),
        cylinder((2 * t, -1, 2 * t), Y_AXIS, t, w + 2),
    )
    bend = boolean(BRepAlgoAPI_Common, tube, box((0, 0, 0), (2 * t, w, 2 * t)))
    solid = boolean(BRepAlgoAPI_Fuse, boolean(BRepAlgoAPI_Fuse, leg_a, bend), leg_b)

    # 2. The corner radii: at each free corner, cut away what lies outside a cylinder of radius
    #    2T, through the leg's thickness.
    cutters = [
        # Leg A, where x = A meets y = 0 and y = W, axis along Z.
        (box((a - r, -1, -1), (a + 1, r, t + 1)), cylinder((a - r, r, -1), Z_AXIS, r, t + 2)),
        (box((a - r, w - r, -1), (a + 1, w + 1, t + 1)), cylinder((a - r, w - r, -1), Z_AXIS, r, t + 2)),
        # Leg B, where z = B meets y = 0 and y = W, axis along X.
        (box((-1, -1, b - r), (t + 1, r, b + 1)), cylinder((-1, r, b - r), X_AXIS, r, t + 2)),
        (box((-1, w - r, b - r), (t + 1, w + 1, b + 1)), cylinder((-1, w - r, b - r), X_AXIS, r, t + 2)),
    ]
    for corner, keep in cutters:
        solid = boolean(BRepAlgoAPI_Cut, solid, boolean(BRepAlgoAPI_Cut, corner, keep))

    # 3. The holes: one row in each leg, mid-flat, at the same y positions.
    x_holes = (a + 2 * t) / 2
    z_holes = (b + 2 * t) / 2
    for y in hole_ys(w, d):
        solid = boolean(BRepAlgoAPI_Cut, solid, cylinder((x_holes, y, -1), Z_AXIS, d / 2, t + 2))
        solid = boolean(BRepAlgoAPI_Cut, solid, cylinder((-1, y, z_holes), X_AXIS, d / 2, t + 2))

    # 4. Merge the faces the fuses left split where the flats meet the bend.
    unify = ShapeUpgrade_UnifySameDomain(solid, True, True, False)
    unify.Build()
    solids = []
    explorer = TopExp_Explorer(unify.Shape(), TopAbs_SOLID)
    while explorer.More():
        solids.append(explorer.Current())
        explorer.Next()
    if len(solids) != 1:
        raise RuntimeError(f"expected one solid, got {len(solids)}")
    return solids[0]


def main():
    # STEPControl_Writer writes millimetres, OpenCascade's default unit, as the standard asks.
    for part, a, b, w, t, bolt in SIZES:
        d = CLEARANCE[bolt]
        solid = bracket(a, b, w, t, d)
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(solid, props)
        writer = STEPControl_Writer()
        writer.Transfer(solid, STEPControl_AsIs)
        if writer.Write(str(HERE / f"{part}.step")) != IFSelect_RetDone:
            raise RuntimeError(f"couldn't write {part}.step")
        ys = ", ".join(f"{y:g}" for y in hole_ys(w, d))
        print(f"{part}: volume {props.Mass():.4f} mm^3, D {d}, holes at y = {ys}")


if __name__ == "__main__":
    main()
