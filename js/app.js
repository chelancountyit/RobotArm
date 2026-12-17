/**
 * app.js
 * Main Coordinator for 6-Axis Tubular Cobot Studio (Dual Creality V4.2.7 + 22 Printable STLs + AI Vision)
 */

import {
  DEFAULT_ARM_CONFIG,
  SENSORLESS_HARD_STOPS,
  clampCartesianToWorkspace,
  computePvc2InCutLengths,
  computeStepsPerUnit,
  evaluatePoseCollision,
  forwardKinematics,
  formatBoard2Gcode,
  formatJointGcode,
  inverseKinematics,
  railOffsetToBoard2Z,
  sweepTrajectoryCollision,
} from './kinematics.js?v=pvc2in_v28';
import { SkrSerialController } from './serial.js?v=exploded3d_v31';
import { StepperDiagnosticsParser } from './stepperDiagnostics.js?v=wall_v7';
import { JoystickController } from './joystick.js?v=wall_v7';
import { ArmVisualizer } from './visualizer.js?v=exploded3d_v31';
import { SAMPLE_GCODE_PATTERNS, parseCartesianGcode } from './gcode.js?v=full_reach_v26';
import { getBoardProfile } from './boards.js?v=optionb_hybrid_v27';
import { PRINTABLE_BASE_SHOULDER_PARTS, StlCadViewer } from './stlViewer.js?v=j2_beltlock_v32';

// Application State (6-DOF Cartesian + Orientation + 7th-Axis Rail + 2" PVC Links)
const cfg = structuredClone(DEFAULT_ARM_CONFIG);
if (!localStorage.getItem('arm_option_b_migrated')) {
  localStorage.setItem('arm_board_id', 'hybrid_creality_skr_v3');
  localStorage.setItem('arm_option_b_migrated', '1');
}
const savedBoard = localStorage.getItem('arm_board_id');
let activeBoard = getBoardProfile(savedBoard || 'hybrid_creality_skr_v3');

function isOptionBHybrid() {
  return activeBoard?.axisRouting === 'option_b_hybrid';
}

function getUartSerial() {
  return activeBoard?.uartBoardNum === 2 ? serial2 : serial1;
}

let target = { x: 0, y: 320, z: 35, pitch: -90, roll: 0, wrist: 180 };
let currentIk = inverseKinematics(target, cfg);
let gripperAngle = 45;
let jogSpace = 'cartesian'; // 'cartesian' | 'joints' | 'wrist'
let drawSurface = 'desk';   // 'desk' (XY @ Z=0, Pitch -90°) | 'wall' (Y-Plane, X & Z-Lane, Pitch 0°)
let gcodeOrigin = { x: 0, y: 320, z: 0 };

let collisionGuardEnabled = true;
let safetyMarginMm = 3.0;
let currentCollision = evaluatePoseCollision(currentIk, cfg, { drawSurface, gcodeOrigin, safetyMarginMm });
let blockedAttemptIk = null;

let lastSerialJogSent = 0;
let lastGripperSent = 0;
let jobAbortFlag = false;
let jobRunning = false;
let activeBannerBoard = 1;
let activeCamStream = null;

const $ = (id) => document.getElementById(id);

function appendConsoleLog(tag, { type, text, time }) {
  const box = $('consoleLog');
  if (!box) return;
  const row = document.createElement('div');
  row.className = `log-line ${type}`;
  const prefix = type === 'tx' ? '>>' : type === 'rx' ? '<<' : '--';
  row.textContent = `[${time}] [${tag}] ${prefix} ${text}`;
  box.appendChild(row);
  while (box.children.length > 400) {
    box.removeChild(box.firstChild);
  }
  box.scrollTop = box.scrollHeight;
}

// Stepper Diagnostics Parser (for UART boards: Board #2 SKR Mini E3 V3 in Option B, or Board #1 in single-SKR mode)
const stepperDiag = new StepperDiagnosticsParser({
  onUpdate: ({ axes, summary, lastCheckedAt }) => {
    const capMap = { x: 'X', y: 'Y', z: 'Z', e: 'E' };
    const optBChipMap = { x: 'Z', y: 'E', z: 'J5', e: 'J6' };
    for (const key of ['x', 'y', 'z', 'e']) {
      const cap = capMap[key];
      const chipCap = isOptionBHybrid() ? optBChipMap[key] : cap;
      const st = axes[key];
      const tagEl = $(`motorTag${chipCap}`);
      const txtEl = $(`motorTxt${chipCap}`);
      if (tagEl && txtEl) {
        tagEl.className = `motor-state-tag st-${st.status}`;
        tagEl.title = st.detail;
        txtEl.textContent = st.badge;
      }
      const uartCell = $(`diagUart${cap}`);
      const coilCell = $(`diagCoil${cap}`);
      const maCell = $(`diagMa${cap}`);
      if (uartCell) uartCell.textContent = st.uartOk === true ? 'OK' : (st.uartOk === false ? 'OFF' : '--');
      if (coilCell) coilCell.textContent = st.status === 'motor_ok' ? 'OK' : st.status;
      if (maCell) maCell.textContent = st.setCurrentMa ? `${st.setCurrentMa} mA` : '--';
    }
    const sumEl = $('stepperDiagSummary');
    if (sumEl) {
      sumEl.className = `stepper-diag-summary lvl-${summary.level}`;
      sumEl.textContent = summary.text;
    }
    if (lastCheckedAt && $('diagLastChecked')) {
      $('diagLastChecked').textContent = `Checked ${lastCheckedAt}`;
    }
  }
});

function updateConnectionStepsUi(state, step) {
  const steps = [$('cstep1'), $('cstep2'), $('cstep3'), $('cstep4')];
  steps.forEach((el, idx) => {
    if (!el) return;
    const num = idx + 1;
    el.className = 'conn-step';
    if (state === 'online') {
      el.classList.add('done');
    } else if (state === 'no_response') {
      if (num < 3) el.classList.add('done');
      else if (num === 3) el.classList.add('warn');
    } else if (state === 'error' || state === 'cancelled') {
      if (num < step) el.classList.add('done');
      else if (num === step) el.classList.add(state === 'cancelled' ? 'warn' : 'fail');
    } else if (step > 0) {
      if (num < step) el.classList.add('done');
      else if (num === step) el.classList.add('active');
    }
  });
}

function getBoardRoleLabel(boardNum) {
  if (boardNum === 1) {
    return activeBoard?.b1RoleLabel || (activeBoard?.isDualBoard ? 'Board #1 (J1–J4)' : activeBoard?.shortName || 'Board #1');
  }
  return activeBoard?.b2RoleLabel || 'Board #2 (J5–J7)';
}

function makeBoardStatusHandler(boardNum) {
  return ({ state = 'disconnected', step = 0, baudRate, altBaud, firmwareName, message }) => {
    const isB1 = boardNum === 1;
    const led = $(isB1 ? 'serialLed' : 'serial2Led');
    const txt = $(isB1 ? 'serialStatusText' : 'serial2StatusText');
    const btn = $(isB1 ? 'btnConnect' : 'btnConnect2');
    const tag = isB1 ? 'B1' : 'B2';
    const roleLbl = getBoardRoleLabel(boardNum);

    activeBannerBoard = boardNum;
    const banner = $('connProgressBanner');
    const bannerMsg = $('connBannerMsg');
    const btnAutoScan = $('btnAutoScanBaud');
    const btnSwitchBaud = $('btnSwitchBaud');
    const btnPing = $('btnPingM115');

    led.className = 'led';
    btnAutoScan.style.display = 'none';
    btnSwitchBaud.style.display = 'none';
    btnPing.style.display = 'none';

    updateConnectionStepsUi(state, step);

    if (state === 'selecting' || state === 'opening' || state === 'handshaking') {
      led.classList.add('connecting');
      const label = state === 'selecting'
        ? `${tag}: Selecting Port...`
        : state === 'opening'
          ? `${tag}: Opening @ ${baudRate}...`
          : `${tag}: Handshaking...`;
      txt.textContent = label;
      btn.textContent = state === 'handshaking' ? `Cancel ${tag}` : 'Connecting...';
      btn.disabled = (state === 'selecting' || state === 'opening');
      banner.className = 'conn-progress-banner visible state-connecting';
      bannerMsg.textContent = `[${roleLbl}] ${message || label}`;
      if (state === 'handshaking') btnPing.style.display = 'inline-block';
    } else if (state === 'online') {
      led.classList.add('online');
      txt.textContent = firmwareName ? `${tag}: Online (${firmwareName})` : `${tag}: Online (${baudRate})`;
      btn.textContent = `Disconnect ${tag}`;
      btn.disabled = false;
      banner.className = 'conn-progress-banner visible state-online';
      bannerMsg.textContent = `[${roleLbl}] Connected @ ${baudRate} baud — Auto-sending M302 S0 & M92 calibration!`;
      autoInitConnectedBoard(boardNum);
    } else if (state === 'no_response') {
      led.classList.add('warning');
      txt.textContent = `${tag}: No Reply (${baudRate})`;
      btn.textContent = `Disconnect ${tag}`;
      btn.disabled = false;
      banner.className = 'conn-progress-banner visible state-warning';
      bannerMsg.textContent = `[${roleLbl}] ${message}`;
      const suggestedBaud = altBaud || (Number(baudRate) === 115200 ? 250000 : 115200);
      btnSwitchBaud.textContent = `Try ${suggestedBaud} Baud`;
      btnSwitchBaud.dataset.altBaud = String(suggestedBaud);
      btnAutoScan.style.display = 'inline-block';
      btnSwitchBaud.style.display = 'inline-block';
      btnPing.style.display = 'inline-block';
    } else if (state === 'error' || state === 'cancelled') {
      led.classList.add(state === 'error' ? 'error' : 'warning');
      txt.textContent = `${tag}: Sim Mode`;
      btn.textContent = `Connect ${roleLbl}`;
      btn.disabled = false;
      banner.className = `conn-progress-banner visible ${state === 'cancelled' ? 'state-warning' : 'state-error'}`;
      bannerMsg.textContent = `[${roleLbl}] ${message || 'Connection cancelled.'}`;
    } else {
      txt.textContent = `${tag}: Sim Mode`;
      btn.textContent = `Connect ${roleLbl}`;
      btn.disabled = false;
      banner.classList.remove('visible');
      if (boardNum === (activeBoard?.uartBoardNum || 1)) stepperDiag.reset();
    }
  };
}

// Dual Web Serial Controllers:
//   - Option B Hybrid: B1 = Creality V4.2.7 (J1, J2, J7 Rail + 3 Base Switches), B2 = SKR Mini E3 V3.0 (J3–J6 TMC2209 Sensorless + Claw)
//   - Dual Creality:   B1 = Creality #1 (J1–J4), B2 = Creality #2 (J5, J6, J7 Rail + Claw)
const serial1 = new SkrSerialController({
  onStatusChange: makeBoardStatusHandler(1),
  onRawLine: (rawLine) => {
    if ((activeBoard?.uartBoardNum || 1) === 1) stepperDiag.feedRawLine(rawLine);
  },
  onLog: (entry) => appendConsoleLog('B1', entry),
  onFirmwareInfo: () => {},
});

const serial2 = new SkrSerialController({
  onStatusChange: makeBoardStatusHandler(2),
  onRawLine: (rawLine) => {
    if (activeBoard?.uartBoardNum === 2) stepperDiag.feedRawLine(rawLine);
  },
  onLog: (entry) => appendConsoleLog('B2', entry),
  onFirmwareInfo: () => {},
});

function getSensorlessSettings() {
  const baseMa = Math.max(250, Math.min(1200, parseInt($('cfgMotorMa')?.value || '580', 10)));
  const j3Ma = Math.min(1100, Math.round(baseMa * 1.35)); // 42-40 Elbow motor (~780-800 mA)
  const j4Ma = Math.max(350, Math.round(baseMa * 0.95));  // 42-34 Forearm Roll (~550 mA)
  const j5Ma = baseMa;                                    // 42-34 Wrist Pitch (~580 mA)
  const j6Ma = Math.max(320, Math.round(baseMa * 0.90));  // 42-34 Tool Flange (~520 mA)
  const sgJ3 = Math.max(0, Math.min(255, parseInt($('cfgSgJ3')?.value || '75', 10)));
  const sgJ4 = Math.max(0, Math.min(255, parseInt($('cfgSgJ4')?.value || '70', 10)));
  const sgJ5 = Math.max(0, Math.min(255, parseInt($('cfgSgJ5')?.value || '70', 10)));
  return { baseMa, j3Ma, j4Ma, j5Ma, j6Ma, sgJ3, sgJ4, sgJ5 };
}

