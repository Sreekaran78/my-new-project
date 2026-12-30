# The grader: tests/test.sh runs it in the tests folder. It reads the model's OBJ file in
# /home/agent/output/ and the answer key beside it in reference/: a copy of the supplier's STL, as
# the model got it, and the bracket's exact volume and surface area. It writes 1 or 0 to
# reward.txt. It only reads the model's file as data: it never runs anything the model wrote.
import json
import math
import re
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

OUTPUT = Path("/home/agent/output/bracket_repaired.obj")
REFERENCE_DIR = Path("reference")
REWARD_PATH = Path("reward.txt")

# A limit that keeps a hostile file from stalling the grader. The repaired bracket has 32
# vertices and 60 faces, an OBJ file of about 1 kB.
MAX_FILE_BYTES = 10_000_000

# Tolerances. The supplier's coordinates are whole millimetres, and its distinct positions are at
# least 6 mm apart, so a vertex within POSITION_TOL_MM of one is that position, in whatever
# decimal form it was written, and a vertex moved any further is caught. Volume and area are
# measured on the matched positions themselves, and every face of this part lies in a plane square
# to an axis, so in float64 both come out exact, whatever the order of the faces or the
# triangulation of a hole: the measured round-off is 0. A fill triangle with whole-millimetre
# corners has an area of at least 0.5 mm^2, so a fill that folds over or overlaps adds at least
# 1 mm^2 of area, far beyond these tolerances.
POSITION_TOL_MM = 1e-6
VOLUME_TOL_MM3 = 1e-6
AREA_TOL_MM2 = 1e-6
ZERO_AREA_MM2 = 1e-9  # a face with less area than this has none (PM-3 4.2)

# PM-3 7.2: a coordinate is a decimal number, and a face corner a positive vertex index, which may
# be followed by texture and normal indices that aren't read.
NUMBER = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)
CORNER = re.compile(r"(\d{1,9})(?:/[+-]?\d*){0,2}", re.ASCII)

CHECKS = 8


class Fail(Exception):
    """The mesh breaks a rule of PM-3. The message says which rule, and where."""


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    REWARD_PATH.write_text("0\n")
    sys.exit(0)


def count(n: int, one: str, many: str) -> str:
    """'1 edge is' or '3 edges are': n, then the words for one or for many."""
    return f"{n} {one if n == 1 else many}"


def read_reference():
    """The supplier's distinct positions, its distinct facets as sets of position indices, and
    the bracket's exact volume and surface area."""
    corners = []
    for line in (REFERENCE_DIR / "bracket_supplier.stl").read_text().splitlines():
        words = line.split()
        if words and words[0] == "vertex":
            corners.append(tuple(float(word) for word in words[1:4]))
    if not corners or len(corners) % 3:
        raise RuntimeError("the reference STL doesn't hold whole facets")
    positions = sorted(set(corners))
    index = {p: i for i, p in enumerate(positions)}
    facets = {frozenset(index[p] for p in corners[i : i + 3]) for i in range(0, len(corners), 3)}
    if any(len(facet) != 3 for facet in facets):
        raise RuntimeError("the reference STL has a facet with a repeated corner")
    expected = json.loads((REFERENCE_DIR / "expected.json").read_text())
    return np.array(positions), facets, expected


def hole_vertices(facets):
    """The vertices of each hole in the supplier's mesh: its edges that border one facet, joined
    up into the loops they form."""
    borders = Counter(frozenset(e) for facet in facets for e in combinations(sorted(facet), 2))
    parent = {}

    def root(v):
        while parent.setdefault(v, v) != v:
            v = parent[v]
        return v

    for e, n in borders.items():
        if n == 1:
            a, b = e
            parent[root(a)] = root(b)
    holes = defaultdict(set)
    for v in parent:
        holes[root(v)].add(v)
    return list(holes.values())


