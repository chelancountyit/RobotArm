/**
 * kinematics.js
 * Exact Hardware-Synced 6-Axis Offset Tubular Cobot Forward & Inverse Kinematics Engine
 * Matched 1:1 to generate_cobot_base_shoulder.py & generate_cobot_6axis_complete.py (Blender 5.3 CAD):
 *
 *   Physical CAD Coordinates (Desk plane Z = 0.0 mm):
 *     - J1 Waist Axis:          X = 0.0 mm (30:1 = MGL17-G10 10:1 x WINSINN 20T->60T 3:1 -> 266.667 steps/deg)
 *     - J2 Shoulder Axle (SH_Z): Z = 280.11 mm above desk (163.5mm turntable + 58.0mm neck/barrel + 58.61mm belt C)
 *                               (60:1 = MGL17-G20 20:1 x WINSINN 20T->60T 3:1 -> 533.333 steps/deg)
 *     - Upper Arm Link (L1):    200.0 mm (J2 -> J3 upgraded bicep, centered laterally at X = -73.5 mm)
 *     - J3 Elbow Axle:          3.0:1 (Motor 20T -> 60T 200-2GT-6 + 2x uxcell 32907 -> 26.667 steps/deg)
 *     - Forearm Link (L2):      142.0 mm (J3 -> J5 compact 42-34 forearm, J4 roll axis at X = -2.5 mm)
 *     - J4 Forearm Roll:        3.0:1 (42-34 20T -> 60T + 8mm Flange Coupling #1 -> 26.667 steps/deg, M302 S0)
 *     - J5 Wrist Pitch Pod:     Lateral offset -66.5 mm from J4 (total lateral offset = -69.0 mm at J4 = 0 deg)
 *                               90-deg L-shaped Head Pod:
 *                                 * headNeck    = 77.8 mm (J5 axle Z=577.11 -> J6 tool axis Z=654.91)
 *                                 * toolOffsetZ = 61.3 mm (J5 plane -> Part 21 Charcoal J6 Tool Flange front face; increase for pen/claw stickout)
 *     - J6 Tool Flange Roll:    3.0:1 (42-34 20T -> 60T + 8mm Flange Couplings #3/#4 -> 26.667 steps/deg)
 */

export const DEFAULT_ARM_CONFIG = {
  mode: 'articulated',        // 'articulated' (6-Axis Offset Tubular Cobot) | 'scara' (4-Axis SCARA)
  linkageType: 'serial',      // 'serial' (6-Axis Tubular Cobot relative elbow) | 'parallel' (4-bar)
  L1: 200.0,                  // Modular 2" Schedule 40 PVC Bicep J2 -> J3 (78.0 mm = 3.07" cut 2" PVC pipe!)
  L2: 210.0,                  // Modular 2" Schedule 40 PVC Forearm J3 -> J5 (60.0 mm = 2.36" cut 2" PVC pipe, |L1-L2|=10mm!)
  baseHeight: 280.1,          // Exact J2 Shoulder axle height SH_Z above desk Z=0 (mm)
  headNeck: 77.8,             // 90-deg Head Pod neck offset (J5 axle -> J6 barrel axis, mm)
  toolOffsetZ: 61.3,          // J5 plane -> J6 Tool Flange face (61.25mm bare flange; add pen/gripper stickout in mm)
  upperArmOffsetX: 73.5,      // Part 11/12 Upper Arm lateral centerline (+73.5mm right of J1 when facing front +Y desk!)
  forearmOffsetX: 2.5,        // Part 15/16 Forearm J4 Roll axis lateral offset (+2.5mm right of J1)
  wristOffsetX: 66.5,         // Part 19 Head Pod lateral offset from J4 (+69.0mm total @ J4=0, zero mirror flip!)
  zMin: -25,
  zMax: 700,
  scaraElbowSign: 1,
  rail7: {
    enabled: true,            // 7th-Axis Ender-3 V-Slot Linear Rail on Board #2 Z-driver (B2:Z)
    axis: 'x',                // 'x' (Left/Right parallel to Wall/Desk) | 'y' (Front/Back perpendicular)
    travelMm: 235.0,          // Stock Ender-3 rail travel (mm) — maps [-117.5..+117.5] world to B2 Z[0..235]!
    autoTrack: true,          // Auto-glides J7 rail to keep cobot centered in its collision-free sweet spot
    offsetMm: 0.0,            // Current J7 carriage offset from rail midpoint (mm)
  },
  invert: { x: false, y: false, z: false, e: false, j5: false, j6: false, j7: false },
  calibration: {
    x:  { motorSteps: 200, microsteps: 16, ratio: 30.0, unit: 'deg' }, // J1 Waist (266.667 steps/deg)
    y:  { motorSteps: 200, microsteps: 16, ratio: 60.0, unit: 'deg' }, // J2 Shoulder (533.333 steps/deg)
    z:  { motorSteps: 200, microsteps: 16, ratio: 3.0,  unit: 'deg' }, // J3 Elbow (26.667 steps/deg)
    e:  { motorSteps: 200, microsteps: 16, ratio: 3.0,  unit: 'deg' }, // J4 Forearm Roll (26.667 steps/deg)
    j5: { motorSteps: 200, microsteps: 16, ratio: 3.0,  unit: 'deg' }, // J5 Wrist Pitch (26.667 steps/deg)
    j6: { motorSteps: 200, microsteps: 16, ratio: 3.0,  unit: 'deg' }, // J6 Tool Roll (26.667 steps/deg)
    j7StepsPerMm: 80.0,                                                 // J7 Ender-3 20T GT2 Belt Rail (80.00 steps/mm; 400 if T8 screw)
    zLeadMm: 8.0,
  }
};

const RAD2DEG = 180 / Math.PI;
const DEG2RAD = Math.PI / 180;

function clamp(val, min, max) {
  return Math.max(min, Math.min(max, val));
}

function rotateLocalToWorldXY(xLoc, yLoc, baseRad) {
  const s = Math.sin(baseRad);
  const c = Math.cos(baseRad);
  return {
    x: yLoc * s + xLoc * c,
    y: yLoc * c - xLoc * s,
  };
}

function getEffectiveLateralOffset(cfg, rollDeg = 0) {
  const fOff = cfg.forearmOffsetX ?? 2.5;
  const wOff = cfg.wristOffsetX ?? 66.5;
  return fOff + wOff * Math.cos((rollDeg || 0) * DEG2RAD);
}

/**
 * Computes exact cut-to-length dimensions for Standard US 2" Schedule 40 PVC Pipe (OD = 2.375" / 60.33 mm, ID = 52.50 mm)
 * slipping 20.0 mm deep into Part 11 + Part 12 (Bicep L1) and Part 16A + Part 16B (Forearm L2).
 */
export function computePvc2InCutLengths(L1 = 200.0, L2 = 210.0) {
  const bicepCutMm = +(L1 - 122.0).toFixed(1);
  const forearmCutMm = +(L2 - 150.0).toFixed(1);
  return {
    bicepCutMm,
    bicepCutIn: +(bicepCutMm / 25.4).toFixed(2),
    bicepExposedMm: +(L1 - 162.0).toFixed(1),
    forearmCutMm,
    forearmCutIn: +(forearmCutMm / 25.4).toFixed(2),
    forearmExposedMm: +(L2 - 190.0).toFixed(1),
  };
}

/**
 * Computes steps/degree (rotary) or steps/mm (SCARA linear Z) for Board #1 and Board #2 M92
 */
export function computeStepsPerUnit(cfg) {
  const calcRotary = (axis) => {
    const a = cfg.calibration[axis] || { motorSteps: 200, microsteps: 16, ratio: 1.0 };
    return +(((a.motorSteps * a.microsteps * a.ratio) / 360).toFixed(3));
  };

  const zSteps = cfg.mode === 'scara'
    ? +(((cfg.calibration.z.motorSteps * cfg.calibration.z.microsteps) / (cfg.calibration.zLeadMm || 8)).toFixed(3))
    : calcRotary('z');

  return {
    x:  calcRotary('x'),
    y:  calcRotary('y'),
    z:  zSteps,
    e:  calcRotary('e'),
    j5: calcRotary('j5'),
    j6: calcRotary('j6'),
    j7: +((cfg.calibration?.j7StepsPerMm || 80.0).toFixed(2)),
  };
}

/**
 * Computes optimal J7 Ender-3 linear rail offset (in [-travel/2, +travel/2] mm) so the 6-axis cobot
 * stays centered in its highest-stiffness, collision-free sweet spot across wide 800mm+ workspaces!
 */
