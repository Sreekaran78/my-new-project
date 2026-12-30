# 3D work task assessment

Thanks for your interest in Eval Labs. Your assessment is to build **one original 3D task** that a frontier AI model fails most of the time, and explain why it fails. Pick the area you know best. Each has a working example task in this repo:

| Area | What the tasks cover | Example task |
|---|---|---|
| **CAD** | Parametric and B-rep modeling: parts, assemblies, sheet metal, surfaces, with the design kept as parameters or features, not just a frozen mesh | [`example-cad-task`](example-cad-task): build a family of brackets in **FreeCAD** |
| **3D code** | Code that builds, changes or checks 3D: three.js, WebGL, OpenGL, shaders, Blender scripts, geometry | [`example-code-task`](example-code-task): fix a **three.js** viewer's camera command |
| **3D mesh** | Polygon meshes, static or skinned: repair, simplification, retopology, level-of-detail chains, UVs, PBR material sets, segmentation | [`example-mesh-task`](example-mesh-task): make a supplier's broken STL print-ready |
| **3D motion** | Motion of people, animals or characters, from motion capture, keyframed clips or physics simulation: retargeting, cleanup, editing | [`example-motion-task`](example-motion-task): retarget a mocap walk onto a game skeleton |

> [!IMPORTANT]
> **Target: GPT-6.3 Astra passes 1 or 2 of its 5 attempts on your task.** If it passes 3 or more, the task is too easy. If it passes none, the task misses the target too: it may be too hard, or impossible as written. The portal runs the models for you (Step 6).

You'll package the task with [Harbor](https://github.com/harbor-framework/harbor). **You don't need Harbor or Docker experience:** start from an example, and the scripts here test and run everything for you.

