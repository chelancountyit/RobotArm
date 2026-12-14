# Hybrid Option B (`Creality V4.2.7` + `BTT SKR Mini E3 V3.0` Sensorless) & Dual-Board Wiring Guide (7-Axis Cobot Base)

This guide covers both supported 7-Axis Dual-Board configurations inside our 3D-printed base enclosure (`stl/01_base_enclosure_dual_creality427.stl` + `stl/07_tier2_creality427_mezzanine_tray.stl` universal `73 × 105 mm` tray):
- **Recommended Default — Option B ("Zero-Arm-Wires" Hybrid Sensorless Split):**
  - **Board #1 (`Tier 1` @ `Z = 10 mm`) — `Creality V4.2.7` (`4× TMC2225`):** Drives all 3 **Base-level axes** (`B1:X` = `J1` Waist `30:1`, `B1:Y` = `J2` Shoulder `60:1`, `B1:Z` = `J7` Ender-3 V-Slot Linear Rail) using **3 short physical microswitches right at the base**!
  - **Board #2 (`Tier 2` @ `Z = 58 mm`, `Part 07` Tray) — `BTT SKR Mini E3 V3.0` (`4× TMC2209` UART + `4×` Red `DIAG` Jumpers ON!):** Drives all 4 **Upper-Arm `3:1` Belt Joints** (`B2:XM` = `J3` Elbow, `B2:YM` = `J4` Forearm Roll, `B2:ZAM` = `J5` Wrist Pitch, `B2:EM` = `J6` Tool Flange) + `PA1` Servo Claw using **100% wire-free `TMC2209` `StallGuard4` Sensorless Homing** against the **4 enclosed 3D-printed CAD hard-stoppers** (`Parts 12/15, 15/16, 16/19, 19/21`) — **0 endstop switches and 0 endstop wires anywhere inside the moving arm!**
- **Alternate Profile — Dual `Creality V4.2.7` (`8× TMC2225`):** Both tiers hold `Creality V4.2.7` boards (`B1` = `J1–J4`, `B2` = `J5, J6, J7 Rail`), selectable anytime in the Web Studio header dropdown.

Because stock Creality V4.2.7 boards (`STM32F103RET6` + `CH340G` USB-serial) do **not** daisy-chain directly board-to-board with a ribbon or CAN bus wire, they operate **in parallel** across two shared internal buses built directly into your printed base:
1. **Shared `24V` DC Power & Common Ground Bus:** One external `24V` power supply enters the rear port and splits cleanly through **two 5-port WAGO `221-415` lever blocks** into crimped `16 AWG` insulated ferrules feeding Board #1, Board #2, and the `24V 4010` cooling fan.
2. **Shared Internal 4-Port USB 2.0 Hub Data Bus:** Both boards (plus the AI object-detection USB camera coming down the hollow center spindle) plug into the **front-left 4-Port Multi-Socket USB Hub**, exiting the rear slot as **one single USB cable** to your PC.

---

## 1. Physical Layout Inside the 3D-Printed Base

![Dual Creality V4.2.7 Physical Base Wiring Map](docs/dual_creality_427_wiring_diagram.png)

Both Creality V4.2.7 PCBs (`70.25 × 100.25 mm`) mount horizontally on the right side of the enclosure—**Board #1** on the lower `Z = 10 mm` standoffs and **Board #2** on the removable `Z = 58 mm` mezzanine tray (`stl/04_upper_board_tray_skr_e3.stl`):
- **Rear Short Edge (`40.9 mm` Open Ferrule Runway):** Green `DC24V` screw terminals face the rear wall with `40.9 mm` of straight-line clearance so crimped insulated ferrules never pinch or bend sharply.
- **Front Short Edge (`34.9 mm` Internal USB Clearance):** Micro-USB and MicroSD slots face forward with `34.9 mm` of internal room so both Micro-USB plugs stay safely inside the armor wall while still allowing external MicroSD card swaps through the front access slots.
- **Top Face (`+Z` Vertical Headers):** All `8×` stepper headers (`X, Y, Z, E`), endstops (`X/Y/Z-STOP`), and the `5-pin BLTouch/Servo` header point straight up and merge into the hollow center wire-guard chimney.

