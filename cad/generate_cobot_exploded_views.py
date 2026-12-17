"""
generate_cobot_exploded_views.py
Generates 3 high-resolution PBR Studio Exploded Assembly Views from cobot_6axis_complete_master.blend
with 3D glowing dashed assembly centerlines and exports exact camera-projected 2D callout coordinates:
  1. cad_7axis_full_exploded_raw.png       (Complete 23-Part + Hardware 7-Axis Master Exploded View)
  2. cad_stage1_base_shoulder_exploded_raw.png (Stage 1: J7 Adapter + Dual-Board Base + J1 32907 + J2 32906X)
  3. cad_stage2_upper_arm_exploded_raw.png     (Stage 2: 2" PVC Bicep/Forearm + Redone Part 12 J3 + J4/J5/J6 Head)
"""

import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view

WORKSPACE_DIR = r"c:\inetpub\Tool"
MASTER_BLEND = os.path.join(WORKSPACE_DIR, "stl", "cobot_6axis_complete_master.blend")
OUT_DIR = r"C:\Users\Jessie\.gemini\antigravity\brain\3a1f2469-b1b6-4dc4-8ac5-9574acfdcc66"
DOCS_DIR = os.path.join(WORKSPACE_DIR, "docs")


def make_emissive_mat(name, rgba, strength=2.6):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = rgba
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_pbr_mat(name, rgba, metallic=0.2, roughness=0.35, alpha=1.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 0.99:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        elif hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


def add_dashed_axis_line(name, p_start, p_end, mat, radius=1.05, dash_len=9.0, gap_len=6.0):
    v0 = Vector(p_start)
    v1 = Vector(p_end)
    vec = v1 - v0
    total = vec.length
    if total < 2.0:
        return None
    direction = vec.normalized()
    rot_quat = Vector((0, 0, 1)).rotation_difference(direction)

    bm = bmesh.new()
    t = 0.0
    while t < total:
        seg = min(dash_len, total - t)
        if seg > 1.0:
            mid = v0 + direction * (t + seg * 0.5)
            m = Matrix.Translation(mid) @ rot_quat.to_matrix().to_4x4()
            bmesh.ops.create_cone(
                bm,
                cap_ends=True,
                cap_tris=False,
                segments=12,
                radius1=radius,
                radius2=radius,
                depth=seg,
                matrix=m,
            )
        t += dash_len + gap_len

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def build_ref_j3_4240_stepper():
    """Adds a clean reference J3 42-40 Stepper + 20T Pulley at its assembled pose inside Part 12 (-73.5, 36.0, 419.1)."""
    mat_body = make_pbr_mat("Exp_NemaBody", (0.12, 0.14, 0.18, 1.0), metallic=0.35, roughness=0.42)
    mat_alu = make_pbr_mat("Exp_NemaAlu", (0.76, 0.79, 0.84, 1.0), metallic=0.82, roughness=0.25)

    bm = bmesh.new()
    # 42-40 motor body centered at X = -73.5 + 3.0 = -70.5, Y = 36.0, Z = 419.1 (horizontal along X)
    m_body = Matrix.Translation((-66.5, 36.0, 419.1))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m_body @ Matrix.Diagonal((40.0, 42.3, 42.3, 1.0)))
    mesh_b = bpy.data.meshes.new("REF_J3_4240_Stepper")
    bm.to_mesh(mesh_b)
    bm.free()
    obj_b = bpy.data.objects.new("REF_J3_4240_Stepper", mesh_b)
    bpy.context.collection.objects.link(obj_b)
    obj_b.data.materials.append(mat_body)

    bm2 = bmesh.new()
    rot_y = Matrix.Rotation(math.radians(90.0), 4, "Y")
    # 5mm shaft + 20T GT2 pulley protruding toward -X belt chamber
    bmesh.ops.create_cone(bm2, cap_ends=True, segments=20, radius1=2.5, radius2=2.5, depth=24.0,
                          matrix=Matrix.Translation((-92.0, 36.0, 419.1)) @ rot_y)
    bmesh.ops.create_cone(bm2, cap_ends=True, segments=24, radius1=6.4, radius2=6.4, depth=14.0,
                          matrix=Matrix.Translation((-97.5, 36.0, 419.1)) @ rot_y)
    bmesh.ops.create_cone(bm2, cap_ends=True, segments=24, radius1=8.0, radius2=8.0, depth=5.5,
                          matrix=Matrix.Translation((-92.5, 36.0, 419.1)) @ rot_y)
    mesh_p = bpy.data.meshes.new("REF_J3_20T_Pulley")
    bm2.to_mesh(mesh_p)
    bm2.free()
    obj_p = bpy.data.objects.new("REF_J3_20T_Pulley", mesh_p)
    bpy.context.collection.objects.link(obj_p)
    obj_p.data.materials.append(mat_alu)
    return [obj_b, obj_p]