function applyAntiStallMotionLimits(boardNum) {
  if (isOptionBHybrid()) {
    if (boardNum === 1 && serial1.connected) {
      // Board #1 Creality 4.2.7 (TMC2225 StealthChop): X=J1 (30:1, 266.67 steps/deg), Y=J2 (60:1, 533.33 steps/deg), Z=J7 Rail (80 steps/mm)
      // Stock Ender-3 M205 Y10 + M201 Y500 + F2400 demands an instant 100 RPM jump & 400 RPM StealthChop stall ("burrr") on 60:1 J2!
      // Cap J2 to 16 deg/s (960 deg/min = 160 RPM peak torque), 45 deg/s^2 accel, and 0.50 deg/s (5 RPM) jerk.
      serial1.send('M211 S0');
      serial1.send('M203 X32.00 Y16.00 Z120.00 E60.00');
      serial1.send('M201 X90 Y45 Z500 E200');
      serial1.send('M204 P60 R60 T60');
      serial1.send('M205 X1.00 Y0.50 Z5.00 E2.00');
    } else if (boardNum === 2 && serial2.connected) {
      // Board #2 SKR Mini E3 V3.0 (TMC2209): X=J3, Y=J4, Z=J5, E=J6 (all 3:1 belts, 26.67 steps/deg)
      serial2.send('M211 S0');
      serial2.send('M203 X90.00 Y90.00 Z90.00 E90.00');
      serial2.send('M201 X300 Y300 Z300 E300');
      serial2.send('M204 P220 R220 T220');
      serial2.send('M205 X3.00 Y3.00 Z3.00 E3.00');
    }
    return;
  }

  if (boardNum === 1 && serial1.connected) {
    // Standard Board #1: X=J1 (30:1), Y=J2 (60:1), Z=J3 (3:1), E=J4 (3:1)
    serial1.send('M211 S0');
    serial1.send('M203 X32.00 Y16.00 Z90.00 E90.00');
    serial1.send('M201 X90 Y45 Z300 E300');
    serial1.send('M204 P60 R60 T60');
    serial1.send('M205 X1.00 Y0.50 Z3.00 E3.00');
  } else if (boardNum === 2 && serial2.connected) {
    // Standard Board #2: X=J5 (3:1), Y=J6 (3:1), Z=J7 Rail
    serial2.send('M211 S0');
    serial2.send('M203 X90.00 Y90.00 Z120.00 E60.00');
    serial2.send('M201 X300 Y300 Z500 E200');
    serial2.send('M204 P220 R220 T220');
    serial2.send('M205 X3.00 Y3.00 Z5.00 E2.00');
  }
}

function autoInitConnectedBoard(boardNum) {
  const steps = computeStepsPerUnit(cfg);
  if (isOptionBHybrid()) {
    if (boardNum === 1 && serial1.connected) {
      serial1.send('G90');
      serial1.send(`M92 X${steps.x} Y${steps.y} Z${steps.j7}`);
      applyAntiStallMotionLimits(1);
      serial1.log('sys', `Board #1 (Creality 4.2.7 Base) initialized: G90, M211 S0, M92 X${steps.x} (J1) Y${steps.y} (J2) Z${steps.j7} (J7) + J2 60:1 Anti-Stall Limits (M203 Y16, M201 Y45, M204 T60, M205 Y0.50)`);
    } else if (boardNum === 2 && serial2.connected) {
      const tmc = getSensorlessSettings();
      serial2.send('M302 S0');
      serial2.send('G90');
      serial2.send(`M92 X${steps.z} Y${steps.e} Z${steps.j5} E${steps.j6}`);
      applyAntiStallMotionLimits(2);
      serial2.send(`M906 X${tmc.j3Ma} Y${tmc.j4Ma} Z${tmc.j5Ma} E${tmc.j6Ma}`);
      serial2.send(`M914 X${tmc.sgJ3} Y${tmc.sgJ4} Z${tmc.sgJ5}`);
      serial2.log('sys', `Board #2 (SKR Mini E3 V3 Upper Sensorless) initialized: M302 S0, M211 S0, M92 X${steps.z} Y${steps.e} Z${steps.j5} E${steps.j6}, M906 X${tmc.j3Ma} Y${tmc.j4Ma} Z${tmc.j5Ma} E${tmc.j6Ma}, M914 X${tmc.sgJ3} Y${tmc.sgJ4} Z${tmc.sgJ5}`);
    }
    return;
  }

  if (boardNum === 1 && serial1.connected) {
    serial1.send('M302 S0');
    serial1.send('G90');
    serial1.send(`M92 X${steps.x} Y${steps.y} Z${steps.z} E${steps.e}`);
    applyAntiStallMotionLimits(1);
    if (activeBoard?.hasUartDrivers) {
      const ma = Math.max(250, Math.min(1200, parseInt($('cfgMotorMa')?.value || '650', 10)));
      serial1.send(`M906 X${ma} Y${ma} Z${ma} E${ma}`);
    }
    serial1.log('sys', `Board #1 initialized: M302 S0, M211 S0, M92 X${steps.x} Y${steps.y} Z${steps.z} E${steps.e} + J2 60:1 Anti-Stall Limits (M203 Y16, M205 Y0.50)`);
  } else if (boardNum === 2 && serial2.connected) {
    serial2.send('M302 S0');
    serial2.send('G90');
    serial2.send(`M92 X${steps.j5} Y${steps.j6} Z${steps.j7}`);
    applyAntiStallMotionLimits(2);
    serial2.log('sys', `Board #2 initialized: M302 S0, M211 S0, M92 X${steps.j5} (J5) Y${steps.j6} (J6) Z${steps.j7} (J7 Ender-3 Rail)`);
  }
}

// 2. Dual-View 6-Axis Visualizer (Supports Ground XY, Side Y/Z, & Wall X/Z Easel!)
const visualizer = new ArmVisualizer($('armCanvas'), {
  onCanvasTarget: ({ zone, x, y, z, dz, wheelDelta, penDraw, moveOriginOnly }) => {
    if (jobRunning) return;
    if (moveOriginOnly) {
      if (typeof x === 'number' && $('gcodeOriginX')) $('gcodeOriginX').value = String(Math.round(x));
      if (drawSurface === 'wall') {
        if (typeof z === 'number' && $('gcodeOriginZ')) $('gcodeOriginZ').value = String(Math.round(z));
        if (typeof y === 'number' && zone === 'top' && $('gcodeOriginY')) $('gcodeOriginY').value = String(Math.round(y));
      } else if (typeof y === 'number' && $('gcodeOriginY')) {
        $('gcodeOriginY').value = String(Math.round(y));
      }
      updateGcodePreview();
      return;
    }
    const next = { ...target };
    if (typeof x === 'number') next.x = x;
    if (typeof y === 'number') next.y = y;
    if (typeof z === 'number') next.z = z;
    if (typeof dz === 'number') next.z += dz;
    if (typeof wheelDelta === 'number') {
      next.z += wheelDelta;
    }
    if (drawSurface === 'wall') {
      if (zone === 'easel') {
        next.pitch = 0;
        next.y = penDraw ? gcodeOrigin.y : Math.min(next.y, gcodeOrigin.y);
      } else if (penDraw) {
        next.y = gcodeOrigin.y;
        next.pitch = 0;
      }
    } else if (penDraw) {
      next.z = 0;
      next.pitch = -90;
    }
    moveCartesian(next, { realtime: true, feedrate: 2800 });
  }
});

function isPenTouchingSurface(t) {
  return drawSurface === 'wall'
    ? t.y >= (gcodeOrigin.y - 1.2)
    : t.z <= 1.0;
}

// 3. Stream 7-Axis Motion Simultaneously Across Board #1 & Board #2 (Option B Hybrid OR Dual Creality!)
function streamDualBoards(joints, { realtime = false, feedrate = 2400 } = {}) {
  if (!$('chkStreamLive').checked) return;
  const routing = activeBoard?.axisRouting || 'dual_standard';
  const g1 = formatJointGcode(joints, feedrate, cfg, routing);
  const g2 = formatBoard2Gcode(joints, feedrate, cfg, routing);

  if (realtime) {
    const now = performance.now();
    if (now - lastSerialJogSent >= 45) {
      if (serial1.connected) serial1.sendRealtimeMove(g1);
      if (serial2.connected) serial2.sendRealtimeMove(g2);
      lastSerialJogSent = now;
    }
  } else {
    if (serial1.connected) serial1.send(g1);
    if (serial2.connected) serial2.send(g2);
  }
}

function getCollisionEnv(extra = {}) {
  return {
    drawSurface,
    gcodeOrigin,
    safetyMarginMm,
    ...extra,
  };
}

function updateCollisionBadgesUi(collision = currentCollision, wasBlocked = false) {
  const pill = $('collisionStatusBadge');
  const ikBadge = $('ikValidBadge');
  if (!collision) return;

  if (!collision.safe) {
    if (pill) {
      pill.textContent = `${wasBlocked ? 'BLOCKED' : 'COLLISION'}: ${collision.pairLabel}`;
      pill.title = collision.reason;
      pill.style.background = 'rgba(239, 68, 68, 0.20)';
      pill.style.borderColor = 'rgba(248, 113, 113, 0.72)';
      pill.style.color = '#fca5a5';
    }
    if (ikBadge) {
      ikBadge.textContent = wasBlocked ? 'COLLISION BLOCKED' : 'COLLISION WARN';
      ikBadge.style.color = 'var(--danger)';
    }
  } else if (collision.severity === 'warn') {
    if (pill) {
      pill.textContent = `NEAR (+${collision.minClearanceMm.toFixed(1)} mm)`;
      pill.title = collision.reason;
      pill.style.background = 'rgba(245, 158, 11, 0.18)';
      pill.style.borderColor = 'rgba(251, 191, 36, 0.65)';
      pill.style.color = '#fde047';
    }
    if (ikBadge) {
      ikBadge.textContent = cfg.mode === 'scara' ? 'SCARA IK OK' : '6-AXIS IK OK';
      ikBadge.style.color = 'var(--green)';
    }
  } else {
    if (pill) {
      pill.textContent = `CLEAR (+${collision.minClearanceMm.toFixed(1)} mm)`;
      pill.title = collision.reason;
      pill.style.background = 'rgba(34, 197, 94, 0.16)';
      pill.style.borderColor = 'rgba(34, 197, 94, 0.48)';
      pill.style.color = '#4ade80';
    }
    if (ikBadge) {
      ikBadge.textContent = cfg.mode === 'scara' ? 'SCARA IK OK' : '6-AXIS IK OK';
      ikBadge.style.color = 'var(--green)';
    }
  }
}

function applySafeJointSnapshot(safeJoints, { realtime = false, feedrate = 2400 } = {}) {
  if (Number.isFinite(safeJoints?.j7) && cfg.rail7) {
    cfg.rail7.offsetMm = safeJoints.j7;
  }
  const fk = forwardKinematics(safeJoints, cfg);
  target = {
    x: fk.cartesian.x,
    y: fk.cartesian.y,
    z: fk.cartesian.z,
    pitch: fk.cartesian.pitch,
    roll: fk.cartesian.roll,
    wrist: fk.cartesian.wrist,
    j7: fk.cartesian.j7 ?? cfg.rail7?.offsetMm ?? 0,
  };
  currentIk = {
    valid: true,
    mode: cfg.mode,
    joints: safeJoints,
    rawJoints: fk.rawJoints || safeJoints,
    pose: fk.pose,
  };
  streamDualBoards(currentIk.joints, { realtime, feedrate });
}

function jointsDiffer(a, b) {
  if (!a || !b) return false;
  for (const k of ['x', 'y', 'z', 'e', 'j5', 'j6', 'j7']) {
    if (Math.abs((a[k] || 0) - (b[k] || 0)) > 0.05) return true;
  }
  return false;
}

