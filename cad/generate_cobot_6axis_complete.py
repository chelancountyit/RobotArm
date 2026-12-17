r"""
generate_cobot_6axis_complete.py
--------------------------------
Clean Redone 21-Part 6-Axis Tubular Cobot CAD & STL Generator (Blender 5.3 / bpy, 1 unit = 1.0 mm)

Hardware-Verified Drivetrain & Motor Weight Distribution:
  - Lower High-Torque Joints (42-40 Steppers, 42.3 x 42.3 x 40.0 mm):
      * J1 Waist:    42-40 + MGL17-G10 (10:1) + Hub-Down 16mm WINSINN 20T (Ø8mm) Alu Pulley -> 60T (30:1) + 2x uxcell 32907
      * J2 Shoulder: 42-40 + MGL17-G20 (20:1) + Teeth-Left 16mm WINSINN 20T (Ø8mm) Alu Pulley -> 60T (60:1) + 2x Kozelo 32906X
      * J3 Elbow:    42-40 (w/ pre-mounted Ø5mm 20T 6mm Alu Pulley) -> 60T (3:1, 200-2GT-6) + 2x uxcell 32907 (#5 & #6!)
  - Upper Lightweight Joints (42-34 Steppers, 42.3 x 42.3 x 34.0 mm — saves ~225 g cantilevered mass!):
      * J4 Forearm Roll: 42-34 (w/ 20T Alu Pulley) -> 60T (3:1) + 8mm ID Steel Flange Coupling #1 (Ø32mm base, 24mm BCD)
      * J5 Wrist Pitch:  42-34 (w/ 20T Alu Pulley) -> 60T (3:1) + 8mm ID Steel Flange Coupling #2 (Ø32mm base, 24mm BCD)
      * J6 Tool Roll:    42-34 (w/ 20T Alu Pulley) -> 60T (3:1) + 2x 8mm ID Steel Flange Couplings (#3 & #4, 24mm BCD)

Clean 21-Part .STL Roster (01..21) — zero legacy wrong-tooth or wrong-bearing filenames!
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Matrix

CAD_DIR = os.path.dirname(os.path.abspath(__file__))
if CAD_DIR not in sys.path:
    sys.path.insert(0, CAD_DIR)

import generate_cobot_base_shoulder as s1

OUT_STL_DIR = r"c:\inetpub\Tool\stl"
OUT_RENDER_DIR = r"C:\Users\Jessie\.gemini\antigravity\brain\3a1f2469-b1b6-4dc4-8ac5-9574acfdcc66"
os.makedirs(OUT_STL_DIR, exist_ok=True)
os.makedirs(OUT_RENDER_DIR, exist_ok=True)

TURRET_Y = s1.TURRET_Y                    # 36.0 mm
SH_Z = 163.5 + 58.0 + s1.J2_BELT_CENTER   # 280.11 mm (synced w/ 22mm vertical shoulder neck above Z=163.5mm!)
ARM1_X = -73.5                          # Upper Arm X centerline (X in [-109.5, -37.5])
COBOT_R = 36.0                          # Ø 72.0 mm Upper Arm OD (houses 2x uxcell 32907 Ø55mm OD bearings)
FOREARM_R = 33.0                        # Ø 66.0 mm Compact Lightweight Forearm OD (tailored for 34mm 42-34 motors!)

L1_LEN = 200.0                          # Modular 2" Schedule 40 PVC Bicep J2 -> J3 (78.0 mm = 3.07" cut 2" PVC pipe!)
ELBOW_Z = SH_Z + L1_LEN                 # 480.11 mm
J3_BELT_C = 58.61                       # 20T -> 60T w/ standard 200-2GT-6 belt!
J3_MOTOR_Z = ELBOW_Z - J3_BELT_C        # 421.50 mm

# Standard US 2" Schedule 40 PVC Pipe (ASTM D1785): OD = 2.375" (60.325 mm), ID = 2.067" (52.50 mm)
PVC2IN_OD_R = 30.1625
PVC2IN_ID_R = 26.25
PVC2IN_SOCK_R = 30.40                   # Ø 60.80 mm slip-fit female socket bore (+0.24 mm/side clearance)
PVC2IN_SOCK_DEPTH = 20.0                # 20.0 mm socket engagement depth per end (4x radial M3x10mm lock screws)

# Modular 2" Schedule 40 PVC Forearm ("Forehand") + Compact 42-34 Wrist/Head Chain:
ARM2_X = -2.5                           # Left face at -35.5 mm -> 2.0 mm air gap from Upper Arm (-37.5 mm) for 360-deg fold!
J4_SPLIT_Z = ELBOW_Z + 56.0             # 536.11 mm (Part 15 -> Part 16A J4 Roll slewing split)
L2_LEN = 210.0                          # Modular 2" Schedule 40 PVC Forearm J3 -> J5 (60.0 mm = 2.36" cut 2" PVC pipe, |L1-L2|=10mm!)
WRIST_Z = ELBOW_Z + L2_LEN              # 690.11 mm
HEAD_Z = WRIST_Z + 62.0                 # 752.11 mm
J6_BELT_C = 31.8                        # 20T -> 60T inside Head Pod via 164-2GT-6 belt

# Verified 8mm Rigid Steel Flange Coupling Datasheet:
#   ID = 8.0mm, Cylinder OD = 16.0mm, Base Flange OD = 32.0mm (3.0mm thick), Opposing Hole Diagonal Span = 24.0mm (r = 12.0mm)
FLANGE8_BASE_R = 16.25
FLANGE8_BOSS_R = 8.25
FLANGE8_BCD_R = 12.0


def make_cyl(name, r, h, center=(0, 0, 0), axis='Z', segs=64):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)
    if axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'Y'))
    elif axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'X'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return s1.create_obj_from_bmesh(name, bm)


def make_frustum_z(name, r_bot, r_top, z_bot, z_top, center_xy=(0.0, 0.0), segs=72):
    """Vertical Z-axis conical frustum for 45-degree support-free 2-inch PVC socket stops & exterior collar tapers."""
    bm = bmesh.new()
    h = max(0.2, z_top - z_bot)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r_bot, radius2=r_top, depth=h)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(center_xy[0], center_xy[1], (z_bot + z_top) * 0.5))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return s1.create_obj_from_bmesh(name, bm)


def make_arc_sector(name, r_in, r_out, ang0_deg, ang1_deg, h_min, h_max, center_uv=(0.0, 0.0), axis='Z', segs=72):
    """
    100% convex-quad-strip manifold annular arc prism for TMC2209 StallGuard4 Sensorless Homing Stoppers & Channels:
      - axis == 'Z': x = cx + r*cos(ang), y = cy + r*sin(ang), z in [h_min, h_max] (ang=0 is +X, +90 is +Y)
      - axis == 'X': x in [h_min, h_max], y = cy + r*sin(ang), z = cz + r*cos(ang) (ang=0 is +Z UP, +90 is +Y)
      - axis == 'Y': x = cx + r*sin(ang), y in [h_min, h_max], z = cz + r*cos(ang) (ang=0 is +Z UP, +90 is +X)
    """
    bm = bmesh.new()
    span_deg = max(1.0, ang1_deg - ang0_deg)
    steps = max(4, int(math.ceil(segs * (span_deg / 360.0))))
    c0, c1 = center_uv

    def to_xyz(r, a_rad, h):
        if axis == 'Z':
            return (c0 + r * math.cos(a_rad), c1 + r * math.sin(a_rad), h)
        elif axis == 'X':
            return (h, c0 + r * math.sin(a_rad), c1 + r * math.cos(a_rad))
        else:
            return (c0 + r * math.sin(a_rad), h, c1 + r * math.cos(a_rad))

    rings = []
    for i in range(steps + 1):
        a = math.radians(ang0_deg + span_deg * (i / steps))
        v_in_0 = bm.verts.new(to_xyz(r_in, a, h_min))
        v_out_0 = bm.verts.new(to_xyz(r_out, a, h_min))
        v_out_1 = bm.verts.new(to_xyz(r_out, a, h_max))
        v_in_1 = bm.verts.new(to_xyz(r_in, a, h_max))
        rings.append((v_in_0, v_out_0, v_out_1, v_in_1))

    # Start & end planar radial strike faces
    bm.faces.new((rings[0][0], rings[0][1], rings[0][2], rings[0][3]))
    bm.faces.new((rings[-1][3], rings[-1][2], rings[-1][1], rings[-1][0]))

    for i in range(steps):
        a0, a1, a2, a3 = rings[i]
        b0, b1, b2, b3 = rings[i + 1]
        bm.faces.new((a0, b0, b1, a1))  # h_min cap
        bm.faces.new((a1, b1, b2, a2))  # r_out cylindrical wall
        bm.faces.new((a2, b2, b3, a3))  # h_max cap
        bm.faces.new((a3, b3, b0, a0))  # r_in cylindrical wall

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return s1.create_obj_from_bmesh(name, bm)


def rotate_translate_obj(obj, rot_axis=None, rot_deg=0.0, translate=(0, 0, 0)):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if rot_axis and abs(rot_deg) > 1e-6:
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(rot_deg), 3, rot_axis))
    bmesh.ops.translate(bm, verts=bm.verts, vec=translate)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def carve_8mm_flange_coupling_seat(target_obj, prefix, center, axis='Z', m3_thru_len=16.0):
    """Carves verified Ø32.5mm x 3.2mm base pocket + Ø16.5mm x 11mm cylinder bore + 4x M3/M3.5 holes on Ø24.0mm diagonal BCD."""
    disc = make_cyl(prefix + "_FlangeDisc", FLANGE8_BASE_R, 3.3, center=center, axis=axis, segs=48)
    boss = make_cyl(prefix + "_FlangeBoss", FLANGE8_BOSS_R, 14.0, center=center, axis=axis, segs=36)
    shaft = make_cyl(prefix + "_Shaft8mm", 4.25, 28.0, center=center, axis=axis, segs=28)
    for c in (disc, boss, shaft):
        s1.bool_op(target_obj, c, 'DIFFERENCE')

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        u = FLANGE8_BCD_R * math.cos(rad)
        v = FLANGE8_BCD_R * math.sin(rad)
        if axis == 'Z':
            pt = (center[0] + u, center[1] + v, center[2])
        elif axis == 'X':
            pt = (center[0], center[1] + u, center[2] + v)
        else:
            pt = (center[0] + u, center[1], center[2] + v)
        mh = make_cyl(prefix + "_FlangeM35", 1.78, m3_thru_len, center=pt, axis=axis, segs=18)
        s1.bool_op(target_obj, mh, 'DIFFERENCE')


# ---------------------------------------------------------------------------
# Part 12: Compact Upper Arm J3 Elbow Pod (Open Slide-In 42-40 Motor Bay + 100% Straight-On 4x M3 Screw Access!)
# ---------------------------------------------------------------------------
def build_part12_upper_arm_link():
    """
    Part 12: Modular 2" Schedule 40 PVC Upper Elbow & 42-40 Motor Pod (146.0 mm tall):
      - RIGHT (+X) WIDE-OPEN SLIDE-IN 42-40 MOTOR BAY (X = -86.00 .. -37.75 mm):
          * Slide the 42-40 stepper motor (with its 20T pulley & JST cable already attached!) straight in horizontally
            from the open right (+X) side until its front face seats flat against the 5.50 mm bulkhead (X = -86.00 mm).
          * Upper 45° corner chamfers clear NEMA-17 corner flats while stiffening the bridge under the right 32907 cup.
          * Rear (+Y) 45° Gothic JST plug & wire notch allows orienting the motor plug either Right (+X) or Rear (+Y)!
      - LEFT (-X) WIDE-OPEN 4-SCREW & BELT CHAMBER (X = -109.50 .. -91.50 mm, closed flush by Part 13 Cap):
          * Enlarged 43.0 x 47.0 mm (corner_r = 6.5 mm) open left chamber exposes ALL FOUR NEMA-17 M3 tensioning slots
            (Y = TURRET_Y +/- 15.5 mm, Z = J3_MOTOR_Z +/- 15.5 +/- 2.0 mm) in 100% unobstructed straight-in line-of-sight
            with >= 5.8 mm radial washer & Allen-wrench/screwdriver clearance around every screw!
          * Precision Ø 22.50 mm vertical stadium pilot slot guides the NEMA-17 Ø 22 mm boss smoothly across +/-2.0 mm
            belt-tensioning travel without twist, while passing the pre-mounted 20T pulley straight through.
          * 45° self-supporting underside ramp on the left belt boss keeps the Z = 380.1 mm left PVC lock screw 100% open!
    """
    z_bot = ELBOW_Z - 110.0
    z_pvc_stop = z_bot + PVC2IN_SOCK_DEPTH          # ELBOW_Z - 90.0 mm (390.11 mm)
    tube_h = ELBOW_Z - z_bot

    tube = make_cyl("12_Upper_Arm_J3_32907_Housing", COBOT_R - 0.25, tube_h, center=(ARM1_X, TURRET_Y, z_bot + tube_h * 0.5), segs=72)
    elbow_drum = make_cyl("J3Elbow32907Drum", COBOT_R, 72.0, center=(ARM1_X, TURRET_Y, ELBOW_Z), axis='X', segs=72)
    s1.bool_op(tube, elbow_drum, 'UNION')

    # Left (-X = -109.50 mm) Flush Belt & 4-Screw Housing Boss w/ Exact 45° Support-Free Bottom Ramp (clears Z=380.1mm PVC screw!)
    boss_len_x = 34.5                               # Spans X = -109.50 .. -75.00 mm (mates dead-flush with Part 13 Cap @ X = -109.50!)
    boss_cx = -109.50 + boss_len_x * 0.5
    left_boss_low = s1.make_rounded_box_x(
        "J3LeftScrewHousingBoss",
        len_x=boss_len_x,
        size_y=55.6,
        size_z=55.0,
        corner_r=8.5,
        center=(boss_cx, TURRET_Y, J3_MOTOR_Z),
        segs_corner=8,
    )
    left_boss_mid = s1.make_box(
        "J3LeftHousingWeb",
        boss_len_x,
        55.6,
        J3_BELT_C,
        center=(boss_cx, TURRET_Y, (ELBOW_Z + J3_MOTOR_Z) * 0.5),
    )
    s1.bool_op(left_boss_low, left_boss_mid, 'UNION')
    # Trim bottom-left corner at 45° below Z = J3_MOTOR_Z - 27.5 (394.0 mm) so zero >45° overhang exists outside tube!
    ramp_cut = s1.make_box("J3LeftBoss45SupportFreeTrim", 28.0, 64.0, 28.0, center=(0.0, 0.0, 0.0))
    rotate_translate_obj(ramp_cut, rot_axis='Y', rot_deg=45.0, translate=(-109.50, TURRET_Y, J3_MOTOR_Z - 47.3))
    s1.bool_op(left_boss_low, ramp_cut, 'DIFFERENCE')
    s1.bool_op(tube, left_boss_low, 'UNION')

    # Internal Motor Mounting Bulkhead Block ensuring full 5.50 mm solid faceplate & flat floor/ceiling inside cylinder
    motor_bulkhead = s1.make_box("J3MotorBulkhead", 64.0, 58.0, 52.0, center=(ARM1_X, TURRET_Y, J3_MOTOR_Z))
    outer_keep = make_cyl("UpperOuterKeep", COBOT_R - 0.35, tube_h + 80.0, center=(ARM1_X, TURRET_Y, z_bot + tube_h * 0.5), segs=72)
    elbow_keep = make_cyl("ElbowOuterKeep", COBOT_R - 0.10, 71.8, center=(ARM1_X, TURRET_Y, ELBOW_Z), axis='X', segs=72)
    s1.bool_op(outer_keep, elbow_keep, 'UNION')
    s1.bool_op(motor_bulkhead, outer_keep, 'INTERSECT')
    s1.bool_op(tube, motor_bulkhead, 'UNION')

    # Downward Ø 60.80 mm x 20.0 mm Female 2" PVC Socket + Exact 45.0° Self-Supporting Conical Stop (0 supports!)
    pvc_sock = make_cyl("BicepUpper2InPvcSocket", PVC2IN_SOCK_R, PVC2IN_SOCK_DEPTH + 1.0, center=(ARM1_X, TURRET_Y, z_bot + (PVC2IN_SOCK_DEPTH - 1.0) * 0.5), segs=72)
    pvc_cone = make_frustum_z("BicepUpperPvc45Cone", PVC2IN_SOCK_R, 23.0, z_pvc_stop - 0.2, z_pvc_stop + 7.2, center_xy=(ARM1_X, TURRET_Y), segs=72)
    s1.bool_op(tube, pvc_sock, 'DIFFERENCE')
    s1.bool_op(tube, pvc_cone, 'DIFFERENCE')

    # 4x Radial M3x10mm 2" PVC Pipe Lock-Screw Pilot Holes (@ Z = z_bot + 10.0 = 380.11 mm, 14mm below left belt boss!)
    for ang in (0, 90, 180, 270):
        rad = math.radians(ang)
        hx = ARM1_X + 33.0 * math.cos(rad)
        hy = TURRET_Y + 33.0 * math.sin(rad)
        axis = 'X' if ang in (0, 180) else 'Y'
        lh = make_cyl("UpperPvcLockM3Hole", 1.65, 14.0, center=(hx, hy, z_bot + 10.0), axis=axis, segs=20)
        s1.bool_op(tube, lh, 'DIFFERENCE')

    # Upper internal elbow wire plenum + 2x USB-A Plug-Ready North/South Stadium Bypass Ducts (0.6mm clean overlap, zero tangency!)
    core_top = make_cyl("UpperArmElbowCore", 23.6, 26.0, center=(ARM1_X, TURRET_Y, ELBOW_Z - 11.0), segs=56)
    s1.bool_op(tube, core_top, 'DIFFERENCE')

    for sy in (-1, 1):
        wduct = s1.make_stadium_lug(
            "J3WireBypassStadiumDuct",
            ARM1_X - 4.8,
            TURRET_Y + sy * 27.5,
            ARM1_X + 4.8,
            TURRET_Y + sy * 27.5,
            radius=4.5,
            height=96.0,
            z_bottom=z_pvc_stop - 2.0,
            segs=24,
        )
        s1.bool_op(tube, wduct, 'DIFFERENCE')

    # --- 1) RIGHT (+X) WIDE-OPEN SLIDE-IN 42-40 STEPPER MOTOR BAY (X = -86.00 .. -28.00 mm -> 100% open on +X right side!) ---
    # Front NEMA-17 face seats flat against X = -86.00 mm (5.50 mm thick bulkhead X = -91.50 .. -86.00 mm).
    # 43.6 mm Y width x 47.2 mm Z height (+/-2.0 mm vertical belt-tensioning room!) w/ rounded corners clearing NEMA-17 chamfers!
    m_cav_len = 58.0                                # X = -86.00 .. -28.00 mm (exits cleanly out +X right wall @ X = -37.75!)
    m_cav = s1.make_rounded_box_x(
        "J3_4240_SlideInMotorBay",
        len_x=m_cav_len,
        size_y=43.6,
        size_z=47.2,
        corner_r=4.2,
        center=(-86.00 + m_cav_len * 0.5, TURRET_Y, J3_MOTOR_Z),
        segs_corner=6,
    )
    # Rear (+Y) 45° Gothic JST Plug & Motor-Lead Access Window (works whether JST faces Right +X or Rear +Y!)
    jst_win = s1.make_gothic_arch_cut(
        "J3RearJstGothicWindow",
        span_w=20.0,
        depth_thk=24.0,
        z_bot=J3_MOTOR_Z - 12.0,
        z_rect_top=J3_MOTOR_Z + 4.0,
        center_xy=(-50.0, TURRET_Y + 26.0),
        wall_axis='X',
    )
    s1.bool_op(tube, m_cav, 'DIFFERENCE')
    s1.bool_op(tube, jst_win, 'DIFFERENCE')

    # --- 2) LEFT (-X) WIDE-OPEN BELT & 4-SCREW ACCESS CHAMBER (X = -110.50 .. -91.50 mm -> 19.0 mm deep, flat floor @ X = -91.50!) ---
    # Exposes ALL 4 NEMA-17 M3 tensioning slots (Y = +/-15.5, Z = +/-15.5 +/- 2.0) with >= 5.8 mm radial washer & Allen-key clearance!
    ch_len = 19.0                                   # X = -110.50 .. -91.50 mm
    ch_cx = -91.50 - ch_len * 0.5                   # -101.00 mm
    belt_c1 = make_cyl("J3BeltChamberTop", 30.2, ch_len, center=(ch_cx, TURRET_Y, ELBOW_Z), axis='X', segs=64)
    belt_c2 = s1.make_rounded_box_x(
        "J3BeltAnd4ScrewChamberBot",
        len_x=ch_len,
        size_y=43.0,
        size_z=47.0,
        corner_r=6.5,
        center=(ch_cx, TURRET_Y, J3_MOTOR_Z),
        segs_corner=8,
    )
    belt_mid = s1.make_box("J3BeltChamberMid", ch_len, 43.0, J3_BELT_C, center=(ch_cx, TURRET_Y, (ELBOW_Z + J3_MOTOR_Z) * 0.5))
    for bc in (belt_c1, belt_c2, belt_mid):
        s1.bool_op(tube, bc, 'DIFFERENCE')

    # --- 3) PRECISION VERTICAL STADIUM PILOT TRACK (Ø 22.50 mm, +/-2.0 mm Z) & 4x SMOOTH M3 TENSIONING SLOTS THRU 5.50 mm BULKHEAD ---
    m_pilot_slot = s1.make_stadium_slot_x(
        "J3_NemaPilot22_VerticalTrack",
        y0=TURRET_Y,
        z0=J3_MOTOR_Z - 2.0,
        y1=TURRET_Y,
        z1=J3_MOTOR_Z + 2.0,
        radius=11.25,
        len_x=14.0,
        x_center=-88.75,
        segs=36,
    )
    s1.bool_op(tube, m_pilot_slot, 'DIFFERENCE')

    for sy in (-1, 1):
        for sz in (-1, 1):
            m3_slot = s1.make_stadium_slot_x(
                f"J3NemaM3TensionSlot_{sy}_{sz}",
                y0=TURRET_Y + sy * 15.5,
                z0=J3_MOTOR_Z + sz * 15.5 - 2.0,
                y1=TURRET_Y + sy * 15.5,
                z1=J3_MOTOR_Z + sz * 15.5 + 2.0,
                radius=1.72,
                len_x=14.0,
                x_center=-88.75,
                segs=22,
            )
            s1.bool_op(tube, m3_slot, 'DIFFERENCE')

    # Dual Back-to-Back uxcell 32907 (35x55x14mm) Tapered Roller Bearing Seats (Bearings #5 & #6)!
    cone_thru = make_cyl("J3_32907_ConeClear", 23.8, 62.0, center=(-64.5, TURRET_Y, ELBOW_Z), axis='X', segs=64)
    cup_right = make_cyl("J3_32907_RightCup_B5", s1.B32907_OD_R, 14.5, center=(-44.25, TURRET_Y, ELBOW_Z), axis='X', segs=64)
    cup_left = make_cyl("J3_32907_LeftCup_B6", s1.B32907_OD_R, 14.5, center=(-84.75, TURRET_Y, ELBOW_Z), axis='X', segs=64)
    for b in (cone_thru, cup_right, cup_left):
        s1.bool_op(tube, b, 'DIFFERENCE')

    # 4x Part 13 Flush Cap M3 Tap Holes (2x on upper drum @ 35° & 145°, 2x on thick straight side flanks @ Z = J3_MOTOR_Z!)
    cap_tap_pts = [
        (TURRET_Y + (COBOT_R - 3.2) * math.cos(math.radians(35.0)),  ELBOW_Z + (COBOT_R - 3.2) * math.sin(math.radians(35.0))),
        (TURRET_Y + (COBOT_R - 3.2) * math.cos(math.radians(145.0)), ELBOW_Z + (COBOT_R - 3.2) * math.sin(math.radians(145.0))),
        (TURRET_Y - 24.65, J3_MOTOR_Z),
        (TURRET_Y + 24.65, J3_MOTOR_Z),
    ]
    for cy, cz in cap_tap_pts:
        ch = make_cyl("J3CapM3Tap", 1.48, 11.0, center=(-105.0, cy, cz), axis='X', segs=18)
        s1.bool_op(tube, ch, 'DIFFERENCE')

    # --- J3 ELBOW TMC2209 SENSORLESS HOMING ARC STOP CHANNEL (+/-155.0 deg travel, 34 deg solid lower stop block!) ---
    j3_stop_groove = make_arc_sector(
        "J3SensorlessStopArcGroove",
        r_in=28.40,
        r_out=32.80,
        ang0_deg=-163.0,
        ang1_deg=163.0,
        h_min=-41.0,
        h_max=-36.8,
        center_uv=(TURRET_Y, ELBOW_Z),
        axis='X',
        segs=84,
    )
    s1.bool_op(tube, j3_stop_groove, 'DIFFERENCE')

    # 0° Upright Witness Alignment Notch on J3 Right Rim (+Z top dead center)
    j3_witness = s1.make_box("J3ZeroWitnessMark", 4.0, 1.5, 2.2, center=(-38.8, TURRET_Y, ELBOW_Z + COBOT_R - 0.5))
    s1.bool_op(tube, j3_witness, 'DIFFERENCE')

    return tube


# ---------------------------------------------------------------------------
# Part 13: Upper Arm J3 Belt & 4-Screw Chamber Flush Cover Cap
# ---------------------------------------------------------------------------
def build_part13_upper_arm_cap():
    cap_x = -109.5
    c_top = make_cyl("13_Upper_Arm_J3_Belt_Flush_Cap", COBOT_R, 4.4, center=(cap_x - 1.8, TURRET_Y, ELBOW_Z), axis='X', segs=64)
    c_bot_face = s1.make_rounded_box_x(
        "J3CapBotOuter",
        len_x=4.8,
        size_y=55.6,
        size_z=55.0,
        corner_r=8.5,
        center=(cap_x - 1.8, TURRET_Y, J3_MOTOR_Z),
        segs_corner=8,
    )
    c_mid_face = s1.make_box("J3CapOuterWeb", 5.2, 55.6, J3_BELT_C, center=(cap_x - 1.8, TURRET_Y, (ELBOW_Z + J3_MOTOR_Z) * 0.5))
    s1.bool_op(c_top, c_bot_face, 'UNION')
    s1.bool_op(c_top, c_mid_face, 'UNION')
    # Fly-cut left (cap_x - 3.6) and right (cap_x) faces dead-flat so zero coplanar boolean membranes exist!
    trim_l = s1.make_box("J3CapTrimL", 4.0, 90.0, 160.0, center=(cap_x - 5.6, TURRET_Y, (ELBOW_Z + J3_MOTOR_Z) * 0.5))
    trim_r = s1.make_box("J3CapTrimR", 4.0, 90.0, 160.0, center=(cap_x + 2.0, TURRET_Y, (ELBOW_Z + J3_MOTOR_Z) * 0.5))
    s1.bool_op(c_top, trim_l, 'DIFFERENCE')
    s1.bool_op(c_top, trim_r, 'DIFFERENCE')

    # Shallow 2.8 mm centering lip (anchored 0.8mm inside plate, stops @ X = -106.7 mm -> 11.7 mm clear of all 4 M3 screw heads!)
    plug_bot = s1.make_rounded_box_x(
        "J3CapPlugBot",
        len_x=3.6,
        size_y=42.4,
        size_z=46.4,
        corner_r=6.2,
        center=(cap_x + 1.0, TURRET_Y, J3_MOTOR_Z),
        segs_corner=8,
    )
    web_h = max(14.0, J3_BELT_C - 26.0)
    plug_mid = s1.make_box("J3CapPlugWeb", 3.4, 42.4, web_h, center=(cap_x + 1.1, TURRET_Y, J3_MOTOR_Z + web_h * 0.5))
    s1.bool_op(c_top, plug_bot, 'UNION')
    s1.bool_op(c_top, plug_mid, 'UNION')

    cap_thru_pts = [
        (TURRET_Y + (COBOT_R - 3.2) * math.cos(math.radians(35.0)),  ELBOW_Z + (COBOT_R - 3.2) * math.sin(math.radians(35.0))),
        (TURRET_Y + (COBOT_R - 3.2) * math.cos(math.radians(145.0)), ELBOW_Z + (COBOT_R - 3.2) * math.sin(math.radians(145.0))),
        (TURRET_Y - 24.65, J3_MOTOR_Z),
        (TURRET_Y + 24.65, J3_MOTOR_Z),
    ]
    for cy, cz in cap_thru_pts:
        ch = make_cyl("J3CapM3Thru", 1.72, 12.0, center=(cap_x - 1.0, cy, cz), axis='X', segs=18)
        s1.bool_op(c_top, ch, 'DIFFERENCE')
    return c_top


# ---------------------------------------------------------------------------
# Part 14: Joint 3 Elbow 60-Tooth Hollow 32907 Preload Gear (3:1 w/ Motor 20T)
# ---------------------------------------------------------------------------
def build_part14_elbow_60T_32907_gear():
    """
    Part 14: Support-Free High-Capacity Hollow-Bore 60T Elbow Driven & 32907 Preload Gear (X = -103.40 .. -92.00 mm):
      - Enlarged Ø 24.20 mm Hollow Wire Bore (bore_r = 12.10 mm, +26% area!) for USB Camera + wrist steppers + servo + audio/LEDs!
      - 4x M3 preload bolt thru-holes on Ø 29.9 mm BCD (R = 14.95 mm; 3mm M3 heads sit in the 6.1mm air space inside Part 13 cap).
      - Exports flat on Z=0 via print_rot = 'Y:-90.0' (ZERO supports!).
    """
    bore_r = 12.10
    flange_r = 20.30
    z_top = 11.40

    gear = s1.make_support_free_gt2_gear(
        "14_Joint3_Elbow_60T_32907_Preload_Gear",
        lambda r_tooth: [
            (bore_r,   0.00),
            (flange_r, 0.00),
            (flange_r, 0.75),
            (r_tooth,  1.60),
            (r_tooth,  8.05),
            (flange_r, 10.45),
            (flange_r, z_top),
            (bore_r,   z_top),
        ],
        center_xy=(0.0, 0.0),
        teeth=60,
    )

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        mh = make_cyl("J3GearPreloadM3Thru", 1.72, 24.0, center=(14.95 * math.cos(rad), 14.95 * math.sin(rad), z_top * 0.5), segs=22)
        s1.bool_op(gear, mh, 'DIFFERENCE')

    rotate_translate_obj(gear, rot_axis='Y', rot_deg=90.0, translate=(-103.40, TURRET_Y, ELBOW_Z))
    gear["print_rot"] = "Y:-90.0"
    return gear


# ---------------------------------------------------------------------------
# Part 15: Offset Elbow Hub (Ø35mm Hollow 32907 Spindle + Compact 42-34 J4 Motor Bay!)
# ---------------------------------------------------------------------------
def build_part15_forearm_elbow_hub_4234():
    """Tailored for 42-34 Stepper #4 with enlarged Ø24.4mm Elbow Bore & 4x 20x9.2mm Stadium Plug-Pass Ducts (760 mm^2 total)!"""
    hub = make_cyl("15_Forearm_32907_Hub_J4_4234", FOREARM_R, 66.0, center=(ARM2_X, TURRET_Y, ELBOW_Z), axis='X', segs=64)
    riser = make_cyl("ForearmLowerBarrel4234", FOREARM_R - 0.04, 56.0, center=(ARM2_X, TURRET_Y, ELBOW_Z + 28.0), segs=64)
    cone_step = make_cyl("J3Right32907ConeStep", 20.8, 3.2, center=(-35.9, TURRET_Y, ELBOW_Z), axis='X', segs=56)
    journal = make_cyl("J3HollowSpindle35mm_32907", 17.475, 55.0, center=(-61.8, TURRET_Y, ELBOW_Z), axis='X', segs=64)
    roll_collar = make_cyl("J4RollSlewingCollar", 26.8, 11.0, center=(ARM2_X, TURRET_Y, J4_SPLIT_Z + 4.5), segs=64)
    for sub in (riser, cone_step, journal, roll_collar):
        s1.bool_op(hub, sub, 'UNION')

    j3_wire = make_cyl("J3_32907_HollowWireBore244", 12.2, 150.0, center=(-45.0, TURRET_Y, ELBOW_Z), axis='X', segs=48)
    s1.bool_op(hub, j3_wire, 'DIFFERENCE')

    j4_mcav = s1.make_box("J4_4234_CompactCavity", 43.2, 43.2, 35.5, center=(ARM2_X, TURRET_Y, ELBOW_Z + 33.5))
    # Upper annular wire plenum inside J4RollSlewingCollar so all 4 stadium ducts feed freely into Part 16!
    j4_plenum = make_cyl("J4UpperCablePlenum", 24.6, 10.5, center=(ARM2_X, TURRET_Y, J4_SPLIT_Z + 5.5), segs=56)
    j4_pulley_pass = make_cyl("J4_20T_AluPulleyChamber", 15.5, 20.0, center=(ARM2_X, TURRET_Y, J4_SPLIT_Z + 2.0), segs=36)
    j4_8mm_pin = make_cyl("J4_8mmSteelAxleSeat", 4.08, 26.0, center=(ARM2_X, TURRET_Y, J4_SPLIT_Z - 2.0), segs=28)
    j4_grub_pass = make_cyl("J4CollarSetScrewPass", 3.4, 28.0, center=(ARM2_X, TURRET_Y - 19.0, J4_SPLIT_Z + 7.2), axis='Y', segs=22)
    for c in (j4_mcav, j4_plenum, j4_pulley_pass, j4_8mm_pin, j4_grub_pass):
        s1.bool_op(hub, c, 'DIFFERENCE')

    # 4x Wide 20.0 x 9.2 mm Stadium Bypass Ducts around the 42-34 J4 motor (each passes a full molded USB-A or 6-pin JST plug!)
    for sy in (-1, 1):
        w_ns = s1.make_stadium_lug(
            "J4WireBypassNS",
            ARM2_X - 5.4,
            TURRET_Y + sy * 24.6,
            ARM2_X + 5.4,
            TURRET_Y + sy * 24.6,
            radius=4.6,
            height=84.0,
            z_bottom=ELBOW_Z - 2.0,
            segs=22,
        )
        s1.bool_op(hub, w_ns, 'DIFFERENCE')
    for sx in (-1, 1):
        w_ew = s1.make_stadium_lug(
            "J4WireBypassEW",
            ARM2_X + sx * 24.6,
            TURRET_Y - 5.4,
            ARM2_X + sx * 24.6,
            TURRET_Y + 5.4,
            radius=4.6,
            height=84.0,
            z_bottom=ELBOW_Z - 2.0,
            segs=22,
        )
        s1.bool_op(hub, w_ew, 'DIFFERENCE')

    for sx in (-1, 1):
        for sy in (-1, 1):
            mh = make_cyl("J4NemaM3", 1.72, 20.0, center=(ARM2_X + sx * 15.5, TURRET_Y + sy * 15.5, J4_SPLIT_Z + 2.0), segs=16)
            s1.bool_op(hub, mh, 'DIFFERENCE')

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        py = TURRET_Y + 14.95 * math.cos(rad)
        pz = ELBOW_Z + 14.95 * math.sin(rad)
        mh = make_cyl("J3_32907_PreloadTapM3", 1.48, 20.0, center=(-81.5, py, pz), axis='X', segs=18)
        s1.bool_op(hub, mh, 'DIFFERENCE')

    # --- 1) J3 ELBOW TMC2209 SENSORLESS HOMING STOP DOG (Mates into Part 12's right-cheek arc groove -> +/-155.0 deg hard-stop!) ---
    j3_stop_dog = make_arc_sector(
        "J3SensorlessStopDog",
        r_in=28.80,
        r_out=32.40,
        ang0_deg=-8.0,
        ang1_deg=8.0,
        h_min=-40.2,
        h_max=-34.3,
        center_uv=(TURRET_Y, ELBOW_Z),
        axis='X',
        segs=48,
    )
    s1.bool_op(hub, j3_stop_dog, 'UNION')

    # --- 2) J4 FOREARM ROLL TMC2209 SENSORLESS HOMING & ANTI-WRAP STOP DOG (+/-165.0 deg hard-stop inside Part 16!) ---
    # Placed at +45° diagonal (15.4 mm clear of all 4 NS/EW wire bypass ducts!) on J4RollSlewingCollar.
    j4_stop_dog = make_arc_sector(
        "J4SensorlessStopDog",
        r_in=25.60,
        r_out=29.80,
        ang0_deg=37.0,
        ang1_deg=53.0,
        h_min=J4_SPLIT_Z - 1.2,
        h_max=J4_SPLIT_Z + 3.2,
        center_uv=(ARM2_X, TURRET_Y),
        axis='Z',
        segs=48,
    )
    s1.bool_op(hub, j4_stop_dog, 'UNION')

    # 0° Witness Marks for J3 (+Z top on left cheek) & J4 (-Y front at J4 split line)
    j3_hub_wit = s1.make_box("J3HubZeroWitness", 3.6, 1.5, 2.2, center=(-34.4, TURRET_Y, ELBOW_Z + FOREARM_R - 0.5))
    j4_hub_wit = s1.make_box("J4HubZeroWitness", 1.5, 2.2, 2.6, center=(ARM2_X, TURRET_Y - FOREARM_R + 0.5, J4_SPLIT_Z - 1.5))
    s1.bool_op(hub, j3_hub_wit, 'DIFFERENCE')
    s1.bool_op(hub, j4_hub_wit, 'DIFFERENCE')

    return hub