---

## 2. System Connection Diagram (Power + USB Data)

```mermaid
flowchart LR
    subgraph EXT["External Desk Setup"]
        PSU["24V 10A-15A DC PSU (240W-350W)"]
        ESTOP["Red Mushroom NC E-Stop (Inline on +24V)"]
        PC["Control PC or Host (1 Single USB Port)"]
    end

    subgraph PWR["Rear-Right WAGO 221-415 Cradle"]
        W_POS["WAGO #1: +24V Bus (11mm Bare Copper)"]
        W_GND["WAGO #2: Common GND Bus (11mm Bare Copper)"]
    end

    subgraph BOARDS["2-Tier Right-Side Controller Stack"]
        B1["Tier 1 Creality V4.2.7 #1 (Bottom Z=10mm: J1-J4)"]
        B2["Tier 2 Creality V4.2.7 #2 (Tray Z=58mm: J5-J6 + Aux)"]
        FAN["24V 4010 Dual-Tier Fan (Left Wall Duct)"]
    end

    subgraph USB["Front-Left 4-Port USB 2.0 Hub Bay"]
        HUB["Internal 4-Port Multi-Socket USB 2.0 Hub"]
        CAM["AI Object-Detection USB Camera (Down Hollow Spindle)"]
    end

    PSU -->|"+24V Red (14-16 AWG)"| ESTOP
    ESTOP -->|"+24V Switched"| W_POS
    PSU -->|"GND Black (14-16 AWG)"| W_GND

    W_POS -->|"+24V (16 AWG Crimped Ferrule)"| B1
    W_GND -->|"GND (16 AWG Crimped Ferrule)"| B1

    W_POS -->|"+24V (16 AWG Crimped Ferrule)"| B2
    W_GND -->|"GND (16 AWG Crimped Ferrule)"| B2

    W_POS -->|"+24V Red"| FAN
    W_GND -->|"GND Black"| FAN

    PC <-->|"1x Rear USB Upstream Cable"| HUB
    HUB <-->|"Port 1: 25cm Micro-USB Data (COM A)"| B1
    HUB <-->|"Port 2: 25cm Micro-USB Data (COM B)"| B2
    HUB <-->|"Port 3: USB-A Camera Lead"| CAM
```

> [!IMPORTANT]
> **Bare Copper in WAGOs vs. Crimped Ferrules in Screw Terminals:** WAGO `221` lever nuts are engineered to clamp **bare `11 mm` stripped stranded copper** directly—do not put ferrules inside WAGO 221 slots unless they are uninsulated/gas-tight rated for it. Conversely, the green Creality `DC24V` screw terminals **must** use **crimped `16 AWG` (`1.5 mm²`) insulated ferrules** (`8–10 mm` pin length). **Never put solder-tinned wire ends into green screw terminals**—solder cold-flows under screw pressure, loosens over time, and causes overheating.

---

## 3. Step-by-Step Power, Ferrule & E-Stop Wiring

### Step 1 — Size the Shared `24V` Power Supply
- **Recommended PSU:** `24V DC`, `10A` to `15A` (`240W–350W`, such as a MeanWell `LRS-350-24`).
- **Why `10A` is plenty for 8 motors:** Because neither board is heating a `220W` hotbed or `40W` nozzle, `8× 42-40` NEMA 17 steppers (`1.5A/phase` RMS regulated by `24V` TMC2225 choppers) draw roughly `3.5A – 5.0A` combined at `24V` under heavy 6-axis holding torque (`~120W`), leaving generous headroom for dynamic moves.

### Step 2 — Wire the Inline Emergency-Stop (E-Stop) Bonus Trick
- Wire a **Normally-Closed (NC) Red Mushroom E-Stop Switch** inline on the main **`+24V` Red wire** between your `24V` PSU and the `+24V` WAGO block (**keep `GND` Black continuous and unbroken**).
- **Why this works seamlessly with USB:** When you slap the E-Stop, `+24V` motor power drops to `0V` instantly—killing torque on all 8 steppers immediately—while the `5V` USB hub keeps both `STM32` chips and `CH340G` USB serial ports alive so your browser session does not crash or lose its `COM` port connection.

