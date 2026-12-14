r"""
generate_blender_workspace_views.py
-----------------------------------
Loads cobot_6axis_complete_master.blend in Blender 5.3 and produces:
  1. High-resolution Blender EEVEE Orthographic Top-Down Workspace Blueprint:
       - cad_blender_topdown_workspace.png (Desk 50mm grid, R_min..R_max reachable ring, 100x100mm G-code sheet @ Y=185,
         and 6-Axis Cobot posed onto the drawing sheet at X=0, Y=185, Z=0, Pitch=-90 deg!)
  2. High-resolution Blender EEVEE Orthographic Side-Elevation Profile Blueprint:
       - cad_blender_side_profile.png (Desk Z=0 plane, 50mm R/Z elevation grid, translucent Upright Home ghost Z=654.9mm
         + solid Active Drawing Pose touching Z=0mm on the desk!)
  3. Compact Decimated 3D Rigid-Link Mesh Bundle for Live 60-FPS Web Studio Canvas Rendering:
       - c:\inetpub\Tool\assets\cobot_blender_links.json (actual Blender meshes of all 7 kinematic link groups,
         rigidly transformed into joint-pivot local frames matching kinematics.js 1:1!)
"""

import bpy
import bmesh
import json
import math
import os
from mathutils import Vector, Matrix

STL_DIR = r"c:\inetpub\Tool\stl"
MASTER_BLEND = os.path.join(STL_DIR, "cobot_6axis_complete_master.blend")
ASSETS_DIR = r"c:\inetpub\Tool\assets"
DOCS_DIR = r"c:\inetpub\Tool\docs"
ARTIFACT_DIR = r"C:\Users\Jessie\.gemini\antigravity\brain\3a1f2469-b1b6-4dc4-8ac5-9574acfdcc66"

os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(DOCS_DIR, exist_ok=True)

TURRET_Y = 36.0
SH_Z = 280.11
ELBOW_Z = 435.11
J4_SPLIT_Z = 491.11
WRIST_Z = 577.11
J6_Z = 654.91

L1 = 155.0
L2 = 142.0
HEAD_NECK = 77.8
TOOL_FLANGE_LEN = 61.25


def make_mat(name, rgba, metallic=0.05, roughness=0.35, alpha=1.0, emission=0.0):
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        bsdf.inputs['Base Color'].default_value = rgba
        bsdf.inputs['Metallic'].default_value = metallic
        bsdf.inputs['Roughness'].default_value = roughness
        if 'Alpha' in bsdf.inputs:
            bsdf.inputs['Alpha'].default_value = alpha
        if emission > 0 and 'Emission Color' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = rgba
            bsdf.inputs['Emission Strength'].default_value = emission
    if alpha < 0.999:
        if hasattr(m, 'surface_render_method'):
            m.surface_render_method = 'BLENDED'
        elif hasattr(m, 'blend_method'):
            m.blend_method = 'BLEND'
    return m


def add_mesh_obj(name, bm, mat, col=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    (col or bpy.context.collection).objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def make_flat_ring(name, r_in, r_out, z_val, center_xy=(0.0, 0.0), segs=128, theta0=0.0, theta1=math.pi * 2, mat=None):
    bm = bmesh.new()
    cx, cy = center_xy
    prev_in = None
    prev_out = None
    steps = segs
    for i in range(steps + 1):
        ang = theta0 + (theta1 - theta0) * (i / steps)
        ca, sa = math.cos(ang), math.sin(ang)
        v_in = bm.verts.new((cx + r_in * ca, cy + r_in * sa, z_val))
        v_out = bm.verts.new((cx + r_out * ca, cy + r_out * sa, z_val))
        if prev_in is not None:
            bm.faces.new((prev_in, prev_out, v_out, v_in))
        prev_in, prev_out = v_in, v_out
    return add_mesh_obj(name, bm, mat)


def make_grid_bar(name, p0, p1, thickness, mat):
    v0 = Vector(p0)
    v1 = Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-4:
        return None
    mid = (v0 + v1) * 0.5
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(thickness, thickness, length))
    rot = dv.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ rot, verts=bm.verts)
    return add_mesh_obj(name, bm, mat)