/**
 * Obstacle-Dodging & Reach-Maximizing 7th-Axis J7 Ender-3 Linear Rail Solver:
 *   Evaluates candidate carriage positions across [-travel/2, +travel/2] so the rail BOTH:
 *     1) Extends outer reach across the full ~920mm stadium width (or ~470mm Y depth), AND
 *     2) Actively slides the Dual-Board Base Enclosure OUT OF THE PEN'S WAY when drawing
 *        beside or close in front of the base (unlocking the full left, front & right workspace!).
 */
export function computeOptimalRailOffset(target, cfg, drawSurface = 'desk') {
  const r7 = cfg?.rail7;
  if (!r7 || !r7.enabled) return 0.0;
  const halfT = Math.max(0, (r7.travelMm || 235.0) * 0.5);
  if (halfT < 0.5) return 0.0;

  const isWall = drawSurface === 'wall';
  const wx = target.x ?? 0;
  const wy = target.y ?? (isWall ? 295 : 285);
  const wz = target.z ?? (isWall ? 355 : 0);
  const pitch = target.pitch !== undefined ? target.pitch : (isWall ? 0 : -90);
  const roll = target.roll || 0;

  const L1 = cfg.L1 || 200;
  const L2 = cfg.L2 || 142;
  const minSpan = Math.abs(L1 - L2) + 2.0;
  const maxSpan = L1 + L2 - 1.0;
  const L3Neck = cfg.headNeck ?? 77.8;
  const L3Tool = cfg.toolOffsetZ ?? 61.3;
  const dLat = getEffectiveLateralOffset(cfg, roll);
  const pitchRad = pitch * DEG2RAD;
  const dYHead = -L3Neck * Math.sin(pitchRad) + L3Tool * Math.cos(pitchRad);
  const dZHead = L3Neck * Math.cos(pitchRad) + L3Tool * Math.sin(pitchRad);

  const pref = r7.axis === 'y'
    ? clamp(wy - (isWall ? 280.0 : 285.0), -halfT, halfT)
    : clamp(wx * 0.85, -halfT, halfT);

  const cands = [pref];
  const N = 18;
  for (let i = 0; i <= N; i++) {
    cands.push(-halfT + (2 * halfT * i) / N);
  }

  let bestJ7 = pref;
  let bestScore = -1e9;

  for (let i = 0; i < cands.length; i++) {
    const j7 = cands[i];
    const xl = r7.axis === 'x' ? wx - j7 : wx;
    const yl = r7.axis === 'y' ? wy - j7 : wy;

    const rTcp = Math.hypot(xl, yl);
    if (rTcp < Math.abs(dLat) + 4.5) continue;

    const yPlanar = Math.sqrt(Math.max(0, rTcp * rTcp - dLat * dLat));
    const baseRad = Math.atan2(xl, yl) - Math.atan2(dLat, yPlanar);
    const wristY = yPlanar - dYHead;
    const wristZ = wz - dZHead;
    const d = Math.hypot(wristY, wristZ - cfg.baseHeight);
    if (d < minSpan || d > maxSpan) continue;

    // Check J5 Wrist Pod clearance from the moving Base Enclosure [-90..90, -56..128, 0..133] in carriage local frame
    let baseClr = 80.0;
    if (wristZ < 168.0) {
      const wLocXY = rotateLocalToWorldXY(dLat, wristY, baseRad);
      const dx = Math.max(-90.0 - wLocXY.x, 0.0, wLocXY.x - 90.0);
      const dy = Math.max(-56.0 - wLocXY.y, 0.0, wLocXY.y - 128.0);
      baseClr = Math.hypot(dx, dy) - 34.5;
      if (baseClr < 0.0) continue;
    }

    const idealSpan = (L1 + L2) * 0.76;
    const score = Math.min(baseClr, 36.0) * 2.2 - Math.abs(j7 - pref) * 0.22 - Math.abs(d - idealSpan) * 0.16;
    if (score > bestScore) {
      bestScore = score;
      bestJ7 = j7;
    }
  }

  return +bestJ7.toFixed(2);
}

export function resolveRailShift(cfg, explicitJ7 = undefined) {
  const r7 = cfg?.rail7;
  if (!r7 || !r7.enabled) {
    return { x: 0, y: 0, j7: 0, travelMm: r7?.travelMm || 235.0, axis: r7?.axis || 'x', enabled: false };
  }
  const halfT = Math.max(0, (r7.travelMm || 235.0) * 0.5);
  const rawJ7 = Number.isFinite(explicitJ7) ? explicitJ7 : (r7.offsetMm || 0);
  const j7 = +clamp(rawJ7, -halfT, halfT).toFixed(3);
  return {
    x: r7.axis === 'x' ? j7 : 0,
    y: r7.axis === 'y' ? j7 : 0,
    j7,
    travelMm: r7.travelMm || 235.0,
    axis: r7.axis || 'x',
    enabled: true,
  };
}

function translatePoseWorld(pose, shift) {
  if (!pose) return pose;
  const sx = shift.x || 0;
  const sy = shift.y || 0;
  if (Math.abs(sx) < 1e-6 && Math.abs(sy) < 1e-6) {
    return { ...pose, railShift: shift };
  }
  const shiftPt = (pt) => (pt ? { ...pt, x: pt.x + sx, y: pt.y + sy } : pt);
  return {
    ...pose,
    base:          shiftPt(pose.base),
    shoulder:      shiftPt(pose.shoulder),
    shoulderHub:   shiftPt(pose.shoulderHub),
    shBarrelLeft:  shiftPt(pose.shBarrelLeft),
    shBarrelRight: shiftPt(pose.shBarrelRight),
    shPodBot:      shiftPt(pose.shPodBot),
    shPodTop:      shiftPt(pose.shPodTop),
    elbowUpper:    shiftPt(pose.elbowUpper),
    elbow:         shiftPt(pose.elbow),
    j4Collar:      shiftPt(pose.j4Collar),
    forearmEnd:    shiftPt(pose.forearmEnd),
    wrist:         shiftPt(pose.wrist),
    headCorner:    shiftPt(pose.headCorner),
    tip:           shiftPt(pose.tip),
    camera:        shiftPt(pose.camera),
    railShift:     shift,
  };
}

/**
 * Clamps a 6-DOF Cartesian target (x, y, z, pitch, roll, wrist) smoothly inside the true 3D offset-cobot workspace
 */
export function clampCartesianToWorkspace(target, cfg, drawSurface = 'desk') {
  const useAutoRail = Boolean(cfg?.rail7?.enabled && cfg?.rail7?.autoTrack && !Number.isFinite(target.j7));
  const desiredJ7 = useAutoRail
    ? computeOptimalRailOffset(target, cfg, drawSurface)
    : target.j7;
  const shift = resolveRailShift(cfg, desiredJ7);

  let {
    x,
    y,
    z,
    pitch = -90,
    roll = 0,
    wrist = 0,
  } = target;

  // Transform World (x, y) into moving J7 carriage local frame!
  x -= shift.x;
  y -= shift.y;

  z = clamp(z, cfg.zMin, cfg.zMax);
  pitch = clamp(pitch, -165, 90);
  roll = clamp(roll, -180, 180);
  wrist = clamp(wrist, -180, 180);

  const minSpan = Math.abs(cfg.L1 - cfg.L2) + 6;
  const maxSpan = (cfg.L1 + cfg.L2) - 2;

  if (cfg.mode === 'scara') {
    let r = Math.hypot(x, y);
    if (r < 1e-4) {
      y = minSpan;
      r = minSpan;
    }
    if (r < minSpan || r > maxSpan) {
      const clampedR = clamp(r, minSpan, maxSpan);
      const scale = clampedR / r;
      x *= scale;
      y *= scale;
    }
    return { x: x + shift.x, y: y + shift.y, z, pitch, roll, wrist, j7: shift.j7 };
  }

  // 6-Axis Offset Cobot + 90-deg L-Head Pod Workspace Clamp
  const L3Tool = cfg.toolOffsetZ;
  const L3Neck = cfg.headNeck ?? 77.8;
  const dLat = getEffectiveLateralOffset(cfg, roll);
  const pitchRad = pitch * DEG2RAD;
  const cosP = Math.cos(pitchRad);
  const sinP = Math.sin(pitchRad);

  // Sagittal head vector from J5 wrist axle to J6 TCP:
  const dYHead = -L3Neck * sinP + L3Tool * cosP;
  const dZHead = L3Neck * cosP + L3Tool * sinP;

  let rTcp = Math.hypot(x, y);
  const minPlanarY = Math.max(12, 10 + dYHead);
  const minTcpR = Math.hypot(dLat, minPlanarY) + 2;

  if (rTcp < minTcpR) {
    if (rTcp < 1e-4) {
      x = 0;
      y = minTcpR;
    } else {
      const s = minTcpR / rTcp;
      x *= s;
      y *= s;
    }
    rTcp = minTcpR;
  }

  let yPlanar = Math.sqrt(Math.max(0, rTcp * rTcp - dLat * dLat));
  let wristY = yPlanar - dYHead;
  let wristZ = z - dZHead;
  let dz = wristZ - cfg.baseHeight;

  const d = Math.hypot(wristY, dz);
  if (d < minSpan || d > maxSpan) {
    const clampedD = clamp(d, minSpan, maxSpan);
    const maxYForDzSq = clampedD * clampedD - dz * dz;
    if (maxYForDzSq >= 12 * 12) {
      const newWristY = Math.sqrt(maxYForDzSq);
      const newYPlanar = Math.max(12, newWristY + dYHead);
      const newTcpR = Math.hypot(dLat, newYPlanar);
      const s = newTcpR / Math.max(1e-4, rTcp);
      x *= s;
      y *= s;
    } else {
      const scale = clampedD / Math.max(1e-4, d);
      const newWristY = wristY * scale;
      const newDz = dz * scale;
      const newYPlanar = Math.max(12, newWristY + dYHead);
      const newTcpR = Math.hypot(dLat, newYPlanar);
      const s = newTcpR / Math.max(1e-4, rTcp);
      x *= s;
      y *= s;
      const newWristZ = cfg.baseHeight + newDz;
      z = clamp(newWristZ + dZHead, cfg.zMin, cfg.zMax);
    }
  }

  return { x: x + shift.x, y: y + shift.y, z, pitch, roll, wrist, j7: shift.j7 };
}

