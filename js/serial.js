/**
 * serial.js
 * Web Serial API driver tailored for BigTreeTech SKR Mini E3 (v1.2 / v2.0 / v3.0)
 * Supports Marlin, Klipper (serial bridge), and grblHAL with:
 *   - STM32 USB CDC DTR/RTS signal assertion
 *   - 'ok'-acknowledged flow control queue
 *   - Zero-lag single-slot overwrite buffer for live Joystick / Mouse jogging
 */

export class SkrSerialController {
  constructor({ onStatusChange, onLog, onFirmwareInfo, onRawLine } = {}) {
    this.port = null;
    this.reader = null;
    this.writer = null;
    this.connected = false;
    this.keepReading = false;

    this.rxBuffer = '';
    this.queue = [];
    this.latestJogCommand = null;
    this.inFlight = 0;
    this.maxInFlight = 2; // Keeps SKR planner smooth without rubber-band lag
    this.ackTimer = null;
    this.handshakeTimer = null;
    this.handshakeConfirmed = false;
    this.currentBaud = 115200;
    this.usbTag = 'Serial Port';
    this.firmwareName = '';
    this.boardName = 'Controller';
    this.hasUartDrivers = false;
    this.rxByteCount = 0;
    this.klipperBinaryDetected = false;

    this.onStatusChange = onStatusChange || (() => {});
    this.onLog = onLog || (() => {});
    this.onFirmwareInfo = onFirmwareInfo || (() => {});
    this.onRawLine = onRawLine || (() => {});

    if (typeof navigator !== 'undefined' && 'serial' in navigator) {
      navigator.serial.addEventListener('disconnect', (event) => {
        if (this.port && event.target === this.port) {
          this.log('sys', `USB cable disconnected from ${this.boardName}.`);
          this.cleanupDisconnect();
        }
      });
    }
  }

  setBoardProfile(profile) {
    if (!profile) return;
    this.boardName = profile.shortName || 'Controller';
    this.hasUartDrivers = Boolean(profile.hasUartDrivers);
  }

  static isSupported() {
    return typeof navigator !== 'undefined' && 'serial' in navigator;
  }

  log(type, text) {
    this.onLog({
      type, // 'tx' | 'rx' | 'sys' | 'err'
      text,
      time: new Date().toLocaleTimeString(),
    });
  }