def obj_bbox_center_world(obj):
    pts = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return sum(pts, Vector((0, 0, 0))) / 8.0


def setup_camera_and_studio(res_x, res_y, cam_loc, cam_target, ortho_scale=None, lens=44.0):
    scene = bpy.context.scene
    # Use BLENDER_EEVEE for crisp fast studio PBR
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except Exception:
            continue

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False

    # Dark blueprint slate studio world background so white, orange, charcoal, and cyan pipes pop!
    if not scene.world:
        scene.world = bpy.data.worlds.new("ExplodedStudioWorld")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.045, 0.062, 0.090, 1.0)
        bg.inputs["Strength"].default_value = 1.15

    # Remove existing floor ground plane if present so downward-exploded Part 22 J7 Rail Adapter is never clipped!
    for o in list(bpy.data.objects):
        if o.type == "MESH" and ("Floor" in o.name or "Plane" in o.name or "Backdrop" in o.name or "Studio" in o.name):
            o.hide_render = True
        if o.type == "LIGHT":
            bpy.data.objects.remove(o, do_unlink=True)

    # Add 3-point high-clarity studio lighting covering Z = -120 .. +1550
    def add_sun(name, rot_deg, energy, color=(1.0, 0.99, 0.97)):
        ldata = bpy.data.lights.new(name=name, type="SUN")
        ldata.energy = energy
        ldata.color = color
        if hasattr(ldata, "angle"):
            ldata.angle = math.radians(14.0)
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)

    add_sun("Exp_KeySun", (52, 12, -36), 3.4, (1.0, 0.98, 0.95))
    add_sun("Exp_FillSun", (64, -18, 52), 1.9, (0.85, 0.93, 1.0))
    add_sun("Exp_RimSun", (-48, 22, 148), 1.6, (0.92, 0.96, 1.0))

    cam_data = bpy.data.cameras.new("ExplodedCam")
    if ortho_scale is not None:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
    cam_data.clip_start = 10.0
    cam_data.clip_end = 8000.0

    cam_obj = bpy.data.objects.new("ExplodedCamObj", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_loc)
    direction = Vector(cam_target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    bpy.context.view_layer.update()
    return cam_obj


def project_anchors(scene, cam_obj, anchors, res_x, res_y):
    out = []
    for item in anchors:
        obj = bpy.data.objects.get(item["obj"])
        if obj is None:
            continue
        pt = obj_bbox_center_world(obj)
        if "offset" in item:
            pt = pt + Vector(item["offset"])
        ndc = world_to_camera_view(scene, cam_obj, pt)
        px = float(ndc.x * res_x)
        py = float((1.0 - ndc.y) * res_y)
        out.append({
            "badge": item["badge"],
            "title": item["title"],
            "sub": item.get("sub", ""),
            "side": item.get("side", "auto"),
            "color": item.get("color", "#38bdf8"),
            "px": round(px, 1),
            "py": round(py, 1),
        })
    return out


def main():
    bpy.ops.wm.open_mainfile(filepath=MASTER_BLEND)
    os.makedirs(DOCS_DIR, exist_ok=True)

    # Unhide Part 22 (7th-Axis Ender-3 J7 Rail Adapter) and give PVC sleeves a crisp cyan-tinted pipe sheen!
    p22 = bpy.data.objects.get("22_Ender3_J7_Rail_Base_Adapter")
    if p22:
        p22.hide_render = False

    mat_pvc = make_pbr_mat("Exp_PVC_2In_Pipe", (0.72, 0.88, 0.98, 1.0), metallic=0.05, roughness=0.22)
    for pvc_name in ("REF_2in_PVC_Bicep_Pipe", "REF_2in_PVC_Forearm_Pipe"):
        po = bpy.data.objects.get(pvc_name)
        if po:
            po.data.materials.clear()
            po.data.materials.append(mat_pvc)

    j3_motor_refs = build_ref_j3_4240_stepper()

    def shift_objs(names_or_preds, dx=0.0, dy=0.0, dz=0.0):
        delta = Vector((dx, dy, dz))
        for o in bpy.data.objects:
            if o.type != "MESH":
                continue
            matched = False
            for pat in names_or_preds:
                if callable(pat) and pat(o.name):
                    matched = True
                    break
                elif isinstance(pat, str) and o.name == pat:
                    matched = True
                    break
            if matched:
                o.location = o.location + delta

    # =========================================================================
    # COAXIAL KINEMATIC EXPLOSION TREE (Every joint explodes along its true axis!)
    # =========================================================================
    # 0. Part 22 (J7 Ender-3 Linear Rail Base Adapter): straight down -Z below Part 01 Base
    shift_objs(["22_Ender3_J7_Rail_Base_Adapter"], dz=-72.0)

    # 1. Left 4010 Cooling Fan + Part 03 Finger Grille: straight out -X
    shift_objs(["REF_4010_Cooling_Fan", "REF_4010_Hub"], dx=-52.0)
    shift_objs(["03_Fan_4010_Finger_Grille"], dx=-94.0)

    # 2. Option B Dual-Board Stack (Tier 1 Creality 4.2.7 + Tier 2 Part 07 & SKR Mini E3 V3): lift +Z and step +X
    shift_objs(
        ["REF_Tier1_Creality_427", lambda n: n.startswith("REF_T1_"), lambda n: n.startswith("REF_Wago221_")],
        dx=125.0, dz=125.0
    )
    shift_objs(
        ["09_Tier2_Creality2_Mezzanine_Tray", "REF_Tier2_SKR_Mini_E3_V3", lambda n: n.startswith("REF_T2_")],
        dx=125.0, dz=192.0
    )
    shift_objs(
        ["REF_4Port_MultiSocket_USB_Hub", lambda n: n.startswith("REF_UsbHubSocket_")],
        dy=-68.0, dz=62.0
    )

    # 3. J1 Waist Under-Cover Motor Subassembly + Dual uxcell 32907 Stack (X=0, Y=36, +Z axis)
    shift_objs(
        ["11_Joint1_MGL10_UnderCover_Cradle", lambda n: n.startswith("REF_X_")],
        dx=-82.0, dz=152.0
    )
    shift_objs(["05_Joint1_Waist_60T_32907_Preload_Gear"], dz=140.0)
    shift_objs(["REF_32907_Bot_Cup", "REF_32907_Bot_Rollers"], dz=174.0)
    shift_objs(["02_Base_Top_Deck_32907"], dz=214.0)
    shift_objs(["REF_32907_Top_Cup", "REF_32907_Top_Rollers"], dz=256.0)
    shift_objs(["04_Joint1_32907_Spindle"], dz=298.0)

    # 4. J2 Shoulder Pod & Kozelo 32906X Axle (Z_assembled = 280.1 -> dz = +360 => Z_exp = 640.1)
    DZ_J2 = 360.0
    shift_objs(
        ["08_Shoulder_Pod_32906X_MGL20", "REF_Y_MGL17_G20_Gearbox", "REF_Y_MGL20_8mmShaft",
         lambda n: n.startswith("REF_Y_WINSINN20T_")],
        dz=DZ_J2
    )
    shift_objs(["REF_Y_4240_Stepper"], dx=-72.0, dz=DZ_J2)
    shift_objs(["REF_32906X_Right_Cup", "REF_32906X_Right_Rollers"], dx=46.0, dz=DZ_J2)
    shift_objs(["10_Shoulder_60T_32906X_Preload_Gear"], dx=86.0, dz=DZ_J2)
    shift_objs(["06_Shoulder_Belt_Cap"], dx=128.0, dz=DZ_J2)

    # Left (-X) out of J2: Bearing #3 + Part 11 Shoulder Hub (with upward 2" PVC Bicep socket!)
    DX_BICEP = -58.0
    shift_objs(["REF_32906X_Left_Cup", "REF_32906X_Left_Rollers"], dx=-34.0, dz=DZ_J2)
    shift_objs(["08_Upper_Arm_32906_Spindle"], dx=DX_BICEP, dz=DZ_J2)

    # 5. Modular 2" Schedule 40 PVC Bicep Sleeve (coaxial with Part 11 & Part 12 at X = -73.5 + DX_BICEP = -131.5)
    shift_objs(["REF_2in_PVC_Bicep_Pipe", "REF_2in_PVC_Bicep_Stripe"], dx=DX_BICEP, dz=422.0)

    # 6. Redone Part 12 J3 Elbow Pod + Slide-In J3 42-40 Motor + Dual uxcell 32907 Axle (Z_exp = 480.1 + 485 = 965.1)
    DZ_J3 = 485.0
    shift_objs(["12_Upper_Arm_J3_32907_Housing"], dx=DX_BICEP, dz=DZ_J3)
    shift_objs(["REF_J3_4240_Stepper", "REF_J3_20T_Pulley"], dx=DX_BICEP + 74.0, dz=DZ_J3)
    shift_objs(["REF_J3_32907_Left_B6_Cup", "REF_J3_32907_Left_B6_Rollers"], dx=DX_BICEP - 44.0, dz=DZ_J3)
    shift_objs(["14_Joint3_Elbow_60T_32907_Preload_Gear"], dx=DX_BICEP - 84.0, dz=DZ_J3)
    shift_objs(["13_Upper_Arm_J3_Belt_Flush_Cap"], dx=DX_BICEP - 124.0, dz=DZ_J3)

    # Right (+X) out of J3: Bearing #5 + Part 15 Offset Elbow Hub (J3 ±155° & J4 ±165° Sensorless Stoppers!)
    DX_FORE = DX_BICEP + 94.0  # +36.0
    shift_objs(["REF_J3_32907_Right_B5_Cup", "REF_J3_32907_Right_B5_Rollers"], dx=DX_BICEP + 46.0, dz=DZ_J3)
    shift_objs(["15_Forearm_32907_Hub_J4_4234"], dx=DX_FORE, dz=DZ_J3)

    # 7. J4 Roll Base Coupler (Part 16A) + 2" Schedule 40 PVC Forearm + Part 16B J5 Wrist Pod (X = -2.5 + 36 = +33.5)
    shift_objs(["16a_Forearm_J4_Pvc2In_Base_Coupler"], dx=DX_FORE, dz=545.0)
    shift_objs(["REF_2in_PVC_Forearm_Pipe", "REF_2in_PVC_Forearm_Stripe"], dx=DX_FORE, dz=602.0)

    DZ_J5 = 660.0  # J5 Wrist axle Z_exp = 690.1 + 660 = 1350.1
    shift_objs(["16b_Forearm_J5_Pvc2In_Wrist_Pod"], dx=DX_FORE, dz=DZ_J5)
    shift_objs(["18_Joint5_Wrist_60T_Driven_Gear"], dx=DX_FORE + 48.0, dz=DZ_J5)
    shift_objs(["17_Forearm_J5_Wrist_Belt_Flush_Cap"], dx=DX_FORE + 88.0, dz=DZ_J5)

    # 8. Part 19 Smart Head Pod + 8x8 LED Matrix + J6 Tool Flange & AI USB Camera (Z_J6_exp = 767.9 + 660 = 1427.9)
    DX_HEAD = DX_FORE - 62.0  # -26.0 -> clear gap from Part 16B on J5 axle
    shift_objs(["19_Cobot_Head_Pod_4234_J6_LED"], dx=DX_HEAD, dz=DZ_J5)
    shift_objs(["REF_8x8_LED_PCB", lambda n: n.startswith("REF_LED_")], dx=DX_HEAD, dy=42.0, dz=DZ_J5)
    shift_objs(["20_Joint6_Internal_60T_Flange8_Gear"], dx=DX_HEAD, dy=-58.0, dz=DZ_J5)
    shift_objs(["REF_8mm_Flange_Coupling_4"], dx=DX_HEAD, dy=-98.0, dz=DZ_J5)
    shift_objs(["21_Joint6_Charcoal_Tool_Flange8_Camera"], dx=DX_HEAD, dy=-142.0, dz=DZ_J5)
    shift_objs(["REF_AI_USB_Camera", "REF_AI_Camera_Lens"], dx=DX_HEAD, dy=-188.0, dz=DZ_J5)

    # =========================================================================
    # ADD GLOWING 3D DASHED ASSEMBLY CENTERLINES
    # =========================================================================
    mat_cyan_line = make_emissive_mat("Exp_CyanAxis", (0.18, 0.84, 1.0, 1.0), strength=2.4)
    mat_gold_line = make_emissive_mat("Exp_GoldAxis", (1.0, 0.62, 0.14, 1.0), strength=2.4)

    # Vertical Z centerlines
    add_dashed_axis_line("Axis_J7_Base", (0.0, 0.0, -72.0), (0.0, 0.0, 5.0), mat_gold_line, radius=1.2)
    add_dashed_axis_line("Axis_J1_Waist", (0.0, 36.0, 120.0), (0.0, 36.0, 580.0), mat_cyan_line, radius=1.25)
    add_dashed_axis_line("Axis_DualBoards", (174.5, -3.0, 45.0), (174.5, -3.0, 250.0), mat_gold_line, radius=1.1)
    add_dashed_axis_line("Axis_Bicep_PVC", (-73.5 + DX_BICEP, 36.0, 640.1), (-73.5 + DX_BICEP, 36.0, 915.0), mat_cyan_line, radius=1.25)
    add_dashed_axis_line("Axis_Forearm_PVC", (-2.5 + DX_FORE, 36.0, 985.0), (-2.5 + DX_FORE, 36.0, 1300.0), mat_cyan_line, radius=1.25)

    # Horizontal X / Y joint centerlines
    add_dashed_axis_line("Axis_Fan_4010", (-188.0, -20.0, 44.0), (-88.0, -20.0, 44.0), mat_gold_line, radius=1.0)
    add_dashed_axis_line("Axis_J2_Shoulder", (-132.0, 36.0, 280.1 + DZ_J2), (225.0, 36.0, 280.1 + DZ_J2), mat_gold_line, radius=1.25)
    add_dashed_axis_line("Axis_J3_Elbow", (-73.5 + DX_BICEP - 160.0, 36.0, 480.1 + DZ_J3), (-73.5 + DX_FORE + 75.0, 36.0, 480.1 + DZ_J3), mat_gold_line, radius=1.25)
    add_dashed_axis_line("Axis_J3_MotorSlide", (-73.5 + DX_BICEP, 36.0, 419.1 + DZ_J3), (-66.5 + DX_BICEP + 74.0, 36.0, 419.1 + DZ_J3), mat_cyan_line, radius=1.05)
    add_dashed_axis_line("Axis_J5_Wrist", (-69.0 + DX_HEAD, 36.0, 690.1 + DZ_J5), (31.3 + DX_FORE + 88.0, 36.0, 690.1 + DZ_J5), mat_gold_line, radius=1.25)
    add_dashed_axis_line("Axis_J6_Tool", (-69.0 + DX_HEAD, -200.0, 767.9 + DZ_J5), (-69.0 + DX_HEAD, 114.0, 767.9 + DZ_J5), mat_cyan_line, radius=1.2)

    bpy.context.view_layer.update()

    # Master callout anchor definitions
    all_anchors = [
        {"badge": "22", "obj": "22_Ender3_J7_Rail_Base_Adapter", "title": "Part 22: Ender-3 J7 Rail Adapter", "sub": "0° X-Rail / 90° Y-Rail • 4× M5 Corners", "side": "left", "color": "#f97316"},
        {"badge": "03", "obj": "03_Fan_4010_Finger_Grille", "title": "Part 03 + 24V 4010 Cooling Fan", "sub": "Left-Wall Dual-Tier Intake • 4× M3", "side": "left", "color": "#94a3b8"},
        {"badge": "01", "obj": "01_Base_Enclosure", "title": "Part 01: Zero-Support Hybrid Base", "sub": "180×180×125 mm • Gothic Ports & USB Hub", "side": "left", "color": "#38bdf8"},
        {"badge": "B1", "obj": "REF_Tier1_Creality_427", "title": "Board #1: Creality V4.2.7 (Tier 1)", "sub": "J1 Waist • J2 Shoulder • J7 Rail + Switches", "side": "right", "color": "#22c55e"},
        {"badge": "07", "obj": "09_Tier2_Creality2_Mezzanine_Tray", "title": "Part 07 + Board #2 SKR Mini E3 V3", "sub": "4× TMC2209 J3–J6 Sensorless + PA1 Claw", "side": "right", "color": "#c084fc"},
        {"badge": "06", "obj": "11_Joint1_MGL10_UnderCover_Cradle", "title": "Part 06 + J1 42-40 & MGL17-G10 (10:1)", "sub": "Under-Cover Hanging Cradle + WINSINN 20T", "side": "left", "color": "#f97316"},
        {"badge": "05", "obj": "05_Joint1_Waist_60T_32907_Preload_Gear", "title": "Part 05: J1 Waist 60T Preload Gear", "sub": "30:1 Total Ratio • Dual Belt Flange", "side": "right", "color": "#f97316"},
        {"badge": "02", "obj": "02_Base_Top_Deck_32907", "title": "Part 02: Top Cover + 2× uxcell 32907", "sub": "8mm Lid • Back-to-Back Tapered Bearings #1/#2", "side": "right", "color": "#38bdf8"},
        {"badge": "04", "obj": "04_Joint1_32907_Spindle", "title": "Part 04: Hollow J1 Waist Spindle", "sub": "Ø25.0 mm Central Multi-Cable Tunnel", "side": "left", "color": "#f97316"},
        {"badge": "08", "obj": "08_Shoulder_Pod_32906X_MGL20", "title": "Part 08: J2 Shoulder Pod + MGL17-G20", "sub": "42-40 + 20:1 Gearbox + 2× Kozelo 32906X", "side": "left", "color": "#e2e8f0"},
        {"badge": "10", "obj": "10_Shoulder_60T_32906X_Preload_Gear", "title": "Part 10: J2 60T Gear (60:1 Total)", "sub": "Ø20.4 mm USB-A Bore + Preload Dogs", "side": "right", "color": "#f97316"},
        {"badge": "09", "obj": "06_Shoulder_Belt_Cap", "title": "Part 09: J2 Shoulder Belt Cover Cap", "sub": "200-2GT-6 Right Belt Chamber • 3× M3", "side": "right", "color": "#e2e8f0"},
        {"badge": "11", "obj": "08_Upper_Arm_32906_Spindle", "title": "Part 11: J2 Hub -> 2\" PVC Socket", "sub": "Ø60.8×20 mm Slip-Socket + 4× M3 Locks", "side": "left", "color": "#e2e8f0"},
        {"badge": "PVC1", "obj": "REF_2in_PVC_Bicep_Pipe", "title": "2\" Sch-40 PVC Bicep Pipe (78.0 mm)", "sub": "OD 60.33 mm • Sets L1 = 200 mm Reach", "side": "left", "color": "#38bdf8"},
        {"badge": "13", "obj": "13_Upper_Arm_J3_Belt_Flush_Cap", "title": "Part 13 + Part 14 (J3 60T Gear)", "sub": "Flush Cap + 4-Screw Straight-On Access", "side": "left", "color": "#f97316"},
        {"badge": "12", "obj": "12_Upper_Arm_J3_32907_Housing", "title": "Part 12: Redone J3 Elbow Housing", "sub": "Right Slide-In 42-40 Bay + 2× uxcell 32907", "side": "left", "color": "#e2e8f0"},
        {"badge": "J3M", "obj": "REF_J3_4240_Stepper", "title": "J3 42-40 Stepper + 20T Pulley", "sub": "Slides Horizontally into Part 12 Right Bay", "side": "right", "color": "#22c55e"},
        {"badge": "15", "obj": "15_Forearm_32907_Hub_J4_4234", "title": "Part 15: Offset Elbow Hub + J4 42-34", "sub": "Printed J3 (±155°) & J4 (±165°) Stoppers", "side": "right", "color": "#c084fc"},
        {"badge": "16A", "obj": "16a_Forearm_J4_Pvc2In_Base_Coupler", "title": "Part 16A: J4 8mm Flange -> 2\" PVC", "sub": "346° Sensorless Groove + Internal Cable Exit", "side": "right", "color": "#e2e8f0"},
        {"badge": "PVC2", "obj": "REF_2in_PVC_Forearm_Pipe", "title": "2\" Sch-40 PVC Forearm Pipe (60.0 mm)", "sub": "OD 60.33 mm • Sets L2 = 210 mm Reach", "side": "right", "color": "#38bdf8"},
        {"badge": "16B", "obj": "16b_Forearm_J5_Pvc2In_Wrist_Pod", "title": "Part 16B: 2\" PVC -> J5 42-34 Wrist Pod", "sub": "45° Support-Free Stop + ±157° J5 Dog", "side": "right", "color": "#e2e8f0"},
        {"badge": "17", "obj": "17_Forearm_J5_Wrist_Belt_Flush_Cap", "title": "Part 17 + Part 18 (J5 60T Wrist Gear)", "sub": "3:1 200-2GT-6 Belt + Ø18.7 mm USB Bore", "side": "right", "color": "#f97316"},
        {"badge": "19", "obj": "19_Cobot_Head_Pod_4234_J6_LED", "title": "Part 19: Smart Head Pod + 8×8 LED", "sub": "J6 42-34 Motor • Mic/Speaker • ±166° Dog", "side": "left", "color": "#e2e8f0"},
        {"badge": "20", "obj": "20_Joint6_Internal_60T_Flange8_Gear", "title": "Part 20: J6 Internal 60T Gear", "sub": "Bolts to 8mm Steel Flange Coupling #3", "side": "left", "color": "#f97316"},
        {"badge": "21", "obj": "21_Joint6_Charcoal_Tool_Flange8_Camera", "title": "Part 21: J6 Tool Flange + AI Camera", "sub": "348° Sensorless Groove + ISO M4 Tool Mount", "side": "left", "color": "#38bdf8"},
    ]

    scene = bpy.context.scene
    manifest_out = {}

    # -------------------------------------------------------------------------
    # RENDER 1: MASTER FULL 7-AXIS COBOT EXPLODED VIEW (2000 x 2300 ORTHO)
    # -------------------------------------------------------------------------
    res1_x, res1_y = 2000, 2300
    cam1 = setup_camera_and_studio(
        res1_x, res1_y,
        cam_loc=(-980.0, -1480.0, 980.0),
        cam_target=(8.0, 20.0, 685.0),
        ortho_scale=1760.0,
    )
    raw1 = os.path.join(OUT_DIR, "scratch", "exploded_full_raw.png")
    os.makedirs(os.path.dirname(raw1), exist_ok=True)
    scene.render.filepath = raw1
    bpy.ops.render.render(write_still=True)
    manifest_out["full"] = {
        "raw": raw1,
        "width": res1_x,
        "height": res1_y,
        "title": "7-AXIS MODULAR 2\" PVC COBOT — MASTER EXPLODED ASSEMBLY (23 STL PARTS + HARDWARE)",
        "subtitle": "Option B Hybrid: B1 Creality V4.2.7 (J1, J2, J7) + B2 SKR Mini E3 V3 (J3–J6 Sensorless) • 4× 32907 + 2× 32906X Bearings",
        "anchors": project_anchors(scene, cam1, all_anchors, res1_x, res1_y),
    }

    # Save exploded Blender file BEFORE hiding subsets for Stage 1 / Stage 2 close-ups!
    exp_blend = os.path.join(WORKSPACE_DIR, "stl", "cobot_7axis_exploded_master.blend")
    bpy.ops.wm.save_as_mainfile(filepath=exp_blend)

    # -------------------------------------------------------------------------
    # RENDER 2: STAGE 1 CLOSE-UP (J7 RAIL + DUAL-BOARD BASE + J1 WAIST + J2 SHOULDER)
    # -------------------------------------------------------------------------
    stage2_prefixes = (
        "12_", "13_", "14_", "15_", "16a_", "16b_", "17_", "18_", "19_", "20_", "21_",
        "REF_2in_PVC_", "REF_J3_", "REF_8x8_", "REF_LED_", "REF_8mm_Flange_Coupling_4", "REF_AI_",
        "Axis_Bicep_PVC", "Axis_J3_", "Axis_Forearm_PVC", "Axis_J5_", "Axis_J6_",
    )
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = o.name.startswith(stage2_prefixes)

    res2_x, res2_y = 1920, 1480
    cam2 = setup_camera_and_studio(
        res2_x, res2_y,
        cam_loc=(-780.0, -1180.0, 560.0),
        cam_target=(14.0, 18.0, 325.0),
        ortho_scale=1240.0,
    )
    raw2 = os.path.join(OUT_DIR, "scratch", "exploded_stage1_raw.png")
    scene.render.filepath = raw2
    bpy.ops.render.render(write_still=True)
    s1_badges = {"22", "03", "01", "B1", "07", "06", "05", "02", "04", "08", "10", "09", "11"}
    manifest_out["stage1"] = {
        "raw": raw2,
        "width": res2_x,
        "height": res2_y,
        "title": "STAGE 1 EXPLODED VIEW — BASE, DUAL BOARDS, J1 WAIST (32907) & J2 SHOULDER (32906X)",
        "subtitle": "Parts 01–11 + Part 22 Ender-3 J7 Adapter • Under-Cover J1 MGL17-G10 (30:1) • Shoulder MGL17-G20 (60:1)",
        "anchors": project_anchors(scene, cam2, [a for a in all_anchors if a["badge"] in s1_badges], res2_x, res2_y),
    }

    # -------------------------------------------------------------------------
    # RENDER 3: STAGE 2 CLOSE-UP (2" PVC BICEP & FOREARM + REDONE PART 12 J3 + J4/J5/J6 HEAD)
    # -------------------------------------------------------------------------
    stage2_keep_prefixes = stage2_prefixes + ("08_Upper_Arm_32906_Spindle",)
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = not o.name.startswith(stage2_keep_prefixes)

    cam3 = setup_camera_and_studio(
        res2_x, res2_y,
        cam_loc=(-780.0, -1180.0, 1260.0),
        cam_target=(-34.0, 6.0, 1055.0),
        ortho_scale=1250.0,
    )
    raw3 = os.path.join(OUT_DIR, "scratch", "exploded_stage2_raw.png")
    scene.render.filepath = raw3
    bpy.ops.render.render(write_still=True)
    s2_badges = {"11", "PVC1", "13", "12", "J3M", "15", "16A", "PVC2", "16B", "17", "19", "20", "21"}
    manifest_out["stage2"] = {
        "raw": raw3,
        "width": res2_x,
        "height": res2_y,
        "title": "STAGE 2 EXPLODED VIEW — 2\" PVC LINKS, SLIDE-IN J3 ELBOW (32907) & J4–J6 SMART HEAD",
        "subtitle": "Parts 11–21 • Standard 2\" Sch-40 PVC Sockets • Slide-In 42-40 J3 Bay • Enclosed TMC2209 Sensorless Stoppers",
        "anchors": project_anchors(scene, cam3, [a for a in all_anchors if a["badge"] in s2_badges], res2_x, res2_y),
    }

    json_path = os.path.join(OUT_DIR, "scratch", "exploded_anchors.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(manifest_out, f, indent=2)
    print(f"[OK] Rendered all 3 exploded views + saved {exp_blend} + {json_path}")


if __name__ == "__main__":
    main()
