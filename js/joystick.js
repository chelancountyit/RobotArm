/**
 * joystick.js
 * Unified proportional velocity controller supporting:
 *   1. Physical USB / Bluetooth Joysticks & Gamepads (Web Gamepad API)
 *   2. On-Screen Dual Spring-Return Virtual Thumbsticks (Mouse & Touch)
 */

export class JoystickController {
  constructor({
    leftPadEl,
    rightPadEl,
    onVelocityTick,
    onButtonAction,
    onGamepadStatus,
  } = {}) {
    this.leftPadEl = leftPadEl;
    this.rightPadEl = rightPadEl;
    this.onVelocityTick = onVelocityTick || (() => {});
    this.onButtonAction = onButtonAction || (() => {});
    this.onGamepadStatus = onGamepadStatus || (() => {});

    this.deadzone = 0.14;
    this.speedMultiplier = 1.0; // Scales mm/sec and deg/sec
    this.virtualLeft = { x: 0, y: 0, active: false };
    this.virtualRight = { x: 0, y: 0, active: false };

    this.prevButtons = [];
    this.activeGamepadName = null;
    this.lastTickTime = performance.now();
    this.running = false;

    if (this.leftPadEl) this.bindVirtualStick(this.leftPadEl, this.virtualLeft);
    if (this.rightPadEl) this.bindVirtualStick(this.rightPadEl, this.virtualRight);

    window.addEventListener('gamepadconnected', (e) => {
      this.activeGamepadName = e.gamepad.id;
      this.onGamepadStatus({ connected: true, id: e.gamepad.id, index: e.gamepad.index });
    });

    window.addEventListener('gamepaddisconnected', () => {
      this.activeGamepadName = null;
      this.onGamepadStatus({ connected: false, id: null });
    });
  }

  start() {
    if (this.running) return;
    this.running = true;
    this.lastTickTime = performance.now();
    requestAnimationFrame((t) => this.loop(t));
  }

  stop() {
    this.running = false;
  }