  async connect(baudRate = 115200, autoInitRobot = true, existingPort = null) {
    if (!SkrSerialController.isSupported()) {
      const msg = 'Web Serial API requires Chrome or Microsoft Edge on localhost or HTTPS.';
      this.onStatusChange({ state: 'error', connected: false, step: 0, message: msg });
      throw new Error(msg);
    }

    if (this.connected) {
      await this.disconnect();
    }

    const baud = Number(baudRate) || 115200;
    this.currentBaud = baud;
    this.handshakeConfirmed = false;
    this.klipperBinaryDetected = false;
    this.rxByteCount = 0;
    this.firmwareName = '';

    if (existingPort) {
      this.port = existingPort;
    } else {
      // Stage 1: Waiting for user to pick COM port in browser dialog
      this.log('sys', 'Waiting for COM port selection in browser popup...');
      this.onStatusChange({
        state: 'selecting',
        connected: false,
        step: 1,
        baudRate: baud,
        message: `Step 1/3: Select your ${this.boardName} COM port in the browser popup...`,
      });

      try {
        this.port = await navigator.serial.requestPort();
      } catch (err) {
        if (err && err.name === 'NotFoundError') {
          const msg = 'Port selection cancelled — pick "USB Serial Device (COMx)" and click Connect.';
          this.log('sys', msg);
          this.onStatusChange({ state: 'cancelled', connected: false, step: 1, baudRate: baud, message: msg });
          return;
        }
        this.onStatusChange({ state: 'error', connected: false, step: 1, baudRate: baud, message: err.message });
        throw err;
      }
    }
    this.lastSelectedPort = this.port;

    const info = this.port.getInfo ? this.port.getInfo() : {};
    const isKlipperMcu = info.usbVendorId === 0x1d50 && info.usbProductId === 0x614e;
    const isCh340 = info.usbVendorId === 0x1a86; // CH340G used on Creality V4.2.2 / V4.2.7
    const isNonUsbCom = !info.usbVendorId;
    const chipLabel = isKlipperMcu
      ? ' [Klipper MCU]'
      : isCh340
        ? ' [CH340 / Creality]'
        : '';
    this.usbTag = info.usbVendorId
      ? `VID:0x${info.usbVendorId.toString(16).padStart(4, '0')} PID:0x${(info.usbProductId || 0).toString(16).padStart(4, '0')}${chipLabel}`
      : 'Motherboard Serial Port (Non-USB)';

    // Stage 2: Opening COM port & asserting STM32 DTR
    this.log('sys', `Opening ${this.usbTag} @ ${baud} baud...`);
    this.onStatusChange({
      state: 'opening',
      connected: false,
      step: 2,
      baudRate: baud,
      usbTag: this.usbTag,
      message: `Step 2/3: Opening ${this.usbTag} @ ${baud} baud...`,
    });

    try {
      await this.port.open({
        baudRate: baud,
        dataBits: 8,
        stopBits: 1,
        parity: 'none',
        flowControl: 'none',
      });
    } catch (err) {
      this.port = null;
      const friendly = /open|busy|denied|access/i.test(err.message)
        ? `Failed to open COM port (${err.message}). Close OrcaSlicer, BambuStudio, Cura, or other browser tabs holding COM4 open (or Disconnect the other board slot) and retry.`
        : `Failed to open COM port: ${err.message}`;
      this.onStatusChange({ state: 'error', connected: false, step: 2, baudRate: baud, message: friendly });
      throw new Error(friendly);
    }

    // STM32 Native USB CDC (SKR Mini E3) requires DTR=true; CH340G (Creality V4.2.7 / V4.2.2) works best with DTR=false, RTS=false
    // so CH341SER_A64 never holds auto-reset / modem flow lines asserted!
    try {
      if (isCh340) {
        await this.port.setSignals({ dataTerminalReady: false, requestToSend: false });
      } else {
        await this.port.setSignals({ dataTerminalReady: true, requestToSend: true });
      }
    } catch (_) {
      // Ignore if driver doesn't implement setSignals
    }

    this.writer = this.port.writable.getWriter();
    this.connected = true;
    this.keepReading = true;
    this.inFlight = 0;
    this.queue = [];
    this.latestJogCommand = null;

    // Stage 3: Handshaking with board firmware
    this.log('sys', `Port open (${this.usbTag} @ ${baud} baud). Waiting for ${this.boardName} firmware handshake...`);
    this.onStatusChange({
      state: 'handshaking',
      connected: true,
      step: 3,
      baudRate: baud,
      usbTag: this.usbTag,
      message: `Step 3/3: Port open (${this.usbTag}) — waiting for ${this.boardName} response (M115)...`,
    });

    // Start background RX loop
    this.readLoop();

    // Start handshake check; if default baud gets 0 reply on CH340/USB, auto-fallback between 115200 <-> 250000 once!
    if (this.handshakeTimer) clearTimeout(this.handshakeTimer);
    this.handshakeTimer = setTimeout(async () => {
      if (!this.connected || this.handshakeConfirmed) return;

      const altBaud = baud === 115200 ? 250000 : 115200;
      if (!this._triedAutoAltBaud && !isKlipperMcu && !isNonUsbCom && autoInitRobot) {
        this._triedAutoAltBaud = true;
        this.log('sys', `No reply @ ${baud} baud — automatically trying ${altBaud} baud on ${this.usbTag}...`);
        try {
          await this.reconnectWithBaud(altBaud, autoInitRobot);
          return;
        } catch (_) {}
      }
      this._triedAutoAltBaud = false;

      let warnMsg;
      if (isKlipperMcu || this.klipperBinaryDetected) {
        warnMsg = `Klipper MCU binary firmware detected on ${this.usbTag}! Klipper ignores direct USB G-code (M115). Flash a Creality V4.2.7 Marlin .bin via FAT32 MicroSD (use a unique filename like arm427_1.bin) for direct USB control.`;
      } else if (isNonUsbCom) {
        warnMsg = `Selected motherboard COM1 (not a USB board). Click Disconnect, then Connect and choose "USB-SERIAL CH340 (COM4)".`;
      } else {
        warnMsg = `CH340 USB (${this.usbTag}) opened @ 115200 & 250000 baud, but 0 G-code replies came from the STM32 processor. Check: (1) 24V power is ON, (2) click "Auto-Scan Bauds" to test Klipper/57600, or (3) flash Marlin .bin via MicroSD.`;
      }
      this.log('err', warnMsg);
      this.onStatusChange({
        state: 'no_response',
        connected: true,
        step: 3,
        baudRate: baud,
        altBaud,
        usbTag: this.usbTag,
        message: warnMsg,
      });
    }, isKlipperMcu ? 800 : 2800);

    // Wake line (\r\n for Marlin + CH340 compatibility) & initialize robot settings after short settle
    setTimeout(() => {
      if (!this.connected) return;
      this.writeRaw('\r\nM105\r\n', true);
      if (autoInitRobot) {
        this.initRobotMode();
      } else {
        this.send('M115');
      }
    }, 380);

    // CH340 / Creality boards sometimes take ~1.3s after port open before STM32 boot settles: retry wake ping
    setTimeout(() => {
      if (this.connected && !this.handshakeConfirmed && !isKlipperMcu) {
        this.writeRaw('\r\nM115\r\nM105\r\n', true);
      }
    }, 1450);
  }

