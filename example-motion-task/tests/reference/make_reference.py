#!/usr/bin/env python3
"""Write the retargeting task's two input files, mocap_walk.bvh and game_skeleton.bvh, to
environment/data/, and copies of both beside this file, where they are the answer key:

    python3 tests/reference/make_reference.py

Both skeletons are made up here, and so is the walk: a 1.1-second stride from sinusoids, with the
hips swaying, bobbing and twisting, the legs and knees swinging, the arms swinging against them
and the spine turning against the hips. The right side is the left side mirrored, half a stride
later.

No expected output is stored. grade.py works out from these two files, with forward kinematics
of its own, the world rotation every game joint must have at every frame and the root's path, and
checks the model's clip against them. grade.py never runs this script, and the reference solution
shares no code with either.
"""
import math
from pathlib import Path

TASK = Path(__file__).resolve().parents[2]
OUTPUTS = (TASK / "environment" / "data", TASK / "tests" / "reference")

FRAMES = 100
FPS = 30
CAPTURE_FRAME_TIME = "0.0333333"
# The rig's rest-pose file came out of the DCC at its default 24 fps.
RIG_FRAME_TIME = "0.0416667"
STRIDE_SEC = 1.1
WALK_SPEED_CM_S = 140.0
HIP_Y_CM = 96.7

POSITION = ("Xposition", "Yposition", "Zposition")
ZXY = ("Zrotation", "Xrotation", "Yrotation")
XYZ = ("Xrotation", "Yrotation", "Zrotation")


def joint(name, offset, children=(), end=None):
    return {"name": name, "offset": offset, "children": list(children), "end": end}


# ---- The capture skeleton: the performer's, as the stage's solver writes it.

def capture_arm(side, x):
    return joint(f"{side}Shoulder", (3.2 * x, 11.4, -0.6), [
        joint(f"{side}Arm", (13.6 * x, 0, 0), [
            joint(f"{side}ForeArm", (27.9 * x, 0, 0), [
                joint(f"{side}Hand", (25.4 * x, 0, 0), end=(18.2 * x, 0, 0))])])])


def capture_leg(side, x):
    return joint(f"{side}UpLeg", (9.1 * x, -6.4, 0.2), [
        joint(f"{side}Leg", (0, -42.6, 0.3), [
            joint(f"{side}Foot", (0, -40.8, -1.6), [
                joint(f"{side}ToeBase", (0, -6.9, 13.4), end=(0, 0, 5.8))])])])


CAPTURE = joint("Hips", (0, 0, 0), [
    joint("Spine", (0, 9.5, -0.8), [
        joint("Spine1", (0, 10.2, 0.4), [
            joint("Chest", (0, 11.0, 0.6), [
                joint("Neck", (0, 14.8, -1.2), [joint("Head", (0, 9.6, 1.4), end=(0, 17.5, 0))]),
                capture_arm("Left", 1),
                capture_arm("Right", -1),
            ]),
        ]),
    ]),
    capture_leg("Left", 1),
    capture_leg("Right", -1),
])


# ---- The game skeleton: a taller character, legs first, one spine joint fewer, twist joints.

def game_arm(side, x):
    return joint(f"clavicle_{side}", (3.6 * x, 12.7, -0.8), [
        joint(f"upperarm_{side}", (15.1 * x, 0, 0), [
            joint(f"lowerarm_{side}", (30.6 * x, 0, 0), [
                joint(f"hand_{side}", (27.8 * x, 0, 0), end=(19.9 * x, 0, 0))]),
            joint(f"upperarm_twist_01_{side}", (15.3 * x, 0, 0), end=(4.0 * x, 0, 0)),
        ]),
    ])


def game_leg(side, x):
    return joint(f"thigh_{side}", (10.2 * x, -7.1, 0.1), [
        joint(f"calf_{side}", (0, -47.3, 0.4), [
            joint(f"foot_{side}", (0, -45.2, -1.8), [
                joint(f"ball_{side}", (0, -7.6, 14.9), end=(0, 0, 6.4))])])])


GAME = joint("pelvis", (0, 0, 0), [
    game_leg("l", 1),
    game_leg("r", -1),
    joint("spine_01", (0, 10.8, -1.0), [
        joint("spine_02", (0, 24.1, 1.2), [
            game_arm("l", 1),
            game_arm("r", -1),
            joint("neck_01", (0, 16.3, -1.5), [joint("head", (0, 10.9, 1.6), end=(0, 19.4, 0))]),
        ]),
    ]),
])


# ---- The walk, as each capture joint's (Z, X, Y) rotation in degrees, its channels' order.

