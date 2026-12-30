import * as THREE from 'three';

// "Frame all" (the F key): moves the camera so the objects fill the view. See SPEC.md.
export function frameObjects(camera, objects, { margin = 0.05 } = {}) {
  // The camera's axes in the world. A three.js camera looks down its own -z.
  const right = new THREE.Vector3(1, 0, 0).applyQuaternion(camera.quaternion);
  const up = new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion);
  const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);

  // Every framed vertex, as its distances along right, up and forward.
  const points = [];
  const vertex = new THREE.Vector3();
  for (const root of objects) {
    root.updateWorldMatrix(true, true);
    root.traverseVisible((object) => {
      if (!object.isMesh) return;
      const position = object.geometry.getAttribute('position');
      if (!position) return;
      for (let i = 0; i < position.count; i++) {
        vertex.fromBufferAttribute(position, i).applyMatrix4(object.matrixWorld);
        points.push([vertex.dot(right), vertex.dot(up), vertex.dot(forward)]);
      }
    });
  }
  if (points.length === 0) return;

  const limit = 1 - margin;
  const tanY = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) / camera.zoom;
  const tanX = camera.aspect * tanY;

  // On one axis, a vertex at s along it and f forward is in view from a camera at (c, cf) when
  // |s - c| <= a (f - cf), with a = limit * tan. Of the two sides, the vertex with the largest
  // s - a f and the one with the largest -s - a f decide it: the camera can be no farther forward
  // than -(high + low) / 2a, and there it must be at (high - low) / 2, which touches both sides.
  const fit = (axis, tan) => {
    const a = limit * tan;
    let high = -Infinity;
    let low = -Infinity;
    for (const p of points) {
      high = Math.max(high, p[axis] - a * p[2]);
      low = Math.max(low, -p[axis] - a * p[2]);
    }
    return { forward: -(high + low) / (2 * a), centre: (high - low) / 2 };
  };
  const x = fit(0, tanX);
  const y = fit(1, tanY);
  const cf = Math.min(x.forward, y.forward);

  // The other axis has room to spare, so centre it: the largest and smallest projected values,
  // max and min of (s - c) / (f - cf), must cancel. Their sum falls steadily as c grows, from
  // positive at the smallest s to negative at the largest, so bisect for where it crosses zero.
  const centre = (axis) => {
    let lo = Infinity;
    let hi = -Infinity;
    for (const p of points) {
      lo = Math.min(lo, p[axis]);
      hi = Math.max(hi, p[axis]);
    }
    const imbalance = (c) => {
      let max = -Infinity;
      let min = Infinity;
      for (const p of points) {
        const s = (p[axis] - c) / (p[2] - cf);
        max = Math.max(max, s);
        min = Math.min(min, s);
      }
      return max + min;
    };
    for (let i = 0; i < 200; i++) {
      const mid = (lo + hi) / 2;
      if (mid <= lo || mid >= hi) break;
      if (imbalance(mid) > 0) lo = mid;
      else hi = mid;
    }
    return (lo + hi) / 2;
  };
  const cx = x.forward <= y.forward ? x.centre : centre(0);
  const cy = y.forward < x.forward ? y.centre : centre(1);

  camera.position.set(0, 0, 0).addScaledVector(right, cx).addScaledVector(up, cy).addScaledVector(forward, cf);
  let nearest = Infinity;
  let farthest = -Infinity;
  for (const p of points) {
    nearest = Math.min(nearest, p[2] - cf);
    farthest = Math.max(farthest, p[2] - cf);
  }
  camera.near = 0.9 * nearest;
  camera.far = 1.1 * farthest;
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}
