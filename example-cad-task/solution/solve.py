# The reference solution: solution/solve.sh runs it. It builds one parametric bracket model from
# the rules in ES-114, makes every size in /home/agent/data/family_table.csv with it, and writes
# each solid to /home/agent/output/<part number>.step, as the instructions ask. It models with
# FreeCAD's Part workbench, which python3 imports directly in this sandbox.

# FreeCAD comes first: importing it runs FreeCAD's startup code in this script's namespace, which
# deletes most of the names imported before it.
import FreeCAD
import Part

import csv
import math
from pathlib import Path

FAMILY_TABLE = Path("/home/agent/data/family_table.csv")
OUTPUT_DIR = Path("/home/agent/output")

# ES-114 Table 1: clearance hole diameter for each bolt size (ISO 273, medium series).
CLEARANCE_MM = {"M4": 4.5, "M5": 5.5, "M6": 6.6, "M8": 9.0}
MAX_SPACING_MM = 50.0

X = FreeCAD.Vector(1, 0, 0)
Z = FreeCAD.Vector(0, 0, 1)
TOL_MM = 1e-6  # how close two coordinates must be to count as the same, when picking edges


def hole_positions(width, diameter):
    """ES-114 section 3: first and last holes 2D from the ends, the rest evenly between them."""
    edge = 2 * diameter
    count = max(2, math.ceil((width - 2 * edge) / MAX_SPACING_MM) + 1)
    spacing = (width - 2 * edge) / (count - 1)
    return [edge + i * spacing for i in range(count)]


def straight_edges(shape, axis, at):
    """The straight edges of shape that run along axis, with both ends at points where at(point)."""
    found = []
    for edge in shape.Edges:
        if edge.Curve.TypeId != "Part::GeomLine":
            continue
        start, end = (vertex.Point for vertex in edge.Vertexes)
        if (end - start).cross(axis).Length < TOL_MM and at(start) and at(end):
            found.append(edge)
    return found


def bracket(a, b, w, t, d):
    """One bracket, from its driving dimensions: every other feature is derived from them."""
    k = 1 - math.sqrt(0.5)  # where the middle of a 90 degree arc sits, as a fraction of its radius

    def xz(x, z):
        return FreeCAD.Vector(x, 0, z)

    # 1. The L section in the XZ plane, with the heel bent at inside radius T and outside radius 2T
    #    about the point (2T, 2T). Part.Arc is the arc through three points.
    outline = [
        Part.LineSegment(xz(a, 0), xz(a, t)),
        Part.LineSegment(xz(a, t), xz(2 * t, t)),
        Part.Arc(xz(2 * t, t), xz(2 * t - t * (1 - k), 2 * t - t * (1 - k)), xz(t, 2 * t)),
        Part.LineSegment(xz(t, 2 * t), xz(t, b)),
        Part.LineSegment(xz(t, b), xz(0, b)),
        Part.LineSegment(xz(0, b), xz(0, 2 * t)),
        Part.Arc(xz(0, 2 * t), xz(2 * t * k, 2 * t * k), xz(2 * t, 0)),
        Part.LineSegment(xz(2 * t, 0), xz(a, 0)),
    ]
    section = Part.Face(Part.Wire([segment.toShape() for segment in outline]))

    # 2. Sweep it along +Y for the width.
    body = section.extrude(FreeCAD.Vector(0, w, 0))

    # 3. Round the free corners to 2T: leg A's two edges along Z at x = A, and leg B's two edges
    #    along X at z = B.
    corners = straight_edges(body, Z, lambda p: abs(p.x - a) < TOL_MM) + straight_edges(
        body, X, lambda p: abs(p.z - b) < TOL_MM
    )
    if len(corners) != 4:
        raise RuntimeError(f"found {len(corners)} free corners to round, not 4")
    body = body.makeFillet(2 * t, corners)

    # 4. Drill both rows of holes, square to each leg, mid-flat, at the same y positions. The
    #    cutters overshoot each face by 1 mm so no face of a cut is flush with the part.
    x_holes = (a + 2 * t) / 2
    z_holes = (b + 2 * t) / 2
    cutters = []
    for y in hole_positions(w, d):
        cutters.append(Part.makeCylinder(d / 2, t + 2, FreeCAD.Vector(x_holes, y, -1), Z))
        cutters.append(Part.makeCylinder(d / 2, t + 2, FreeCAD.Vector(-1, y, z_holes), X))
    body = body.cut(cutters)

    if len(body.Solids) != 1:
        raise RuntimeError(f"the model has {len(body.Solids)} solids, not 1")
    return body.Solids[0]


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with FAMILY_TABLE.open(newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        part = row["part_number"].strip()
        solid = bracket(
            a=float(row["leg_a_mm"]),
            b=float(row["leg_b_mm"]),
            w=float(row["width_mm"]),
            t=float(row["thickness_mm"]),
            d=CLEARANCE_MM[row["bolt"].strip()],
        )
        if not solid.isValid():
            raise RuntimeError(f"{part}: the model isn't a valid solid")
        solid.exportStep(str(OUTPUT_DIR / f"{part}.step"))
        print(f"{part}: volume {solid.Volume:.4f} mm^3")


if __name__ == "__main__":
    main()
