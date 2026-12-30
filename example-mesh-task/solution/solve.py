# The reference solution: repairs the supplier's STL to PM-3 and writes it as OBJ. It welds the
# facets into an indexed mesh, drops the duplicate facet, makes the facing consistent across every
# shared edge, fills each hole by ear clipping it in its own plane, turns the whole mesh outward
# and writes it. It uses only numpy, and moves no vertex.
from collections import defaultdict, deque
from pathlib import Path

import numpy as np

SOURCE = Path("/home/agent/data/bracket_supplier.stl")
OUTPUT = Path("/home/agent/output/bracket_repaired.obj")

# Twice the smallest triangle area, in mm^2, that counts as a real turn when ear clipping. The
# bracket's corners are whole millimetres apart, so any real turn is far above it.
EPS = 1e-9


def read_stl(path):
    """The facets of an ASCII STL, as three (x, y, z) tuples each, in file order."""
    corners = []
    for line in path.read_text().splitlines():
        words = line.split()
        if words and words[0] == "vertex":
            corners.append(tuple(float(word) for word in words[1:4]))
    if not corners or len(corners) % 3:
        raise SystemExit(f"{path} doesn't hold whole triangular facets")
    return [corners[i : i + 3] for i in range(0, len(corners), 3)]


def weld(facets):
    """Each distinct position once, and each facet once whatever its corner order (PM-3 2, 3)."""
    index, points, faces, seen = {}, [], [], set()
    for facet in facets:
        face = []
        for position in facet:
            if position not in index:
                index[position] = len(points)
                points.append(position)
            face.append(index[position])
        if frozenset(face) not in seen:
            seen.add(frozenset(face))
            faces.append(face)
    return points, faces


def edges(face):
    return [(face[k], face[(k + 1) % 3]) for k in range(3)]


def orient(faces):
    """Flip facets until every two that share an edge run along it in opposite directions."""
    sharing = defaultdict(list)
    for f, face in enumerate(faces):
        for a, b in edges(face):
            sharing[frozenset((a, b))].append(f)
    done = [False] * len(faces)
    for seed in range(len(faces)):
        if done[seed]:
            continue
        done[seed] = True
        queue = deque([seed])
        while queue:
            f = queue.popleft()
            for a, b in edges(faces[f]):
                for g in sharing[frozenset((a, b))]:
                    if done[g]:
                        continue
                    # Face f runs a -> b, so its neighbour must run b -> a.
                    if (a, b) in edges(faces[g]):
                        faces[g] = [faces[g][0], faces[g][2], faces[g][1]]
                    done[g] = True
                    queue.append(g)
    return faces


def hole_loops(faces):
    """Each hole, as its loop of vertices in the order a face filling it runs round it."""
    directed = {edge for face in faces for edge in edges(face)}
    # A hole's edge runs a -> b in the one face beside it, so a face filling it runs b -> a.
    after = {b: a for a, b in directed if (b, a) not in directed}
    loops = []
    while after:
        start = min(after)
        loop, vertex = [start], after.pop(start)
        while vertex != start:
            loop.append(vertex)
            vertex = after.pop(vertex)
        loops.append(loop)
    return loops


def ear_clip(loop, points):
    """Triangles that cover the planar polygon loop without overlap, each running round as it does."""
    xyz = np.array([points[v] for v in loop])
    # Newell's normal, and two axes across the loop's plane, in which the loop runs anticlockwise.
    normal = sum(np.cross(xyz[i], xyz[(i + 1) % len(loop)]) for i in range(len(loop)))
    normal = normal / np.linalg.norm(normal)
    axis = np.eye(3)[np.argmin(np.abs(normal))]
    u = np.cross(normal, axis)
    u = u / np.linalg.norm(u)
    w = np.cross(normal, u)
    flat = {v: (float(p @ u), float(p @ w)) for v, p in zip(loop, xyz)}

    def turn(a, b, c):
        (ax, ay), (bx, by), (cx, cy) = flat[a], flat[b], flat[c]
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    def covers(a, b, c, v):
        return turn(a, b, v) >= -EPS and turn(b, c, v) >= -EPS and turn(c, a, v) >= -EPS

    remaining, triangles = list(loop), []
    while len(remaining) > 3:
        for i in range(len(remaining)):
            a, b, c = remaining[i - 1], remaining[i], remaining[(i + 1) % len(remaining)]
            if turn(a, b, c) > EPS and not any(
                covers(a, b, c, v) for v in remaining if v not in (a, b, c)
            ):
                triangles.append((a, b, c))
                del remaining[i]
                break
        else:
            raise SystemExit(f"hole {loop} isn't a simple planar polygon")
    triangles.append(tuple(remaining))
    return triangles


def signed_volume(points, faces):
    p, f = np.array(points), np.array(faces)
    return float(np.einsum("ij,ij->i", p[f[:, 0]], np.cross(p[f[:, 1]], p[f[:, 2]])).sum()) / 6


def main():
    points, faces = weld(read_stl(SOURCE))
    faces = orient(faces)
    loops = hole_loops(faces)
    for loop in loops:
        faces += [list(triangle) for triangle in ear_clip(loop, points)]
    if signed_volume(points, faces) < 0:
        faces = [[a, c, b] for a, b, c in faces]
    lines = [f"v {x!r} {y!r} {z!r}" for x, y, z in points]
    lines += [f"f {a + 1} {b + 1} {c + 1}" for a, b, c in faces]
    OUTPUT.write_text("\n".join(lines) + "\n")
    print(
        f"{len(points)} vertices, {len(faces)} faces, filled holes of {[len(loop) for loop in loops]} "
        f"edges, volume {signed_volume(points, faces):g} mm^3"
    )


if __name__ == "__main__":
    main()
