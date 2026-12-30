#!/bin/bash
set -euo pipefail

# The solution is the script beside this file. It writes /home/agent/output/game_walk.bvh.
python3 "$(dirname "$0")/retarget.py"