/**
 * Closed-form Offset Cobot Planar + Azimuth Solver (exact to 0.000mm when J4 roll = 0)
 */
function solveAnalyticalCore(x, y, z, pitch, roll, wrist, cfg) {
  const { L1, L2 } = cfg;
  const L3Tool = cfg.toolOffsetZ;
  const L3Neck = cfg.headNeck ?? 77.8;
  const minSpan = Math.abs(L1 - L2) + 1.5;
  const maxSpan = L1 + L2 - 0.2;

  const dLat = getEffectiveLateralOffset(cfg, roll);
  const rTcp = Math.hypot(x, y);
  if (rTcp < Math.abs(dLat) + 4.0) {
    return {
      valid: false,
      reason: `Target inside central ${Math.abs(dLat).toFixed(0)}mm cobot shoulder-offset cylinder`,
    };
  }

  const yPlanar = Math.sqrt(Math.max(0, rTcp * rTcp - dLat * dLat));
  // UR-style offset-cobot waist azimuth compensation so lateral head_x (-69mm) lands dead-on (x, y)!
  const baseRad = Math.atan2(x, y) - Math.atan2(dLat, yPlanar);

  const pitchRad = pitch * DEG2RAD;
  const dYHead = -L3Neck * Math.sin(pitchRad) + L3Tool * Math.cos(pitchRad);
  const dZHead = L3Neck * Math.cos(pitchRad) + L3Tool * Math.sin(pitchRad);

  const wristY = yPlanar - dYHead;
  const wristZ = z - dZHead;
  const dz = wristZ - cfg.baseHeight;
  const d = Math.hypot(wristY, dz);

  if (d < minSpan || d > maxSpan) {
    return {
      valid: false,
      reason: `6-Axis J5 wrist span ${d.toFixed(1)}mm outside L1+L2 reach (${minSpan.toFixed(0)}–${maxSpan.toFixed(0)}mm)`,
    };
  }

  const gamma = Math.atan2(dz, wristY);
  const cosBeta = clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1);
  const beta = Math.acos(cosBeta);

  // Elbow-up cobot arch posture
  const shoulderRad = gamma + beta;
  const cosRel = clamp((d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2), -1, 1);
  const elbowRelativeRad = -Math.acos(cosRel);
  const forearmGlobalRad = shoulderRad + elbowRelativeRad;

  // 90-deg L-Head Pod J5 angle (0 deg in upright CAD home pose where forearm=+90 deg & J6 flange=0 deg forward!)
  const j5Rad = pitchRad - forearmGlobalRad + Math.PI * 0.5;

  return {
    valid: true,
    rawJoints: {
      x: baseRad * RAD2DEG,
      y: shoulderRad * RAD2DEG,
      z: (cfg.linkageType === 'parallel' ? forearmGlobalRad : elbowRelativeRad) * RAD2DEG,
      e: roll,
      j5: j5Rad * RAD2DEG,
      j6: wrist,
    }
  };
}

/**
 * 6-Axis Analytical Inverse Kinematics:
 *   Cartesian 6-DOF (x, y, z, pitch, roll, wrist) -> 6 Joint Targets (x/J1, y/J2, z/J3, e/J4, j5, j6)
 *   Includes 3D J4-Roll fixed-point refinement when roll != 0 so FK(IK(target)) == target to <0.01mm!
 */
export function inverseKinematics(target, cfg) {
  const shift = resolveRailShift(cfg, target.j7);
  const x = target.x - shift.x;
  const y = target.y - shift.y;
  const {
    z,
    pitch = -90,
    roll = 0,
    wrist = 0,
  } = target;
  const { L1, L2 } = cfg;
  const L3 = cfg.toolOffsetZ;
  const minSpan = Math.abs(L1 - L2) + 2;
  const maxSpan = L1 + L2 - 0.5;

  if (cfg.mode === 'scara') {
    const r = Math.hypot(x, y);
    if (r < minSpan || r > maxSpan) {
      return {
        valid: false,
        reason: `Target radius ${r.toFixed(1)}mm outside SCARA reach (${minSpan.toFixed(0)}–${maxSpan.toFixed(0)}mm)`,
      };
    }

    const cosT2 = clamp((x * x + y * y - L1 * L1 - L2 * L2) / (2 * L1 * L2), -1, 1);
    const sign = cfg.scaraElbowSign >= 0 ? 1 : -1;
    const theta2Rad = sign * Math.acos(cosT2);
    const theta1Rad = Math.atan2(y, x) - Math.atan2(L2 * Math.sin(theta2Rad), L1 + L2 * Math.cos(theta2Rad));

    const shoulderDeg = theta1Rad * RAD2DEG;
    const elbowDeg = theta2Rad * RAD2DEG;

    const elbowX = L1 * Math.cos(theta1Rad);
    const elbowY = L1 * Math.sin(theta1Rad);
    const tipX = elbowX + L2 * Math.cos(theta1Rad + theta2Rad);
    const tipY = elbowY + L2 * Math.sin(theta1Rad + theta2Rad);

    return {
      valid: true,
      mode: 'scara',
      joints: {
        ...applyInversion({
          x: +shoulderDeg.toFixed(3),
          y: +elbowDeg.toFixed(3),
          z: +z.toFixed(3),
          e: +roll.toFixed(3),
          j5: 0,
          j6: +wrist.toFixed(3),
        }, cfg),
        j7: shift.j7,
      },
      rawJoints: { x: shoulderDeg, y: elbowDeg, z, e: roll, j5: 0, j6: wrist, j7: shift.j7 },
      pose: translatePoseWorld({
        base: { x: 0, y: 0, z: 0, r: 0 },
        shoulder: { x: 0, y: 0, z: z + L3, r: 0 },
        elbow: { x: elbowX, y: elbowY, z: z + L3, r: Math.hypot(elbowX, elbowY) },
        j4Collar: { x: (elbowX + tipX) * 0.5, y: (elbowY + tipY) * 0.5, z: z + L3, r: Math.hypot((elbowX + tipX) * 0.5, (elbowY + tipY) * 0.5) },
        wrist: { x: tipX, y: tipY, z: z + L3, r },
        headCorner: { x: tipX, y: tipY, z: z + L3 * 0.5, r },
        tip: { x: tipX, y: tipY, z, r },
        planarR: r,
        toolPitchDeg: -90,
      }, shift),
    };
  }

  // 1. Solve closed-form analytical 6-axis offset-cobot IK (exact in 1 pass when roll == 0)
  let virtX = x;
  let virtY = y;
  let virtZ = z;
  let core = solveAnalyticalCore(virtX, virtY, virtZ, pitch, roll, wrist, cfg);
  if (!core.valid) return core;

  // 2. If J4 Forearm Roll is non-zero, refine out-of-plane wrist displacement in 8 micro-steps (<0.03 ms, <0.001 mm!)
  if (Math.abs(roll) > 0.05) {
    for (let iter = 0; iter < 8; iter++) {
      const fkCheck = computeRawForward3D(core.rawJoints, cfg);
      const ex = x - fkCheck.cartesian.x;
      const ey = y - fkCheck.cartesian.y;
      const ez = z - fkCheck.cartesian.z;
      if (ex * ex + ey * ey + ez * ez < 1e-6) break;
      virtX += ex;
      virtY += ey;
      virtZ += ez;
      const nextCore = solveAnalyticalCore(virtX, virtY, virtZ, pitch, roll, wrist, cfg);
      if (!nextCore.valid) break;
      core = nextCore;
    }
  }

  const rawJoints = { ...core.rawJoints, j7: shift.j7 };
  const exactFk = computeRawForward3D(rawJoints, cfg);

  return {
    valid: true,
    mode: 'articulated',
    joints: {
      ...applyInversion({
        x:  +rawJoints.x.toFixed(3),
        y:  +rawJoints.y.toFixed(3),
        z:  +rawJoints.z.toFixed(3),
        e:  +rawJoints.e.toFixed(3),
        j5: +rawJoints.j5.toFixed(3),
        j6: +rawJoints.j6.toFixed(3),
      }, cfg),
      j7: shift.j7,
    },
    rawJoints,
    pose: translatePoseWorld(exactFk.pose, shift),
  };
}

