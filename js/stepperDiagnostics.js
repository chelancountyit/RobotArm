/**
 * stepperDiagnostics.js
 * Parses Marlin M122 (TMC2209 UART & DRV_STATUS) diagnostics to determine for X, Y, Z, E:
 *   1. Whether 12V/24V VMOT power & TMC2209 UART communication are online ("OK" vs "Error: All LOW")
 *   2. Whether physical 4-wire stepper motor coils (Phase A & Phase B) are plugged in or unplugged (ola / olb)
 *   3. Hardware short-circuit (s2ga / s2gb / s2vsa / s2vsb) or over-temperature (ot / otpw) faults
 *   4. Configured current (mA) and holding torque state (Enabled)
 */

const AXES = ['x', 'y', 'z', 'e'];

function createDefaultAxisState(axis) {
  return {
    axis,
    uartOk: null,       // true | false | null
    uartRaw: '',        // 'OK' | 'Error: All LOW' | ...
    enabled: null,      // true | false | null
    setCurrentMa: null, // Target mA
    rmsCurrentMa: null, // Actual RMS mA
    ola: false,         // Open Load Coil A (unplugged / broken wire)
    olb: false,         // Open Load Coil B (unplugged / broken wire)
    s2ga: false,        // Short to GND Coil A
    s2gb: false,        // Short to GND Coil B
    s2vsa: false,       // Short to Supply Coil A
    s2vsb: false,       // Short to Supply Coil B
    otpw: false,        // Over-temp warning
    ot: false,          // Over-temp shutdown
    stst: false,        // Standstill flag
    csActual: null,     // Actual current scale 0..31
    coilTested: false,  // True after active SpreadCycle micro-pulse test
    status: 'unknown',  // 'unknown'|'checking'|'no_vmot'|'uart_err'|'short_fault'|'open_coil'|'driver_ok'|'motor_ok'|'unsupported'
    badge: 'Unchecked',
    detail: 'Connect SKR Mini E3 to check stepper motor status.',
  };
}

function expandTabs(str, tabSize = 8) {
  let out = '';
  for (const ch of str) {
    if (ch === '\t') {
      const pad = tabSize - (out.length % tabSize);
      out += ' '.repeat(pad);
    } else {
      out += ch;
    }
  }
  return out;
}

export class StepperDiagnosticsParser {
  constructor({ onUpdate } = {}) {
    this.onUpdate = onUpdate || (() => {});
    this.axes = {
      x: createDefaultAxisState('x'),
      y: createDefaultAxisState('y'),
      z: createDefaultAxisState('z'),
      e: createDefaultAxisState('e'),
    };
    this.colPositions = null; // [{ axis: 'x', col: 16 }, ...]
    this.m122Supported = true;
    this.activeCoilTestPending = false;
    this.lastCheckedAt = null;
  }

  reset() {
    for (const a of AXES) {
      this.axes[a] = createDefaultAxisState(a);
    }
    this.colPositions = null;
    this.m122Supported = true;
    this.activeCoilTestPending = false;
    this.emitUpdate();
  }

  markChecking({ activeCoilTest = false } = {}) {
    this.activeCoilTestPending = activeCoilTest;
    for (const a of AXES) {
      this.axes[a].status = 'checking';
      this.axes[a].badge = activeCoilTest ? 'Testing Coils...' : 'Checking...';
      if (activeCoilTest) {
        this.axes[a].ola = false;
        this.axes[a].olb = false;
      }
    }
    this.emitUpdate();
  }

  normalizeAxisKey(token) {
    const up = token.toUpperCase();
    if (up === 'X') return 'x';
    if (up === 'Y') return 'y';
    if (up === 'Z') return 'z';
    if (up === 'E' || up === 'E0') return 'e';
    return null;
  }