def read_obj(text: str):
    """The vertices and faces of an OBJ file (PM-3 7): coordinates, and 0-based vertex indices."""
    vertices, faces = [], []
    for number, line in enumerate(text.splitlines(), 1):
        words = line.split("#", 1)[0].split()
        if not words:
            continue
        shown = line.strip()[:60]
        if words[0] == "v":
            if len(words) != 4 or not all(NUMBER.fullmatch(word) for word in words[1:]):
                raise Fail(f"line {number}, {shown!r}, isn't a vertex of three coordinates (PM-3 7.2)")
            xyz = [float(word) for word in words[1:]]
            if not all(math.isfinite(c) for c in xyz):
                raise Fail(f"line {number} has a coordinate too large to be a number (PM-3 7.2)")
            vertices.append(xyz)
        elif words[0] == "f":
            corners = [CORNER.fullmatch(word) for word in words[1:]]
            if not all(corners):
                raise Fail(f"line {number}, {shown!r}, isn't a face of positive vertex indices (PM-3 7.2)")
            if len(corners) != 3:
                raise Fail(
                    f"line {number} is a face with {len(corners)} corners: every face is a triangle "
                    "(PM-3 5.1, 7.2)"
                )
            faces.append([int(corner.group(1)) - 1 for corner in corners])
    for face in faces:
        for v in face:
            if not 0 <= v < len(vertices):
                raise Fail(
                    f"a face uses vertex {v + 1}, but the file's vertices are numbered 1 to "
                    f"{len(vertices)} (PM-3 7.2)"
                )
    return vertices, faces