/**
 * Exact 3D Homogeneous Vector Chain for the 21-Part Offset Tubular Cobot CAD
 */
function computeRawForward3D(raw, cfg) {
  const L1 = cfg.L1;
  const L2 = cfg.L2;
  const L3Tool = cfg.toolOffsetZ;
  const L3Neck = cfg.headNeck ?? 77.8;
  const arm1X = cfg.upperArmOffsetX ?? 73.5;
  const arm2X = cfg.forearmOffsetX ?? 2.5;
  const wristOffX = cfg.wristOffsetX ?? 66.5;

  const baseRad = (raw.x || 0) * DEG2RAD;
  const shoulderRad = (raw.y || 0) * DEG2RAD;
  const forearmGlobalRad = cfg.linkageType === 'parallel'
    ? (raw.z || 0) * DEG2RAD
    : ((raw.y || 0) + (raw.z || 0)) * DEG2RAD;
  const r4 = (raw.e || 0) * DEG2RAD;
  const j5 = (raw.j5 || 0) * DEG2RAD;

  // Local Turntable Frame (X_loc = lateral right, Y_loc = sagittal forward, Z = vertical above desk)
  const shLoc = { x: arm1X, y: 0, z: cfg.baseHeight };
  const elbowUpperLoc = {
    x: arm1X,
    y: L1 * Math.cos(shoulderRad),
    z: cfg.baseHeight + L1 * Math.sin(shoulderRad),
  };
  const elbowLoc = {
    x: arm2X,
    y: elbowUpperLoc.y,
    z: elbowUpperLoc.z,
  };

  // Forearm orthonormal basis at J4 = 0:
  //   e1 = (+1, 0, 0) [lateral +X_loc]
  //   e2 = (0, cos(fg), sin(fg)) [along Forearm L2]
  //   e3 = (0, sin(fg), -cos(fg)) [J6 tool direction when j5 = 0; points +Y_loc forward when fg = +90 deg!]
  const cosFg = Math.cos(forearmGlobalRad);
  const sinFg = Math.sin(forearmGlobalRad);
  const cosR4 = Math.cos(r4);
  const sinR4 = Math.sin(r4);

  // Rotate (e1, e3) around Forearm axis e2 by J4 roll angle r4:
  const e1r = {
    x: cosR4,
    y: sinR4 * sinFg,
    z: -sinR4 * cosFg,
  };
  const e2 = {
    x: 0,
    y: cosFg,
    z: sinFg,
  };
  const e3r = {
    x: -sinR4,
    y: cosR4 * sinFg,
    z: -cosR4 * cosFg,
  };

  // J4 Roll Collar (56mm up the 142mm forearm = 0.394 * L2 in CAD!)
  const j4CollarLoc = {
    x: elbowLoc.x + 56.0 * e2.x,
    y: elbowLoc.y + 56.0 * e2.y,
    z: elbowLoc.z + 56.0 * e2.z,
  };

  // J5 Wrist Pitch Center inside Part 19 Head Pod (offset by wristOffX = -66.5mm along rotated J5 axis e1r!)
  const wristLoc = {
    x: elbowLoc.x + L2 * e2.x + wristOffX * e1r.x,
    y: elbowLoc.y + L2 * e2.y + wristOffX * e1r.y,
    z: elbowLoc.z + L2 * e2.z + wristOffX * e1r.z,
  };

  // Rotate (e2, e3r) around J5 axis e1r by j5:
  const cosJ5 = Math.cos(j5);
  const sinJ5 = Math.sin(j5);
  const uNeck = {
    x: cosJ5 * e2.x - sinJ5 * e3r.x,
    y: cosJ5 * e2.y - sinJ5 * e3r.y,
    z: cosJ5 * e2.z - sinJ5 * e3r.z,
  };
  const uTool = {
    x: sinJ5 * e2.x + cosJ5 * e3r.x,
    y: sinJ5 * e2.y + cosJ5 * e3r.y,
    z: sinJ5 * e2.z + cosJ5 * e3r.z,
  };

  // 90-deg L-bend corner inside Part 19 Head Pod (top J6 barrel intersection, Z = 654.91mm in CAD home!)
  const headCornerLoc = {
    x: wristLoc.x + L3Neck * uNeck.x,
    y: wristLoc.y + L3Neck * uNeck.y,
    z: wristLoc.z + L3Neck * uNeck.z,
  };

  // Tool Center Point (Part 21 Charcoal J6 Tool Flange / Pen Tip)
  const tipLoc = {
    x: headCornerLoc.x + L3Tool * uTool.x,
    y: headCornerLoc.y + L3Tool * uTool.y,
    z: headCornerLoc.z + L3Tool * uTool.z,
  };

  // Forearm distal end along J4 roll axis (before 66.5mm lateral wrist offset)
  const forearmEndLoc = {
    x: elbowLoc.x + L2 * e2.x,
    y: elbowLoc.y + L2 * e2.y,
    z: elbowLoc.z + L2 * e2.z,
  };

  // Part 08/09 Shoulder horizontal 32906X barrel & vertical pod riser in turntable local frame
  const shBarrelLeftLoc = { x: -38.0, y: 0, z: cfg.baseHeight };
  const shBarrelRightLoc = { x: 36.0, y: 0, z: cfg.baseHeight };
  const shPodBotLoc = { x: -16.0, y: -12.0, z: 196.0 };
  const shPodTopLoc = { x: -16.0, y: -12.0, z: Math.max(205.0, cfg.baseHeight - 8.0) };

  // J6-Rotated Under-Slung AI USB Camera Pod mounted on Part 21 (+49.5mm along tool barrel, 46.5mm radial offset)
  const j6Rad = (raw.j6 || 0) * DEG2RAD;
  const sin6 = Math.sin(j6Rad);
  const cos6 = Math.cos(j6Rad);
  const camLoc = {
    x: headCornerLoc.x + 49.5 * uTool.x - 46.5 * (sin6 * e1r.x + cos6 * uNeck.x),
    y: headCornerLoc.y + 49.5 * uTool.y - 46.5 * (sin6 * e1r.y + cos6 * uNeck.y),
    z: headCornerLoc.z + 49.5 * uTool.z - 46.5 * (sin6 * e1r.z + cos6 * uNeck.z),
  };

  const toWorld = (ptLoc) => {
    const xy = rotateLocalToWorldXY(ptLoc.x, ptLoc.y, baseRad);
    return {
      x: xy.x,
      y: xy.y,
      z: ptLoc.z,
      r: ptLoc.y, // Sagittal forward coordinate in turntable elevation plane!
      radial: Math.hypot(xy.x, xy.y),
    };
  };

  const shW = toWorld(shLoc);
  const elbUpperW = toWorld(elbowUpperLoc);
  const elbW = toWorld(elbowLoc);
  const j4W = toWorld(j4CollarLoc);
  const forearmEndW = toWorld(forearmEndLoc);
  const wrW = toWorld(wristLoc);
  const hcW = toWorld(headCornerLoc);
  const tipW = toWorld(tipLoc);
  const camW = toWorld(camLoc);
  const shBarrelLeftW = toWorld(shBarrelLeftLoc);
  const shBarrelRightW = toWorld(shBarrelRightLoc);
  const shPodBotW = toWorld(shPodBotLoc);
  const shPodTopW = toWorld(shPodTopLoc);

  const uToolXY = rotateLocalToWorldXY(uTool.x, uTool.y, baseRad);
  const uToolW = { x: uToolXY.x, y: uToolXY.y, z: uTool.z };

  // Global tool elevation pitch angle (-90 deg = straight down at desk, 0 deg = horizontal forward)
  const horizTool = Math.hypot(uTool.x, uTool.y);
  const signedHoriz = uTool.y >= 0 || Math.abs(r4) > 1.6 ? horizTool : -horizTool;
  const toolPitchDeg = +(Math.atan2(uTool.z, signedHoriz) * RAD2DEG).toFixed(2);

  return {
    cartesian: {
      x: tipW.x,
      y: tipW.y,
      z: tipW.z,
      pitch: toolPitchDeg,
      roll: raw.e || 0,
      wrist: raw.j6 || 0,
    },
    pose: {
      base:          { x: 0, y: 0, z: 0, r: 0 },
      shoulder:      { x: 0, y: 0, z: cfg.baseHeight, r: 0 },
      shoulderHub:   shW,
      shBarrelLeft:  shBarrelLeftW,
      shBarrelRight: shBarrelRightW,
      shPodBot:      shPodBotW,
      shPodTop:      shPodTopW,
      elbowUpper:    elbUpperW,
      elbow:         elbW,
      j4Collar:      j4W,
      forearmEnd:    forearmEndW,
      wrist:         wrW,
      headCorner:    hcW,
      tip:           tipW,
      camera:        camW,
      uTool:         uToolW,
      planarR:       tipW.radial,
      toolPitchDeg,
    }
  };
}

