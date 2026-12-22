// What the simulation looks like: the body as drawn, moved by the model underneath, in a dark studio.
// Metres, z up, x the way it walks. The drawing is turned about its own joints by the model's angles.
import * as THREE from 'three';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import skeleton from './body.json';
import bodyUrl from './body.glb?url';

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);

const lin = (r, g, b) => new THREE.Color().setRGB(r, g, b, THREE.LinearSRGBColorSpace);
const HOT = lin(1.0, 0.105, 0.012);
const BG = 0x0a0a0a;

function surfaces() {
  const P = THREE.MeshPhysicalMaterial;
  const S = THREE.MeshStandardMaterial;
  return {
    armor: new P({ color: lin(0.74, 0.725, 0.675), roughness: 0.46, clearcoat: 0.3, clearcoatRoughness: 0.22 }),
    armor2: new P({ color: lin(0.04, 0.041, 0.045), roughness: 0.4, clearcoat: 0.2, clearcoatRoughness: 0.25 }),
    graphite: new S({ color: lin(0.026, 0.0265, 0.028), roughness: 0.5 }),
    blackmetal: new S({ color: lin(0.018, 0.018, 0.02), roughness: 0.35, metalness: 1 }),
    metal: new S({ color: lin(0.58, 0.59, 0.61), roughness: 0.36, metalness: 1 }),
    rubber: new S({ color: lin(0.03, 0.03, 0.03), roughness: 0.88 }),
    visor: new P({ color: lin(0.004, 0.004, 0.005), roughness: 0.08, clearcoat: 1, clearcoatRoughness: 0.03 }),
    lens: new S({ color: lin(0.02, 0.004, 0.001), roughness: 0.3, emissive: HOT, emissiveIntensity: 2.4 }),
    accent: new S({ color: HOT, roughness: 0.42, emissive: HOT, emissiveIntensity: 0.25 }),
  };
}

