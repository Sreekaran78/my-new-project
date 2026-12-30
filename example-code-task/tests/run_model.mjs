// Runs the model's frameObjects() on each hidden scene, read from stdin, and prints the camera it
// leaves, after a marker line. sandbox.py runs this as runner, with the model's code loaded, so
// grade.py treats all it prints as untrusted, and checks every camera itself.
import { readFileSync } from 'node:fs';
import { buildScene, cameraState } from './build_scene.mjs';

const MARKER = '@@RESULTS@@';
const descriptions = JSON.parse(readFileSync(0, 'utf8'));

let frameObjects;
try {
  ({ frameObjects } = await import('./frameObjects.js'));
} catch (error) {
  console.log(MARKER + JSON.stringify({ error: `frameObjects.js didn't load: ${error?.stack ?? error}` }));
  process.exit(0);
}

const results = [];
for (const description of descriptions) {
  try {
    if (typeof frameObjects !== 'function') throw new Error('frameObjects.js exports no function named frameObjects');
    const { camera, objects, margin } = buildScene(description);
    frameObjects(camera, objects, { margin });
    results.push(cameraState(camera));
  } catch (error) {
    results.push({ error: String(error?.stack ?? error).slice(0, 2000) });
  }
}
console.log(MARKER + JSON.stringify(results));
process.exit(0);