  /**
   * Unlocks the SKR Mini E3 for 4-axis robotic arm operation:
   *  - G90: Absolute joint coordinates
   *  - M302 S0: Allow cold E-axis movement without hotend thermistor heating!
   *  - M211 S0: Disable 3D-printer bed box soft-limits so negative joint angles work
   *  - M115: Report firmware info
   */
  initRobotMode() {
    if (!this.connected) return;
    const cmds = this.hasUartDrivers ? 'G90, M302 S0, M211 S0, M115, M122' : 'G90, M302 S0, M211 S0, M115';
    this.log('sys', `Initializing ${this.boardName} for 4-Axis Robot Arm mode (${cmds})...`);
    this.send('G90');
    this.send('M302 S0');
    this.send('M211 S0');
    this.send('M115');
    if (this.hasUartDrivers) {
      this.send('M122');
    }
  }

  /**
   * Sequential visual spin test for standalone driver boards (like Creality V4.2.7 / V4.2.2)
   * Uses anti-stall jerk/feedrate scaling so high-ratio planetary joints (J1 30:1 & J2 60:1) spin smoothly instead of buzzing.
   */
  runSequentialSpinTest() {
    if (!this.connected) return false;
    this.log('sys', `Running sequential anti-stall motor spin test on ${this.boardName} (X -> Y -> Z -> E)...`);
    this.send('M302 S0');
    this.send('M211 S0');
    this.send('M203 X32.00 Y16.00 Z90.00 E90.00');
    this.send('M201 X90 Y45 Z300 E300');
    this.send('M204 P60 R60 T60');
    this.send('M205 X1.00 Y0.50 Z3.00 E3.00');
    this.send('M17');
    this.send('G91');
    const plan = [
      { axis: 'X', deg: 5, f: 600 },
      { axis: 'Y', deg: 4, f: 360 },
      { axis: 'Z', deg: 8, f: 900 },
      { axis: 'E', deg: 8, f: 900 },
    ];
    for (const step of plan) {
      this.send(`G1 ${step.axis}${step.deg} F${step.f}`);
      this.send(`G1 ${step.axis}-${step.deg} F${step.f}`);
      this.send('M400');
    }
    this.send('G90');
    return true;
  }

  /**
   * Passive TMC2209 UART & 12V/24V power diagnostic query (no motor movement)
   */
  checkStepperStatus() {
    if (!this.connected) return false;
    this.log('sys', 'Querying TMC2209 stepper driver states (M122)...');
    this.send('M122');
    return true;
  }