function moveCartesian(nextTarget, { realtime = false, feedrate = 2400, skipSweep = false, lockJ7 = false } = {}) {
  const candidateTarget = { ...nextTarget };
  if (!lockJ7 && cfg.rail7?.enabled && cfg.rail7?.autoTrack) {
    delete candidateTarget.j7;
  }
  const clamped = clampCartesianToWorkspace(candidateTarget, cfg, drawSurface);
  const solved = inverseKinematics(clamped, cfg);
  if (!solved.valid) {
    $('ikValidBadge').textContent = 'REACH LIMIT';
    $('ikValidBadge').style.color = 'var(--orange)';
    return false;
  }

  const env = getCollisionEnv();
  const sweep = skipSweep
    ? (() => {
        const c = evaluatePoseCollision(solved, cfg, env);
        return { safe: c.safe, collision: c, lastSafeJoints: c.safe ? solved.joints : currentIk?.joints };
      })()
    : sweepTrajectoryCollision(currentIk?.joints, solved.joints, cfg, env);

  if (!sweep.safe && collisionGuardEnabled) {
    if (sweep.lastSafeJoints && jointsDiffer(currentIk?.joints, sweep.lastSafeJoints)) {
      applySafeJointSnapshot(sweep.lastSafeJoints, { realtime, feedrate });
    }
    currentCollision = sweep.collision;
    blockedAttemptIk = solved;
    refreshUiReadouts(feedrate);
    updateCollisionBadgesUi(currentCollision, true);
    return false;
  }

  blockedAttemptIk = null;
  currentCollision = sweep.collision;
  if (cfg.rail7 && Number.isFinite(solved.joints.j7)) {
    cfg.rail7.offsetMm = solved.joints.j7;
  }
  target = clamped;
  currentIk = solved;

  visualizer.addInkPoint(target.x, target.y, target.z, isPenTouchingSurface(target));
  refreshUiReadouts(feedrate);
  updateCollisionBadgesUi(currentCollision, false);
  if (sweep.safe) {
    streamDualBoards(currentIk.joints, { realtime, feedrate });
  }
  return sweep.safe;
}

function moveDirectJoints(nextJoints, { realtime = false, feedrate = 2200 } = {}) {
  const halfT = (cfg.rail7?.travelMm || 235) * 0.5;
  const rawJ7 = nextJoints.j7 ?? cfg.rail7?.offsetMm ?? 0;
  const clampedJ7 = Math.max(-halfT, Math.min(halfT, rawJ7));
  const fullJoints = {
    x:  +(nextJoints.x  ?? 0).toFixed(3),
    y:  +(nextJoints.y  ?? 0).toFixed(3),
    z:  +(nextJoints.z  ?? 0).toFixed(3),
    e:  +(nextJoints.e  ?? 0).toFixed(3),
    j5: +(nextJoints.j5 ?? 0).toFixed(3),
    j6: +(nextJoints.j6 ?? 0).toFixed(3),
    j7: +clampedJ7.toFixed(3),
  };

  const fk = forwardKinematics(fullJoints, cfg);
  const candidateIk = {
    valid: true,
    mode: cfg.mode,
    joints: fullJoints,
    rawJoints: fk.rawJoints || fullJoints,
    pose: fk.pose,
  };

  const sweep = sweepTrajectoryCollision(currentIk?.joints, fullJoints, cfg, getCollisionEnv());
  if (!sweep.safe && collisionGuardEnabled) {
    if (sweep.lastSafeJoints && jointsDiffer(currentIk?.joints, sweep.lastSafeJoints)) {
      applySafeJointSnapshot(sweep.lastSafeJoints, { realtime, feedrate });
    }
    currentCollision = sweep.collision;
    blockedAttemptIk = candidateIk;
    refreshUiReadouts(feedrate);
    updateCollisionBadgesUi(currentCollision, true);
    return false;
  }

  blockedAttemptIk = null;
  currentCollision = sweep.collision;
  if (cfg.rail7) {
    cfg.rail7.offsetMm = fullJoints.j7;
  }
  target = {
    x: fk.cartesian.x,
    y: fk.cartesian.y,
    z: fk.cartesian.z,
    pitch: fk.cartesian.pitch,
    roll: fk.cartesian.roll,
    wrist: fk.cartesian.wrist,
    j7: fullJoints.j7,
  };
  currentIk = candidateIk;

  visualizer.addInkPoint(target.x, target.y, target.z, isPenTouchingSurface(target));
  refreshUiReadouts(feedrate);
  updateCollisionBadgesUi(currentCollision, false);
  if (sweep.safe) {
    streamDualBoards(currentIk.joints, { realtime, feedrate });
  }
  return sweep.safe;
}

function syncUprightCadHomeG92() {
  const uprightJoints = {
    x:  cfg.invert.x  ? -0  : 0,
    y:  cfg.invert.y  ? -90 : 90,
    z:  cfg.invert.z  ? -0  : 0,
    e:  cfg.invert.e  ? -0  : 0,
    j5: cfg.invert.j5 ? -0  : 0,
    j6: cfg.invert.j6 ? -0  : 0,
    j7: 0,
  };
  if (cfg.rail7) cfg.rail7.offsetMm = 0;
  const fk = forwardKinematics(uprightJoints, cfg);
  target = {
    x: fk.cartesian.x,
    y: fk.cartesian.y,
    z: fk.cartesian.z,
    pitch: fk.cartesian.pitch,
    roll: fk.cartesian.roll,
    wrist: fk.cartesian.wrist,
    j7: 0,
  };
  currentIk = {
    valid: true,
    mode: cfg.mode,
    joints: uprightJoints,
    rawJoints: fk.rawJoints || { x: 0, y: 90, z: 0, e: 0, j5: 0, j6: 0, j7: 0 },
    pose: fk.pose,
  };
  blockedAttemptIk = null;
  currentCollision = evaluatePoseCollision(currentIk, cfg, getCollisionEnv());
  refreshUiReadouts();
  updateCollisionBadgesUi(currentCollision, false);

  const railMidZ = railOffsetToBoard2Z(0, cfg).toFixed(2);
  if (isOptionBHybrid()) {
    if (serial1.connected) {
      serial1.send(`G92 X${uprightJoints.x.toFixed(2)} Y${uprightJoints.y.toFixed(2)} Z${railMidZ}`);
    }
    if (serial2.connected) {
      serial2.send(`G92 X${uprightJoints.z.toFixed(2)} Y${uprightJoints.e.toFixed(2)} Z${uprightJoints.j5.toFixed(2)} E${uprightJoints.j6.toFixed(2)}`);
    }
  } else {
    if (serial1.connected) {
      serial1.send(`G92 X${uprightJoints.x.toFixed(2)} Y${uprightJoints.y.toFixed(2)} Z${uprightJoints.z.toFixed(2)} E${uprightJoints.e.toFixed(2)}`);
    }
    if (serial2.connected) {
      serial2.send(`G92 X${uprightJoints.j5.toFixed(2)} Y${uprightJoints.j6.toFixed(2)} Z${railMidZ}`);
    }
  }
  serial1.log('sys', 'Synced Upright CAD Home (J1=0°, J2=90°, J3=0°, J4=0°, J5=0°, J6=0°, J7=0mm) via G92 for exact 3D collision reference.');
}

/**
 * Option B Hybrid 7-Axis Auto-Homing Sequence:
 *   - Board #1 (Creality V4.2.7): Physical base switches G28 X (J1), Y (J2), Z (J7 Ender-3 Rail) -> center J7 at 117.5mm & upright J1=0°, J2=90°
 *   - Board #2 (SKR Mini E3 V3.0): Gentle low-current TMC2209 StallGuard4 Sensorless Homing against the 4 printed CAD hard-stoppers:
 *       * XM (J3 Elbow)  -> -155.0° (Part 12/15 cheek arc stopper) -> backs off to 0.0°
 *       * YM (J4 Roll)   -> -165.0° (Part 15/16 collar stopper)    -> backs off to 0.0°
 *       * ZAM (J5 Wrist) -> -157.0° (Part 16/19 cheek arc stopper) -> backs off to 0.0°
 *       * EM (J6 Tool)   -> -166.0° @ 260 mA whisper-touch (Part 19/21 rear arc stopper) -> backs off to 0.0°
 */
function runHybridAutoHome({ upperOnly = false } = {}) {
  if (!isOptionBHybrid()) {
    if (!upperOnly && serial1.connected) serial1.send('G28');
    if (serial2.connected) serial2.send(cfg.rail7?.enabled ? 'G28 X Y Z' : 'G28 X Y');
    return;
  }

  const railMidZ = railOffsetToBoard2Z(0, cfg).toFixed(2);
  if (!upperOnly && serial1.connected) {
    serial1.send(cfg.rail7?.enabled ? 'G28 X Y Z' : 'G28 X Y');
    serial1.send('G90');
    if (cfg.rail7?.enabled) {
      serial1.send(`G1 Z${railMidZ} F2400`);
    }
    const j2Home = (cfg.invert.y ? -90 : 90).toFixed(2);
    serial1.send(`G92 X0.00 Y${j2Home}${cfg.rail7?.enabled ? ` Z${railMidZ}` : ''}`);
    serial1.log('sys', `Board #1 (Creality Base): Switch-homed J1, J2${cfg.rail7?.enabled ? ' & J7 Rail' : ''} and centered J7 at Z=${railMidZ}mm.`);
  }

  if (serial2.connected) {
    const tmc = getSensorlessSettings();
    const sJ3 = (cfg.invert.z  ? -SENSORLESS_HARD_STOPS.z.homeStopDeg  : SENSORLESS_HARD_STOPS.z.homeStopDeg).toFixed(2);
    const sJ4 = (cfg.invert.e  ? -SENSORLESS_HARD_STOPS.e.homeStopDeg  : SENSORLESS_HARD_STOPS.e.homeStopDeg).toFixed(2);
    const sJ5 = (cfg.invert.j5 ? -SENSORLESS_HARD_STOPS.j5.homeStopDeg : SENSORLESS_HARD_STOPS.j5.homeStopDeg).toFixed(2);
    const sJ6 = (cfg.invert.j6 ? -SENSORLESS_HARD_STOPS.j6.homeStopDeg : SENSORLESS_HARD_STOPS.j6.homeStopDeg).toFixed(2);

    serial2.send('M302 S0');
    serial2.send('M211 S0');
    // 1) Whisper-gentle homing current (< 0.35 Nm) so tapping the 3D-printed PLA+/PETG stoppers has zero impact stress!
    serial2.send('M906 X420 Y340 Z360 E260');
    serial2.send(`M914 X${tmc.sgJ3} Y${tmc.sgJ4} Z${tmc.sgJ5}`);
    // 2) Hardware TMC2209 DIAG StallGuard4 homing on J3 (XM), J4 (YM), J5 (ZAM)
    serial2.send('G28 X Y Z');
    // 3) Gentle 260 mA sensorless stopper touch on J6 (EM -> Part 19/21 -166° rear arc stopper, works even on stock Marlin!)
    serial2.send('G91');
    serial2.send(`G1 E${cfg.invert.j6 ? '340.00' : '-340.00'} F1500`);
    serial2.send('M400');
    serial2.send('G90');
    // 4) Calibrate exact CAD stopper angles & glide all 4 upper joints cleanly off the stoppers to 0.00° upright center!
    serial2.send(`G92 X${sJ3} Y${sJ4} Z${sJ5} E${sJ6}`);
    serial2.send('G1 X0.00 Y0.00 Z0.00 E0.00 F1800');
    serial2.send('M400');
    // 5) Restore full working holding/motion currents
    serial2.send(`M906 X${tmc.j3Ma} Y${tmc.j4Ma} Z${tmc.j5Ma} E${tmc.j6Ma}`);
    serial2.send('M211 S1');
    serial2.log('sys', `Board #2 (SKR Mini E3 V3): Sensorless-homed J3 (${sJ3}°), J4 (${sJ4}°), J5 (${sJ5}°), J6 (${sJ6}°) against printed stoppers -> backed off to 0.0° & restored M906!`);
  } else if (upperOnly) {
    serial1.log('sys', '[Sim] Option B Sensorless Home J3–J6: tapped printed CAD stoppers (-155°, -165°, -157°, -166°) @ reduced TMC2209 current -> backed off to 0.0° upright home!');
  }

  syncUprightCadHomeG92();
}