  bindVirtualStick(padEl, stateObj) {
    const knobEl = padEl.querySelector('.stick-knob');
    const updateFromEvent = (e) => {
      const rect = padEl.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const maxRadius = rect.width * 0.36;

      let dx = e.clientX - cx;
      let dy = e.clientY - cy;
      const dist = Math.hypot(dx, dy);
      if (dist > maxRadius) {
        dx = (dx / dist) * maxRadius;
        dy = (dy / dist) * maxRadius;
      }

      stateObj.x = +(dx / maxRadius).toFixed(3);
      stateObj.y = +(-dy / maxRadius).toFixed(3); // Up is +Y

      if (knobEl) {
        knobEl.style.transform = `translate(calc(-50% + ${dx.toFixed(1)}px), calc(-50% + ${dy.toFixed(1)}px))`;
      }
    };

    const resetStick = () => {
      stateObj.active = false;
      stateObj.x = 0;
      stateObj.y = 0;
      padEl.classList.remove('active');
      if (knobEl) {
        knobEl.style.transform = 'translate(-50%, -50%)';
      }
    };

    padEl.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      padEl.setPointerCapture(e.pointerId);
      stateObj.active = true;
      padEl.classList.add('active');
      updateFromEvent(e);
    });

    padEl.addEventListener('pointermove', (e) => {
      if (!stateObj.active) return;
      updateFromEvent(e);
    });

    padEl.addEventListener('pointerup', resetStick);
    padEl.addEventListener('pointercancel', resetStick);
  }

  applyDeadzone(val) {
    const abs = Math.abs(val);
    if (abs < this.deadzone) return 0;
    const rescaled = (abs - this.deadzone) / (1 - this.deadzone);
    // Slight quadratic curve for fine precision near center, full speed at edge
    const curved = 0.35 * rescaled + 0.65 * rescaled * rescaled;
    return Math.sign(val) * Math.min(1, curved);
  }

  readHardwareGamepad() {
    if (!navigator.getGamepads) return null;
    const pads = navigator.getGamepads();
    for (const gp of pads) {
      if (gp && gp.connected) {
        if (this.activeGamepadName !== gp.id) {
          this.activeGamepadName = gp.id;
          this.onGamepadStatus({ connected: true, id: gp.id, index: gp.index });
        }
        return gp;
      }
    }
    return null;
  }

  loop(now) {
    if (!this.running) return;
    const dt = Math.min(0.1, (now - this.lastTickTime) / 1000);
    this.lastTickTime = now;

    let lx = this.virtualLeft.x;
    let ly = this.virtualLeft.y;
    let rx = this.virtualRight.x;
    let ry = this.virtualRight.y;
    let gripperDelta = 0;

    const gp = this.readHardwareGamepad();
    if (gp) {
      const gx0 = this.applyDeadzone(gp.axes[0] || 0);
      const gy0 = this.applyDeadzone(-(gp.axes[1] || 0));
      const gx1 = this.applyDeadzone(gp.axes[2] || 0);
      const gy1 = this.applyDeadzone(-(gp.axes[3] || 0));

      if (Math.abs(gx0) > Math.abs(lx)) lx = gx0;
      if (Math.abs(gy0) > Math.abs(ly)) ly = gy0;
      if (Math.abs(gx1) > Math.abs(rx)) rx = gx1;
      if (Math.abs(gy1) > Math.abs(ry)) ry = gy1;

      // Analog Triggers LT (open) / RT (close) or Bumpers LB / RB
      const lt = gp.buttons[6] ? gp.buttons[6].value : 0;
      const rt = gp.buttons[7] ? gp.buttons[7].value : 0;
      const lb = gp.buttons[4] && gp.buttons[4].pressed ? 0.6 : 0;
      const rb = gp.buttons[5] && gp.buttons[5].pressed ? 0.6 : 0;
      gripperDelta = (rt + rb) - (lt + lb);

      // Edge-detected button presses
      const buttonMap = [
        { idx: 0, action: 'record_waypoint' }, // A / Cross
        { idx: 1, action: 'toggle_gripper' },  // B / Circle
        { idx: 2, action: 'park_home' },       // X / Square
        { idx: 3, action: 'toggle_jog_space' } // Y / Triangle
      ];

      for (const b of buttonMap) {
        const pressed = Boolean(gp.buttons[b.idx] && gp.buttons[b.idx].pressed);
        const wasPressed = Boolean(this.prevButtons[b.idx]);
        if (pressed && !wasPressed) {
          this.onButtonAction(b.action);
        }
        this.prevButtons[b.idx] = pressed;
      }

      // Update on-screen stick indicators if virtual pads aren't currently held
      if (!this.virtualLeft.active && this.leftPadEl) {
        const knob = this.leftPadEl.querySelector('.stick-knob');
        if (knob) knob.style.transform = `translate(calc(-50% + ${(gx0 * 34).toFixed(1)}px), calc(-50% + ${(-gy0 * 34).toFixed(1)}px))`;
      }
      if (!this.virtualRight.active && this.rightPadEl) {
        const knob = this.rightPadEl.querySelector('.stick-knob');
        if (knob) knob.style.transform = `translate(calc(-50% + ${(gx1 * 34).toFixed(1)}px), calc(-50% + ${(-gy1 * 34).toFixed(1)}px))`;
      }
    }

    const isMoving = Math.abs(lx) > 0.001 || Math.abs(ly) > 0.001 ||
                     Math.abs(rx) > 0.001 || Math.abs(ry) > 0.001 ||
                     Math.abs(gripperDelta) > 0.05;

    this.onVelocityTick({
      dt,
      lx,
      ly,
      rx,
      ry,
      gripperDelta,
      isMoving,
      speedMultiplier: this.speedMultiplier,
    });

    requestAnimationFrame((t) => this.loop(t));
  }
}
