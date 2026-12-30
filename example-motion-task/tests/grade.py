# The grader: tests/test.sh runs it as root, in the tests folder. It reads the retargeted clip,
# /home/agent/output/game_walk.bvh, checks it against every rule in RETARGET_SPEC.md, and writes
# 1 or 0 to reward.txt.
#
# The clip is data: this file's own BVH reader parses it, and nothing in it runs. The answer key
# is the two inputs, reference/mocap_walk.bvh and reference/game_skeleton.bvh, copies of the files
# the model got. Forward kinematics, written here in numpy, gives every capture joint's world
# rotation at every frame, and each mapped game joint's must match it. No retargeted clip is
# stored, so any sound answer passes, whatever its Euler branch or number layout.
import math
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

OUTPUT = Path("/home/agent/output/game_walk.bvh")
SOURCE = Path("reference/mocap_walk.bvh")
TARGET = Path("reference/game_skeleton.bvh")
REWARD_PATH = Path("reward.txt")

# RETARGET_SPEC.md's joint map: game joint -> performer joint. The game's twist joints have no
# performer joint, and the performer's Spine1 has no game joint.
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
UNMAPPED = ("upperarm_twist_01_l", "upperarm_twist_01_r")
# The joints each rig's hip height is measured down to.
TARGET_ANKLE, SOURCE_ANKLE = "foot_l", "LeftFoot"

# The clip is about 80 KB, and about 200 KB with 17 significant digits. Far bigger files are
# refused, and so are skeletons far bigger than any rig.
MAX_FILE_BYTES = 10_000_000
MAX_JOINTS = 1000

# Tolerances, from measurements. The spec asks for 6 decimals, so each written angle may be off
# by 5e-7 degrees (8.7e-9 rad), and the errors add down a chain of up to 7 joints: about 2e-7 rad
# at worst. The reference retarget measures 4.0e-8 rad, and 5.0e-7 cm on the root. Euler angles
# written in the wrong order put every joint off by 0.009 rad or more, leaving out Spine1 puts
# spine_02 off by 0.12 rad, and scaling the root by hip heights measured to the toes rather than
# the ankles moves it 0.25 cm. Offsets must match to the files' own 6 decimals, and Frame Time
# is copied, not recomputed.
ROTATION_TOL_RAD = 1e-5
POSITION_TOL_CM = 1e-4
OFFSET_TOL_CM = 1e-6
FRAME_TIME_TOL_S = 1e-9

CHANNEL_NAMES = ("Xposition", "Yposition", "Zposition", "Xrotation", "Yrotation", "Zrotation")
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
COUNT = re.compile(r"\d{1,9}")


class Fail(Exception):
    """The clip fails a check. The message says why."""


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    REWARD_PATH.write_text("0\n")
    sys.exit(0)


@dataclass
class Joint:
    name: str
    parent: int  # the parent's index in file order, -1 for the root
    offset: np.ndarray
    channels: tuple
    end_sites: list = field(default_factory=list)


@dataclass
class Clip:
    joints: list
    frames: int
    frame_time: float
    motion: np.ndarray  # frames by channels, in file order


def parse_bvh(text: str) -> Clip:
    """A BVH file, read strictly: its exact keywords, known channel names, finite numbers, and as
    many values as its frames times its channels."""
    tokens = text.replace("{", " { ").replace("}", " } ").split()
    position = 0

    def take() -> str:
        nonlocal position
        if position == len(tokens):
            raise Fail("the file ends early")
        position += 1
        return tokens[position - 1]

    def expect(word: str) -> None:
        found = take()
        if found != word:
            raise Fail(f"expected {word!r}, found {found[:40]!r}")

    def number(word: str) -> float:
        if not NUMBER.fullmatch(word) or not math.isfinite(float(word)):
            raise Fail(f"{word[:40]!r} isn't a finite number")
        return float(word)

    def count(word: str) -> int:
        if not COUNT.fullmatch(word):
            raise Fail(f"{word[:40]!r} isn't a count")
        return int(word)

    def offset() -> np.ndarray:
        expect("OFFSET")
        return np.array([number(take()) for _ in range(3)])

    joints = []

    def open_joint(parent: int) -> int:
        name = take()
        expect("{")
        joint_offset = offset()
        expect("CHANNELS")
        n = count(take())
        channels = tuple(take() for _ in range(min(n, 7)))
        if n > 6 or any(c not in CHANNEL_NAMES for c in channels) or len(set(channels)) < n:
            raise Fail(f"joint {name[:40]!r} has the channels {' '.join(channels)[:200]!r}")
        joints.append(Joint(name, parent, joint_offset, channels))
        if len(joints) > MAX_JOINTS:
            raise Fail(f"there are over {MAX_JOINTS} joints")
        return len(joints) - 1

    expect("HIERARCHY")
    expect("ROOT")
    stack = [open_joint(-1)]
    while stack:
        word = take()
        if word == "JOINT":
            stack.append(open_joint(stack[-1]))
        elif word == "End":
            expect("Site")
            expect("{")
            joints[stack[-1]].end_sites.append(offset())
            expect("}")
        elif word == "}":
            stack.pop()
        else:
            raise Fail(f"found {word[:40]!r} in the hierarchy")
    expect("MOTION")
    expect("Frames:")
    frames = count(take())
    expect("Frame")
    expect("Time:")
    frame_time = number(take())
    if frames == 0 or frame_time <= 0:
        raise Fail(f"{frames} frames with a Frame Time of {frame_time}")
    values = tokens[position:]
    width = sum(len(joint.channels) for joint in joints)
    if len(values) != frames * width:
        raise Fail(f"MOTION holds {len(values)} values, not {frames} frames of {width} channels")
    motion = np.array([number(value) for value in values]).reshape(frames, width)
    return Clip(joints, frames, frame_time, motion)