# ---------------------------------------------------------------------------
# Part 16A: Modular J4 Roll 8mm Flange #1 + Sensorless Stop Groove -> 2" Schedule 40 PVC Base Coupler
# ---------------------------------------------------------------------------
def build_part16a_forearm_j4_pvc2in_coupler():
    """
    Part 16A: Compact 36.0 mm-tall J4 Roll Base Coupler -> Upward 2" Schedule 40 PVC Female Socket:
      - Bottom mates onto Part 15's J4RollSlewingCollar with internal 346° J4 sensorless stop groove (+/-165.0° anti-wrap!).
      - Houses 8mm Steel Flange Coupling #1 (dropped straight down through the wide-open Ø60.8mm top PVC socket!)
        + 2x North/South J4 cable pass-through windows exiting 100% INSIDE the Ø52.5mm hollow bore of the 2" PVC pipe!
      - Upward Ø 60.80 mm x 20.0 mm Female 2" PVC Socket (Z = J4_SPLIT_Z + 16.0 .. J4_SPLIT_Z + 36.0 mm) + 4x radial M3 lock holes.
    """
    z0 = J4_SPLIT_Z
    z_pvc_floor = z0 + 16.0
    z_top = z_pvc_floor + PVC2IN_SOCK_DEPTH         # z0 + 36.0 mm
    outer_r = 34.80                                 # Ø 69.6 mm (4.40 mm solid wall around Ø 60.80 mm 2" PVC socket!)

    coupler = make_cyl("16a_Forearm_J4_Pvc2In_Base_Coupler", FOREARM_R, 11.0, center=(ARM2_X, TURRET_Y, z0 + 5.5), segs=72)
    flare = make_frustum_z("J4Coupler45Flare", FOREARM_R, outer_r, z0 + 9.2, z0 + 11.2, center_xy=(ARM2_X, TURRET_Y), segs=72)
    upper_col = make_cyl("J4CouplerPvcCollar", outer_r, z_top - (z0 + 10.8), center=(ARM2_X, TURRET_Y, (z0 + 10.8 + z_top) * 0.5), segs=72)
    s1.bool_op(coupler, flare, 'UNION')
    s1.bool_op(coupler, upper_col, 'UNION')

    roll_sock = make_cyl("J4FemaleRollSocket", 27.05, 11.6, center=(ARM2_X, TURRET_Y, z0 + 4.8), segs=72)
    pvc_sock = make_cyl("ForearmLower2InPvcSocket", PVC2IN_SOCK_R, PVC2IN_SOCK_DEPTH + 2.0, center=(ARM2_X, TURRET_Y, z_pvc_floor + (PVC2IN_SOCK_DEPTH + 2.0) * 0.5), segs=72)
    s1.bool_op(coupler, roll_sock, 'DIFFERENCE')
    s1.bool_op(coupler, pvc_sock, 'DIFFERENCE')

    carve_8mm_flange_coupling_seat(coupler, "J4Flange1", center=(ARM2_X, TURRET_Y, z0 + 14.4), axis='Z')
    grub_port = make_cyl("J4Flange1SetScrewPort", 3.25, 28.0, center=(ARM2_X, TURRET_Y - 21.0, z0 + 7.2), axis='Y', segs=22)
    s1.bool_op(coupler, grub_port, 'DIFFERENCE')

    # 2x North/South J4-Roll Cable Windows (R_in=16.6 > 16.25mm steel flange, R_max=25.02 < 26.25mm 2" PVC Pipe ID!)
    for sy in (-1, 1):
        j4_pass = s1.make_stadium_lug(
            "J4RollBulkheadWirePass",
            ARM2_X - 4.6,
            TURRET_Y + sy * 20.6,
            ARM2_X + 4.6,
            TURRET_Y + sy * 20.6,
            radius=4.0,
            height=24.0,
            z_bottom=z0 - 1.0,
            segs=22,
        )
        s1.bool_op(coupler, j4_pass, 'DIFFERENCE')

    # Internal 346° J4 Sensorless Homing & Wire-Wrap Stop Groove (+/-165.0° hard-stop!)
    j4_stop_groove = make_arc_sector(
        "J4SensorlessStopArcGroove",
        r_in=26.50,
        r_out=30.20,
        ang0_deg=-128.0,
        ang1_deg=218.0,
        h_min=z0 - 0.8,
        h_max=z0 + 3.65,
        center_uv=(ARM2_X, TURRET_Y),
        axis='Z',
        segs=96,
    )
    s1.bool_op(coupler, j4_stop_groove, 'DIFFERENCE')

    for ang in (0, 90, 180, 270):
        rad = math.radians(ang)
        hx = ARM2_X + 32.5 * math.cos(rad)
        hy = TURRET_Y + 32.5 * math.sin(rad)
        axis = 'X' if ang in (0, 180) else 'Y'
        lh = make_cyl("ForearmLowerPvcLockM3", 1.65, 14.0, center=(hx, hy, z_pvc_floor + 10.0), axis=axis, segs=20)
        s1.bool_op(coupler, lh, 'DIFFERENCE')

    j4_fore_wit = s1.make_box("J4ForeZeroWitness", 1.5, 2.2, 2.5, center=(ARM2_X, TURRET_Y - FOREARM_R + 0.5, z0 + 1.35))
    s1.bool_op(coupler, j4_fore_wit, 'DIFFERENCE')

    return coupler