### Step 3 — Split `24V` Inside the Rear-Right WAGO Cradle
Snap two **5-port WAGO `221-415`** lever blocks into the rear-right floor cradle (`X = +39 mm, Y = +69 mm`) and strip **`11 mm` of bare stranded copper** on each wire entering the WAGOs:

| WAGO Block | Lever 1 (Input) | Lever 2 | Lever 3 | Lever 4 | Lever 5 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **WAGO #1 (`+24V` Red)** | From E-Stop / PSU `+V` | To **Board #1** `DC24V (+)` | To **Board #2** `DC24V (+)` | To **`24V 4010` Fan** Red (`+`) | Spare (`24V` LED / Buck) |
| **WAGO #2 (`GND` Black)** | From PSU `-V (COM)` | To **Board #1** `DC24V (-)` | To **Board #2** `DC24V (-)` | To **`24V 4010` Fan** Black (`-`) | Spare (Common `GND`) |

> [!CAUTION]
> **Double-Check Creality V4.2.7 `DC24V` Polarity Before Power-On!** Look directly at the white silkscreen `+` and `-` symbols printed on the PCB next to the corner `DC24V` green screw terminal pair (the pair closest to the outer PCB edge; leave the `BED` and `HEATER` screw terminals completely empty):
> - **Outer Corner Screw (`-`):** Connect **Black (`GND`)** crimped ferrule.
> - **Inner Adjacent Screw (`+`):** Connect **Red (`+24V`)** crimped ferrule.
> - Before flipping on `24V` mains, verify continuity with a multimeter: Board #1 `GND` to Board #2 `GND` = `0 Ω`, and `+24V` to `GND` is **not** shorted.

---

## 4. Internal 4-Port USB Hub Wiring (Single Cable to PC)

1. Press a compact **passive (unpowered) 4-Port Multi-Socket USB 2.0 Hub** (`≤ 80 × 32 × 16 mm`) into the front-left floor cradle (`X = -32 mm, Y = -65 mm`).
2. Feed the hub's attached master upstream USB-A cord along the left floor channel and out through the **rear-left `20 × 14 mm` rectangular USB exit slot** to **one USB port** on your PC.
3. Plug in the three internal devices:
   - **Hub Socket 1 → Board #1 (Bottom Tier `Z = 10 mm`):** `25–30 cm` short Micro-USB to USB-A **data** cable (`COM A` — Primary Arm Joints `J1–J4`).
   - **Hub Socket 2 → Board #2 (Upper Tray `Z = 58 mm`):** `25–30 cm` short Micro-USB to USB-A **data** cable (`COM B` — Wrist & Tool Joints `J5–J8` + Servo Gripper).
   - **Hub Socket 3 → AI Object-Detection Camera:** USB camera cable routed down the `Ø 17.6 mm` shoulder bore → `Ø 23.6 mm` waist spindle → wire-guard chimney.
   - **Hub Socket 4:** Spare internal USB port (e.g., USB IMU accelerometer or LED controller).

> [!WARNING]
> **Verify Micro-USB "DATA" Cables (Not Charge-Only!):** Many short Micro-USB cords bundled with flashlights or power banks omit the `D+` / `D-` data wires. Before closing the top deck cover, plug each Micro-USB jumper into your PC and verify that Windows Device Manager shows **`USB-SERIAL CH340 (COMx)`** for both Board #1 and Board #2.

---

## 5. Option B Recommended Pinout (`Creality V4.2.7` Base + `BTT SKR Mini E3 V3.0` Upper Sensorless)