  /**
   * Feed every raw RX line (BEFORE .trim() strips leading tabs!) from SKR Mini E3
   */
  feedRawLine(rawLine) {
    if (!rawLine) return;
    const expanded = expandTabs(rawLine.replace(/\r$/, ''), 8);
    const trimmed = expanded.trim();
    if (!trimmed) return;

    // 1. Detect standalone drivers (e.g. Creality 4.2.7 TMC2225) where UART M122 isn't used
    if (/Unknown command:.*"M122"/i.test(trimmed)) {
      this.m122Supported = false;
      for (const a of AXES) {
        this.axes[a].status = 'driver_ok';
        this.axes[a].badge = 'Standalone Ready';
        this.axes[a].detail = 'Standalone Silent Driver (e.g. Creality 4.2.7 TMC2225 — no UART wire). Ready to jog with 12V/24V ON!';
      }
      this.emitUpdate();
      return;
    }

    // 2. Detect M122 Column Header Row: e.g. "        X   Y   Z   E" or "DRVSTATUS   X   Y   Z   E"
    const headerCheck = trimmed.replace(/^DRVSTATUS\s+/i, '');
    const headerTokens = headerCheck.split(/\s+/);
    if (
      headerTokens.length >= 3 &&
      headerTokens.every((t) => this.normalizeAxisKey(t) !== null)
    ) {
      const cols = [];
      const regex = /\b(X|Y|Z|E0|E)\b/g;
      let match;
      const startOffset = /^DRVSTATUS/i.test(trimmed) ? expanded.toUpperCase().indexOf('DRVSTATUS') + 9 : 0;
      regex.lastIndex = startOffset;
      while ((match = regex.exec(expanded)) !== null) {
        const key = this.normalizeAxisKey(match[1]);
        if (key) {
          cols.push({ axis: key, col: match.index });
        }
      }
      if (cols.length >= 3) {
        this.colPositions = cols;
      }
      return;
    }

    // 3. Parse "Testing X connection... OK" / "Testing E connection... Error: All LOW"
    const testMatch = trimmed.match(/^Testing\s+(X|Y|Z|E0|E)\s+connection\.\.\.\s*(.+)$/i);
    if (testMatch) {
      const key = this.normalizeAxisKey(testMatch[1]);
      const resultText = testMatch[2].trim();
      if (key) {
        const st = this.axes[key];
        st.uartRaw = resultText;
        st.uartOk = /^OK$/i.test(resultText);
        if (this.activeCoilTestPending) {
          st.coilTested = true;
        }
        this.lastCheckedAt = new Date().toLocaleTimeString();
        this.recomputeAxisSummary(key);
        // Once E finishes, M122 report is complete
        if (key === 'e') {
          this.activeCoilTestPending = false;
        }
        this.emitUpdate();
      }
      return;
    }

    // 4. Parse 32-bit TMC2209 DRV_STATUS register dump: "    X   0xC0:11:00:40"
    const regMatch = trimmed.match(/^(X|Y|Z|E0|E)\s+0x([0-9A-Fa-f]{2}):([0-9A-Fa-f]{2}):([0-9A-Fa-f]{2}):([0-9A-Fa-f]{2})$/);
    if (regMatch) {
      const key = this.normalizeAxisKey(regMatch[1]);
      if (key) {
        const b3 = parseInt(regMatch[2], 16); // Bits 31..24
        const b2 = parseInt(regMatch[3], 16); // Bits 23..16
        const b1 = parseInt(regMatch[4], 16); // Bits 15..8
        const b0 = parseInt(regMatch[5], 16); // Bits 7..0
        const allZero = (b3 | b2 | b1 | b0) === 0;
        const allHigh = (b3 & b2 & b1 & b0) === 0xff;

        const st = this.axes[key];
        if (!allZero && !allHigh) {
          st.stst = Boolean(b3 & 0x80);
          st.csActual = b2 & 0x1f;
          st.olb = Boolean(b0 & 0x80);
          st.ola = Boolean(b0 & 0x40);
          st.s2vsb = Boolean(b0 & 0x20);
          st.s2vsa = Boolean(b0 & 0x10);
          st.s2gb = Boolean(b0 & 0x08);
          st.s2ga = Boolean(b0 & 0x04);
          st.ot = Boolean(b0 & 0x02);
          st.otpw = Boolean(b0 & 0x01);
          this.recomputeAxisSummary(key);
          this.emitUpdate();
        }
      }
      return;
    }

    // 5. Parse M906 current settings from M503 if emitted (e.g. "M906 X580 Y580 Z580")
    if (/^M906\b/i.test(trimmed)) {
      for (const code of ['X', 'Y', 'Z', 'E']) {
        const m = trimmed.match(new RegExp(`\\b${code}(\\d+)`, 'i'));
        if (m) {
          this.axes[code.toLowerCase()].setCurrentMa = parseInt(m[1], 10);
        }
      }
      this.emitUpdate();
      return;
    }

    // 6. Parse Columnar Table Rows using recorded column positions
    if (!this.colPositions || this.colPositions.length === 0) return;

    const rowDefs = [
      { prefix: 'Enabled', type: 'bool', field: 'enabled' },
      { prefix: 'Set current', type: 'int', field: 'setCurrentMa' },
      { prefix: 'RMS current', type: 'int', field: 'rmsCurrentMa' },
      { prefix: 'stst', type: 'flag', field: 'stst' },
      { prefix: 'olb', type: 'flag', field: 'olb' },
      { prefix: 'ola', type: 'flag', field: 'ola' },
      { prefix: 's2gb', type: 'flag', field: 's2gb' },
      { prefix: 's2ga', type: 'flag', field: 's2ga' },
      { prefix: 's2vsb', type: 'flag', field: 's2vsb' },
      { prefix: 's2vsa', type: 'flag', field: 's2vsa' },
      { prefix: 'otpw', type: 'flag', field: 'otpw' },
      { prefix: 'ot', type: 'flag', field: 'ot' },
    ];

    for (const def of rowDefs) {
      if (
        trimmed === def.prefix ||
        (trimmed.startsWith(def.prefix) && /\s/.test(trimmed[def.prefix.length] || ' '))
      ) {
        this.parseAlignedRow(expanded, def);
        break;
      }
    }
  }

