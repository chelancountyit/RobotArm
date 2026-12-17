/**
 * stlViewer.js
 * Lightweight zero-dependency Binary STL 3D CAD viewer for inspecting printable robot arm parts
 * directly inside the 4-Axis Robot Arm Studio web tool.
 */

export const PRINTABLE_BASE_SHOULDER_PARTS = [
  // --- STAGE 1: DUAL-CREALITY BASE, WAIST (2x 32907 + MGL17-G10 + WINSINN 20T) & SHOULDER (2x 32906X + MGL17-G20 + WINSINN 20T) ---
  {
    file: '01_base_enclosure_dual_creality427.stl',
    title: '01 — 100% Zero-Support Hybrid Base Case (Creality 4.2.7 + SKR Mini E3 V3 Fitment + Gothic Ports & Fan)',
    color: '#334155',
    material: 'Charcoal PLA+ / PETG (5 walls, 35% gyroid infill, 100% ZERO SUPPORTS ANYWHERE!)',
    notes: '104.8mm universal Ender-3 PCB cradle fits EITHER Creality V4.2.7 (100.25mm) OR BTT SKR Mini E3 V3.0 (103.75mm) on Tier 1! Clean open rear-left floor (J1 motor mounts under Part 02 Cover), Gothic ports, and Ø35.6mm 4010 teardrop fan bore print with 0 supports!',
  },
  {
    file: '02_base_top_cover_dual_32907.stl',
    title: '02 — Solid 8mm Monolithic Top Cover (Dual uxcell 32907 Seats + Under-Cover J1 Motor Tensioning Slots)',
    color: '#475569',
    material: 'Charcoal PLA+ / PETG (5 walls, 35% gyroid infill, 100% flat bottom, no supports)',
    notes: 'Solid unbroken 8mm structural lid with 7x flush M4 bolts, back-to-back O-preload seats for Bearings #1 & #2 (uxcell 32907), and 4x flush-counterbored M3 belt-tensioning slots (+/-2.4mm X-slide) suspending the J1 motor + WINSINN 20T pulley right next to Part 05 (60T gear)!',
  },
  {
    file: '03_fan_4010_finger_grille.stl',
    title: '03 — 4010 Cooling Fan Exterior Louver Grille',
    color: '#1e293b',
    material: 'Charcoal PLA+ (print flat, 3-min print, no supports)',
    notes: 'Finger-safe intake guard for the left-wall 24V 4010 dual-tier cooling fan (4x M3 screws, 32x32mm spacing).',
  },
  {
    file: '04_joint1_waist_32907_hollow_spindle.stl',
    title: '04 — Joint 1 Waist Hollow 32907 Turntable Spindle (Enlarged Ø25.0mm Multi-Harness Bore + Ø44mm Pilot)',
    color: '#f97316',
    material: 'Orange PETG / PLA+ (5 walls, 40% infill, print upright or upside-down)',
    notes: 'Enlarged Ø25.0mm (491 mm²) hollow wire tunnel easily swallows 5x stepper harnesses + molded USB-A camera plug + servo + mic + speaker + LED/light cables!',
  },
  {
    file: '05_joint1_waist_60T_32907_preload_gear.stl',
    title: '05 — Joint 1 Waist Support-Free Dual-Flanged 60T GT2 Gear & 32907 Preload Nut (30:1 w/ WINSINN 20T)',
    color: '#ea580c',
    material: 'Orange PETG / PLA+ (4 walls, 45% infill, pre-oriented flat on Z=0, 100% ZERO supports!)',
    notes: '100% support-free dual Ø40.6mm belt-guide flanges (42.8° self-supporting upper ramp + 45° conical-roof M3 counterbores) keep the 6mm 200-2GT-6 belt locked on its 6.5mm track while preloading Bearings #1 & #2!',
  },
  {
    file: '06_joint1_mgl17_g10_top_bracket.stl',
    title: '06 — Joint 1 Under-Cover Hanging Motor Cradle for 42-40 + MGL17-G10 (Ø25.4mm Pilot + "+" Cross Ø35mm BCD)',
    color: '#f97316',
    material: 'Orange PETG / PLA+ (4 walls, 45% infill, print flat on Z=0, 100% ZERO supports!)',
    notes: 'Bolts onto MGL17-G10 in open air (4x M4x10mm "+" cross + Ø25.36mm pilot) so you can tighten the WINSINN 20T pulley grub screws with 360° open access, then bolts to the UNDERSIDE of Part 02 Top Cover (4x M3x16mm + captive M3 nuts) to slip & tension the 200-2GT-6 belt upside-down on your bench!',
  },
  {
    file: '07_tier2_creality427_mezzanine_tray.stl',
    title: '07 — Tier-2 BTT SKR Mini E3 V3.0 / Creality V4.2.7 Universal Mezzanine Tray (73×105mm, Z=58mm)',
    color: '#f97316',
    material: 'Orange / Charcoal PETG (print flat, 100% ZERO supports!)',
    notes: 'Expanded 73x105mm universal Ender-3 5-standoff tray carries Board #2 BTT SKR Mini E3 V3.0 (70.25x103.75mm, 4x TMC2209 Sensorless J3–J6 + Servo Claw) OR Creality V4.2.7 with open rear 24V ferrule and front Micro-USB clearance.',
  },
  {
    file: '08_joint2_shoulder_pod_32906X_mgl20.stl',
    title: '08 — Joint 2 Shoulder Pod (2.5x Enlarged 30x16.8mm Closed Rear Cable Trunk + 26x14.5mm Stepper Plug Notch)',
    color: '#e2e8f0',
    material: 'Matte White PLA+ / PETG (4 walls, 35% gyroid; print upright on flat Ø72mm base w/ tree support or flat on X=+96mm right face)',
    notes: 'Enlarged 30.2x16.2mm (410 mm²) vertical riser & 17x41mm (697 mm²) rear spine carry 4x upper-arm steppers + molded USB-A camera plug + servo + mic + speaker + lights inside a 100% closed outer shell!',
  },
  {
    file: '09_joint2_shoulder_belt_cover_cap.stl',
    title: '09 — Joint 2 Shoulder Belt Cover Cap + External M3 Belt-Tensioner Slot (Drop-In on Existing Part 08!)',
    color: '#f1f5f9',
    material: 'Matte White PLA+ / PETG (print flat on exterior face, 12-min print, 100% ZERO supports!)',
    notes: 'Drop-in upgrade for ALREADY-PRINTED Part 08! Includes a lower C-register anti-twist rim + horizontal external M3 slot (9mm travel) & interior anti-rotation track for Part 09B so you can tension the 200-2GT-6 shoulder belt from OUTSIDE the arm!',
  },
  {
    file: '09b_joint2_shoulder_belt_tensioner_shoe.stl',
    title: '09B — Joint 2 Smooth M3 Belt-Pinch Tensioner Shoe (Takes Up 7.2mm Slack + 200° Pulley Wrap!)',
    color: '#f97316',
    material: 'Orange PETG / PLA+ (print upright on flat end, 4-min print, 100% ZERO supports!)',
    notes: 'Press 1x M3 hex nut into the side slot and run 1x M3x16mm screw + washer from outside Part 09! Smooth R=5.8mm curved barrel pushes the flat rubber back of the 200-2GT-6 belt inward to eliminate belt & 60T tooth skipping instantly!',
  },
  {
    file: '10_joint2_shoulder_60T_32906X_preload_gear.stl',
    title: '10 — Joint 2 Deep-Lock 2GT 60T Shoulder Gear (0.93mm Deep Teeth + 0.56mm Flat Crests + 3.2mm Dogs!)',
    color: '#fb923c',
    material: 'Orange PETG / PLA+ (4 walls, 55% infill, 0.16mm layer height, pre-oriented flat on Z=0, 100% ZERO supports!)',
    notes: 'Upgraded 16-sample FDM-compensated Gates 2GT deep-bite tooth profile (+0.17mm radial nozzle compensation, 0.56mm nozzle-printable flat crests, 0.925mm deep pockets, 3.2mm deep drive dogs & Ø20.4mm USB-A bore) — stops 60T belt skating cold!',
  },
  {
    file: '11_joint2_upper_arm_32906X_hollow_hub.stl',
    title: '11 — Joint 2 Full-360° Shoulder Hub + Upward 2" Schedule 40 PVC Slip-Socket (Ø60.80 × 20mm + 4× M3 Locks)',
    color: '#f8fafc',
    material: 'Matte White PLA+ / PETG (5 walls, 40% gyroid; print upright on flat left drum face!)',
    notes: 'Upward Ø60.80mm × 20.0mm female socket accepts standard US 2" Schedule 40 PVC pipe (OD 2.375" = 60.33mm, ID 52.50mm) inside a heavy 5.4mm socket wall + 4x radial M3x10mm lock-screw holes & Ø20.6mm hollow 32906X spindle!',
  },

  // --- STAGE 2: MODULAR 2" SCHEDULE 40 PVC BICEP & FOREARM + 32907 ELBOW (42-40) & 42-34 WRIST/HEAD (4x 8mm STEEL FLANGES) ---
  {
    file: '12_upper_arm_link_j3_32907_housing.stl',
    title: '12 — Stage 2: Redone J3 Elbow Pod (Slide-In 42-40 Motor Bay + 100% Straight-On 4× M3 Screw Access & 2" PVC Socket)',
    color: '#f8fafc',
    material: 'Matte White PLA+ / PETG (4 walls, 35% gyroid, print upright at 146.0mm tall, 0 socket supports!)',
    notes: 'Slide the 42-40 stepper motor (with 20T pulley & JST cable pre-attached!) straight in horizontally from the wide-open right (+X) bay, then tighten ALL 4 M3×10mm screws + washers straight-on through the enlarged 43×47mm open left chamber! Includes Ø22.5mm vertical pilot track (+/-2mm tensioning), 45° bottom ramp clearing the left PVC screw, and ±155° J3 sensorless arc!',
  },
  {
    file: '13_upper_arm_j3_belt_flush_cap.stl',
    title: '13 — Stage 2: Upper-Arm J3 Belt & 4-Screw Chamber Flush Cover Cap (4× M3)',
    color: '#f1f5f9',
    material: 'Matte White PLA+ (print flat, no supports)',
    notes: 'Flush left cover closing the enlarged J3 200-2GT-6 belt & 4-screw motor chamber (4x M3×10mm screws; 11.7mm internal clearance above all 4 motor screw heads).',
  },
  {
    file: '14_joint3_elbow_60T_32907_preload_gear.stl',
    title: '14 — Stage 2: Joint 3 Elbow Support-Free 60T 32907 Preload Gear (Enlarged Ø24.2mm Multi-Harness Bore)',
    color: '#f97316',
    material: 'Orange PETG / PLA+ (4 walls, 50% infill, pre-oriented flat on Z=0, 100% ZERO supports!)',
    notes: 'Captive dual Ø40.6mm belt guides (42.6° support-free upper ramp) + enlarged Ø24.2mm (+26% area) hollow center cable tunnel!',
  },
  {
    file: '15_forearm_elbow_32907_hub_j4_4234.stl',
    title: '15 — Stage 2: Offset Elbow 32907 Hub + J3 (±155°) & J4 (±165°) TMC2209 Sensorless Stop Dogs',
    color: '#f8fafc',
    material: 'Matte White PLA+ / PETG (4 walls, 35% gyroid)',
    notes: 'Includes solid left-cheek J3 sensorless stop dog (mates into Part 12) + +45° diagonal J4 sensorless & wire-wrap stop dog (mates into Part 16, 15.4mm clear of all 4 USB-A/JST wire ducts) + 0° witness marks!',
  },
  {
    file: '16a_forearm_j4_pvc2in_base_coupler.stl',
    title: '16A — Stage 2: J4 Roll 8mm Flange #1 + ±165° Sensorless Groove -> Upward 2" Schedule 40 PVC Base Coupler (36mm)',
    color: '#f8fafc',
    material: 'Matte White PLA+ / PETG (4 walls, 40% gyroid, fast 45-min upright print)',
    notes: 'Drop 8mm Steel Flange Coupling #1 straight down through the wide-open Ø60.80 × 20mm top 2" PVC socket! 2x North/South J4 cable windows exit 100% inside the Ø52.5mm hollow 2" PVC pipe bore + internal 346° (±165°) J4 sensorless groove!',
  },
  {
    file: '16b_forearm_j5_pvc2in_wrist_pod.stl',
    title: '16B — Stage 2: Downward 2" Schedule 40 PVC Socket -> J5 42-34 Wrist Motor Pod + ±157° Sensorless Stop Dog',
    color: '#f8fafc',
    material: 'Matte White PLA+ / PETG (4 walls, 35% gyroid, print upright at 131.0mm tall, 0 socket supports!)',
    notes: 'Downward Ø60.80 × 20.0mm 2" Schedule 40 PVC socket w/ exact 45° self-supporting conical PVC stop (Cut Forearm 2" PVC = L2 - 150mm = 60.0mm for L2=210mm!) + 3x wide J5 wire ducts & left-cheek ±157° J5 sensorless stop dog!',
  },
  {
    file: '17_forearm_j5_wrist_belt_flush_cap.stl',
    title: '17 — Stage 2: Forearm J5 Wrist Belt Flush Cover',
    color: '#f1f5f9',
    material: 'Matte White PLA+ (print flat, no supports)',
    notes: 'Flush right-side belt cover closing the J5 Wrist Pitch GT2 belt chamber (3x M3 screws).',
  },
  {
    file: '18_joint5_wrist_60T_driven_gear.stl',
    title: '18 — Stage 2: Joint 5 Wrist Support-Free 60T Gear (Enlarged Ø18.7mm USB-A Plug-Ready Bore)',
    color: '#fb923c',
    material: 'Orange PETG / PLA+ (4 walls, 50% infill, pre-oriented flat on Z=0, 100% ZERO supports!)',
    notes: 'Captive dual Ø40.5mm belt guides (43.1° support-free ramp) + enlarged Ø18.7mm (+69% area) center cable pass-through for USB Camera, Servo & Audio/LEDs!',
  },
  {
    file: '19_cobot_head_pod_4234_j6_8x8_led.stl',
    title: '19 — Stage 2: Smart Head Pod + J5 (±157° Groove) & J6 (±166° Dog) Sensorless Stoppers',
    color: '#f8fafc',
    material: 'Matte White PLA+ / PETG (4 walls, 35% infill)',
    notes: 'Enclosed right-cheek 330° J5 sensorless homing groove (±157°) + front-rim +Z J6 sensorless stop dog (±166° into Part 21) + Ø18.8mm wrist tunnel, mic/speaker grilles, 8x8 LED bay & under-chin camera/servo port!',
  },
  {
    file: '20_joint6_internal_60T_flange8_gear.stl',
    title: '20 — Stage 2: Joint 6 Support-Free Dual-Flanged 60T Gear (Bolts to 8mm Steel Flange Coupling #3)',
    color: '#f97316',
    material: 'Orange PETG / PLA+ (4 walls, 50% infill, pre-oriented flat on Z=0, 100% ZERO supports!)',
    notes: 'Captive dual Ø40.5mm belt guides (42.5° support-free upper ramp); driven 3:1 by 42-34 Stepper #6\'s 20T Alu Pulley and bolts to 8mm Steel Flange Coupling #3 (Ø24mm diagonal BCD).',
  },
  {
    file: '21_joint6_charcoal_tool_flange8_camera.stl',
    title: '21 — Stage 2: Charcoal J6 Tool Flange + Rear 348° (±166°) Sensorless & Camera-Wire Anti-Wrap Groove',
    color: '#334155',
    material: 'Charcoal PLA+ / PETG (5 walls, 45% infill, print flat, no supports)',
    notes: 'Rear concentric 348° arc stop groove (±166° sensorless hard-stop against Part 19 + protects AI USB Camera & Servo Claw umbilical from 360° wrap!) + 8mm Steel Flange #4 seat, 4x ISO M4 tool pattern & 1/4"-20 camera ear!',
  },
  {
    file: '22_ender3_j7_rail_base_adapter.stl',
    title: '22 — 7th-Axis Ender-3 V-Slot Linear Rail -> Part 01 Base Adapter Plate (0° X-Rail & 90° Y-Rail, Zero Supports!)',
    color: '#f97316',
    material: 'Orange / Charcoal PETG or PLA+ (210.1x210.1x8.0mm — fits 220x220mm beds, 5 walls, 40% gyroid, 100% ZERO supports!)',
    notes: 'Bolts Part 01 Base (4x M5 corners w/ 45° conical captive M5 nut pockets) onto your Ender-3 rail in EITHER 0° (Left/Right X-Rail) or 90° (Front/Back Y-Rail) orientation! Includes 3-in-1 flush-counterbored patterns: 170x170mm Ender-3 Y-bed M4 plate, direct 4040 4-wheel M5 pattern, and Ender-3 X-carriage / MGN12H / 40x40mm grid + drag-chain zip-tie slots!',
  },
];