function setGripper(angleDeg, { realtime = false } = {}) {
  gripperAngle = Math.max(0, Math.min(120, Math.round(angleDeg)));
  $('gripperRange').value = gripperAngle;
  $('gripperVal').textContent = `${gripperAngle}°`;
  visualizer.update({
    cfg,
    target,
    ik: currentIk,
    gripperAngle,
    gcodeOrigin,
    drawSurface,
    collision: currentCollision,
    blockedAttemptIk,
    collisionGuardEnabled,
  });

  // Servo Claw routes to Board #2 BLTouch PB0 header (falls back to Board #1 if single-board mode!)
  const servoSerial = serial2.connected ? serial2 : (serial1.connected ? serial1 : null);
  if ($('chkStreamLive').checked && servoSerial) {
    const cmd = `M280 P0 S${gripperAngle}`;
    const now = performance.now();
    if (!realtime || now - lastGripperSent > 90) {
      servoSerial.send(cmd, { silent: realtime });
      lastGripperSent = now;
    }
  }
}

function refreshUiReadouts(feedrate = 2400) {
  $('readoutCartX').textContent = target.x.toFixed(1);
  $('readoutCartY').textContent = target.y.toFixed(1);
  $('readoutCartZ').textContent = target.z.toFixed(1);
  $('readoutCartPitch').textContent = (target.pitch ?? -90).toFixed(1);
  $('readoutCartRoll').textContent = (target.roll ?? 0).toFixed(1);
  $('readoutCartW').textContent = (target.wrist ?? 0).toFixed(1);

  $('sliderCartX').value = Math.round(target.x);
  $('numCartX').value = Math.round(target.x);
  $('sliderCartY').value = Math.round(target.y);
  $('numCartY').value = Math.round(target.y);
  $('sliderCartZ').value = Math.round(target.z);
  $('numCartZ').value = Math.round(target.z);
  $('sliderCartPitch').value = Math.round(target.pitch ?? -90);
  $('numCartPitch').value = Math.round(target.pitch ?? -90);
  $('sliderCartRoll').value = Math.round(target.roll ?? 0);
  $('numCartRoll').value = Math.round(target.roll ?? 0);
  $('sliderCartW').value = Math.round(target.wrist ?? 0);
  $('numCartW').value = Math.round(target.wrist ?? 0);

  if (currentIk && currentIk.joints) {
    const j = currentIk.joints;
    const routing = activeBoard?.axisRouting || 'dual_standard';
    $('readoutJointX').textContent = (j.x ?? 0).toFixed(1);
    $('readoutJointY').textContent = (j.y ?? 0).toFixed(1);
    $('readoutJointZ').textContent = (j.z ?? 0).toFixed(1);
    $('readoutJointE').textContent = (j.e ?? 0).toFixed(1);
    $('readoutJointJ5').textContent = (j.j5 ?? 0).toFixed(1);
    $('readoutJointJ6').textContent = (j.j6 ?? 0).toFixed(1);
    $('liveGcodePreview').textContent = formatJointGcode(j, feedrate, cfg, routing);
    $('liveGcodePreviewB2').textContent = formatBoard2Gcode(j, feedrate, cfg, routing);
  }

  if (cfg.rail7) {
    const halfT = (cfg.rail7.travelMm || 235) * 0.5;
    const j7Cur = cfg.rail7.offsetMm || 0;
    if ($('sliderRailJ7')) {
      $('sliderRailJ7').min = String(-halfT);
      $('sliderRailJ7').max = String(halfT);
      $('sliderRailJ7').value = j7Cur.toFixed(1);
    }
    if ($('numRailJ7')) $('numRailJ7').value = Math.round(j7Cur);
    if ($('lblRailB2Z')) {
      const railZ = railOffsetToBoard2Z(j7Cur, cfg);
      const railPortTag = isOptionBHybrid() ? 'B1:Z' : 'B2:Z';
      $('lblRailB2Z').textContent = cfg.rail7.enabled
        ? `${railPortTag} = ${railZ.toFixed(1)} mm`
        : 'Rail OFF';
    }
  }

  if (drawSurface === 'wall') {
    const wy = Math.round(gcodeOrigin.y);
    $('btnPenToggle').textContent = isPenTouchingSurface(target)
      ? `Retract Pen (Y=${wy - 15})`
      : `Touch Wall (Y=${wy})`;
  } else {
    $('btnPenToggle').textContent = target.z <= 1.0 ? 'Pen Up (Z=15)' : 'Pen Down (Z=0)';
  }
  visualizer.update({
    cfg,
    target,
    ik: currentIk,
    gripperAngle,
    gcodeOrigin,
    drawSurface,
    collision: currentCollision,
    blockedAttemptIk,
    collisionGuardEnabled,
  });
}

// 4. Dual-Joystick & Gamepad Controller (6-DOF IK / J1-J4 / Wrist J5-J6)
const joystick = new JoystickController({
  leftPadEl: $('leftStickPad'),
  rightPadEl: $('rightStickPad'),
  onGamepadStatus: ({ connected, id }) => {
    const banner = $('gamepadBanner');
    const txt = $('gamepadText');
    if (connected) {
      banner.classList.add('connected');
      txt.textContent = `Joystick Active: ${id.slice(0, 36)}`;
      serial1.log('sys', `Gamepad connected: ${id}`);
    } else {
      banner.classList.remove('connected');
      txt.textContent = 'Plug in any USB / Xbox / PS Joystick & press a button';
    }
  },
  onButtonAction: (action) => {
    if (action === 'record_waypoint') recordWaypoint();
    if (action === 'toggle_gripper') setGripper(gripperAngle > 45 ? 10 : 90);
    if (action === 'park_home') goToParkPose();
    if (action === 'toggle_jog_space') {
      const order = ['cartesian', 'joints', 'wrist'];
      setJogSpace(order[(order.indexOf(jogSpace) + 1) % order.length]);
    }
  },
  onVelocityTick: ({ dt, lx, ly, rx, ry, gripperDelta, isMoving, speedMultiplier }) => {
    if (!isMoving || jobRunning) return;

    if (Math.abs(gripperDelta) > 0.05) {
      setGripper(gripperAngle + gripperDelta * 95 * dt, { realtime: true });
    }
    if (Math.abs(lx) < 0.001 && Math.abs(ly) < 0.001 && Math.abs(rx) < 0.001 && Math.abs(ry) < 0.001) {
      return;
    }

    const baseCartSpeed = 125 * speedMultiplier;
    const baseDegSpeed = 75 * speedMultiplier;
    const dynamicFeed = Math.max(900, Math.round(2600 * speedMultiplier));

    if (jogSpace === 'cartesian') {
      if (drawSurface === 'wall') {
        // Wall Mode: Left Stick = X (Left/Right) + Z Lane (Up/Down), Right Stick = Y Plane Depth + J6 Tool
        moveCartesian({
          ...target,
          x: target.x + lx * baseCartSpeed * dt,
          z: target.z + ly * baseCartSpeed * dt,
          y: target.y + ry * (baseCartSpeed * 0.75) * dt,
          pitch: 0,
          wrist: Math.max(-180, Math.min(180, (target.wrist || 0) + rx * baseDegSpeed * dt)),
        }, { realtime: true, feedrate: dynamicFeed });
      } else {
        moveCartesian({
          ...target,
          x: target.x + lx * baseCartSpeed * dt,
          y: target.y + ly * baseCartSpeed * dt,
          z: target.z + ry * (baseCartSpeed * 0.75) * dt,
          wrist: Math.max(-180, Math.min(180, (target.wrist || 0) + rx * baseDegSpeed * dt)),
        }, { realtime: true, feedrate: dynamicFeed });
      }
    } else if (jogSpace === 'joints') {
      const j = currentIk.joints;
      moveDirectJoints({
        ...j,
        x: j.x + lx * baseDegSpeed * dt,
        y: j.y + ly * baseDegSpeed * dt,
        z: j.z + ry * baseDegSpeed * dt,
        e: j.e + rx * baseDegSpeed * dt,
      }, { realtime: true, feedrate: dynamicFeed });
    } else {
      // Wrist & J7 Rail Steering: Left Stick = J4 Roll / J5 Pitch, Right Stick = J7 Rail / J6 Tool Roll
      const j = currentIk.joints;
      moveDirectJoints({
        ...j,
        e: j.e + lx * baseDegSpeed * dt,
        j5: (j.j5 || 0) + ly * baseDegSpeed * dt,
        j6: (j.j6 || 0) + rx * baseDegSpeed * dt,
        j7: (j.j7 || 0) + ry * baseCartSpeed * dt,
      }, { realtime: true, feedrate: dynamicFeed });
    }
  }
});
joystick.start();