/**
 * 6-Axis Forward Kinematics:
 *   Joint Angles { x(J1), y(J2), z(J3), e(J4), j5, j6 } -> 6-DOF Cartesian Pose & 3D Skeleton
 */
export function forwardKinematics(jointsInput, cfg) {
  const shift = resolveRailShift(cfg, jointsInput?.j7);
  const raw = { ...removeInversion(jointsInput, cfg), j7: shift.j7 };
  const L3 = cfg.toolOffsetZ;

  if (cfg.mode === 'scara') {
    const t1 = raw.x * DEG2RAD;
    const t2 = raw.y * DEG2RAD;
    const z = raw.z;

    const elbowX = cfg.L1 * Math.cos(t1);
    const elbowY = cfg.L1 * Math.sin(t1);
    const tipX = elbowX + cfg.L2 * Math.cos(t1 + t2);
    const tipY = elbowY + cfg.L2 * Math.sin(t1 + t2);
    const r = Math.hypot(tipX, tipY);

    return {
      cartesian: { x: tipX + shift.x, y: tipY + shift.y, z, pitch: -90, roll: raw.e, wrist: raw.j6, j7: shift.j7 },
      rawJoints: raw,
      pose: translatePoseWorld({
        base: { x: 0, y: 0, z: 0, r: 0 },
        shoulder: { x: 0, y: 0, z: z + L3, r: 0 },
        elbow: { x: elbowX, y: elbowY, z: z + L3, r: Math.hypot(elbowX, elbowY) },
        j4Collar: { x: (elbowX + tipX) * 0.5, y: (elbowY + tipY) * 0.5, z: z + L3, r: Math.hypot((elbowX + tipX) * 0.5, (elbowY + tipY) * 0.5) },
        wrist: { x: tipX, y: tipY, z: z + L3, r },
        headCorner: { x: tipX, y: tipY, z: z + L3 * 0.5, r },
        tip: { x: tipX, y: tipY, z, r },
        planarR: r,
        toolPitchDeg: -90,
      }, shift)
    };
  }

  const out = computeRawForward3D(raw, cfg);
  out.cartesian.x += shift.x;
  out.cartesian.y += shift.y;
  out.cartesian.j7 = shift.j7;
  out.pose = translatePoseWorld(out.pose, shift);
  out.rawJoints = raw;
  return out;
}

function applyInversion(joints, cfg) {
  return {
    x:  cfg.invert.x  ? -joints.x  : joints.x,
    y:  cfg.invert.y  ? -joints.y  : joints.y,
    z:  cfg.invert.z  ? -joints.z  : joints.z,
    e:  cfg.invert.e  ? -joints.e  : joints.e,
    j5: cfg.invert.j5 ? -(joints.j5 || 0) : (joints.j5 || 0),
    j6: cfg.invert.j6 ? -(joints.j6 || 0) : (joints.j6 || 0),
  };
}

function removeInversion(joints, cfg) {
  return {
    x:  cfg.invert.x  ? -(joints.x  || 0) : (joints.x  || 0),
    y:  cfg.invert.y  ? -(joints.y  || 0) : (joints.y  || 0),
    z:  cfg.invert.z  ? -(joints.z  || 0) : (joints.z  || 0),
    e:  cfg.invert.e  ? -(joints.e  || 0) : (joints.e  || 0),
    j5: cfg.invert.j5 ? -(joints.j5 || 0) : (joints.j5 || 0),
    j6: cfg.invert.j6 ? -(joints.j6 || 0) : (joints.j6 || 0),
  };
}

/**
 * Formats Board #1 G-code:
 *   - 'option_b_hybrid' (Creality V4.2.7 Base): X=J1 Waist, Y=J2 Shoulder, Z=J7 Ender-3 Linear Rail (0..235mm)
 *   - 'dual_standard' / single-board:           X=J1 Waist, Y=J2 Shoulder, Z=J3 Elbow, E=J4 Forearm Roll
 */
export function formatJointGcode(joints, feedrate = 2400, cfg = null, routing = 'dual_standard') {
  if (routing === 'option_b_hybrid') {
    if (cfg?.rail7?.enabled) {
      const j7Val = Number.isFinite(joints?.j7) ? joints.j7 : (cfg.rail7.offsetMm || 0);
      const b1Z = railOffsetToBoard2Z(j7Val, cfg);
      return `G1 X${(joints.x || 0).toFixed(2)} Y${(joints.y || 0).toFixed(2)} Z${b1Z.toFixed(2)} F${Math.round(feedrate)}`;
    }
    return `G1 X${(joints.x || 0).toFixed(2)} Y${(joints.y || 0).toFixed(2)} F${Math.round(feedrate)}`;
  }
  return `G1 X${(joints.x || 0).toFixed(2)} Y${(joints.y || 0).toFixed(2)} Z${(joints.z || 0).toFixed(2)} E${(joints.e || 0).toFixed(2)} F${Math.round(feedrate)}`;
}

/**
 * Maps World J7 carriage offset [-travel/2, +travel/2] -> positive Marlin Z [0 .. travelMm]
 * (Routed to Board #1 Z on Option B Creality Base, or Board #2 Z on Dual-Creality!)
 */
export function railOffsetToBoard2Z(j7OffsetMm, cfg) {
  const travel = Math.max(10, cfg?.rail7?.travelMm || 235.0);
  const halfT = travel * 0.5;
  const clampedFromHome = clamp((j7OffsetMm || 0) + halfT, 0, travel);
  return cfg?.invert?.j7 ? +(travel - clampedFromHome).toFixed(2) : +clampedFromHome.toFixed(2);
}

/**
 * Formats Board #2 G-code:
 *   - 'option_b_hybrid' (BTT SKR Mini E3 V3.0 Upper Sensorless): XM=J3 Elbow, YM=J4 Roll, ZAM=J5 Wrist Pitch, EM=J6 Tool Flange
 *   - 'dual_standard' (Creality #2):                              X=J5 Wrist Pitch, Y=J6 Tool Flange, Z=J7 Ender-3 Linear Rail
 */
export function formatBoard2Gcode(joints, feedrate = 2400, cfg = null, routing = 'dual_standard') {
  if (routing === 'option_b_hybrid') {
    return `G1 X${(joints.z || 0).toFixed(2)} Y${(joints.e || 0).toFixed(2)} Z${(joints.j5 || 0).toFixed(2)} E${(joints.j6 || 0).toFixed(2)} F${Math.round(feedrate)}`;
  }
  if (cfg?.rail7?.enabled) {
    const j7Val = Number.isFinite(joints?.j7) ? joints.j7 : (cfg.rail7.offsetMm || 0);
    const b2Z = railOffsetToBoard2Z(j7Val, cfg);
    return `G1 X${(joints.j5 || 0).toFixed(2)} Y${(joints.j6 || 0).toFixed(2)} Z${b2Z.toFixed(2)} F${Math.round(feedrate)}`;
  }
  return `G1 X${(joints.j5 || 0).toFixed(2)} Y${(joints.j6 || 0).toFixed(2)} F${Math.round(feedrate)}`;
}

