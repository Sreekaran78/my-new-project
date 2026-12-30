// Trusted: grade.py runs this before any of the model's code, and it loads none of it. For each
// hidden scene in the file given, it prints the world position of every vertex SPEC.md counts,
// and the camera as the scene sets it up.
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { buildScene, cameraState } from './build_scene.mjs';

const descriptions = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const scenes = descriptions.map((description) => {
  const { scene, camera, objects, margin } = buildScene(description);
  scene.updateMatrixWorld(true);
  const vertices = [];
  const vertex = new THREE.Vector3();
  for (const root of objects) {
    // traverseVisible skips every object below an invisible one, as SPEC.md's inherited
    // visibility asks.
    root.traverseVisible((object) => {
      if (!object.isMesh) return;
      const position = object.geometry.getAttribute('position');
      for (let i = 0; i < position.count; i++) {
        vertex.fromBufferAttribute(position, i).applyMatrix4(object.matrixWorld);
        vertices.push(vertex.toArray());
      }
    });
  }
  return { name: description.name, margin, vertices, camera: cameraState(camera) };
});
process.stdout.write(JSON.stringify(scenes));