def export_decimated_links_json():
    """
    Exports the 7 rigid kinematic link groups from cobot_6axis_complete_master.blend
    into compact decimated triangle lists in Web Studio Local Pivot Coordinates:
      Rigid 180-deg Z alignment (front -Y_bl -> +Y_loc forward onto desk, -X_bl -> +X_loc right):
        X_loc = -X_bl
        Y_loc = TURRET_Y - Y_bl
        Z_loc = Z_bl
    """
    group_defs = [
        {
            "id": "base_static",
            "pivot_loc": (0.0, 0.0, 0.0),
            "ratio": 0.07,
            "prefixes": ("01_", "02_", "03_"),
        },
        {
            "id": "j1_shoulder",
            "pivot_loc": (0.0, 0.0, 0.0),
            "ratio": 0.07,
            "prefixes": ("04_", "08_Shoulder_Pod", "06_Shoulder_Belt_Cap", "10_Shoulder_60T", "REF_Y_4240"),
        },
        {
            "id": "j2_upper_arm",
            "pivot_loc": (0.0, 0.0, SH_Z),
            "ratio": 0.11,
            "prefixes": ("08_Upper_Arm", "12_Upper_Arm", "13_Upper_Arm"),
        },
        {
            "id": "j3_forearm_base",
            "pivot_loc": (0.0, 0.0, ELBOW_Z),
            "ratio": 0.13,
            "prefixes": ("14_Joint3", "15_Forearm"),
        },
        {
            "id": "j4_forearm_roll",
            "pivot_loc": (2.5, 0.0, J4_SPLIT_Z),
            "ratio": 0.14,
            "prefixes": ("16_Forearm", "17_Forearm"),
        },
        {
            "id": "j5_head_pod",
            "pivot_loc": (69.0, 0.0, WRIST_Z),
            "ratio": 0.14,
            "prefixes": ("18_Joint5", "19_Cobot_Head", "20_Joint6", "REF_8x8_LED"),
        },
        {
            "id": "j6_tool_flange",
            "pivot_loc": (69.0, 0.0, J6_Z),
            "ratio": 0.22,
            "prefixes": ("21_Joint6", "REF_AI_USB_Camera", "REF_AI_Camera_Lens"),
        },
    ]

    color_map = {
        "BaseCharcoal": "#2b3340",
        "CobotShellWhite": "#e9eef5",
        "AccentGearOrange": "#f97316",
        "LedMatrixBlack": "#0f172a",
        "LedMatrixGreen": "#22c55e",
        "AiCameraGlass": "#38bdf8",
        "MatStepperBlack": "#1e293b",
        "ChromeSteel32907": "#cbd5e1",
    }

    depsgraph = bpy.context.evaluated_depsgraph_get()
    out_groups = {}
    total_tris = 0

    for g in group_defs:
        px, py, pz = g["pivot_loc"]
        tris_out = []

        matched = [
            o for o in bpy.data.objects
            if o.type == 'MESH' and any(o.name.startswith(pref) for pref in g["prefixes"])
        ]

        for obj in matched:
            mat_name = obj.data.materials[0].name if obj.data.materials else "CobotShellWhite"
            hex_col = color_map.get(mat_name, "#e9eef5")

            # Duplicate temp mesh, decimate unless tiny (like LED dots)
            tmp_me = obj.data.copy()
            tmp_obj = bpy.data.objects.new("TMP_DEC", tmp_me)
            bpy.context.collection.objects.link(tmp_obj)
            tmp_obj.matrix_world = obj.matrix_world.copy()

            if len(tmp_me.polygons) > 80 and not obj.name.startswith("REF_LED_"):
                mod = tmp_obj.modifiers.new("Dec", 'DECIMATE')
                mod.ratio = g["ratio"]

            bpy.context.view_layer.update()
            eval_obj = tmp_obj.evaluated_get(depsgraph)
            eval_me = eval_obj.to_mesh()

            bm = bmesh.new()
            bm.from_mesh(eval_me)
            bmesh.ops.triangulate(bm, faces=bm.faces)

            mw = obj.matrix_world
            for f in bm.faces:
                pts_loc = []
                for v in f.verts:
                    wco = mw @ v.co
                    # Rigid 180-deg Z transform from Blender frame to Web Studio Local Frame
                    xl = -wco.x - px
                    yl = (TURRET_Y - wco.y) - py
                    zl = wco.z - pz
                    pts_loc.append([round(xl, 2), round(yl, 2), round(zl, 2)])
                # Check non-degenerate triangle
                v0 = Vector(pts_loc[0])
                v1 = Vector(pts_loc[1])
                v2 = Vector(pts_loc[2])
                n = (v1 - v0).cross(v2 - v0)
                if n.length > 1e-3:
                    nn = n.normalized()
                    tris_out.append([
                        pts_loc[0],
                        pts_loc[1],
                        pts_loc[2],
                        [round(nn.x, 3), round(nn.y, 3), round(nn.z, 3)],
                        hex_col,
                    ])

            bm.free()
            eval_obj.to_mesh_clear()
            bpy.data.objects.remove(tmp_obj, do_unlink=True)
            bpy.data.meshes.remove(tmp_me, do_unlink=True)

        out_groups[g["id"]] = tris_out
        total_tris += len(tris_out)
        print(f"  [LINK EXPORT] {g['id']}: {len(tris_out)} tris ({len(matched)} CAD objects)")

    out_json_path = os.path.join(ASSETS_DIR, "cobot_blender_links.json")
    payload = {
        "meta": {
            "source": "Blender 5.3 cobot_6axis_complete_master.blend",
            "totalTriangles": total_tris,
            "SH_Z": SH_Z,
            "L1": L1,
            "L2": L2,
            "headNeck": HEAD_NECK,
            "toolOffsetZ": TOOL_FLANGE_LEN,
            "forearmOffsetX": 2.5,
            "wristOffsetX": 66.5,
        },
        "links": out_groups,
    }
    with open(out_json_path, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, separators=(",", ":"))
    size_kb = os.path.getsize(out_json_path) / 1024.0
    print(f"  [OK] Exported {total_tris} Blender 3D triangles -> {out_json_path} ({size_kb:.1f} KB)")


