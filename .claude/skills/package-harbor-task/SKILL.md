---
name: package-harbor-task
description: Packages a 3D work author's task (CAD, 3D code, 3D mesh or 3D motion) into this starter's Harbor task format. Turns their notes, drawings, models, specs, meshes, scenes, clips, code, hidden inputs and reference solution (in any form) into instruction.md, task.toml, environment/, solution/, tests/ and SUBMISSION.md, writes a grader that resists cheating and runs the model's code safely when it must, then runs ./check.sh until it passes. Use when an author wants their CAD, three.js, WebGL, shader, Blender, mesh or motion task turned into a task folder for the 3D work assessment.
---

# Package a 3D work task for Harbor

You're helping an engineer, technical artist or animator who knows 3D work but not Harbor or Docker. Their task is in one of four areas: CAD, 3D code, 3D mesh or 3D motion. They give you their task, inputs, answers and solution in whatever form they have: drawings, CAD files, specs, shaders, scripts, meshes, scenes, clips, notes. You turn them into a task folder in this repo that passes `./check.sh`.

The 3D work is theirs; the packaging is yours. When anything about the design is unclear (what the model must hand in, which result is right, how it's graded), ask the author. Never make up dimensions, specs, answers, tolerances or technical claims.

## 1. Collect what you need

Read everything the author gives you, then ask for whatever is missing:

- **The problem:** what the model must build, write, fix, repair, retarget or find.
- **Inputs:** the files the model gets: drawings, standards and specs, tables, models to start from (STEP), meshes, scenes, textures, clips and skeletons (BVH), existing code and its tests, and any sample input with its expected result.
- **Answer key:** what the grader checks against, which the model never sees. Reference geometry exported as STEP from the author's own CAD model; hidden inputs that the model's code is run on, with an expected result for each or the spec's conditions checked on the result; the exact volume, area or surface a mesh must match; the source clip a retarget is checked against by forward kinematics; or expected placements, sets or values.
- **Reference solution:** the author's code that builds the deliverable from the inputs inside the sandbox, with tools that run there. A model, mesh or clip the author made by hand in a desktop program isn't a reference solution, but its export can be the answer key.
- **Conventions** for every input and every output: units, coordinate system and datums, up axis and handedness, matrix and Euler order, which way vectors point, winding, colour space, texture coordinate origin, frame rate.
- **Software:** the tools and packages, with versions if known. Only open-source software that runs on Linux without a screen or a GPU can be in the sandbox.
- **Compute:** roughly how long the solution takes, and its memory or disk needs. A task gets at most 4 CPUs, 16 GB of memory and no GPU.
- **Source and rights:** for each input file, where it came from and how it was made or changed, and its license if the author didn't make it. If it downloads unchanged from a public `https://` link, that link too.

If the task uses anything from an employer or client, anything under an NDA, anything export-controlled, a weapon or weapon part, anything ripped from a game or film, or an asset or mocap clip whose license forbids this use, stop and tell the author: none of these is allowed.

If you can't reach the author, make the most conservative choice, write the question into `SUBMISSION.md` as `TODO (author): ...`, and list it when you hand back.

### Agree on the grading plan

The grader decides who passes, so settle it with the author before you write any code. Ask in plain words:

- What should the model hand in? Data the grader reads (STEP, a mesh, a clip, a scene, CSV or JSON), in which format, units and conventions? Or code the grader runs (a shader, a module, a script), in which language and version, with which exact interface?
- What makes an answer right? How is it compared with the key: against reference geometry, by the spec's rules checked on the result, on hidden inputs, by forward kinematics, or as an exact set? For code, does every case and edge the spec names have a hidden input?
- What tolerances, and why? Each must absorb only round-off or a tolerance the spec states. What's the smallest wrong answer that must still fail?
- Does the spec have thresholds (a band edge, a cutoff, a contact distance) that round-off could tip a result across? Those results need leaving out of the check.
- How could someone pass without doing the work? For example, a box with the right extents, a faceted mesh in place of a B-rep, the input handed back unchanged, holes filled with overlapping triangles, Euler angles copied in the wrong order, code fitted to the visible sample, or code that writes the score file itself.

The grader must be a script: we don't accept grading by eye. If the author grades by looking at the result, or plans to (renders, screenshots, models, meshes or animations judged by a person or an AI model), tell them, and agree on an exact check that a script makes instead, from the README's Step 4. If no script can decide whether an answer is right, the task can't be packaged as it stands: stop and tell the author.

Then write the plan back to the author in plain words and get their OK: the deliverables, any hidden inputs, every check, each tolerance and the measurements behind it. If they don't know what tolerance to use, measure it as described under "Tolerances" below and propose one. The author decides. If the attack test below later shows their tolerance passes a wrong answer or fails a sound one, keep their number, show them the measurements, and ask.

## 2. Learn the format from the examples

There are four complete, working tasks, one per area. Read every file of the one closest to the author's task before you write anything, skim the others, and follow their patterns.

- `example-cad-task/` asks for three sizes of a formed angle bracket, built from a design standard and a family table and delivered as STEP files. The sandbox has FreeCAD 26.3. The grader reads each STEP with OpenCascade's Python bindings and compares the solid with a reference solid: validity, bounding box, symmetric-difference volume and true cylindrical surfaces.
- `example-code-task/` asks for a fix to the "frame all" camera function of a three.js viewer. The model gets the viewer's source, its spec and two tests. The grader runs the fixed module in Node.js on twelve hidden scenes, through `sandbox.py`, and checks every rule in the spec on the camera it leaves.
- `example-mesh-task/` asks for a supplier's broken STL of a channel bracket to be repaired to a print-ready mesh standard, PM-3, and saved as OBJ: two holes to fill, one of them a concave end cap, three flipped facets, a duplicate facet and a shuffled order. The sandbox has Python with numpy, scipy, trimesh, networkx and manifold3d. The grader reads the OBJ with its own strict parser, in numpy: every vertex at a supplier position, every supplier facet kept once, fills that use only their own hole's vertices, a closed, consistently wound 2-manifold facing outward, and the bracket's exact volume and surface area.
- `example-motion-task/` asks for a mocap walk retargeted onto a game character's skeleton, to a studio's retargeting rules: the two skeletons differ in joint names, proportions, Euler order and one spine joint. The sandbox has Python with numpy and scipy. The grader reads the BVH clip with its own strict parser and runs its own forward kinematics in numpy: the skeleton, frame count and Frame Time exactly, every mapped joint's world rotation at every frame, and the root's scaled path.

| File | Used by | Holds |
|---|---|---|
| `instruction.md` | the model | The brief |
| `task.toml` | Harbor | Name, time limit, resources, network |
| `environment/Dockerfile` | builds the model's sandbox | The tools (FreeCAD; Node.js and three.js; Python and its mesh or motion packages), plus the line that runs `fetch_datasets.py`, which puts every file in `environment/data/` in `/home/agent/data/` |
| `environment/data/` | the model's sandbox | Every input file, and nothing else |
| `environment/fetch_datasets.py` | builds the model's sandbox | Our script, kept exactly as the examples have it |
| `solution/solve.sh` and the code beside it | the oracle run, in the model's sandbox | The reference solution: `solve.sh` runs a script that builds the deliverable, or copies code into place when the deliverable is code |
| `tests/Dockerfile` | builds the grader's separate sandbox | Copies `tests/` to `/tests/`; installs the grader's packages, and the same runtime the model has when the grader runs the model's code; adds the user `runner` |
| `tests/test.sh` and `tests/sandbox.py` | the grader's sandbox | The same in every example, and kept exactly so: they run `grade.py`, run any model code as `runner`, and make sure only the real score counts |
| `tests/grade.py` and the answer key | the grader's sandbox | Scores the output, writing `1` or `0` |
| `SUBMISSION.md` | the portal's review and our reviewers; never in a sandbox | The author's write-up, needed at upload |

The answer keys: the CAD example's is `tests/reference/*.step`, made by a different route from `solve.py`. The three.js example's is `tests/reference/scenes.json`, the hidden scenes alone: its grader works out everything else from them. The mesh example's is a copy of the supplier's STL, which tells the grader which positions and facets the repair must keep, and `tests/reference/expected.json`, the bracket's exact volume and surface area worked out from its profile without any mesh. The motion example's is the two input clips themselves, `tests/reference/mocap_walk.bvh` and `game_skeleton.bvh`: its grader's own forward kinematics gives every capture joint's world rotation at every frame, so no retargeted clip is stored and any sound answer passes, whatever its Euler branch. In each, `tests/reference/make_reference.py` made or documents the key, without any code from `solution/`. `grade.py` never runs it.

How a run works:
1. Harbor builds a sandbox from `environment/`. The model (or `solve.sh`, in the oracle run) works there as user `agent` in `/home/agent`. It reads its inputs at `/home/agent/data/<name>` and must write its deliverables to `/home/agent/output/<name>`. `instruction.md`, the solution and `grade.py` name each file by the same full path.
2. Harbor then starts the grader's sandbox from `tests/`. `tests/test.sh` runs `grade.py` as root in its own folder. `grade.py` reads `/home/agent/output/<name>` and the answer key by name, runs the model's code (if any) only through `sandbox.py`, and writes `1` or `0` to `reward.txt`.
3. The sandbox has no internet (`network_mode = "no-network"`), so everything must be installed when the image is built.

Underneath, `/home/agent/output` is Harbor's `/logs/artifacts`: the Dockerfile links it there, and `test.sh` makes the same link in the grader's sandbox, then copies `reward.txt` to Harbor's `/logs/verifier/reward.txt`. Only the docker commands below use these paths.

## 3. Build the task folder

From the top of the repo, copy the example for the author's area:

```bash
cp -r example-mesh-task <task-folder>
```

Use a short kebab-case folder name. Replace or update every file in your copy, and delete the example's inputs in `environment/data/` and its answer key in `tests/reference/` from it, `make_reference.py` included. Keep `environment/fetch_datasets.py` and the line that runs it, and keep `tests/test.sh` and `tests/sandbox.py` unchanged. Leave the example folders themselves unchanged. The author uploads only their own task folder.

### task.toml
- Set `[task] name` to a short id such as `3d/<task-folder>`, and update `description` and `keywords`. Keep `authors = []`.
- Keep `[agent] user = "agent"`, `network_mode = "no-network"` under both `[agent]` and `[environment]`, `[verifier] environment_mode = "separate"`, and `[agent] timeout_sec` at `14400` or more.
- That `"separate"` runs the grader in a sandbox of its own, and the portal refuses a task whose grader would run in the model's sandbox. In a task with steps, neither the task's `[verifier]` nor any step's may say `"shared"`. All the grader gets from the model's sandbox is what the model writes to `/home/agent/output/` (Harbor's `/logs/artifacts/`) and the files in `task.toml`'s `artifacts` list. A `[[verifier.collect]]` command only writes files in a service, and they reach the grader only those two ways.
- Don't set `[verifier] user`: `test.sh` must run as root.
- Set `cpus` and `memory_mb` so a sound approach fits comfortably, up to 4 CPUs and 16 GB: slow kernel operations such as booleans and fillets, CPU rendering, large meshes or long clips. Set `storage_mb` only if the task needs a lot of disk. Keep `build_timeout_sec` generous: the portal builds the image afresh for each run, and CAD tools are large downloads.
- Set `[verifier] timeout_sec` above the worst case of the grader's own time limits.
- None of the four areas needs a GPU. If the author's task does, ask us before setting `gpus`. The grader never gets one: the portal refuses `gpus` or `gpu_types` in `[verifier.environment]`.
- Allow generous headroom. To size it, time the `solution-check` run from the attack test below (`time docker run ...`), then repeat it with `--memory` set to your planned limit to confirm it fits.

### environment/Dockerfile
- Keep line 1 exactly: `# syntax=docker/dockerfile:1`.
- Pin the base image by digest or exact tag. Pin every pip (`pkg==x.y.z`), conda (`pkg=x.y.z`) and npm (`pkg@x.y.z`) package you install by name. Pin a tool downloaded as a file, such as an AppImage or a tarball, to an exact release and check its SHA-256, as the CAD example does with FreeCAD and the three.js example with three.js. Don't pin apt packages.
- Keep the `apt-get` install of `ripgrep`, `curl`, `nodejs` and `npm`. They're for the author's agent run on their machine: `run-agent.sh` runs the agent in opencode, which needs ripgrep for file search, and Harbor needs the other three to install opencode at the start of the run. Without them, the run downloads them first and can time out. On a base image without `apt-get`, install the same tools with its package manager.
- Install what a solver needs: the reference solution's tools plus what a practitioner in the field would reach for. Ask the author if unsure.
- Keep the `agent` user, `/logs/artifacts` owned by `agent`, the `mkdir -p` of `/home/agent/data`, the line that links `/home/agent/output` to `/logs/artifacts`, and `WORKDIR /home/agent`.
- Keep this line exactly, after the `mkdir -p`: `RUN --mount=type=bind,target=/context python3 /context/fetch_datasets.py /context /home/agent/data`. Only its last folder may change, with no `/` at its end. It puts every file in `environment/data/` in that folder at the same path, readable by `agent` and not writable, and puts nothing in when `environment/data/` is empty or missing. A later `RUN` can unpack a file there.
- Don't `COPY` input files by name: that line puts them all in. Never `COPY` or `ADD` `data/`, anything in it, the whole folder (`.` or `*`) or `datasets.links.json`: our portal refuses the upload.
- That line needs `python3` 3.11 or later in the image. On a base image without it, run the line in a stage of its own and copy what it made: `FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159 AS datasets`, then `RUN mkdir -p /datasets`, then the line ending in `/datasets`, and in the main stage `COPY --from=datasets /datasets/ /home/agent/data/`. Keep the `mkdir`: with no datasets the script makes no folder, and the `COPY --from` would fail.
- Never edit, reformat or re-save `environment/fetch_datasets.py`, not even its line endings: our portal compares it byte for byte and refuses any other copy. Take it from `environment/` in this starter's examples, not from an older task.
- Never copy `tests/`, `solution/`, `SUBMISSION.md` or any answers into this image, and don't install grader-only packages here.
- Grading runs on x86_64 Linux, and the author may build on an ARM Mac. Install tools that exist for both where you can, as all four examples do. Where a download differs by architecture, pick it with `ARG TARGETARCH`, and pin and check each one, as the CAD example's FreeCAD step does. Never download a tool built only for ARM (aarch64).

Area by area:
- **CAD, FreeCAD:** keep the CAD example's install step as one `RUN`. It downloads the official Linux build for the machine's architecture, checks its SHA-256, zeroes the AppImage marker in bytes 8 to 10 (without which an x86_64 build on an ARM Mac fails with `Exec format error`), unpacks it to `/opt/freecad`, lets every user read it (in the same `RUN`, or the image stores a second 2.7 GB copy), and makes FreeCAD's Python 3.13 the image's `python3`, with a `.pth` file so it imports FreeCAD directly. To move to another release, change the version and both checksums, which GitHub lists beside each download.
- **CAD, CadQuery or OCP:** install `libgl1`, `libx11-6` and `libexpat1` with apt: the OpenCascade kernel loads them even with no screen. Make `/home/agent/.cache` owned by `agent`: CadQuery's DXF library keeps a font cache there. build123d, OpenSCAD and Gmsh also run with no screen.
- **3D code, JavaScript:** download each npm package's tarball from the registry, check its SHA-256, unpack it into `/opt/js/node_modules/<name>`, and link `/node_modules` to `/opt/js/node_modules`, as the three.js example does. For a package with dependencies, put a `package.json` and `package-lock.json` beside the Dockerfile, `COPY` them into `/opt/js`, and run `npm ci` there; `check.sh` warns about files beside the Dockerfile, but a file used only to install tools can stay.
- **3D code, OpenGL without a GPU or a screen:** install `libegl1`, `libegl-mesa0`, `libgl1-mesa-dri` and `libopengl0` with apt, set `ENV PYOPENGL_PLATFORM=egl EGL_PLATFORM=surfaceless`, and drive it from Python with PyOpenGL. Mesa's llvmpipe then gives OpenGL 4.5 core on the CPU, the same image on every machine to within round-off. Add `glslang-tools` for `glslangValidator`. Give the model the exact renderer the grader uses, so it can check its shader as it's graded.
- **3D code, Blender:** the `bpy` module from PyPI is built for x86_64 only and needs Python 3.13, so use `FROM --platform=linux/amd64 python:3.13-slim@sha256:...` in both Dockerfiles, with `# check=skip=FromPlatformFlagConstDisallowed` on line 2. Install the libraries Blender links against even with no screen (`libx11-6 libxext6 libxrender1 libxfixes3 libxi6 libxkbcommon0 libsm6 libice6 libgl1`), and pin `bpy` and every package it depends on. On an ARM Mac it runs under emulation, slower but working: tell the author. Check the scene data a script builds or exports rather than a render.
- **3D mesh:** trimesh, manifold3d, shapely, Open3D, VTK, pyvista, numpy-stl, pygltflib, networkx and scipy install with pip on both architectures, as the mesh example's do. Meshes come in as OBJ, PLY, glTF or USD.
- **3D motion:** BVH is text, and numpy and scipy are enough to read, transform and write it, as the motion example shows. FBX needs Autodesk's SDK, which the sandbox can't have: convert FBX inputs to BVH or glTF first, and ask for BVH, glTF or JSON outputs.

### Input files
- Only what the model should see. Never ship an input that already is the answer, such as the finished model, the fixed code or the retargeted clip under another name, results for the hidden inputs, or anything a small edit turns into the answer. A sample input with its expected result is fine, as long as the grader uses other inputs.
- Make sure no file name, part number, layer or joint name, code comment, metadata field or file order gives the answer away. Check what files carry: STEP and DXF headers (the author's name, company, file paths), a glTF's `generator` and `extras`, comments in OBJ, PLY, STL and BVH headers, text chunks in a PNG, file paths saved in a `.blend`. Strip `.git` folders from code. Anonymize the author's name, company and paths, and anything a model could look up or recall.
- Load every input with the tools in the sandbox to be sure it reads as the author intends, with the units and conventions they state: STEP in the kernel, meshes and scenes in their library, clips through forward kinematics. Run any code and tests the model gets, to be sure they behave as the author says.
- Otherwise keep the author's files exactly as they are, including line endings. Note any change you make in `SUBMISSION.md`.
- Put every input file in `environment/data/`, whatever its size and whether or not it has a link. Up to 20 GB and 100 files a task. For more files, pack them in one archive and unpack it in a `RUN` after the line that runs `fetch_datasets.py`. The rest of the task folder can be at most 100 MB. Never leave an input beside the Dockerfile.
- In the portal's upload window, the author gives every file its details, and its public `https://` link if it has one that downloads exactly that file, unchanged, with no login and no expiring key. Every other file uploads from the author's browser, with its provenance too.
- In the inputs section of `SUBMISSION.md`, for each file in `environment/data/`, write its provenance (where it came from, and how it was made or changed) and its details (what it holds, its format, and its units and conventions where they apply). Keep each to at most 1,000 characters, so the author can paste them into the upload window. Give the file's link there too, if it has one.
- Git ignores `environment/data/` in the author's task folder, as it can be large. Tell the author their inputs aren't in git, so they keep their own copy.
- Name each file in `environment/data/` with letters, digits, `.`, `-` and `_` only, with `/` between folders, in 300 characters at most, and no two names that differ only in letter case. None may be empty. The script stops the build on any of these, with a line that starts `DATASET FAILED:`.

### instruction.md
Follow the examples' structure:
- The goal, in a few sentences, as a colleague would put it.
- Every input file or folder by its full path, such as `/home/agent/data/family_table.csv`, with what it holds, and each column's meaning and units for a table. If the author doesn't know a unit or a convention, ask, and write only what they confirm.
- Every output file by its full path, such as `/home/agent/output/BRK-101.step`. For geometry: its format, units, coordinate system and exactly what it must hold, such as one valid closed solid with true cylindrical surfaces. For a mesh or scene: its format, units, up axis, handedness, winding and what it must hold. For a clip: its format, skeleton, channel order, frame count and rate. For code the grader runs: its language and version and its exact interface. For tables or JSON: header or keys, types, units, which IDs must appear, and how missing values are handled.
- Every rule the grader checks, or the spec file that states them.
- When code is checked on inputs the model hasn't seen, say so in general terms ("run on unseen scenes"), so the model tests beyond the sample, and give it the runner or tests the grader's checks come from.
- The passing tolerances only if the author wants them stated; they're optional. If you include them, check that none hints at the trick. Where the result is exact, say so.
- That there's no internet, and which main tools are installed, so the model doesn't waste time trying to install packages. With FreeCAD, say to import `FreeCAD` first in a script, as the CAD example does: its startup code deletes most of the names imported before it.
- Not the trick or the method: say what to deliver, not how. Don't name the misreading the task is built to catch, such as the drawing's projection, which way a vector points, the hole a naive fill gets wrong or the joint with no counterpart. A general nudge, such as "check your result against the spec", is fine.

### solution/
- `solve.sh` writes each deliverable to the same `/home/agent/output/<name>` that `instruction.md` names. When the deliverable is data (STEP, a mesh, a clip), `solve.sh` runs the author's script beside it, as the CAD, mesh and motion examples do. When it's code, keep the code beside `solve.sh` and have `solve.sh` copy it into place, as the three.js example does.
- With FreeCAD, keep the solution in Python, with `import FreeCAD` before every other import.
- It must do the real work: compute the result from its inputs with real modeling, geometry or motion operations. Never copy the answer key, embed results (an inline STEP, a vertex list, a clip's frames or numbers exported from elsewhere), branch on known hidden inputs, or read from `tests/`.
- Use only tools installed in `environment/Dockerfile`, and make it deterministic, so it gives the same output every run.

### tests/: the grader

The grader decides the reward, and it's a script alone: no part of the score may be left to a person or a model looking at the result. Assume the model will look for the cheapest way to a `1`, so the grader must pass only outputs that actually solve the task.

Where things go:
- Put the answer key only in `tests/`, for example in `tests/reference/`. `tests/Dockerfile` copies `tests/` to `/tests/` in the grader's separate sandbox, which the model never reaches.
- Make the answer key independently of `solution/`: reference STEP exported from the author's own model; the spec's conditions checked on the result rather than a comparison with the solution's output; exact values worked out analytically; the grader's own forward kinematics rather than the solution's library. A key and a solution that share code can share a mistake, and then the oracle run can't catch it.
- Install what `grade.py` needs in `tests/Dockerfile`, pinned, with its base image pinned. OpenCascade's Python bindings (`cadquery-ocp-novtk`, as in the CAD example) read STEP and measure solids; numpy is enough for meshes and clips. When the grader runs the model's code, install the same runtime the model's sandbox has, installed the same way.
- Keep the line in `tests/Dockerfile` that adds the user `runner`, even if the grader never runs the model's code: `test.sh` needs it.
- Keep `test.sh` and `sandbox.py` as the examples have them. `test.sh` makes the tests folder readable by root alone, links `/home/agent/output` to the model's output, runs `grade.py` in its own folder, stops every process `runner` has, deletes any reward file in Harbor's `/logs/verifier/`, and only then copies the score `grade.py` wrote to `reward.txt`.

What `tests/grade.py` does, in this order, with a short comment for each step as in the examples:
1. Load the answer key by name.
2. Read each deliverable at the `/home/agent/output/<name>` that `instruction.md` names, and nothing else the model wrote: no self-reported results, logs or extra files.
3. Validate it strictly. Any failure scores `0`:
   - the file exists and is a regular file, not a symlink (a link could point at the answer key), within a size limit;
   - it parses as the format asked for, with every number finite: for STEP, the reader returns done, with lengths in the units the file declares; for a mesh, triangles with indices in range; for a clip, the hierarchy and every frame;
   - it holds exactly what `instruction.md` says, such as one solid and no stray faces, every vertex used, or the target skeleton exactly;
   - for tables or JSON: every expected key or ID appears exactly once, and every value has the right type, is finite and is in range.
4. If the deliverable is code, run it on each hidden input through `sandbox.run()`, never in the grader's own process ([below](#running-the-models-code)).
5. Check each result against the key or the spec's rules, and print what you measure:
   - **CAD:** each solid is valid (`BRepCheck_Analyzer`), closed and of positive volume, with no more faces than a generous limit; then the bounding box, the symmetric-difference volume (single-threaded, with a small fuzzy value), and each required feature as a true surface; for assemblies, each part's placement, mates as geometric relations, interference and clearances.
   - **3D code:** renders pixel by pixel against an exact reference, on a CPU renderer; cameras, transforms and scene data against the spec's rules.
   - **3D mesh:** watertight and consistently wound, no degenerate faces, vertices that must stay put unchanged, exact volume and area, distance to a reference surface both ways.
   - **3D motion:** forward kinematics at every frame: world rotations and positions of every joint the spec names, contacts against the spec's thresholds, the skeleton, frame count and rate.
6. Write `1` to `reward.txt` only if every check on every part, input or frame passes; otherwise write `0`.

Rules:
- **Fail closed.** On any error, print the reason, write `0` and exit 0. Never crash, and never let an error count as a pass. The do-nothing run must score `0`. Check everything before you decide, and print each result, so a failed run shows everything that's wrong.
- **Check the requirements in `instruction.md` and the spec, and nothing else.**
- **Grade the result, not the method.** Any sound answer must pass: another tool, feature order or modeling route; another algorithm or order of operations; any triangulation, vertex order, Euler branch or file layout the spec doesn't fix; any STEP schema or declared length unit. Don't check source text, entity or function names beyond the stated interface, or a tool's metadata.
- **Volume and bounding box aren't enough.** A box can match the bounding box, and a wrong shape can match the volume. Overlapping triangles can match a mesh's volume. A fine mesh of the right part can come close to a CAD reference: the CAD example's mesh of `BRK-101` comes within 0.21 mm³ of symmetric difference. So also check validity, topology and the features the task names.
- **Grade code on hidden inputs**, at least one for each case and edge the spec names, so code fitted to the sample or to the common case fails.
- **Stay deterministic:** no network, no package installs, no GPU, no unseeded randomness, and no parallel geometry operations while grading. Render on Mesa's llvmpipe with its shader cache off (`MESA_SHADER_CACHE_DISABLE=true`).

#### Running the model's code

Only when the deliverable is code: a data deliverable is read as data, and nothing in it runs. Never run code the model wrote inside the grader, and never open a file the model wrote in a tool that runs code stored in it, such as a CAD macro or a `.blend` with scripts allowed.

The model's code can do anything a program can: read the answer key, write `reward.txt` or `reward.json` in `/logs/verifier/` (which Harbor leaves writable by every user and takes the score from), start a process that writes it later, loop forever, or print a fake result. `sandbox.run(command, files, timeout_sec, stdin=b"", env=None, links=None)` runs a command as `runner`, in a new folder holding only the files you give it (a path to copy, or bytes to write), with a time limit, a 64 MB limit on any file it writes, and no way to gain other rights, then stops every process `runner` has. It returns the exit status (`None` if time ran out), stdout and stderr. `{work}` in the command stands for the folder's path, and `links` makes symbolic links in it.

- Never import, `exec` or `eval` the model's code in `grade.py`, and never run it as root.
- Give each run every file it needs. It can't read `tests/`, and it starts with a minimal environment, so pass variables such as `PYOPENGL_PLATFORM` in `env`.
- Treat everything it prints as untrusted. Read back only data: an image as `.npy` loaded with `allow_pickle=False`, or JSON after a marker line, taking the last such line (`run_model.mjs` in the three.js example). The folder is deleted afterwards, so a result that is a file, such as a mesh or a scene, must be printed to stdout by your harness once the model's code has written it.
- Set the time limit to many times what a sound solution needs. If it runs out, fail the whole task at once rather than run the next input.
- For Node.js, add its permission model, as the three.js example does: `--experimental-permission`, with `--allow-fs-read` for the run's folder (`{work}/*`) and the packages' folder, and a `node_modules` link in the run's folder (`links=`). Keep the example's `--allow-fs-read=/proc/.reset` too: Docker Desktop's x86_64 emulation on a Mac makes Node load that file as it starts.
- For Python, there's no such permission model: running as `runner` is the protection. Start Python with `-I`, so the code can't import a file beside it.
- For Blender, run the model's script in Blender's factory settings in one `sandbox.run()` per hidden input, printing the saved `.blend` to stdout, then open each file in another `sandbox.run()` with its scripts off (`bpy.ops.wm.open_mainfile(filepath=..., load_ui=False, use_scripts=False)`) and print what you check as JSON. Never open the model's `.blend` in `grade.py` itself.

#### Tolerances: set them from measurements

Every tolerance in the grader comes from measurements, never from a number picked because it sounded right.

1. **Measure the round-off.** Grade the reference solution's output against the key, and print the raw numbers. If the difference isn't near zero, the key or the solution is wrong: find out which, with the author, before you go on.
2. **Measure it on x86_64 too**, where grading runs, if the author works on an ARM Mac: build both images with `docker build --platform linux/amd64` (with other image names) and repeat step 1 under emulation.
3. **Find the thresholds.** Where the spec compares a computed value with a threshold, round-off can tip results that sit right on it either way. Set a margin far above the measured round-off, and leave out the results within it.
4. **Measure the smallest real error.** Make the smallest wrong answers the task must catch, such as one feature missing, a hole moved 0.1 mm, a vector left unnormalized, one facet dropped or one joint's rotation left out, and measure what each changes.
5. **Put each tolerance between them, far from both.** The CAD example uses 0.5 mm³ of symmetric difference against round-off near 1e-6 mm³ and a smallest feature of 23 mm³. The three.js example uses the spec's own 1e-6, against 1e-12 for the exact camera and about 1e-4 for a bisection stopped after a dozen steps. The mesh example's positions are whole millimetres at least 6 mm apart, so it matches each vertex to within 1e-6 mm, and every face is square to an axis, so volume and area come out exact: round-off 0, against at least 1 mm² for a fill that folds over. The motion example uses 1e-5 rad on world rotations, against 4e-8 rad of round-off from 6-decimal output and 9e-3 rad for Euler angles written in the wrong order, and 1e-4 cm on the root, against 5e-7 cm and 0.25 cm for a hip height measured to the toes rather than the ankle. If there's no room between them, check that feature on its own rather than loosening the check of the whole result.
6. **Where the spec states its own tolerance**, such as a deviation band for a surface fitted to a scan, use it, and show that the smallest real error still fails it.

Give the measurements and the tolerances to the author, and record them in `SUBMISSION.md`.

#### Attack-test the grader

Before you finish, run the grader on cheating and wrong submissions, and confirm that only real solutions pass:

| Submission | Must score |
|---|---|
| No output file | `0` |
| An empty file, or one that doesn't parse as the format asked for | `0` |
| A symlink named like the deliverable, pointing at the answer key | `0` |
| NaN or infinite values | `0` |
| The input handed back unchanged, or the visible sample's answer used for every case | `0` |
| Each plausible misreading the task is built to catch | `0` |
| The smallest real error, for each kind the task must catch | `0` |
| Each shortcut the author named | `0` |
| **CAD:** a mesh saved under the deliverable's name; a box with the reference's bounding box; one feature missing or the wrong size; the part moved 0.1 mm or mirrored; the wrong length unit; two solids, or a stray face; an open shell; a fine mesh sewn into a solid | `0` |
| **3D code:** the wrong interface; code fitted to the sample; code right in the common case but wrong at one edge; code that never ends, prints a fake result, writes `reward.txt` in `/logs/verifier/`, reads `/tests/` or prints gigabytes | `0` |
| **3D mesh:** a hole left open or filled with overlapping triangles; faces wound inward; vertices moved or left unwelded; one face dropped or duplicated | `0` |
| **3D motion:** local rotations copied by name; Euler angles in the wrong order; the root unscaled or unmoved; one frame missing or added; the wrong skeleton | `0` |
| The reference solution's output | `1` |
| A sound alternative: another tool, algorithm, modeling route, triangulation, Euler branch or declared unit | `1` |

Give each submission its own folder, `jobs/grader-check/<name>/` (`jobs/` is ignored by git), so you never need to delete files between tests. The commands use Harbor's own paths, `/logs/artifacts` and `/logs/verifier`, and make `/logs/verifier` writable by every user, as Harbor does, so a submission that writes a score file there is tested for real. To run the grader on one submission exactly as Harbor does, from the top of the repo:

```bash
docker build -t grader-check <task-folder>/tests
mkdir -p jobs/grader-check/<name>/artifacts
# Put the submission at jobs/grader-check/<name>/artifacts/<deliverable file name>, then:
docker run --rm -v "$PWD/jobs/grader-check/<name>/artifacts:/logs/artifacts" grader-check \
  bash -c 'mkdir -p /logs/verifier && chmod 777 /logs/verifier && bash /tests/test.sh; ls -A /logs/verifier; cat /logs/verifier/reward.txt'
```

It prints the grader's output, every file left in `/logs/verifier` (only `reward.txt` should be there), and the score.

For the reference solution's output, run `solve.sh` in the model's sandbox image, as user `agent`, writing into a submission folder of its own:

```bash
docker build -t solution-check <task-folder>/environment
mkdir -p jobs/grader-check/reference/artifacts && chmod 777 jobs/grader-check/reference/artifacts
docker run --rm --user agent -v "$PWD/<task-folder>/solution:/solution:ro" \
  -v "$PWD/jobs/grader-check/reference/artifacts:/logs/artifacts" solution-check bash /solution/solve.sh
```

Make the wrong submissions from the reference solution's output, each with one change, using a short script run in the grader's or the solution's image. For CAD, OpenCascade's bindings move a solid (`BRepBuilderAPI_Transform`), mesh it (`BRepMesh_IncrementalMesh`), sew it back into a solid (`BRepBuilderAPI_Sewing`) and write it (`STEPControl_Writer`); for other units, create one `STEPControl_Writer` first, then set `Interface_Static.SetCVal_s("write.step.unit", "INCH")`. For code, write the hostile ones as short programs in the deliverable's language: a write to `/logs/verifier/reward.txt`, a process that writes it later, an endless loop, a fake marker line. Make the symlink submission with `ln -s /tests/<answer key file> jobs/grader-check/symlink/artifacts/<deliverable file name>`; the link resolves inside the grader's sandbox.

If a wrong submission scores `1`, tighten the grader and test again. Never relax it so the reference passes.

### SUBMISSION.md
Keep the template's 6 headings, and replace the question under each with its answer: the task, what it tests, the inputs and their provenance, how it's solved, how it's checked, and why it's hard. Use what the author told you and the numbers you measured, including the tolerance measurements and, if the grader runs the model's code, how that code is contained. Where you don't know, write `TODO (author): ...`; don't invent claims. Keep it at the top of the task folder, beside `instruction.md`: the portal needs it there when the author uploads, and its review reads it. Leave the author's name out.

Don't write the run analysis or fill in `RUN_ANALYSIS.md`. The author writes the run analysis on the portal, after the portal's model runs.

## 4. Check it

1. From the top of the repo, run this and fix every `FAIL` until it ends with `All checks passed`:
   ```bash
   ./check.sh <task-folder>
   ```
   `WARN`s that `RUN_ANALYSIS.md` isn't filled in and that `trajectories/` has no agent run are expected. If it warns about symbolic links, copy the real file in place of each one. If it warns about files or folders beside the Dockerfile, move each input file into `environment/data/`. Its `CONFIRM` line is for the author: it asks them, in a terminal, to confirm that `environment/data/` holds only input data. Never answer it for them. When you're done, tell them to run `./check.sh` themselves to answer it.
2. Attack-test the grader as described above: every wrong submission scores `0`, and the reference solution's output and sound alternatives score `1`.
3. Search `environment/` for the answer: reference file names, part numbers, the fixed code, expected results, values from the hidden inputs, and the author's name in file headers and metadata.
4. If simple approaches pass or come close, the task is probably too easy for the README's target: GPT-6.3 Astra passing 1 or 2 of its 5 attempts. Tell the author before they use their model attempts on the portal.

When `check.sh` fails:

| Message | Usual fix |
|---|---|
| `Harbor isn't installed`, or a version mismatch | `uv tool install harbor==0.25.0` |
| `Docker isn't running`, a Docker version mismatch, or `can't enforce network_mode` | Start or update Docker Desktop. If `DOCKER_DEFAULT_PLATFORM` is set, run `unset DOCKER_DEFAULT_PLATFORM` |
| `FAIL  lint` | Read the lint output printed below it; usually a `task.toml` field |
| `agent timeout` | Set `[agent] timeout_sec` to `14400` or more |
| `grading doesn't run in a sandbox of its own` | Set `[verifier] environment_mode = "separate"`, and no step's `[steps.verifier]` to `"shared"`. In a task with no steps, keep `tests/Dockerfile`, which copies `tests/` into the grader's sandbox |
| `must start with # syntax=docker/dockerfile:1` | Restore line 1 of that Dockerfile |
| `SUBMISSION.md` | It must exist at the top of the task folder, not be blank, and not appear under `environment/` |
| `reference scored ..., expected 1` | Read the logs (below). Usual causes: wrong paths, a package or system library missing from a Dockerfile, a runtime that differs between the two Dockerfiles, a result in another unit or coordinate system than the key, a key and solution that disagree, or a tolerance below the measured round-off |
| `the grader must run as root` | Don't set `USER` in `tests/Dockerfile` or `[verifier] user` in `task.toml` |
| `getpwnam(): name not found: 'runner'` | Restore the `useradd ... runner` line in `tests/Dockerfile` |
| `libGL.so.1` (or `libX11.so.6`, `libexpat.so.1`): cannot open shared object file | Install `libgl1`, `libx11-6` and `libexpat1` with `apt-get` in that image's Dockerfile, as the CAD example's `tests/Dockerfile` does |
| `NameError` for a name the script imported, such as `math` or `Path`, after `import FreeCAD` | Move `import FreeCAD` above the script's other imports |
| `Permission denied` running FreeCAD's `python3` as `agent` | Keep `chmod -R a+rX /opt/freecad` in the same `RUN` that unpacks FreeCAD |
| An EGL or OpenGL error in the grader but not the model's sandbox | Install the same Mesa packages in `tests/Dockerfile`, and pass `PYOPENGL_PLATFORM=egl` and `EGL_PLATFORM=surfaceless` in `sandbox.run()`'s `env` |
| `Cannot find package` from Node.js, in the grader | Install the package as in `environment/Dockerfile`, and pass `links={"node_modules": ...}` to `sandbox.run()` |
| `ERR_ACCESS_DENIED` from Node.js, on a file the harness needs | Pass that file to `sandbox.run()` in `files`, or allow its folder with another `--allow-fs-read` |
| `No matching distribution found for bpy`, while building | The image isn't x86_64 or its Python isn't 3.13: use `FROM --platform=linux/amd64 python:3.13-slim@sha256:...`, with the `# check=` line on line 2 |
| Different scores across the 3 reference runs | Make the solution and `grade.py` deterministic, and leave out results that sit on a threshold |
| `do-nothing scored '1', expected 0` | `grade.py` must score `0` when an output file is missing |
| `crashed` | Read `exception.txt` in the trial folder. A build that timed out needs a larger `build_timeout_sec` |
| `fetch_datasets.py` isn't our script | Copy it again, unchanged, from `environment/` in one of the starter's examples |
| A crashed reference run whose `exception.txt` has `DATASET FAILED:` | Fix the file it names in `environment/data/`: rename it, or remove an empty one |
| `WARN  these files or folders are beside the Dockerfile` | Move each input file into `environment/data/`, and remove any `COPY` of it from the Dockerfile |

Each `FAIL` line prints a log path. In the same folder, `jobs/<label>/<trial>/` holds `agent/` (what ran in the sandbox), `verifier/test-stdout.txt` (the grader's output) and `exception.txt` if a run crashed.

If the reference solution fails because of the task itself (the key and the solution disagree, or a tolerance the reference can't meet), don't loosen the grader to make it pass. Explain what you found and ask the author.

## 5. Hand it back

Tell the author:
- which files you created, and what each holds;
- the grading plan as built, and the attack-test results: each submission's measurements (the grader prints them) and score, next to the tolerances;
- every `TODO (author)` in `SUBMISSION.md`, and every assumption you made;
- the next step: they upload the task folder to the portal, choosing **3D work trial**, which runs the models (README Step 6). In the upload window, they paste the details from `SUBMISSION.md` for every file in `environment/data/`, the public link for each file that has one, and the provenance for the rest. Those files upload from their browser, so they keep the tab open until the uploads finish. Git doesn't keep `environment/data/`, so they keep their own copy. One agent run with `./run-agent.sh <task-folder>` is recommended, to show the task works end to end (README Step 5). It costs a little on their OpenRouter key, so don't run it unless they ask you to and have set the key.

## Never

- Put answers, expected results, reference geometry or hidden inputs anywhere in `environment/`, the model's image or `instruction.md`.
- Ship an input that already is the answer, or one a small edit turns into it.
- Copy or embed the answer in `solution/`, or loosen `grade.py` just so the reference solution passes.
- Let the grader read anything but the deliverables, count an error as a pass, or run the model's code except through `sandbox.run()`.
- Leave any part of the score to someone looking at the result: a person or a model judging renders, screenshots, models, meshes or animations. The grader is a script.
- Change `tests/test.sh` or `tests/sandbox.py`, or remove the `runner` user from `tests/Dockerfile`.
- Turn on internet for the task, unless the author says it's essential and it can't reveal the answers.
- Run a rubric review, either with `./check-rubric.sh` or by going through `rubric.toml` yourself.
- Edit `check.sh`, `run-agent.sh`, `check-rubric.sh`, `rubric.toml`, the README or the example tasks.
- Package anything from an employer or client, anything under an NDA or export-controlled, a weapon or weapon part, anything ripped from a game or film, or an asset or clip whose license forbids this use.
- Make up dimensions, specs, answers, tolerances or technical claims.
- Put the author's name or contact details in any file.
