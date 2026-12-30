# The grader: tests/test.sh runs it as root, in the tests folder. It runs the model's
# frameObjects(), from /home/agent/output/frameObjects.js, on each hidden scene in
# reference/scenes.json, checks the camera it leaves against SPEC.md, and writes 1 or 0 to
# reward.txt.
#
# Two Node processes do the work. First export_scenes.mjs, which is ours and loads nothing of the
# model's, lists each scene's framed vertices and starting camera. Then run_model.mjs loads the
# model's code and reports the camera it leaves in each scene. That code could do anything, so
# sandbox.py runs it as an unprivileged user with a time limit, and every camera it reports is
# checked here against the vertices from the first process.
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

import sandbox

MODULE = Path("/home/agent/output/frameObjects.js")
SCENES = Path("reference/scenes.json")
REWARD_PATH = Path("reward.txt")
MARKER = "@@RESULTS@@"

# A framing module is a few kilobytes. Far bigger ones are refused.
MAX_MODULE_BYTES = 1_000_000
# All twelve scenes take about a second. Code that runs far longer, such as a loop that never
# ends, is stopped, and fails.
RUN_TIMEOUT_SEC = 120
# Node's permission model, on top of running as another user: the model's code may read only its
# own folder and three.js, which a link in that folder leads to, and may not write files or start
# processes or threads. Docker Desktop's x86_64 emulation on Apple Silicon makes Node load
# /proc/.reset, a one-line script of Docker Desktop's, as it starts, so that file may be read too.
NODE = ["node", "--experimental-permission", "--disable-warning=ExperimentalWarning",
        "--allow-fs-read={work}/*", "--allow-fs-read=/opt/js/*", "--allow-fs-read=/proc/.reset"]
THREE_JS = "/opt/js/node_modules"

# Tolerances. SPEC.md gives 1e-6 for the framing and for near and far. The exact camera meets
# every condition to about 1e-12 in double precision, and a centring found by bisection run until
# it converges still meets 1e-6. A bisection stopped after a dozen steps misses by about 1e-4, and
# a camera fitted to a bounding sphere or box, or to one field of view, by 0.01 or more.
NDC_TOL = 1e-6  # containment, centring and tightness, in normalized device coordinates
RELATIVE_TOL = 1e-6  # near and far
MATRIX_TOL = 1e-9  # each projection matrix entry, relative to the largest
UNCHANGED_TOL = 1e-12  # what framing mustn't change: the orientation, fov, aspect and zoom


class Fail(Exception):
    """One scene fails. The message says why."""


def fail(msg: str) -> None:
    print(f"FAIL: {msg}")
    REWARD_PATH.write_text("0\n")
    sys.exit(0)


def read_module() -> bytes:
    # A regular file, not a symbolic link (which could point at the grader's files).
    if MODULE.is_symlink():
        fail(f"{MODULE} is a symbolic link")
    if not MODULE.is_file():
        fail(f"missing output file: {MODULE}")
    if MODULE.stat().st_size > MAX_MODULE_BYTES:
        fail(f"{MODULE.name} is over {MAX_MODULE_BYTES // 1_000_000} MB")
    return MODULE.read_bytes()