/**
 * Physical 3D-Printed TMC2209 StallGuard4 Sensorless Homing Hard-Stopper Angles (in raw CAD degrees, matched 1:1 to Parts 12, 15, 16, 19, 21)
 */
export const SENSORLESS_HARD_STOPS = {
  z:  { homeStopDeg: -155.0, minStopDeg: -155.0, maxStopDeg: 155.0, board2Axis: 'X', label: 'J3 Elbow (Part 12/15 Cheek Arc)' },
  e:  { homeStopDeg: -165.0, minStopDeg: -165.0, maxStopDeg: 165.0, board2Axis: 'Y', label: 'J4 Forearm Roll (Part 15/16 Collar)' },
  j5: { homeStopDeg: -157.0, minStopDeg: -157.0, maxStopDeg: 157.0, board2Axis: 'Z', label: 'J5 Wrist Pitch (Part 16/19 Cheek Arc)' },
  j6: { homeStopDeg: -166.0, minStopDeg: -166.0, maxStopDeg: 166.0, board2Axis: 'E', label: 'J6 Tool Flange (Part 19/21 Rear Arc)' },
};

// ============================================================================
// 3D MULTI-LINK CAPSULE, BASE AABB, ENVIRONMENT & TRAJECTORY COLLISION ENGINE
// ============================================================================

/**
 * Soft Joint & Umbilical Cable-Wrap Angle Limits (in raw CAD degrees)
 * Stops 4° inside the physical 3D-printed TMC2209 sensorless homing hard-stoppers during normal jogging/IK,
 * while protecting the internal stepper + USB-A camera + servo/audio/LED harness from twist shear.
 */
export const JOINT_SOFT_LIMITS = {
  x:  { min: -175, max: 175, label: 'J1 Waist',    linkId: 'j1_shoulder' },
  y:  { min: -42,  max: 222, label: 'J2 Shoulder', linkId: 'j2_upper_arm' },
  z:  { min: -151, max: 151, label: 'J3 Elbow',    linkId: 'j3_forearm_base' },
  e:  { min: -161, max: 161, label: 'J4 Roll',     linkId: 'j4_forearm_roll' },
  j5: { min: -153, max: 153, label: 'J5 Wrist',    linkId: 'j5_head_pod' },
  j6: { min: -162, max: 162, label: 'J6 Tool',     linkId: 'j6_tool_flange' },
};

/**
 * Exact 1:1 Static Base Obstacles in Web Studio World Frame (J1 Waist = (0, 0), Desk = Z=0):
 *   - Part 01 + 02 Dual Creality V4.2.7 Enclosure: 180 x 184 x 133 mm shifted by TURRET_Y = 36 mm
 *   - Part 01 Corner Bolt Mounting Pads: 207 x 211 x 14.5 mm
 */
export const BASE_STATIC_OBSTACLES = {
  enclosureBox: { minX: -90.0,  maxX: 90.0,  minY: -56.0, maxY: 128.0, minZ: 0.0, maxZ: 133.0 },
  padsBox:      { minX: -103.5, maxX: 103.5, minY: -69.5, maxY: 141.5, minZ: 0.0, maxZ: 14.5 },
};

function signedDistPointToAABB(pt, box) {
  const dx = Math.max(box.minX - pt.x, 0, pt.x - box.maxX);
  const dy = Math.max(box.minY - pt.y, 0, pt.y - box.maxY);
  const dz = Math.max(box.minZ - pt.z, 0, pt.z - box.maxZ);
  if (dx > 0 || dy > 0 || dz > 0) {
    return Math.hypot(dx, dy, dz);
  }
  const insideDepth = Math.min(
    pt.x - box.minX,
    box.maxX - pt.x,
    pt.y - box.minY,
    box.maxY - pt.y,
    pt.z - box.minZ,
    box.maxZ - pt.z
  );
  return -insideDepth;
}

function signedDistSegmentToAABB(p0, p1, box) {
  const vx = p1.x - p0.x;
  const vy = p1.y - p0.y;
  const vz = p1.z - p0.z;
  const evalAt = (t) => signedDistPointToAABB({
    x: p0.x + vx * t,
    y: p0.y + vy * t,
    z: p0.z + vz * t,
  }, box);

  const knots = [0, 1];
  const addSlabT = (pCoord, vCoord, minVal, maxVal) => {
    if (Math.abs(vCoord) > 1e-6) {
      const tA = (minVal - pCoord) / vCoord;
      const tB = (maxVal - pCoord) / vCoord;
      if (tA > 0 && tA < 1) knots.push(tA);
      if (tB > 0 && tB < 1) knots.push(tB);
    }
  };
  addSlabT(p0.x, vx, box.minX, box.maxX);
  addSlabT(p0.y, vy, box.minY, box.maxY);
  addSlabT(p0.z, vz, box.minZ, box.maxZ);
  for (let i = 1; i < 12; i++) knots.push(i / 12);
  knots.sort((a, b) => a - b);

  let bestT = 0;
  let minD = Infinity;
  for (let i = 0; i < knots.length; i++) {
    const d = evalAt(knots[i]);
    if (d < minD) {
      minD = d;
      bestT = knots[i];
    }
    if (i + 1 < knots.length) {
      const midT = 0.5 * (knots[i] + knots[i + 1]);
      const dm = evalAt(midT);
      if (dm < minD) {
        minD = dm;
        bestT = midT;
      }
    }
  }

  let lo = Math.max(0, bestT - 1 / 12);
  let hi = Math.min(1, bestT + 1 / 12);
  for (let iter = 0; iter < 7; iter++) {
    const m1 = lo + (hi - lo) / 3;
    const m2 = hi - (hi - lo) / 3;
    const d1 = evalAt(m1);
    const d2 = evalAt(m2);
    if (d1 < minD) minD = d1;
    if (d2 < minD) minD = d2;
    if (d1 < d2) hi = m2;
    else lo = m1;
  }
  return minD;
}

function distSegmentToSegment3D(a0, a1, b0, b1) {
  const ux = a1.x - a0.x, uy = a1.y - a0.y, uz = a1.z - a0.z;
  const vx = b1.x - b0.x, vy = b1.y - b0.y, vz = b1.z - b0.z;
  const wx = a0.x - b0.x, wy = a0.y - b0.y, wz = a0.z - b0.z;

  const a = ux * ux + uy * uy + uz * uz;
  const b = ux * vx + uy * vy + uz * vz;
  const c = vx * vx + vy * vy + vz * vz;
  const d = ux * wx + uy * wy + uz * wz;
  const e = vx * wx + vy * wy + vz * wz;
  const D = a * c - b * b;

  let sN, sD = D;
  let tN, tD = D;
  const EPS = 1e-7;

  if (D < EPS) {
    sN = 0.0;
    sD = 1.0;
    tN = e;
    tD = c;
  } else {
    sN = (b * e - c * d);
    tN = (a * e - b * d);
    if (sN < 0.0) {
      sN = 0.0;
      tN = e;
      tD = c;
    } else if (sN > sD) {
      sN = sD;
      tN = e + b;
      tD = c;
    }
  }

  if (tN < 0.0) {
    tN = 0.0;
    if (-d < 0.0) sN = 0.0;
    else if (-d > a) sN = sD;
    else { sN = -d; sD = a; }
  } else if (tN > tD) {
    tN = tD;
    if ((-d + b) < 0.0) sN = 0.0;
    else if ((-d + b) > a) sN = sD;
    else { sN = (-d + b); sD = a; }
  }

  const sc = Math.abs(sN) < EPS || Math.abs(sD) < EPS ? 0.0 : sN / sD;
  const tc = Math.abs(tN) < EPS || Math.abs(tD) < EPS ? 0.0 : tN / tD;

  const dx = wx + sc * ux - tc * vx;
  const dy = wy + sc * uy - tc * vy;
  const dz = wz + sc * uz - tc * vz;
  return Math.hypot(dx, dy, dz);
}

/**
 * Evaluates full 3D physical collision state for a 6-Axis pose:
 *   1. Soft Joint & Umbilical Cable-Wrap Limits
 *   2. 3D Arm Capsules + J6 AI USB Camera vs Dual-Creality Base Enclosure & Mounting Pads (Parts 01 + 02)
 *   3. Non-Adjacent 3D Self-Collision (Head Pod / Tool Flange / AI Camera vs Shoulder Pod, Upper Arm & Forearm)
 *   4. Desk Ground Plane (Z = 0) & Vertical Wall Plane (Y = gcodeOrigin.y) Guards
 *
 * Accepts either raw CAD joint angles `{ x, y, z, e, j5, j6 }` or an `inverseKinematics()` result object.
 */
