# Frame all (the F key)

`frameObjects(camera, objects, { margin })`, in `src/frameObjects.js`, moves the camera so that what
the user sees fills the view. The viewer calls it with the scene's top-level objects when the user
presses F, and when a model finishes loading.

- `camera` is a `THREE.PerspectiveCamera`.
- `objects` is an array of `THREE.Object3D`, each a child of the scene.
- `margin` is the share of the view to leave empty at its edges, from 0 up to 0.5. It defaults
  to 0.05.

It returns nothing, and changes nothing but the camera.

## What is framed

- Every mesh (`object.isMesh`) among `objects` and their descendants that is visible. Visibility
  is inherited: a mesh counts only if it and every object above it, up to the one in `objects`,
  have `visible` set. Lines, points, sprites and helpers such as `GridHelper` don't count, even
  when visible.
- A mesh counts by every vertex in its geometry's `position` attribute, placed in the world by the
  mesh's world matrix. Read the attribute through its accessors (`getX()`, `getY()`, `getZ()`, or
  `Vector3.fromBufferAttribute()`): models from some loaders store positions interleaved with
  other attributes, so `attribute.array` isn't always a plain list of positions.
- World matrices may be stale. The viewer moves objects between frames, and three.js only updates
  `matrixWorld` when it renders, or when asked to. Bring them up to date before reading them.

## Where the camera goes

The camera has no parent, so its `position` and `quaternion` are in world space. Its matrices may
be stale too.

The camera keeps its orientation (`quaternion`), `fov`, `aspect`, `zoom`, `filmGauge` and
`filmOffset`, and has no view offset. Framing only moves it, to the one position where:

1. every vertex is in front of the camera and in view with the margin to spare: in normalized
   device coordinates, from the camera's own projection with its zoom, |x| ≤ 1 − margin and
   |y| ≤ 1 − margin;
2. the framed objects are centred: the vertices' largest x is the negative of their smallest x,
   and the same for y;
3. the view is as tight as it can be: on one axis, x or y, the vertices reach 1 − margin.

Each of these holds to within 1e-6 in normalized device coordinates.

Then it sets `near` to 0.9 times the depth of the nearest vertex and `far` to 1.1 times the depth
of the farthest, where a vertex's depth is its distance in front of the camera along the viewing
direction, to within a relative 1e-6. Last, it updates the projection matrix
(`camera.updateProjectionMatrix()`).

If nothing is framed, the camera stays exactly as it was.
