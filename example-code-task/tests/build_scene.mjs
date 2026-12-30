// Builds a scene from its description in reference/scenes.json. export_scenes.mjs and
// run_model.mjs both use it, so the model's code is given the very scene the answer comes from.
//
// Objects are placed by position, rotation and scale alone, and nothing updates their world
// matrices, so those are stale, as SPEC.md warns they may be.
import * as THREE from 'three';

const GEOMETRIES = {
  box: THREE.BoxGeometry,
  capsule: THREE.CapsuleGeometry,
  cone: THREE.ConeGeometry,
  cylinder: THREE.CylinderGeometry,
  icosahedron: THREE.IcosahedronGeometry,
  plane: THREE.PlaneGeometry,
  sphere: THREE.SphereGeometry,
  torus: THREE.TorusGeometry,
  torusKnot: THREE.TorusKnotGeometry,
};

// Stores a geometry's positions and normals interleaved in one buffer, as some loaders do.
function interleave(geometry) {
  const position = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  const data = new Float32Array(position.count * 6);
  for (let i = 0; i < position.count; i++) {
    data.set([position.getX(i), position.getY(i), position.getZ(i), normal.getX(i), normal.getY(i), normal.getZ(i)], i * 6);
  }
  const buffer = new THREE.InterleavedBuffer(data, 6);
  geometry.setAttribute('position', new THREE.InterleavedBufferAttribute(buffer, 3, 0));
  geometry.setAttribute('normal', new THREE.InterleavedBufferAttribute(buffer, 3, 3));
  return geometry;
}

function points(positions) {
  return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
}

function build(node) {
  let object;
  switch (node.type) {
    case 'group':
      object = new THREE.Group();
      break;
    case 'mesh': {
      const geometry = new GEOMETRIES[node.geometry](...(node.args ?? []));
      object = new THREE.Mesh(node.interleaved ? interleave(geometry) : geometry);
      break;
    }
    case 'points':
      object = new THREE.Points(points(node.positions));
      break;
    case 'line':
      object = new THREE.Line(points(node.positions));
      break;
    case 'sprite':
      object = new THREE.Sprite();
      break;
    case 'grid':
      object = new THREE.GridHelper(...(node.args ?? []));
      break;
    case 'axes':
      object = new THREE.AxesHelper(...(node.args ?? []));
      break;
    default:
      throw new Error(`unknown object type: ${node.type}`);
  }
  if (node.position) object.position.fromArray(node.position);
  if (node.rotation) object.rotation.fromArray(node.rotation);
  if (node.scale) object.scale.fromArray(node.scale);
  if (node.visible === false) object.visible = false;
  for (const child of node.children ?? []) object.add(build(child));
  return object;
}

export function buildScene(description) {
  const scene = new THREE.Scene();
  const objects = description.objects.map(build);
  scene.add(...objects);
  const { fov, aspect, zoom = 1, near, far, position, target, up } = description.camera;
  const camera = new THREE.PerspectiveCamera(fov, aspect, near, far);
  camera.zoom = zoom;
  camera.position.fromArray(position);
  if (up) camera.up.fromArray(up);
  camera.lookAt(...target);
  camera.updateProjectionMatrix();
  return { scene, camera, objects, margin: description.margin };
}

// Everything grade.py checks about a camera.
export function cameraState(camera) {
  return {
    position: camera.position.toArray(),
    quaternion: camera.quaternion.toArray(),
    fov: camera.fov,
    aspect: camera.aspect,
    zoom: camera.zoom,
    near: camera.near,
    far: camera.far,
    filmGauge: camera.filmGauge,
    filmOffset: camera.filmOffset,
    hasView: camera.view !== null && camera.view.enabled !== false,
    projectionMatrix: camera.projectionMatrix.toArray(),
  };
}