export function evaluatePoseCollision(inputJointsOrIk, cfg, env = {}) {
  const safetyMarginMm = Number.isFinite(env.safetyMarginMm) ? env.safetyMarginMm : 3.0;
  const drawSurface = env.drawSurface || 'desk';
  const gcodeOrigin = env.gcodeOrigin || { x: 0, y: 248, z: 0 };

  if (cfg.mode === 'scara') {
    const zVal = inputJointsOrIk?.pose?.tip?.z ?? inputJointsOrIk?.z ?? 0;
    if (zVal < -0.5) {
      return {
        safe: false,
        severity: 'collision',
        code: 'desk_floor',
        pairLabel: 'SCARA Tip ↔ Desk Z=0',
        reason: `SCARA Z (${zVal.toFixed(1)}mm) below Desk Z=0 plane`,
        collidingLinks: ['j6_tool_flange'],
        minClearanceMm: +zVal.toFixed(1),
      };
    }
    return {
      safe: true,
      severity: 'ok',
      code: 'clear',
      pairLabel: 'CLEAR',
      reason: 'SCARA workspace clear',
      collidingLinks: [],
      minClearanceMm: +Math.max(0, zVal).toFixed(1),
    };
  }

  let raw = inputJointsOrIk?.rawJoints;
  let pose = inputJointsOrIk?.pose;
  const j7In = Number.isFinite(raw?.j7)
    ? raw.j7
    : (Number.isFinite(inputJointsOrIk?.joints?.j7)
      ? inputJointsOrIk.joints.j7
      : inputJointsOrIk?.j7);
  const shift = pose?.railShift || resolveRailShift(cfg, j7In);

  if (!raw) {
    raw = { ...(env.areRawJoints ? inputJointsOrIk : removeInversion(inputJointsOrIk, cfg)), j7: shift.j7 };
  }
  if (!pose || !pose.camera || !pose.shBarrelLeft) {
    pose = translatePoseWorld(computeRawForward3D(raw, cfg).pose, shift);
  }

  const hits = [];
  const linkSet = new Set();
  let minClearance = Infinity;

  const recordCheck = (clearance, code, pairLabel, reason, links) => {
    if (clearance < minClearance) {
      minClearance = clearance;
    }
    if (clearance < 0) {
      hits.push({ clearance, code, pairLabel, reason, links });
      for (const l of links) linkSet.add(l);
    }
  };

  // 1. Soft Joint & Internal Harness Cable-Wrap Limits
  for (const [axisKey, lim] of Object.entries(JOINT_SOFT_LIMITS)) {
    const val = raw[axisKey] || 0;
    const overLow = lim.min - val;
    const overHigh = val - lim.max;
    if (overLow > 0) {
      recordCheck(
        -overLow,
        `limit_${axisKey}`,
        `${lim.label} Limit`,
        `${lim.label} (${val.toFixed(1)}°) exceeds ${lim.min}° cable-wrap limit`,
        [lim.linkId]
      );
    } else if (overHigh > 0) {
      recordCheck(
        -overHigh,
        `limit_${axisKey}`,
        `${lim.label} Limit`,
        `${lim.label} (${val.toFixed(1)}°) exceeds +${lim.max}° cable-wrap limit`,
        [lim.linkId]
      );
    }
  }

  // Build exact 3D link capsules in Web Studio World coordinates
  const uTool = pose.uTool || { x: 0, y: 0, z: -1 };
  const toolStart = {
    x: pose.headCorner.x + 18.0 * uTool.x,
    y: pose.headCorner.y + 18.0 * uTool.y,
    z: pose.headCorner.z + 18.0 * uTool.z,
  };
  const flangeEnd = {
    x: pose.headCorner.x + Math.min(61.3, cfg.toolOffsetZ) * uTool.x,
    y: pose.headCorner.y + Math.min(61.3, cfg.toolOffsetZ) * uTool.y,
    z: pose.headCorner.z + Math.min(61.3, cfg.toolOffsetZ) * uTool.z,
  };

  const upperArmCap = { p0: pose.shoulderHub, p1: pose.elbowUpper, r: 30.8, id: 'j2_upper_arm', name: 'J2 2" PVC Bicep' };
  const forearmBaseCap = { p0: pose.elbow, p1: pose.j4Collar, r: 30.5, id: 'j3_forearm_base', name: 'J3 Elbow Hub' };
  const forearmRollCap = { p0: pose.j4Collar, p1: pose.forearmEnd, r: 30.5, id: 'j4_forearm_roll', name: 'J4 2" PVC Forearm' };
  const headPodCap = { p0: pose.wrist, p1: pose.headCorner, r: 31.0, id: 'j5_head_pod', name: 'J5 Head Pod' };
  const toolFlangeCap = { p0: toolStart, p1: flangeEnd, r: 29.5, id: 'j6_tool_flange', name: 'J6 Tool Flange' };
  const penStickoutCap = cfg.toolOffsetZ > 62.0
    ? { p0: flangeEnd, p1: pose.tip, r: 6.0, id: 'j6_tool_flange', name: 'Tool/Pen Tip' }
    : null;
  const aiCamSphere = { p0: pose.camera, p1: pose.camera, r: 13.0, id: 'j6_tool_flange', name: 'Wrist AI Camera' };

  // 2. Arm Capsules + AI Camera vs Moving Dual-Board Base Enclosure & Corner Pads (shifted with J7 Rail Carriage!)
  const shiftBox = (box) => ({
    minX: box.minX + (shift.x || 0),
    maxX: box.maxX + (shift.x || 0),
    minY: box.minY + (shift.y || 0),
    maxY: box.maxY + (shift.y || 0),
    minZ: box.minZ,
    maxZ: box.maxZ,
  });
  const shiftedEncBox = shiftBox(BASE_STATIC_OBSTACLES.enclosureBox);
  const shiftedPadsBox = shiftBox(BASE_STATIC_OBSTACLES.padsBox);

  const baseCandidates = [upperArmCap, forearmBaseCap, forearmRollCap, headPodCap, toolFlangeCap, aiCamSphere];
  if (penStickoutCap) baseCandidates.push(penStickoutCap);

  for (const cap of baseCandidates) {
    const dEnc = signedDistSegmentToAABB(cap.p0, cap.p1, shiftedEncBox) - (cap.r + safetyMarginMm);
    recordCheck(
      dEnc,
      'base_enclosure',
      `${cap.name} ↔ Base Enclosure`,
      `${cap.name} hits Dual-Board Base Enclosure`,
      [cap.id, 'base_static']
    );

    const dPads = signedDistSegmentToAABB(cap.p0, cap.p1, shiftedPadsBox) - (cap.r + safetyMarginMm * 0.5);
    recordCheck(
      dPads,
      'base_pads',
      `${cap.name} ↔ Base Bolt Pads`,
      `${cap.name} hits Base Corner Mounting Pads (Z≤14.5mm)`,
      [cap.id, 'base_static']
    );
  }

  // 3. Non-Adjacent 3D Link Self-Collisions (Shoulder Pod, Upper Arm, Forearm vs Head, Tool & AI Camera)
  const shBarrelCap = { p0: pose.shBarrelLeft, p1: pose.shBarrelRight, r: 34.5, id: 'j1_shoulder', name: 'J1/J2 Shoulder Pod' };
  const shTrunkCap = { p0: pose.shPodBot, p1: pose.shPodTop, r: 30.5, id: 'j1_shoulder', name: 'J1/J2 Shoulder Trunk' };

  const selfPairs = [
    [headPodCap, shBarrelCap],
    [headPodCap, shTrunkCap],
    [toolFlangeCap, shBarrelCap],
    [toolFlangeCap, shTrunkCap],
    [aiCamSphere, shBarrelCap],
    [aiCamSphere, shTrunkCap],
    [forearmRollCap, shTrunkCap],
    [headPodCap, upperArmCap],
    [toolFlangeCap, upperArmCap],
    [aiCamSphere, upperArmCap],
    [aiCamSphere, forearmBaseCap],
    [aiCamSphere, forearmRollCap],
    [toolFlangeCap, forearmBaseCap],
  ];
  if (penStickoutCap) {
    selfPairs.push(
      [penStickoutCap, shBarrelCap],
      [penStickoutCap, upperArmCap],
      [penStickoutCap, forearmBaseCap],
      [penStickoutCap, forearmRollCap]
    );
  }

  for (const [A, B] of selfPairs) {
    const rawDist = distSegmentToSegment3D(A.p0, A.p1, B.p0, B.p1);
    const clearance = rawDist - (A.r + B.r + safetyMarginMm * 0.6);
    recordCheck(
      clearance,
      'self_collision',
      `${A.name} ↔ ${B.name}`,
      `Self-collision: ${A.name} hits ${B.name}`,
      [A.id, B.id]
    );
  }

  // 4. Desk Floor (Z = 0) & Vertical Wall Plane (Y = gcodeOrigin.y) Guards
  // Allow intentional Pen/TCP tip touching Z = 0 on Desk (down to -0.6mm tolerance), while protecting all bodies & AI Camera!
  recordCheck(
    pose.tip.z + 0.6,
    'desk_tip',
    'Tool Tip ↔ Desk Z=0',
    `TCP Tip (${pose.tip.z.toFixed(1)}mm) penetrates below Desk Z=0 plane`,
    ['j6_tool_flange']
  );

  // Cylinder rim projection of Ø63mm Part 21 Tool Flange onto Z=0 plane: R * sqrt(1 - uTool.z^2)
  const sinTiltFromVertical = Math.sqrt(Math.max(0, 1 - uTool.z * uTool.z));
  const flangeRimMinZ = flangeEnd.z - 31.0 * sinTiltFromVertical;
  recordCheck(
    flangeRimMinZ - Math.min(1.0, safetyMarginMm * 0.3),
    'desk_flange_rim',
    'J6 Flange Rim ↔ Desk Z=0',
    `Tilted J6 Tool Flange rim dips below Desk Z=0 (${flangeRimMinZ.toFixed(1)}mm)`,
    ['j6_tool_flange']
  );

  // Under-slung J6 AI USB Camera Desk Guard (oriented 21x18mm box: 10.5mm along uTool, 9.5mm radial)
  const camHalfZ = 10.5 * Math.abs(uTool.z) + 9.5 * sinTiltFromVertical;
  const camBottomZ = pose.camera.z - camHalfZ;
  recordCheck(
    camBottomZ - Math.min(0.8, safetyMarginMm * 0.25),
    'desk_camera',
    'AI USB Camera ↔ Desk Z=0',
    `Under-slung Wrist AI Camera hits Desk Z=0 (rotate J6 Tool toward 180° or raise Z)`,
    ['j6_tool_flange']
  );

  const bodyDeskChecks = [
    { pt: pose.wrist,      r: 31.5, id: 'j5_head_pod',     name: 'J5 Head Pod' },
    { pt: pose.headCorner, r: 31.0, id: 'j5_head_pod',     name: 'J5 Head Corner' },
    { pt: pose.forearmEnd, r: 28.5, id: 'j4_forearm_roll', name: 'J4 Forearm' },
    { pt: pose.j4Collar,   r: 30.0, id: 'j3_forearm_base', name: 'J3/J4 Forearm' },
    { pt: pose.elbow,      r: 32.5, id: 'j3_forearm_base', name: 'J3 Elbow Hub' },
    { pt: pose.elbowUpper, r: 33.5, id: 'j2_upper_arm',    name: 'J2 Upper Arm' },
  ];
  for (const chk of bodyDeskChecks) {
    const clr = chk.pt.z - (chk.r + safetyMarginMm);
    recordCheck(
      clr,
      'desk_body',
      `${chk.name} ↔ Desk Z=0`,
      `${chk.name} body crashes into Desk Z=0`,
      [chk.id]
    );
  }

  // Vertical Wall Guard when Wall Y-Plane Mode is active
  if (drawSurface === 'wall') {
    const wallY = Number.isFinite(gcodeOrigin.y) ? gcodeOrigin.y : 295;
    // Also guard against Front/Back Y-Rail driving the Base Enclosure itself into the Wall!
    recordCheck(
      (wallY - safetyMarginMm) - shiftedPadsBox.maxY,
      'wall_base_rail',
      `Base Carriage ↔ Wall Y=${Math.round(wallY)}`,
      `J7 Y-Rail pushes Base Mounting Pads into Wall Y=${wallY}mm`,
      ['base_static']
    );
    recordCheck(
      (wallY + 0.8) - pose.tip.y,
      'wall_tip',
      `Tool Tip ↔ Wall Y=${Math.round(wallY)}`,
      `TCP Tip (Y=${pose.tip.y.toFixed(1)}mm) pushes past Wall plane Y=${wallY}mm`,
      ['j6_tool_flange']
    );

    const sinTiltFromWallNormal = Math.sqrt(Math.max(0, 1 - uTool.y * uTool.y));
    const flangeRimMaxY = flangeEnd.y + 31.0 * sinTiltFromWallNormal;
    recordCheck(
      (wallY + 0.8) - flangeRimMaxY,
      'wall_flange_rim',
      `J6 Flange Rim ↔ Wall Y=${Math.round(wallY)}`,
      `Tilted J6 Tool Flange rim hits Wall Y=${wallY}mm`,
      ['j6_tool_flange']
    );

    const camHalfY = 10.5 * Math.abs(uTool.y) + 9.5 * sinTiltFromWallNormal;
    recordCheck(
      (wallY + 0.6) - (pose.camera.y + camHalfY),
      'wall_camera',
      `AI USB Camera ↔ Wall Y=${Math.round(wallY)}`,
      `Wrist AI Camera hits Wall plane Y=${wallY}mm`,
      ['j6_tool_flange']
    );

    for (const chk of bodyDeskChecks) {
      const clr = (wallY - safetyMarginMm) - (chk.pt.y + chk.r);
      recordCheck(
        clr,
        'wall_body',
        `${chk.name} ↔ Wall Y=${Math.round(wallY)}`,
        `${chk.name} crashes into Wall plane Y=${wallY}mm`,
        [chk.id]
      );
    }
  }

  if (hits.length > 0) {
    hits.sort((a, b) => a.clearance - b.clearance);
    const worst = hits[0];
    return {
      safe: false,
      severity: 'collision',
      code: worst.code,
      pairLabel: worst.pairLabel,
      reason: worst.reason,
      collidingLinks: Array.from(linkSet),
      minClearanceMm: +worst.clearance.toFixed(1),
      cameraWorld: pose.camera,
    };
  }

  const cleanClr = Number.isFinite(minClearance) ? +minClearance.toFixed(1) : 99.0;
  return {
    safe: true,
    severity: cleanClr < 8.0 ? 'warn' : 'ok',
    code: 'clear',
    pairLabel: 'CLEAR',
    reason: `All 6 axes clear (+${cleanClr.toFixed(1)} mm min clearance)`,
    collidingLinks: [],
    minClearanceMm: cleanClr,
    cameraWorld: pose.camera,
  };
}

