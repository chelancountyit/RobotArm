# 7-Axis Mobile Modular 2" PVC Tubular Cobot Studio

Full 3D-printable CAD generator, 23-part `.STL` suite, and browser-based WebGL + Web Serial 7-DOF Inverse Kinematics Control Studio for a **7-Axis Mobile Tubular Collaborative Robot Arm** built around standard **2" Schedule 40 PVC** bicep/forearm links, tapered roller bearings (`32907` & `32906X`), planetary gearboxes (`MGL17-G10` & `MGL17-G20`), and an **Option B Hybrid Controller** (`Creality V4.2.7` + `BigTreeTech SKR Mini E3 V3.0`).

---

## Architecture Highlights

- **Option B Hybrid Dual-MCU Controller ("Zero Endstop Wires Inside the Arm")**
  - **Board #1 (`Creality V4.2.7` Silent — Tier 1 Base):** Drives `J1` Waist (`30:1`), `J2` Shoulder (`60:1` w/ anti-stall jerk/feedrate scaling), and `J7` Ender-3 V-Slot Linear Rail (`80 steps/mm`) with base microswitches.
  - **Board #2 (`BTT SKR Mini E3 V3.0` — Tier 2 Mezzanine):** Drives `J3` Elbow, `J4` Forearm Roll, `J5` Wrist Pitch, and `J6` Tool Flange (`3:1` GT2 closed-loop belts) using **`TMC2209` `StallGuard4` Sensorless Homing** against enclosed 3D-printed CAD hard-stoppers (`J3 ±155°`, `J4 ±165°`, `J5 ±157°`, `J6 ±166°`), plus Servo Claw on `PA1`.
- **Modular Standard 2" Schedule 40 PVC Links (`OD 60.33 mm`)**
  - Swap arm reach anytime by cutting two straight `2"` Schedule 40 PVC pipe sleeves (`78.0 mm` Bicep for `L1 = 200 mm`; `60.0 mm` Forearm for `L2 = 210 mm`) without reprinting any 3D joints.
- **Browser WebGL + Web Serial Control Studio (`index.html`)**
  - Real-time 7-DOF analytical/iterative Inverse Kinematics, Auto-Glide `J7` linear rail tracking, 3D capsule self-collision & floor/wall guard, Ground (`Z = 0`) & Vertical Wall (`Y`-plane) G-code plotter, UVC wrist AI camera viewer, and interactive 23-part `.STL` inspector.

---

## Repository Structure

- [`index.html`](index.html), [`css/`](css/), [`js/`](js/), [`assets/`](assets/) — Zero-dependency ES-module Web Serial + WebGL Cobot Studio (hostable via IIS, Nginx, Python `http.server`, or VS Code Live Server).
- [`stl/`](stl/) — Complete 23-part manifold 3D-printable `.STL` suite + master Blender `.blend` assemblies.
- [`cad/`](cad/) — Parametric Blender Python CAD generators (`generate_cobot_base_shoulder.py`, `generate_cobot_6axis_complete.py`, `export_cobot_smooth_webgl.py`).
- [`DUAL_CREALITY_427_WIRING_GUIDE.md`](DUAL_CREALITY_427_WIRING_GUIDE.md) — Complete Option B Hybrid & Dual-Creality 24V WAGO power, USB hub, stepper pinout, and sensorless homing guide.
- [`INVENTORY_AND_BOM.md`](INVENTORY_AND_BOM.md) — Full Bill of Materials, bearings, pulleys, belts, 2" PVC cut lengths, and M3/M4/M5 fastener schedule.
- [`IDEAS_AND_UPGRADES.md`](IDEAS_AND_UPGRADES.md) — Future expansion ideas and upgrades.