export class StlCadViewer {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.triangles = [];
    this.partColor = '#38bdf8';
    this.bbox = { x: 0, y: 0, z: 0 };
    this.radius = 80;

    this.yaw = -0.65;
    this.pitch = 0.45;
    this.zoom = 1.0;
    this.dragging = false;
    this.lastX = 0;
    this.lastY = 0;

    this.bindEvents();
    window.addEventListener('resize', () => this.resize());
  }

  bindEvents() {
    this.canvas.addEventListener('pointerdown', (e) => {
      this.dragging = true;
      this.lastX = e.clientX;
      this.lastY = e.clientY;
      this.canvas.setPointerCapture(e.pointerId);
    });
    this.canvas.addEventListener('pointermove', (e) => {
      if (!this.dragging) return;
      this.yaw += (e.clientX - this.lastX) * 0.012;
      this.pitch = Math.max(-1.3, Math.min(1.3, this.pitch + (e.clientY - this.lastY) * 0.01));
      this.lastX = e.clientX;
      this.lastY = e.clientY;
      this.render();
    });
    this.canvas.addEventListener('pointerup', () => { this.dragging = false; });
    this.canvas.addEventListener('pointercancel', () => { this.dragging = false; });
    this.canvas.addEventListener('wheel', (e) => {
      e.preventDefault();
      this.zoom = Math.max(0.45, Math.min(2.6, this.zoom * (e.deltaY < 0 ? 1.1 : 0.9)));
      this.render();
    }, { passive: false });
  }

  resize() {
    if (!this.canvas.parentElement) return;
    const rect = this.canvas.parentElement.getBoundingClientRect();
    if (rect.width < 20) return;
    const dpr = window.devicePixelRatio || 1;
    const w = Math.floor(rect.width);
    const h = 210;
    this.canvas.width = Math.floor(w * dpr);
    this.canvas.height = Math.floor(h * dpr);
    this.canvas.style.width = `${w}px`;
    this.canvas.style.height = `${h}px`;
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.w = w;
    this.h = h;
    this.render();
  }

  async loadStl(url, color = '#38bdf8') {
    this.partColor = color;
    const res = await fetch(url);
    if (!res.ok) throw new Error(`Failed to load STL (${res.status})`);
    const buf = await res.arrayBuffer();
    this.parseBinaryStl(buf);
    this.resize();
    return { triCount: this.triangles.length, bbox: this.bbox };
  }

  parseBinaryStl(buffer) {
    const dv = new DataView(buffer);
    const count = dv.getUint32(80, true);
    let minX = Infinity, minY = Infinity, minZ = Infinity;
    let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;

    const rawTris = [];
    let offset = 84;
    for (let i = 0; i < count; i++) {
      const nx = dv.getFloat32(offset, true);
      const ny = dv.getFloat32(offset + 4, true);
      const nz = dv.getFloat32(offset + 8, true);
      const v0 = [dv.getFloat32(offset + 12, true), dv.getFloat32(offset + 16, true), dv.getFloat32(offset + 20, true)];
      const v1 = [dv.getFloat32(offset + 24, true), dv.getFloat32(offset + 28, true), dv.getFloat32(offset + 32, true)];
      const v2 = [dv.getFloat32(offset + 36, true), dv.getFloat32(offset + 40, true), dv.getFloat32(offset + 44, true)];
      offset += 50;

      for (const v of [v0, v1, v2]) {
        if (v[0] < minX) minX = v[0];
        if (v[0] > maxX) maxX = v[0];
        if (v[1] < minY) minY = v[1];
        if (v[1] > maxY) maxY = v[1];
        if (v[2] < minZ) minZ = v[2];
        if (v[2] > maxZ) maxZ = v[2];
      }
      rawTris.push({ n: [nx, ny, nz], v0, v1, v2 });
    }

    const cx = (minX + maxX) * 0.5;
    const cy = (minY + maxY) * 0.5;
    const cz = (minZ + maxZ) * 0.5;
    this.bbox = {
      x: +(maxX - minX).toFixed(1),
      y: +(maxY - minY).toFixed(1),
      z: +(maxZ - minZ).toFixed(1),
    };
    this.radius = Math.max(25, Math.hypot(this.bbox.x, this.bbox.y, this.bbox.z) * 0.5);

    this.triangles = rawTris.map((t) => ({
      n: t.n,
      v0: [t.v0[0] - cx, t.v0[1] - cy, t.v0[2] - cz],
      v1: [t.v1[0] - cx, t.v1[1] - cy, t.v1[2] - cz],
      v2: [t.v2[0] - cx, t.v2[1] - cy, t.v2[2] - cz],
    }));
  }

  hexToRgb(hex) {
    const clean = hex.replace('#', '');
    const num = parseInt(clean, 16);
    return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
  }

  render() {
    const ctx = this.ctx;
    const W = this.w || 360;
    const H = this.h || 210;
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = '#070b11';
    ctx.fillRect(0, 0, W, H);

    if (!this.triangles.length) return;

    const cy = Math.cos(this.yaw), sy = Math.sin(this.yaw);
    const cp = Math.cos(this.pitch), sp = Math.sin(this.pitch);
    const scaleBase = (Math.min(W, H) * 0.72 * this.zoom) / this.radius;

    const rot = (v) => {
      const x1 = v[0] * cy - v[1] * sy;
      const y1 = v[0] * sy + v[1] * cy;
      const z1 = v[2];
      return [
        x1,
        y1 * sp - z1 * cp,
        y1 * cp + z1 * sp,
      ];
    };

    const baseRgb = this.hexToRgb(this.partColor);
    const lightDir = [-0.48, -0.62, -0.62]; // Normalized studio key light

    const drawList = [];
    for (const tri of this.triangles) {
      const p0 = rot(tri.v0);
      const p1 = rot(tri.v1);
      const p2 = rot(tri.v2);

      // Backface culling in screen space
      const ax = p1[0] - p0[0], ay = p1[1] - p0[1];
      const bx = p2[0] - p0[0], by = p2[1] - p0[1];
      const crossZ = ax * by - ay * bx;
      if (crossZ >= 0) continue;

      const rn = rot(tri.n);
      const dot = Math.max(0, -(rn[0] * lightDir[0] + rn[1] * lightDir[1] + rn[2] * lightDir[2]));
      const shade = 0.28 + 0.72 * dot;

      drawList.push({
        z: (p0[2] + p1[2] + p2[2]) * 0.3333,
        p0,
        p1,
        p2,
        shade,
      });
    }

    drawList.sort((a, b) => b.z - a.z);

    const cxPx = W * 0.5;
    const cyPx = H * 0.52;

    for (const d of drawList) {
      const r = Math.min(255, Math.round(baseRgb[0] * d.shade));
      const g = Math.min(255, Math.round(baseRgb[1] * d.shade));
      const b = Math.min(255, Math.round(baseRgb[2] * d.shade));
      const col = `rgb(${r},${g},${b})`;

      ctx.fillStyle = col;
      ctx.strokeStyle = col;
      ctx.lineWidth = 0.45;
      ctx.beginPath();
      ctx.moveTo(cxPx + d.p0[0] * scaleBase, cyPx + d.p0[1] * scaleBase);
      ctx.lineTo(cxPx + d.p1[0] * scaleBase, cyPx + d.p1[1] * scaleBase);
      ctx.lineTo(cxPx + d.p2[0] * scaleBase, cyPx + d.p2[1] * scaleBase);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
  }
}