  parseAlignedRow(expandedLine, def) {
    const labelIdx = expandedLine.indexOf(def.prefix);
    const afterLabelStart = labelIdx + def.prefix.length;

    if (def.type === 'flag') {
      // Clear flag on all mapped columns first; only columns containing '*' or '1' get set true
      for (const c of this.colPositions) {
        this.axes[c.axis][def.field] = false;
      }
    }

    const tokenRegex = /\S+/g;
    tokenRegex.lastIndex = afterLabelStart;
    let m;
    while ((m = tokenRegex.exec(expandedLine)) !== null) {
      const col = m.index;
      const valStr = m[0];
      const nearest = this.findNearestAxis(col);
      if (!nearest) continue;

      const st = this.axes[nearest];
      if (def.type === 'flag') {
        st[def.field] = valStr === '*' || valStr === '1' || valStr.toLowerCase() === 'true';
      } else if (def.type === 'bool') {
        st[def.field] = valStr.toLowerCase() === 'true' || valStr === '1';
      } else if (def.type === 'int') {
        const n = parseInt(valStr, 10);
        if (!Number.isNaN(n)) st[def.field] = n;
      }
    }
  }

  findNearestAxis(col) {
    if (!this.colPositions || !this.colPositions.length) return null;
    let bestAxis = null;
    let bestDist = Infinity;
    for (const c of this.colPositions) {
      const d = Math.abs(col - c.col);
      if (d < bestDist) {
        bestDist = d;
        bestAxis = c.axis;
      }
    }
    return bestDist <= 6 ? bestAxis : null;
  }