// a square of studio floor, one metre a side: a cross every half metre, on the colour of the page
function floorMarks() {
  const c = document.createElement('canvas');
  c.width = c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#0a0a0a';
  g.fillRect(0, 0, 512, 512);
  g.fillStyle = '#2c2c2c';
  for (const x of [0, 256, 512]) {
    for (const y of [0, 256, 512]) {
      g.fillRect(x - 8, y - 1, 16, 2);
      g.fillRect(x - 1, y - 8, 2, 16);
    }
  }
  const t = new THREE.CanvasTexture(c);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

// the dark right under a body, which the lamp's shadow alone does not give
function under() {
  const c = document.createElement('canvas');
  c.width = c.height = 128;
  const g = c.getContext('2d');
  const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  r.addColorStop(0, 'rgba(0,0,0,.7)');
  r.addColorStop(0.5, 'rgba(0,0,0,.34)');
  r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r;
  g.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}

// the light the key lamp leaves on the floor: brightest under the body, gone two metres out
function pool() {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  const r = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  r.addColorStop(0, 'rgba(255,238,222,.2)');
  r.addColorStop(0.35, 'rgba(255,238,222,.09)');
  r.addColorStop(0.7, 'rgba(255,238,222,.02)');
  r.addColorStop(1, 'rgba(255,238,222,0)');
  g.fillStyle = r;
  g.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// "3 m" written on the floor beside the line it crosses. Each line keeps one picture and redraws it.
function metreLabel() {
  const c = document.createElement('canvas');
  c.width = 256;
  c.height = 96;
  const g = c.getContext('2d');
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  t.userData.write = (n) => {
    g.clearRect(0, 0, 256, 96);
    g.font = '500 54px "Geist Mono Variable", ui-monospace, monospace';
    g.fillStyle = '#fff';
    g.textBaseline = 'middle';
    g.fillText(`${n} m`, 6, 50);
    t.needsUpdate = true;
  };
  return t;
}

export async function createStage(canvas) {
  const small = Math.min(window.innerWidth, window.innerHeight) < 700;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(BG);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping; // keeps its orange the orange of the page
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;

  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog(BG, 4.2, 10.5);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentRotation = new THREE.Euler(Math.PI / 2, 0, 0); // the room's ceiling over z
  scene.environmentIntensity = 0.24;
  pmrem.dispose();

  const camera = new THREE.PerspectiveCamera(27, 1, 0.1, 60);

  // the studio goes with the body: a warm key from the front, two rims from behind, an orange wash low at the back
  const rig = new THREE.Group();
  scene.add(rig);
  const aim = new THREE.Object3D();
  aim.position.set(0, 0, 0.46);
  const key = new THREE.SpotLight(lin(1.0, 0.95, 0.88), 1.75, 0, 0.36, 1, 0);
  key.position.set(1.5, -2.1, 2.7);
  key.castShadow = true;
  key.shadow.mapSize.set(small ? 1024 : 2048, small ? 1024 : 2048);
  key.shadow.camera.near = 1.2;
  key.shadow.camera.far = 6;
  key.shadow.bias = -0.0003;
  key.shadow.normalBias = 0.008;
  key.shadow.radius = 3.5;
  const rimL = new THREE.DirectionalLight(lin(1.0, 0.98, 0.96), 2.1);
  rimL.position.set(-1.6, 1.9, 1.2);
  const rimR = new THREE.DirectionalLight(lin(0.84, 0.92, 1.0), 1.5);
  rimR.position.set(-1.9, -1.2, 1.5);
  const fill = new THREE.DirectionalLight(lin(0.88, 0.94, 1.0), 0.28);
  fill.position.set(2.3, 1.6, 1.0);
  const wash = new THREE.PointLight(HOT, 0.38, 4.5, 1.4);
  wash.position.set(-1.7, 1.1, 0.3);
  rig.add(key, rimL, rimR, fill, wash, aim);
  for (const l of [key, rimL, rimR, fill]) l.target = aim;

  // the floor is the page's own black. What shows on it is the key's light, the body's shadow and the marks.
  const flat = { toneMapped: false, depthWrite: false };
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshBasicMaterial({ map: floorMarks(), toneMapped: false }));
  floor.material.map.repeat.set(80, 80);
  scene.add(floor);
  const lit = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 5.2), new THREE.MeshBasicMaterial({ map: pool(), transparent: true, blending: THREE.AdditiveBlending, fog: false, ...flat }));
  lit.position.set(0.15, -0.2, 0.0004);
  lit.renderOrder = 1;
  const shade = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 5.2), new THREE.ShadowMaterial({ opacity: 0.62, fog: false, ...flat }));
  shade.position.z = 0.0008;
  shade.receiveShadow = true;
  shade.renderOrder = 2;
  rig.add(lit, shade);
  const contact = new THREE.Mesh(new THREE.PlaneGeometry(0.62, 0.5), new THREE.MeshBasicMaterial({ map: under(), transparent: true, fog: false, ...flat }));
  contact.position.z = 0.001;
  contact.renderOrder = 2;
  scene.add(contact);

  // a line across its path every metre, with the count beside it
  const lines = [];
  const lineGeo = new THREE.PlaneGeometry(0.006, 1.5);
  const lineMat = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.16, ...flat });
  const startMat = new THREE.MeshBasicMaterial({ color: 0xff5a1f, transparent: true, opacity: 0.9, ...flat });
  const labelGeo = new THREE.PlaneGeometry(0.32, 0.12);
  const text_order = 3;
  for (let i = 0; i < 9; i++) {
    const g = new THREE.Group();
    const bar = new THREE.Mesh(lineGeo, lineMat);
    bar.position.z = 0.0012;
    bar.renderOrder = text_order;
    const text = new THREE.Mesh(labelGeo, new THREE.MeshBasicMaterial({ map: metreLabel(), transparent: true, opacity: 0.3, ...flat }));
    text.position.set(0.1, -0.93, 0.0012);
    text.renderOrder = text_order;
    text.rotation.z = Math.PI / 2;
    g.add(bar, text);
    g.userData = { bar, text, n: null };
    scene.add(g);
    lines.push(g);
  }
  function mark(x) {
    const first = Math.round(x) - 4;
    lines.forEach((g, i) => {
      const n = first + i;
      if (g.userData.n === n) return;
      g.userData.n = n;
      g.position.x = n;
      g.userData.bar.material = n === 0 ? startMat : lineMat;
      g.userData.text.visible = n > 0;
      if (n > 0) g.userData.text.material.map.userData.write(n);
    });
  }

  // where it has walked since it was stood up: a thin line on the floor, the last few metres of it
  const PATH = 900;
  const pathAt = new Float32Array(PATH * 3);
  const pathGeo = new THREE.BufferGeometry();
  pathGeo.setAttribute('position', new THREE.BufferAttribute(pathAt, 3));
  pathGeo.setDrawRange(0, 0);
  const path = new THREE.Line(pathGeo, new THREE.LineBasicMaterial({ color: 0xff5a1f, transparent: true, opacity: 0.5, ...flat }));
  path.frustumCulled = false;
  path.renderOrder = 3;
  scene.add(path);
  let pathN = 0;
  function walked(x, y) {
    if (pathN) {
      const k = (pathN - 1) * 3;
      if (Math.hypot(x - pathAt[k], y - pathAt[k + 1]) < 0.02) return;
    }
    if (pathN === PATH) {
      pathAt.copyWithin(0, 3);
      pathN -= 1;
    }
    pathAt.set([x, y, 0.0014], pathN * 3);
    pathN += 1;
    pathGeo.setDrawRange(0, pathN);
    pathGeo.attributes.position.needsUpdate = true;
  }

  // the body
  const draco = new DRACOLoader().setDecoderPath('/draco/');
  const gltf = await new GLTFLoader().setDRACOLoader(draco).loadAsync(bodyUrl);
  draco.dispose();
  const mats = surfaces();
  const body = new THREE.Group();
  const links = new Map();
  const link = (name) => {
    if (!links.has(name)) {
      const g = new THREE.Group();
      g.matrixAutoUpdate = false;
      body.add(g);
      links.set(name, g);
    }
    return links.get(name);
  };
  const meshes = [];
  gltf.scene.traverse((o) => o.isMesh && meshes.push(o));
  for (const m of meshes) {
    const [name, surface] = m.name.split('__');
    m.material = mats[surface] || mats.graphite;
    m.castShadow = surface !== 'lens' && surface !== 'accent';
    m.receiveShadow = true;
    m.frustumCulled = false; // the mesh sits in the drawing's own frame, far from where its link is moved to
    m.position.set(0, 0, 0);
    m.quaternion.identity();
    m.scale.set(1, 1, 1);
    link(name).add(m);
  }
  link('pelvis');
  // rods that run from one link to the next
  const rods = skeleton.rods.map((r) => {
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(r.r, r.r, 1, 12), mats.blackmetal);
    const ends = [0, 1].map(() => new THREE.Mesh(new THREE.SphereGeometry(r.r * 1.9, 12, 8), mats.blackmetal));
    rod.castShadow = true;
    body.add(rod, ...ends);
    return { ...r, rod, ends, a3: new THREE.Vector3(...r.a), b3: new THREE.Vector3(...r.b) };
  });
  scene.add(body);

  // the order to turn the joints in: a parent before its children
  const chain = [];
  const todo = skeleton.joints.slice();
  const placed = new Set(['pelvis']);
  while (todo.length) {
    const n = todo.findIndex((j) => placed.has(j.parent));
    if (n < 0) break;
    const [j] = todo.splice(n, 1);
    placed.add(j.child);
    chain.push({ ...j, p: new THREE.Vector3(...j.pos), a: new THREE.Vector3(...j.axis), to: link(j.child), from: link(j.parent) });
  }
  const rest = new THREE.Vector3(...skeleton.pelvis);
  const q = new THREE.Quaternion();
  const T = new THREE.Matrix4();
  const R = new THREE.Matrix4();
  const va = new THREE.Vector3();
  const vb = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);

  /** root: x y z and the quaternion w x y z of its pelvis. angle(name): a joint's angle in the model. */
  function pose(root, angle) {
    const pelvis = links.get('pelvis');
    q.set(root[4], root[5], root[6], root[3]);
    pelvis.matrix.makeRotationFromQuaternion(q).setPosition(root[0], root[1], root[2] + skeleton.lift);
    pelvis.matrix.multiply(T.makeTranslation(-rest.x, -rest.y, -rest.z));
    walked(root[0], root[1]);
    contact.position.x = root[0];
    contact.position.y = root[1];
    contact.rotation.z = Math.atan2(2 * (root[3] * root[6] + root[4] * root[5]), 1 - 2 * (root[5] * root[5] + root[6] * root[6]));
    for (const j of chain) {
      j.to.matrix.copy(j.from.matrix).multiply(T.makeTranslation(j.p.x, j.p.y, j.p.z)).multiply(R.makeRotationAxis(j.a, angle(j.name))).multiply(T.makeTranslation(-j.p.x, -j.p.y, -j.p.z));
    }
    for (const r of rods) {
      va.copy(r.a3).applyMatrix4(links.get(r.a_link).matrix);
      vb.copy(r.b3).applyMatrix4(links.get(r.b_link).matrix);
      r.ends[0].position.copy(va);
      r.ends[1].position.copy(vb);
      r.rod.position.copy(va).add(vb).multiplyScalar(0.5);
      const d = vb.sub(va);
      const len = d.length();
      r.rod.scale.set(1, len, 1);
      r.rod.quaternion.setFromUnitVectors(up, d.divideScalar(len || 1));
    }
  }

  // the camera goes with it; a drag turns the view round it
  const look = { az: (32 * Math.PI) / 180, el: 0.13, dist: 3.15, x: 0, y: 0, z: 0.47 };
  const from = { ...look };
  let size = [2, 2];
  function frame(w, h) {
    size = [w, h];
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // tall and narrow: stand further back so its shoulders stay in the picture
    from.dist = look.dist * Math.max(1, 0.62 / camera.aspect);
    camera.updateProjectionMatrix();
  }
  function follow(x, y, dt) {
    const k = 1 - Math.exp(-dt * 3.2);
    look.x += (x - look.x) * k;
    look.y += (y - look.y) * k;
    const c = Math.cos(look.el);
    camera.position.set(look.x + from.dist * c * Math.cos(look.az), look.y - from.dist * c * Math.sin(look.az), look.z + from.dist * Math.sin(look.el));
    camera.lookAt(look.x, look.y, look.z);
    rig.position.set(look.x, look.y, 0);
    floor.position.set(Math.round(look.x), Math.round(look.y), 0);
    mark(look.x);
  }
  function turn(dx, dy) {
    look.az -= dx * 0.006;
    look.el = Math.min(0.6, Math.max(0.03, look.el + dy * 0.004));
  }
  function jump(x, y) {
    look.x = x;
    look.y = y;
    pathN = 0;
    pathGeo.setDrawRange(0, 0);
  }

  // a point on the screen, as a ray: does it meet the body
  const ray = new THREE.Raycaster();
  function hit(nx, ny) {
    ray.setFromCamera({ x: nx, y: ny }, camera);
    body.updateMatrixWorld(true);
    return ray.intersectObject(body, true).length > 0;
  }
  /** The way the camera looks, along the floor. */
  function facing() {
    return [-Math.cos(look.az), Math.sin(look.az)];
  }

  let glow = 0;
  function draw(t) {
    glow = Math.max(0, glow - 0.03);
    mats.lens.emissiveIntensity = 2.2 + 0.25 * Math.sin(t * 2.1) + glow * 5;
    renderer.render(scene, camera);
  }

  return {
    pose, frame, follow, turn, jump, hit, facing, draw,
    /** Fewer pixels, for a screen that cannot keep up. Says whether there was anything left to give up. */
    lighter() {
      const now = renderer.getPixelRatio();
      if (now <= 1) return false;
      renderer.setPixelRatio(Math.max(1, now - 0.5));
      frame(size[0], size[1]);
      return true;
    },
    flash() { glow = 1; },
    triangles: skeleton.triangles,
    stop() {
      renderer.dispose();
      renderer.forceContextLoss(); // a browser only keeps a few of these, and the page can be opened many times
      scene.traverse((o) => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => { if (m.map) m.map.dispose(); m.dispose(); });
      });
      if (scene.environment) scene.environment.dispose();
    },
  };
}
