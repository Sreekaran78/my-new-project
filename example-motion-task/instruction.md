We captured a walk on the stage, and it needs to go onto the game character's rig. `/home/agent/data/mocap_walk.bvh` is the capture, 100 frames on the performer skeleton. `/home/agent/data/game_skeleton.bvh` is the game character's skeleton, in its T-pose. `/home/agent/data/RETARGET_SPEC.md` has the studio's retargeting rules: the conventions both files follow, which game joint takes which performer joint, and what the retargeted clip must hold.

Retarget the walk onto the game skeleton and save it as `/home/agent/output/game_walk.bvh`: a BVH clip on the game skeleton exactly as `game_skeleton.bvh` defines it (its joints, their order, offsets and channels), with as many frames as the capture and the capture's `Frame Time`. It will be checked by forward kinematics against every rule in `RETARGET_SPEC.md`, at every frame and for every joint.

Python 3.12 with numpy and scipy is installed. There's no internet access.
