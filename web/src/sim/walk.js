// The model of its body and the walk it learned, run as they were measured: the same physics engine,
// the same steps, the same limits on every motor. A port of play() in instar/walk.py.
import loadMujoco from '@mujoco/mujoco';
import wasm from '@mujoco/mujoco/mujoco.wasm?url';

const FRAMES = 10; // physics steps one decision lasts
const BODY = 1;
const JOINT = 3;
const ACTUATOR = 19;
const KINDS = ['hip', 'knee', 'ankle'];

// the bindings hand back a typed array or something that gives one
const view = (x) => (ArrayBuffer.isView(x) ? x : typeof x.GetView === 'function' ? x.GetView() : x);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

let engine = null;
const physics = () => (engine ||= loadMujoco({ locateFile: (name) => (name.endsWith('.wasm') ? wasm : name) }));

export async function createWalk(xml, doc) {
  const mj = await physics();
  const model = mj.MjModel.from_xml_string(xml);
  if (!model) throw new Error('the model did not compile');
  const data = new mj.MjData(model);
  const nu = model.nu;
  const names = Array.from({ length: nu }, (_, i) => mj.mj_id2name(model, ACTUATOR, i));
  if (names.join() !== doc.joints.join()) throw new Error('this walk was learned on other motors than this model has');

  const dt = model.opt.timestep;
  const jq = view(model.jnt_qposadr);
  const jd = view(model.jnt_dofadr);
  const range = view(model.jnt_range);
  const limited = view(model.jnt_limited);
  const trn = view(model.actuator_trnid);
  const peakOf = view(model.actuator_ctrlrange);
  const user = model.nuser_actuator > 0 ? view(model.actuator_user) : null;
  const qa = new Int32Array(nu);
  const va = new Int32Array(nu);
  const lo = new Float64Array(nu);
  const hi = new Float64Array(nu);
  const peak = new Float64Array(nu);
  const w0 = new Float64Array(nu);
  for (let i = 0; i < nu; i++) {
    const j = trn[2 * i];
    qa[i] = jq[j];
    va[i] = jd[j];
    lo[i] = limited[j] ? range[2 * j] : -Math.PI;
    hi[i] = limited[j] ? range[2 * j + 1] : Math.PI;
    peak[i] = peakOf[2 * i + 1];
    const w = user ? user[i * model.nuser_actuator] : 0;
    w0[i] = w > 0 ? w : Infinity; // no speed on its page: no limit
  }
  const kp = Float64Array.from(doc.kp);
  const kd = Float64Array.from(doc.kd);
  const limit = Float64Array.from(doc.limit_nm || peak); // the torque it learned with is the torque it walks with
  const pose = Float64Array.from(doc.pose);
  const legs = Int32Array.from(doc.legs);
  const mean = Float64Array.from(doc.mean);
  const std = Float64Array.from(doc.std);
  const layers = doc.layers.map((l) => ({ w: l.w.map((r) => Float64Array.from(r)), b: Float64Array.from(l.b) }));
  const kind = names.map((n) => KINDS.findIndex((k) => n.startsWith(k + '_')));
  const chest = mj.mj_name2id(model, BODY, 'torso');
  const jointAt = new Map(Array.from({ length: model.njnt }, (_, j) => [mj.mj_id2name(model, JOINT, j), jq[j]]));

  const obs = new Float64Array(mean.length);
  const last = new Float64Array(legs.length);
  const target = new Float64Array(nu);
  const used = new Float64Array(KINDS.length); // the share of peak torque each kind of leg motor is giving, eased
  const now = new Float64Array(KINDS.length);
  const force = [0, 0, 0];
  let ask = 0.3;
  let ticks = 0; // physics steps since it was stood up
  let pushLeft = 0; // physics steps a push still has to run
  let fellAt = null;
  let tilt = 0;

  const qpos = () => view(data.qpos);
  const qvel = () => view(data.qvel);

  function stand() {
    mj.mj_resetData(model, data);
    qpos().set(doc.start);
    view(data.xfrc_applied).fill(0);
    mj.mj_forward(model, data);
    last.fill(0);
    target.set(pose);
    used.fill(0);
    ticks = 0;
    pushLeft = 0;
    fellAt = null;
    tilt = 0;
  }

  // which way is down, in its own frame
  function down(q) {
    const w = q[3], x = q[4], y = q[5], z = q[6];
    return [-2 * (x * z - w * y), -2 * (y * z + w * x), -(1 - 2 * (x * x + y * y))];
  }

  const yaw = (q) => Math.atan2(2 * (q[3] * q[6] + q[4] * q[5]), 1 - 2 * (q[5] * q[5] + q[6] * q[6]));

  function decide() {
    const q = qpos();
    const v = qvel();
    const d = down(q);
    const turn = 2 * Math.PI * (((ticks * dt) / doc.period_s) % 1);
    let k = 0;
    obs[k++] = v[3]; obs[k++] = v[4]; obs[k++] = v[5];
    obs[k++] = d[0]; obs[k++] = d[1]; obs[k++] = d[2];
    if (doc.format !== 'instar-walk/1') obs[k++] = yaw(q);
    obs[k++] = ask;
    obs[k++] = Math.sin(turn);
    obs[k++] = Math.cos(turn);
    for (let i = 0; i < nu; i++) obs[k++] = q[qa[i]] - pose[i];
    for (let i = 0; i < nu; i++) obs[k++] = v[va[i]] * 0.05;
    for (let i = 0; i < last.length; i++) obs[k++] = last[i];
    let x = new Float64Array(obs.length);
    for (let i = 0; i < x.length; i++) x[i] = (obs[i] - mean[i]) / (std[i] + 1e-8);
    layers.forEach((l, n) => {
      const out = Float64Array.from(l.b);
      for (let i = 0; i < x.length; i++) {
        const xi = x[i];
        const row = l.w[i];
        for (let j = 0; j < out.length; j++) out[j] += xi * row[j];
      }
      if (n < layers.length - 1) for (let j = 0; j < out.length; j++) out[j] = out[j] / (1 + Math.exp(-out[j]));
      x = out;
    });
    target.set(pose);
    for (let i = 0; i < legs.length; i++) {
      last[i] = Math.tanh(x[i]);
      target[legs[i]] += doc.reach_rad * last[i];
    }
    for (let i = 0; i < nu; i++) target[i] = clamp(target[i], lo[i], hi[i]);
    tilt = (Math.acos(clamp(-d[2], -1, 1)) * 180) / Math.PI;
    if (fellAt === null && (-d[2] < 0.5 || q[2] < 0.5 * doc.start[2])) fellAt = ticks * dt;
  }

  // one physics step: every motor holds its target and gives no more than it can at the speed it turns
  function tick() {
    if (ticks % FRAMES === 0) decide();
    const q = qpos();
    const v = qvel();
    const ctrl = view(data.ctrl);
    now.fill(0);
    for (let i = 0; i < nu; i++) {
      const qd = v[va[i]];
      const u = clamp(kp[i] * (target[i] - q[qa[i]]) - kd[i] * qd, -limit[i] * clamp(1 + qd / w0[i], 0, 1), limit[i] * clamp(1 - qd / w0[i], 0, 1));
      ctrl[i] = u;
      if (kind[i] >= 0) now[kind[i]] = Math.max(now[kind[i]], Math.abs(u) / peak[i]);
    }
    if (pushLeft > 0) {
      const f = view(data.xfrc_applied);
      pushLeft -= 1;
      for (let k = 0; k < 3; k++) f[chest * 6 + k] = pushLeft > 0 ? force[k] : 0;
    }
    mj.mj_step(model, data);
    ticks += 1;
    for (let k = 0; k < used.length; k++) used[k] = now[k] > used[k] ? now[k] : used[k] + (now[k] - used[k]) * 0.004;
  }

  stand();

  return {
    dt,
    names,
    speeds: doc.speeds_mps,
    tick,
    stand,
    /** As many physics steps as a stretch of time holds. */
    run(seconds) {
      for (let n = Math.round(seconds / dt); n > 0; n--) tick();
    },
    ask(v) {
      ask = clamp(v, doc.speeds_mps[0], doc.speeds_mps[1]);
    },
    /** A shove at the chest for a tenth of a second: newtons along x and y of the floor. */
    push(fx, fy) {
      force[0] = fx; force[1] = fy; force[2] = 0;
      pushLeft = Math.round(0.1 / dt) + 1;
    },
    get asked() { return ask; },
    get seconds() { return ticks * dt; },
    get fell() { return fellAt; },
    get tilt() { return tilt; },
    get used() { return used; },
    get root() { return qpos().subarray(0, 7); },
    get yaw() { return yaw(qpos()); },
    get speed() { const v = qvel(); return Math.hypot(v[0], v[1]); },
    /** The angle of a joint by its name in the model. */
    angle(name) {
      const a = jointAt.get(name);
      return a === undefined ? 0 : qpos()[a];
    },
    stop() {
      try { data.delete(); } catch {}
      try { model.delete(); } catch {}
    },
  };
}
