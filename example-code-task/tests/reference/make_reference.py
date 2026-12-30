#!/usr/bin/env python3
"""Write the framing task's hidden scenes to scenes.json, beside this file:

    python3 tests/reference/make_reference.py

Each scene is a camera and a tree of objects, in the format tests/build_scene.mjs builds. Between
them they test every rule in SPEC.md. No answer is stored: grade.py checks the camera the model's
code leaves against SPEC.md's conditions, which only one camera position meets, using vertices
that export_scenes.mjs lists from the same scenes.
"""
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent / "scenes.json"


def camera(position, target, fov=50, aspect=16 / 9, zoom=1, near=0.1, far=1000, up=None):
    view = {"fov": fov, "aspect": aspect, "zoom": zoom, "near": near, "far": far, "position": position, "target": target}
    if up:
        view["up"] = up
    return view


def mesh(geometry, args, **placement):
    return {"type": "mesh", "geometry": geometry, "args": args, **placement}


def group(children, **placement):
    return {"type": "group", "children": children, **placement}


SCENES = [
    {
        "name": "row-of-crates",
        "note": "Boxes in a row, seen from the front and above: the plain case, framed by its vertices.",
        "margin": 0.05,
        "camera": camera([1.5, 2.5, 11], [0, 0.6, 0]),
        "objects": [
            mesh("box", [1, 1, 1], position=[-3, 0.5, 0]),
            mesh("box", [1.4, 1.4, 1.4], position=[-1.2, 0.7, 0.3], rotation=[0, 0.4, 0]),
            mesh("box", [0.8, 2, 0.8], position=[0.8, 1, -0.4]),
            mesh("box", [2, 0.6, 1.2], position=[3, 0.3, 0.2], rotation=[0, -0.3, 0]),
        ],
    },
    {
        "name": "portrait-bench",
        "note": "A long bench in a portrait view, so the horizontal field of view decides the fit.",
        "margin": 0.08,
        "camera": camera([2.5, 2.2, 7], [0, 0.5, 0], fov=45, aspect=9 / 16),
        "objects": [
            group([
                mesh("box", [5, 0.15, 1], position=[0, 0.9, 0]),
                mesh("box", [0.15, 0.9, 0.9], position=[-2.2, 0.45, 0]),
                mesh("box", [0.15, 0.9, 0.9], position=[2.2, 0.45, 0]),
            ], rotation=[0, 0.25, 0]),
        ],
    },
    {
        "name": "ultrawide-tower",
        "note": "A tall tower in a very wide view, so the vertical field of view decides the fit.",
        "margin": 0.05,
        "camera": camera([6, 3, 9], [0, 4, 0], fov=30, aspect=2.4),
        "objects": [
            mesh("cylinder", [0.5, 0.6, 8, 24], position=[0, 4, 0]),
            mesh("cone", [0.9, 1.5, 24], position=[0, 8.75, 0]),
            mesh("sphere", [0.7, 24, 12], position=[1.2, 0.7, 0.8]),
        ],
    },
    {
        "name": "hidden-geometry",
        "note": "A hidden group far away, a visible mesh under a hidden one, and a hidden mesh in a visible group.",
        "margin": 0.05,
        "camera": camera([4, 3, 6], [0, 0.5, 0], fov=55, aspect=4 / 3),
        "objects": [
            group([
                mesh("sphere", [0.8, 24, 12], position=[0, 0.8, 0]),
                mesh("torus", [0.6, 0.2, 12, 32], position=[1.5, 0.3, 0.5], rotation=[math.pi / 2, 0, 0]),
            ]),
            group([mesh("box", [3, 3, 3], position=[40, 0, -30])], visible=False),
            mesh("box", [0.5, 0.5, 0.5], position=[-6, 4, 2], visible=False,
                 children=[mesh("sphere", [1, 16, 8], position=[0, 3, 0])]),
            group([
                mesh("box", [1, 1, 1], position=[-1.5, 0.5, 0.2]),
                mesh("cone", [0.5, 1.2, 16], position=[-1.5, 6, 0.2], visible=False),
            ]),
        ],
    },
    {
        "name": "helpers-ignored",
        "note": "A grid, axes, points, a line and a sprite reach far beyond the meshes, and don't count.",
        "margin": 0.1,
        "camera": camera([3, 4, 8], [0, 1, 0]),
        "objects": [
            {"type": "grid", "args": [40, 40]},
            {"type": "axes", "args": [15]},
            {"type": "points", "positions": [20, 5, -10, -25, 3, 8, 0, 30, 0]},
            {"type": "line", "positions": [0, 0, 0, 0, 0, -50]},
            {"type": "sprite", "position": [-15, 6, -5], "scale": [4, 4, 1]},
            mesh("icosahedron", [1, 1], position=[0.5, 1, 0]),
            mesh("torusKnot", [0.6, 0.2, 96, 12], position=[-1.2, 1.4, -0.5]),
        ],
    },
    {
        "name": "nested-transforms",
        "note": "Meshes three groups deep, with rotations, non-uniform and negative scales: world matrices matter.",
        "margin": 0.05,
        "camera": camera([-5, 4, 7], [0, 1, 0], aspect=1.5),
        "objects": [
            group([
                group([
                    mesh("torusKnot", [0.8, 0.25, 128, 16], position=[0.4, 0.5, 0], rotation=[0, 0, 0.6], scale=[1, 1.4, 1]),
                ], position=[1, 1, 0], rotation=[0.3, 0, -0.4], scale=[-1, 1, 1]),
                mesh("box", [1, 0.5, 2], position=[-1.5, 0.25, 0.5]),
            ], position=[0.5, 0, -0.5], rotation=[0, 0.7, 0], scale=[1.5, 0.75, 1.2]),
        ],
    },
    {
        "name": "rolled-camera-looking-down",
        "note": "A camera looking steeply down, rolled about its view direction.",
        "margin": 0.05,
        "camera": camera([2, 9, 5], [0, 0, 0], fov=60, aspect=1.6, up=[0.4, 1, 0]),
        "objects": [
            mesh("capsule", [0.3, 1, 8, 16], position=[-1.5, 0.8, 0.5], rotation=[0, 0, 1.2]),
            mesh("cylinder", [0.6, 0.6, 0.4, 32], position=[1.2, 0.2, -1]),
            mesh("box", [0.9, 0.9, 0.9], position=[0.3, 0.45, 1.6], rotation=[0, 0.8, 0]),
            mesh("sphere", [0.5, 24, 12], position=[-0.4, 0.5, -1.8]),
        ],
    },
    {
        "name": "zoomed-telephoto",
        "note": "A narrow field of view with zoom 1.75, which the projection includes.",
        "margin": 0.05,
        "camera": camera([8, 3, 10], [0, 1, 0], fov=20, zoom=1.75),
        "objects": [
            mesh("capsule", [0.4, 1.2, 8, 16], position=[0, 1, 0]),
            mesh("cone", [0.6, 1.4, 20], position=[1.2, 0.7, -0.6], rotation=[0, 0, 0.3]),
        ],
    },
    {
        "name": "interleaved-model",
        "note": "A mesh whose positions are interleaved with its normals, as some loaders store them.",
        "margin": 0.05,
        "camera": camera([0, 1.5, 6], [0, 1, 0]),
        "objects": [
            mesh("torusKnot", [0.9, 0.3, 128, 16], interleaved=True, position=[0, 1.2, 0], rotation=[0.4, 0.2, 0]),
            mesh("plane", [3, 3], rotation=[-math.pi / 2, 0, 0]),
        ],
    },
    {
        "name": "nothing-visible",
        "note": "Only hidden meshes and a grid, so nothing is framed and the camera stays as it was.",
        "margin": 0.05,
        "camera": camera([0, 2, 8], [0, 0, 0]),
        "objects": [
            {"type": "grid", "args": [10, 10]},
            group([mesh("box", [1, 1, 1])], visible=False),
            mesh("sphere", [1, 16, 8], visible=False),
        ],
    },
    {
        "name": "camera-inside",
        "note": "The camera starts inside a long box, with no margin: it has to back out, and depth varies widely.",
        "margin": 0,
        "camera": camera([0, 0.5, 0], [0, 0.5, -1], fov=70),
        "objects": [
            mesh("box", [4, 3, 12], position=[0, 1.5, -2]),
            mesh("box", [0.5, 0.5, 0.5], position=[1, 0.25, -6]),
        ],
    },
    {
        "name": "far-from-origin",
        "note": "Objects thousands of units from the origin, and a wide margin.",
        "margin": 0.15,
        "camera": camera([1185, -285, 2540], [1200, -300, 2500], fov=40, aspect=1.25),
        "objects": [
            group([
                mesh("sphere", [3, 32, 16]),
                mesh("box", [2, 8, 2], position=[5, 2, -1]),
                mesh("torus", [2.5, 0.5, 16, 48], position=[-4, -1, 2], rotation=[1.2, 0, 0]),
            ], position=[1200, -300, 2500]),
        ],
    },
]

if __name__ == "__main__":
    OUT.write_text(json.dumps(SCENES, indent=1) + "\n")
    print(f"wrote {len(SCENES)} scenes to {OUT}")
