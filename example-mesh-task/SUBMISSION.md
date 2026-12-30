# Submission

Keep this file at the top of your task folder, beside `instruction.md` (never inside `environment/`). The portal needs it there when you upload, and its review reads it. It goes out with the task, so leave out your name and contact details.

## 1. The task

What is the 3D mesh problem, what inputs does the agent get (meshes, scans, images, specs), and what must it produce to pass?

## 2. What it tests

Which mesh skills does this measure (e.g., repairing a mesh to a closed, consistently oriented surface, filling holes, simplification or retopology, segmentation and part labeling, UV unwrapping, texture and material assignment, completing or denoising a scan)? What real-world work is it based on?

## 3. Inputs & provenance

Where did each input come from: your own model or scan, an openly licensed asset or dataset, a published specification? Confirm that none of it is proprietary, under an NDA, or from an asset store whose license doesn't allow this use, and give the license of anything you didn't make yourself. How did you stop the agent from looking up or recalling the answer (e.g., `network_mode = "no-network"`, a mesh that isn't published anywhere, hidden test inputs)?

For each file in `environment/data/`, what is its provenance (where it came from, and how it was made or changed), and what are its details (what it holds, its format, and its units and coordinate conventions where they apply)? Write each in at most 1,000 characters, to paste into the portal's upload window, and give the file's public link if it has one.

## 4. How it's solved

Walk through the intended approach step by step (as the code in `solution/` implements it). What is the key insight?

## 5. How it's checked

What exact checks does `tests/grade.py` enforce (e.g., a closed, consistently oriented surface, exact volume and surface area, distance to a reference surface, labels or UVs compared with an answer key), and why would a naive or shortcut output fail? What is your answer key, and how did you make it without sharing code with `solution/`? Justify every tolerance: the floating-point or tool difference it absorbs, the smallest real error it still catches, and why a sound alternative (another tool, algorithm or triangulation) passes. If the grader runs code the model wrote, how is that code kept from changing its grade?

## 6. Why it's hard

Where do you expect a frontier model to go wrong, and why is that a real capability gap rather than unclear instructions or tight limits? How long would an experienced 3D artist or geometry-processing engineer take?
