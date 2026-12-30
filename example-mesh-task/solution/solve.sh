#!/bin/bash
set -euo pipefail

# The solution is the script beside this file. It reads the supplier's STL in /home/agent/data/
# and writes /home/agent/output/bracket_repaired.obj.
python3 "$(dirname "$0")/solve.py"