// 5. Board Profile & Mode Switching
function applyBoardProfile(boardId) {
  activeBoard = getBoardProfile(boardId);
  localStorage.setItem('arm_board_id', activeBoard.id);
  serial1.setBoardProfile(activeBoard);
  serial2.setBoardProfile(activeBoard);

  $('boardSelect').value = activeBoard.id;
  $('cfgBoardSelect').value = activeBoard.id;
  $('brandBadge').textContent = activeBoard.badge;

  const showDual = Boolean(activeBoard.isDualBoard);
  const optB = isOptionBHybrid();
  $('serial2StatusPill').style.display = showDual ? 'inline-flex' : 'none';
  $('btnConnect2').style.display = showDual ? 'inline-block' : 'none';

  if (!serial1.connected) {
    $('btnConnect').textContent = `Connect ${getBoardRoleLabel(1)}`;
    $('baudSelect').value = String(activeBoard.defaultBaud);
  }
  if (!serial2.connected && $('btnConnect2')) {
    $('btnConnect2').textContent = `Connect ${getBoardRoleLabel(2)}`;
  }
  if ($('serialStatusPill')) {
    $('serialStatusPill').title = optB
      ? 'Board #1 — Creality V4.2.7 (Tier 1 @ Z=10mm: J1 Waist, J2 Shoulder, J7 Ender-3 Linear Rail + 3 Base Switches)'
      : 'Board #1 (Tier 1 @ Z=10mm: J1 Waist, J2 Shoulder, J3 Elbow, J4 Roll)';
  }
  if ($('serial2StatusPill')) {
    $('serial2StatusPill').title = optB
      ? 'Board #2 — BTT SKR Mini E3 V3.0 (Tier 2 @ Z=58mm: J3–J6 TMC2209 Sensorless Homing + Servo Claw PA1)'
      : 'Board #2 (Tier 2 @ Z=58mm: J5 Wrist Pitch, J6 Tool Roll, J7 Rail + Servo Claw)';
  }

  // Dynamically update all 7 joint port labels across Telemetry, Rail Card, M122 Table & M92 Calibration Table!
  if ($('lblJointX')) $('lblJointX').textContent = `J1 Waist (${activeBoard.ports.x.split(' ')[0]})`;
  if ($('lblJointY')) $('lblJointY').textContent = `J2 Shldr (${activeBoard.ports.y.split(' ')[0]})`;
  if ($('lblJointZ')) $('lblJointZ').textContent = `J3 Elbow (${activeBoard.ports.z.split(' ')[0]})`;
  if ($('lblJointE')) $('lblJointE').textContent = `J4 Roll (${activeBoard.ports.e.split(' ')[0]})`;
  if ($('lblJointJ5')) $('lblJointJ5').textContent = `J5 Pitch (${activeBoard.ports.j5.split(' ')[0]})`;
  if ($('lblJointJ6')) $('lblJointJ6').textContent = `J6 Tool (${activeBoard.ports.j6.split(' ')[0]})`;

  if ($('chipJointZ')) $('chipJointZ').classList.toggle('b2-axis', optB);
  if ($('chipJointE')) $('chipJointE').classList.toggle('b2-axis', optB);

  if ($('railCardTitle')) {
    $('railCardTitle').textContent = optB
      ? '7th-Axis Ender-3 Linear Rail (B1:Z Creality + Z-STOP)'
      : '7th-Axis Ender-3 Linear Rail (B2:Z)';
  }
  if ($('directJogCardTitle')) {
    $('directJogCardTitle').textContent = optB
      ? 'Direct 6-Motor Bench Jog (B1: J1–J2 • B2 SKR Sensorless: J3–J6)'
      : 'Direct 6-Motor Bench Jog (B1: J1–J4 • B2: J5–J6)';
  }

  if ($('calLblX')) $('calLblX').textContent = `J1 (${activeBoard.ports.x.split(' ')[0]})`;
  if ($('calLblY')) $('calLblY').textContent = `J2 (${activeBoard.ports.y.split(' ')[0]})`;
  if ($('calLblZ')) $('calLblZ').textContent = `J3 (${activeBoard.ports.z.split(' ')[0]})`;
  if ($('calLblE')) $('calLblE').textContent = `J4 (${activeBoard.ports.e.split(' ')[0]})`;
  if ($('calLblJ5')) $('calLblJ5').textContent = `J5 (${activeBoard.ports.j5.split(' ')[0]})`;
  if ($('calLblJ6')) $('calLblJ6').textContent = `J6 (${activeBoard.ports.j6.split(' ')[0]})`;
  if ($('calLblJ7')) $('calLblJ7').textContent = `J7 Rail (${(activeBoard.ports.j7 || 'B2:Z').split(' ')[0]})`;

  if ($('portLblX')) $('portLblX').textContent = optB ? 'B2:XM (J3)' : 'X';
  if ($('portLblY')) $('portLblY').textContent = optB ? 'B2:YM (J4)' : 'Y';
  if ($('portLblZ')) $('portLblZ').textContent = optB ? 'B2:ZAM (J5)' : 'Z';
  if ($('portLblE')) $('portLblE').textContent = optB ? 'B2:EM (J6)' : 'E';

  $('steppersBoxTitle').textContent = `${activeBoard.shortName} (${activeBoard.driverLabel})`;
  const hasUart = Boolean(activeBoard.hasUartDrivers);
  $('btnCheckM122').style.display = hasUart ? 'inline-block' : 'none';
  $('btnCfgCheckM122').style.display = hasUart ? 'inline-block' : 'none';
  if ($('btnSensorlessHomeUpper')) $('btnSensorlessHomeUpper').style.display = optB ? 'inline-block' : 'none';
  if ($('sensorlessConfigBox')) $('sensorlessConfigBox').style.display = optB ? 'block' : 'none';
  $('uartDiagTable').style.display = hasUart ? 'table' : 'none';
  $('fieldMotorMa').style.display = hasUart ? 'flex' : 'none';

  $('diagTipText').innerHTML = optB
    ? '<strong>Option B Zero-Arm-Wires Hybrid:</strong> <code>Board #1 Creality V4.2.7</code> homes Base <code>J1, J2, J7 Rail</code> via 3 switches at the base. <code>Board #2 SKR Mini E3 V3.0</code> (4&times; Red <code>DIAG</code> jumpers ON!) sensorless-homes Upper <code>J3, J4, J5, J6</code> against the 4 printed CAD hard-stoppers (-155&deg;, -165&deg;, -157&deg;, -166&deg;) with <strong>0 endstop wires inside the arm</strong>!'
    : showDual
      ? '<strong>Dual Creality V4.2.7 (8&times; TMC2225):</strong> Ensure shared 24V WAGO power is ON, connect Board #1 &amp; Board #2 via the 4-port internal USB hub, and click <strong>Sequential Spin Test (J1 &rarr; J6)</strong>.'
      : `<strong>${activeBoard.driverLabel}:</strong> Turn ON 24V power and run Spin Test to verify motor wiring.`;

  $('boardPinoutNotes').innerHTML = `
    <div><strong>USB Bus:</strong> ${activeBoard.usbNote}</div>
    <div><strong>7-Axis Mapping:</strong> <code>${activeBoard.ports.x}</code>, <code>${activeBoard.ports.y}</code>, <code>${activeBoard.ports.z}</code>, <code>${activeBoard.ports.e}</code>, <code>${activeBoard.ports.j5}</code>, <code>${activeBoard.ports.j6}</code>${activeBoard.ports.j7 ? `, <code>${activeBoard.ports.j7}</code>` : ''}</div>
    <div><strong>Servo Claw:</strong> ${activeBoard.servoPinNote}</div>
    <div><strong>24V &amp; Sensorless / Current:</strong> ${activeBoard.currentNote}</div>
    <div><strong>Firmware:</strong> ${activeBoard.flashNote}</div>
  `;

  refreshUiReadouts();
}

function setKinematicsMode(mode) {
  cfg.mode = mode;
  $('btnModeArticulated').classList.toggle('active', mode === 'articulated');
  $('btnModeScara').classList.toggle('active', mode === 'scara');
  updateM92Table();
  moveCartesian(target);
  updateGcodePreview();
}

function setJogSpace(space) {
  jogSpace = space;
  $('btnJogCartesian').classList.toggle('active', space === 'cartesian');
  $('btnJogJoints').classList.toggle('active', space === 'joints');
  $('btnJogWrist').classList.toggle('active', space === 'wrist');
  if (space === 'cartesian') {
    if (drawSurface === 'wall') {
      $('lblLeftStick').textContent = 'LEFT STICK: Wall X / Z-Lane';
      $('lblRightStick').textContent = 'RIGHT STICK: Y-Plane / J6 Tool';
    } else {
      $('lblLeftStick').textContent = 'LEFT STICK: X / Y (6-DOF IK)';
      $('lblRightStick').textContent = 'RIGHT STICK: Z / J6 Tool';
    }
  } else if (space === 'joints') {
    $('lblLeftStick').textContent = 'LEFT STICK: J1 Waist / J2 Shldr';
    $('lblRightStick').textContent = 'RIGHT STICK: J3 Elbow / J4 Roll';
  } else {
    $('lblLeftStick').textContent = 'LEFT STICK: J4 Roll / J5 Pitch';
    $('lblRightStick').textContent = 'RIGHT STICK: J7 Rail / J6 Tool';
  }
}

function setDrawSurface(nextSurface) {
  const isWall = nextSurface === 'wall';
  drawSurface = isWall ? 'wall' : 'desk';

  if ($('btnSurfDesk')) $('btnSurfDesk').classList.toggle('active', !isWall);
  if ($('btnSurfWall')) $('btnSurfWall').classList.toggle('active', isWall);
  if ($('gcodeSurfaceSelect')) $('gcodeSurfaceSelect').value = drawSurface;

  if ($('lblOriginX')) $('lblOriginX').textContent = isWall ? 'Wall Center X (mm)' : 'Paper Center X (mm)';
  if ($('lblOriginY')) $('lblOriginY').textContent = isWall ? 'Wall Plane Y (mm)' : 'Paper Center Y (mm)';
  if ($('fieldOriginZ')) $('fieldOriginZ').style.display = isWall ? 'flex' : 'none';

  // Apply optimal ergonomic reach defaults when switching surfaces (2" PVC L1=200 + L2=210mm sweet-spot!)
  if (isWall) {
    const curY = parseFloat($('gcodeOriginY').value);
    if (!curY || curY === 225 || curY === 255 || curY === 285 || curY === 320) $('gcodeOriginY').value = '335';
    if ($('gcodeOriginZ') && !parseFloat($('gcodeOriginZ').value)) $('gcodeOriginZ').value = '370';
  } else {
    const curY = parseFloat($('gcodeOriginY').value);
    if (!curY || curY === 260 || curY === 295 || curY === 335) $('gcodeOriginY').value = '320';
  }

  visualizer.clearInk();
  setJogSpace(jogSpace);
  updateGcodePreview();
  goToParkPose();
}

function goToParkPose() {
  if (drawSurface === 'wall') {
    const wy = parseFloat($('gcodeOriginY')?.value) || 335;
    const wz = parseFloat($('gcodeOriginZ')?.value) || 370;
    moveCartesian({ x: gcodeOrigin.x || 0, y: wy - 15, z: wz, pitch: 0, roll: 0, wrist: 0 }, { feedrate: 2000, skipSweep: true });
  } else {
    moveCartesian({ x: 0, y: 320, z: 35, pitch: -90, roll: 0, wrist: 180 }, { feedrate: 2000, skipSweep: true });
  }
}

function updatePvcCutReadout() {
  const box = $('pvcCutReadout');
  if (!box) return;
  const cuts = computePvc2InCutLengths(cfg.L1, cfg.L2);
  const bWarn = cuts.bicepCutMm < 40 ? ' <span style="color:#fca5a5;">(min L1=162mm for 2×20mm sockets!)</span>' : '';
  const fWarn = cuts.forearmCutMm < 40 ? ' <span style="color:#fca5a5;">(min L2=190mm for 2×20mm sockets!)</span>' : '';
  box.innerHTML = `
    <div style="font-weight:700; color:#bae6fd; margin-bottom:3px;">Standard 2&Prime; Schedule 40 PVC Pipe Cut Calculator (OD 60.33 mm &bull; 20 mm Socket Ends)</div>
    <div>&bull; <strong>Bicep 2&Prime; PVC Cut (Part 11 &harr; 12):</strong> <code>${cuts.bicepCutMm} mm</code> (<code>${cuts.bicepCutIn}&Prime;</code>) &mdash; <em>${cuts.bicepExposedMm} mm visible span</em>${bWarn}</div>
    <div>&bull; <strong>Forearm 2&Prime; PVC Cut (Part 16A &harr; 16B):</strong> <code>${cuts.forearmCutMm} mm</code> (<code>${cuts.forearmCutIn}&Prime;</code>) &mdash; <em>${cuts.forearmExposedMm} mm visible span</em>${fWarn}</div>
  `;
}

function updateM92Table() {
  cfg.calibration.x.ratio = parseFloat($('ratioX').value) || 1;
  cfg.calibration.y.ratio = parseFloat($('ratioY').value) || 1;
  cfg.calibration.z.ratio = parseFloat($('ratioZ').value) || 1;
  cfg.calibration.e.ratio = parseFloat($('ratioE').value) || 1;
  cfg.calibration.j5.ratio = parseFloat($('ratioJ5').value) || 1;
  cfg.calibration.j6.ratio = parseFloat($('ratioJ6').value) || 1;
  if ($('cfgRailM92')) cfg.calibration.j7StepsPerMm = parseFloat($('cfgRailM92').value) || 80.0;
  cfg.calibration.zLeadMm = parseFloat($('cfgZLead').value) || 8;

  cfg.invert.x = $('invX').checked;
  cfg.invert.y = $('invY').checked;
  cfg.invert.z = $('invZ').checked;
  cfg.invert.e = $('invE').checked;
  cfg.invert.j5 = $('invJ5').checked;
  cfg.invert.j6 = $('invJ6').checked;
  if ($('invJ7')) cfg.invert.j7 = $('invJ7').checked;

  const steps = computeStepsPerUnit(cfg);
  $('m92X').textContent = steps.x.toFixed(2);
  $('m92Y').textContent = steps.y.toFixed(2);
  $('m92Z').textContent = steps.z.toFixed(2);
  $('m92E').textContent = steps.e.toFixed(2);
  $('m92J5').textContent = steps.j5.toFixed(2);
  $('m92J6').textContent = steps.j6.toFixed(2);
  if ($('m92J7')) $('m92J7').textContent = steps.j7.toFixed(2);
  return steps;
}

// 6. 6-DOF Teach & Replay Sequencer
function recordWaypoint() {
  visualizer.teachWaypoints.push({
    x: +target.x.toFixed(1),
    y: +target.y.toFixed(1),
    z: +target.z.toFixed(1),
    pitch: +(target.pitch ?? -90).toFixed(1),
    roll: +(target.roll ?? 0).toFixed(1),
    wrist: +(target.wrist ?? 0).toFixed(1),
    gripper: gripperAngle,
  });
  renderWaypoints();
  visualizer.render();
}

function renderWaypoints() {
  const list = $('waypointList');
  list.innerHTML = '';
  $('waypointCount').textContent = `${visualizer.teachWaypoints.length} pts`;

  visualizer.teachWaypoints.forEach((wp, idx) => {
    const item = document.createElement('div');
    item.className = 'waypoint-item';
    item.innerHTML = `
      <span>#${idx + 1} (${wp.x}, ${wp.y}, ${wp.z}) P:${wp.pitch}&deg; R:${wp.roll}&deg; Claw:${wp.gripper}&deg;</span>
      <button class="btn btn-sm" data-del-wp="${idx}">&times;</button>
    `;
    list.appendChild(item);
  });

  list.querySelectorAll('[data-del-wp]').forEach((btn) => {
    btn.addEventListener('click', () => {
      visualizer.teachWaypoints.splice(Number(btn.dataset.delWp), 1);
      renderWaypoints();
      visualizer.render();
    });
  });
}