# ---------------------------------------------------------------------------
# Part 16B: Modular 2" Schedule 40 PVC Socket -> J5 42-34 Wrist Motor Pod + J5 Sensorless Stop Dog
# ---------------------------------------------------------------------------
def build_part16b_forearm_j5_pvc2in_wrist_pod():
    """
    Part 16B: Compact 2" Schedule 40 PVC -> J5 42-34 Wrist Pitch Motor Pod (131.0 mm tall):
      - Downward Ø 60.80 mm x 20.0 mm Female 2" PVC Slip-Socket (Z = WRIST_Z - 98.0 .. WRIST_Z - 78.0 mm)
        with exact 45.0° self-supporting conical PVC stop (prints upright on Z_pod_bot with ZERO socket supports!).
      - Cut Forearm 2" PVC Pipe length = L2 - 150.0 mm (60.0 mm / 2.36" for L2 = 210 mm!).
    """
    j5_belt_c = 45.0
    j5_motor_z = WRIST_Z - j5_belt_c
    z_pod_bot = WRIST_Z - 98.0
    z_pvc_stop = z_pod_bot + PVC2IN_SOCK_DEPTH      # WRIST_Z - 78.0 mm
    outer_r = 34.80                                 # Ø 69.6 mm lower 2" PVC socket collar

    pod = make_cyl("16b_Forearm_J5_Pvc2In_Wrist_Pod", outer_r, 24.0, center=(ARM2_X, TURRET_Y, z_pod_bot + 12.0), segs=72)
    taper = make_frustum_z("J5PodPvcTaper", outer_r, FOREARM_R - 0.25, z_pod_bot + 23.6, z_pod_bot + 26.0, center_xy=(ARM2_X, TURRET_Y), segs=72)
    upper_body = make_cyl("J5PodUpperTube", FOREARM_R - 0.25, WRIST_Z - (z_pod_bot + 25.6), center=(ARM2_X, TURRET_Y, (z_pod_bot + 25.6 + WRIST_Z) * 0.5), segs=64)
    w_drum = make_cyl("J5WristDrum", FOREARM_R, 66.0, center=(ARM2_X, TURRET_Y, WRIST_Z), axis='X', segs=64)
    for sub in (taper, upper_body, w_drum):
        s1.bool_op(pod, sub, 'UNION')

    # Downward Ø 60.80 mm x 20.0 mm Female 2" PVC Socket + Exact 45.0° Self-Supporting Conical Stop (0 supports!)
    pvc_sock = make_cyl("ForearmUpper2InPvcSocket", PVC2IN_SOCK_R, PVC2IN_SOCK_DEPTH + 1.0, center=(ARM2_X, TURRET_Y, z_pod_bot + (PVC2IN_SOCK_DEPTH - 1.0) * 0.5), segs=72)
    pvc_cone = make_frustum_z("ForearmUpperPvc45Cone", PVC2IN_SOCK_R, 22.8, z_pvc_stop - 0.2, z_pvc_stop + 7.4, center_xy=(ARM2_X, TURRET_Y), segs=72)
    s1.bool_op(pod, pvc_sock, 'DIFFERENCE')
    s1.bool_op(pod, pvc_cone, 'DIFFERENCE')

    for ang in (0, 90, 180, 270):
        rad = math.radians(ang)
        hx = ARM2_X + 32.5 * math.cos(rad)
        hy = TURRET_Y + 32.5 * math.sin(rad)
        axis = 'X' if ang in (0, 180) else 'Y'
        lh = make_cyl("ForearmUpperPvcLockM3", 1.65, 14.0, center=(hx, hy, z_pod_bot + 10.0), axis=axis, segs=20)
        s1.bool_op(pod, lh, 'DIFFERENCE')

    j5_bulk = s1.make_box("J5MotorBulkhead4234", 56.0, 52.0, 46.0, center=(ARM2_X, TURRET_Y, j5_motor_z))
    keep = make_cyl("ForeKeep", FOREARM_R - 0.35, 96.0, center=(ARM2_X, TURRET_Y, WRIST_Z - 30.0), segs=64)
    wkeep = make_cyl("WristKeep", FOREARM_R - 0.10, 65.8, center=(ARM2_X, TURRET_Y, WRIST_Z), axis='X', segs=64)
    s1.bool_op(keep, wkeep, 'UNION')
    s1.bool_op(j5_bulk, keep, 'INTERSECT')
    s1.bool_op(pod, j5_bulk, 'UNION')

    # 3x Wide Plug-Ready Stadium Bypass Ducts feeding straight from the Ø52.5mm 2" PVC bore around the J5 42-34 motor!
    for sy in (-1, 1):
        wd = s1.make_stadium_lug(
            "J5WireBypassNS",
            ARM2_X - 8.6,
            TURRET_Y + sy * 23.4,
            ARM2_X - 0.4,
            TURRET_Y + sy * 23.4,
            radius=4.9,
            height=84.0,
            z_bottom=z_pvc_stop - 2.0,
            segs=22,
        )
        s1.bool_op(pod, wd, 'DIFFERENCE')
    wd_rear = s1.make_stadium_lug(
        "J5WireBypassWest",
        ARM2_X - 23.2,
        TURRET_Y - 5.9,
        ARM2_X - 23.2,
        TURRET_Y + 5.9,
        radius=5.1,
        height=84.0,
        z_bottom=z_pvc_stop - 2.0,
        segs=22,
    )
    s1.bool_op(pod, wd_rear, 'DIFFERENCE')

    mcav = s1.make_box("J5_4234_CompactCavity", 35.5, 43.2, 43.2, center=(ARM2_X + 0.5, TURRET_Y, j5_motor_z))
    mpilot = make_cyl("J5_NemaPilot_20TPulleyPass", 11.4, 15.0, center=(ARM2_X + 20.0, TURRET_Y, j5_motor_z), axis='X', segs=36)
    s1.bool_op(pod, mcav, 'DIFFERENCE')
    s1.bool_op(pod, mpilot, 'DIFFERENCE')

    bc1 = make_cyl("J5BeltTop", 26.8, 12.5, center=(ARM2_X + 27.2, TURRET_Y, WRIST_Z), axis='X', segs=48)
    bc2 = make_cyl("J5BeltBot", 19.0, 12.5, center=(ARM2_X + 27.2, TURRET_Y, j5_motor_z), axis='X', segs=40)
    bcm = s1.make_box("J5BeltMid", 12.5, 38.0, j5_belt_c, center=(ARM2_X + 27.2, TURRET_Y, (WRIST_Z + j5_motor_z) * 0.5))
    for bc in (bc1, bc2, bcm):
        s1.bool_op(pod, bc, 'DIFFERENCE')

    for sy in (-1, 1):
        for sz in (-1, 1):
            mh = make_cyl("J5NemaM3", 1.72, 16.0, center=(ARM2_X + 19.5, TURRET_Y + sy * 15.5, j5_motor_z + sz * 15.5), axis='X', segs=20)
            s1.bool_op(pod, mh, 'DIFFERENCE')

    w_thru = make_cyl("J5AxleThru", 15.2, 82.0, center=(ARM2_X - 2.0, TURRET_Y, WRIST_Z), axis='X', segs=52)
    b_l = make_cyl("J5_Bearing_Left", 18.62, 9.5, center=(ARM2_X - 30.5, TURRET_Y, WRIST_Z), axis='X', segs=48)
    b_r = make_cyl("J5_Bearing_Right", 18.62, 8.5, center=(ARM2_X + 18.5, TURRET_Y, WRIST_Z), axis='X', segs=48)
    for b in (w_thru, b_l, b_r):
        s1.bool_op(pod, b, 'DIFFERENCE')

    # J5 WRIST PITCH TMC2209 SENSORLESS HOMING STOP DOG (R=21.2..24.8, completely outside R=18.62 bearing bore!)
    j5_stop_dog = make_arc_sector(
        "J5SensorlessStopDog",
        r_in=21.20,
        r_out=24.80,
        ang0_deg=172.0,
        ang1_deg=188.0,
        h_min=ARM2_X - 37.1,
        h_max=ARM2_X - 31.8,
        center_uv=(TURRET_Y, WRIST_Z),
        axis='X',
        segs=48,
    )
    s1.bool_op(pod, j5_stop_dog, 'UNION')

    j5_fore_wit = s1.make_box("J5ForeZeroWitness", 3.6, 1.5, 2.2, center=(ARM2_X - 31.9, TURRET_Y, WRIST_Z + FOREARM_R - 0.5))
    s1.bool_op(pod, j5_fore_wit, 'DIFFERENCE')

    return pod


