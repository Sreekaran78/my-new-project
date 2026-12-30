# Submission

Keep this file at the top of your task folder, beside `instruction.md` (never inside `environment/`). The portal needs it there when you upload, and its review reads it. It goes out with the task, so leave out your name and contact details.

## 1. The task

What is the motion problem, what inputs does the agent get (clips, skeletons, retargeting or cleanup specs, code), and what must it produce to pass?

## 2. What it tests

Which motion skills does this measure (e.g., retargeting between skeletons, cleaning mocap and filling gaps, fixing foot-skate or root drift, editing a motion to an instruction, predicting or completing a motion)? What real-world work is it based on?

## 3. Inputs & provenance

Where did each input come from: your own capture or animation, an openly licensed motion library, a published skeleton or specification? Confirm that none of it is proprietary, under an NDA, or from a library whose license doesn't allow this use, and give the license of anything you didn't make yourself. How did you stop the agent from looking up or recalling the answer (e.g., `network_mode = "no-network"`, clips that aren't published anywhere, renamed joints)?

For each file in `environment/data/`, what is its provenance (where it came from, and how it was made or changed), and what are its details (what it holds, its format, and its units, axes, Euler order and frame rate where they apply)? Write each in at most 1,000 characters, to paste into the portal's upload window, and give the file's public link if it has one.

## 4. How it's solved

Walk through the intended approach step by step (as the code in `solution/` implements it). What is the key insight?

## 5. How it's checked

What exact checks does `tests/grade.py` enforce (e.g., world rotations and positions by forward kinematics at every frame, foot contacts against a threshold, the skeleton, frame count and rate), and why would a naive or shortcut output fail? What is your answer key, and how did you make it without sharing code with `solution/`? Justify every tolerance: the round-off it absorbs, the smallest real error it still catches, and why a sound alternative (another library, Euler branch or order of operations) passes.

## 6. Why it's hard

Where do you expect a frontier model to go wrong, and why is that a real capability gap rather than unclear instructions or tight limits? How long would an experienced technical animator or motion-capture engineer take?