async function playWaypoints() {
  if (jobRunning || visualizer.teachWaypoints.length === 0) return;
  jobRunning = true;
  jobAbortFlag = false;

  do {
    for (const wp of visualizer.teachWaypoints) {
      if (jobAbortFlag) break;
      moveCartesian({
        x: wp.x,
        y: wp.y,
        z: wp.z,
        pitch: wp.pitch ?? -90,
        roll: wp.roll ?? 0,
        wrist: wp.wrist ?? 0,
      }, { feedrate: 2200 });
      setGripper(wp.gripper);
      await sleep(580);
    }
  } while ($('chkLoopWaypoints').checked && !jobAbortFlag);

  jobRunning = false;
}

// 7. 6-Axis Cartesian G-Code Drawing Streamer + Pre-Flight 3D Collision Auditor
function updateGcodePreview() {
  const isWall = drawSurface === 'wall';
  gcodeOrigin = {
    x: parseFloat($('gcodeOriginX').value) || 0,
    y: parseFloat($('gcodeOriginY').value) || (isWall ? 295 : 285),
    z: isWall ? (parseFloat($('gcodeOriginZ')?.value) || 355) : 0,
  };
  const segMm = Math.max(0.5, parseFloat($('gcodeSegMm').value) || 1.5);
  const gScale = Math.max(0.1, parseFloat($('gcodeScale')?.value) || 1.0);
  const pts = parseCartesianGcode($('gcodeInput').value, {
    surface: drawSurface,
    originOffset: gcodeOrigin,
    scale: gScale,
    segmentMm: segMm,
  });

  // Pre-Flight 3D Collision & Reach Audit across every G-code sub-segment!
  // Always use level drawing wrist (roll = 0, wrist = defaultWrist) so manual J4 Roll slider tweaks never turn valid G-code red!
  const drawPitch = isWall ? 0 : -90;
  const defaultWrist = isWall ? 0 : 180;
  const env = getCollisionEnv();
  let collideCount = 0;
  let firstBadReason = '';
  let minJobClearance = Infinity;
  let prevJoints = null;

  for (let i = 0; i < pts.length; i++) {
    const pt = pts[i];
    const desiredPtTarget = clampCartesianToWorkspace({
      x: pt.x,
      y: pt.y,
      z: pt.z,
      pitch: drawPitch,
      roll: 0,
      wrist: defaultWrist,
    }, cfg, drawSurface);
    // Verify clamping didn't clip (pt.x, pt.y, pt.z) by more than 1.5mm (i.e. true outer reach limit!)
    const clipErr = Math.hypot(desiredPtTarget.x - pt.x, desiredPtTarget.y - pt.y, desiredPtTarget.z - pt.z);
    if (clipErr > 1.8) {
      pt.collides = true;
      collideCount++;
      if (!firstBadReason) firstBadReason = `Point (${pt.x.toFixed(0)}, ${pt.y.toFixed(0)}) outside outer 7-axis reach`;
      continue;
    }
    const solved = inverseKinematics(desiredPtTarget, cfg);

    if (!solved.valid) {
      pt.collides = true;
      collideCount++;
      if (!firstBadReason) firstBadReason = solved.reason || 'Outside 6-axis reach';
      continue;
    }

    const col = prevJoints && pt.rapid
      ? sweepTrajectoryCollision(prevJoints, solved.joints, cfg, env).collision
      : evaluatePoseCollision(solved, cfg, env);
    prevJoints = solved.joints;

    if (!col.safe) {
      pt.collides = true;
      collideCount++;
      if (!firstBadReason) firstBadReason = col.reason;
    } else {
      pt.collides = false;
      if (col.minClearanceMm < minJobClearance) {
        minJobClearance = col.minClearanceMm;
      }
    }
  }

  visualizer.gcodePreview = pts;
  const statusEl = $('gcodeStatusText');
  if (collideCount > 0) {
    statusEl.style.color = '#fca5a5';
    statusEl.textContent = `SAFETY AUDIT: ${collideCount}/${pts.length} segments collide or exceed reach (${firstBadReason}). Red paths blocked while Collision Guard is ON — add Pen Stickout (Tool L3 ≈ 96mm in Dual Setup) or adjust Origin.`;
  } else {
    const clrTxt = Number.isFinite(minJobClearance) ? `+${minJobClearance.toFixed(1)}mm` : 'OK';
    statusEl.style.color = '';
    statusEl.textContent = isWall
      ? `Previewed ${pts.length} Wall 6-Axis segments — 100% Collision-Free (min clearance ${clrTxt}).`
      : `Previewed ${pts.length} Ground 6-Axis segments — 100% Collision-Free (min clearance ${clrTxt}).`;
  }
  visualizer.render();
  return pts;
}

async function runGcodeDrawing() {
  if (jobRunning) return;
  const pts = updateGcodePreview();
  if (pts.length === 0) return;

  const badCount = pts.filter((p) => p.collides).length;
  if (badCount > 0 && collisionGuardEnabled) {
    $('gcodeStatusText').style.color = '#fca5a5';
    $('gcodeStatusText').textContent = `DRAW BLOCKED BY 3D COLLISION GUARD: ${badCount} red segments would collide or exceed reach. Adjust Origin / Tool L3 pen length first!`;
    serial1.log('err', `Blocked G-code job: ${badCount} segments failed 3D collision/reach pre-flight check.`);
    return;
  }

  jobRunning = true;
  jobAbortFlag = false;
  visualizer.clearInk();
  const feedrate = parseFloat($('gcodeFeedrate').value) || 2400;
  const drawPitch = drawSurface === 'wall' ? 0 : -90;
  const defaultWrist = drawSurface === 'wall' ? 0 : 180;

  for (let i = 0; i < pts.length; i++) {
    if (jobAbortFlag) break;
    const pt = pts[i];
    const ok = moveCartesian({
      x: pt.x,
      y: pt.y,
      z: pt.z,
      pitch: drawPitch,
      roll: 0,
      wrist: defaultWrist,
    }, { feedrate });

    if (!ok && collisionGuardEnabled) {
      jobAbortFlag = true;
      $('gcodeStatusText').style.color = '#fca5a5';
      $('gcodeStatusText').textContent = `Stopped at segment ${i + 1}: ${currentCollision?.reason || 'Collision / reach guard triggered'}`;
      break;
    }

    const pct = Math.round(((i + 1) / pts.length) * 100);
    $('gcodeProgressBar').style.width = `${pct}%`;
    $('gcodeStatusText').textContent = `Drawing ${drawSurface === 'wall' ? 'Wall (Y-Plane)' : 'Ground'} 6-Axis segment ${i + 1} / ${pts.length} (${pct}%)`;
    await sleep((serial1.connected || serial2.connected) ? 18 : 22);
  }

  if (!jobAbortFlag) {
    $('gcodeStatusText').style.color = '';
    $('gcodeStatusText').textContent = `Finished drawing ${pts.length} 6-Axis IK segments on ${drawSurface === 'wall' ? `Wall (Y=${gcodeOrigin.y}mm)` : 'Ground (Z=0)'}.`;
  }
  jobRunning = false;
}

// 8. Wrist AI USB Camera Controller (WebRTC UVC Stream)
async function refreshCameraDevices() {
  if (!navigator.mediaDevices?.enumerateDevices) return;
  const devs = await navigator.mediaDevices.enumerateDevices();
  const cams = devs.filter((d) => d.kind === 'videoinput');
  const sel = $('cameraSelect');
  const prev = sel.value;
  sel.innerHTML = '';
  if (!cams.length) {
    const opt = document.createElement('option');
    opt.value = '';
    opt.textContent = 'Default USB Camera';
    sel.appendChild(opt);
    return;
  }
  cams.forEach((c, idx) => {
    const opt = document.createElement('option');
    opt.value = c.deviceId;
    opt.textContent = c.label || `USB Camera #${idx + 1}`;
    sel.appendChild(opt);
  });
  if (prev) sel.value = prev;
}

async function startUsbCamera() {
  try {
    stopUsbCamera();
    const devId = $('cameraSelect').value;
    const constraints = {
      video: devId ? { deviceId: { exact: devId }, width: { ideal: 1280 }, height: { ideal: 720 } } : true,
      audio: false,
    };
    activeCamStream = await navigator.mediaDevices.getUserMedia(constraints);
    const vid = $('aiCamVideo');
    vid.srcObject = activeCamStream;
    vid.style.display = 'block';
    $('aiCamPlaceholder').style.display = 'none';
    $('camStatusBadge').textContent = 'Streaming Live';
    $('camStatusBadge').style.color = 'var(--green)';
    await refreshCameraDevices();
  } catch (err) {
    $('camStatusBadge').textContent = 'Camera Error';
    $('camStatusBadge').style.color = 'var(--danger)';
    serial1.log('err', `USB Camera failed: ${err.message}`);
  }
}

function stopUsbCamera() {
  if (activeCamStream) {
    activeCamStream.getTracks().forEach((t) => t.stop());
    activeCamStream = null;
  }
  const vid = $('aiCamVideo');
  if (vid) {
    vid.srcObject = null;
    vid.style.display = 'none';
  }
  $('aiCamPlaceholder').style.display = 'block';
  $('camStatusBadge').textContent = 'Idle';
  $('camStatusBadge').style.color = 'var(--text-muted)';
}

function autoFitGcodeToFullReach() {
  if (!$('gcodeScale')) return;
  let bestScale = 1.0;
  for (let s = 0.4; s <= 5.0; s += 0.15) {
    $('gcodeScale').value = s.toFixed(2);
    const pts = updateGcodePreview();
    if (pts.length > 0 && pts.every((p) => !p.collides)) {
      bestScale = s;
    } else if (s > 1.0) {
      break;
    }
  }
  $('gcodeScale').value = bestScale.toFixed(2);
  updateGcodePreview();
}

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