# ---------------------------------------------------------------------------
# Part 17: Forearm J5 Wrist Belt Flush Cover Cap
# ---------------------------------------------------------------------------
def build_part17_wrist_belt_cap():
    cap_x = ARM2_X + 33.0
    j5_belt_c = 45.0
    j5_motor_z = WRIST_Z - j5_belt_c
    c1 = make_cyl("17_Forearm_J5_Wrist_Belt_Flush_Cap", FOREARM_R, 3.6, center=(cap_x + 1.8, TURRET_Y, WRIST_Z), axis='X', segs=56)
    c2 = make_cyl("J5CapPlugBot", 18.8, 3.6, center=(cap_x - 1.8, TURRET_Y, j5_motor_z), axis='X', segs=40)
    # Lower plug web stops 22.5 mm below WRIST_Z so the upper Ø40.5 mm dual-flanged J5 60T gear spins with generous clearance!
    web_h = max(12.0, j5_belt_c - 22.5)
    cm = s1.make_box("J5CapPlugWeb", 3.6, 37.6, web_h, center=(cap_x - 1.8, TURRET_Y, j5_motor_z + web_h * 0.5))
    c2_face = make_cyl("J5CapBotOuterFace", 21.0, 3.6, center=(cap_x + 1.8, TURRET_Y, j5_motor_z), axis='X', segs=44)
    cm_face = s1.make_box("J5CapOuterWeb", 3.6, 42.0, j5_belt_c, center=(cap_x + 1.8, TURRET_Y, (WRIST_Z + j5_motor_z) * 0.5))
    for sub in (c2, cm, c2_face, cm_face):
        s1.bool_op(c1, sub, 'UNION')
    for ang_deg in (40, 140, 270):
        rad = math.radians(ang_deg)
        cy = TURRET_Y + (FOREARM_R - 3.0) * math.cos(rad)
        cz = WRIST_Z + (FOREARM_R - 3.0) * math.sin(rad)
        ch = make_cyl("J5CapM3", 1.72, 12.0, center=(cap_x + 1.8, cy, cz), axis='X', segs=16)
        s1.bool_op(c1, ch, 'DIFFERENCE')
    return c1