  /**
   * Active Coil Presence Test:
   * Temporarily switches TMC2209s to SpreadCycle current-sensing mode (M569 S0),
   * performs a tiny +/-1.5 unit zero-net micro-step pulse across X, Y, Z, E so
   * the TMC2209 open-load detectors (ola/olb) verify physical 4-wire motor plugs,
   * reads M122, then restores quiet StealthChop (M569 S1).
   */
  runActiveCoilCheck() {
    if (!this.connected) return false;
    this.log('sys', 'Running active TMC2209 coil test across X, Y, Z, E (+/-1.5 pulse + M122)...');
    this.send('M302 S0');
    this.send('M211 S0');
    this.send('M569 S0 X Y Z E');
    this.send('M17');
    this.send('G91');
    this.send('G1 X1.5 Y1.5 Z1.5 E1.5 F450');
    this.send('G1 X-1.5 Y-1.5 Z-1.5 E-1.5 F450');
    this.send('M400');
    this.send('G90');
    this.send('M122');
    this.send('M569 S1 X Y Z E');
    return true;
  }

  async reconnectWithBaud(newBaud, autoInitRobot = true) {
    const savedPort = this.port || this.lastSelectedPort || null;
    if (this.connected) {
      await this.disconnect();
    }
    return this.connect(newBaud, autoInitRobot, savedPort);
  }

  /**
   * Automatically sweeps common Marlin / Klipper / GRBL baud rates on the selected COM port.
   * Detects both ASCII G-code replies AND Klipper binary (0x05..0x7E) frames behind CH340 chips!
   */
  async autoScanBauds(onBaudSelected) {
    let targetPort = this.port || this.lastSelectedPort || null;
    if (!targetPort) {
      await this.connect(115200, true);
      if (this.handshakeConfirmed || !this.lastSelectedPort) return;
      targetPort = this.lastSelectedPort;
    }

    const candidateBauds = [250000, 115200, 57600, 500000, 9600];
    let totalBytesAcrossAll = 0;

    for (const baud of candidateBauds) {
      if (onBaudSelected) onBaudSelected(baud);
      if (this.connected) {
        await this.disconnect();
      }
      if (this.handshakeTimer) {
        clearTimeout(this.handshakeTimer);
        this.handshakeTimer = null;
      }

      this.log('sys', `[Auto-Scan] Probing ${this.boardName} @ ${baud} baud...`);
      await this.connect(baud, false, targetPort);
      // Cancel default 4s timeout during rapid scan
      if (this.handshakeTimer) {
        clearTimeout(this.handshakeTimer);
        this.handshakeTimer = null;
      }

      this.onStatusChange({
        state: 'handshaking',
        connected: true,
        step: 3,
        baudRate: baud,
        usbTag: this.usbTag,
        message: `Auto-Scanning COM port: testing ${baud} baud for Marlin / Klipper...`,
      });

      // Wait for CH340/STM32 settle, then send ASCII M115 + '~' (0x7E triggers Klipper binary NAK if Klipper is flashed!)
      await new Promise((r) => setTimeout(r, 450));
      if (this.handshakeConfirmed) {
        this.initRobotMode();
        return;
      }
      await this.writeRaw('\r\nM115\r\nM105\r\n', true);
      await new Promise((r) => setTimeout(r, 550));

      if (this.handshakeConfirmed) {
        this.log('sys', `[Auto-Scan] Found G-code firmware @ ${baud} baud!`);
        this.initRobotMode();
        return;
      }

      // Send framed 0x7E Klipper sync packet to trigger Klipper binary NAK if Klipper sits behind CH340!
      if (this.writer) {
        try {
          await this.writer.write(new Uint8Array([0x7e, 0x05, 0x10, 0x01, 0x00, 0x00, 0x7e, 0x0d, 0x0a]));
        } catch (_) {}
      }
      await this.writeRaw('M115\r\n', true);
      await new Promise((r) => setTimeout(r, 600));

      totalBytesAcrossAll += this.rxByteCount;

      if (this.handshakeConfirmed) {
        this.log('sys', `[Auto-Scan] Found G-code firmware @ ${baud} baud!`);
        this.initRobotMode();
        return;
      }

      if (this.klipperBinaryDetected) {
        const msg = `CONFIRMED: ${this.boardName} replied with Klipper binary frames @ ${baud} baud! Even behind its CH340 USB chip, this board currently has Klipper flashed on it. Flash a ${this.boardName} Marlin .bin via microSD card for direct Windows USB G-code.`;
        this.log('err', msg);
        this.onStatusChange({
          state: 'no_response',
          connected: true,
          step: 3,
          baudRate: baud,
          usbTag: this.usbTag,
          message: msg,
        });
        return;
      }
    }

    const finalMsg = totalBytesAcrossAll === 0
      ? `Auto-Scan tested 250000, 115200, 57600, 500000, 9600 baud — 0 bytes came back from the board's processor. (1) Turn ON 12V/24V main power (USB 5V alone often under-powers the 4.2.7 MCU), or (2) flash ${this.boardName} Marlin .bin via microSD.`
      : `Auto-Scan received ${totalBytesAcrossAll} non-G-code bytes across bauds (likely Klipper binary or bootloader). Turn on 12V/24V power or flash ${this.boardName} Marlin .bin via microSD.`;

    this.log('err', finalMsg);
    this.onStatusChange({
      state: 'no_response',
      connected: true,
      step: 3,
      baudRate: this.currentBaud,
      usbTag: this.usbTag,
      message: finalMsg,
    });
  }