def read_output() -> Clip:
    # A regular file, not a symbolic link (which could point at the answer key), within the size
    # limit, that is UTF-8 text and valid BVH.
    if OUTPUT.is_symlink():
        fail(f"{OUTPUT} is a symbolic link")
    if not OUTPUT.is_file():
        fail(f"missing output file: {OUTPUT}")
    if OUTPUT.stat().st_size > MAX_FILE_BYTES:
        fail(f"{OUTPUT.name} is over {MAX_FILE_BYTES // 1_000_000} MB")
    try:
        text = OUTPUT.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        fail(f"{OUTPUT.name} isn't UTF-8 text")
    try:
        return parse_bvh(text)
    except Fail as exc:
        fail(f"{OUTPUT.name} isn't a valid BVH file: {exc}")


def axis_rotations(axis: str, degrees: np.ndarray) -> np.ndarray:
    """A turn about the X, Y or Z axis by each angle, as (frames, 3, 3) matrices for column
    vectors."""
    a = np.radians(degrees)
    c, s, one, zero = np.cos(a), np.sin(a), np.ones_like(a), np.zeros_like(a)
    rows = {
        "X": [[one, zero, zero], [zero, c, -s], [zero, s, c]],
        "Y": [[c, zero, s], [zero, one, zero], [-s, zero, c]],
        "Z": [[c, -s, zero], [s, c, zero], [zero, zero, one]],
    }[axis]
    return np.moveaxis(np.array(rows), -1, 0)


def kinematics(clip: Clip) -> tuple[np.ndarray, np.ndarray]:
    """Every joint's local and world rotation at every frame, as (frames, joints, 3, 3). A
    joint's local rotation is the product of its rotation channels in the order its CHANNELS line
    lists them, and its world rotation is its parent's times its own."""
    local = np.tile(np.eye(3), (clip.frames, len(clip.joints), 1, 1))
    column = 0
    for index, joint in enumerate(clip.joints):
        for channel in joint.channels:
            if channel.endswith("rotation"):
                local[:, index] = local[:, index] @ axis_rotations(channel[0], clip.motion[:, column])
            column += 1
    world = np.empty_like(local)
    for index, joint in enumerate(clip.joints):
        world[:, index] = local[:, index] if joint.parent < 0 else world[:, joint.parent] @ local[:, index]
    return local, world


def root_position(clip: Clip) -> np.ndarray:
    """The root's X, Y and Z position channels at every frame, as (frames, 3)."""
    root = clip.joints[0]
    columns = {channel[0]: i for i, channel in enumerate(root.channels) if channel.endswith("position")}
    if sorted(columns) != ["X", "Y", "Z"]:
        raise Fail("the root has no position channels")
    return clip.motion[:, [columns["X"], columns["Y"], columns["Z"]]]


def hip_height(clip: Clip, ankle: str) -> float:
    """The spec's hip height: minus the sum of the Y offsets from the root's child down to the
    ankle."""
    index = [joint.name for joint in clip.joints].index(ankle)
    height = 0.0
    while clip.joints[index].parent >= 0:
        height -= clip.joints[index].offset[1]
        index = clip.joints[index].parent
    return height