# ---------------------------------------------------------------------------
# Part 18: Joint 5 Wrist Pitch 60-Tooth GT2 Driven Gear (3:1 w/ 42-34 Motor 20T)
# ---------------------------------------------------------------------------
def build_part18_wrist_60T_gear():
    """
    Part 18: Support-Free High-Capacity Hollow-Bore 60T Wrist Pitch Driven Gear (X = ARM2_X + 21.50 .. +32.55 mm):
      - Enlarged Ø 18.70 mm Hollow Bore (bore_r = 9.35 mm, +69% area!) so USB-A camera + servo + audio/LED harnesses pass cleanly!
      - Exports flat on Z=0 via print_rot = 'Y:90.0' (ZERO supports!).
    """
    bore_r = 9.35
    flange_r = 20.25
    hub_r = 15.20
    z_top = 11.05

    gear = s1.make_support_free_gt2_gear(
        "18_Joint5_Wrist_60T_Driven_Gear",
        lambda r_tooth: [
            (bore_r,   0.00),
            (flange_r, 0.00),
            (flange_r, 0.65),
            (r_tooth,  1.45),
            (r_tooth,  7.75),
            (flange_r, 10.05),
            (flange_r, 10.45),
            (hub_r,    10.45),
            (hub_r,    z_top),
            (bore_r,   z_top),
        ],
        center_xy=(0.0, 0.0),
        teeth=60,
    )

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        mh = make_cyl("J5GearM3", 1.72, 26.0, center=(11.60 * math.cos(rad), 11.60 * math.sin(rad), z_top * 0.5), segs=20)
        s1.bool_op(gear, mh, 'DIFFERENCE')

    rotate_translate_obj(gear, rot_axis='Y', rot_deg=-90.0, translate=(ARM2_X + 32.55, TURRET_Y, WRIST_Z))
    gear["print_rot"] = "Y:90.0"
    return gear


# ---------------------------------------------------------------------------
# Part 19: Compact 42-34 Cobot Head Pod (8mm Flange #2 + 8x8 LED + Audio/Camera/Servo Junction Bay!)
# ---------------------------------------------------------------------------
def build_part19_cobot_head_pod_4234():
    """Enlarged Ø18.8mm J5 Wire Tunnel + Ø37mm Multimedia Junction Bay + Under-Chin Camera/Servo/Light Umbilical Port + Mic/Speaker Grilles!"""
    head_x = ARM2_X - 66.5
    wrist_drum = make_cyl("19_Cobot_Head_Pod_4234_J6_LED", 32.0, 64.0, center=(head_x, TURRET_Y, WRIST_Z), axis='X', segs=64)
    neck = make_cyl("HeadNeck", 31.0, 64.0, center=(head_x, TURRET_Y, WRIST_Z + 32.0), segs=64)
    head_top = make_cyl("HeadJ6TopBarrel", 31.5, 76.0, center=(head_x, TURRET_Y - 6.0, HEAD_Z + 15.8), axis='Y', segs=64)
    head_bot = make_cyl("HeadJ6MotorBarrel4234", 28.1, 72.0, center=(head_x, TURRET_Y - 4.0, HEAD_Z - 15.5), axis='Y', segs=56)
    head_web = s1.make_box("HeadMidWeb", 56.0, 71.6, J6_BELT_C, center=(head_x, TURRET_Y - 5.0, HEAD_Z))

    led_pod = s1.make_rounded_rect_prism("LedBezelPod", 47.0, 47.0, 13.0, corner_r=10.0, z_bottom=-6.5, segs_corner=8)
    rotate_translate_obj(led_pod, rot_axis='X', rot_deg=-90.0, translate=(head_x, TURRET_Y + 30.0, HEAD_Z + 8.0))

    j5_step = make_cyl("J5LeftStep", 15.2, 2.0, center=(ARM2_X - 33.8, TURRET_Y, WRIST_Z), axis='X', segs=48)
    j5_spindle = make_cyl("J5Spindle25", 12.47, 56.5, center=(ARM2_X - 6.0, TURRET_Y, WRIST_Z), axis='X', segs=48)
    j5_right_collar = make_cyl("J5RightBoltCollar", 14.0, 2.2, center=(ARM2_X + 20.6, TURRET_Y, WRIST_Z), axis='X', segs=48)

    for sub in (neck, head_top, head_bot, head_web, led_pod, j5_step, j5_spindle, j5_right_collar):
        s1.bool_op(wrist_drum, sub, 'UNION')

    carve_8mm_flange_coupling_seat(wrist_drum, "J5Flange2", center=(head_x - 30.2, TURRET_Y, WRIST_Z), axis='X')

    led_pocket = s1.make_rounded_rect_prism("LedMatrixPocket", 35.0, 35.0, 8.0, corner_r=5.0, z_bottom=-4.0, segs_corner=6)
    rotate_translate_obj(led_pocket, rot_axis='X', rot_deg=-90.0, translate=(head_x, TURRET_Y + 35.5, HEAD_Z + 8.0))
    s1.bool_op(wrist_drum, led_pocket, 'DIFFERENCE')

    j6_mcav = s1.make_box("J6_4234_CompactCavity", 43.2, 36.0, 43.2, center=(head_x, TURRET_Y + 1.0, HEAD_Z - 16.0))
    j6_pul_pass = make_cyl("J6_20TPulleyPass", 11.4, 20.0, center=(head_x, TURRET_Y - 24.0, HEAD_Z - 16.0), axis='Y', segs=36)
    j6_belt_ch = s1.make_box("J6BeltChamber", 45.0, 15.5, 74.0, center=(head_x, TURRET_Y - 33.0, HEAD_Z + 2.0))
    j6_8mm_bore = make_cyl("J6_8mmSteelToolAxle", 4.25, 86.0, center=(head_x, TURRET_Y - 12.0, HEAD_Z + 15.8), axis='Y', segs=32)
    j6_608_front = make_cyl("J6_608ZZ_Front", 11.12, 7.5, center=(head_x, TURRET_Y - 42.0, HEAD_Z + 15.8), axis='Y', segs=40)
    j6_608_rear = make_cyl("J6_608ZZ_Rear", 11.12, 7.5, center=(head_x, TURRET_Y - 18.0, HEAD_Z + 15.8), axis='Y', segs=40)
    # Enlarged Ø 18.8 mm (+70% area!) J5 Wrist-to-Head Wire Tunnel + Ø 37.0 mm Neck Multimedia Junction Chamber!
    j6_wire = make_cyl("HeadInternalWireTunnel188", 9.4, 114.0, center=(ARM2_X - 23.0, TURRET_Y, WRIST_Z), axis='X', segs=44)
    j6_neck_bore = make_cyl("HeadNeckMultimediaBay", 18.5, 68.0, center=(head_x, TURRET_Y, WRIST_Z + 30.0), segs=44)
    led_wire_pass = make_cyl("HeadLedMatrixWirePort", 7.5, 36.0, center=(head_x, TURRET_Y + 20.0, HEAD_Z + 8.0), axis='Y', segs=28)
    # Dedicated Front Under-Chin Umbilical Exit Port (18 x 11 mm) for AI USB Camera, Servo Claw & Work/Ring Light leads!
    umbilical_port = s1.make_rounded_box_x("HeadCameraServoLightPort", len_x=18.0, size_y=36.0, size_z=11.0, corner_r=4.5, center=(head_x, TURRET_Y - 26.0, WRIST_Z + 44.0))

    for cut in (j6_mcav, j6_pul_pass, j6_belt_ch, j6_8mm_bore, j6_608_front, j6_608_rear, j6_wire, j6_neck_bore, led_wire_pass, umbilical_port):
        s1.bool_op(wrist_drum, cut, 'DIFFERENCE')

    # Twin Side Acoustic Louver Grilles on Head Neck Cheeks for internal Microphone & Mini Speaker (cleanly below J6 motor barrel crease)!
    for iz in (-1, 0):
        ac_slot = s1.make_box(f"HeadSpeakerMicGrille_{iz}", 66.0, 11.0, 2.4, center=(head_x, TURRET_Y + 4.0, WRIST_Z + 29.0 + iz * 4.5))
        s1.bool_op(wrist_drum, ac_slot, 'DIFFERENCE')

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        mh = make_cyl("J5SpindleGearTapM3", 1.48, 16.0, center=(ARM2_X + 16.5, TURRET_Y + 11.60 * math.cos(rad), WRIST_Z + 11.60 * math.sin(rad)), axis='X', segs=18)
        s1.bool_op(wrist_drum, mh, 'DIFFERENCE')

    for sx in (-1, 1):
        for sz in (-1, 1):
            mh = make_cyl("J6NemaM3", 1.72, 16.0, center=(head_x + sx * 15.5, TURRET_Y - 22.0, HEAD_Z - 16.0 + sz * 15.5), axis='Y', segs=16)
            s1.bool_op(wrist_drum, mh, 'DIFFERENCE')

    # --- 1) J5 WRIST PITCH TMC2209 SENSORLESS HOMING ARC STOP GROOVE (On right cheek X=-37.0 -> 330° arc = +/-157.0° hard-stop!) ---
    j5_stop_groove = make_arc_sector(
        "J5SensorlessStopArcGroove",
        r_in=20.80,
        r_out=25.20,
        ang0_deg=15.0,
        ang1_deg=345.0,
        h_min=head_x + 28.7,
        h_max=head_x + 32.8,
        center_uv=(TURRET_Y, WRIST_Z),
        axis='X',
        segs=84,
    )
    s1.bool_op(wrist_drum, j5_stop_groove, 'DIFFERENCE')

    # --- 2) J6 TOOL FLANGE TMC2209 SENSORLESS HOMING & CAMERA-WIRE ANTI-WRAP STOP DOG (Front J6 rim +Z top -> +/-166.0° stop!) ---
    j6_z = HEAD_Z + 15.8
    j6_stop_dog = make_arc_sector(
        "J6SensorlessStopDog",
        r_in=24.20,
        r_out=27.60,
        ang0_deg=-8.0,
        ang1_deg=8.0,
        h_min=TURRET_Y - 47.6,
        h_max=TURRET_Y - 42.5,
        center_uv=(head_x, j6_z),
        axis='Y',
        segs=48,
    )
    s1.bool_op(wrist_drum, j6_stop_dog, 'UNION')

    # 0° Witness Marks for J5 (+Z top right cheek) & J6 (+Z top front barrel rim)
    j5_head_wit = s1.make_box("J5HeadZeroWitness", 3.6, 1.5, 2.2, center=(head_x + 30.8, TURRET_Y, WRIST_Z + 32.0 - 0.5))
    j6_head_wit = s1.make_box("J6HeadZeroWitness", 1.5, 3.6, 2.2, center=(head_x, TURRET_Y - 42.8, j6_z + 31.5 - 0.5))
    s1.bool_op(wrist_drum, j5_head_wit, 'DIFFERENCE')
    s1.bool_op(wrist_drum, j6_head_wit, 'DIFFERENCE')

    return wrist_drum


