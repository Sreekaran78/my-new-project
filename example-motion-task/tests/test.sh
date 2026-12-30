#!/bin/bash
set -u

# The grader runs code the model wrote as the user runner (sandbox.py). Make this folder, with the
# answer key, readable by root alone before anything else runs.
cd "$(dirname "$0")" || exit 1
chmod -R go-rwx . || exit 1

# Make /home/agent/output/ here too, linked to the model's output, so grade.py reads the same
# path as the instructions name.
mkdir -p /logs/verifier /home/agent || exit 1
rm -rf /home/agent/output && ln -s /logs/artifacts /home/agent/output || exit 1

# The grading is in grade.py, beside this file. It writes 1 or 0 to reward.txt there.
rm -f reward.txt || exit 1
python3 grade.py
status=$?

# Harbor reads the score from /logs/verifier/, which every user can write to. Stop anything the
# model's code left running, then remove any score it wrote there, before writing the real one.
python3 -c 'import sandbox; sandbox.stop_all()'
stopped=$?
rm -rf /logs/verifier/reward.txt /logs/verifier/reward.json || exit 1
if [ "$status" = 0 ] && [ "$stopped" = 0 ] && [ -f reward.txt ]; then
  cp reward.txt /logs/verifier/reward.txt
fi
exit "$status"