// 9. Wire Up UI Events
function bindUi() {
  $('btnConnect').addEventListener('click', async () => {
    try {
      if (serial1.connected) await serial1.disconnect();
      else await serial1.connect(Number($('baudSelect').value), true);
    } catch (err) {
      serial1.log('err', err.message);
    }
  });

  $('btnConnect2').addEventListener('click', async () => {
    try {
      if (serial2.connected) await serial2.disconnect();
      else await serial2.connect(Number($('baudSelect').value), true);
    } catch (err) {
      serial2.log('err', err.message);
    }
  });

  const getBannerSerial = () => (activeBannerBoard === 2 ? serial2 : serial1);

  $('btnAutoScanBaud').addEventListener('click', async () => {
    try {
      await getBannerSerial().autoScanBauds((testingBaud) => {
        $('baudSelect').value = String(testingBaud);
      });
    } catch (err) {
      getBannerSerial().log('err', err.message);
    }
  });

  $('btnSwitchBaud').addEventListener('click', async () => {
    const nextBaud = Number($('btnSwitchBaud').dataset.altBaud) || 250000;
    $('baudSelect').value = String(nextBaud);
    try {
      await getBannerSerial().reconnectWithBaud(nextBaud, true);
    } catch (err) {
      getBannerSerial().log('err', err.message);
    }
  });

  $('btnPingM115').addEventListener('click', () => {
    getBannerSerial().writeRaw('\nM115\n');
  });

  $('btnJumpConsole').addEventListener('click', () => {
    document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
    document.querySelectorAll('.tab-pane').forEach((p) => p.classList.remove('active'));
    document.querySelector('[data-tab="tabConsole"]')?.classList.add('active');
    $('tabConsole').classList.add('active');
  });

  $('btnHideBanner').addEventListener('click', () => {
    $('connProgressBanner').classList.remove('visible');
  });

  $('btnInitRobot').addEventListener('click', () => {
    if (serial1.connected) autoInitConnectedBoard(1);
    if (serial2.connected) autoInitConnectedBoard(2);
    if (!serial1.connected && !serial2.connected) {
      serial1.log('sys', 'Connect Board #1 and/or Board #2 first to send M302 S0 & M92 initialization.');
    }
  });

  $('btnZeroHere').addEventListener('click', () => {
    if (serial1.connected) serial1.send('G92 X0 Y0 Z0 E0');
    if (serial2.connected) serial2.send('G92 X0 Y0 Z0 E0');
    serial1.log('sys', 'Zeroed 6-Axis positions (G92) on connected boards.');
  });

  $('btnHome').addEventListener('click', () => {
    runHybridAutoHome({ upperOnly: false });
  });

  if ($('btnSensorlessHomeUpper')) {
    $('btnSensorlessHomeUpper').addEventListener('click', () => {
      runHybridAutoHome({ upperOnly: true });
    });
  }

  $('btnMotorsOff').addEventListener('click', () => {
    if (serial1.connected) serial1.send('M18');
    if (serial2.connected) serial2.send('M18');
  });

  $('btnEstop').addEventListener('click', () => {
    jobAbortFlag = true;
    if (serial1.connected) serial1.emergencyStop();
    if (serial2.connected) serial2.emergencyStop();
  });

  $('btnModeArticulated').addEventListener('click', () => setKinematicsMode('articulated'));
  $('btnModeScara').addEventListener('click', () => setKinematicsMode('scara'));
  if ($('btnSurfDesk')) $('btnSurfDesk').addEventListener('click', () => setDrawSurface('desk'));
  if ($('btnSurfWall')) $('btnSurfWall').addEventListener('click', () => setDrawSurface('wall'));
  if ($('gcodeSurfaceSelect')) $('gcodeSurfaceSelect').addEventListener('change', (e) => setDrawSurface(e.target.value));
  $('btnJogCartesian').addEventListener('click', () => setJogSpace('cartesian'));
  $('btnJogJoints').addEventListener('click', () => setJogSpace('joints'));
  $('btnJogWrist').addEventListener('click', () => setJogSpace('wrist'));

  if ($('btnViewStyle')) {
    $('btnViewStyle').addEventListener('click', () => {
      const st = visualizer.cycleRenderStyle();
      const lblMap = { blender3d: 'View: Blender 3D', hybrid: 'View: 3D X-Ray', skeleton: 'View: 2D Vectors' };
      $('btnViewStyle').textContent = lblMap[st] || 'View: Blender 3D';
    });
  }
  if ($('btnExplode3D')) {
    $('btnExplode3D').addEventListener('click', () => {
      const ef = visualizer.cycleExplodeFactor();
      const pct = Math.round(ef * 100);
      $('btnExplode3D').textContent = pct === 0 ? 'Explode: OFF' : `Explode: ${pct}%`;
      $('btnExplode3D').style.background = pct === 0 ? '' : 'rgba(245, 158, 11, 0.22)';
      if (pct > 0 && $('btnViewStyle')) {
        $('btnViewStyle').textContent = visualizer.renderStyle === 'hybrid' ? 'View: 3D X-Ray' : 'View: Blender 3D';
      }
    });
  }
  if ($('chkCollisionGuard')) {
    $('chkCollisionGuard').addEventListener('change', (e) => {
      collisionGuardEnabled = e.target.checked;
      blockedAttemptIk = null;
      currentCollision = evaluatePoseCollision(currentIk, cfg, getCollisionEnv());
      updateCollisionBadgesUi(currentCollision, false);
      updateGcodePreview();
      refreshUiReadouts();
    });
  }

  if ($('numSafetyMargin')) {
    $('numSafetyMargin').addEventListener('change', (e) => {
      safetyMarginMm = Math.max(0, Math.min(25, parseFloat(e.target.value) || 0));
      e.target.value = String(safetyMarginMm);
      blockedAttemptIk = null;
      currentCollision = evaluatePoseCollision(currentIk, cfg, getCollisionEnv());
      updateCollisionBadgesUi(currentCollision, false);
      updateGcodePreview();
      refreshUiReadouts();
    });
  }

  if ($('btnSyncUprightHome')) {
    $('btnSyncUprightHome').addEventListener('click', syncUprightCadHomeG92);
  }

  $('btnParkPose').addEventListener('click', goToParkPose);
  $('btnClearInk').addEventListener('click', () => visualizer.clearInk());
  $('btnPenToggle').addEventListener('click', () => {
    if (drawSurface === 'wall') {
      const nextY = isPenTouchingSurface(target) ? gcodeOrigin.y - 15 : gcodeOrigin.y;
      moveCartesian({ ...target, y: nextY, pitch: 0 }, { feedrate: 1800 });
    } else {
      moveCartesian({ ...target, z: target.z <= 1.0 ? 15 : 0, pitch: -90 }, { feedrate: 1800 });
    }
  });

  $('joySpeedRange').addEventListener('input', (e) => {
    joystick.speedMultiplier = parseFloat(e.target.value) || 1.0;
    $('joySpeedVal').textContent = `${joystick.speedMultiplier.toFixed(1)}x`;
  });
  $('gripperRange').addEventListener('input', (e) => setGripper(parseFloat(e.target.value)));

  // Tabs
  document.querySelectorAll('.tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.tab-btn').forEach((b) => b.classList.remove('active'));
      document.querySelectorAll('.tab-pane').forEach((p) => p.classList.remove('active'));
      btn.classList.add('active');
      $(btn.dataset.tab).classList.add('active');
      if (btn.dataset.tab === 'tabCad') setTimeout(() => stlViewer.resize(), 20);
      if (btn.dataset.tab === 'tabVision') refreshCameraDevices();
    });
  });

  // 6-DOF Cartesian + Orientation Sliders
  const bindCartControl = (sliderId, numId, axisKey) => {
    const onInput = (val) => {
      const num = parseFloat(val);
      if (Number.isNaN(num)) return;
      moveCartesian({ ...target, [axisKey]: num }, { realtime: true });
    };
    $(sliderId).addEventListener('input', (e) => onInput(e.target.value));
    $(numId).addEventListener('change', (e) => onInput(e.target.value));
  };
  bindCartControl('sliderCartX', 'numCartX', 'x');
  bindCartControl('sliderCartY', 'numCartY', 'y');
  bindCartControl('sliderCartZ', 'numCartZ', 'z');
  bindCartControl('sliderCartPitch', 'numCartPitch', 'pitch');
  bindCartControl('sliderCartRoll', 'numCartRoll', 'roll');
  bindCartControl('sliderCartW', 'numCartW', 'wrist');

  document.querySelectorAll('[data-pitch-preset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      moveCartesian({ ...target, pitch: parseFloat(btn.dataset.pitchPreset) }, { feedrate: 2000 });
    });
  });

  // 7th-Axis Ender-3 V-Slot Linear Rail Controls (Board #2: Z)
  if ($('chkRail7Enabled')) {
    $('chkRail7Enabled').addEventListener('change', (e) => {
      cfg.rail7.enabled = e.target.checked;
      moveCartesian(target, { skipSweep: true });
      updateGcodePreview();
    });
  }
  if ($('chkRail7AutoTrack')) {
    $('chkRail7AutoTrack').addEventListener('change', (e) => {
      cfg.rail7.autoTrack = e.target.checked;
      if (cfg.rail7.autoTrack) {
        moveCartesian(target, { skipSweep: true });
      }
      updateGcodePreview();
    });
  }
  if ($('selRail7Axis')) {
    $('selRail7Axis').addEventListener('change', (e) => {
      cfg.rail7.axis = e.target.value === 'y' ? 'y' : 'x';
      cfg.rail7.offsetMm = 0;
      goToParkPose();
      updateGcodePreview();
    });
  }
  const onManualRailInput = (val) => {
    const num = parseFloat(val);
    if (Number.isNaN(num)) return;
    moveDirectJoints({ ...currentIk.joints, j7: num }, { realtime: true, feedrate: 2600 });
  };
  if ($('sliderRailJ7')) $('sliderRailJ7').addEventListener('input', (e) => onManualRailInput(e.target.value));
  if ($('numRailJ7')) $('numRailJ7').addEventListener('change', (e) => onManualRailInput(e.target.value));

  document.querySelectorAll('[data-jog-rail]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const amt = parseFloat(btn.dataset.jogRail) || 0;
      const cur = cfg.rail7?.offsetMm || 0;
      moveDirectJoints({ ...currentIk.joints, j7: cur + amt }, { feedrate: 2400 });
    });
  });

  if ($('btnCenterRail7')) {
    $('btnCenterRail7').addEventListener('click', () => {
      moveDirectJoints({ ...currentIk.joints, j7: 0 }, { feedrate: 2400 });
    });
  }

  if ($('btnHomeRail7')) {
    $('btnHomeRail7').addEventListener('click', () => {
      const midZ = ((cfg.rail7?.travelMm || 235) * 0.5).toFixed(2);
      const railSerial = isOptionBHybrid() ? serial1 : serial2;
      const railBoardTag = isOptionBHybrid() ? 'Board #1 (Creality Z-STOP)' : 'Board #2 (Z-STOP)';
      if (railSerial.connected) {
        railSerial.send('G28 Z');
        railSerial.send(`G1 Z${midZ} F2400`);
        railSerial.log('sys', `Homed J7 Ender-3 Linear Rail (G28 Z on ${railBoardTag}) and centered at Z=${midZ}mm (0.0mm offset).`);
      } else {
        serial1.log('sys', `[Sim] Homed J7 Ender-3 Linear Rail on ${railBoardTag} -> centered at Z = ${midZ}mm (0.0mm offset).`);
      }
      moveDirectJoints({ ...currentIk.joints, j7: 0 }, { feedrate: 2400 });
    });
  }

  // Direct 6-Motor Bench Jog Buttons (J1..J6) — torque-matched feedrates for 60:1 J2 & 30:1 J1
  document.querySelectorAll('[data-jog-motor]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const axis = btn.dataset.jogMotor;
      const amt = parseFloat(btn.dataset.jogAmt);
      const curVal = currentIk.joints[axis] ?? 0;
      const safeFeed = axis === 'y' ? 720 : axis === 'x' ? 1200 : 1800;
      moveDirectJoints({ ...currentIk.joints, [axis]: curVal + amt }, { feedrate: safeFeed });
    });
  });

  if ($('btnSlowTestJ2')) {
    $('btnSlowTestJ2').addEventListener('click', () => {
      const steps = computeStepsPerUnit(cfg);
      if (!serial1.connected) {
        serial1.log('err', 'Connect Board #1 (Creality V4.2.7) at top header first (with 24V power ON) to run the J2 30-RPM Anti-Stall Test.');
        return;
      }
      serial1.log('sys', `Running J2 Shoulder 60:1 Ultra-Slow High-Torque Test (+4° / -4° @ F180 = 3 deg/s = 30 RPM motor shaft)...`);
      serial1.send('M211 S0');
      serial1.send(`M92 Y${steps.y}`);
      serial1.send('M203 Y16.00');
      serial1.send('M201 Y45');
      serial1.send('M204 P45 R45 T45');
      serial1.send('M205 Y0.50');
      serial1.send('M17');
      serial1.send('G91');
      serial1.send('G1 Y4 F180');
      serial1.send('M400');
      serial1.send('G1 Y-4 F180');
      serial1.send('M400');
      serial1.send('G90');
    });
  }

  // Waypoints
  $('btnRecordWaypoint').addEventListener('click', recordWaypoint);
  $('btnPlayWaypoints').addEventListener('click', playWaypoints);
  $('btnClearWaypoints').addEventListener('click', () => {
    jobAbortFlag = true;
    visualizer.teachWaypoints = [];
    renderWaypoints();
    visualizer.render();
  });

  // G-Code Plotter
  $('gcodeInput').value = SAMPLE_GCODE_PATTERNS.star;
  document.querySelectorAll('[data-sample]').forEach((btn) => {
    btn.addEventListener('click', () => {
      $('gcodeInput').value = SAMPLE_GCODE_PATTERNS[btn.dataset.sample] || '';
      if ($('gcodeScale')) $('gcodeScale').value = '1.0';
      if (btn.dataset.sample === 'wide_mural' && drawSurface === 'desk') {
        $('gcodeOriginX').value = '0';
        $('gcodeOriginY').value = '320';
      }
      updateGcodePreview();
    });
  });
  if ($('btnFitFullReach')) {
    $('btnFitFullReach').addEventListener('click', autoFitGcodeToFullReach);
  }
  if ($('gcodeScale')) {
    $('gcodeScale').addEventListener('change', updateGcodePreview);
    $('gcodeScale').addEventListener('input', updateGcodePreview);
  }
  $('gcodeFileInput').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    $('gcodeInput').value = await file.text();
    updateGcodePreview();
  });
  $('btnPreviewGcode').addEventListener('click', updateGcodePreview);
  $('btnRunGcode').addEventListener('click', runGcodeDrawing);
  $('btnStopGcode').addEventListener('click', () => { jobAbortFlag = true; });
  $('gcodeOriginX').addEventListener('change', updateGcodePreview);
  $('gcodeOriginY').addEventListener('change', updateGcodePreview);
  if ($('gcodeOriginZ')) $('gcodeOriginZ').addEventListener('change', updateGcodePreview);

  // AI Camera Controls
  $('btnStartCam').addEventListener('click', startUsbCamera);
  $('btnStopCam').addEventListener('click', stopUsbCamera);
  $('btnLookDownCam').addEventListener('click', () => {
    moveCartesian({ ...target, pitch: -90 }, { feedrate: 1800 });
  });

  // Geometry & 6-Axis M92 Config (matched 1:1 to 23-part Modular 2" PVC Blender CAD!)
  const updateGeo = () => {
    cfg.L1 = Math.max(40, parseFloat($('cfgL1').value) || 200);
    cfg.L2 = Math.max(40, parseFloat($('cfgL2').value) || 210);
    cfg.baseHeight = parseFloat($('cfgBaseH').value) || 280.1;
    cfg.toolOffsetZ = parseFloat($('cfgToolZ').value) || 61.3;
    if ($('cfgHeadNeck')) cfg.headNeck = parseFloat($('cfgHeadNeck').value) || 77.8;
    if ($('cfgLatOffset')) {
      const totalLat = parseFloat($('cfgLatOffset').value);
      if (!Number.isNaN(totalLat)) {
        cfg.wristOffsetX = totalLat - (cfg.forearmOffsetX ?? 2.5);
      }
    }
    if ($('cfgRailTravel')) {
      cfg.rail7.travelMm = Math.max(50, parseFloat($('cfgRailTravel').value) || 235);
    }
    cfg.linkageType = $('cfgLinkage').value;
    updatePvcCutReadout();
    moveCartesian(target);
    updateGcodePreview();
  };
  ['cfgL1', 'cfgL2', 'cfgBaseH', 'cfgToolZ', 'cfgHeadNeck', 'cfgLatOffset', 'cfgRailTravel', 'cfgLinkage'].forEach((id) => {
    if ($(id)) $(id).addEventListener('change', updateGeo);
  });

  ['ratioX', 'ratioY', 'ratioZ', 'ratioE', 'ratioJ5', 'ratioJ6', 'cfgRailM92', 'cfgZLead', 'invX', 'invY', 'invZ', 'invE', 'invJ5', 'invJ6', 'invJ7'].forEach((id) => {
    if ($(id)) $(id).addEventListener('change', () => {
      updateM92Table();
      moveCartesian(target);
    });
  });

  $('btnSendM92').addEventListener('click', () => {
    const steps = updateM92Table();
    if (isOptionBHybrid()) {
      const tmc = getSensorlessSettings();
      if (serial1.connected) {
        serial1.send(`M92 X${steps.x} Y${steps.y} Z${steps.j7}`);
        applyAntiStallMotionLimits(1);
      }
      if (serial2.connected) {
        serial2.send(`M92 X${steps.z} Y${steps.e} Z${steps.j5} E${steps.j6}`);
        applyAntiStallMotionLimits(2);
        serial2.send(`M906 X${tmc.j3Ma} Y${tmc.j4Ma} Z${tmc.j5Ma} E${tmc.j6Ma}`);
        serial2.send(`M914 X${tmc.sgJ3} Y${tmc.sgJ4} Z${tmc.sgJ5}`);
      }
      serial1.log('sys', `Applied Option B 7-Axis Config + Anti-Stall Limits: B1 Creality(M92 X${steps.x} Y${steps.y} Z${steps.j7}, M203 Y16, M205 Y0.50) | B2 SKR V3(M92 X${steps.z} Y${steps.e} Z${steps.j5} E${steps.j6}, M906 X${tmc.j3Ma} Y${tmc.j4Ma} Z${tmc.j5Ma} E${tmc.j6Ma}, M914 X${tmc.sgJ3} Y${tmc.sgJ4} Z${tmc.sgJ5})`);
      return;
    }
    if (serial1.connected) {
      serial1.send(`M92 X${steps.x} Y${steps.y} Z${steps.z} E${steps.e}`);
      applyAntiStallMotionLimits(1);
    }
    if (serial2.connected) {
      serial2.send(`M92 X${steps.j5} Y${steps.j6} Z${steps.j7}`);
      applyAntiStallMotionLimits(2);
    }
    serial1.log('sys', `Applied 7-Axis M92 + Anti-Stall Limits: B1(X${steps.x} Y${steps.y} Z${steps.z} E${steps.e}, M203 Y16, M205 Y0.50) | B2(X${steps.j5} Y${steps.j6} Z${steps.j7})`);
  });

  const triggerM122Check = () => {
    const uSer = getUartSerial();
    const bName = activeBoard?.uartBoardNum === 2 ? 'Board #2 (SKR Mini E3 V3.0)' : 'Board #1';
    if (!uSer.connected) {
      $('stepperDiagSummary').className = 'stepper-diag-summary lvl-warn';
      $('stepperDiagSummary').textContent = `Connect ${bName} first to read TMC2209 UART driver telemetry (M122).`;
      return;
    }
    uSer.checkStepperStatus();
  };
  if ($('btnCheckM122')) $('btnCheckM122').addEventListener('click', triggerM122Check);
  if ($('btnCfgCheckM122')) $('btnCfgCheckM122').addEventListener('click', triggerM122Check);

  if ($('btnApplySensorlessM914')) {
    $('btnApplySensorlessM914').addEventListener('click', () => {
      const tmc = getSensorlessSettings();
      if (serial2.connected) {
        serial2.send(`M906 X${tmc.j3Ma} Y${tmc.j4Ma} Z${tmc.j5Ma} E${tmc.j6Ma}`);
        serial2.send(`M914 X${tmc.sgJ3} Y${tmc.sgJ4} Z${tmc.sgJ5}`);
        serial2.log('sys', `Updated SKR Mini E3 V3 TMC2209 currents (M906 X${tmc.j3Ma} Y${tmc.j4Ma} Z${tmc.j5Ma} E${tmc.j6Ma}) & StallGuard4 thresholds (M914 X${tmc.sgJ3} Y${tmc.sgJ4} Z${tmc.sgJ5}).`);
      } else {
        serial1.log('sys', `[Sim] Prepared SKR Mini E3 V3 M906 (X${tmc.j3Ma} Y${tmc.j4Ma} Z${tmc.j5Ma} E${tmc.j6Ma}) & StallGuard4 M914 (X${tmc.sgJ3} Y${tmc.sgJ4} Z${tmc.sgJ5}). Connect Board #2 to transmit.`);
      }
    });
  }

  $('btnSaveEeprom').addEventListener('click', () => {
    if (serial1.connected) serial1.send('M500');
    if (serial2.connected) serial2.send('M500');
  });

  $('boardSelect').addEventListener('change', (e) => applyBoardProfile(e.target.value));
  $('cfgBoardSelect').addEventListener('change', (e) => applyBoardProfile(e.target.value));

  const triggerSpinTest6Axis = () => {
    if (!serial1.connected && !serial2.connected) {
      $('stepperDiagSummary').className = 'stepper-diag-summary lvl-warn';
      $('stepperDiagSummary').textContent = 'Connect Board #1 and/or Board #2 at the top header first (with 24V ON).';
      return;
    }
    $('stepperDiagSummary').className = 'stepper-diag-summary lvl-ok';
    $('stepperDiagSummary').textContent = isOptionBHybrid()
      ? 'Spin-testing connected axes (B1 Creality: J1, J2, J7 Rail | B2 SKR V3: J3, J4, J5, J6)...'
      : 'Spin-testing connected axes (J1..J4 on B1, J5..J7 on B2)...';
    if (serial1.connected) serial1.runSequentialSpinTest();
    if (serial2.connected) {
      if (isOptionBHybrid()) serial2.runActiveCoilCheck();
      else serial2.runSequentialSpinTest();
    }
  };
  $('btnDetectMotors').addEventListener('click', triggerSpinTest6Axis);
  $('btnCfgDetectMotors').addEventListener('click', triggerSpinTest6Axis);

  // Dual-Board Console
  const sendManual = () => {
    const val = $('consoleInput').value.trim();
    if (!val) return;
    const dest = $('consoleTargetSelect').value;
    if ((dest === 'b1' || dest === 'both') && serial1.connected) serial1.send(val);
    else if (dest === 'b1') serial1.log('err', 'Board #1 is not connected.');
    if ((dest === 'b2' || dest === 'both') && serial2.connected) serial2.send(val);
    else if (dest === 'b2') serial2.log('err', 'Board #2 is not connected.');
    $('consoleInput').value = '';
  };
  $('btnSendConsole').addEventListener('click', sendManual);
  $('consoleInput').addEventListener('keydown', (e) => { if (e.key === 'Enter') sendManual(); });
  $('btnClearConsole').addEventListener('click', () => { $('consoleLog').innerHTML = ''; });
  document.querySelectorAll('[data-raw-gcode]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const dest = $('consoleTargetSelect').value;
      if (dest !== 'b2') serial1.send(btn.dataset.rawGcode);
      if (dest !== 'b1' && serial2.connected) serial2.send(btn.dataset.rawGcode);
    });
  });
}