> [!TIP]
> **Watch these first:** [How Harbor runs your task](https://youtu.be/faWoxcPfim8?si=3hICC3zzA_y6H81a) (2½ minutes), then [Four steps to create a task](https://youtu.be/CbwidAhuDWM?si=8C9EgY79jBJNNTob) (4¾ minutes). The second was made for our bio starter, but the steps are the same here.

**Follow the steps in order:**

1. [Set up](#step-1-set-up)
2. [Pick your area and task](#step-2-pick-your-area-and-task)
3. [Build your task](#step-3-build-your-task)
4. [Write the grader](#step-4-write-the-grader)
5. [Test your task](#step-5-test-your-task)
6. [Upload and run it on the portal](#step-6-upload-and-run-it-on-the-portal)
7. [Write the run analysis and submit](#step-7-write-the-run-analysis-and-submit)

---

## Rules

- **Your own task.** Build on published work freely, such as a design standard, a method from a paper, an open spec or library, or an openly licensed asset or clip, and record your sources in `SUBMISSION.md`. We don't accept a copy of a task from a benchmark, dataset, tutorial or course, or a task a model can solve by recalling or downloading public work.
- **Files you have the right to share.** Use only your own designs, models, meshes and clips, or openly licensed ones, with the license in `SUBMISSION.md`. Nothing from an employer or client, nothing under an NDA, nothing export-controlled, nothing ripped from a game or film, and no weapons or weapon parts.
- **Graded by a script.** A script in `tests/` decides the score, and gives the same score every time. No person or AI model may judge renders, models, meshes or animations by eye ([Step 4](#step-4-write-the-grader)).
- **Anonymous.** Leave your name and contact details out of every file (`authors = []` in `task.toml`).

---

## Step 1: Set up

1. Install **Docker Desktop** (Docker 29 and Docker Compose 5) and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**.
2. Install **Harbor 0.25.0**, this exact version:
   ```bash
   uv tool install harbor==0.25.0
   ```
3. Get an **[OpenRouter](https://openrouter.ai) API key** (recommended). The one agent run in Step 5 uses it, and costs a little. Skip this if you'll use your own ChatGPT or Claude plan, or a Gemini API key, instead.
4. On GitHub, click **Use this template** to make your own **private** repo, and clone it.
5. Test your setup on the example for your area, such as:
   ```bash
   ./check.sh example-cad-task
   ```
   or `example-code-task`, `example-mesh-task` or `example-motion-task`. The first run takes a few minutes while Docker builds the example's two images: about 4 GB for CAD, with FreeCAD, and under 1 GB for each of the others. It should end with `All checks passed`. Two `WARN`s are expected for now: `RUN_ANALYSIS.md` isn't filled in, and `trajectories/` has no agent run.

**Optional:** an AI coding agent in [VS Code](https://code.visualstudio.com/download) can explain any file, run these commands and package your task for you (Step 3). Install [Claude Code](https://marketplace.visualstudio.com/items?itemName=anthropic.claude-code), [Codex](https://marketplace.visualstudio.com/items?itemName=openai.chatgpt) or [Antigravity](https://marketplace.visualstudio.com/items?itemName=Google.google-antigravity), open your repo's folder (**File → Open Folder**) and run the commands in its terminal (**Terminal → New Terminal**).

---

## Step 2: Pick your area and task

Aim for the work an engineer, technical artist or animator actually does. Public 3D benchmarks mostly ask for one object from one prompt, judged by how it looks: tasks like that are usually too easy, and copying one isn't allowed.

**Click an area for task ideas.** They're examples, not a fixed list: you're free to come up with your own scenario, including task types not listed here.

| Area | Task types |
|---|---|
| [CAD](#cad-ideas) | Drawing or text → model, edit and propagate a change, repair a solid, assemble with mates, check manufacturability |
| [3D code](#3d-code-ideas) | Blender scripts, shaders, geometry algorithms, trimesh or shapely pipelines, procedural generators, layout solvers |
| [3D mesh](#3d-mesh-ideas) | Text or image → mesh, completion, denoising, repair, simplification, segmentation, UVs, materials |
| [3D motion](#3d-motion-ideas) | Retargeting, filling mocap gaps, motion edits, completing a motion, fixing foot skate and root drift |

---

## Step 3: Build your task

1. **Copy the example for your area** to a new folder. Wherever this README says `<PATH_TO_YOUR_TASK_FOLDER>`, use that folder's path.
   ```bash
   cp -r example-mesh-task <PATH_TO_YOUR_TASK_FOLDER>
   ```
2. **Change four things in your copy:**

   | File | What goes in it |
   |---|---|
   | `environment/data/` | Your input files: drawings, specs, models, meshes, scenes, clips, code. Each one appears at `/home/agent/data/` under the same name. The model can read all of them, so never put your answers here. |
   | `instruction.md` | What to make or fix. Name each input by its path under `/home/agent/data/`, and each output by its path under `/home/agent/output/`, with its format, units and conventions (up axis, handedness, rotation order, colour space, frame rate). For code, give its language and exact interface. |
   | `tests/grade.py` | Reads the model's output and your answer key, which you put in `tests/`, and writes `1` (pass) or `0` (fail) to `reward.txt`. See Step 4. |
   | `solution/solve.sh` | Your reference solution. It must do the work, not copy in the answer. When the answer is code, as in the three.js example, it can copy in code that does the work. |

3. **Fill in `SUBMISSION.md`.** Leave the example's other files as they are.

**Your answer key.** Make it independently of your solution, so that a mistake in either shows up as a failed run instead of being copied into both. Each example's `tests/reference/make_reference.py` explains how its key was made. Your task doesn't need a script like that.

**Tools.** Use open-source tools only. The sandbox is Linux with no screen and no GPU. Install the model's tools in `environment/Dockerfile` and the grader's in `tests/Dockerfile`, each pinned to an exact version.

| Area | The example's sandbox | Other tools that work |
|---|---|---|
| CAD | FreeCAD 26.3 on OpenCascade 8.0 | CadQuery, build123d, OpenSCAD |
| 3D code | Node.js 20 and three.js 0.187.0 | Blender as the `bpy` module, Mesa's CPU renderer for shaders, trimesh, shapely, Open3D |
| 3D mesh | Python with trimesh, manifold3d, SciPy and NetworkX | Open3D, pyvista, numpy-stl, pygltflib |
| 3D motion | Python with NumPy and SciPy | Blender as the `bpy` module |

**Size.** Set `cpus`, `memory_mb` and `storage_mb` in `task.toml` to what your solution needs, up to 4 CPUs, 16 GB of memory and 60 GB of disk.

**Apple Silicon Mac?** Grading runs on `x86_64` Linux, so don't install tools built only for ARM. Blender comes only for `x86_64`: Docker Desktop runs it under emulation, which is slower but works.

**Or have an AI agent package it.** Put your notes, inputs, answers and solution in a `materials/` folder at the top of your repo. Git ignores it, and it's never uploaded. Open the repo in a coding agent, such as Claude Code, Codex or Antigravity, and ask:
```text
Follow .claude/skills/package-harbor-task/SKILL.md to package my task. My materials are in materials/.
```
It builds your task folder and runs `./check.sh` until it passes. Review everything it writes: the design, the inputs and the answers are yours.

---

## Step 4: Write the grader

`tests/grade.py` decides the score alone, with exact checks. We don't accept grading by eye, by a person or an AI model, or by a loose similarity score.

| Area | Instead of | Check | See |
|---|---|---|---|
| CAD | Renders, mesh IoU, Chamfer distance, volume alone | One valid closed solid; the reference's bounding box; the volume between it and the reference; true cylinders for holes | [grade.py](example-cad-task/tests/grade.py) |
| 3D code | Renders judged by eye or SSIM; the visible sample alone | The model's code run on hidden inputs, with every rule of the spec checked on the result; for a shader, every pixel of a CPU render | [grade.py](example-code-task/tests/grade.py) |
| 3D mesh | Bounding box or volume alone | Watertight and manifold, consistent winding, no degenerate faces, exact volume and area, nothing moved that should stay | [grade.py](example-mesh-task/tests/grade.py) |
| 3D motion | Watching it play | Every joint's world rotation on every frame, by forward kinematics, against the source; the root's path; the exact skeleton, frame count and frame time | [grade.py](example-motion-task/tests/grade.py) |

- **Tolerances.** Each one absorbs only measured round-off or a tolerance your spec states. Check that the smallest real error still fails, and justify each tolerance in `SUBMISSION.md`.
- **Code or data.** Ask for data the grader reads (STEP, a mesh, a clip, JSON), or code it runs on inputs the model hasn't seen, one for each case your spec names.
- **The model's code.** If your grader runs code the model wrote, as the three.js example does, run it only through `tests/sandbox.py`. In every task, keep `tests/test.sh`, `tests/sandbox.py`, the `runner` line in `tests/Dockerfile` and `environment_mode = "separate"` in `task.toml` as the examples have them.

---

## Step 5: Test your task

Run these from the top of the repo.

**Run the checks (required)** whenever you change your task. It should end with `All checks passed`:
```bash
./check.sh <PATH_TO_YOUR_TASK_FOLDER>
```
It checks your files and asks you to confirm that `environment/data/` holds only inputs. Then it runs your solution 3 times, each of which must score `1`, and an agent that does nothing once, which must score `0`.

**Do one agent run (recommended)** to show that your task works end to end. It costs a little on your OpenRouter key:
```bash
export OPENROUTER_API_KEY=<your-openrouter-key>
./run-agent.sh <PATH_TO_YOUR_TASK_FOLDER>
```
A score of `1` or `0` is fine. An error means your task needs fixing. To see what the agent did, run `harbor view trajectories`.

**Or use your own subscription.** With a ChatGPT or Claude plan, you can do the agent run without an OpenRouter key. It counts toward your plan's usage limits. `run-agent.sh` takes only an OpenRouter key, so run Harbor directly:

- **Codex, on your ChatGPT plan.** First sign in to Codex with ChatGPT, in VS Code or with `codex login`. Then run:
  ```bash
  CODEX_FORCE_AUTH_JSON=1 harbor run -p <PATH_TO_YOUR_TASK_FOLDER> \
    -a codex -m openai/gpt-6.2-sol \
    --ak 'config={"agents":{"enabled":false}}' \
    --allow-agent-host chatgpt.com \
    --allow-environment-host raw.githubusercontent.com \
    --allow-environment-host nodejs.org \
    --allow-environment-host registry.npmjs.org
  ```
- **Claude Code, on your Claude plan.** First run `claude setup-token`, which prints a token. It needs the [Claude Code CLI](https://code.claude.com/docs/en/setup). Then run:
  ```bash
  export CLAUDE_CODE_OAUTH_TOKEN=<your-token>
  CLAUDE_FORCE_OAUTH=1 harbor run -p <PATH_TO_YOUR_TASK_FOLDER> \
    -a claude-code -m claude-sonnet-5-5 \
    --ak disallowed_tools=Agent,Workflow \
    --allow-agent-host api.anthropic.com \
    --allow-environment-host downloads.claude.ai \
    --allow-environment-host deb.debian.org
  ```
- **Antigravity, on a Gemini API key.** Harbor can't sign in to Antigravity with a Google AI plan, so first get a key from [Google AI Studio](https://aistudio.google.com/app/api-keys). Then run:
  ```bash
  export GEMINI_API_KEY=<your-gemini-api-key>
  harbor run -p <PATH_TO_YOUR_TASK_FOLDER> \
    -a antigravity-cli -m gemini/gemini-3.8-flash \
    --allow-environment-host antigravity.google \
    --allow-environment-host antigravity-cli-auto-updater-974169037036.us-central1.run.app \
    --allow-environment-host storage.googleapis.com
  ```
  Harbor can't turn off Antigravity's subagents or web search, so your score can come out higher than on the portal, where the model has neither.

The `--allow` options name the sites each run needs, to install the agent and reach its model. The `--ak` options turn off subagents, so the model works alone, as it does on the portal. These runs are saved in `jobs/`, which git ignores. To see them, run `harbor view jobs`. Don't share that folder: a saved run can hold your sign-in. `check.sh` still warns that `trajectories/` has no agent run, which is fine.

---

## Step 6: Upload and run it on the portal

At https://portal.evallabs.ai:

1. **Sign in** with GitHub. Only people we've added can.
2. On **My tasks**, click **New task**, choose **3D work trial**, and upload your task folder.
3. On the **QA report** tab, click **Run Task Analysis**. On the **Agent runs** tab, click **Run reference**.
4. Once the reference passes, run the models' **5 attempts**. Stage 1 is met when GPT-6.3 Astra passes 1 or 2 of its 5.

Uploading new files resets every run, so fix your task before step 4.

---

## Step 7: Write the run analysis and submit

1. Once the model runs finish, read their trajectories (**Download logs** in each model's box).
2. Write what the models did and where they failed in `RUN_ANALYSIS.md`, the template at the top of this repo.
3. Paste it into the **Run analysis** box at the end of the **Agent runs** tab, or load the file with **Load from .md**. Then click **Submit for review**.

---

## How we judge your task

1. It passes the portal's reference run: your solution scores `1` in all 5 runs, and doing nothing scores `0` in all 3.
2. **A script decides the score.** We reject a task that's graded by eye, in whole or in part.
3. **GPT-6.3 Astra passes 1 or 2 of its 5 attempts.** Refusals and crashes don't count as capability failures.
4. No shortcuts, leaks or copied benchmarks, and a reviewer from your area agrees the task is realistic.
5. `SUBMISSION.md` answers all 6 of its questions, including where each input file came from.
6. Your run analysis clearly identifies a real capability gap.

---

## Task ideas

Use these for inspiration. You're free to build a task that isn't listed here, as long as a script can check the answer.

### CAD ideas

- **Text, drawing or sketch → CAD model.** For example, a machined housing from a three-view drawing with a section view and a hole table.
- **Edit a dimension or feature and propagate it.** For example, a new bolt circle on a gearbox cover, with the ribs, bosses and fillets that depend on it following.
- **Repair a broken solid.** For example, heal an imported valve body with gaps and self-intersecting faces into one valid solid, without moving a functional face.
- **Assemble parts with mates or constraints.** For example, a linear stage from its part files and a mate table, with every part placed and no interference.
- **Check manufacturability or clearance.** For example, find every feature a 3-axis mill can't make, or the smallest clearance over a mechanism's range of motion.

### 3D code ideas

- **Write or fix a Blender (`bpy`) script that builds a scene.** For example, fix a layout importer that applies transforms twice, checked by reading back the scene it saves.
- **Write a GLSL or HLSL shader, with a numeric check of its render.** For example, a toon or PBR shader to a studio's spec, rendered on the CPU and compared pixel by pixel with an exact reference.
- **Implement a mesh or geometry algorithm.** For example, fill the holes in scanned meshes, or simplify them within the spec's error.
- **Build a trimesh or shapely pipeline.** For example, extrude building footprints with courtyards into watertight solids with exact volumes.
- **Write a procedural mesh, terrain or material generator, with unit tests on volume, bounds and topology.** For example, a seeded terrain generator, checked by exact heights at sample points.
- **Write a scene-graph or layout solver.** For example, place furniture on a floor with the stated clearances, no overlaps and every door clear.

### 3D mesh ideas

- **Text or image → mesh.** For example, a part from a dimensioned sketch, as a watertight mesh checked against every stated dimension.
- **Mesh completion.** For example, complete a scan with one side missing, from a spec that says the part is symmetric.
- **Denoising.** For example, clean a noisy scan of a machined part so its flat faces are flat again and its sharp edges stay sharp.
- **Repair to manifold and watertight.** For example, the mesh example: make a supplier's broken STL print-ready, keeping every original facet.
- **Simplification or retopology.** For example, cut a mesh to a face budget, keeping its boundary and staying within the spec's distance from the original.
- **Segmentation or part labelling.** For example, label every face of a mesh by part, by the spec's rules, checked face by face.
- **UV unwrapping.** For example, unwrap meshes with no overlapping islands, the stated padding, and stretch under the spec's limit.
- **Texture or material assignment.** For example, give each face of a building its material by the spec's rules for normal, height and area.

### 3D motion ideas

- **Retarget motion to a new skeleton.** For example, the motion example: carry a mocap walk onto a game skeleton with different joint names, proportions and rotation orders.
- **Clean or fill mocap gaps.** For example, fill dropped frames in a capture so that bone lengths stay fixed and the filled joints meet the captured ones smoothly.
- **Text or instruction → motion edit.** For example, apply a shot note such as "raise the left arm to 90° over frames 40 to 60, then blend back over 10", checked joint by joint.
- **Predict or complete a motion window.** For example, fill a 30-frame gap between two clips, matching the frames at each end and the foot contacts the spec lists.
- **Fix foot skate or root drift against a numeric threshold.** For example, keep each foot within 0.5 cm during its contacts, with the rest of the motion changed less than the spec allows.

### Make your task harder

If the model solves your first draft too easily, add realistic difficulty:

1. **Chain stages.** Read the inputs, build, check the result and fix it, so an early misreading spoils everything after it unless it's caught.
2. **Add a plausible but wrong first reading,** such as a projection convention, a colour space, a matrix or rotation order, or a unit, so the obvious approach runs cleanly but fails the check.
3. **Make edge cases change the result,** such as a size where a hole pattern changes, a degenerate triangle, or a joint with no match.
4. **Couple the constraints,** such as clearance against wall thickness, a face budget against an error bound, or foot contacts against smoothness, so no single greedy step meets every rule.
5. **Combine sources,** such as a drawing, a spec, existing code and an asset with its own conventions, with conflicts that only one of them settles.
6. **Grade on varied hidden inputs,** such as sizes, seeds and clips the sample doesn't show, so the model must test its own work.

Avoid fake difficulty: repetitive busywork, results the inputs don't fully define, conventions you don't document, tolerances tightened just to fail models, and slow runs with few real decisions.

---

Questions? Reply to the message that brought you here.