def solve_drawing_pose(x_ws=0.0, y_ws=185.0, z_ws=0.0, pitch_deg=-90.0):
    """Exact 6-axis IK matching kinematics.js for posing the Blender master assembly."""
    d_lat = 69.0
    r_tcp = math.hypot(x_ws, y_ws)
    y_planar = math.sqrt(r_tcp * r_tcp - d_lat * d_lat)
    base_rad = math.atan2(x_ws, y_ws) - math.atan2(d_lat, y_planar)

    p_rad = math.radians(pitch_deg)
    dy_head = -HEAD_NECK * math.sin(p_rad) + TOOL_FLANGE_LEN * math.cos(p_rad)
    dz_head = HEAD_NECK * math.cos(p_rad) + TOOL_FLANGE_LEN * math.sin(p_rad)

    wy = y_planar - dy_head
    wz = z_ws - dz_head
    dz = wz - SH_Z
    d = math.hypot(wy, dz)
    gamma = math.atan2(dz, wy)
    beta = math.acos(max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2 * L1 * d))))
    sh_rad = gamma + beta
    elb_rad = -math.acos(max(-1.0, min(1.0, (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2))))
    fg_rad = sh_rad + elb_rad
    j5_rad = p_rad - fg_rad + math.pi * 0.5
    return base_rad, sh_rad, elb_rad, j5_rad


