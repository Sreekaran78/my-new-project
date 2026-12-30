"""Retargets the capture walk onto the game skeleton, by RETARGET_SPEC.md.

Each game joint takes its performer joint's world rotation, so a performer joint with no game
joint (Spine1) folds into the next mapped joint below it, and the rigs' different joint order and
Euler orders don't matter. Joints with no performer joint keep their parent's world rotation, so
their channels stay at zero. The root's path is scaled by the ratio of the rigs' hip heights.
"""
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

DATA = Path("/home/agent/data")
OUTPUT = Path("/home/agent/output/game_walk.bvh")

# The spec's joint map: game joint -> performer joint.
JOINT_MAP = {
    "pelvis": "Hips", "spine_01": "Spine", "spine_02": "Chest", "neck_01": "Neck", "head": "Head",
    "clavicle_l": "LeftShoulder", "clavicle_r": "RightShoulder",
    "upperarm_l": "LeftArm", "upperarm_r": "RightArm",
    "lowerarm_l": "LeftForeArm", "lowerarm_r": "RightForeArm",
    "hand_l": "LeftHand", "hand_r": "RightHand",
    "thigh_l": "LeftUpLeg", "thigh_r": "RightUpLeg",
    "calf_l": "LeftLeg", "calf_r": "RightLeg",
    "foot_l": "LeftFoot", "foot_r": "RightFoot",
    "ball_l": "LeftToeBase", "ball_r": "RightToeBase",
}


def read_bvh(path: Path) -> dict:
    """The joints (in file order, each with its parent, offset and channels), the text up to
    MOTION, the frame time as written, and the motion as a frames-by-channels array."""
    text = path.read_text()
    lines = text.splitlines()
    joints, stack, opened = [], [], None
    for number, line in enumerate(lines):
        words = line.split()
        if not words:
            continue
        if words[0] in ("ROOT", "JOINT"):
            joints.append({"name": words[1], "parent": stack[-1] if stack else None})
            opened = len(joints) - 1
        elif words[0] == "End":
            opened = "end"
        elif words[0] == "{":
            stack.append(opened)
        elif words[0] == "}":
            stack.pop()
        elif words[0] == "OFFSET" and stack[-1] != "end":
            joints[stack[-1]]["offset"] = np.array(words[1:4], dtype=float)
        elif words[0] == "CHANNELS":
            joints[stack[-1]]["channels"] = words[2:]
        elif words[0] == "MOTION":
            break
    frames = int(lines[number + 1].split(":")[1])
    frame_time = lines[number + 2].split(":")[1].strip()
    motion = np.array(" ".join(lines[number + 3:]).split(), dtype=float).reshape(frames, -1)
    hierarchy = "\n".join(lines[:number]) + "\n"
    return {"joints": joints, "hierarchy": hierarchy, "frame_time": frame_time, "motion": motion}


def columns(bvh: dict) -> list[dict]:
    """Each joint's channel columns in the motion: rotation axes in order, and position by axis."""
    result, column = [], 0
    for joint in bvh["joints"]:
        rotation, position = [], {}
        for channel in joint["channels"]:
            if channel.endswith("rotation"):
                rotation.append((channel[0], column))
            else:
                position[channel[0]] = column
            column += 1
        result.append({"rotation": rotation, "position": position})
    return result


def world_rotations(bvh: dict) -> dict[str, Rotation]:
    """Every joint's rotation in world space at every frame, by name."""
    motion, world = bvh["motion"], {}
    for joint, cols in zip(bvh["joints"], columns(bvh)):
        axes = "".join(axis for axis, _ in cols["rotation"])
        # Upper-case axes are scipy's intrinsic rotations: the matrix is R_A @ R_B @ R_C, in the
        # order the CHANNELS line lists them.
        local = Rotation.from_euler(axes, motion[:, [c for _, c in cols["rotation"]]], degrees=True)
        parent = joint["parent"]
        world[joint["name"]] = local if parent is None else world[bvh["joints"][parent]["name"]] * local
    return world


def hip_height(bvh: dict, ankle: str) -> float:
    """Minus the sum of the Y offsets from the root's child down to the ankle."""
    joints = bvh["joints"]
    index = next(i for i, joint in enumerate(joints) if joint["name"] == ankle)
    height = 0.0
    while joints[index]["parent"] is not None:
        height -= joints[index]["offset"][1]
        index = joints[index]["parent"]
    return height


def main() -> None:
    capture = read_bvh(DATA / "mocap_walk.bvh")
    game = read_bvh(DATA / "game_skeleton.bvh")
    frames = len(capture["motion"])
    source = world_rotations(capture)
    scale = hip_height(game, "foot_l") / hip_height(capture, "LeftFoot")
    capture_root = columns(capture)[0]["position"]

    out = np.zeros((frames, sum(len(joint["channels"]) for joint in game["joints"])))
    world = {}
    for joint, cols in zip(game["joints"], columns(game)):
        name = joint["name"]
        parent = None if joint["parent"] is None else world[game["joints"][joint["parent"]]["name"]]
        if name in JOINT_MAP:
            world[name] = source[JOINT_MAP[name]]
            local = world[name] if parent is None else parent.inv() * world[name]
            axes = "".join(axis for axis, _ in cols["rotation"])
            out[:, [c for _, c in cols["rotation"]]] = local.as_euler(axes, degrees=True)
        else:
            # No performer joint: keep the parent's world rotation, with every channel at zero.
            world[name] = parent
        for axis, column in cols["position"].items():
            out[:, column] = scale * capture["motion"][:, capture_root[axis]]

    rows = []
    for frame in out:
        values = [f"{value:.6f}" for value in frame]
        rows.append(" ".join("0.000000" if value == "-0.000000" else value for value in values))
    OUTPUT.write_text(game["hierarchy"] + f"MOTION\nFrames: {frames}\nFrame Time: {capture['frame_time']}\n"
                      + "\n".join(rows) + "\n")
    print(f"Wrote {OUTPUT}: {frames} frames, root scaled by {scale:.7f}")


if __name__ == "__main__":
    main()
