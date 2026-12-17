/**
 * visualizer.js
 * Universal WebGL1/WebGL2 Studio PBR Dual-Viewport Renderer (Single-Canvas Compositor):
 *   - Loads ./stl/cobot_6axis_vbo.stl (IIS-safe .stl extension!) + ./js/cobotSmoothManifest.js
 *     containing all 63,901 full-resolution 38-deg auto-smooth triangles from Blender 5.3!
 *   - Composites directly onto #armCanvas via offscreen WebGL + drawImage (zero DOM stacking bugs,
 *     works on WebGL2, WebGL1, and Windows Remote Desktop software GPUs!).
 *   - Left Viewport (Top-Down Workspace): Slate-blue Blender floor (#52667c), 50mm grid,
 *     seafoam-emerald reachable zone, cream-gold 100x100mm G-code sheet, depth-masked uniform
 *     drop shadow, and smooth PBR 3D Cobot!
 *   - Right Viewport (Side Profile): Deep blueprint slate (#394b60), 50mm R/Z elevation grid,
 *     ice-cyan CAD datum lines, peach-tan Z=0 desk bar, translucent X-Ray Upright Home Ghost,
 *     and smooth PBR Active 3D Cobot!
 */

import { COBOT_SMOOTH_MANIFEST } from './cobotSmoothManifest.js?v=part12_screws_v29';

const DEG2RAD = Math.PI / 180;

function m4Identity() {
  return new Float32Array([
    1, 0, 0, 0,
    0, 1, 0, 0,
    0, 0, 1, 0,
    0, 0, 0, 1,
  ]);
}

function m4Mul(A, B) {
  const out = new Float32Array(16);
  for (let col = 0; col < 4; col++) {
    const c4 = col * 4;
    const b0 = B[c4], b1 = B[c4 + 1], b2 = B[c4 + 2], b3 = B[c4 + 3];
    out[c4]     = A[0] * b0 + A[4] * b1 + A[8]  * b2 + A[12] * b3;
    out[c4 + 1] = A[1] * b0 + A[5] * b1 + A[9]  * b2 + A[13] * b3;
    out[c4 + 2] = A[2] * b0 + A[6] * b1 + A[10] * b2 + A[14] * b3;
    out[c4 + 3] = A[3] * b0 + A[7] * b1 + A[11] * b2 + A[15] * b3;
  }
  return out;
}

function m4Translate(tx, ty, tz) {
  return new Float32Array([
    1, 0, 0, 0,
    0, 1, 0, 0,
    0, 0, 1, 0,
    tx, ty, tz, 1,
  ]);
}

function m4RotX(rad) {
  const c = Math.cos(rad), s = Math.sin(rad);
  return new Float32Array([
    1, 0, 0, 0,
    0, c, s, 0,
    0, -s, c, 0,
    0, 0, 0, 1,
  ]);
}

function m4RotY(rad) {
  const c = Math.cos(rad), s = Math.sin(rad);
  return new Float32Array([
    c, 0, -s, 0,
    0, 1, 0, 0,
    s, 0, c, 0,
    0, 0, 0, 1,
  ]);
}

function m4RotZ(rad) {
  const c = Math.cos(rad), s = Math.sin(rad);
  return new Float32Array([
    c, s, 0, 0,
    -s, c, 0, 0,
    0, 0, 1, 0,
    0, 0, 0, 1,
  ]);
}

// Top-Down Orthographic Projection: maps world (wx, wy, wz) -> NDC matching toPx(wx, wy)
// Note: wz in [0..700] maps to z_ndc in [0.20 .. -0.55], always strictly < shadow depth 0.85!
function m4TopDownProj(wL, H, cxLoc, cyLoc, scale) {
  const sx = (2 * scale) / wL;
  const tx = (2 * cxLoc) / wL - 1;
  const sy = (2 * scale) / H;
  const ty = 1 - (2 * cyLoc) / H;
  const sz = -1 / 1080;
  return new Float32Array([
    sx, 0,  0,    0,
    0,  sy, 0,    0,
    0,  0,  sz,   0,
    tx, ty, 0.20, 1,
  ]);
}

// Side-Profile Orthographic Projection (camera on +X_ws looking toward -X_ws):
//   Screen Right = +Y_ws (forward reach), Screen Up = +Z_ws (height), Closer = +X_ws!
function m4SideProfileProj(wR, H, oxLoc, deskYLoc, scale) {
  const sx = (2 * scale) / wR;
  const tx = (2 * oxLoc) / wR - 1;
  const sy = (2 * scale) / H;
  const ty = 1 - (2 * deskYLoc) / H;
  const sz = -1 / 550;
  return new Float32Array([
    0,  0,  sz, 0,
    sx, 0,  0,  0,
    0,  sy, 0,  0,
    tx, ty, 0,  1,
  ]);
}

// Universal GLSL 1.00 Shaders (runs identically on WebGL2, WebGL1, and RDP software renderers!)
const VS_SRC = `
precision highp float;

attribute vec3 aPos;
attribute vec3 aNormal;

uniform mat4 uModel;
uniform mat4 uProj;
uniform float uPassMode; // 0.0 = PBR Solid, 1.0 = X-Ray Upright Ghost, 2.0 = Desk Z=0 Drop Shadow

varying vec3 vWorldNormal;

void main() {
  vec4 wp = uModel * vec4(aPos, 1.0);
  vec3 wn = (uModel * vec4(aNormal, 0.0)).xyz;

  if (uPassMode > 1.5) {
    float h = max(0.0, wp.z);
    vec3 sp = vec3(wp.x - 0.34 * h, wp.y - 0.42 * h, 0.0);
    vec4 cp = uProj * vec4(sp, 1.0);
    vWorldNormal = vec3(0.0, 0.0, 1.0);
    gl_Position = vec4(cp.xy, 0.85 * cp.w, cp.w);
  } else {
    vWorldNormal = wn;
    gl_Position = uProj * wp;
  }
}
`;

const FS_SRC = `
precision highp float;

varying vec3 vWorldNormal;

uniform float uPassMode;    // 0.0 = PBR Solid, 1.0 = X-Ray Ghost, 2.0 = Desk Shadow
uniform float uViewType;    // 0.0 = Top-Down (-Z view), 1.0 = Side-Profile (+X -> -X view)
uniform vec3 uBaseColor;
uniform float uMetallic;
uniform float uRoughness;
uniform float uEmission;
uniform float uOpacity;

void main() {
  if (uPassMode > 1.5) {
    gl_FragColor = vec4(0.06, 0.10, 0.16, 0.28);
    return;
  }

  vec3 V = (uViewType < 0.5) ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
  float nLen = length(vWorldNormal);
  vec3 N = (nLen > 1e-5) ? (vWorldNormal / nLen) : V;
  if (dot(N, V) < 0.0) {
    N = -N;
  }

  if (uPassMode > 0.5) {
    float ndotv = clamp(dot(N, V), 0.0, 1.0);
    float fresnel = pow(1.0 - ndotv, 1.65);
    vec3 xrayCol = mix(vec3(0.56, 0.78, 0.94), vec3(0.84, 0.95, 1.0), fresnel);
    float alpha = mix(0.14, 0.35, fresnel);
    gl_FragColor = vec4(xrayCol, alpha);
    return;
  }

  // Blender EEVEE 3-Sun Studio PBR Shading
  vec3 L1 = (uViewType < 0.5)
    ? normalize(vec3(0.36, 0.42, 0.83))
    : normalize(vec3(0.76, 0.36, 0.54));
  vec3 L2 = (uViewType < 0.5)
    ? normalize(vec3(-0.62, -0.35, 0.70))
    : normalize(vec3(0.52, -0.68, 0.51));
  vec3 L3 = (uViewType < 0.5)
    ? normalize(vec3(0.10, -0.78, 0.61))
    : normalize(vec3(0.30, 0.25, -0.92));

  float diff1 = max(dot(N, L1), 0.0);
  float diff2 = max(dot(N, L2), 0.0);
  float diff3 = max(dot(N, L3), 0.0);

  float skyFactor = 0.5 + 0.5 * N.z;
  vec3 hemiAmb = mix(vec3(0.30, 0.36, 0.43), vec3(0.52, 0.58, 0.65), skyFactor);

  vec3 diffuseColor = uBaseColor * (1.0 - 0.55 * uMetallic);
  vec3 specColor = mix(vec3(0.055), uBaseColor, uMetallic);

  float shininess = mix(96.0, 10.0, clamp(uRoughness, 0.08, 0.95));
  float specStrength = mix(0.55, 0.06, clamp(uRoughness, 0.08, 0.95));

  vec3 H1 = normalize(L1 + V);
  vec3 H2 = normalize(L2 + V);
  float spec1 = pow(max(dot(N, H1), 0.0), shininess) * specStrength;
  float spec2 = pow(max(dot(N, H2), 0.0), shininess * 0.7) * (specStrength * 0.35);

  vec3 color = diffuseColor * (hemiAmb + 0.62 * diff1 + 0.26 * diff2 + 0.14 * diff3)
             + specColor * (spec1 + spec2)
             + uBaseColor * uEmission;

  color = color / (1.0 + 0.14 * color);
  color = pow(clamp(color, 0.0, 1.0), vec3(0.95));

  gl_FragColor = vec4(color, uOpacity);
}
`;