> [!TIP]
> **Install All `4×` Red `DIAG` Jumpers on `BTT SKR Mini E3 V3.0` (Board #2)!**
> Right next to the `X-STOP`, `Y-STOP`, `Z-STOP`, and `E0-STOP` headers on your `SKR Mini E3 V3.0`, place the **4 red `DIAG` jumper caps** onto the `2-pin DIAG` pins (`X-DIAG`, `Y-DIAG`, `Z-DIAG`, `E0-DIAG`), and leave the physical `X/Y/Z/E0-STOP` endstop sockets **completely unplugged**! That routes each `TMC2209` driver's `StallGuard4` stall-detection pin directly to the STM32 MCU.

### Board #1 — `Creality V4.2.7` (`Tier 1` Bottom @ `Z = 10 mm`, Base & Rail Switch-Homed Axes)

| Board #1 (`Creality 4.2.7`) | Assigned Robot Axis | Hardware & Ratio | Marlin `M92` | Homing Method (At Base!) |
| :--- | :--- | :--- | :--- | :--- |
| **`X` Stepper** | **`J1` Waist Turntable** | `42-40` + `MGL17-G10` (`10:1`) + `WINSINN 20T → 60T` (`30:1`) | **`M92 X266.67`** | Physical Microswitch on **`B1: X-STOP`** |
| **`Y` Stepper** | **`J2` Shoulder Pitch** | `42-40` + `MGL17-G20` (`20:1`) + `WINSINN 20T → 60T` (`60:1`) | **`M92 Y533.33`** | Physical Microswitch on **`B1: Y-STOP`** |
| **`Z` Stepper** | **`J7` Ender-3 V-Slot Linear Rail** | Stock Ender-3 `42-40` + `20T` GT2 Belt (`0..235 mm`) | **`M92 Z80.00`** | Stock Ender-3 Switch on **`B1: Z-STOP`** |
| **`E` Stepper** | **Aux `J8` (Spare)** | Optional Turntable / Conveyor | `M92 E80.00` | — |

### Board #2 — `BTT SKR Mini E3 V3.0` (`Tier 2` Mezzanine Tray `Part 07` @ `Z = 58 mm`, Upper Sensorless `J3–J6`)

| Board #2 (`SKR Mini E3 V3`) | Assigned Upper Joint | Hardware & Ratio | Marlin `M92` & `M906` Current | Printed CAD Sensorless Hard-Stopper & `M914` |
| :--- | :--- | :--- | :--- | :--- |
| **`XM` Stepper** | **`J3` Elbow Pitch** | `42-40` (`20T → 60T` `3:1` belt + `2× 32907`) | **`M92 X26.67`** / **`M906 X783`** (`420 mA` home) | **`Part 12 ↔ Part 15` Enclosed Cheek Arc (`±155.0°`)** — `X-DIAG` ON, `M914 X75` |
| **`YM` Stepper** | **`J4` Forearm Roll** | `42-34` (`20T → 60T` `3:1` + `8mm` Flange `#1`) | **`M92 Y26.67`** / **`M906 Y551`** (`340 mA` home) | **`Part 15 ↔ Part 16` Internal Collar Dog (`±165.0°` anti-wrap!)** — `Y-DIAG` ON, `M914 Y70` |
| **`ZAM` Stepper** | **`J5` Wrist Pitch** | `42-34` (`20T → 60T` `3:1` + `8mm` Flange `#2`) | **`M92 Z26.67`** / **`M906 Z580`** (`360 mA` home) | **`Part 16 ↔ Part 19` Enclosed Cheek Arc (`±157.0°`)** — `Z-DIAG` ON, `M914 Z70` |
| **`EM` Stepper** | **`J6` Tool Flange** | `42-34` (`20T → 60T` `3:1` + `8mm` Flanges `#3/#4`) | **`M92 E26.67`** / **`M906 E522`** (`260 mA` home, `M302 S0`) | **`Part 19 ↔ Part 21` Rear Flange Arc (`±166.0°` camera-cord lock!)** — `E0-DIAG` ON |
| **`5-Pin Z-PROBE / SERVOS`** | **Servo Claw / Pen Lifter** | `SG90` / `MG996R` `5V` PWM Servo | **`PA1` PWM → `M280 P0 S0..120`** | — |

---

## 5B. Alternate Dual-Creality Pin Mapping (2× `Creality V4.2.7` Mode)

All motor cables plug into the white `4-pin JST-XH` headers on top of each Creality V4.2.7 board and thread up the central wire-guard chimney:

### Board #1 — Bottom Tier (`Z = 10 mm`, Primary Heavy Joints `J1–J4`)

| Board #1 Port | Assigned Robot Joint | Hardware & Gearbox | Microstep / Ratio (`1/16`) | Marlin `M92` (`steps/deg`) | Endstop Port |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`X` Stepper** | **Joint 1 — Waist Turntable** | `42-40` + `MGL17-G10` (`10:1`) + **WINSINN Alu `20T` (`8mm`) → `60T`** | **`30:1` Total** (`2× 32907` bearings) | **`M92 X266.67`** | `X-STOP` (Waist Home) |
| **`Y` Stepper** | **Joint 2 — Shoulder Pitch** | `42-40` + `MGL17-G20` (`20:1`) + **WINSINN Alu `20T` (`8mm`) → `60T`** | **`60:1` Total** (`2× 32906X` bearings) | **`M92 Y533.33`** | `Y-STOP` (Shoulder Home) |
| **`Z` Stepper** | **Joint 3 — Elbow Pitch** | `42-40` (**`20T` `6mm` Alu Pulley → `60T`**) + **`2× 32907` bearings** | **`3:1` Belt Stage** (`200-2GT-6`) | **`M92 Z26.67`** | `Z-STOP` (Elbow Home) |
| **`E` Stepper** | **Joint 4 — Forearm Roll** | `42-40` (**`20T` → `60T`**) + **`8mm` Flange Coupling #1** | **`3:1` Belt Stage** *(requires `M302 S0`)* | **`M92 E26.67`** | — |

### Board #2 — Upper Mezzanine Tray (`Z = 58 mm`, Wrist `J5–J6`, Gripper & Aux `J7–J8`)

| Board #2 Port | Assigned Robot Joint | Hardware / Actuator | Notes & G-Code Command | Endstop Port |
| :--- | :--- | :--- | :--- | :--- |
| **`X` Stepper** | **Joint 5 — Wrist Pitch** | `42-40` (**`20T` → `60T`**) + **`8mm` Flange Coupling #2** | `3:1` Belt (`M92 X26.67` on `COM B`) | `X-STOP` (Wrist Pitch Home) |
| **`Y` Stepper** | **Joint 6 — Wrist / Tool Roll** | `42-40` (**`20T` → `60T`**) + **`2× 8mm` Flange Couplings (#3 & #4)** | `3:1` Belt (`M92 Y26.67` on `COM B`) | `Y-STOP` (Optional Index) |
| **`5-Pin BLTouch / G`** | **Servo Claw / Pen Lifter** | `SG90` / `MG996R` `5V` PWM Servo | Use `GND`, `5V`, and `PB0 (OUT)` pins → `M280 P0 S90` *(Note: for heavy high-stall `MG996R` claws, feed `+5V` from a tiny `24V→5V 3A` buck converter sharing `GND`)* | — |
| **`Z` Stepper** | **Aux Axis 7 (Optional)** | Linear Slide Rail / Conveyor Track | Ready whenever you expand beyond 6 axes! | `Z-STOP` (Rail Home) |
| **`E` Stepper** | **Aux Axis 8 (Optional)** | Stepper Parallel Gripper / Turntable | Unlock with `M302 S0` on `COM B` | — |

---

## 6. Firmware & Software Setup (Two Compatible Ways to Control Both Boards)

Your exact physical wiring (WAGO `24V` bus + Internal 4-Port USB Hub) supports **both** Dual-COM Marlin (direct from Windows Chrome/Edge) and Klipper Multi-MCU **with zero rewiring**:

### Option A — Dual-COM Marlin + Robot Arm Studio (`http://localhost/roboticarm/`) *(Fastest Windows Plug-and-Play)*
1. **Flash Marlin (`115200` or `250000` baud):** Format a `≤ 8 GB` FAT32 MicroSD card, copy a Creality V4.2.7 Marlin binary named `firmware.bin` (rename slightly, e.g. `fw_arm1.bin`, if re-flashing), insert into Board #1's front MicroSD slot, power on `24V` for `10 seconds`, then repeat for Board #2.
2. **Critical Startup Initialization G-Code (Send to BOTH `COM A` and `COM B` on Connect):**
   Stock Marlin blocks the `E` (4th) stepper driver from turning unless a hotend is above `170°C`. Sending `M302 S0` disables cold-extrusion prevention immediately so Joint 4 (`Board #1 E`) and Aux Axis 8 (`Board #2 E`) spin freely at room temperature:
   ```gcode
   ; --- Send to Board #1 (COM A: Waist J1, Shoulder J2, Elbow J3, Forearm J4) ---
   M302 S0                      ; Unlock E-stepper cold moves without a hotend!
   G90                          ; Absolute positioning mode (1 mm in G-code = 1 degree!)
   M92 X266.67 Y533.33 Z26.67 E26.67 ; Exact steps/degree for WINSINN 20T->60T on MGL17-G10 (30:1), MGL17-G20 (60:1) & 32907 Elbow (3:1)
   M203 X60 Y45 Z90 E120        ; Safe max angular speeds (deg/sec)
   M201 X250 Y200 Z400 E500     ; Smooth cobot angular acceleration (deg/sec^2)
   M500                         ; Save calibration permanently to EEPROM

   ; --- Send to Board #2 (COM B: Wrist Pitch J5, Tool Roll J6, Aux J7, Aux J8) ---
   M302 S0                      ; Unlock Board #2 E-stepper cold moves
   G90                          ; Absolute positioning mode
   M92 X26.67 Y26.67 Z80.00 E26.67
   M500                         ; Save to Board #2 EEPROM
   ```
3. **Tip to Tell `COM A` and `COM B` Apart:** Unplug Board #2's Micro-USB jumper once and check which `COM` port remains in Windows (`COM4`, for example, is Board #1). Because both boards stay plugged into fixed sockets `#1` and `#2` of the internal USB hub, Windows remembers their port assignments consistently.

### Option B — Klipper Multi-MCU *(True Microsecond-Synchronized 6-to-8 Axis Kinematics)*
If you later connect the single rear USB cord to a Raspberry Pi, Mini-PC, or WSL2/Linux host running **Klipper**, Klipper natively fuses both Creality V4.2.7 boards into **one unified 8-driver motion controller** synchronized across the USB hub with `< 25 µs` step accuracy:
```ini
# Primary Board #1 (Bottom Tier Z=10mm: J1..J4)
[mcu]
serial: /dev/serial/by-path/platform-...-usb-0:1.1:1.0-port0
restart_method: command

# Secondary Board #2 (Upper Tray Z=58mm: J5..J8 + Servo)
[mcu board2]
serial: /dev/serial/by-path/platform-...-usb-0:1.2:1.0-port0
restart_method: command
```
*(Note: Because `CH340G` USB chips share identical USB serial strings, matching by `/dev/serial/by-path/...` locks Board #1 to Hub Port 1 and Board #2 to Hub Port 2 permanently!)*

---

## 7. Quick Wiring & Crimp Bill of Materials (BOM)

| Qty | Component | Specification / Fitment Note |
| :---: | :--- | :--- |
| **2×** | **Creality V4.2.7 Silent Mainboards** | `70.25 × 100.25 mm`, `8×` `M3 × 6 mm` mounting screws across Tier 1 & Tier 2 |
| **1×** | **`24V` DC Power Supply** | `24V 10A–15A` (`240W–350W`, e.g., MeanWell `LRS-350-24`) |
| **1×** | **NC Red Mushroom E-Stop Switch** | Wired inline on main `+24V` Red supply wire before WAGO #1 |
| **2×** | **WAGO `221-415` (5-Port Lever Blocks)** | Snaps into rear-right floor cradle; strip `11 mm` bare stranded copper |
| **4×** | **`16 AWG` (`1.5 mm²`) Insulated Ferrules** | `8–10 mm` copper pin crimped onto Board #1 & Board #2 `DC24V (+ / -)` leads |
| **1×** | **4-Port Multi-Socket USB 2.0 Hub** | Passive slim bar hub (`≤ 80 × 32 × 16 mm`) in front-left bay |
| **2×** | **Short Micro-USB to USB-A Data Cables** | `25–30 cm` data-rated (`D+`/`D-` verified, right-angle or compact straight plug) |
| **1×** | **`24V 4010` Axial Cooling Fan** | `40 × 40 × 10 mm` (`4× M3 × 16 mm` screws on left wall dual-tier splitter duct) |