# ---------------------------------------------------------------------------
# Part 20: Joint 6 Internal 60-Tooth GT2 Gear (Bolts to 8mm Steel Flange Coupling #3)
# ---------------------------------------------------------------------------
def build_part20_j6_60T_flange8_gear():
    """
    Part 20: Support-Free Dual-Flanged 60T Internal J6 Gear (Bolts to 8mm Steel Flange Coupling #3, 10.85 mm width):
      - Captive Ø 40.50 mm (R = 20.25 mm) dual belt guides with 42.5° support-free upper print ramp + 6.40 mm flat 60T track.
      - Exports flat on Z=0 via print_rot = ('X', -90.0) (ZERO supports!).
    """
    head_x = ARM2_X - 66.5
    j6_z = HEAD_Z + 15.8
    bore_r = 4.20
    flange_r = 20.25
    z_top = 10.85

    gear = s1.make_support_free_gt2_gear(
        "20_Joint6_Internal_60T_Flange8_Gear",
        lambda r_tooth: [
            (bore_r,   0.00),
            (flange_r, 0.00),
            (flange_r, 0.70),
            (r_tooth,  1.50),
            (r_tooth,  7.90),
            (flange_r, 10.25),
            (flange_r, z_top),
            (bore_r,   z_top),
        ],
        center_xy=(0.0, 0.0),
        teeth=60,
    )

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        mh = make_cyl("J6Flange3M35", 1.78, 24.0, center=(FLANGE8_BCD_R * math.cos(rad), FLANGE8_BCD_R * math.sin(rad), z_top * 0.5), segs=20)
        s1.bool_op(gear, mh, 'DIFFERENCE')

    rotate_translate_obj(gear, rot_axis='X', rot_deg=90.0, translate=(head_x, TURRET_Y - 33.0 + z_top * 0.5, j6_z))
    gear["print_rot"] = "X:-90.0"
    return gear


# ---------------------------------------------------------------------------
# Part 21: Charcoal Joint 6 Tool Flange (8mm Steel Flange Coupling #4 + AI Camera Mount)
# ---------------------------------------------------------------------------
def build_part21_j6_tool_camera_flange():
    head_x = ARM2_X - 66.5
    cap_y = TURRET_Y - 53.0
    j6_z = HEAD_Z + 15.8
    flange = make_cyl("21_Joint6_Charcoal_Tool_Flange8_Camera", 31.5, 16.5, center=(head_x, cap_y, j6_z), axis='Y', segs=64)
    cam_ear = s1.make_box("AiCameraBracketTab", 36.0, 21.0, 10.0, center=(head_x, cap_y + 2.0, j6_z - 32.5))
    s1.bool_op(flange, cam_ear, 'UNION')

    carve_8mm_flange_coupling_seat(flange, "J6Flange4", center=(head_x, cap_y + 6.9, j6_z), axis='Y', m3_thru_len=22.0)

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        tx = head_x + 20.0 * math.cos(rad)
        tz = j6_z + 20.0 * math.sin(rad)
        th = make_cyl("IsoToolM4Tap", 1.70, 14.0, center=(tx, cap_y - 3.0, tz), axis='Y', segs=18)
        s1.bool_op(flange, th, 'DIFFERENCE')

    tripod_h = make_cyl("AiCamQuarter20Hole", 3.25, 16.0, center=(head_x, cap_y + 2.0, j6_z - 32.5), segs=24)
    s1.bool_op(flange, tripod_h, 'DIFFERENCE')
    for sx in (-1, 1):
        cm3 = make_cyl("AiCamM3Hole", 1.65, 16.0, center=(head_x + sx * 12.0, cap_y + 2.0, j6_z - 32.5), segs=16)
        s1.bool_op(flange, cm3, 'DIFFERENCE')
        # Twin side cable strain-relief zip-tie eyelets for AI USB Camera, Servo Claw & Ring/Work Light cables!
        zt_eye = make_cyl("ToolCableReliefEye", 2.2, 16.0, center=(head_x + sx * 15.0, cap_y + 8.5, j6_z - 32.5), segs=18)
        s1.bool_op(flange, zt_eye, 'DIFFERENCE')

    # --- J6 TOOL FLANGE TMC2209 SENSORLESS HOMING & ANTI-WRAP ARC GROOVE (Rear face R=23.8..28.0, 348° arc -> +/-166.0° hard-stop!) ---
    # Completely outside 8mm Flange Coupling #4 (R=16.25) and 4x ISO M4 holes (R=21.70); leaves solid 12° stop bridge at 180° (-Z)!
    j6_stop_groove = make_arc_sector(
        "J6SensorlessStopArcGroove",
        r_in=23.80,
        r_out=28.00,
        ang0_deg=-174.0,
        ang1_deg=174.0,
        h_min=cap_y + 4.85,
        h_max=cap_y + 9.0,
        center_uv=(head_x, j6_z),
        axis='Y',
        segs=96,
    )
    s1.bool_op(flange, j6_stop_groove, 'DIFFERENCE')

    # 0° Witness Mark on Part 21 Top Outer Rim (+Z top dead center)
    j6_flange_wit = s1.make_box("J6FlangeZeroWitness", 1.5, 4.0, 2.2, center=(head_x, cap_y + 6.0, j6_z + 31.5 - 0.5))
    s1.bool_op(flange, j6_flange_wit, 'DIFFERENCE')

    return flange


# ---------------------------------------------------------------------------
# Part 22: 100% Zero-Support Universal Ender-3 J7 Linear Rail -> Part 01 Base Adapter Plate
# ---------------------------------------------------------------------------
def build_part22_ender3_j7_rail_adapter():
    """
    Part 22: Universal 0°/90° Rotatable Ender-3 V-Slot Linear Rail Carriage Adapter Plate (210.4 x 210.4 x 8.0 mm):
      - Fits standard 220 x 220 mm print beds (prints flat on Z=0 with 0 supports and 0 overhangs > 45 deg!).
      - Outer 4x M5 Corner Lugs (+/-92.86..94.86 mm diagonal slots w/ 45° conical bottom M5 nut pockets) match Part 01's
        4x M5 mounting pads in BOTH 0° (Left/Right X-Rail) AND 90° (Front/Back Y-Rail) orientations!
      - 3-in-1 Flush-Counterbored Center Carriage Patterns (all heads recessed below Z=0 top face so Part 01 sits dead-flat):
          1) Stock Ender-3 Y-Bed 4-Wheel Steel Carriage Plate: 170.0 x 170.0 mm (+/-85.0, +/-85.0 mm) M4 bolts.
          2) Direct 4040 V-Slot 4-Wheel M5 Pattern: (+/-29.8, +/-30.0 mm) flush M5 holes.
          3) Stock Ender-3 X-Gantry Hotend Plate (14mm M3 standoffs @ +/-7.0 mm) + MGN12H (20x20mm M3) + 40x40mm V-Slot Gantry Grid!
      - 4x Truss Lightening Windows + Rear/Side Umbilical Drag-Chain Zip-Tie Anchor Slots!
    """
    thk = 8.0
    z_bot = -thk
    plate = s1.make_rounded_rect_prism("22_Ender3_J7_Rail_Base_Adapter", 192.0, 192.0, thk, corner_r=16.0, z_bottom=z_bot)

    # 4x Diagonal Corner Ears reaching Part 01's M5 pads at (+/-92.86, +/-94.86) AND 90-deg rotated (+/-94.86, +/-92.86)
    for sx in (-1, 1):
        for sy in (-1, 1):
            ear = s1.make_stadium_lug(
                f"AdapterCornerEar_{sx}_{sy}",
                sx * 72.0,
                sy * 72.0,
                sx * 93.86,
                sy * 93.86,
                radius=11.2,
                height=thk + 2.0,
                z_bottom=z_bot - 1.0,
                segs=24,
            )
            s1.bool_op(plate, ear, 'UNION')

    # Fly-cut top (Z=0.0) and bottom (Z=-thk) dead-flat so zero coplanar boolean seams exist!
    top_trim = s1.make_box("AdapterTopTrim", 260.0, 260.0, 4.0, center=(0.0, 0.0, 2.0))
    bot_trim = s1.make_box("AdapterBotTrim", 260.0, 260.0, 4.0, center=(0.0, 0.0, z_bot - 2.0))
    s1.bool_op(plate, top_trim, 'DIFFERENCE')
    s1.bool_op(plate, bot_trim, 'DIFFERENCE')

    # 4x Quadrant Truss Windows (preserves heavy central cross + diagonal corner beams + outer perimeter frame!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            win = s1.make_rounded_rect_prism(
                f"AdapterTrussWin_{sx}_{sy}",
                36.0,
                36.0,
                thk + 4.0,
                corner_r=7.0,
                z_bottom=z_bot - 2.0,
                center_xy=(sx * 51.0, sy * 51.0),
            )
            s1.bool_op(plate, win, 'DIFFERENCE')

    # 1. Outer 4x Part-01 Base M5 Holes w/ 45° Support-Free Conical Bottom Nut/Washer Recesses (fits 0° & 90° base rotation!)
    corner_centers = [(sx * 93.86, sy * 93.86) for sx in (-1, 1) for sy in (-1, 1)]
    s1.carve_support_free_counterbores(
        plate,
        "Part01CornerM5Mount",
        corner_centers,
        z_bot=z_bot,
        z_top=0.0,
        shank_r=3.15,     # Ø 6.30 mm covers both (92.86, 94.86) and (94.86, 92.86) cleanly with M5 bolt + washer!
        head_r=5.45,
        head_depth=3.20,
        segs=28,
    )

    def drill_top_flush_cbore(prefix, pts, shank_r, cb_r, cb_depth=3.6):
        for idx, (px, py) in enumerate(pts):
            sh = make_cyl(f"{prefix}_Thru_{idx}", shank_r, thk + 4.0, center=(px, py, z_bot + thk * 0.5), segs=22)
            cb = make_cyl(f"{prefix}_Cb_{idx}", cb_r, cb_depth + 1.0, center=(px, py, -cb_depth * 0.5 + 0.5), segs=24)
            s1.bool_op(plate, sh, 'DIFFERENCE')
            s1.bool_op(plate, cb, 'DIFFERENCE')

    # 2. Pattern A: Stock Ender-3 Y-Bed 4-Wheel Carriage 170 x 170 mm M4 Bed-Leveling Holes
    y_bed_pts = [(sx * 85.0, sy * 85.0) for sx in (-1, 1) for sy in (-1, 1)]
    drill_top_flush_cbore("Ender3YBed170M4", y_bed_pts, shank_r=2.25, cb_r=4.20, cb_depth=3.8)

    # 3. Pattern B: Direct 4040 V-Slot 4-Wheel Carriage M5 Pattern (+/-29.8, +/-30.0) + Universal 40x40mm V-Slot Gantry (+/-20, +/-20)
    vslot_4040_pts = [(sx * 29.8, sy * 30.0) for sx in (-1, 1) for sy in (-1, 1)]
    gantry_40_pts = [(sx * 20.0, sy * 20.0) for sx in (-1, 1) for sy in (-1, 1)]
    drill_top_flush_cbore("Ender3_4040WheelM5", vslot_4040_pts, shank_r=2.65, cb_r=4.90, cb_depth=3.8)
    drill_top_flush_cbore("UniversalGantry40M5", gantry_40_pts, shank_r=2.65, cb_r=4.90, cb_depth=3.8)

    # 4. Pattern C: Stock Ender-3 X-Gantry Hotend Plate (+/-7.0mm M3 in both X and Y!) + MGN12H 20x20mm M3 Block
    x_carriage_pts = [(-7.0, 0.0), (7.0, 0.0), (0.0, -7.0), (0.0, 7.0)]
    mgn12h_pts = [(sx * 10.0, sy * 10.0) for sx in (-1, 1) for sy in (-1, 1)]
    drill_top_flush_cbore("Ender3XHotendM3", x_carriage_pts, shank_r=1.72, cb_r=3.20, cb_depth=3.2)
    drill_top_flush_cbore("MGN12HBlockM3", mgn12h_pts, shank_r=1.72, cb_r=3.20, cb_depth=3.2)

    # 5. Umbilical Drag-Chain & Cable Strain-Relief Zip-Tie Tunnels on all 4 Edges (works in 0° or 90° rotation!)
    for sx in (-1, 1):
        zt_y = s1.make_box(f"DragChainZipSlotY_{sx}", 12.0, 4.2, thk + 4.0, center=(sx * 26.0, 88.5, z_bot + thk * 0.5))
        zt_x = s1.make_box(f"DragChainZipSlotX_{sx}", 4.2, 12.0, thk + 4.0, center=(-88.5, sx * 26.0, z_bot + thk * 0.5))
        s1.bool_op(plate, zt_y, 'DIFFERENCE')
        s1.bool_op(plate, zt_x, 'DIFFERENCE')

    return plate