function compileShader(gl, type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    console.error('WebGL shader compile error:', gl.getShaderInfoLog(sh));
    gl.deleteShader(sh);
    return null;
  }
  return sh;
}

export class ArmVisualizer {
  constructor(canvas, { onCanvasTarget } = {}) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.onCanvasTarget = onCanvasTarget || (() => {});

    this.mouseControlEnabled = true;
    this.isDragging = false;
    this.renderStyle = 'blender3d'; // 'blender3d' | 'hybrid' | 'skeleton'
    this.explodeFactor = 0;         // 0 = Assembled | 0.55 = Half Exploded | 1.0 = Full Exploded View

    this.gcodePreview = [];
    this.inkTrail = [];
    this.teachWaypoints = [];

    this.state = null;
    this.topViewTransform = { cx: 0, cy: 0, scale: 1, width: 0 };
    this.sideViewTransform = { originX: 0, deskY: 0, scale: 1, x0: 0, width: 0 };
    this.wallEaselRect = null; // Interactive X vs Z Lane front-of-wall easel in Wall Mode!
    this.dragZone = null;      // 'top' | 'side' | 'easel'

    this.glReady = false;
    this.statusNote = 'Loading 3D Blender CAD...';
    this.manifest = COBOT_SMOOTH_MANIFEST;

    this.glCanvas = document.createElement('canvas');
    this.initWebGL();
    this.loadSmoothBlenderVBO();

