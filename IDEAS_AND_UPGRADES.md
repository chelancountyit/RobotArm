# 6-Axis Tubular Cobot — Ideas & Future Upgrades Backlog

**Master Google Docs Engineering Wiki:** https://docs.google.com/document/d/1mNss5OPSqA2xXvm-xC6Bl1gdlHypglXKiqn8AFpvPpc/edit

---

## Idea 1: [IMPLEMENTED!] Modular `2"` Schedule 40 PVC Pipe Bicep (`L1`) & Forearm (`L2`) Slip-Socket Upgrade

> **Status: LIVE in CAD (`Parts 11, 12, 16A, 16B`) & Web Studio (`?v=pvc2in_v28`)!**
> - **Bicep (`L1 = 200.0 mm` default):** Cut **`78.0 mm` (`3.07"`)** of standard `2"` Schedule 40 PVC pipe (`PVC_Bicep = L1 - 122.0 mm`, `20.0 mm` engagement in `Part 11` & `Part 12` + `4× M3 × 10 mm` radial screws per collar).
> - **Forearm (`L2 = 210.0 mm` default):** Cut **`60.0 mm` (`2.36"`)** of standard `2"` Schedule 40 PVC pipe (`PVC_Forearm = L2 - 150.0 mm`, `20.0 mm` engagement in `Part 16A` & `Part 16B` + `4× M3 × 10 mm` radial screws per collar).
> - Both downward sockets (`Part 12` & `Part 16B`) feature an **exact `45.0°` self-supporting conical PVC stop** so they print upright with **ZERO internal socket supports**!

### Concept
Replace the printed mid-span cylindrical tubes of the **Bicep (`L1`)** and **Forearm (`L2`)** with cut-to-length **standard US `2"` Schedule 40 PVC pipe** slipping into `3D`-printed female joint sockets.

### Mechanical Specifications
- **Standard `2"` Schedule 40 PVC Pipe (`ASTM D1785`):**
  - **Outside Diameter (`OD`):** `2.375 in = 60.33 mm` *(identical across Schedule 40, Schedule 80, and Class 200 `2"` IPS pipe)*
  - **Inside Diameter (`ID`):** `2.067 in = 52.50 mm` (`3.91 mm` wall thickness, `2,165 mm²` snag-free central cable bore)
  - **Linear Mass:** `~0.65 g/mm` (`~72 g` for a `110 mm` section)
- **Printed Slip-Over Socket Geometry (`Ø 60.80 mm` ID × `22.0 mm` Depth):**
  - **Bicep (`L1`):**
    - **`Part 11` (`J2` Shoulder Hub):** Add upward `Ø 60.80 mm × 22 mm` female PVC socket (`5.6 mm` wall inside `Ø 72 mm` collar) + `4× M3 × 8 mm` radial lock screws.
    - **`Part 12` (`J3` `32907` Elbow + `42-40` Motor Pod):** Shorten from `204 mm` to a compact `~140 mm` upper elbow pod with a downward `Ø 60.80 mm × 22 mm` female PVC socket below the `J3` `42-40` motor.
  - **Forearm (`L2`):**
    - Split `Part 16` into **`Part 16A` (`J4` Roll `8 mm` Flange #1 → `2"` PVC Base Coupler)** + **`[2" PVC Forearm Pipe]`** + **`Part 16B` (`2"` PVC → `J5` `42-34` Wrist Motor Pod)**.
    - Natural baseline length becomes **`L1 = 200 mm` + `L2 = 195 mm`** (near-zero inner fold dead-zone `|L1 - L2| = 5 mm`, `~480 mm` horizontal reach, `~4.0 Nm` Shoulder gravity load vs `21.5 Nm` `60:1` rating).

### Key Advantages
1. **Swappable Reach in 2 Minutes:** Cut longer `2"` PVC sections (`e.g., L1 = 260–300 mm, L2 = 240–280 mm`) for large vertical wall or window painting without re-printing any joint pods — simply enter the new `L1` and `L2` millimeter values in **Dual Setup** at `http://localhost/roboticarm/`.
2. **Extra Self-Collision Clearance:** `60.3 mm` OD is `6–12 mm` slimmer than the printed `Ø 66–72 mm` shells.
3. **Faster Printing & Higher Bending Stiffness:** Eliminates tall vertical tube print time while keeping the `Ø 52.5 mm` hollow interior completely smooth for molded USB-A camera and stepper plugs.

---

## Idea 2: BigTreeTech `TFT35 E3 V3.0` Standalone Touch Teach Pendant

- **Goal:** Jog joints, trigger homing (`G92`), and run pre-solved 6-axis Ground (`Z = 0`) or Wall (`Y`-Plane) `.gcode` test patterns directly at the robot without a PC.
- **Connection to Dual Creality V4.2.7:**
  - `10-pin EXP3` ribbon → Board #1 `EXP` header (`12864` Marlin LCD Mode).
  - `5-pin RS232 / TFT UART` cable → `USART3` (`PB10 / PB11`) header + `2-pole DPDT` panel toggle switch to flip Touch-Screen control between **Board #1 (`J1–J4`)** and **Board #2 (`J5–J6` + Servo Claw)**, plus a Web Studio **"Export Solved 6-Axis Joint `.gcode`"** button for standalone SD/USB playback.

---

## Idea 3: `7th / 8th` Axis Linear Window-Painting Rail (`Board #2` Spare `Z` & `E` Drivers)

- **Goal:** Use the **2 spare `TMC2225` drivers (`Z` and `E`)** already built into **Board #2 (`Creality V4.2.7 #2`)** to drive a horizontal `2020 / 2040` V-slot linear rail (`J7`) under the Base Enclosure so the `200 mm`-bicep cobot can traverse across an entire standard `36" × 48"` (`914 × 1219 mm`) window frame in tiled `Y`-plane passes.