def setup_ortho_camera_and_lights(cam_loc, cam_target, up_axis, ortho_scale, res_x=1500, res_y=1050):
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y

    world = bpy.data.worlds.new("BlueprintWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.055, 0.082, 0.125, 1.0)
    bg.inputs[1].default_value = 1.0

    for o in list(bpy.data.objects):
        if o.type in {'CAMERA', 'LIGHT'}:
            bpy.data.objects.remove(o, do_unlink=True)

    cam_data = bpy.data.cameras.new("OrthoBlueprintCam")
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = ortho_scale
    cam_data.clip_start = 1.0
    cam_data.clip_end = 9000.0
    cam_obj = bpy.data.objects.new("OrthoBlueprintCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_loc)

    forward = (Vector(cam_target) - Vector(cam_loc)).normalized()
    up_v = Vector(up_axis).normalized()
    right_v = forward.cross(up_v).normalized()
    true_up = right_v.cross(forward).normalized()
    rot_mat = Matrix((right_v, true_up, -forward)).transposed()
    cam_obj.rotation_euler = rot_mat.to_euler()
    scene.camera = cam_obj

    lights = [
        ("OrthoKey", Vector(cam_loc) + right_v * 400 + true_up * 450, 3.2),
        ("OrthoFill", Vector(cam_loc) - right_v * 450 + true_up * 200, 1.8),
        ("OrthoRim", Vector(cam_target) - forward * 300 + true_up * 500, 1.5),
    ]
    for lname, lpos, energy in lights:
        ld = bpy.data.lights.new(name=lname, type='SUN')
        ld.energy = energy
        ld.angle = math.radians(12.0)
        lo = bpy.data.objects.new(name=lname, object_data=ld)
        bpy.context.collection.objects.link(lo)
        lo.location = lpos
        ldir = (Vector(cam_target) - lpos).normalized()
        lo.rotation_euler = ldir.to_track_quat('-Z', 'Y').to_euler()


def main():
    print(f"=== LOADING MASTER BLEND: {MASTER_BLEND} ===")
    bpy.ops.wm.open_mainfile(filepath=MASTER_BLEND)

    # 1. Export clean decimated 3D link meshes directly from unposed Blender master file!
    export_decimated_links_json()

    # Collect rigid link object groups in Blender World Coordinates:
    # Note: In Blender World Frame, J1 axis is at (0, TURRET_Y, Z), front workspace is -Y_bl!
    j1_prefixes = ("04_", "08_Shoulder_Pod", "06_Shoulder_Belt_Cap", "10_Shoulder_60T", "REF_Y_", "REF_32906X")
    j2_prefixes = ("08_Upper_Arm", "12_Upper_Arm", "13_Upper_Arm", "REF_J3_32907")
    j3_prefixes = ("14_Joint3", "15_Forearm")
    j4_prefixes = ("16_Forearm", "17_Forearm")
    j5_prefixes = ("18_Joint5", "19_Cobot_Head", "20_Joint6", "REF_8x8_LED", "REF_LED_")
    j6_prefixes = ("21_Joint6", "REF_AI_", "REF_8mm_Flange")

    def get_objs(prefs):
        return [o for o in bpy.data.objects if o.type == 'MESH' and any(o.name.startswith(p) for p in prefs)]

    g_j1 = get_objs(j1_prefixes)
    g_j2 = get_objs(j2_prefixes)
    g_j3 = get_objs(j3_prefixes)
    g_j4 = get_objs(j4_prefixes)
    g_j5 = get_objs(j5_prefixes)
    g_j6 = get_objs(j6_prefixes)
    all_moving = g_j1 + g_j2 + g_j3 + g_j4 + g_j5 + g_j6
    saved_world = {o: o.matrix_world.copy() for o in all_moving}

    # Create translucent ghost duplicate of Upright CAD Home Pose (for Side Profile comparison!)
    ghost_col = bpy.data.collections.new("UprightGhostCol")
    bpy.context.scene.collection.children.link(ghost_col)
    mat_ghost = make_mat("MatUprightGhost", (0.38, 0.72, 0.98, 1.0), metallic=0.1, roughness=0.3, alpha=0.20, emission=0.25)
    ghost_objs = []
    for o in [obj for obj in all_moving if not obj.name.startswith("REF_LED_")]:
        dup = o.copy()
        dup.data = o.data.copy()
        dup.data.materials.clear()
        dup.data.materials.append(mat_ghost)
        ghost_col.objects.link(dup)
        ghost_objs.append(dup)

    # 2. Build 3D Top-Down Desk Workspace Overlays (in Blender Frame around J1 = (0, TURRET_Y, 0), Front = -Y_bl!)
    top_overlay_col = bpy.data.collections.new("TopDownOverlayCol")
    bpy.context.scene.collection.children.link(top_overlay_col)

    mat_desk = make_mat("MatDeskPlane", (0.045, 0.068, 0.105, 1.0), metallic=0.0, roughness=0.85)
    mat_grid = make_mat("MatGridMinor", (0.12, 0.19, 0.28, 1.0), emission=0.35)
    mat_axis = make_mat("MatGridAxis", (0.22, 0.48, 0.72, 1.0), emission=0.7)
    mat_env_fill = make_mat("MatReachFill", (0.13, 0.77, 0.45, 1.0), alpha=0.14, emission=0.3)
    mat_env_edge = make_mat("MatReachEdge", (0.22, 0.78, 0.98, 1.0), emission=1.2)
    mat_dead_edge = make_mat("MatDeadZoneEdge", (0.98, 0.48, 0.18, 1.0), emission=1.1)
    mat_paper = make_mat("MatGcodePaper", (0.98, 0.82, 0.18, 1.0), alpha=0.18, emission=0.45)
    mat_paper_line = make_mat("MatGcodeStar", (0.22, 0.82, 0.98, 1.0), emission=1.8)

    # Desk floor slab at Z = -1.5mm
    bm_desk = bmesh.new()
    bmesh.ops.create_cube(bm_desk, size=1.0)
    bmesh.ops.scale(bm_desk, verts=bm_desk.verts, vec=(1100.0, 950.0, 2.0))
    bmesh.ops.translate(bm_desk, verts=bm_desk.verts, vec=(0.0, TURRET_Y - 140.0, -1.5))
    desk_obj = add_mesh_obj("DeskFloor", bm_desk, mat_desk, top_overlay_col)

    # 50mm Desk Grid Lines centered on J1 (0, TURRET_Y, 0)
    for gx in range(-400, 450, 50):
        m = mat_axis if gx == 0 else mat_grid
        thk = 1.6 if gx == 0 else 0.75
        bar = make_grid_bar(f"TopGridX_{gx}", (gx, TURRET_Y - 430.0, 0.2), (gx, TURRET_Y + 180.0, 0.2), thk, m)
        if bar:
            bpy.context.collection.objects.unlink(bar)
            top_overlay_col.objects.link(bar)
    for gy_ws in range(-150, 450, 50):
        yb = TURRET_Y - gy_ws
        m = mat_axis if gy_ws == 0 else mat_grid
        thk = 1.6 if gy_ws == 0 else 0.75
        bar = make_grid_bar(f"TopGridY_{gy_ws}", (-420.0, yb, 0.2), (420.0, yb, 0.2), thk, m)
        if bar:
            bpy.context.collection.objects.unlink(bar)
            top_overlay_col.objects.link(bar)

    # Reachable Workspace Annulus @ Pitch = -90 deg (R_min = 111mm shoulder-offset inner boundary, R_max = 381mm max horizontal reach, plus Z=0 desk reach R=287mm!)
    r_inner = math.hypot(69.0, 88.0)   # 111.8 mm inner boundary @ pitch=-90
    r_desk0 = math.hypot(69.0, 278.6)  # 287.0 mm max reach right on Z=0 desk!
    r_max_air = math.hypot(69.0, L1 + L2 + HEAD_NECK)  # 381.1 mm max elevated reach!

    for r_obj in [
        make_flat_ring("ReachDeskFill", r_inner, r_desk0, 0.4, (0.0, TURRET_Y), 140, math.pi, math.pi * 2, mat_env_fill),
        make_flat_ring("ReachDeskOuterArc", r_desk0 - 1.4, r_desk0 + 1.4, 0.7, (0.0, TURRET_Y), 140, math.pi, math.pi * 2, mat_env_edge),
        make_flat_ring("ReachAirOuterArc", r_max_air - 1.1, r_max_air + 1.1, 0.6, (0.0, TURRET_Y), 140, math.pi, math.pi * 2, mat_axis),
        make_flat_ring("ReachInnerOffsetCircle", 69.0 - 1.3, 69.0 + 1.3, 0.8, (0.0, TURRET_Y), 96, 0.0, math.pi * 2, mat_dead_edge),
    ]:
        bpy.context.collection.objects.unlink(r_obj)
        top_overlay_col.objects.link(r_obj)

    # 100 x 100 mm G-Code Drawing Paper placed cleanly in front of the 128mm base wall at (X_ws=0, Y_ws=225 -> Y_bl = TURRET_Y - 225 = -189.0)
    paper_y_ws = 225.0
    paper_cy = TURRET_Y - paper_y_ws
    bm_pap = bmesh.new()
    bmesh.ops.create_cube(bm_pap, size=1.0)
    bmesh.ops.scale(bm_pap, verts=bm_pap.verts, vec=(100.0, 100.0, 0.5))
    bmesh.ops.translate(bm_pap, verts=bm_pap.verts, vec=(0.0, paper_cy, 0.5))
    add_mesh_obj("GcodePaperSheet", bm_pap, mat_paper, top_overlay_col)

    # 5-Point Star G-Code Toolpath drawn on the 100x100mm sheet!
    star_pts = []
    for i in range(11):
        ang = -math.pi * 0.5 + i * (math.pi / 5.0)
        rad = 40.0 if i % 2 == 0 else 16.5
        sx = -rad * math.cos(ang)
        sy = paper_cy - rad * math.sin(ang)
        star_pts.append((sx, sy, 1.1))
    for i in range(len(star_pts) - 1):
        sb = make_grid_bar(f"StarSeg_{i}", star_pts[i], star_pts[i + 1], 1.9, mat_paper_line)
        if sb:
            bpy.context.collection.objects.unlink(sb)
            top_overlay_col.objects.link(sb)

    # 3. Pose the 6-Axis Cobot onto (X_ws = 0, Y_ws = 225, Z_ws = 0, Pitch = -90 deg, J6 = 180 deg)!
    #    - At Y_ws = 225mm, J5 wrist is at Y_ws = 136mm -> completely clear in front of the 128mm Dual-Creality base wall!
    #    - J6 = 180 deg rotates the AI USB Camera to the TOP/FRONT of the tool flange so it looks straight down at the pen/paper!
    base_rad, sh_rad, elb_rad, j5_rad = solve_drawing_pose(0.0, paper_y_ws, 0.0, -90.0)
    rx_j2 = (math.pi * 0.5) - sh_rad
    rx_j3 = -elb_rad
    rx_j5 = -j5_rad
    head_x_bl = -69.0

    m_j1 = Matrix.Translation((0.0, TURRET_Y, 0.0)) @ Matrix.Rotation(-base_rad, 4, 'Z') @ Matrix.Translation((0.0, -TURRET_Y, 0.0))
    m_j2 = Matrix.Translation((0.0, TURRET_Y, SH_Z)) @ Matrix.Rotation(rx_j2, 4, 'X') @ Matrix.Translation((0.0, -TURRET_Y, -SH_Z))
    m_j3 = Matrix.Translation((0.0, TURRET_Y, ELBOW_Z)) @ Matrix.Rotation(rx_j3, 4, 'X') @ Matrix.Translation((0.0, -TURRET_Y, -ELBOW_Z))
    m_j5 = Matrix.Translation((0.0, TURRET_Y, WRIST_Z)) @ Matrix.Rotation(rx_j5, 4, 'X') @ Matrix.Translation((0.0, -TURRET_Y, -WRIST_Z))
    m_j6 = Matrix.Translation((head_x_bl, TURRET_Y, J6_Z)) @ Matrix.Rotation(math.pi, 4, 'Y') @ Matrix.Translation((-head_x_bl, -TURRET_Y, -J6_Z))

    for o in g_j1:
        o.matrix_world = m_j1 @ saved_world[o]
    for o in g_j2:
        o.matrix_world = (m_j1 @ m_j2) @ saved_world[o]
    for o in g_j3 + g_j4:
        o.matrix_world = (m_j1 @ m_j2 @ m_j3) @ saved_world[o]
    for o in g_j5:
        o.matrix_world = (m_j1 @ m_j2 @ m_j3 @ m_j5) @ saved_world[o]
    for o in g_j6:
        o.matrix_world = (m_j1 @ m_j2 @ m_j3 @ m_j5 @ m_j6) @ saved_world[o]

    # Hide Upright Ghost for Top-Down Workspace Render
    ghost_col.hide_render = True
    top_img_art = os.path.join(ARTIFACT_DIR, "cad_blender_topdown_workspace.png")
    top_img_doc = os.path.join(DOCS_DIR, "cad_blender_topdown_workspace.png")
    # Camera above desk looking straight down (-Z), with -Y_bl (front workspace!) pointing UP on screen!
    setup_ortho_camera_and_lights(
        cam_loc=(0.0, TURRET_Y - 125.0, 1200.0),
        cam_target=(0.0, TURRET_Y - 125.0, 0.0),
        up_axis=(0.0, -1.0, 0.0),
        ortho_scale=820.0,
        res_x=1500,
        res_y=1080,
    )
    bpy.context.scene.render.filepath = top_img_art
    bpy.ops.render.render(write_still=True)
    bpy.context.scene.render.filepath = top_img_doc
    bpy.ops.render.render(write_still=True)
    print(f"  [OK] Rendered Blender Orthographic Top-Down Workspace: {top_img_art}")

    # 4. Render Blender Orthographic Side-Elevation Profile!
    #    Set J1 = 0 deg (pure sagittal elevation plane) while keeping J2/J3/J5 in Desk Drawing Pose (touching Z=0mm!)
    #    AND show the translucent Upright CAD Home Ghost (Z=654.9mm) + 50mm Elevation Grid behind it!
    top_overlay_col.hide_render = True
    ghost_col.hide_render = False

    for o in g_j1:
        o.matrix_world = saved_world[o]
    for o in g_j2:
        o.matrix_world = m_j2 @ saved_world[o]
    for o in g_j3 + g_j4:
        o.matrix_world = (m_j2 @ m_j3) @ saved_world[o]
    for o in g_j5:
        o.matrix_world = (m_j2 @ m_j3 @ m_j5) @ saved_world[o]
    for o in g_j6:
        o.matrix_world = (m_j2 @ m_j3 @ m_j5 @ m_j6) @ saved_world[o]

    side_col = bpy.data.collections.new("SideProfileOverlayCol")
    bpy.context.scene.collection.children.link(side_col)

    # Side elevation vertical grid plane at X_bl = +115 mm (behind robot when viewing from -X_bl left side!)
    gx_plane = 115.0
    # Desk baseline bar at Z = 0
    desk_line = make_grid_bar("SideDeskZ0", (gx_plane, TURRET_Y + 180.0, 0.0), (gx_plane, TURRET_Y - 440.0, 0.0), 2.8, mat_dead_edge)
    bpy.context.collection.objects.unlink(desk_line)
    side_col.objects.link(desk_line)

    # Key CAD elevation datum bars: Z = 163.5 (Waist Flange), Z = 280.11 (SH_Z J2 Axle), Z = 435.11 (ELBOW_Z), Z = 577.11 (WRIST_Z), Z = 654.91 (J6_Z)
    for hz in range(50, 700, 50):
        b = make_grid_bar(f"SideGridZ_{hz}", (gx_plane + 2.0, TURRET_Y + 160.0, hz), (gx_plane + 2.0, TURRET_Y - 420.0, hz), 0.75, mat_grid)
        if b:
            bpy.context.collection.objects.unlink(b)
            side_col.objects.link(b)
    for datum_z in (SH_Z, ELBOW_Z, WRIST_Z, J6_Z):
        db = make_grid_bar(f"SideDatum_{int(datum_z)}", (gx_plane + 1.0, TURRET_Y + 160.0, datum_z), (gx_plane + 1.0, TURRET_Y - 420.0, datum_z), 1.4, mat_env_edge)
        if db:
            bpy.context.collection.objects.unlink(db)
            side_col.objects.link(db)
    for r_mm in range(-150, 450, 50):
        yb = TURRET_Y - r_mm
        m = mat_axis if r_mm == 0 else mat_grid
        thk = 1.6 if r_mm == 0 else 0.75
        vb = make_grid_bar(f"SideGridR_{r_mm}", (gx_plane + 2.0, yb, 0.0), (gx_plane + 2.0, yb, 690.0), thk, m)
        if vb:
            bpy.context.collection.objects.unlink(vb)
            side_col.objects.link(vb)

    # View from Left (-X_bl = -1200) looking toward +X_bl so J1 is on the left and forward reach (-Y_bl) extends to the RIGHT!
    side_img_art = os.path.join(ARTIFACT_DIR, "cad_blender_side_profile.png")
    side_img_doc = os.path.join(DOCS_DIR, "cad_blender_side_profile.png")
    setup_ortho_camera_and_lights(
        cam_loc=(-1200.0, TURRET_Y - 135.0, 345.0),
        cam_target=(0.0, TURRET_Y - 135.0, 345.0),
        up_axis=(0.0, 0.0, 1.0),
        ortho_scale=1060.0,
        res_x=1500,
        res_y=1080,
    )
    bpy.context.scene.render.filepath = side_img_art
    bpy.ops.render.render(write_still=True)
    bpy.context.scene.render.filepath = side_img_doc
    bpy.ops.render.render(write_still=True)
    print(f"  [OK] Rendered Blender Orthographic Side-Elevation Profile: {side_img_art}")


if __name__ == "__main__":
    main()