def body(name, p):
    s, c = math.sin, math.cos
    return {
        "Hips": (3.5 * s(p), 5.0 + 1.8 * s(2 * p + 0.4), 7.5 * s(p)),
        "Spine": (-2.0 * s(p), 2.5 + 1.2 * s(2 * p), -5.5 * s(p + 0.15)),
        "Spine1": (2.2 * c(p), 4.5 + 1.0 * s(2 * p + 0.3), -4.8 * s(p + 0.25)),
        "Chest": (-1.5 * s(p), 2.0 + 0.8 * s(2 * p + 0.6), -3.6 * s(p + 0.35)),
        "Neck": (1.0 * s(p), -7.0 - 1.0 * s(2 * p), 3.0 * s(p + 0.4)),
        "Head": (1.4 * s(p), -2.5 + 1.2 * s(2 * p + 0.5), 4.2 * s(p + 0.5)),
    }[name]


def left_side(part, p):
    s, c = math.sin, math.cos
    a = p + math.pi  # an arm swings against the leg on its side
    return {
        "Shoulder": (-3.0 + 1.2 * s(2 * p), 0.6 * s(p), 2.4 * s(a)),
        "Arm": (-70.0 + 2.5 * s(2 * p), 9.0 + 4.0 * s(p), 26.0 * s(a)),
        "ForeArm": (1.5 * s(p), 6.0 * s(p + 0.7), -(20.0 + 12.0 * s(a + 0.3))),
        "Hand": (-6.0 + 2.0 * s(p), 3.0 * s(p + 1.0), 4.0 * c(p)),
        "UpLeg": (3.0 + 1.5 * c(p), -24.0 * s(p), 5.0 * s(p + 0.5)),
        "Leg": (1.2 * s(p), 8.0 + 26.0 * (1 - c(p - 1.0)), 2.0 * s(p + 0.9)),
        "Foot": (2.0 * s(p + 0.3), 4.0 - 9.0 * s(p - 0.8), 3.0 * c(p)),
        "ToeBase": (0.0, 7.0 + 7.0 * s(p - 2.1), 0.0),
    }[part]


def rotation(name, p):
    if name.startswith("Left"):
        return left_side(name[4:], p)
    if name.startswith("Right"):
        # Mirrored in X, half a stride later: Z and Y turn the other way, X the same.
        z, x, y = left_side(name[5:], p + math.pi)
        return (-z, x, -y)
    return body(name, p)


def frame(names, t):
    p = 2 * math.pi * t / STRIDE_SEC
    values = [2.2 * math.sin(p), HIP_Y_CM + 1.6 * math.cos(2 * p), WALK_SPEED_CM_S * t]
    for name in names:
        values.extend(rotation(name, p))
    return values


# ---- Writing BVH.

def number(value):
    return f"{value + 0.0:.6f}"  # + 0.0 writes -0.0 as 0.000000


def hierarchy(tree, root_channels, channels):
    lines = ["HIERARCHY"]
    names = []

    def write(node, depth):
        tab = "\t" * depth
        names.append(node["name"])
        own = root_channels if depth == 0 else channels
        lines.append(f"{tab}{'ROOT' if depth == 0 else 'JOINT'} {node['name']}")
        lines.append(f"{tab}{{")
        lines.append(f"{tab}\tOFFSET {' '.join(number(v) for v in node['offset'])}")
        lines.append(f"{tab}\tCHANNELS {len(own)} {' '.join(own)}")
        for child in node["children"]:
            write(child, depth + 1)
        if node["end"] is not None:
            lines.append(f"{tab}\tEnd Site")
            lines.append(f"{tab}\t{{")
            lines.append(f"{tab}\t\tOFFSET {' '.join(number(v) for v in node['end'])}")
            lines.append(f"{tab}\t}}")
        lines.append(f"{tab}}}")

    write(tree, 0)
    return lines, names


def main():
    lines, names = hierarchy(CAPTURE, POSITION + ZXY, ZXY)
    lines += ["MOTION", f"Frames: {FRAMES}", f"Frame Time: {CAPTURE_FRAME_TIME}"]
    for i in range(FRAMES):
        lines.append(" ".join(number(v) for v in frame(names, i / FPS)))
    capture = "\n".join(lines) + "\n"

    lines, names = hierarchy(GAME, POSITION + XYZ, XYZ)
    channels = 6 + 3 * (len(names) - 1)
    lines += ["MOTION", "Frames: 1", f"Frame Time: {RIG_FRAME_TIME}", " ".join(["0.000000"] * channels)]
    game = "\n".join(lines) + "\n"

    for folder in OUTPUTS:
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "mocap_walk.bvh").write_text(capture, newline="\n")
        (folder / "game_skeleton.bvh").write_text(game, newline="\n")
    print(f"Wrote mocap_walk.bvh ({FRAMES} frames) and game_skeleton.bvh ({len(names)} joints) "
          f"to {', '.join(str(folder.relative_to(TASK)) for folder in OUTPUTS)}")


if __name__ == "__main__":
    main()