def export_scenes() -> list[dict]:
    """Each scene's framed vertices and starting camera, from our own code alone."""
    out = subprocess.run(["node", "export_scenes.mjs", str(SCENES)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def run_model(module: bytes) -> list:
    """The camera the model's frameObjects() leaves in each scene, as run_model.mjs reports it."""
    files = {name: Path(name) for name in ("run_model.mjs", "build_scene.mjs")}
    files["frameObjects.js"] = module
    files["package.json"] = b'{"type": "module"}\n'
    result = sandbox.run([*NODE, "run_model.mjs"], files, timeout_sec=RUN_TIMEOUT_SEC,
                         stdin=SCENES.read_bytes(), links={"node_modules": THREE_JS})
    log = result.stderr.decode(errors="replace").strip()[-3000:]
    if result.status is None:
        fail(f"frameObjects() took longer than {RUN_TIMEOUT_SEC} s over the scenes")
    # The last marker line is the harness's. Anything else on stdout came from the model's code.
    lines = [line for line in result.stdout.decode(errors="replace").splitlines() if line.startswith(MARKER)]
    if not lines:
        fail(f"the model's code ended without reporting, with exit status {result.status}:\n{log}")
    try:
        results = json.loads(lines[-1][len(MARKER):])
    except json.JSONDecodeError as exc:
        fail(f"the report couldn't be read: {exc}")
    if isinstance(results, dict) and "error" in results:
        fail(str(results["error"])[:3000])
    if not isinstance(results, list):
        fail("the report isn't a list of cameras")
    return results


def number(value, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise Fail(f"the camera's {name} is {value!r}, not a finite number")
    return float(value)


def numbers(value, length: int, name: str) -> np.ndarray:
    if not isinstance(value, list) or len(value) != length:
        raise Fail(f"the camera's {name} isn't a list of {length} numbers")
    return np.array([number(v, name) for v in value])


def rotation(quaternion: np.ndarray) -> np.ndarray:
    """The rotation matrix of a unit quaternion (x, y, z, w): its columns are the camera's right,
    up and backward axes in the world."""
    x, y, z, w = quaternion / np.linalg.norm(quaternion)
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])


def projection(fov: float, aspect: float, zoom: float, near: float, far: float) -> np.ndarray:
    """PerspectiveCamera.updateProjectionMatrix()'s matrix, column by column, as three.js 0.187
    computes it with no view offset or film offset."""
    top = near * math.tan(math.radians(0.5 * fov)) / zoom
    height = 2 * top
    width = aspect * height
    left = -0.5 * width
    right, bottom = left + width, top - height
    x, y = 2 * near / (right - left), 2 * near / (top - bottom)
    a, b = (right + left) / (right - left), (top + bottom) / (top - bottom)
    c, d = -(far + near) / (far - near), -2 * far * near / (far - near)
    return np.array([x, 0, 0, 0, 0, y, 0, 0, a, b, c, -1, 0, 0, d, 0])


def check_scene(scene: dict, result) -> None:
    if not isinstance(result, dict):
        raise Fail("no camera was reported")
    if "error" in result:
        raise Fail(f"frameObjects() threw an error: {str(result['error'])[:1500]}")
    start = scene["camera"]

    # 1. Framing moves the camera and nothing else about it.
    for key in ("fov", "aspect", "zoom", "filmGauge", "filmOffset"):
        value = number(result.get(key), key)
        if abs(value - start[key]) > UNCHANGED_TOL * max(1.0, abs(start[key])):
            raise Fail(f"the camera's {key} changed from {start[key]} to {value}")
    if result.get("hasView") is not False:
        raise Fail("the camera has a view offset")
    q0 = np.array(start["quaternion"])
    q = numbers(result.get("quaternion"), 4, "quaternion")
    if min(np.abs(q - q0).max(), np.abs(q + q0).max()) > UNCHANGED_TOL:
        raise Fail(f"the camera turned: its quaternion changed from {q0.tolist()} to {q.tolist()}")
    position = numbers(result.get("position"), 3, "position")
    near, far = number(result.get("near"), "near"), number(result.get("far"), "far")
    matrix = numbers(result.get("projectionMatrix"), 16, "projectionMatrix")
    fov, aspect, zoom = start["fov"], start["aspect"], start["zoom"]

    vertices = np.array(scene["vertices"], dtype=float).reshape(-1, 3)
    if len(vertices) == 0:
        # 2. Nothing to frame: the camera stays exactly as it was.
        for name, got, want in (("position", position, start["position"]), ("near", [near], [start["near"]]),
                                ("far", [far], [start["far"]]), ("projection matrix", matrix, start["projectionMatrix"])):
            if np.abs(np.array(got) - np.array(want)).max() > UNCHANGED_TOL * max(1.0, np.abs(want).max()):
                raise Fail(f"nothing is framed, but the camera's {name} changed")
        print(f"  {scene['name']}: nothing framed, camera unchanged")
        return

    # 3. Each vertex in the camera's frame, then in normalized device coordinates.
    local = (vertices - position) @ rotation(q0)
    depth = -local[:, 2]
    if depth.min() <= 0:
        raise Fail(f"{int((depth <= 0).sum())} vertices are behind the camera")
    tan_y = math.tan(math.radians(fov) / 2) / zoom
    x = local[:, 0] / (depth * aspect * tan_y)
    y = local[:, 1] / (depth * tan_y)
    limit = 1 - scene["margin"]
    print(f"  {scene['name']}: x from {x.min():.6f} to {x.max():.6f}, y from {y.min():.6f} to {y.max():.6f}, "
          f"limit {limit:g}; near {near:.6g}, far {far:.6g}")

    # 4. In view with the margin, centred on both axes, and as tight as it can be.
    reach = max(-x.min(), x.max(), -y.min(), y.max())
    if reach > limit + NDC_TOL:
        raise Fail(f"vertices reach {reach:.6f} from the centre of the view, past the margin at {limit:g}")
    if abs(x.max() + x.min()) > NDC_TOL or abs(y.max() + y.min()) > NDC_TOL:
        raise Fail(f"not centred: x runs from {x.min():.6f} to {x.max():.6f}, y from {y.min():.6f} to {y.max():.6f}")
    if max(x.max(), y.max()) < limit - NDC_TOL:
        raise Fail(f"not as tight as it can be: the vertices reach {max(x.max(), y.max()):.6f}, not {limit:g}")

    # 5. Near and far from the nearest and farthest vertex, and the projection matrix updated.
    for name, got, want in (("near", near, 0.9 * depth.min()), ("far", far, 1.1 * depth.max())):
        if abs(got - want) > RELATIVE_TOL * want:
            raise Fail(f"{name} is {got:.9g}, not {want:.9g}")
    expected = projection(fov, aspect, zoom, near, far)
    if np.abs(matrix - expected).max() > MATRIX_TOL * np.abs(expected).max():
        raise Fail("the projection matrix doesn't match the camera's near and far: it wasn't updated")


def main() -> None:
    module = read_module()
    scenes = export_scenes()
    results = run_model(module)
    if len(results) != len(scenes):
        fail(f"{len(results)} cameras were reported for {len(scenes)} scenes")

    # Check every scene, and report each one, so a failed run shows everything that's wrong.
    passed = 0
    for scene, result in zip(scenes, results):
        try:
            check_scene(scene, result)
        except Fail as exc:
            print(f"  {scene['name']}: FAIL: {exc}")
        else:
            print(f"  {scene['name']}: pass")
            passed += 1

    print(f"Metrics: scenes_passed={passed}/{len(scenes)}")
    if passed == len(scenes):
        print("PASS")
        REWARD_PATH.write_text("1\n")
    else:
        fail("the camera isn't framed as SPEC.md asks in every scene")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:
        fail(f"Unexpected grading error: {exc}")