def check(positions, facets, expected, passed):
    """Run the checks in order, and return the mesh's measures if it passes them all."""

    def ok(message):
        print(f"  PASS: {message}")
        passed.append(message)

    def at(*points):
        return ", ".join("(" + ", ".join(f"{c:g}" for c in positions[p]) + ")" for p in points)

    def edge(a, b):
        return f"the edge from {at(a)} to {at(b)}"

    # 1. The file: a regular file, not a symbolic link (which could point at the answer key), and
    #    UTF-8 text.
    if OUTPUT.is_symlink():
        raise Fail(f"{OUTPUT} is a symbolic link")
    if not OUTPUT.is_file():
        raise Fail(f"missing output file: {OUTPUT}")
    if OUTPUT.stat().st_size > MAX_FILE_BYTES:
        raise Fail(f"{OUTPUT.name} is over {MAX_FILE_BYTES // 1_000_000} MB")
    try:
        text = OUTPUT.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise Fail(f"{OUTPUT.name} isn't UTF-8 text") from None
    ok(f"{OUTPUT.name} is a regular file of UTF-8 text")

    # 2. OBJ that reads under PM-3 7: vertices of three coordinates, and triangles of vertex indices.
    vertices, faces = read_obj(text)
    if not faces:
        raise Fail(f"{OUTPUT.name} has no faces")
    ok(f"OBJ with {len(vertices)} vertices and {len(faces)} triangular faces (PM-3 7)")

    # 3. Every vertex at one of the supplier's positions, exactly, each position listed once, and
    #    every vertex used (PM-3 1.2, 2.1).
    xyz = np.array(vertices, dtype=float)
    match = np.empty(len(xyz), dtype=int)
    with np.errstate(over="ignore", invalid="ignore"):
        for start in range(0, len(xyz), 10_000):
            chunk = xyz[start : start + 10_000]
            distance = np.linalg.norm(chunk[:, None, :] - positions[None, :, :], axis=2)
            nearest = distance.argmin(axis=1)
            off = np.flatnonzero(~(distance[np.arange(len(chunk)), nearest] <= POSITION_TOL_MM))
            if off.size:
                v = start + int(off[0])
                raise Fail(
                    f"vertex {v + 1}, at ({', '.join(f'{c:g}' for c in xyz[v])}), isn't at any "
                    "position of the supplier's mesh: repair moves no material and adds no position "
                    "(PM-3 1.2)"
                )
            match[start : start + len(chunk)] = nearest
    listed = Counter(match.tolist())
    for p in sorted(listed):
        if listed[p] > 1:
            raise Fail(
                f"the position {at(p)} is listed as {listed[p]} vertices: weld them into one (PM-3 2.1)"
            )
    unused = sorted(set(range(len(vertices))) - {v for face in faces for v in face})
    if unused:
        raise Fail(
            f"{count(len(unused), 'vertex is', 'vertices are')} used by no face, such as vertex "
            f"{unused[0] + 1} (PM-3 2.1)"
        )
    absent = [p for p in range(len(positions)) if p not in listed]
    if absent:
        raise Fail(
            f"{count(len(absent), 'position', 'positions')} of the supplier's mesh, such as "
            f"{at(absent[0])}, {'is' if len(absent) == 1 else 'are'} missing, and so are the facets "
            "there (PM-3 3.2)"
        )
    ok(
        f"each vertex is one of the supplier's {len(positions)} positions, exactly, listed once and "
        "used (PM-3 1.2, 2.1)"
    )

    # 4. No face without area (PM-3 4.2). From here on, faces are triples of position indices,
    #    measured on the supplier's own coordinates.
    triangles = [[int(match[v]) for v in face] for face in faces]
    for i, triangle in enumerate(triangles):
        if len(set(triangle)) < 3:
            raise Fail(f"face {i + 1} uses the same vertex twice, so it has no area (PM-3 4.2)")
    corners = positions[np.array(triangles)]
    sides = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    areas = np.linalg.norm(sides, axis=1) / 2
    flat = np.flatnonzero(areas < ZERO_AREA_MM2)
    if flat.size:
        i = int(flat[0])
        raise Fail(f"face {i + 1}, at {at(*triangles[i])}, has no area: its corners are in a line (PM-3 4.2)")
    ok("no face has zero area (PM-3 4.2)")

    # 5. Each of the supplier's distinct facets kept, once, whatever its corner order (PM-3 3.1, 3.2).
    kept = Counter(frozenset(triangle) for triangle in triangles)
    repeated = sorted(sorted(face) for face, n in kept.items() if n > 1)
    if repeated:
        raise Fail(
            f"{count(len(repeated), 'face is', 'faces are')} listed more than once, such as the one at "
            f"{at(*repeated[0])}: keep one of each duplicate (PM-3 3.1)"
        )
    missing = sorted(sorted(facet) for facet in facets if facet not in kept)
    if missing:
        raise Fail(
            f"{count(len(missing), 'facet', 'facets')} of the supplier's {len(facets)} distinct ones "
            f"{'is' if len(missing) == 1 else 'are'} missing, such as the one at {at(*missing[0])}: "
            "keep every facet that isn't a duplicate (PM-3 3.2)"
        )
    ok(f"each of the supplier's {len(facets)} distinct facets is kept once (PM-3 3.1, 3.2)")

    # 6. Every other face fills a hole, with that hole's own vertices (PM-3 4.1).
    holes = hole_vertices(facets)
    fills = [triangle for triangle in triangles if frozenset(triangle) not in facets]
    for triangle in fills:
        if not any(set(triangle) <= hole for hole in holes):
            raise Fail(
                f"the face at {at(*triangle)} is neither one of the supplier's facets nor a fill of a "
                "hole with that hole's own vertices (PM-3 4.1)"
            )
    ok(f"the {len(fills)} other faces fill the supplier's {len(holes)} holes with their own vertices (PM-3 4.1)")

    # 7. A closed 2-manifold: every edge shared by exactly two faces, running along it in opposite
    #    directions, and the faces round each vertex forming a single fan (PM-3 5.1, 6.1).
    directed = Counter((t[k], t[(k + 1) % 3]) for t in triangles for k in range(3))
    shared = Counter()
    for (a, b), n in directed.items():
        shared[frozenset((a, b))] += n
    open_edges = sorted(sorted(e) for e, n in shared.items() if n == 1)
    if open_edges:
        raise Fail(
            f"{count(len(open_edges), 'edge borders', 'edges border')} only one face, such as "
            f"{edge(*open_edges[0])}: fill every hole (PM-3 4.1, 6.1)"
        )
    crowded = sorted(sorted(e) for e, n in shared.items() if n > 2)
    if crowded:
        raise Fail(
            f"{count(len(crowded), 'edge is', 'edges are')} shared by more than two faces, such as "
            f"{edge(*crowded[0])} (PM-3 4.2, 6.1)"
        )
    same_way = sorted(e for e, n in directed.items() if n > 1)
    if same_way:
        raise Fail(
            f"{count(len(same_way), 'edge has', 'edges have')} two faces running the same way along "
            f"{'it' if len(same_way) == 1 else 'them'}, such as {edge(*same_way[0])}: the faces' "
            "facing isn't consistent (PM-3 5.1, 6.1)"
        )
    ring = defaultdict(dict)
    for a, b, c in triangles:
        ring[a][b], ring[b][c], ring[c][a] = c, a, b
    for v in sorted(ring):
        after = ring[v]
        start = next(iter(after))
        w, steps = after[start], 1
        while w != start and steps <= len(after):
            w, steps = after[w], steps + 1
        if steps != len(after):
            raise Fail(f"the surface pinches at {at(v)}: the faces round it don't form a single fan (PM-3 6.1)")
    ok("a closed 2-manifold: every edge is shared by two faces running along it in opposite directions (PM-3 6.1)")

    # 8. Facing out of the material, and the bracket's exact volume and surface area: a fill that
    #    overlaps or folds over adds area (PM-3 4.2, 5.1).
    volume = float(np.einsum("ij,ij->i", corners[:, 0], np.cross(corners[:, 1], corners[:, 2])).sum()) / 6
    area = float(areas.sum())
    want_volume, want_area = expected["volume_mm3"], expected["surface_area_mm2"]
    print(
        f"  The mesh encloses {volume:.6f} mm^3 (the bracket: {want_volume:g} mm^3), and its faces "
        f"total {area:.6f} mm^2 (the bracket: {want_area:g} mm^2)."
    )
    if volume < 0:
        raise Fail(
            "the faces point into the material: list each face's corners counter-clockwise as seen "
            "from outside (PM-3 5.1)"
        )
    if abs(volume - want_volume) > VOLUME_TOL_MM3:
        raise Fail(f"the mesh encloses {volume:.6f} mm^3, not the bracket's {want_volume:g} mm^3")
    if abs(area - want_area) > AREA_TOL_MM2:
        raise Fail(
            f"the faces total {area:.6f} mm^2, not the bracket's {want_area:g} mm^2: fill triangles "
            "overlap or fold over (PM-3 4.2)"
        )
    ok("the faces point outward, with the bracket's exact volume and surface area (PM-3 4.2, 5.1)")
    return (
        f"vertices={len(vertices)} faces={len(faces)} fill_faces={len(fills)} "
        f"volume_mm3={volume:.6f} area_mm2={area:.6f}"
    )


def main() -> None:
    # Load the answer key, stored only in tests/, then run the checks in order. Each relies on
    # those before it, so the first that fails ends the grading, and the log names it.
    positions, facets, expected = read_reference()
    passed = []
    try:
        measures = check(positions, facets, expected, passed)
    except Fail as exc:
        print(f"Metrics: checks_passed={len(passed)}/{CHECKS}")
        fail(str(exc))
    print(f"Metrics: checks_passed={len(passed)}/{CHECKS} {measures}")
    if len(passed) != CHECKS:
        raise RuntimeError(f"{len(passed)} checks ran, not {CHECKS}")
    print("PASS")
    REWARD_PATH.write_text("1\n")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        fail(f"Unexpected grading error: {exc}")