/**
 * Trajectory Lookahead Sweeper:
 *   Interpolates joint space every ~3° from `fromJoints` to `toJoints` (accepts inverted board joints or raw joints via env.areRawJoints)
 *   so rapid G0 moves or large slider jumps cannot swing THROUGH the Dual-Board Base Enclosure between two safe endpoints!
 */
export function sweepTrajectoryCollision(fromJoints, toJoints, cfg, env = {}) {
  if (!fromJoints || cfg.mode === 'scara') {
    const endCheck = evaluatePoseCollision(toJoints, cfg, env);
    return {
      safe: endCheck.safe,
      collision: endCheck,
      blockedAtT: endCheck.safe ? 1 : 0,
      lastSafeJoints: endCheck.safe ? toJoints : (fromJoints || toJoints),
    };
  }

  const axes = ['x', 'y', 'z', 'e', 'j5', 'j6', 'j7'];
  let maxDelta = 0;
  for (const k of axes) {
    const weight = k === 'j7' ? 0.35 : 1.0; // ~8.5mm rail step == ~3 deg joint step
    const d = Math.abs((toJoints[k] || 0) - (fromJoints[k] || 0)) * weight;
    if (d > maxDelta) maxDelta = d;
  }

  const steps = Math.max(1, Math.min(80, Math.ceil(maxDelta / 3.0)));
  let lastSafe = fromJoints;

  for (let s = 1; s <= steps; s++) {
    const t = s / steps;
    const interp = {};
    for (const k of axes) {
      const a = fromJoints[k] || 0;
      const b = toJoints[k] || 0;
      interp[k] = +(a + (b - a) * t).toFixed(3);
    }
    const check = evaluatePoseCollision(interp, cfg, env);
    if (!check.safe) {
      return {
        safe: false,
        collision: check,
        blockedAtT: t,
        lastSafeJoints: lastSafe,
      };
    }
    lastSafe = interp;
  }

  const finalCheck = evaluatePoseCollision(toJoints, cfg, env);
  return {
    safe: finalCheck.safe,
    collision: finalCheck,
    blockedAtT: 1,
    lastSafeJoints: toJoints,
  };
}
