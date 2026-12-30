# Retargeting stage capture onto the game skeleton

These rules apply to every body-capture clip from the stage, on the performer skeleton (such as
`mocap_walk.bvh`), that goes onto the game character's rig (`game_skeleton.bvh`).

## The files

- Both are BVH, in centimetres, with +Y up and the character facing +Z, its left side towards +X.
- In both, with every rotation channel at zero the character stands in a T-pose, and every
  joint's axes line up with the world's.
- A joint's rotation is the product of its rotation channels in the order its `CHANNELS` line lists
  them, each a turn about the joint's own axis by that many degrees, for column vectors. With
  `CHANNELS 3 Arotation Brotation Crotation`, a point in the joint's frame maps into its parent's
  frame as `v_parent = R_A · R_B · R_C · v_joint + OFFSET`, and the root's position channels add
  to its `OFFSET` the same way. This is the usual BVH convention.

## Joint map

| Game skeleton | Performer skeleton |
|---|---|
| `pelvis` | `Hips` |
| `spine_01` | `Spine` |
| `spine_02` | `Chest` |
| `neck_01` | `Neck` |
| `head` | `Head` |
| `clavicle_l`, `clavicle_r` | `LeftShoulder`, `RightShoulder` |
| `upperarm_l`, `upperarm_r` | `LeftArm`, `RightArm` |
| `upperarm_twist_01_l`, `upperarm_twist_01_r` | none |
| `lowerarm_l`, `lowerarm_r` | `LeftForeArm`, `RightForeArm` |
| `hand_l`, `hand_r` | `LeftHand`, `RightHand` |
| `thigh_l`, `thigh_r` | `LeftUpLeg`, `RightUpLeg` |
| `calf_l`, `calf_r` | `LeftLeg`, `RightLeg` |
| `foot_l`, `foot_r` | `LeftFoot`, `RightFoot` |
| `ball_l`, `ball_r` | `LeftToeBase`, `RightToeBase` |

## Rules

1. **Rotations.** At every frame, every mapped game joint has the same rotation in world space as
   its performer joint.
2. **Joints with no performer joint** keep every rotation channel at zero.
3. **Root translation.** The game root's position channels are the performer root's position
   channels times `s = game hip height / performer hip height`. A rig's hip height is the height
   of its root joint above its left ankle (`foot_l` or `LeftFoot`) in the T-pose: minus the sum of
   the Y components of the `OFFSET`s of the joints from the root's child down to the ankle.
4. **Skeleton.** The clip's `HIERARCHY` is the game skeleton's exactly: the same joints in the same
   nesting and order, with the same `OFFSET`s, End Sites and `CHANNELS` lines.
5. **Timing.** The clip has as many frames as the capture clip, and its `Frame Time` exactly as
   the capture writes it.
6. **Precision.** Write every number with at least 6 decimal places.