  recomputeAxisSummary(key) {
    const st = this.axes[key];
    const maText = st.setCurrentMa ? `${st.setCurrentMa}mA` : '';

    if (st.uartOk === false) {
      if (/all low/i.test(st.uartRaw)) {
        st.status = 'no_vmot';
        st.badge = 'No 12V/24V';
        st.detail = 'TMC2209 unpowered (All LOW) — turn ON 12V/24V main power supply.';
      } else {
        st.status = 'uart_err';
        st.badge = 'UART Error';
        st.detail = `TMC2209 UART failed (${st.uartRaw}).`;
      }
      return;
    }

    if (st.s2ga || st.s2gb || st.s2vsa || st.s2vsb) {
      st.status = 'short_fault';
      st.badge = 'COIL SHORT!';
      st.detail = 'Motor phase short-circuit detected! Power OFF and check 4-pin motor wires.';
      return;
    }

    if (st.ot) {
      st.status = 'short_fault';
      st.badge = 'OVERTEMP!';
      st.detail = 'TMC2209 thermal shutdown! Lower mA current or add cooling fan.';
      return;
    }

    if (st.ola || st.olb) {
      const which = st.ola && st.olb ? 'Coils A & B' : st.ola ? 'Coil A' : 'Coil B';
      st.status = 'open_coil';
      st.badge = 'Unplugged / Open';
      st.detail = `Open circuit on ${which} — motor not plugged in or loose 4-pin connector.`;
      return;
    }

    if (st.uartOk === true) {
      if (st.coilTested || st.enabled === true) {
        st.status = 'motor_ok';
        st.badge = maText ? `Motor OK (${maText})` : 'Motor Connected';
        st.detail = `TMC2209 OK & both coils closed${maText ? ` @ ${maText}` : ''}${st.enabled ? ' (Holding)' : ''}.`;
      } else {
        st.status = 'driver_ok';
        st.badge = maText ? `Driver OK (${maText})` : 'Driver Ready';
        st.detail = '12V/24V & TMC2209 UART OK (coils idle — click "Detect Motors" to test plugs).';
      }
    }
  }

  getOverallSummary() {
    const vals = AXES.map((a) => this.axes[a]);
    if (vals.every((v) => v.status === 'unknown')) {
      return { level: 'idle', text: 'Connect SKR Mini E3 to check stepper drivers & motor plugs.' };
    }
    if (vals.some((v) => v.status === 'checking')) {
      return { level: 'checking', text: 'Querying TMC2209 drivers & testing motor coils...' };
    }
    if (vals.every((v) => v.status === 'no_vmot')) {
      return {
        level: 'warn',
        text: 'USB brain is connected, but 12V/24V Motor Power is OFF (TMC2209 All LOW). Turn on 12V/24V PSU to power steppers.',
      };
    }
    const shorts = vals.filter((v) => v.status === 'short_fault');
    if (shorts.length > 0) {
      return {
        level: 'err',
        text: `SHORT/THERMAL FAULT on ${shorts.map((s) => s.axis.toUpperCase()).join(', ')}! Turn off power and check motor wiring.`,
      };
    }
    const open = vals.filter((v) => v.status === 'open_coil');
    const ok = vals.filter((v) => v.status === 'motor_ok');
    if (open.length > 0) {
      return {
        level: 'warn',
        text: `Connected: ${ok.map((s) => s.axis.toUpperCase()).join(', ') || 'None'} | Unplugged / Open Coil: ${open.map((s) => s.axis.toUpperCase()).join(', ')}`,
      };
    }
    if (ok.length === 4) {
      return { level: 'ok', text: 'All 4 stepper motors (X, Y, Z, E) verified connected & powered!' };
    }
    if (!this.m122Supported) {
      return {
        level: 'ok',
        text: 'Standalone Silent Drivers detected (Creality 4.2.7 TMC2225). Turn on 12V/24V power and use Direct Motor Test (X/Y/Z/E) to verify spin!',
      };
    }
    if (vals.every((v) => v.status === 'driver_ok' || v.status === 'motor_ok')) {
      return {
        level: 'ok',
        text: '12V/24V & all 4 TMC2209 drivers online. Click "Detect Motors" to verify which 4-pin motor cables are plugged in.',
      };
    }
    if (vals.some((v) => v.status === 'unsupported')) {
      return {
        level: 'warn',
        text: 'Firmware does not have M122 (TMC_DEBUG) compiled in. Use Direct Motor Test buttons to verify motor spin.',
      };
    }
    return { level: 'idle', text: 'Stepper diagnostics updated.' };
  }

  emitUpdate() {
    this.onUpdate({
      axes: this.axes,
      summary: this.getOverallSummary(),
      lastCheckedAt: this.lastCheckedAt,
      m122Supported: this.m122Supported,
    });
  }
}
