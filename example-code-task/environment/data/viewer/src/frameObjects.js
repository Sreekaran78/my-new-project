import * as THREE from 'three';

// "Frame all" (the F key): moves the camera so the objects fill the view. See SPEC.md.
export function frameObjects(camera, objects, { margin = 0.05 } = {}) {
  const box = new THREE.Box3();
  for (const object of objects) box.expandByObject(object);
  if (box.isEmpty()) return;

  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const halfFov = THREE.MathUtils.degToRad(camera.fov) / 2;
  const distance = sphere.radius / Math.sin(halfFov) / (1 - margin);

  const forward = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion);
  camera.position.copy(sphere.center).addScaledVector(forward, -distance);
  camera.near = distance / 100;
  camera.far = distance * 100;
}
