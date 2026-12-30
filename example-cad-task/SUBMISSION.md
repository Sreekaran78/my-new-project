# Submission

Keep this file at the top of your task folder, beside `instruction.md` (never inside `environment/`). The portal needs it there when you upload, and its review reads it. It goes out with the task, so leave out your name and contact details.

## 1. The task

What is the engineering problem, what inputs does the agent get (drawings, models, standards, tables), and what must it produce to pass?

## 2. What it tests

Which CAD and engineering skills does this measure (e.g., reading a drawing, parametric modeling and design intent, propagating a change through a model, repairing a broken solid, assembling with mates, checking manufacturability or clearance)? What real-world work is it based on?

## 3. Inputs & provenance

Where did each input come from: your own design, an openly licensed model, a published standard? Confirm that none of it is proprietary, under an NDA, export-controlled or a weapon part, and give the license of anything you didn't make yourself. How did you stop the agent from looking up or recalling the answer (e.g., `network_mode = "no-network"`, a design that isn't published anywhere, renamed parts)?

For each file in `environment/data/`, what is its provenance (where it came from, and how it was made or changed), and what are its details (what it holds, its format, and its units and coordinate system where they apply)? Write each in at most 1,000 characters, to paste into the portal's upload window, and give the file's public link if it has one.

## 4. How it's solved

Walk through the intended approach step by step (as `solution/solve.py` implements it). What is the key engineering insight?

## 5. How it's checked

What exact checks does `tests/grade.py` enforce (e.g., a valid closed solid, comparison with your reference geometry, feature checks, exact sets), and why would a naive or shortcut output fail? What is your answer key, and how did you make it without sharing code with `solution/`? Justify every tolerance: the modeling round-off it absorbs, the smallest real error it still catches, and why a sound alternative model (another tool, feature order or modeling route) passes.

## 6. Why it's hard

Where do you expect a frontier model to go wrong, and why is that a real capability gap rather than unclear instructions or tight limits? How long would an experienced CAD or mechanical design engineer take?