    this.setupEvents();
    window.addEventListener('resize', () => this.resize());
    setTimeout(() => this.resize(), 0);
  }

  initWebGL() {
    const optsPrimary = { alpha: true, antialias: true, depth: true, preserveDrawingBuffer: true };
    const optsFallback = { alpha: true, antialias: false, depth: true, preserveDrawingBuffer: true };
    const gl = this.glCanvas.getContext('webgl2', optsPrimary)
            || this.glCanvas.getContext('webgl', optsPrimary)
            || this.glCanvas.getContext('webgl', optsFallback)
            || this.glCanvas.getContext('experimental-webgl', optsFallback);

    if (!gl) {
      this.statusNote = 'WebGL unavailable — showing 2D vectors';
      return;
    }
    this.gl = gl;

    const vs = compileShader(gl, gl.VERTEX_SHADER, VS_SRC);
    const fs = compileShader(gl, gl.FRAGMENT_SHADER, FS_SRC);
    if (!vs || !fs) {
      this.statusNote = 'Shader compile fallback';
      return;
    }

    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.bindAttribLocation(prog, 0, 'aPos');
    gl.bindAttribLocation(prog, 1, 'aNormal');
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      console.error('WebGL link error:', gl.getProgramInfoLog(prog));
      this.statusNote = 'Shader link fallback';
      return;
    }

    this.prog = prog;
    this.uLoc = {
      uModel: gl.getUniformLocation(prog, 'uModel'),
      uProj: gl.getUniformLocation(prog, 'uProj'),
      uPassMode: gl.getUniformLocation(prog, 'uPassMode'),
      uViewType: gl.getUniformLocation(prog, 'uViewType'),
      uBaseColor: gl.getUniformLocation(prog, 'uBaseColor'),
      uMetallic: gl.getUniformLocation(prog, 'uMetallic'),
      uRoughness: gl.getUniformLocation(prog, 'uRoughness'),
      uEmission: gl.getUniformLocation(prog, 'uEmission'),
      uOpacity: gl.getUniformLocation(prog, 'uOpacity'),
    };
  }

  async loadSmoothBlenderVBO() {
    if (!this.gl || !this.prog) return;
    try {
      // Loaded from ./stl/ with .stl extension — 100% whitelisted by Windows IIS!
      const resp = await fetch('./stl/cobot_6axis_vbo.stl?v=part12_screws_v29');
      if (!resp.ok) {
        this.statusNote = `3D mesh HTTP ${resp.status}`;
        this.render();
        return;
      }

      const binBuf = await resp.arrayBuffer();
      const gl = this.gl;
      const vbo = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      gl.bufferData(gl.ARRAY_BUFFER, binBuf, gl.STATIC_DRAW);

      this.vbo = vbo;
      this.glReady = true;
      this.statusNote = '';
      this.render();
    } catch (err) {
      console.warn('Blender VBO load warning:', err);
      this.statusNote = '3D mesh load error';
      this.render();
    }
  }

  cycleRenderStyle() {
    const order = ['blender3d', 'hybrid', 'skeleton'];
    this.renderStyle = order[(order.indexOf(this.renderStyle) + 1) % order.length];
    this.render();
    return this.renderStyle;
  }

  cycleExplodeFactor() {
    const order = [0, 0.55, 1.0];
    const curIdx = order.findIndex((v) => Math.abs(v - this.explodeFactor) < 0.05);
    this.explodeFactor = order[(curIdx + 1) % order.length];
    if (this.explodeFactor > 0 && this.renderStyle === 'skeleton') {
      this.renderStyle = 'blender3d';
    }
    this.render();
    return this.explodeFactor;
  }

  resize() {
    const rect = this.canvas.parentElement.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const w = Math.max(320, rect.width);
    const h = Math.max(300, rect.height);
    const pw = Math.floor(w * dpr);
    const ph = Math.floor(h * dpr);

    this.canvas.width = pw;
    this.canvas.height = ph;
    this.canvas.style.width = `${w}px`;
    this.canvas.style.height = `${h}px`;

    this.glCanvas.width = pw;
    this.glCanvas.height = ph;

    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.dpr = dpr;
    this.logicalWidth = w;
    this.logicalHeight = h;
    this.render();
  }

  setupEvents() {
    const decodePointer = (e, zoneOverride = null) => {
      const rect = this.canvas.getBoundingClientRect();
      const px = e.clientX - rect.left;
      const py = e.clientY - rect.top;
      const drawSurface = this.state?.drawSurface || 'desk';
      const gOrig = this.state?.gcodeOrigin || { x: 0, y: 260, z: 340 };

      // 1. Check interactive Wall Front-View Easel (X vs Z Lane!) when in Wall Mode
      const ez = this.wallEaselRect;
      if (drawSurface === 'wall' && ez && (zoneOverride === 'easel' || (!zoneOverride && px >= ez.x && px <= ez.x + ez.w && py >= ez.y && py <= ez.y + ez.h))) {
        const uMm = ((px - (ez.x + ez.w * 0.5)) / ez.scale);
        const vMm = (((ez.y + ez.h * 0.5) - py) / ez.scale);
        return {
          zone: 'easel',
          x: gOrig.x + uMm,
          z: gOrig.z + vMm,
        };
      }

      // 2. Left Top-Down Workspace (X vs Y)
      const t = this.topViewTransform;
      if (zoneOverride === 'top' || (!zoneOverride && px <= t.width)) {
        return {
          zone: 'top',
          x: (px - t.cx) / t.scale,
          y: (t.cy - py) / t.scale,
        };
      }

      // 3. Right Side-Profile Viewport (Y forward reach vs Z vertical lane!)
      const s = this.sideViewTransform;
      if (s && s.scale > 0) {
        return {
          zone: 'side',
          y: (px - s.originX) / s.scale,
          z: (s.deskY - py) / s.scale,
        };
      }
      return null;
    };

    this.canvas.addEventListener('contextmenu', (e) => {
      if (!this.mouseControlEnabled) return;
      const pt = decodePointer(e, null);
      if (!pt) return;
      e.preventDefault();
      this.onCanvasTarget({ ...pt, moveOriginOnly: true });
    });

    this.canvas.addEventListener('pointerdown', (e) => {
      if (!this.mouseControlEnabled) return;
      const pt = decodePointer(e, null);
      if (!pt) return;
      if (e.altKey || e.button === 2) {
        e.preventDefault();
        this.onCanvasTarget({ ...pt, moveOriginOnly: true });
        return;
      }
      this.isDragging = true;
      this.dragZone = pt.zone;
      this.canvas.setPointerCapture(e.pointerId);
      this.onCanvasTarget({ ...pt, penDraw: e.buttons === 1 && e.shiftKey });
    });

    this.canvas.addEventListener('pointermove', (e) => {
      if (!this.isDragging || !this.mouseControlEnabled) return;
      const pt = decodePointer(e, this.dragZone);
      if (!pt) return;
      this.onCanvasTarget({ ...pt, penDraw: e.shiftKey });
    });

    const endDrag = () => {
      this.isDragging = false;
      this.dragZone = null;
    };
    this.canvas.addEventListener('pointerup', endDrag);
    this.canvas.addEventListener('pointercancel', endDrag);

    this.canvas.addEventListener('wheel', (e) => {
      if (!this.mouseControlEnabled) return;
      e.preventDefault();
      const delta = e.deltaY < 0 ? 4 : -4;
      this.onCanvasTarget({ wheelDelta: delta });
    }, { passive: false });
  }

  addInkPoint(x, y, z, penDown) {
    if (typeof z === 'boolean') {
      penDown = z;
      z = 0;
    }
    const last = this.inkTrail[this.inkTrail.length - 1];
    if (last && Math.hypot(x - last.x, y - last.y, (z || 0) - (last.z || 0)) < 0.8 && last.penDown === penDown) {
      return;
    }
    this.inkTrail.push({ x, y, z: z || 0, penDown });
    if (this.inkTrail.length > 3000) {
      this.inkTrail.shift();
    }
  }

  clearInk() {
    this.inkTrail = [];
    this.render();
  }

  update(state) {
    this.state = state;
    this.render();
  }

  computeLinkMatricesGL(cfg, rawJoints, includeJ1 = true, explodeOverride = null) {
    const raw = rawJoints || { x: 0, y: 90, z: 0, e: 0, j5: 0, j6: 0 };
    const e = explodeOverride !== null ? explodeOverride : (this.explodeFactor || 0);
    const b = includeJ1 ? ((raw.x || 0) * DEG2RAD) : 0;
    const a2 = ((raw.y || 0) * DEG2RAD) - Math.PI * 0.5;
    const relZ = cfg.linkageType === 'parallel' ? ((raw.z || 0) - (raw.y || 0)) : (raw.z || 0);
    const a3 = relZ * DEG2RAD;
    const a4 = (raw.e || 0) * DEG2RAD;
    const a5 = (raw.j5 || 0) * DEG2RAD;
    const a6 = (raw.j6 || 0) * DEG2RAD;

    const arm2X = cfg.forearmOffsetX ?? 2.5;
    const wristOffX = cfg.wristOffsetX ?? 66.5;
    const headNeck = cfg.headNeck ?? 77.8;

    const r7Enabled = Boolean(cfg?.rail7?.enabled);
    const j7Val = r7Enabled ? (Number.isFinite(raw.j7) ? raw.j7 : (cfg.rail7.offsetMm || 0)) : 0;
    const shiftX = (includeJ1 && r7Enabled && cfg.rail7.axis === 'x') ? j7Val : 0;
    const shiftY = (r7Enabled && cfg.rail7.axis === 'y') ? j7Val : 0;

    // Coaxial kinematic joint explosion offsets (mm at 100% Explode):
    //   J1 rises +54mm out of Base 32907 cover; J2 slides +44mm along Shoulder X spindle (+22mm Z);
    //   J3 slides -42mm along Elbow X spindle (+34mm Z); J4 rises +48mm along Forearm Roll Z axis;
    //   J5 slides +42mm along Wrist X spindle (+24mm Z); J6 slides +48mm forward along Tool Y barrel!
    const T0 = m4Translate(shiftX, shiftY, 0);
    const T1 = m4Mul(T0, m4Mul(m4Translate(0, 0, 54.0 * e), m4RotZ(-b)));
    const T2 = m4Mul(T1, m4Mul(m4Translate(44.0 * e, 0, cfg.baseHeight + 22.0 * e), m4RotX(a2)));
    const T3 = m4Mul(T2, m4Mul(m4Translate(-42.0 * e, 0, cfg.L1 + 34.0 * e), m4RotX(a3)));
    const T4 = m4Mul(T3, m4Mul(m4Translate(arm2X, 0, 56.0 + 48.0 * e), m4RotZ(a4)));
    const T5 = m4Mul(T4, m4Mul(m4Translate(wristOffX + 42.0 * e, 0, (cfg.L2 - 56.0) + 24.0 * e), m4RotX(a5)));
    const T6 = m4Mul(T5, m4Mul(m4Translate(0, 48.0 * e, headNeck), m4RotY(a6)));

    return {
      base_static: T0,
      j1_shoulder: T1,
      j2_upper_arm: T2,
      j3_forearm_base: T3,
      j4_forearm_roll: T4,
      j5_head_pod: T5,
      j6_tool_flange: T6,
    };
  }

  getExplodedJointAnchors(cfg, rawJoints, includeJ1 = true) {
    const mats = this.computeLinkMatricesGL(cfg, rawJoints, includeJ1);
    const pt = (M, lx = 0, ly = 0, lz = 0) => ({
      x: M[0] * lx + M[4] * ly + M[8] * lz + M[12],
      y: M[1] * lx + M[5] * ly + M[9] * lz + M[13],
      z: M[2] * lx + M[6] * ly + M[10] * lz + M[14],
    });
    return [
      { label: '01-03 Base', p: pt(mats.base_static, 0, 0, 95) },
      { label: '04-10 J1/J2', p: pt(mats.j1_shoulder, 0, 0, cfg.baseHeight * 0.68) },
      { label: '11-13 2" PVC Bicep', p: pt(mats.j2_upper_arm, 0, 0, cfg.L1 * 0.48) },
      { label: '14-15 J3 Elbow', p: pt(mats.j3_forearm_base, 0, 0, 26) },
      { label: '16A/B 2" PVC Forearm', p: pt(mats.j4_forearm_roll, 32, 0, (cfg.L2 - 56) * 0.48) },
      { label: '18-20 J5 Head', p: pt(mats.j5_head_pod, 0, 0, (cfg.headNeck ?? 77.8) * 0.55) },
      { label: '21 J6 + Cam', p: pt(mats.j6_tool_flange, 0, 14, 0) },
    ];
  }

  drawRigGL(gl, linkMats, passMode, opacity = 1.0, skipBaseForGhost = false, collidingLinkSet = null, forceAlertTint = false) {
    const links = this.manifest.links;
    gl.uniform1f(this.uLoc.uPassMode, passMode);
    gl.uniform1f(this.uLoc.uOpacity, opacity);

    for (const [linkId, M] of Object.entries(linkMats)) {
      if (skipBaseForGhost && (linkId === 'base_static' || linkId === 'j1_shoulder')) continue;
      const batches = links[linkId];
      if (!batches) continue;

      const isLinkColliding = forceAlertTint || Boolean(collidingLinkSet && collidingLinkSet.has(linkId));
      gl.uniformMatrix4fv(this.uLoc.uModel, false, M);
      for (let i = 0; i < batches.length; i++) {
        const b = batches[i];
        if (passMode === 1 && !b.ghost) continue;
        if (passMode === 0) {
          if (isLinkColliding) {
            gl.uniform3fv(this.uLoc.uBaseColor, [0.96, 0.19, 0.23]);
            gl.uniform1f(this.uLoc.uMetallic, 0.12);
            gl.uniform1f(this.uLoc.uRoughness, 0.28);
            gl.uniform1f(this.uLoc.uEmission, 0.44);
          } else {
            gl.uniform3fv(this.uLoc.uBaseColor, b.color);
            gl.uniform1f(this.uLoc.uMetallic, b.metallic);
            gl.uniform1f(this.uLoc.uRoughness, b.roughness);
            gl.uniform1f(this.uLoc.uEmission, b.emission);
          }
        }
        gl.drawArrays(gl.TRIANGLES, b.first, b.count);
      }
    }
  }

  renderOffscreenWebGL(W, H, splitX, topLayout, sideLayout, cfg, ik, collision = null, blockedAttemptIk = null) {
    const gl = this.gl;
    if (!gl || !this.glReady || !this.vbo) return false;

    const dpr = this.dpr || 1;
    const pw = Math.floor(W * dpr);
    const ph = Math.floor(H * dpr);

    gl.enable(gl.SCISSOR_TEST);
    gl.viewport(0, 0, pw, ph);
    gl.scissor(0, 0, pw, ph);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

    const solidOpacity = this.renderStyle === 'hybrid' ? 0.72 : 1.0;
    const rawJoints = ik.rawJoints || ik.joints || { x: 0, y: 90, z: 0, e: 0, j5: 0, j6: 0 };
    const collidingSet = collision && Array.isArray(collision.collidingLinks) && collision.collidingLinks.length > 0
      ? new Set(collision.collidingLinks)
      : null;
    const attemptRaw = blockedAttemptIk
      ? (blockedAttemptIk.rawJoints || blockedAttemptIk.joints || null)
      : null;

    gl.useProgram(this.prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, this.vbo);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0);
    gl.enableVertexAttribArray(1);
    gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 24, 12);

    gl.enable(gl.DEPTH_TEST);

    // 1. LEFT VIEWPORT: BLENDER TOP-DOWN WORKSPACE (Depth-Masked Soft Shadow + Smooth PBR Cobot)
    const wLPx = Math.floor(splitX * dpr);
    gl.viewport(0, 0, wLPx, ph);
    gl.scissor(0, 0, wLPx, ph);

    const projTop = m4TopDownProj(splitX, H, topLayout.cx, topLayout.cy, topLayout.scale);
    gl.uniformMatrix4fv(this.uLoc.uProj, false, projTop);
    gl.uniform1f(this.uLoc.uViewType, 0.0);

    const matsTop = this.computeLinkMatricesGL(cfg, rawJoints, true);

    // Pass 1A: Uniform Single-Hit Drop Shadow on Desk Z=0 (uses depthFunc(LESS) at z=0.85 — zero stencil needed!)
    gl.enable(gl.BLEND);
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthFunc(gl.LESS);
    gl.depthMask(true);
    this.drawRigGL(gl, matsTop, 2, 1.0, false);

    // Pass 1B: Full-Resolution Smooth PBR 3D Cobot (colliding links highlighted in warning red!)
    gl.depthFunc(gl.LEQUAL);
    if (solidOpacity >= 0.99) {
      gl.disable(gl.BLEND);
    }
    this.drawRigGL(gl, matsTop, 0, solidOpacity, false, collidingSet);

    // Pass 1C: Translucent Crimson Blocked-Attempt Ghost if Collision Guard intercepted a move
    if (attemptRaw) {
      const attemptMatsTop = this.computeLinkMatricesGL(cfg, attemptRaw, true);
      gl.enable(gl.BLEND);
      gl.depthMask(false);
      this.drawRigGL(gl, attemptMatsTop, 0, 0.28, true, collidingSet, true);
      gl.depthMask(true);
    }

    // 2. RIGHT VIEWPORT: BLENDER SIDE PROFILE (X-Ray Upright Ghost + Active Smooth PBR Cobot)
    const wRPx = pw - wLPx;
    gl.viewport(wLPx, 0, wRPx, ph);
    gl.scissor(wLPx, 0, wRPx, ph);
    gl.clear(gl.DEPTH_BUFFER_BIT);

    const wR = W - splitX;
    const projSide = m4SideProfileProj(wR, H, sideLayout.originX - splitX, sideLayout.deskY, sideLayout.scale);
    gl.uniformMatrix4fv(this.uLoc.uProj, false, projSide);
    gl.uniform1f(this.uLoc.uViewType, 1.0);

    // Pass 2A: Translucent Ice-Blue X-Ray Upright CAD Home Ghost (hidden while Exploded View is active for clean inspection)
    if (this.explodeFactor <= 0.01) {
      const homeMats = this.computeLinkMatricesGL(cfg, { x: 0, y: 90, z: 0, e: 0, j5: 0, j6: 0 }, false, 0);
      gl.enable(gl.BLEND);
      gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
      gl.depthMask(false);
      this.drawRigGL(gl, homeMats, 1, 1.0, true);
      gl.depthMask(true);
    }

    // Pass 2B: Clear depth so Active Smooth PBR Cobot renders crisply in front of the Upright Ghost!
    gl.clear(gl.DEPTH_BUFFER_BIT);
    if (solidOpacity >= 0.99) {
      gl.disable(gl.BLEND);
    }
    const matsSide = this.computeLinkMatricesGL(cfg, rawJoints, false);
    this.drawRigGL(gl, matsSide, 0, solidOpacity, false, collidingSet);

    // Pass 2C: Translucent Crimson Blocked-Attempt Ghost in Side Profile
    if (attemptRaw) {
      const attemptMatsSide = this.computeLinkMatricesGL(cfg, attemptRaw, false);
      gl.enable(gl.BLEND);
      gl.depthMask(false);
      this.drawRigGL(gl, attemptMatsSide, 0, 0.28, true, collidingSet, true);
      gl.depthMask(true);
    }

    gl.disable(gl.SCISSOR_TEST);
    return true;
  }

  render() {
    const ctx = this.ctx;
    const W = this.logicalWidth || 800;
    const H = this.logicalHeight || 440;

    ctx.clearRect(0, 0, W, H);

    if (!this.state) return;
    const {
      cfg,
      target,
      ik,
      gripperAngle = 45,
      gcodeOrigin = { x: 0, y: 248, z: 0 },
      drawSurface = 'desk',
      collision = null,
      blockedAttemptIk = null,
      collisionGuardEnabled = true,
    } = this.state;

    const splitX = Math.floor(W * 0.56);
    const useWebGL3D = cfg.mode === 'articulated' && this.glReady && this.renderStyle !== 'skeleton' && ik && ik.valid;

    // 1. Draw Blender Slate-Blue Blueprint Backgrounds, Grids, Emerald Reach Zone, G-Code Sheet/Wall & Datum Bars
    const topLayout = this.drawTopDownUnderlay(ctx, 0, 0, splitX, H, cfg, target, gcodeOrigin, drawSurface, collision);
    const sideLayout = this.drawSideProfileUnderlay(ctx, splitX, 0, W - splitX, H, cfg, gcodeOrigin, drawSurface, collision);

    // 2. Render & Stamp Full-Resolution 63,901-Triangle Smooth WebGL 3D Cobot directly onto #armCanvas!
    if (useWebGL3D) {
      const ok = this.renderOffscreenWebGL(W, H, splitX, topLayout, sideLayout, cfg, ik, collision, blockedAttemptIk);
      if (ok) {
        ctx.drawImage(this.glCanvas, 0, 0, W, H);
      }
    }

    // 3. Draw Crisp HUD Labels, Waypoints, Wall X/Z Easel Monitor, TCP Reticle & Collision Safety Banner
    this.drawTopDownHud(ctx, 0, 0, splitX, H, topLayout, cfg, target, ik, gcodeOrigin, drawSurface, useWebGL3D, collision, collisionGuardEnabled);
    this.drawSideProfileHud(ctx, splitX, 0, W - splitX, H, sideLayout, cfg, target, ik, gripperAngle, gcodeOrigin, drawSurface, useWebGL3D, collision);

    // Divider line
    ctx.strokeStyle = 'rgba(15, 23, 42, 0.88)';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(splitX, 0);
    ctx.lineTo(splitX, H);
    ctx.stroke();
  }

  drawTopDownUnderlay(ctx, x0, y0, w, h, cfg, target, gcodeOrigin, drawSurface = 'desk', collision = null) {
    const isWall = drawSurface === 'wall';
    const pitchRad = ((target.pitch !== undefined ? target.pitch : (isWall ? 0 : -90)) * Math.PI) / 180;
    const headNeck = cfg.headNeck ?? 77.8;
    const dLat = cfg.mode === 'articulated' ? ((cfg.forearmOffsetX ?? 2.5) + (cfg.wristOffsetX ?? 66.5)) : 0;
    const dYHead = cfg.mode === 'articulated'
      ? (-headNeck * Math.sin(pitchRad) + cfg.toolOffsetZ * Math.cos(pitchRad))
      : 0;

    const maxPlanarY = cfg.L1 + cfg.L2 + Math.max(0, dYHead);
    const maxR = Math.hypot(dLat, maxPlanarY);
    const refZ = isWall ? (gcodeOrigin.z || 340) : 0;
    const deskDz = (refZ - (headNeck * Math.cos(pitchRad) + cfg.toolOffsetZ * Math.sin(pitchRad))) - cfg.baseHeight;
    const deskWristMaxSq = (cfg.L1 + cfg.L2) ** 2 - deskDz * deskDz;
    const deskMaxR = deskWristMaxSq > 0 ? Math.hypot(dLat, Math.sqrt(deskWristMaxSq) + dYHead) : maxR;

    const r7 = cfg.rail7;
    const railOn = Boolean(r7 && r7.enabled);
    const railAxis = r7?.axis || 'x';
    const halfT = railOn ? Math.max(0, (r7.travelMm || 235) * 0.5) : 0;
    const curJ7 = railOn ? (Number.isFinite(target?.j7) ? target.j7 : (r7.offsetMm || 0)) : 0;
    const shiftX = (railOn && railAxis === 'x') ? curJ7 : 0;
    const shiftY = (railOn && railAxis === 'y') ? curJ7 : 0;
    const extraX = (railOn && railAxis === 'x') ? halfT : 0;
    const extraY = (railOn && railAxis === 'y') ? halfT : 0;

    const expPad = (this.explodeFactor || 0) * 145;
    const scale = Math.min(
      (w * 0.46) / (maxR + extraX + 26 + expPad * 0.7),
      (h * 0.72) / (maxR + extraY + 42 + expPad * 0.7)
    );
    const cx = x0 + w * 0.5;
    const cy = y0 + h * (railOn && railAxis === 'y' ? 0.73 : 0.78);

    this.topViewTransform = { cx, cy, scale, width: w };
    const toPx = (mx, my) => ({ x: cx + mx * scale, y: cy - my * scale });

    ctx.save();
    ctx.beginPath();
    ctx.rect(x0, y0, w, h);
    ctx.clip();

    // Blender Slate-Blue Desk Surface (#52667c)
    ctx.fillStyle = '#52667c';
    ctx.fillRect(x0, y0, w, h);

    // 50 mm Blueprint Grid (expanded to +/-650mm for 7-Axis Ender-3 Linear Rail!)
    ctx.strokeStyle = 'rgba(186, 206, 226, 0.36)';
    ctx.lineWidth = 1;
    for (let gx = -650; gx <= 650; gx += 50) {
      const p = toPx(gx, 0);
      ctx.beginPath();
      ctx.moveTo(p.x, y0);
      ctx.lineTo(p.x, y0 + h);
      ctx.stroke();
    }
    for (let gy = -300; gy <= 600; gy += 50) {
      const p = toPx(0, gy);
      ctx.beginPath();
      ctx.moveTo(x0, p.y);
      ctx.lineTo(x0 + w, p.y);
      ctx.stroke();
    }

    // Principal Datum Axes
    ctx.strokeStyle = 'rgba(218, 236, 252, 0.78)';
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(cx, y0);
    ctx.lineTo(cx, y0 + h);
    ctx.moveTo(x0, cy);
    ctx.lineTo(x0 + w, cy);
    ctx.stroke();

    // Seafoam-Emerald Reachable Zone (expands into a wide 7-Axis Stadium Envelope when J7 Rail is active!)
    ctx.fillStyle = 'rgba(104, 178, 165, 0.58)';
    ctx.strokeStyle = '#dceff2';
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    if (railOn && railAxis === 'x' && halfT > 1) {
      const pL = toPx(-halfT, 0);
      const pR = toPx(halfT, 0);
      ctx.arc(pL.x, pL.y, deskMaxR * scale, Math.PI, Math.PI * 1.5, false);
      ctx.lineTo(pR.x, pR.y - deskMaxR * scale);
      ctx.arc(pR.x, pR.y, deskMaxR * scale, Math.PI * 1.5, 0, false);
      ctx.lineTo(pL.x - deskMaxR * scale, pL.y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    } else if (railOn && railAxis === 'y' && halfT > 1) {
      const pTop = toPx(0, halfT);
      const pBot = toPx(0, -halfT);
      ctx.arc(pTop.x, pTop.y, deskMaxR * scale, Math.PI, 0, false);
      ctx.lineTo(pBot.x + deskMaxR * scale, pBot.y);
      ctx.lineTo(pBot.x - deskMaxR * scale, pBot.y);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    } else {
      ctx.arc(cx, cy, deskMaxR * scale, Math.PI, 0, false);
      ctx.arc(cx, cy, Math.max(4, Math.abs(dLat)) * scale, 0, Math.PI, true);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }

    // Outer Elevated Reach Arc / Stadium
    ctx.strokeStyle = 'rgba(222, 238, 252, 0.85)';
    ctx.lineWidth = 2.0;
    ctx.beginPath();
    if (railOn && railAxis === 'x' && halfT > 1) {
      const pL = toPx(-halfT, 0);
      const pR = toPx(halfT, 0);
      ctx.arc(pL.x, pL.y, maxR * scale, Math.PI, Math.PI * 1.5, false);
      ctx.lineTo(pR.x, pR.y - maxR * scale);
      ctx.arc(pR.x, pR.y, maxR * scale, Math.PI * 1.5, 0, false);
    } else {
      const pOrig = toPx(shiftX, shiftY);
      ctx.arc(pOrig.x, pOrig.y, maxR * scale, Math.PI, 0, false);
    }
    ctx.stroke();

    // Physical Ender-3 4040 V-Slot Linear Rail + GT2 Belt + J7 Motor + Z-STOP Switch Underlay!
    if (railOn) {
      if (railAxis === 'x') {
        const railHalfSpan = halfT + 105;
        const rTL = toPx(-railHalfSpan, 56);
        const rW = (railHalfSpan * 2) * scale;
        const rH = Math.max(10, 40 * scale);
        // Anodized 4040 Aluminum Extrusion
        ctx.fillStyle = '#1e293b';
        ctx.strokeStyle = '#94a3b8';
        ctx.lineWidth = 1.4;
        ctx.fillRect(rTL.x, rTL.y, rW, rH);
        ctx.strokeRect(rTL.x, rTL.y, rW, rH);
        // 6mm GT2 Belt centerline + T-slots
        ctx.strokeStyle = '#f97316';
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(rTL.x + 6, rTL.y + rH * 0.5);
        ctx.lineTo(rTL.x + rW - 6, rTL.y + rH * 0.5);
        ctx.stroke();
        // J7 42-40 Stepper + Z-STOP Endstop at Left (-halfT) Home End
        ctx.fillStyle = '#0f172a';
        ctx.fillRect(rTL.x - 16 * scale, rTL.y - 2 * scale, 16 * scale, 44 * scale);
        ctx.fillStyle = '#fb923c';
        ctx.fillRect(rTL.x + 2, rTL.y - 4, 8, 5);
      } else {
        const railHalfSpan = halfT + 105;
        const rTL = toPx(-20, railHalfSpan + 36);
        const rW = Math.max(10, 40 * scale);
        const rH = (railHalfSpan * 2) * scale;
        ctx.fillStyle = '#1e293b';
        ctx.strokeStyle = '#94a3b8';
        ctx.lineWidth = 1.4;
        ctx.fillRect(rTL.x, rTL.y, rW, rH);
        ctx.strokeRect(rTL.x, rTL.y, rW, rH);
        ctx.strokeStyle = '#f97316';
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(rTL.x + rW * 0.5, rTL.y + 6);
        ctx.lineTo(rTL.x + rW * 0.5, rTL.y + rH - 6);
        ctx.stroke();
      }
    }

    if (isWall) {
      // Top-Down Cross-Section of the Vertical Wall Plane at Y = gcodeOrigin.y — spans FULL arm + rail reach!
      const localWallY = Math.max(40, (gcodeOrigin.y || 295) - shiftY);
      const localWallXReach = Math.sqrt(Math.max(60 * 60, maxR * maxR - localWallY * localWallY * 0.55));
      const boardHalf = Math.round(localWallXReach + extraX);
      const spanHalf = boardHalf + 45;
      const wallL = toPx(-spanHalf, gcodeOrigin.y);
      const wallR = toPx(spanHalf, gcodeOrigin.y);
      const boardL = toPx(-boardHalf, gcodeOrigin.y);
      const boardR = toPx(boardHalf, gcodeOrigin.y);

      // Wall hatching behind Y = gcodeOrigin.y
      ctx.strokeStyle = 'rgba(248, 250, 252, 0.25)';
      ctx.lineWidth = 1;
      for (let hx = wallL.x + 6; hx < wallR.x; hx += 10) {
        ctx.beginPath();
        ctx.moveTo(hx, wallL.y);
        ctx.lineTo(hx + 6, wallL.y - 8);
        ctx.stroke();
      }

      // Main Wall Plane Line
      ctx.strokeStyle = 'rgba(226, 232, 240, 0.78)';
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(wallL.x, wallL.y);
      ctx.lineTo(wallR.x, wallR.y);
      ctx.stroke();

      // Full-Reach Active Wall Drawable Span along Y-plane
      ctx.strokeStyle = '#fde047';
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.moveTo(boardL.x, boardL.y);
      ctx.lineTo(boardR.x, boardR.y);
      ctx.stroke();

      ctx.fillStyle = '#fef08a';
      ctx.font = '600 10px system-ui, sans-serif';
      ctx.fillText(`FULL-REACH WALL Y=${Math.round(gcodeOrigin.y)}mm (${boardHalf * 2}mm WIDE)`, boardL.x, boardL.y - 11);
    } else {
      // Full-Reach Ground (Z=0) Drawable Canvas Contour — matches the ENTIRE reachable Z=0 stadium/horseshoe!
      const drawR = Math.max(80, deskMaxR - 3);
      ctx.save();
      ctx.fillStyle = 'rgba(232, 220, 156, 0.24)';
      ctx.strokeStyle = 'rgba(253, 230, 138, 0.85)';
      ctx.lineWidth = 1.8;
      ctx.setLineDash([7, 4]);
      ctx.beginPath();
      if (railOn && railAxis === 'x' && halfT > 1) {
        const pL = toPx(-halfT, 0);
        const pR = toPx(halfT, 0);
        ctx.arc(pL.x, pL.y, drawR * scale, Math.PI, Math.PI * 1.5, false);
        ctx.lineTo(pR.x, pR.y - drawR * scale);
        ctx.arc(pR.x, pR.y, drawR * scale, Math.PI * 1.5, 0, false);
        // Carve inner cutout only around the moving base's minimum clearance footprint
        const bR = toPx(shiftX + 118, 0);
        const bTR = toPx(shiftX + 118, 158);
        const bTL = toPx(shiftX - 118, 158);
        const bL = toPx(shiftX - 118, 0);
        ctx.lineTo(bR.x, bR.y);
        ctx.lineTo(bTR.x, bTR.y);
        ctx.lineTo(bTL.x, bTL.y);
        ctx.lineTo(bL.x, bL.y);
        ctx.closePath();
      } else if (railOn && railAxis === 'y' && halfT > 1) {
        const pTop = toPx(0, halfT);
        const pBot = toPx(0, -halfT);
        ctx.arc(pTop.x, pTop.y, drawR * scale, Math.PI, 0, false);
        ctx.lineTo(pBot.x + drawR * scale, pBot.y);
        ctx.lineTo(pBot.x - drawR * scale, pBot.y);
        ctx.closePath();
      } else {
        ctx.arc(cx, cy, drawR * scale, Math.PI, 0, false);
        const bR = toPx(118, 0);
        const bTR = toPx(118, 158);
        const bTL = toPx(-118, 158);
        const bL = toPx(-118, 0);
        ctx.lineTo(bR.x, bR.y);
        ctx.lineTo(bTR.x, bTR.y);
        ctx.lineTo(bTL.x, bTL.y);
        ctx.lineTo(bL.x, bL.y);
        ctx.closePath();
      }
      ctx.fill();
      ctx.stroke();
      ctx.restore();

      // Label Full-Reach Drawable Span + Draw Artwork Origin Reticle (Alt-Click / Right-Click to place anywhere!)
      const totalDrawW = Math.round((drawR + extraX) * 2);
      const totalDrawD = Math.round(drawR + extraY);
      const topLblPt = toPx(0, drawR + extraY);
      ctx.fillStyle = '#fef08a';
      ctx.font = '700 10px system-ui, sans-serif';
      ctx.fillText(`FULL-REACH Z=0 DRAWABLE AREA (${totalDrawW} × ${totalDrawD} mm — Right-Click to move G-code Origin)`, Math.max(x0 + 12, topLblPt.x - 195), Math.max(y0 + 34, topLblPt.y - 6));

      const origPx = toPx(gcodeOrigin.x, gcodeOrigin.y);
      ctx.save();
      ctx.strokeStyle = '#facc15';
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(origPx.x, origPx.y, 6, 0, Math.PI * 2);
      ctx.moveTo(origPx.x - 10, origPx.y);
      ctx.lineTo(origPx.x + 10, origPx.y);
      ctx.moveTo(origPx.x, origPx.y - 10);
      ctx.lineTo(origPx.x, origPx.y + 10);
      ctx.stroke();
      ctx.restore();
    }

    // Dual-Board Base Enclosure Keep-Out Footprint (moves live along J7 Ender-3 Rail!)
    if (cfg.mode === 'articulated') {
      const baseHit = Boolean(collision && !collision.safe && collision.collidingLinks?.includes('base_static'));
      const bTopLeft = toPx(shiftX - 90, shiftY + 128);
      ctx.save();
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = baseHit ? '#ff4d4f' : 'rgba(226, 232, 240, 0.45)';
      ctx.lineWidth = baseHit ? 2.4 : 1.2;
      if (baseHit) {
        ctx.fillStyle = 'rgba(239, 68, 68, 0.22)';
        ctx.fillRect(bTopLeft.x, bTopLeft.y, 180 * scale, 184 * scale);
      }
      ctx.strokeRect(bTopLeft.x, bTopLeft.y, 180 * scale, 184 * scale);
      ctx.restore();
    }

    if (this.gcodePreview.length > 1) {
      ctx.lineWidth = 1.9;
      for (let i = 1; i < this.gcodePreview.length; i++) {
        if (!this.gcodePreview[i].penDown) continue;
        const isBad = Boolean(this.gcodePreview[i].collides || this.gcodePreview[i - 1].collides);
        ctx.strokeStyle = isBad ? '#ff4d4f' : '#ccf5ff';
        const p0 = toPx(this.gcodePreview[i - 1].x, this.gcodePreview[i - 1].y);
        const p1 = toPx(this.gcodePreview[i].x, this.gcodePreview[i].y);
        ctx.beginPath();
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
        ctx.stroke();
      }
    }

    if (this.inkTrail.length > 1) {
      ctx.strokeStyle = '#0ea5e9';
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      for (let i = 1; i < this.inkTrail.length; i++) {
        if (!this.inkTrail[i].penDown) continue;
        const p0 = toPx(this.inkTrail[i - 1].x, this.inkTrail[i - 1].y);
        const p1 = toPx(this.inkTrail[i].x, this.inkTrail[i].y);
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
      }
      ctx.stroke();
    }

    ctx.restore();
    return { cx, cy, scale };
  }

  drawTopDownHud(ctx, x0, y0, w, h, topLayout, cfg, target, ik, gcodeOrigin, drawSurface, useWebGL3D, collision = null, collisionGuardEnabled = true) {
    const isWall = drawSurface === 'wall';
    const { cx, cy, scale } = topLayout;
    const toPx = (mx, my) => ({ x: cx + mx * scale, y: cy - my * scale });

    ctx.save();
    ctx.beginPath();
    ctx.rect(x0, y0, w, h);
    ctx.clip();

    this.teachWaypoints.forEach((wp, idx) => {
      const p = toPx(wp.x, wp.y);
      ctx.fillStyle = '#a855f7';
      ctx.beginPath();
      ctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#ffffff';
      ctx.font = '600 10px system-ui, sans-serif';
      ctx.fillText(`#${idx + 1}`, p.x + 6, p.y - 4);
    });

    if (ik && ik.valid && ik.pose) {
      if (!useWebGL3D || this.renderStyle === 'hybrid') {
        const b = ik.pose.base ? toPx(ik.pose.base.x, ik.pose.base.y) : toPx(0, 0);
        const shHub = ik.pose.shoulderHub ? toPx(ik.pose.shoulderHub.x, ik.pose.shoulderHub.y) : b;
        const eUp = ik.pose.elbowUpper ? toPx(ik.pose.elbowUpper.x, ik.pose.elbowUpper.y) : toPx(ik.pose.elbow.x, ik.pose.elbow.y);
        const e = toPx(ik.pose.elbow.x, ik.pose.elbow.y);
        const wPt = toPx(ik.pose.wrist.x, ik.pose.wrist.y);
        const hc = ik.pose.headCorner ? toPx(ik.pose.headCorner.x, ik.pose.headCorner.y) : wPt;
        const t = toPx(ik.pose.tip.x, ik.pose.tip.y);

        if (!useWebGL3D) {
          const bx = ik.pose.base?.x || 0;
          const by = ik.pose.base?.y || 0;
          const btl = toPx(bx - 90, by + 128);
          ctx.fillStyle = 'rgba(30, 41, 59, 0.85)';
          ctx.strokeStyle = '#475569';
          ctx.lineWidth = 1.5;
          ctx.fillRect(btl.x, btl.y, 180 * scale, 184 * scale);
          ctx.strokeRect(btl.x, btl.y, 180 * scale, 184 * scale);
        }

        const lw = useWebGL3D ? 2.2 : 6.5;
        ctx.lineCap = 'round';
        ctx.strokeStyle = '#38bdf8';
        ctx.lineWidth = lw;
        ctx.beginPath();
        ctx.moveTo(b.x, b.y);
        ctx.lineTo(shHub.x, shHub.y);
        ctx.lineTo(eUp.x, eUp.y);
        ctx.lineTo(e.x, e.y);
        ctx.stroke();

        ctx.strokeStyle = '#22c55e';
        ctx.beginPath();
        ctx.moveTo(e.x, e.y);
        ctx.lineTo(wPt.x, wPt.y);
        ctx.lineTo(hc.x, hc.y);
        ctx.lineTo(t.x, t.y);
        ctx.stroke();
      }

      const t = toPx(ik.pose.tip.x, ik.pose.tip.y);
      ctx.strokeStyle = 'rgba(251, 146, 60, 0.92)';
      ctx.lineWidth = 2.0;
      ctx.beginPath();
      ctx.arc(t.x, t.y, 5.5, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Interactive Front-of-Wall Easel Monitor (X vs Z Lane!) when Wall Mode is active
    if (isWall) {
      const railXActive = Boolean(cfg?.rail7?.enabled && cfg?.rail7?.axis === 'x');
      const ew = railXActive ? 186 : 138;
      const eh = 138;
      const ex = x0 + w - ew - 10;
      const ey = y0 + 28;
      const eSpanMm = railXActive ? Math.max(380, (cfg.rail7.travelMm || 235) + 190) : 128;
      const eScale = Math.min((ew - 14) / eSpanMm, 1.08);
      this.wallEaselRect = { x: ex, y: ey, w: ew, h: eh, scale: eScale };

      ctx.fillStyle = 'rgba(15, 23, 42, 0.86)';
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.65)';
      ctx.lineWidth = 1.5;
      ctx.fillRect(ex, ey, ew, eh);
      ctx.strokeRect(ex, ey, ew, eh);

      const ecx = ex + ew * 0.5;
      const ecy = ey + eh * 0.54;
      const toWallPx = (wx, wz) => ({
        x: ecx + (wx - gcodeOrigin.x) * eScale,
        y: ecy - (wz - (gcodeOrigin.z || 355)) * eScale,
      });

      // Full-Reach Wall Drawable Zone inside Easel (X width x Z height!)
      const wallBoardW = railXActive ? Math.max(540, (cfg.rail7.travelMm || 235) + 520) : 520;
      const wallBoardH = 340;
      const fullSpanX = wallBoardW + 40;
      const fullSpanZ = wallBoardH + 40;
      const fitScale = Math.min((ew - 14) / fullSpanX, (eh - 22) / fullSpanZ);
      this.wallEaselRect = { x: ex, y: ey, w: ew, h: eh, scale: fitScale };
      const toWallPxFit = (wx, wz) => ({
        x: ecx + wx * fitScale,
        y: ecy - (wz - (gcodeOrigin.z || 355)) * fitScale,
      });

      ctx.fillStyle = 'rgba(232, 220, 156, 0.22)';
      ctx.strokeStyle = 'rgba(250, 204, 21, 0.75)';
      ctx.lineWidth = 1.2;
      ctx.fillRect(ecx - (wallBoardW * 0.5) * fitScale, ecy - (wallBoardH * 0.5) * fitScale, wallBoardW * fitScale, wallBoardH * fitScale);
      ctx.strokeRect(ecx - (wallBoardW * 0.5) * fitScale, ecy - (wallBoardH * 0.5) * fitScale, wallBoardW * fitScale, wallBoardH * fitScale);

      // G-code preview on Wall X/Z
      if (this.gcodePreview.length > 1) {
        ctx.lineWidth = 1.5;
        for (let i = 1; i < this.gcodePreview.length; i++) {
          if (!this.gcodePreview[i].penDown) continue;
          const isBad = Boolean(this.gcodePreview[i].collides || this.gcodePreview[i - 1].collides);
          ctx.strokeStyle = isBad ? '#ff4d4f' : '#7dd3fc';
          const p0 = toWallPxFit(this.gcodePreview[i - 1].x, this.gcodePreview[i - 1].z);
          const p1 = toWallPxFit(this.gcodePreview[i].x, this.gcodePreview[i].z);
          ctx.beginPath();
          ctx.moveTo(p0.x, p0.y);
          ctx.lineTo(p1.x, p1.y);
          ctx.stroke();
        }
      }

      // Live Wall Ink on X/Z
      if (this.inkTrail.length > 1) {
        ctx.strokeStyle = '#38bdf8';
        ctx.lineWidth = 2.0;
        ctx.beginPath();
        for (let i = 1; i < this.inkTrail.length; i++) {
          if (!this.inkTrail[i].penDown) continue;
          const p0 = toWallPxFit(this.inkTrail[i - 1].x, this.inkTrail[i - 1].z);
          const p1 = toWallPxFit(this.inkTrail[i].x, this.inkTrail[i].z);
          ctx.moveTo(p0.x, p0.y);
          ctx.lineTo(p1.x, p1.y);
        }
        ctx.stroke();
      }

      // Live Pen Cursor on Wall X/Z
      if (ik && ik.valid && ik.pose) {
        const tp = toWallPxFit(ik.pose.tip.x, ik.pose.tip.z);
        const touching = target.y >= gcodeOrigin.y - 1.2;
        ctx.fillStyle = touching ? '#22c55e' : '#f97316';
        ctx.beginPath();
        ctx.arc(tp.x, tp.y, 3.8, 0, Math.PI * 2);
        ctx.fill();
      }

      ctx.fillStyle = '#bae6fd';
      ctx.font = '700 9.5px system-ui, sans-serif';
      ctx.fillText('WALL FRONT (X / Z LANE)', ex + 6, ey + 12);
    } else {
      this.wallEaselRect = null;
    }

    // Exploded View Glowing Dashed Assembly Centerlines & Subassembly Callouts (Side Profile)
    if (useWebGL3D && this.explodeFactor > 0.01 && ik && ik.valid) {
      const rawJ = ik.rawJoints || ik.joints;
      const anchors = this.getExplodedJointAnchors(cfg, rawJ, false);
      ctx.save();
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.95)';
      ctx.lineWidth = 1.9;
      ctx.beginPath();
      anchors.forEach((a, idx) => {
        const px = toSidePx(a.p.y, a.p.z);
        if (idx === 0) ctx.moveTo(px.x, px.y);
        else ctx.lineTo(px.x, px.y);
      });
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.font = '700 9.5px system-ui, sans-serif';
      anchors.forEach((a, idx) => {
        const px = toSidePx(a.p.y, a.p.z);
        ctx.fillStyle = '#38bdf8';
        ctx.beginPath();
        ctx.arc(px.x, px.y, 3.3, 0, Math.PI * 2);
        ctx.fill();

        const tagX = idx % 2 === 0 ? px.x + 9 : Math.max(x0 + 6, px.x - 106);
        const tagY = px.y - 7;
        const tw = ctx.measureText(a.label).width + 10;
        ctx.fillStyle = 'rgba(15, 23, 42, 0.86)';
        ctx.strokeStyle = 'rgba(56, 189, 248, 0.75)';
        ctx.lineWidth = 1;
        ctx.fillRect(tagX, tagY, tw, 15);
        ctx.strokeRect(tagX, tagY, tw, 15);
        ctx.fillStyle = '#e0f2fe';
        ctx.fillText(a.label, tagX + 5, tagY + 11);
      });
      ctx.restore();
    }

    ctx.fillStyle = 'rgba(241, 245, 249, 0.92)';
    ctx.font = '600 11px system-ui, sans-serif';
    ctx.fillText(
      isWall
        ? 'TOP-DOWN (X / Y-PLANE) — Drag Wall Box or Scroll Z-Lane'
        : 'TOP-DOWN WORKSPACE (X / Y mm) — Drag Arm, Scroll for Z',
      x0 + 12,
      y0 + 19
    );

    if (collision && !collision.safe) {
      const msg = `${collisionGuardEnabled ? 'COLLISION BLOCKED' : 'COLLISION WARNING'}: ${collision.reason}`;
      ctx.fillStyle = 'rgba(127, 29, 29, 0.92)';
      ctx.strokeStyle = '#f87171';
      ctx.lineWidth = 1.5;
      const boxW = Math.min(w - 20, Math.max(220, msg.length * 6.1 + 18));
      ctx.fillRect(x0 + 10, y0 + h - 32, boxW, 23);
      ctx.strokeRect(x0 + 10, y0 + h - 32, boxW, 23);
      ctx.fillStyle = '#fecaca';
      ctx.font = '700 10.5px system-ui, sans-serif';
      ctx.fillText(msg, x0 + 18, y0 + h - 17);
    } else if (this.statusNote) {
      ctx.fillStyle = '#fef08a';
      ctx.font = '600 10.5px system-ui, sans-serif';
      ctx.fillText(this.statusNote, x0 + 12, y0 + h - 10);
    }

    // Exploded View Glowing Dashed Assembly Centerlines & Part Callout Pills (Top-Down)
    if (useWebGL3D && this.explodeFactor > 0.01 && ik && ik.valid) {
      const rawJ = ik.rawJoints || ik.joints;
      const anchors = this.getExplodedJointAnchors(cfg, rawJ, true);
      const toTopPx = (mx, my) => ({ x: topLayout.cx + mx * topLayout.scale, y: topLayout.cy - my * topLayout.scale });
      ctx.save();
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.92)';
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      anchors.forEach((a, idx) => {
        const px = toTopPx(a.p.x, a.p.y);
        if (idx === 0) ctx.moveTo(px.x, px.y);
        else ctx.lineTo(px.x, px.y);
      });
      ctx.stroke();
      ctx.setLineDash([]);
      anchors.forEach((a) => {
        const px = toTopPx(a.p.x, a.p.y);
        ctx.fillStyle = '#f59e0b';
        ctx.beginPath();
        ctx.arc(px.x, px.y, 3.2, 0, Math.PI * 2);
        ctx.fill();
      });
      ctx.restore();
    }

    ctx.restore();
  }

  drawSideProfileUnderlay(ctx, x0, y0, w, h, cfg, gcodeOrigin = { x: 0, y: 248, z: 0 }, drawSurface = 'desk', collision = null) {
    const isWall = drawSurface === 'wall';
    const expPadSide = (this.explodeFactor || 0) * 215;
    const maxHoriz = cfg.L1 + cfg.L2 + (cfg.headNeck ?? 77.8) + 40 + expPadSide * 0.45;
    const maxVert = cfg.baseHeight + cfg.L1 + cfg.L2 + (cfg.headNeck ?? 77.8) + 45 + expPadSide;
    const scale = Math.min((w * 0.68) / (maxHoriz + 40), (h * 0.82) / Math.max(420, maxVert));
    const originX = x0 + w * 0.30;
    const deskY = y0 + h * 0.91;

    this.sideViewTransform = { originX, deskY, scale, x0, width: w };

    const toSidePx = (rMm, zMm) => ({
      x: originX + rMm * scale,
      y: deskY - zMm * scale,
    });

    ctx.save();
    ctx.beginPath();
    ctx.rect(x0, y0, w, h);
    ctx.clip();

    // Blender Deep Blueprint Slate (#394b60)
    ctx.fillStyle = '#394b60';
    ctx.fillRect(x0, y0, w, h);

    const gridL = toSidePx(-150, 0).x;
    const gridR = toSidePx(450, 0).x;
    const gridTop = toSidePx(0, 740).y;

    ctx.strokeStyle = 'rgba(168, 194, 220, 0.32)';
    ctx.lineWidth = 1;
    for (let gr = -150; gr <= 450; gr += 50) {
      const p = toSidePx(gr, 0);
      ctx.beginPath();
      ctx.moveTo(p.x, gridTop);
      ctx.lineTo(p.x, deskY);
      ctx.stroke();
    }
    for (let gz = 50; gz <= 700; gz += 50) {
      const p = toSidePx(0, gz);
      ctx.beginPath();
      ctx.moveTo(gridL, p.y);
      ctx.lineTo(gridR, p.y);
      ctx.stroke();
    }

    const r0Px = toSidePx(0, 0);
    ctx.strokeStyle = 'rgba(210, 234, 255, 0.72)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(r0Px.x, gridTop);
    ctx.lineTo(r0Px.x, deskY);
    ctx.stroke();

    if (cfg.mode === 'articulated') {
      const headNeck = cfg.headNeck ?? 77.8;
      const datums = [
        cfg.baseHeight,
        cfg.baseHeight + cfg.L1,
        cfg.baseHeight + cfg.L1 + cfg.L2,
        cfg.baseHeight + cfg.L1 + cfg.L2 + headNeck,
      ];
      ctx.strokeStyle = 'rgba(196, 236, 255, 0.85)';
      ctx.lineWidth = 1.6;
      for (const dz of datums) {
        const py = toSidePx(0, dz).y;
        ctx.beginPath();
        ctx.moveTo(gridL - 6, py);
        ctx.lineTo(gridR + 6, py);
        ctx.stroke();
      }
    }

    // Warm Peach-Tan Desk Z = 0 Bar (flashes crimson if Desk Floor collision triggers!)
    const deskHit = Boolean(collision && !collision.safe && String(collision.code || '').startsWith('desk_'));
    ctx.strokeStyle = deskHit ? '#ff4d4f' : '#dfb895';
    ctx.lineWidth = deskHit ? 4.0 : 2.8;
    ctx.beginPath();
    ctx.moveTo(gridL - 14, deskY);
    ctx.lineTo(gridR + 14, deskY);
    ctx.stroke();

    // Base Enclosure Keep-Out Elevation Box + Ender-3 V-Slot Linear Rail Underlay!
    if (cfg.mode === 'articulated') {
      const r7 = cfg.rail7;
      const railOn = Boolean(r7 && r7.enabled);
      const shiftY = (railOn && r7.axis === 'y') ? (r7.offsetMm || 0) : 0;

      if (railOn) {
        if (r7.axis === 'y') {
          const halfT = (r7.travelMm || 235) * 0.5 + 95;
          const rL = toSidePx(-halfT, 0);
          ctx.fillStyle = '#1e293b';
          ctx.strokeStyle = '#94a3b8';
          ctx.lineWidth = 1.2;
          ctx.fillRect(rL.x, deskY + 2, (halfT * 2) * scale, Math.max(7, 18 * scale));
          ctx.strokeRect(rL.x, deskY + 2, (halfT * 2) * scale, Math.max(7, 18 * scale));
        } else {
          const rCross = toSidePx(16, 0);
          const s40 = Math.max(8, 22 * scale);
          ctx.fillStyle = '#1e293b';
          ctx.strokeStyle = '#f97316';
          ctx.lineWidth = 1.3;
          ctx.fillRect(rCross.x - s40 * 0.5, deskY + 2, s40, s40 * 0.65);
          ctx.strokeRect(rCross.x - s40 * 0.5, deskY + 2, s40, s40 * 0.65);
        }
      }

      const baseHit = Boolean(collision && !collision.safe && collision.collidingLinks?.includes('base_static'));
      const bTopLeft = toSidePx(shiftY - 56, 133);
      ctx.save();
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = baseHit ? '#ff4d4f' : 'rgba(226, 232, 240, 0.42)';
      ctx.lineWidth = baseHit ? 2.3 : 1.2;
      if (baseHit) {
        ctx.fillStyle = 'rgba(239, 68, 68, 0.22)';
        ctx.fillRect(bTopLeft.x, bTopLeft.y, 184 * scale, 133 * scale);
      }
      ctx.strokeRect(bTopLeft.x, bTopLeft.y, 184 * scale, 133 * scale);
      ctx.restore();
    }

    // Vertical Wall Plane & 100mm Z-Lane Board standing upright in Side Profile when Wall Mode is active!
    if (isWall) {
      const wallY = gcodeOrigin.y || 260;
      const wallCenterZ = gcodeOrigin.z || 340;
      const wBot = toSidePx(wallY, 0);
      const wTop = toSidePx(wallY, 520);
      const bBot = toSidePx(wallY, wallCenterZ - 50);
      const bTop = toSidePx(wallY, wallCenterZ + 50);

      // Structural Wall Line + Rear Hatching
      ctx.strokeStyle = 'rgba(226, 232, 240, 0.75)';
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(wBot.x, wBot.y);
      ctx.lineTo(wTop.x, wTop.y);
      ctx.stroke();

      ctx.strokeStyle = 'rgba(226, 232, 240, 0.25)';
      ctx.lineWidth = 1;
      for (let hy = wTop.y + 8; hy < wBot.y; hy += 11) {
        ctx.beginPath();
        ctx.moveTo(wBot.x, hy);
        ctx.lineTo(wBot.x + 8, hy - 6);
        ctx.stroke();
      }

      // Active 100mm Vertical Z-Lane Drawing Board on the Wall
      ctx.strokeStyle = '#fde047';
      ctx.lineWidth = 4.5;
      ctx.beginPath();
      ctx.moveTo(bBot.x, bBot.y);
      ctx.lineTo(bTop.x, bTop.y);
      ctx.stroke();

      ctx.fillStyle = '#fef08a';
      ctx.font = '600 9.5px system-ui, sans-serif';
      ctx.fillText(`WALL Y=${Math.round(wallY)}`, wTop.x - 24, wTop.y - 6);
    }

    ctx.restore();
    return { originX, deskY, scale };
  }

  drawSideProfileHud(ctx, x0, y0, w, h, sideLayout, cfg, target, ik, gripperAngle, gcodeOrigin, drawSurface, useWebGL3D, collision = null) {
    const isWall = drawSurface === 'wall';
    const { originX, deskY, scale } = sideLayout;
    const toSidePx = (rMm, zMm) => ({
      x: originX + rMm * scale,
      y: deskY - zMm * scale,
    });

    ctx.save();
    ctx.beginPath();
    ctx.rect(x0, y0, w, h);
    ctx.clip();

    if (ik && ik.valid && ik.pose) {
      if (cfg.mode === 'scara') {
        const towerTop = toSidePx(0, cfg.zMax + cfg.toolOffsetZ + 20);
        const towerBot = toSidePx(0, 0);
        ctx.strokeStyle = '#475569';
        ctx.lineWidth = 10;
        ctx.beginPath();
        ctx.moveTo(towerBot.x, towerBot.y);
        ctx.lineTo(towerTop.x, towerTop.y);
        ctx.stroke();

        const armZ = target.z + cfg.toolOffsetZ;
        const s = toSidePx(0, armZ);
        const e = toSidePx(Math.hypot(ik.pose.elbow.x, ik.pose.elbow.y), armZ);
        const wr = toSidePx(ik.pose.planarR, armZ);
        const tip = toSidePx(ik.pose.planarR, target.z);

        ctx.strokeStyle = '#3b82f6';
        ctx.lineWidth = 7;
        ctx.lineCap = 'round';
        ctx.beginPath();
        ctx.moveTo(s.x, s.y);
        ctx.lineTo(e.x, e.y);
        ctx.stroke();

        ctx.strokeStyle = '#22c55e';
        ctx.lineWidth = 6;
        ctx.beginPath();
        ctx.moveTo(e.x, e.y);
        ctx.lineTo(wr.x, wr.y);
        ctx.stroke();
      } else if (!useWebGL3D || this.renderStyle === 'hybrid') {
        const shoulder = toSidePx(0, cfg.baseHeight);
        const elbow = toSidePx(ik.pose.elbow.r, ik.pose.elbow.z);
        const wrist = toSidePx(ik.pose.wrist.r, ik.pose.wrist.z);
        const headCorner = ik.pose.headCorner ? toSidePx(ik.pose.headCorner.r, ik.pose.headCorner.z) : wrist;
        const tip = toSidePx(ik.pose.tip.r, ik.pose.tip.z);
        const lw = useWebGL3D ? 2.2 : 6.5;

        if (!useWebGL3D) {
          const baseBot = toSidePx(0, 0);
          const boxH = 133 * scale;
          ctx.fillStyle = '#475569';
          ctx.fillRect(originX - 56 * scale, baseBot.y - boxH, 184 * scale, boxH);
        }

        ctx.lineCap = 'round';
        ctx.strokeStyle = '#38bdf8';
        ctx.lineWidth = lw;
        ctx.beginPath();
        ctx.moveTo(shoulder.x, shoulder.y);
        ctx.lineTo(elbow.x, elbow.y);
        ctx.stroke();

        ctx.strokeStyle = '#22c55e';
        ctx.beginPath();
        ctx.moveTo(elbow.x, elbow.y);
        ctx.lineTo(wrist.x, wrist.y);
        ctx.lineTo(headCorner.x, headCorner.y);
        ctx.lineTo(tip.x, tip.y);
        ctx.stroke();
      }
    }

    // Exploded View Glowing Dashed Assembly Centerlines & Subassembly Callouts (Side Profile)
    if (useWebGL3D && this.explodeFactor > 0.01 && ik && ik.valid) {
      const rawJ = ik.rawJoints || ik.joints;
      const anchors = this.getExplodedJointAnchors(cfg, rawJ, false);
      ctx.save();
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.95)';
      ctx.lineWidth = 1.9;
      ctx.beginPath();
      anchors.forEach((a, idx) => {
        const px = toSidePx(a.p.y, a.p.z);
        if (idx === 0) ctx.moveTo(px.x, px.y);
        else ctx.lineTo(px.x, px.y);
      });
      ctx.stroke();
      ctx.setLineDash([]);

      ctx.font = '700 9.5px system-ui, sans-serif';
      anchors.forEach((a, idx) => {
        const px = toSidePx(a.p.y, a.p.z);
        ctx.fillStyle = '#38bdf8';
        ctx.beginPath();
        ctx.arc(px.x, px.y, 3.3, 0, Math.PI * 2);
        ctx.fill();

        const tagX = idx % 2 === 0 ? px.x + 9 : Math.max(x0 + 6, px.x - 106);
        const tagY = px.y - 7;
        const tw = ctx.measureText(a.label).width + 10;
        ctx.fillStyle = 'rgba(15, 23, 42, 0.86)';
        ctx.strokeStyle = 'rgba(56, 189, 248, 0.75)';
        ctx.lineWidth = 1;
        ctx.fillRect(tagX, tagY, tw, 15);
        ctx.strokeRect(tagX, tagY, tw, 15);
        ctx.fillStyle = '#e0f2fe';
        ctx.fillText(a.label, tagX + 5, tagY + 11);
      });
      ctx.restore();
    }

    ctx.fillStyle = 'rgba(241, 245, 249, 0.92)';
    ctx.font = '600 11px system-ui, sans-serif';
    ctx.fillText(
      isWall
        ? 'SIDE PROFILE (Y-WALL PLANE vs Z-LANE) — Drag Y/Z'
        : 'SIDE PROFILE (3D REACH vs Z HEIGHT) — Drag Y/Z',
      x0 + 12,
      y0 + 19
    );
    ctx.restore();
  }
}