  async disconnect() {
    this.keepReading = false;
    this.clearQueue();

    try {
      if (this.reader) {
        await this.reader.cancel();
      }
    } catch (_) {}

    await this.cleanupDisconnect();
  }

  async cleanupDisconnect() {
    this.keepReading = false;
    this.connected = false;
    this.handshakeConfirmed = false;
    if (this.handshakeTimer) {
      clearTimeout(this.handshakeTimer);
      this.handshakeTimer = null;
    }
    this.clearQueue();

    try {
      if (this.reader) {
        this.reader.releaseLock();
      }
    } catch (_) {}
    this.reader = null;

    try {
      if (this.writer) {
        this.writer.releaseLock();
      }
    } catch (_) {}
    this.writer = null;

    try {
      if (this.port) {
        await this.port.close();
      }
    } catch (_) {}
    this.port = null;

    this.onStatusChange({
      state: 'disconnected',
      connected: false,
      step: 0,
      message: 'Disconnected (Simulation Mode active).',
    });
  }

  clearQueue() {
    this.queue = [];
    this.latestJogCommand = null;
    this.inFlight = 0;
    if (this.ackTimer) {
      clearTimeout(this.ackTimer);
      this.ackTimer = null;
    }
  }

  /**
   * Emergency stop: flushes pending browser moves and sends M410 (Quickstop)
   */
  emergencyStop() {
    this.clearQueue();
    if (this.connected) {
      this.log('err', 'QUICKSTOP triggered! Flushing queue & sending M410 + M18...');
      this.writeRaw('M410\nM18\n');
    }
  }

  /**
   * Enqueues a standard G-code command (guaranteed ordered execution, e.g. G-code file or setup)
   */
  send(command, { silent = false } = {}) {
    const clean = this.stripComments(command);
    if (!clean) return Promise.resolve(false);

    if (!this.connected) {
      if (!silent) {
        this.log('err', `Not connected (skipped: ${clean})`);
      }
      return Promise.resolve(false);
    }

    return new Promise((resolve) => {
      this.queue.push({ cmd: clean, silent, resolve });
      this.pumpQueue();
    });
  }

  /**
   * Zero-lag live jog slot for Joystick / Mouse control:
   * Overwrites any unsent jog move so old targets never pile up in a queue!
   */
  sendRealtimeMove(command) {
    if (!this.connected) return;
    const clean = this.stripComments(command);
    if (!clean) return;
    this.latestJogCommand = clean;
    this.pumpQueue();
  }

  stripComments(line) {
    if (!line) return '';
    const semi = line.indexOf(';');
    return (semi >= 0 ? line.slice(0, semi) : line).trim();
  }

  pumpQueue() {
    if (!this.connected || !this.writer) return;

    while (this.inFlight < this.maxInFlight) {
      // Ordered commands take priority over live jog slot
      if (this.queue.length > 0) {
        const item = this.queue.shift();
        this.inFlight++;
        this.writeRaw(item.cmd + '\r\n', item.silent);
        item.resolve(true);
        this.armAckWatchdog();
      } else if (this.latestJogCommand) {
        const jogCmd = this.latestJogCommand;
        this.latestJogCommand = null;
        this.inFlight++;
        this.writeRaw(jogCmd + '\r\n', true); // Silent in console by default to avoid spam
        this.armAckWatchdog();
      } else {
        break;
      }
    }
  }

