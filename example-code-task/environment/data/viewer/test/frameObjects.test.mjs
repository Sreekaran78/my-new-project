import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as THREE from 'three';
import { frameObjects } from '../src/frameObjects.js';

const TOLERANCE = 1e-6;

// The world position of every vertex SPEC.md counts.
function framedVertices(objects) {
  const vertices = [];
  for (const root of objects) {
    root.updateWorldMatrix(true, true);
    root.traverseVisible((object) => {
      if (!object.isMesh) return;
      const position = object.geometry.getAttribute('position');
      for (let i = 0; i < position.count; i++) {
        vertices.push(new THREE.Vector3().fromBufferAttribute(position, i).applyMatrix4(object.matrixWorld));
      }
    });
  }
  return vertices;
}

function camera({ fov, aspect, position, target }) {
  const camera = new THREE.PerspectiveCamera(fov, aspect, 0.1, 1000);
  camera.position.set(...position);
  camera.lookAt(...target);
  camera.updateProjectionMatrix();
  return camera;
}

function mesh(geometry, position, rotation = [0, 0, 0]) {
  const mesh = new THREE.Mesh(geometry);
  mesh.position.set(...position);
  mesh.rotation.set(...rotation);
  return mesh;
}

// Checks the camera against SPEC.md, after frameObjects() has moved it.
function assertFramed(camera, before, objects, margin) {
  assert.ok(camera.quaternion.angleTo(before.quaternion) < 1e-12, 'the camera turned');
  for (const key of ['fov', 'aspect', 'zoom', 'filmGauge', 'filmOffset']) {
    assert.equal(camera[key], before[key], `the camera's ${key} changed`);
  }

  camera.updateMatrixWorld();
  const vertices = framedVertices(objects);
  const depths = vertices.map((v) => -v.clone().applyMatrix4(camera.matrixWorldInverse).z);
  const ndc = vertices.map((v) => v.clone().project(camera));
  const xs = ndc.map((p) => p.x);
  const ys = ndc.map((p) => p.y);
  const [minX, maxX, minY, maxY] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const limit = 1 - margin;

  assert.ok(Math.min(...depths) > 0, 'a vertex is behind the camera');
  assert.ok(Math.max(-minX, maxX, -minY, maxY) <= limit + TOLERANCE, `a vertex is outside the margin: x ${minX} to ${maxX}, y ${minY} to ${maxY}`);
  assert.ok(Math.abs(maxX + minX) <= TOLERANCE && Math.abs(maxY + minY) <= TOLERANCE, `not centred: x ${minX} to ${maxX}, y ${minY} to ${maxY}`);
  assert.ok(Math.max(maxX, maxY) >= limit - TOLERANCE, `not tight: x reaches ${maxX}, y ${maxY}, not ${limit}`);

  const near = 0.9 * Math.min(...depths);
  const far = 1.1 * Math.max(...depths);
  assert.ok(Math.abs(camera.near - near) <= TOLERANCE * near, `near is ${camera.near}, not ${near}`);
  assert.ok(Math.abs(camera.far - far) <= TOLERANCE * far, `far is ${camera.far}, not ${far}`);

  const updated = camera.clone();
  updated.updateProjectionMatrix();
  const scale = Math.max(...updated.projectionMatrix.elements.map(Math.abs));
  camera.projectionMatrix.elements.forEach((value, i) => {
    assert.ok(Math.abs(value - updated.projectionMatrix.elements[i]) <= 1e-9 * scale, 'the projection matrix is out of date');
  });
}

test('frames a desk lamp on a table', () => {
  const objects = [
    mesh(new THREE.BoxGeometry(2.4, 0.1, 1.2), [0, 0.75, 0]),
    mesh(new THREE.CylinderGeometry(0.15, 0.18, 0.05, 24), [0.8, 0.825, -0.2]),
    mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.6, 12), [0.75, 1.1, -0.2], [0, 0, 0.35]),
    mesh(new THREE.ConeGeometry(0.16, 0.22, 24, 1, true), [0.62, 1.42, -0.2], [0, 0, 2.2]),
  ];
  const view = camera({ fov: 50, aspect: 1.5, position: [2.5, 1.8, 3.5], target: [0, 0.8, 0] });
  const before = view.clone();
  frameObjects(view, objects, { margin: 0.05 });
  assertFramed(view, before, objects, 0.05);
});

test('frames a turned group, leaving out its hidden part', () => {
  const group = new THREE.Group();
  group.position.set(1, 0, -1);
  group.rotation.set(0, 0.6, 0);
  const hidden = mesh(new THREE.ConeGeometry(1, 2, 16), [0, 0, -20]);
  hidden.visible = false;
  group.add(
    mesh(new THREE.SphereGeometry(0.6, 24, 12), [0, 0.6, 0]),
    mesh(new THREE.BoxGeometry(0.8, 0.8, 0.8), [1.2, 0.4, 0.3], [0, 0.3, 0]),
    hidden,
  );
  const view = camera({ fov: 45, aspect: 4 / 3, position: [-3, 2.5, 4], target: [0.5, 0.5, -1] });
  const before = view.clone();
  frameObjects(view, [group], { margin: 0.1 });
  assertFramed(view, before, [group], 0.1);
});