def build_stage2_reference_details(mat_led_bg, mat_led_dot, mat_cam, mat_steel, mat_brass):
    head_x = ARM2_X - 66.5
    j6_z = HEAD_Z + 15.8
    extras = []

    # Standard US 2" Schedule 40 PVC Pipe Links (OD = 60.325 mm, ID = 52.50 mm, Satin Schedule-40 PVC finish + blue ASTM print stripe!)
    mat_pvc = s1.make_material("MatPvcPipe2In", (0.76, 0.83, 0.90, 1.0), metallic=0.03, roughness=0.22)
    mat_pvc_stripe = s1.make_material("MatPvcBlueStripe", (0.12, 0.44, 0.86, 1.0), metallic=0.05, roughness=0.25)

    bicep_z0 = SH_Z + 32.0
    bicep_z1 = ELBOW_Z - 90.0
    bicep_len = bicep_z1 - bicep_z0                 # 78.0 mm (3.07") cut 2" Schedule 40 PVC Pipe!
    pvc_bicep = make_cyl("REF_2in_PVC_Bicep_Pipe", PVC2IN_OD_R, bicep_len, center=(ARM1_X, TURRET_Y, (bicep_z0 + bicep_z1) * 0.5), segs=72)
    pvc_bicep_id = make_cyl("REF_2in_PVC_Bicep_ID", PVC2IN_ID_R, bicep_len + 4.0, center=(ARM1_X, TURRET_Y, (bicep_z0 + bicep_z1) * 0.5), segs=64)
    s1.bool_op(pvc_bicep, pvc_bicep_id, 'DIFFERENCE')
    s1.assign_clean_material(pvc_bicep, mat_pvc)
    bicep_stripe = s1.make_box("REF_2in_PVC_Bicep_Stripe", 2.2, 1.2, bicep_len - 42.0, center=(ARM1_X, TURRET_Y - PVC2IN_OD_R, (bicep_z0 + bicep_z1) * 0.5))
    s1.assign_clean_material(bicep_stripe, mat_pvc_stripe)
    extras.extend([pvc_bicep, bicep_stripe])

    fore_z0 = J4_SPLIT_Z + 16.0
    fore_z1 = WRIST_Z - 78.0
    fore_len = fore_z1 - fore_z0                    # 60.0 mm (2.36") cut 2" Schedule 40 PVC Pipe!
    pvc_fore = make_cyl("REF_2in_PVC_Forearm_Pipe", PVC2IN_OD_R, fore_len, center=(ARM2_X, TURRET_Y, (fore_z0 + fore_z1) * 0.5), segs=72)
    pvc_fore_id = make_cyl("REF_2in_PVC_Forearm_ID", PVC2IN_ID_R, fore_len + 4.0, center=(ARM2_X, TURRET_Y, (fore_z0 + fore_z1) * 0.5), segs=64)
    s1.bool_op(pvc_fore, pvc_fore_id, 'DIFFERENCE')
    s1.assign_clean_material(pvc_fore, mat_pvc)
    fore_stripe = s1.make_box("REF_2in_PVC_Forearm_Stripe", 2.2, 1.2, max(12.0, fore_len - 42.0), center=(ARM2_X, TURRET_Y - PVC2IN_OD_R, (fore_z0 + fore_z1) * 0.5))
    s1.assign_clean_material(fore_stripe, mat_pvc_stripe)
    extras.extend([pvc_fore, fore_stripe])

    extras.extend(s1.make_tapered_bearing_ref("REF_J3_32907_Right_B5", 17.5, 27.5, 14.0, (-44.5, TURRET_Y, ELBOW_Z), axis='X', flip=False, mat_steel=mat_steel, mat_cage=mat_brass))
    extras.extend(s1.make_tapered_bearing_ref("REF_J3_32907_Left_B6", 17.5, 27.5, 14.0, (-84.5, TURRET_Y, ELBOW_Z), axis='X', flip=True, mat_steel=mat_steel, mat_cage=mat_brass))

    fc4 = make_cyl("REF_8mm_Flange_Coupling_4", 16.0, 3.0, center=(head_x, TURRET_Y - 45.8, j6_z), axis='Y', segs=36)
    s1.assign_clean_material(fc4, mat_steel)
    extras.append(fc4)

    panel = s1.make_box("REF_8x8_LED_PCB", 33.0, 2.0, 33.0, center=(head_x, TURRET_Y + 33.5, HEAD_Z + 8.0))
    s1.assign_clean_material(panel, mat_led_bg)
    extras.append(panel)

    for ix in range(6):
        for iz in range(6):
            dx = head_x - 11.0 + ix * 4.4
            dz = (HEAD_Z + 8.0) - 11.0 + iz * 4.4
            dot = make_cyl(f"REF_LED_{ix}_{iz}", 1.25, 1.4, center=(dx, TURRET_Y + 34.8, dz), axis='Y', segs=12)
            s1.assign_clean_material(dot, mat_led_dot)
            extras.append(dot)

    cam_y = TURRET_Y - 51.5
    cam_box = s1.make_rounded_rect_prism("REF_AI_USB_Camera", 32.0, 21.0, 18.0, corner_r=4.0, z_bottom=-9.0, segs_corner=6)
    rotate_translate_obj(cam_box, translate=(head_x, cam_y + 2.0, j6_z - 46.5))
    cam_lens = make_cyl("REF_AI_Camera_Lens", 7.5, 8.0, center=(head_x, cam_y - 11.0, j6_z - 46.5), axis='Y', segs=32)
    s1.assign_clean_material(cam_box, mat_led_bg)
    s1.assign_clean_material(cam_lens, mat_cam)
    extras.extend([cam_box, cam_lens])
    return extras