  armAckWatchdog() {
    if (this.ackTimer) clearTimeout(this.ackTimer);
    // Recover gracefully if firmware doesn't emit 'ok' within 2.5s
    this.ackTimer = setTimeout(() => {
      if (this.inFlight > 0) {
        this.inFlight = Math.max(0, this.inFlight - 1);
        this.pumpQueue();
      }
    }, 2500);
  }

  async writeRaw(data, silent = false) {
    if (!this.writer) return;
    const bytes = new TextEncoder().encode(data);
    try {
      await this.writer.write(bytes);
      if (!silent) {
        const trimmed = data.trim();
        if (trimmed) this.log('tx', trimmed);
      }
    } catch (err) {
      this.log('err', `Serial TX error: ${err.message}`);
    }
  }

  async readLoop() {
    const decoder = new TextDecoder();
    while (this.port && this.port.readable && this.keepReading) {
      try {
        this.reader = this.port.readable.getReader();
        while (this.keepReading) {
          const { value, done } = await this.reader.read();
          if (done) break;
          if (value) {
            this.rxByteCount += value.length;
            // Check for Klipper MCU 5-byte binary NAK/ACK frame: [0x05, 0x10..0x1F, crcHi, crcLo, 0x7E]
            for (let i = 0; i + 4 < value.length; i++) {
              if (value[i] === 0x05 && (value[i + 1] & 0xf0) === 0x10 && value[i + 4] === 0x7e) {
                this.klipperBinaryDetected = true;
              }
            }
            this.rxBuffer += decoder.decode(value, { stream: true });
            this.processRxBuffer();
          }
        }
      } catch (err) {
        if (this.keepReading) {
          this.log('err', `Serial RX error: ${err.message}`);
        }
        break;
      } finally {
        try {
          if (this.reader) this.reader.releaseLock();
        } catch (_) {}
        this.reader = null;
      }
    }
  }

  processRxBuffer() {
    const lines = this.rxBuffer.split(/\r?\n/);
    this.rxBuffer = lines.pop() || '';

    for (const rawLine of lines) {
      this.onRawLine(rawLine);
      const line = rawLine.trim();
      if (!line) continue;

      if (!this.handshakeConfirmed) {
        this._triedAutoAltBaud = false;
        this.handshakeConfirmed = true;
        if (this.handshakeTimer) {
          clearTimeout(this.handshakeTimer);
          this.handshakeTimer = null;
        }
        this.onStatusChange({
          state: 'online',
          connected: true,
          step: 4,
          baudRate: this.currentBaud,
          usbTag: this.usbTag,
          firmwareName: this.firmwareName,
          message: `${this.boardName} Online (${this.usbTag} @ ${this.currentBaud} baud) — firmware replied!`,
        });
      }

      const lower = line.toLowerCase();
      if (lower === 'ok' || lower.startsWith('ok ')) {
        this.inFlight = Math.max(0, this.inFlight - 1);
        if (this.ackTimer) {
          clearTimeout(this.ackTimer);
          this.ackTimer = null;
        }
        // Only log 'ok' if it carries extra payload (like temperature/position data)
        if (line.length > 3) {
          this.log('rx', line);
        }
        this.pumpQueue();
      } else {
        if (line.includes('FIRMWARE_NAME:')) {
          const fwMatch = line.match(/FIRMWARE_NAME:([^\s]+)/);
          this.firmwareName = fwMatch ? fwMatch[1] : 'Marlin';
          this.onFirmwareInfo(line);
          this.onStatusChange({
            state: 'online',
            connected: true,
            step: 4,
            baudRate: this.currentBaud,
            usbTag: this.usbTag,
            firmwareName: this.firmwareName,
            message: `${this.boardName} Online — ${this.firmwareName} (${this.usbTag} @ ${this.currentBaud} baud)`,
          });
        }
        if (lower.startsWith('error:') || lower.startsWith('!!')) {
          this.log('err', line);
          this.inFlight = Math.max(0, this.inFlight - 1);
          this.pumpQueue();
        } else {
          this.log('rx', line);
        }
      }
    }
  }
}
