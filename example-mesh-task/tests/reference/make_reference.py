#!/usr/bin/env python3
"""How this task's input and answer key were made. grade.py never runs this script: it reads the
files it wrote.

The bracket is a channel: PROFILE below, in the x-z plane, extruded LENGTH_MM along +y. Every face
is flat and every coordinate is a whole number of millimetres, so the part's exact volume and
surface area follow from the profile alone: the volume is the profile's area times the length,
and the surface area is twice the profile's area plus its perimeter times the length. Those two
numbers, worked out here from the profile without any mesh, go in expected.json.

The script then meshes the intact part, checks that the mesh's own volume and area agree exactly
with those numbers, and breaks it the way supplier STLs often come: one end cap and a strip of the
channel's floor missing, one facet listed twice, and three facets facing inwards, all in a
shuffled order. It writes the result to environment/data/bracket_supplier.stl, the model's input,
and to tests/reference/bracket_supplier.stl, the copy grade.py reads to know which positions and
facets the repair must keep. It uses Python's standard library alone and shares no code with
solution/.

To make the files again, from the top of the task folder:
  python3 tests/reference/make_reference.py
"""

import json
import math
import random
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent.parent
INPUT_COPIES = (TASK / "environment" / "data" / "bracket_supplier.stl", HERE / "bracket_supplier.stl")
EXPECTED = HERE / "expected.json"

# The channel's profile, corner by corner, counter-clockwise in the x-z plane (x across, z up), in
# millimetres: a floor 5 mm thick, a left leg 18 mm tall and a right leg 22 mm tall, both 6 mm
# thick.
PROFILE = [(0, 0), (32, 0), (32, 22), (26, 22), (26, 5), (6, 5), (6, 18), (0, 18)]
LENGTH_MM = 60
# The supplier's exporter splits each long side face into strips at these y values.
STRIPS = [(0, 20), (20, 40), (40, 60)]
# The end caps, as triangles of profile corners: a tiling of the concave profile with no overlap.
CAP = [(0, 1, 4), (1, 2, 3), (1, 3, 4), (0, 4, 5), (0, 5, 6), (0, 6, 7)]
SEED = 3


def profile_measures():
    """The profile's area and perimeter, in mm^2 and mm."""
    # The profile as three rectangles: the floor, then each leg above it.
    floor = 32 * 5
    left_leg = 6 * (18 - 5)
    right_leg = 6 * (22 - 5)
    profile_area = floor + left_leg + right_leg
    # Every edge of the profile runs along x or z, so its length is the change in one coordinate.
    perimeter = sum(
        abs(x1 - x0) + abs(z1 - z0)
        for (x0, z0), (x1, z1) in zip(PROFILE, PROFILE[1:] + PROFILE[:1])
    )
    return profile_area, perimeter


def corner(index, y):
    x, z = PROFILE[index]
    return (x, y, z)


def facing(triangle, outward):
    """The triangle's corners in the order that makes its right-hand normal point along outward."""
    a, b, c = triangle
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    normal = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    dot = sum(n * o for n, o in zip(normal, outward))
    assert dot != 0, "a triangle edge-on to its face's normal"
    return (a, b, c) if dot > 0 else (a, c, b)


def intact_mesh():
    """Every facet of the unbroken part, facing out, labelled with the face it belongs to."""
    facets = []
    count = len(PROFILE)
    for i in range(count):
        # The side face over profile edge i. The profile runs counter-clockwise, so the outward
        # normal of an edge running (dx, dz) is (dz, -dx).
        (x0, z0), (x1, z1) = PROFILE[i], PROFILE[(i + 1) % count]
        outward = (z1 - z0, 0, -(x1 - x0))
        for y0, y1 in STRIPS:
            a, b = corner(i, y0), corner((i + 1) % count, y0)
            c, d = corner((i + 1) % count, y1), corner(i, y1)
            for triangle in ((a, b, c), (a, c, d)):
                facets.append((f"side {i}, y {y0}-{y1}", facing(triangle, outward)))
    for y, outward in ((0, (0, -1, 0)), (LENGTH_MM, (0, 1, 0))):
        for triangle in CAP:
            facets.append((f"cap y={y}", facing(tuple(corner(k, y) for k in triangle), outward)))
    return facets


def measure(triangles):
    """Signed volume, exactly, and surface area of a list of triangles."""
    volume = Fraction(0)
    area = 0.0
    for a, b, c in triangles:
        volume += Fraction(
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0]),
            6,
        )
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        area += math.sqrt(sum(n * n for n in cross)) / 2
    return volume, area


def check_closed(triangles):
    """Every edge run once in each direction: a closed surface with every face turned the same way."""
    directed = Counter((t[k], t[(k + 1) % 3]) for t in triangles for k in range(3))
    assert all(n == 1 for n in directed.values()), "an edge is run twice in one direction"
    assert all((b, a) in directed for a, b in directed), "an edge borders only one facet"


def stl(facets):
    """An ASCII STL, numbers written as many CAD exporters write them."""
    lines = ["solid bracket"]
    for a, b, c in facets:
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        length = math.sqrt(sum(x * x for x in n))
        lines.append("  facet normal %e %e %e" % tuple(x / length for x in n))
        lines.append("    outer loop")
        for point in (a, b, c):
            lines.append("      vertex %e %e %e" % point)
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append("endsolid bracket")
    return "\n".join(lines) + "\n"


def main():
    profile_area, perimeter = profile_measures()
    volume = profile_area * LENGTH_MM
    area = 2 * profile_area + perimeter * LENGTH_MM

    # The intact mesh must agree with the profile's numbers exactly, and be closed.
    facets = intact_mesh()
    triangles = [t for _, t in facets]
    check_closed(triangles)
    mesh_volume, mesh_area = measure(triangles)
    assert mesh_volume == volume and mesh_area == area, (mesh_volume, mesh_area, volume, area)

    # Break it.
    # 1. One end cap missing: a concave hole with 8 edges.
    broken = [(label, t) for label, t in facets if label != f"cap y={LENGTH_MM}"]
    # 2. The middle strip of the channel's floor (profile edge 4) missing: a hole with 4 edges.
    broken = [(label, t) for label, t in broken if label != "side 4, y 20-40"]
    # 3. Three facets facing inwards, their stored normals with them.
    flipped = {
        ("side 2, y 40-60", 0),  # the top of the right leg, beside the open end
        ("side 3, y 20-40", 1),  # the inside of the right leg
        ("cap y=0", 2),  # the closed end cap
    }
    seen = Counter()
    turned = []
    for label, (a, b, c) in broken:
        key = (label, seen[label])
        seen[label] += 1
        turned.append((a, c, b) if key in flipped else (a, b, c))
    assert len(turned) - len(set(map(frozenset, turned))) == 0
    # 4. One facet listed twice: the first strip of the left leg's outer wall (profile edge 7).
    turned.append(next(t for (label, _), t in zip(broken, turned) if label == "side 7, y 0-20"))
    # 5. In no particular order.
    random.Random(SEED).shuffle(turned)

    text = stl(turned)
    for path in INPUT_COPIES:
        path.write_text(text)
    EXPECTED.write_text(
        json.dumps(
            {
                "volume_mm3": float(volume),
                "surface_area_mm2": float(area),
                "note": f"From the profile: area {profile_area} mm^2, perimeter {perimeter} mm, "
                f"length {LENGTH_MM} mm.",
            },
            indent=2,
        )
        + "\n"
    )
    print(f"{len(turned)} facets written; volume {volume} mm^3, surface area {area:g} mm^2")


if __name__ == "__main__":
    main()