def angle_between(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The angle of the rotation from each matrix to the other, in radians. The Frobenius norm of
    their difference is 2√2·sin(θ/2), which stays accurate for tiny angles, unlike the trace."""
    distance = np.linalg.norm(a - b, axis=(-2, -1))
    return 2 * np.arcsin(np.minimum(distance / (2 * math.sqrt(2)), 1.0))


def skeleton_problems(clip: Clip, target: Clip) -> list[str]:
    """How the clip's hierarchy differs from the game skeleton's: joints, nesting and order,
    channels, offsets and End Sites."""
    names, expected = [j.name for j in clip.joints], [j.name for j in target.joints]
    if names != expected:
        missing = [n for n in expected if n not in names]
        extra = [n for n in names if n not in expected]
        if missing or extra:
            return [f"the joints aren't the game skeleton's: missing {missing[:8] or 'none'}, "
                    f"extra {[n[:40] for n in extra[:8]] or 'none'}"]
        first = next(i for i, (a, b) in enumerate(zip(names, expected)) if a != b)
        return [f"the joints aren't in the game skeleton's order: joint {first + 1} is {names[first]}, "
                f"not {expected[first]}"]

    def parent(c: Clip, joint: Joint):
        return c.joints[joint.parent].name if joint.parent >= 0 else None

    problems = []
    for got, want in zip(clip.joints, target.joints):
        if parent(clip, got) != parent(target, want):
            problems.append(f"{got.name}'s parent is {parent(clip, got)}, not {parent(target, want)}")
        if got.channels != want.channels:
            problems.append(f"{got.name}'s channels are {' '.join(got.channels)}, not {' '.join(want.channels)}")
        if np.abs(got.offset - want.offset).max() > OFFSET_TOL_CM:
            problems.append(f"{got.name}'s OFFSET is {got.offset.tolist()}, not {want.offset.tolist()}")
        if len(got.end_sites) != len(want.end_sites) or any(
                np.abs(g - w).max() > OFFSET_TOL_CM for g, w in zip(got.end_sites, want.end_sites)):
            problems.append(f"{got.name}'s End Site isn't the game skeleton's")
    return problems


def main() -> None:
    # 1. The answer key: the capture and the game skeleton, as the model got them, and the
    #    capture's world rotations by forward kinematics.
    source = parse_bvh(SOURCE.read_text())
    target = parse_bvh(TARGET.read_text())
    scale = hip_height(target, TARGET_ANKLE) / hip_height(source, SOURCE_ANKLE)
    _, source_world = kinematics(source)
    source_index = {joint.name: i for i, joint in enumerate(source.joints)}

    # 2. The clip, read strictly.
    clip = read_output()

    # 3. Every check, each printed, so a failed run shows everything that's wrong.
    failed = []
    problems = skeleton_problems(clip, target)
    for problem in problems[:12]:
        print(f"  skeleton: {problem}")
    if problems:
        failed.append("skeleton")
    else:
        print(f"  skeleton: the game skeleton exactly, {len(clip.joints)} joints")

    print(f"  frames: {clip.frames}, the capture has {source.frames}")
    if clip.frames != source.frames:
        failed.append("frames")
    print(f"  frame time: {clip.frame_time:.9g} s, the capture's is {source.frame_time:.9g} s")
    if abs(clip.frame_time - source.frame_time) > FRAME_TIME_TOL_S:
        failed.append("frame time")

    if problems:
        print("  rotations and root: not checked, as the clip isn't on the game skeleton")
        fail(f"the clip fails these checks: {', '.join(failed)}")

    frames = min(clip.frames, source.frames)
    local, world = kinematics(Clip(clip.joints, frames, clip.frame_time, clip.motion[:frames]))
    names = [joint.name for joint in clip.joints]
    worst_rotation = 0.0
    for name, performer in JOINT_MAP.items():
        # 4. Each mapped joint's world rotation is its performer joint's, at every frame.
        errors = angle_between(world[:frames, names.index(name)], source_world[:frames, source_index[performer]])
        worst_rotation = max(worst_rotation, errors.max())
        print(f"  world rotation of {name} against {performer}: max {errors.max():.2e} rad, at frame {errors.argmax() + 1}")
        if errors.max() > ROTATION_TOL_RAD:
            failed.append(f"{name}'s rotation")
    for name in UNMAPPED:
        # 5. Each joint with no performer joint keeps no rotation of its own.
        errors = angle_between(local[:frames, names.index(name)], np.eye(3))
        worst_rotation = max(worst_rotation, errors.max())
        print(f"  local rotation of {name}: max {errors.max():.2e} rad")
        if errors.max() > ROTATION_TOL_RAD:
            failed.append(f"{name}'s rotation")

    # 6. The root's path is the capture's, scaled by the ratio of hip heights.
    root_error = np.abs(root_position(clip)[:frames] - scale * root_position(source)[:frames]).max()
    print(f"  root position: max {root_error:.2e} cm from {scale:.7f} times the capture's")
    if root_error > POSITION_TOL_CM:
        failed.append("root position")

    print(f"Metrics: max_rotation_error_rad={worst_rotation:.3e} max_root_error_cm={root_error:.3e} "
          f"checks_failed={len(failed)}")
    if failed:
        fail(f"the clip fails these checks: {', '.join(failed)}")
    print("PASS")
    REWARD_PATH.write_text("1\n")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        fail(f"Unexpected grading error: {exc}")
