# 6-Axis Tubular Cobot — Master Hardware Inventory, Fastener Schedule & 21-Part Placement Guide

**Master Google Docs Engineering Wiki:** https://docs.google.com/document/d/1mNss5OPSqA2xXvm-xC6Bl1gdlHypglXKiqn8AFpvPpc/edit

## 1. Core Drivetrain, Bearings & Electronics Inventory

| Qty Owned | Component | Specifications | Exact Assignment in Clean 21-Part 6-Axis Cobot (`01–21`) | Source / Link |
| :---: | :--- | :--- | :--- | :--- |
| **4 Sets** | **uxcell `32907` Tapered Roller Bearings (Cup + Cone)** | `35 mm` ID × `55 mm` OD × `14 mm` W | **#1 & #2:** Joint 1 Waist (`Part 02` + `Part 04` + Dual-Flanged `Part 05`, `Ø 23.8–25 mm` wire bore)<br/>**#5 & #6:** Joint 3 Elbow (`Part 12` + `Part 15` + `Part 14`, `Ø 24.2–24.4 mm` wire bore) | https://www.amazon.com/dp/B0GWRKDJ2S |
| **2 Sets** | **Kozelo `32906X` Tapered Roller Bearings (Cup + Cone)** | `30 mm` ID × `47 mm` OD × `12 mm` W | **#3 & #4:** Joint 2 Shoulder (`113.5 mm` wide-span back-to-back `"O"`-preload in `Part 08` + `Part 11` + `Part 10`, `Ø 20.4–20.6 mm` wire bore) | https://www.amazon.com/dp/B0CLS4ZZS3 |
| **1×** | **STEPPERONLINE `MGL17-G10` (`10:1` Planetary Gearbox)** | `5 mm` input clamp → `Ø 8 mm` keyed shaft | **Joint 1 Waist (Under-Cover Mounted via `Part 06` → `Part 02` Top Cover!):** Bolt `Part 06` + hub-down `16 mm` WINSINN `20T` (`8mm`) in open air, then loop & tension `200-2GT-6` onto `60T` (`Part 05`) on upside-down `Part 02` Cover = **`30.0 : 1`** (`M92 X266.67`) | https://www.amazon.com/dp/B0DZH4M1FX |
| **1×** | **STEPPERONLINE `MGL17-G20` (`20:1` Planetary Gearbox)** | `5 mm` input clamp → `Ø 8 mm` keyed shaft | **Joint 2 Shoulder (`Part 08` Wire/JST Notch):** Paired w/ teeth-left `16 mm` WINSINN `20T` (`8mm`) → `60T` (`Part 10`) = **`60.0 : 1`** (`M92 Y533.33`, `~21.5 Nm`) | https://www.amazon.com/dp/B0DZH424BW |
| **4×** *(5-Pack)* | **WINSINN Aluminum `20T` GT2 Pulley (`Ø 8 mm` Bore, `6 mm` Width)** | `20 Teeth`, `Ø 8 mm` bore, `16 mm` length | **#1:** `MGL17-G10` `Ø 8 mm` shaft (hub-down, zero spacer needed!)<br/>**#2:** `MGL17-G20` `Ø 8 mm` shaft (teeth-left, zero spacer needed!)<br/>**#3–#4:** Spare / Aux `J7–J8` linear window rail | https://www.amazon.com/dp/B077GMKW1C |
| **4–5×** | **`42-40` NEMA 17 Heavy-Torque Steppers + `20T` (`6 mm`) Alu Pulleys** | `42.3 × 42.3 × 40 mm` (`~290 g`, `~0.45 Nm`) | **Lower Heavy Joints (`J1` Waist, `J2` Shoulder, `J3` Elbow + Optional `J7` Linear Rail):** Remove `5 mm` pulley on `#1/#2` for `MGL17` collets; keep `20T` on `#3` | Owned |
| **3–4×** | **`42-34` (`34 mm`) Lightweight NEMA 17 Steppers + `20T` (`6 mm`) Pulleys** | `42.3 × 42.3 × 34 mm` (`~215 g`, `6 mm` shorter!) | **Upper Wrist/Forearm Joints (`J4` Roll `Part 15`, `J5` Pitch `Part 16`, `J6` Tool `Part 19`):** Saves `~225 g` cantilevered mass to unload Shoulder by `~28%`! | Owned |
| **1 ft** *(2 cuts)* | **Standard US `2"` Schedule 40 PVC Pipe (`ASTM D1785`)** | `OD = 2.375"` (`60.33 mm`), `ID = 2.067"` (`52.50 mm`) | **Bicep (`L1 = 200 mm`):** Cut **`78.0 mm` (`3.07"`)** (`Part 11 ↔ Part 12`, `20 mm` socket ends)<br/>**Forearm (`L2 = 210 mm`):** Cut **`60.0 mm` (`2.36"`)** (`Part 16A ↔ Part 16B`, `20 mm` socket ends) | Hardware Store |
| **4×** | **`8 mm ID` Rigid Steel Flange Couplings** | `Ø 8 mm` ID, `Ø 32 mm` flange, `4× M3` (`Ø 24 mm` BCD) | **#1:** `J4` Forearm Roll (`Part 16A`)<br/>**#2:** `J5` Wrist Pitch (`Part 19`)<br/>**#3:** `J6` `60T` Gear (`Part 20`)<br/>**#4:** `J6` Charcoal Tool & AI-Camera Flange (`Part 21`) | Owned |
| **1×** | **Creality V4.2.7 Silent 32-Bit Mainboard (Board #1 — Tier 1 Base)** | `70.25 × 100.25 mm`, `4× TMC2225`, `CH340G` USB | **Option B Base Axes (`Z=10 mm`, `Part 01`):** `X` = `J1` Waist (`30:1`), `Y` = `J2` Shoulder (`60:1`), `Z` = `J7` Ender-3 Linear Rail (`80 steps/mm`) + **3 physical switches right at the base** (`0` endstop wires up the arm!) | Owned |
| **1×** | **BTT SKR Mini E3 V3.0 Mainboard (Board #2 — Tier 2 Sensorless)** | `70.25 × 103.75 mm`, `4× TMC2209` UART + **`4×` Red `DIAG` Jumpers ON!** | **Option B Upper Sensorless Axes (`Z=58 mm`, `Part 07` Universal `73×105 mm` Tray):** `XM` = `J3` Elbow (`±155°` stopper), `YM` = `J4` Roll (`±165°` stopper), `ZAM` = `J5` Wrist (`±157°` stopper), `EM` = `J6` Tool (`±166°` stopper) + `PA1` Servo Claw (`0` endstop wires up the arm!) | Owned |

---

## 2. Complete Part-by-Part Nut & Bolt Fitment Map (`Parts 01–21`)

Every hole diameter, counterbore depth, self-tapping pilot hole (`Ø 2.90–2.96 mm` for `M3`, `Ø 3.40 mm` for `M4`), and captive hex-nut slot (`7.35 × 3.70 mm` for `M4` DIN 934; `5.85 × 2.80 mm` for `M3` DIN 934) is derived directly from [generate_cobot_base_shoulder.py](file:///c:/inetpub/Tool/cad/generate_cobot_base_shoulder.py) and [generate_cobot_6axis_complete.py](file:///c:/inetpub/Tool/cad/generate_cobot_6axis_complete.py):

| Part(s) | Joint / Location | Qty | CAD Hole / Nut Pocket Geometry | Exact Bolt Size & Length | Matching Nut / Washer / Tap |
| :--- | :--- | :---: | :--- | :--- | :--- |
| **Part 01** | Corner Bench/Desk Mounting Pads (`4×` corners) | **4×** | `Ø 5.50 mm` thru `6.5 mm` pad + `Ø 13.6 mm` spotface | **`M5 × 16–25 mm` Socket/Hex** *(or `#10` wood screws)* | **`4× M5` Flat Washers** (`Ø 10 mm` OD) + `4× M5` Nyloc Nuts *(if through-desk)* |
| **Part 02 → Part 01** | Top Cover Structural Tie-Downs (`4×` Corner Columns + `3×` Turret King-Posts) | **7×** | `Ø 4.30 mm` thru + `Ø 8.2 × 4.0 mm` flush counterbore → `7.35 × 3.70 mm` side `M4` nut slot @ `Z = 111.15 mm` | **`M4 × 20 mm` Socket Head Cap (DIN 912)** *(M4×22 also fits)* | **`7× M4` Steel Hex Nuts (DIN 934, `7.0 mm` AF × `3.2 mm`)** slid into side slots |
| **Part 02 → Part 06** | Under-Cover `J1` Motor Cradle & Belt-Tensioning Slots (`±2.4 mm` X-slide on Top Cover) | **4×** | `Ø 3.44 mm` slot + `Ø 6.2 × 3.4 mm` top counterbore (`4.6 mm` web) → `Part 06` risers w/ `45°` Gothic captive `M3` nut slots | **`M3 × 16 mm` Socket Head Cap (DIN 912)** | **`4× M3` Steel Hex Nuts (DIN 934, `5.5 mm` AF)** slid into `Part 06` front/rear risers |
| **Part 01 & Part 07** | Creality V4.2.7 Mainboard #1 (`Part 01`) & Mainboard #2 (`Part 07`) PCB Standoffs | **10×** | `5×` per board: `Ø 2.90 mm` blind tap (`6–8 mm` deep) under `1.6 mm` PCB | **`M3 × 6 mm` Pan / Button / Socket Head** | Self-taps into printed PCB standoffs *(zero nut needed)* |
| **Part 07 → Part 01** | Tier-2 Mezzanine Tray → `4×` Mezzanine Columns (`Z = 50 mm`) | **4×** | `Ø 3.50 mm` thru `4.0 mm` tray ear → `Ø 2.90 mm × 16 mm` column tap | **`M3 × 10 mm` (or `M3 × 12 mm`) Socket Head Cap** | Self-taps into `Part 01` mezzanine columns |
| **Part 03 → Part 01** | Left-Wall `4010` Fan Finger Grille + `24V 4010` Fan (`32 × 32 mm`) | **4×** | `3.6 mm` grille + `4.0 mm` wall + `10.0 mm` fan = `17.6 mm` stack (`Ø 3.36 mm` teardrop thru) | **`M3 × 20 mm` Socket / Button Head** | **`4× M3` Steel Hex Nuts (DIN 934)** on inner face of `4010` fan |
| **Part 06 & Part 08** | `MGL17-G10` (`Part 06`, `4.5 mm` concentric `+` cross) & `MGL17-G20` (`Part 08`, `5.5 mm` `+` cross slots) | **8×** | `4×` concentric `Ø 4.36 mm` holes on `Part 06`; `4×` `Ø 4.40 mm` tension slots (`±1.8 mm`) on `Part 08` | **`M4 × 10 mm` Socket Head Cap** *(or `M3 × 10 mm` if M3 flange)* | **`8× M4` Flat Washers** threading `~5.5 mm` into `MGL17` front output face *(rear motor screws included w/ MGL17)* |
| **Part 05 → Part 04** | `J1` Waist `60T` Preload Gear → Hollow `32907` Waist Spindle (`Bearings #1 & #2`) | **4×** | `Ø 3.44 mm` thru + `Ø 5.64 × 2.8 mm` conical counterbore (`8.3 mm` web) → `Ø 2.96 × 19 mm` tap | **`M3 × 16 mm` (or `M3 × 18 mm`) Socket Head Cap (DIN 912)** | Tightens gradually in star pattern to set zero-play `32907` preload |
| **Part 08 → Part 04** | `J2` Shoulder Pod Exterior Allen Alcoves → `J1` Waist Turntable Flange | **4×** | `Ø 3.50 mm` thru `5.5 mm` alcove floor → `Part 04` `8.0 mm` flange w/ side `M3` nut slots (`5.8 × 2.7 mm`) | **`M3 × 12 mm` (or `M3 × 14 mm`) Socket Head Cap (DIN 912)** | **`4× M3` Steel Hex Nuts (DIN 934, `5.5 mm` AF × `2.4 mm`)** slid radially into `Part 04` rim |
| **Part 09 → Part 08** | `J2` Shoulder Right-Side Belt Cover Cap (`X = +96 mm`) | **3×** | `Ø 3.50 mm` thru `4.0 mm` cap → `Ø 2.90 × 8 mm` rim tap | **`M3 × 10 mm` Button / Socket Head** | Self-taps into `Part 08` right rim |
| **Part 10 → Part 11** | `J2` Shoulder `60T` Preload Gear → Hollow `32906X` Spindle (`Bearings #3 & #4`) | **4×** | `Ø 3.44 mm` thru `11.65 mm` gear (heads sit in `6.85 mm` cap air space) → `Ø 2.96 × 18 mm` tap | **`M3 × 20 mm` (or `M3 × 22 mm`) Socket Head Cap** | Star-pattern preload on `Kozelo 32906X` pair |
| **Parts 11, 12, 16A, 16B** | `4×` Modular `2"` Schedule 40 PVC Pipe Slip-Sockets (`Ø 60.80 × 20.0 mm`, `0°/90°/180°/270°`) | **16×** | `4×` per socket: `Ø 3.30 mm` radial thru `4.4–5.4 mm` printed collar → drill `Ø 3.0 mm` into `3.9 mm` PVC pipe wall | **`16× M3 × 10 mm` Button / Socket Head** | Self-threads rigidly into `3.91 mm` thick `2"` Schedule 40 PVC pipe wall |
| **Parts 12, 15, 16, 19** | Direct NEMA 17 Motor Mounts (`J3` `42-40` + `J4, J5, J6` `42-34`, `31 × 31 mm`) | **16×** | `4×` per motor: `Ø 3.44 mm` thru `5.8–7.5 mm` printed motor bulkheads | **`8× M3 × 10 mm`** (`J3, J5`) + **`8× M3 × 12 mm`** (`J4, J6`) | **`16× M3` Flat Washers** (`3.5–4.5 mm` thread engagement into NEMA 17 front face) |
| **Part 13 & Part 17** | `J3` Elbow Belt & 4-Screw Cap (`Part 13 → 12`, `4×`) & `J5` Wrist Belt Cap (`Part 17 → 16B`, `3×`) | **7×** | `Ø 3.44 mm` thru `3.6 mm` flush cap → `Ø 2.96 mm` housing rim tap | **`M3 × 10 mm` Button / Socket Head** | Self-taps into housing rims |
| **Part 14 → Part 15** | `J3` Elbow `60T` Preload Gear → Hollow `32907` Elbow Spindle (`Bearings #5 & #6`) | **4×** | `Ø 3.44 mm` thru `11.40 mm` gear → `Ø 2.96 × 18 mm` spindle tap | **`M3 × 20 mm` Socket Head Cap** | Star-pattern preload on Elbow `uxcell 32907` pair |
| **Part 18 → Part 19** | `J5` Wrist Pitch `60T` Gear → `Part 19` Hollow Wrist Spindle | **4×** | `Ø 3.44 mm` thru `11.05 mm` gear → `Ø 2.96 × 13 mm` spindle tap | **`M3 × 18 mm` (or `M3 × 20 mm`) Socket Head Cap** | Drives `J5` Smart Head Pod |
| **Parts 16, 19, 20, 21** | `4×` `8 mm ID` Steel Flange Couplings (`Ø 24 mm` diagonal BCD, `4×` holes each) | **16×** | `Ø 3.56 mm` thru (`#1` `Part 16`, `#2` `Part 19`, `#3` `Part 20` `10.85 mm` gear, `#4` `Part 21` `8 mm` web) | **`8× M3 × 10 mm`** (`#1,#2`) + **`4× M3 × 16 mm`** (`#3`) + **`4× M3 × 14 mm`** (`#4`) | **`16× M3` Steel Hex / Nyloc Nuts** *(plus built-in M4 grub screws on the 4 steel couplings)* |
| **Part 21** | ISO Tool Flange (`Ø 40 mm` BCD) & AI USB Camera Bracket (`1/4"-20` + `2× M3`) | **4+1×** | `4× Ø 3.40 mm` tool taps (`14 mm` deep) + `1× Ø 6.50 mm` tripod hole + `2× Ø 3.30 mm` PCB holes | **`4× M4 × 12 mm`** (Tool/Claw) + **`1× 1/4"-20 × 1/2"`** Camera Bolt *(or `2× M3 × 12 mm`)* | Mounts pen plotter / servo gripper & AI USB webcam |

---

## 3. Master Fastener Shopping / Bin Checklist (Consolidated Totals)

A single standard metric **`M3 / M4 / M5` Stainless Socket-Head Cap Assortment Box (`DIN 912` + Hex Nuts & Washers)** covers virtually every fastener below:

| Fastener Size & Type | Exact Count Used | Recommended Kit / Bin Qty (w/ Spares) | Where Used |
| :--- | :---: | :---: | :--- |
| **`M3 × 6 mm`** *(Pan / Button / Socket)* | **10×** | `14×` | `10×` Dual Creality V4.2.7 PCBs (`Parts 01, 07`) |
| **`M3 × 8 mm`** *(Button / Socket)* | **4×** | `8×` | `4×` Upper-Arm Tube Radial Lock (`Part 12 → Part 11`) |
| **`M3 × 10 mm`** *(Socket / Button)* | **29×** | `35×` | `4×` Mezzanine (`07`), `9×` Belt Caps (`09, 13, 17`), `8×` Motors (`J3, J5`), `8×` Flange Couplings (`#1, #2`) |
| **`M3 × 12 mm`** *(Socket Head Cap)* | **12×** | `16×` | `4×` Waist-to-Shoulder Alcoves (`08→04`), `8×` Motors (`J4, J6`) |
| **`M3 × 14 mm`** *(Socket / Flat Head)* | **4×** | `8×` | `4×` `8 mm` Flange Coupling `#4` (`Part 21` Tool Flange) |
| **`M3 × 16 mm`** *(Socket Head Cap)* | **12×** | `16×` | `4×` Under-Cover `J1` Motor Cradle Tensioner (`Part 02→06`), `4×` `J1` Waist `60T` Preload (`Part 05→04`), `4×` `8 mm` Flange `#3` (`Part 20`) |
| **`M3 × 18 mm` or `20 mm`** *(Socket Head Cap)* | **16×** | `20×` | `4×` `4010` Fan (`03→01`), `4×` `J2` `60T` (`10→11`), `4×` `J3` `60T` (`14→15`), `4×` `J5` `60T` (`18→19`) |
| **`M3` Steel Hex Nuts (`DIN 934`, `5.5 mm` AF)** | **28×** | `35×` | `4×` Captive in `Part 06` under-cover risers, `4×` Captive in `Part 04` rim, `4×` `4010` Fan, `16×` across `8 mm` Flange Couplings `#1–#4` |
| **`M3` Flat Washers (`DIN 125`)** | **20×** | `30×` | `4×` `Part 02→06` tensioning slots, `16×` NEMA 17 motor mounts (`J3–J6`) |
| **`M4 × 10 mm`** *(Socket Head Cap)* | **8×** | `12×` | `4×` `MGL17-G10` front `+` cross (`Part 06`), `4×` `MGL17-G20` front `+` cross (`Part 08`) |
| **`M4 × 12 mm`** *(Socket Head Cap)* | **4×** | `6×` | `4×` ISO `Ø 40 mm` End-Effector / Pen / Claw Mount (`Part 21`) |
| **`M4 × 20 mm`** *(Socket Head Cap, DIN 912)* | **7×** | `10×` | `7×` Base Top Cover Structural Tie-Downs (`4×` Corners + `3×` Wall-Braced King-Posts, `Part 02→01`) |
| **`M4` Steel Hex Nuts (`DIN 934`, `7.0 mm` AF)** | **7×** | `10×` | `7×` Captive side-entry slots in `Part 01` (`4×` Corners + `3×` Turret King-Posts) |
| **`M4` Flat Washers (`DIN 125`)** | **8×** | `12×` | `8×` `MGL17-G10` & `MGL17-G20` `+` cross tensioning slots |
| **`M5 × 16–25 mm` Bolts + `M5` Washers** | **4×** | `6×` | `4×` Base Enclosure Corner Desk/Bench Mounting Pads (`Part 01`) |
| **`1/4"-20 × 1/2"` Camera Tripod Screw** | **1×** | `2×` | `1×` AI USB Webcam Mount on `Part 21` (`AiCameraBracketTab`) |

---

## 4. Motor-Optimized Max `2"` Schedule 40 PVC Bicep (`L1`) & Forearm (`L2`) Length Guide

Because **`J2` Shoulder** (`42-40` + `MGL17-G20` `20:1` planetary + `3:1` GT2 belt = **`60.0 : 1`**, `~12.5 Nm` continuous / `~15.7 Nm` dynamic / `~21.5 Nm` holding) and **`J3` Elbow** (`42-40` + direct `20T → 60T` GT2 belt = **`3.0 : 1`**, `~1.05 Nm` dynamic / `~1.30 Nm` holding @ `950 mA`) have very different reduction ratios, **`J3` Elbow** lifting the `~1.22 kg` forearm/wrist/head assembly (`3× 42-34` motors + flanges + head + camera) is the primary torque bottleneck:

| Drivetrain Configuration | Link | Optimized Max Center-to-Center (`L1` / `L2`) | Exact `2"` Sch-40 PVC Cut (`OD 60.33 mm`) | Joint Gravity / Dynamic Load & Reach Notes |
| :--- | :--- | :---: | :---: | :--- |
| **1. Current Owned Motors**<br/>*(`J2 = 60:1`, `J3 = 3:1` Bare Belt)* | **Bicep (`L1`)** | **`280 mm` (`11.0"`)**<br/>*(Hard max: `300 mm` / `11.8"`)* | **`158.0 mm` (`6.22"`)**<br/>*(`L1 - 122.0 mm`)* | `~7.7 Nm` static / `9.6 Nm` dynamic on `J2` (`60:1` handles easily); keeps `\|L1 - L2\| = 70 mm` to avoid an inner base blind spot. |
| **1. Current Owned Motors**<br/>*(`J2 = 60:1`, `J3 = 3:1` Bare Belt)* | **Forearm (`L2`)** | **`200 – 210 mm` (`7.9" – 8.3"`)**<br/>*(Keep default **`210 mm`**)* | **`50.0 – 60.0 mm` (`1.97" – 2.36"`)**<br/>*(`L2 - 150.0 mm`)* | **Do not exceed `210 mm`** on bare `3:1` `J3` (`~1.33 Nm` @ `40°` working angle; `~2.07 Nm` dead-horizontal). Run `J3` (`B2:XM`) at **`900–950 mA`** (`M906 X920`). Gives **`~568 mm` (`22.4"`)** radial × **`1,370 mm` (`54"`)** wide sweep w/ `J7` rail. |
| **2. Geared `J3` Upgrade**<br/>*(`+1× MGL17-G5 5:1` or `MGL17-G10 10:1` → `15:1` / `30:1`)* | **Bicep (`L1`)** | **`330 mm` (`13.0"`)**<br/>*(Hard max: `355 mm` / `14.0"`)* | **`208.0 mm` (`8.19"`)**<br/>*(`L1 - 122.0 mm`)* | `J2` reaches `~11.3 Nm` static / `14.1 Nm` dynamic (matched to `MGL17-G20` `60:1` continuous ceiling) with zero inner blind spot (`L1 ≈ L2`). |
| **2. Geared `J3` Upgrade**<br/>*(`+1× MGL17-G5 5:1` or `MGL17-G10 10:1` → `15:1` / `30:1`)* | **Forearm (`L2`)** | **`330 – 340 mm` (`13.0" – 13.4"`)**<br/>*(Hard max: `355 mm` / `14.0"`)* | **`180.0 – 190.0 mm` (`7.09" – 7.48"`)**<br/>*(`L2 - 150.0 mm`)* | `J3` load = `3.4 Nm` vs `4.8 – 9.2 Nm` geared capacity. Unlocks **`~748 mm` (`29.4"`)** radial × **`1,730 mm` (`68"`)** wide window-painting sweep on `J7` rail without reprinting any `2"` PVC sockets! |