// 10. Initialize 22-Part 3D STL CAD Viewer
const stlViewer = new StlCadViewer($('stlPreviewCanvas'));
function initStlTab() {
  const sel = $('stlPartSelect');
  PRINTABLE_BASE_SHOULDER_PARTS.forEach((p, idx) => {
    const opt = document.createElement('option');
    opt.value = String(idx);
    opt.textContent = p.title;
    sel.appendChild(opt);
  });

  const selectPart = async (idx) => {
    const part = PRINTABLE_BASE_SHOULDER_PARTS[idx] || PRINTABLE_BASE_SHOULDER_PARTS[0];
    const url = `./stl/${part.file}?v=j2_beltlock_v32`;
    $('btnDownloadStl').href = url;
    $('btnDownloadStl').setAttribute('download', part.file);
    $('stlMaterialText').textContent = `Print: ${part.material}`;
    $('stlPartNotes').textContent = part.notes;
    try {
      const { triCount, bbox } = await stlViewer.loadStl(url, part.color);
      $('stlBboxBadge').textContent = `${bbox.x} × ${bbox.y} × ${bbox.z} mm (${triCount} tris)`;
    } catch (err) {
      $('stlBboxBadge').textContent = 'Open via http://localhost/roboticarm/';
    }
  };

  sel.addEventListener('change', (e) => selectPart(Number(e.target.value)));
  selectPart(0);
}

// Boot 6-Axis Cobot Studio
bindUi();
initStlTab();
applyBoardProfile(activeBoard.id);
updateM92Table();
updatePvcCutReadout();
currentCollision = evaluatePoseCollision(currentIk, cfg, getCollisionEnv());
updateCollisionBadgesUi(currentCollision, false);
updateGcodePreview();
refreshUiReadouts();

const bootParams = new URLSearchParams(window.location.search);
if (bootParams.get('surface') === 'wall') {
  setDrawSurface('wall');
  if (bootParams.get('touch') === '1') {
    moveCartesian({ ...target, y: gcodeOrigin.y, pitch: 0 }, { feedrate: 2000 });
  }
}

if (!SkrSerialController.isSupported()) {
  serial1.log('err', 'Web Serial API not detected. Open in Chrome or Microsoft Edge via http://localhost/roboticarm/.');
} else {
  serial1.log('sys', '6-Axis Tubular Cobot Studio ready! Connect Board #1 (COM A: J1–J4) & Board #2 (COM B: J5–J6 + Claw), or test in 6-DOF Simulation Mode.');
}
