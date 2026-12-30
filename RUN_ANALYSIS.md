# Run analysis

This file is a template for your last step. Once the portal's model runs finish, read each attempt's trajectory (**Download logs** in each model's box on your task's **Agent runs** tab), then write here what the models did and where they failed. Paste it into the **Run analysis** box at the end of that tab, or load it with **Load from .md** (README Step 7). This file isn't uploaded: keep it at the top of your repo, outside your task folder.

Keep it to about a page, grounded in the portal's run logs (**Download logs** in each model's box). Quote short commands, measurements, or outputs that support each point.

**GPT-6.3 Astra, attempts passed:** of 5

Add a line like this one for every other model the portal ran.

## Where the models fail

Add one row per failed attempt.

| Model | Attempt | How far it got | Where it went wrong | Check that failed / key output |
|---|---|---|---|---|
| | | | | |

## Why they fail

What actually caused each failure? Look past "the volume was off" or "the pixels were off" to the root cause, such as:

- **CAD:** a misread drawing view or projection, a wrong datum, a design rule applied to one size but not the others, an open solid it never checked.
- **3D code:** a colour space mixed up, a vector left unnormalized, a convention misread (handedness, up axis, matrix order), stale transforms, code fitted to the visible sample.
- **3D mesh:** a hole left open or filled with overlapping triangles, inconsistent winding, vertices moved or left unwelded, a repair that changed the shape.
- **3D motion:** an Euler order or rotation convention misread, local and world rotations confused, a joint missing from the map, a root left unscaled, contacts that still slide.
- **Any area:** an edge case handled in one place but not carried to the others, or stopping before it checked its result against the spec.

Do the failures share one cause or several? Do the models fail the same way?

## The capability gap

In 1 or 2 sentences, what specific capability are the models missing? What would an experienced engineer, artist or animator in your area have done at that step?

Does this match what you predicted under "Why it's hard" in `SUBMISSION.md`?

## Attempts that passed

If any attempt passed, what did it do differently from the ones that failed? Did that model solve it legitimately or find a shortcut?

## Non-capability failures

Did any attempt fail due to a refusal, a timeout, running out of memory, a crash, a tool error that had nothing to do with the task, or an ambiguous instruction? Fix any task issue that caused it, upload the fix, run the models again, and note what you changed.