def render_6axis_studio(filepath, cam_loc, cam_target):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1150
    scene.render.resolution_y = 920
    scene.render.filepath = filepath

    world = bpy.data.worlds.new("StudioWorld6Axis")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.93, 0.95, 0.97, 1.0)
    bg.inputs[1].default_value = 0.85

    for o in list(bpy.data.objects):
        if o.type in {'CAMERA', 'LIGHT'}:
            bpy.data.objects.remove(o, do_unlink=True)

    cam_data = bpy.data.cameras.new("StudioCam6Axis")
    cam_data.lens = 42.0
    cam_data.clip_start = 1.0
    cam_data.clip_end = 8000.0
    cam_obj = bpy.data.objects.new("StudioCam6Axis", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_loc)
    direction = Vector(cam_target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    sun_specs = [
        ("KeyLight", (-320, -380, 520), 3.0),
        ("FillLight", (360, -240, 320), 1.4),
        ("RimLight", (80, 360, 480), 1.6),
    ]
    for lname, loc, energy in sun_specs:
        ldata = bpy.data.lights.new(name=lname, type='SUN')
        ldata.energy = energy
        ldata.angle = math.radians(14.0)
        lobj = bpy.data.objects.new(name=lname, object_data=ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = Vector(loc)
        ldir = Vector(cam_target) - Vector(loc)
        lobj.rotation_euler = ldir.to_track_quat('-Z', 'Y').to_euler()

    bpy.ops.render.render(write_still=True)


def main():
    s1.clear_scene()

    mat_charcoal = s1.make_material("BaseCharcoal", (0.13, 0.15, 0.18, 1.0), metallic=0.10, roughness=0.38)
    mat_white = s1.make_material("CobotShellWhite", (0.91, 0.93, 0.96, 1.0), metallic=0.04, roughness=0.26)
    mat_orange = s1.make_material("AccentGearOrange", (0.94, 0.42, 0.10, 1.0), metallic=0.08, roughness=0.32)
    mat_led_bg = s1.make_material("LedMatrixBlack", (0.04, 0.06, 0.05, 1.0), metallic=0.15, roughness=0.35)
    mat_led_dot = s1.make_material("LedMatrixGreen", (0.12, 0.95, 0.35, 1.0), metallic=0.0, roughness=0.15)
    mat_cam = s1.make_material("AiCameraGlass", (0.08, 0.22, 0.38, 1.0), metallic=0.75, roughness=0.12)
    mat_steel = s1.make_material("ChromeSteel32907", (0.80, 0.84, 0.90, 1.0), metallic=0.94, roughness=0.14)
    mat_brass = s1.make_material("RollerCageBrass", (0.82, 0.62, 0.22, 1.0), metallic=0.86, roughness=0.22)

    # 1. Stage 1 Base, Joint 1 Waist (Under-Cover Mounted Motor!) & Joint 2 Shoulder (Parts 01..11 — clean 21-part roster!)
    p01 = s1.build_part1_base_enclosure()
    p02 = s1.build_part2_top_deck_32907()
    p03 = s1.build_part3_fan_4010_grille()
    p04 = s1.build_part4_joint1_32907_spindle()
    p05 = s1.build_part10_joint1_60T_preload_gear()
    p06 = s1.build_part11_x_mgl10_mount()
    p07 = s1.build_part9_tier2_mezzanine_tray()
    p08, y_motor_z, sh_axle_z = s1.build_part5_shoulder_pod_32906()
    p09 = s1.build_part6_shoulder_cap(y_motor_z, sh_axle_z)
    p09b = s1.build_part6b_shoulder_belt_tensioner_shoe(y_motor_z)
    p10 = s1.build_part7_shoulder_48T_preload_gear(sh_axle_z)
    p11 = s1.build_part8_upper_arm_32906_spindle(sh_axle_z)

    # 2. Stage 2 Modular 2" Schedule 40 PVC Upper Arm & Forearm + Compact 42-34 Wrist/Head (Parts 12..22)
    p12 = build_part12_upper_arm_link()
    p13 = build_part13_upper_arm_cap()
    p14 = build_part14_elbow_60T_32907_gear()
    p15 = build_part15_forearm_elbow_hub_4234()
    p16a = build_part16a_forearm_j4_pvc2in_coupler()
    p16b = build_part16b_forearm_j5_pvc2in_wrist_pod()
    p17 = build_part17_wrist_belt_cap()
    p18 = build_part18_wrist_60T_gear()
    p19 = build_part19_cobot_head_pod_4234()
    p20 = build_part20_j6_60T_flange8_gear()
    p21 = build_part21_j6_tool_camera_flange()
    p22 = build_part22_ender3_j7_rail_adapter()

    for o in (p01, p02, p03, p21, p22):
        s1.assign_clean_material(o, mat_charcoal)
    for o in (p08, p09, p11, p12, p13, p15, p16a, p16b, p17, p19):
        s1.assign_clean_material(o, mat_white)
    for o in (p04, p05, p06, p07, p09b, p10, p14, p18, p20):
        s1.assign_clean_material(o, mat_orange)

    clean_23_parts = [
        (p01, "01_base_enclosure_dual_creality427.stl"),
        (p02, "02_base_top_cover_dual_32907.stl"),
        (p03, "03_fan_4010_finger_grille.stl"),
        (p04, "04_joint1_waist_32907_hollow_spindle.stl"),
        (p05, "05_joint1_waist_60T_32907_preload_gear.stl"),
        (p06, "06_joint1_mgl17_g10_top_bracket.stl"),
        (p07, "07_tier2_creality427_mezzanine_tray.stl"),
        (p08, "08_joint2_shoulder_pod_32906X_mgl20.stl"),
        (p09, "09_joint2_shoulder_belt_cover_cap.stl"),
        (p09b, "09b_joint2_shoulder_belt_tensioner_shoe.stl"),
        (p10, "10_joint2_shoulder_60T_32906X_preload_gear.stl"),
        (p11, "11_joint2_upper_arm_32906X_hollow_hub.stl"),
        (p12, "12_upper_arm_link_j3_32907_housing.stl"),
        (p13, "13_upper_arm_j3_belt_flush_cap.stl"),
        (p14, "14_joint3_elbow_60T_32907_preload_gear.stl"),
        (p15, "15_forearm_elbow_32907_hub_j4_4234.stl"),
        (p16a, "16a_forearm_j4_pvc2in_base_coupler.stl"),
        (p16b, "16b_forearm_j5_pvc2in_wrist_pod.stl"),
        (p17, "17_forearm_j5_wrist_belt_flush_cap.stl"),
        (p18, "18_joint5_wrist_60T_driven_gear.stl"),
        (p19, "19_cobot_head_pod_4234_j6_8x8_led.stl"),
        (p20, "20_joint6_internal_60T_flange8_gear.stl"),
        (p21, "21_joint6_charcoal_tool_flange8_camera.stl"),
        (p22, "22_ender3_j7_rail_base_adapter.stl"),
    ]

    # Hide optional Part 22 rail adapter during standard Z=0 desk renders so standard base views sit flush on Z=0
    p22.hide_render = True

    print("=== EXPORTING CLEAN 23-PART MODULAR 2-INCH PVC 7-AXIS BINARY STL SUITE ===")
    for obj, fname in clean_23_parts:
        out_path = os.path.join(OUT_STL_DIR, fname)
        tris = s1.export_binary_stl(obj, out_path, reset_origin_for_print=True)
        d = obj.dimensions
        print(f"  [OK] {fname}: {tris} tris | bbox {d.x:.1f} x {d.y:.1f} x {d.z:.1f} mm")

    refs = s1.build_reference_hardware(y_motor_z, sh_axle_z)
    s2_refs = build_stage2_reference_details(mat_led_bg, mat_led_dot, mat_cam, mat_steel, mat_brass)

    full_blend = os.path.join(OUT_STL_DIR, "cobot_6axis_complete_master.blend")
    bpy.ops.wm.save_as_mainfile(filepath=full_blend)
    print(f"  [OK] Saved Clean 23-Part Modular 2-Inch PVC 7-Axis Blender Master File: {full_blend}")

    stage2_hide = [p12, p13, p14, p15, p16a, p16b, p17, p18, p19, p20, p21] + s2_refs
    for o in stage2_hide:
        o.hide_render = True
    # Render 00 (UNDER-COVER JOINT 1 STEPPER + MGL17-G10 + WINSINN 20T + 60T BELT SUB-ASSEMBLY CLOSE-UP!):
    # Lift the entire Self-Contained Top Cover Sub-Assembly (Part 02 + Part 04 + Part 05 + Part 06 + J1 42-40/MGL17-G10/WINSINN 20T)
    # +92mm straight above Part 01 Case so the user can see how the J1 motor, WINSINN 20T pulley, and 60T gear all mount
    # together right under the Top Cover before dropping cleanly into the open Base Case!
    for o in stage2_hide:
        o.hide_render = True
    sh_hide_temp = [p08, p09, p09b, p10, p11] + [r for r in refs if "REF_Y_" in r.name or "32906X" in r.name]
    for o in sh_hide_temp:
        o.hide_render = True
    cover_j1_subassy = [p02, p04, p05, p06] + [r for r in refs if "REF_X_" in r.name or "32907" in r.name]
    for o in cover_j1_subassy:
        o.location.z += 96.0
    img_belt_hatch = os.path.join(OUT_RENDER_DIR, "cad_cover_mounted_j1_motor_subassembly.png")
    render_6axis_studio(img_belt_hatch, cam_loc=(-255.0, -245.0, 178.0), cam_target=(-26.0, TURRET_Y - 4.0, 172.0))
    print(f"  [OK] Rendered Under-Cover J1 Motor + WINSINN 20T + 60T Sub-Assembly Close-Up: {img_belt_hatch}")
    for o in cover_j1_subassy:
        o.location.z -= 96.0
    for o in sh_hide_temp:
        o.hide_render = False

    # Render 0A (WAIST-TO-SHOULDER CONNECTION VERIFICATION — EXACT FRONT-LEFT VIEW OF USER SCREENSHOT!):
    img_waist_sh = os.path.join(OUT_RENDER_DIR, "cad_waist_shoulder_connection_fixed.png")
    render_6axis_studio(img_waist_sh, cam_loc=(-215.0, -245.0, 228.0), cam_target=(8.0, TURRET_Y, 196.0))
    print(f"  [OK] Rendered Waist-to-Shoulder Connection Verification Close-Up: {img_waist_sh}")

    # Render 0B (EXPLODED WAIST-TO-SHOULDER JOINT MATING VIEW: Part 02 -> Part 04 -> Part 08!):
    sh_group = [p08, p09, p09b, p10, p11] + [r for r in refs if "Y_" in r.name or "32906X" in r.name]
    p04.location.z += 18.0
    for o in sh_group:
        o.location.z += 48.0
    img_waist_exp = os.path.join(OUT_RENDER_DIR, "cad_waist_shoulder_exploded_joint.png")
    render_6axis_studio(img_waist_exp, cam_loc=(-235.0, -265.0, 265.0), cam_target=(8.0, TURRET_Y, 215.0))
    print(f"  [OK] Rendered Exploded Waist-to-Shoulder Centering Pilot & Alcove View: {img_waist_exp}")
    p04.location.z -= 18.0
    for o in sh_group:
        o.location.z -= 48.0

    # Render 0C (DEDICATED SHOULDER RIGHT-SIDE BELT, DEEP-LOCK 60T & EXTERNAL M3 BELT TENSIONER CLOSE-UP!):
    p09.location.x += 58.0
    p09b.location.x += 30.0
    img_sh_close = os.path.join(OUT_RENDER_DIR, "cad_shoulder_winsinn20T_32906X_closeup.png")
    render_6axis_studio(img_sh_close, cam_loc=(325.0, -345.0, 335.0), cam_target=(35.0, TURRET_Y, 240.0))
    print(f"  [OK] Rendered Dedicated Shoulder WINSINN 20T + Deep-Lock 60T + Belt Tensioner Close-Up: {img_sh_close}")
    p09.location.x -= 58.0
    p09b.location.x -= 30.0
    for o in stage2_hide:
        o.hide_render = False

    # Render A: Full Upright 6-Axis Cobot Assembly (with 2" Schedule 40 PVC Bicep & Forearm!)
    j4_roll_chain = [p16a, p16b, p17, p18, p19, p20, p21] + [r for r in s2_refs if "J3_32907" not in r.name and "PVC_Bicep" not in r.name]
    saved_upright = {o: o.matrix_world.copy() for o in j4_roll_chain}
    m_j4_hero = Matrix.Translation((ARM2_X, TURRET_Y, J4_SPLIT_Z)) @ Matrix.Rotation(math.radians(110.0), 4, 'Z') @ Matrix.Translation((-ARM2_X, -TURRET_Y, -J4_SPLIT_Z))
    for o in j4_roll_chain:
        o.matrix_world = m_j4_hero @ o.matrix_world

    img_upright = os.path.join(OUT_RENDER_DIR, "cad_6axis_full_cobot_assembled.png")
    render_6axis_studio(img_upright, cam_loc=(-915.0, -1245.0, 625.0), cam_target=(-25.0, 12.0, 385.0))
    print(f"  [OK] Rendered Full 6-Axis Upright Modular 2-Inch PVC Cobot Assembly: {img_upright}")

    for o, m in saved_upright.items():
        o.matrix_world = m

    # Render B: Dynamic Articulated 6-Axis Working Pose
    upper_chain = [p11, p12, p13] + [r for r in s2_refs if "J3_32907" in r.name or "PVC_Bicep" in r.name]
    fore_base_chain = [p14, p15]
    fore_roll_chain = [p16a, p16b, p17] + [r for r in s2_refs if "PVC_Forearm" in r.name]
    head_chain = [p18, p19, p20, p21] + [r for r in s2_refs if not any(k in r.name for k in ("J3_32907", "PVC_Bicep", "PVC_Forearm"))]
    saved_mats = {o: o.matrix_world.copy() for o in upper_chain + fore_base_chain + fore_roll_chain + head_chain}

    m_j2 = Matrix.Translation((0.0, TURRET_Y, sh_axle_z)) @ Matrix.Rotation(math.radians(-26.0), 4, 'X') @ Matrix.Translation((0.0, -TURRET_Y, -sh_axle_z))
    m_j3_local = Matrix.Translation((0.0, TURRET_Y, ELBOW_Z)) @ Matrix.Rotation(math.radians(62.0), 4, 'X') @ Matrix.Translation((0.0, -TURRET_Y, -ELBOW_Z))
    m_j4_local = Matrix.Translation((ARM2_X, TURRET_Y, J4_SPLIT_Z)) @ Matrix.Rotation(math.radians(42.0), 4, 'Z') @ Matrix.Translation((-ARM2_X, -TURRET_Y, -J4_SPLIT_Z))
    m_j5_local = Matrix.Translation((ARM2_X, TURRET_Y, WRIST_Z)) @ Matrix.Rotation(math.radians(-36.0), 4, 'X') @ Matrix.Translation((-ARM2_X, -TURRET_Y, -WRIST_Z))

    for o in upper_chain:
        o.matrix_world = m_j2 @ o.matrix_world
    for o in fore_base_chain:
        o.matrix_world = (m_j2 @ m_j3_local) @ o.matrix_world
    for o in fore_roll_chain:
        o.matrix_world = (m_j2 @ m_j3_local @ m_j4_local) @ o.matrix_world
    for o in head_chain:
        o.matrix_world = (m_j2 @ m_j3_local @ m_j4_local @ m_j5_local) @ o.matrix_world

    img_posed = os.path.join(OUT_RENDER_DIR, "cad_6axis_full_cobot_posed.png")
    render_6axis_studio(img_posed, cam_loc=(-865.0, -1145.0, 565.0), cam_target=(-25.0, -25.0, 325.0))
    print(f"  [OK] Rendered Dynamic Articulated Modular 2-Inch PVC Cobot Pose: {img_posed}")

    for o, m in saved_mats.items():
        o.matrix_world = m

    # Render C: Modular 2" Schedule 40 PVC Bicep & Forearm Exploded Slip-Socket View!
    for r in s2_refs:
        if "PVC_Bicep" in r.name:
            r.location.z += 28.0
    for o in [p12, p13, p14] + [r for r in s2_refs if "J3_32907" in r.name]:
        o.location.z += 56.0
    p13.location.x -= 76.0
    p14.location.x -= 52.0
    for r in s2_refs:
        if "Left_B6" in r.name:
            r.location.x -= 28.0
        if "Right_B5" in r.name:
            r.location.x += 22.0
    p15.location.z += 94.0
    p15.location.x += 34.0
    p16a.location.z += 132.0
    p16a.location.x += 34.0
    for r in s2_refs:
        if "PVC_Forearm" in r.name:
            r.location.z += 164.0
            r.location.x += 34.0
    p16b.location.z += 196.0
    p16b.location.x += 34.0
    p17.location.z += 196.0
    p17.location.x += 86.0
    p18.location.z += 232.0
    p18.location.x += 62.0
    for o in [p19] + [r for r in s2_refs if "LED" in r.name or "8x8" in r.name]:
        o.location.z += 248.0
        o.location.x -= 24.0
    p20.location.z += 248.0
    p20.location.x -= 24.0
    p20.location.y -= 28.0
    for o in [p21] + [r for r in s2_refs if "AI_" in r.name or "Flange_Coupling_4" in r.name]:
        o.location.z += 248.0
        o.location.x -= 24.0
        o.location.y -= 64.0

    img_s2_exp = os.path.join(OUT_RENDER_DIR, "cad_6axis_upper_exploded.png")
    render_6axis_studio(img_s2_exp, cam_loc=(-915.0, -1185.0, 810.0), cam_target=(-25.0, 10.0, 610.0))
    print(f"  [OK] Rendered Modular 2-Inch PVC Bicep & Forearm Exploded CAD View: {img_s2_exp}")

    # Render E: Dedicated Close-Up of 2" Schedule 40 PVC Slip-Sockets (Part 11 + PVC + Part 12, and Part 16A + PVC + Part 16B)!
    img_pvc_close = os.path.join(OUT_RENDER_DIR, "cad_2inch_pvc_bicep_forearm_sockets.png")
    render_6axis_studio(img_pvc_close, cam_loc=(-540.0, -690.0, 615.0), cam_target=(-28.0, 26.0, 540.0))
    print(f"  [OK] Rendered Dedicated 2-Inch Schedule 40 PVC Slip-Sockets Close-Up: {img_pvc_close}")

    # Render D: Dedicated Option B Hybrid Dual-Board Base (Tier 1 Creality 4.2.7 + Tier 2 SKR Mini E3 V3.0) Close-Up!
    for o in [p02, p04, p05, p06, p08, p09, p09b, p10, p11, p12, p13, p14, p15, p16a, p16b, p17, p18, p19, p20, p21] + s2_refs:
        o.hide_render = True
    for r in refs:
        if any(k in r.name for k in ("REF_X_", "REF_Y_", "32907", "32906X")):
            r.hide_render = True
    img_optb_base = os.path.join(OUT_RENDER_DIR, "cad_option_b_hybrid_creality_skr_base.png")
    render_6axis_studio(img_optb_base, cam_loc=(145.0, -250.0, 235.0), cam_target=(26.0, -4.0, 52.0))
    print(f"  [OK] Rendered Option B Hybrid Base (Tier 1 Creality V4.2.7 + Tier 2 BTT SKR Mini E3 V3.0): {img_optb_base}")


if __name__ == "__main__":
    main()
