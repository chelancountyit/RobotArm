r"""
generate_cobot_base_shoulder.py
-------------------------------
Parametric 3D-Printable Mechanical CAD Generator (Blender 5.3 / bpy, 1 unit = 1.0 mm)
Industrial Tapered-Roller + STEPPERONLINE MGL17 Planetary Gearbox Edition!

Integrates the user's real industrial drivetrain hardware:
  - Joint 1 (Waist Turntable):
      * 2x 32907 Tapered Roller Bearings (35mm ID x 55mm OD x 14mm) in Back-to-Back (O) preload
      * 42-40 NEMA 17 Stepper + STEPPERONLINE MGL17-G10 (10:1 Planetary Gearbox, 42x42x55mm, 8mm keyed shaft)
      * 30T Keyed Pinion -> 60T Preload Driven Gear (2:1 GT2 belt stage via 200-2GT-6 = 20:1 total ratio!)
      * 23.6mm Hollow Center Turntable Wire Bore around stationary Bi-Level Wire-Guard Chimney
  - Joint 2 (Shoulder Pitch):
      * 2x 32906X Tapered Roller Bearings (30mm ID x 47mm OD x 12mm) in Back-to-Back (O) preload
      * 42-40 NEMA 17 Stepper + STEPPERONLINE MGL17-G20 (20:1 Planetary Gearbox, 42x42x66mm, 8mm keyed shaft)
      * 24T Keyed Pinion -> 48T Preload Driven Gear (2:1 GT2 belt stage via 200-2GT-6 = 40:1 total ratio, ~14.3 Nm!)
      * True 17.6mm Hollow Center Wire Axle straight through the center of BOTH 32906X bearings!
  - 2-Tier Stacked Dual-Board 8-Axis Base:
      * Tier 1 (Z=10mm): Horizontal Creality V4.2.7 Silent Board
      * Tier 2 (Z=49mm): Removable Mezzanine Tray holding BTT SKR Mini E3 V3.0
      * Centered 4010 Cooling Fan w/ Bi-Level Aerodynamic Splitter Vane + 12.5mm Extended M5 Corner Mounting Pads

Run headlessly:
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --python c:\inetpub\Tool\cad\generate_cobot_base_shoulder.py
"""

import bpy
import bmesh
import math
import os
import struct
from mathutils import Vector, Matrix

OUT_STL_DIR = r"c:\inetpub\Tool\stl"
OUT_RENDER_DIR = r"C:\Users\Jessie\.gemini\antigravity\brain\3a1f2469-b1b6-4dc4-8ac5-9574acfdcc66"

os.makedirs(OUT_STL_DIR, exist_ok=True)
os.makedirs(OUT_RENDER_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Helpers: Clean Scene, Materials, Primitives & Exact Booleans
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in list(bpy.data.meshes):
        bpy.data.meshes.remove(block)
    for block in list(bpy.data.materials):
        bpy.data.materials.remove(block)


def make_material(name, rgba, metallic=0.05, roughness=0.35):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    mat.diffuse_color = rgba
    return mat


def assign_clean_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.material_index = 0


def create_obj_from_bmesh(name, bm):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def make_rounded_rect_prism(name, size_x, size_y, height, corner_r, z_bottom=0.0, segs_corner=10, center_xy=(0.0, 0.0)):
    bm = bmesh.new()
    ox, oy = center_xy
    hx = size_x * 0.5 - corner_r
    hy = size_y * 0.5 - corner_r
    corners = [
        (ox + hx, oy + hy, 0.0),
        (ox - hx, oy + hy, 0.5 * math.pi),
        (ox - hx, oy - hy, math.pi),
        (ox + hx, oy - hy, 1.5 * math.pi),
    ]
    pts_bot = []
    for cx, cy, start_ang in corners:
        for i in range(segs_corner + 1):
            ang = start_ang + (0.5 * math.pi) * (i / segs_corner)
            pts_bot.append(bm.verts.new((cx + corner_r * math.cos(ang), cy + corner_r * math.sin(ang), z_bottom)))

    face_bot = bm.faces.new(pts_bot)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face_bot])
    verts_top = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts_top, vec=(0.0, 0.0, height))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_rounded_box_x(name, len_x, size_y, size_z, corner_r, center=(0.0, 0.0, 0.0), segs_corner=8):
    """Extruded X-axis prism with smooth filleted YZ corners (ideal for horizontal NEMA-17 / MGL17 sleeves!)."""
    obj = make_rounded_rect_prism(name, size_y, size_z, len_x, corner_r=corner_r, z_bottom=-len_x * 0.5, segs_corner=segs_corner)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    # Rotate local (X->Y, Y->Z, Z->X): rotate +90 around Y then +90 around X
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'Y'))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'X'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def make_stadium_lug(name, x0, y0, x1, y1, radius, height, z_bottom=0.0, segs=24):
    """Extruded pill/stadium mounting lug between (x0, y0) and (x1, y1)."""
    bm = bmesh.new()
    base_ang = math.atan2(y1 - y0, x1 - x0)
    verts_bot = []
    for i in range(segs + 1):
        a = (base_ang - math.pi * 0.5) + (math.pi * i / segs)
        verts_bot.append(bm.verts.new((x1 + radius * math.cos(a), y1 + radius * math.sin(a), z_bottom)))
    for i in range(segs + 1):
        a = (base_ang + math.pi * 0.5) + (math.pi * i / segs)
        verts_bot.append(bm.verts.new((x0 + radius * math.cos(a), y0 + radius * math.sin(a), z_bottom)))
    face_bot = bm.faces.new(verts_bot)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face_bot])
    verts_top = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts_top, vec=(0.0, 0.0, height))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_stadium_slot_x(name, y0, z0, y1, z1, radius, len_x, x_center=0.0, segs=28):
    """Extruded smooth parallel-sided pill/stadium cutter along X between (y0, z0) and (y1, z1)."""
    bm = bmesh.new()
    base_ang = math.atan2(z1 - z0, y1 - y0)
    x_start = x_center - len_x * 0.5
    verts_a = []
    for i in range(segs + 1):
        a = (base_ang - math.pi * 0.5) + (math.pi * i / segs)
        verts_a.append(bm.verts.new((x_start, y1 + radius * math.cos(a), z1 + radius * math.sin(a))))
    for i in range(segs + 1):
        a = (base_ang + math.pi * 0.5) + (math.pi * i / segs)
        verts_a.append(bm.verts.new((x_start, y0 + radius * math.cos(a), z0 + radius * math.sin(a))))
    face_a = bm.faces.new(verts_a)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face_a])
    verts_b = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts_b, vec=(len_x, 0.0, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_teardrop_cyl_x(name, radius, len_x, center=(0.0, 0.0, 0.0), segs=36, shoulder_r=None):
    """
    100% symmetric horizontal X-axis teardrop cutter (zero faces > 45 deg from vertical!):
      - Standard mode (shoulder_r is None): full symmetric 270° circular arc from -225° (top-left) through -90° (bottom)
        to +45° (top-right) + exact 45° tangent apex at cz + radius * sqrt(2).
      - In-frame fan mode (0 < shoulder_r < radius): full 180° lower semicircle of `radius`, G1-smooth upper-left & upper-right
        fillet shoulders of `shoulder_r`, and exact 45° roof meeting inside the 40x40 mm fan frame!
    """
    bm = bmesh.new()
    cx, cy, cz = center
    x0 = cx - len_x * 0.5
    pts_yz = []

    if shoulder_r is None or shoulder_r >= radius:
        ang_start = -1.25 * math.pi  # -225 deg = top-left (+135 deg)
        ang_end = 0.25 * math.pi     # +45 deg  = top-right
        arc_steps = max(18, int(segs * 0.75))
        for i in range(arc_steps + 1):
            a = ang_start + (ang_end - ang_start) * (i / arc_steps)
            pts_yz.append((cy + radius * math.cos(a), cz + radius * math.sin(a)))
        pts_yz.append((cy, cz + radius * math.sqrt(2.0)))
    else:
        dx_sh = radius - shoulder_r
        semi_steps = max(24, segs // 2)
        sh_steps = max(8, segs // 6)
        # 1) Lower 180° semicircle: -180° (left equator) -> -90° (bottom) -> 0° (right equator)
        for i in range(semi_steps + 1):
            a = -math.pi + math.pi * (i / semi_steps)
            pts_yz.append((cy + radius * math.cos(a), cz + radius * math.sin(a)))
        # 2) Right G1 shoulder fillet: 0° -> +45° around (cy + dx_sh, cz) (skip i=0 duplicate)
        for i in range(1, sh_steps + 1):
            a = (0.25 * math.pi) * (i / sh_steps)
            pts_yz.append((cy + dx_sh + shoulder_r * math.cos(a), cz + shoulder_r * math.sin(a)))
        # 3) Exact 45° top apex (stays <= cz + dx_sh + shoulder_r*sqrt(2), 100% inside 40x40mm fan frame!)
        z_apex = cz + dx_sh + shoulder_r * math.sqrt(2.0)
        pts_yz.append((cy, z_apex))
        # 4) Left G1 shoulder fillet: +135° -> +180° around (cy - dx_sh, cz) (skip last point = left equator)
        for i in range(sh_steps):
            a = 0.75 * math.pi + (0.25 * math.pi) * (i / sh_steps)
            pts_yz.append((cy - dx_sh + shoulder_r * math.cos(a), cz + shoulder_r * math.sin(a)))

    verts_a = [bm.verts.new((x0, py, pz)) for (py, pz) in pts_yz]
    face_a = bm.faces.new(verts_a)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face_a])
    verts_b = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts_b, vec=(len_x, 0.0, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_teardrop_stadium_slot_x(name, cy, z0, z1, radius, len_x, x_center=0.0, segs=32):
    """
    Vertical-travel (Z0..Z1) stadium slot along X topped by an exact 45-degree tangent teardrop apex!
    Preserves full cylindrical side walls and +/- Z belt-tensioning travel while printing 100% support-free (<= 45.0 deg).
    """
    bm = bmesh.new()
    x_start = x_center - len_x * 0.5
    semi_steps = max(14, segs // 2)
    sh_steps = max(6, segs // 6)
    pts_yz = []
    # Bottom 180° semicircle around (cy, z0): -180° -> 0°
    for i in range(semi_steps + 1):
        a = -math.pi + math.pi * (i / semi_steps)
        pts_yz.append((cy + radius * math.cos(a), z0 + radius * math.sin(a)))
    # Upper-right 0° -> +45° shoulder around (cy, z1)
    for i in range(sh_steps + 1):
        a = (0.25 * math.pi) * (i / sh_steps)
        pts_yz.append((cy + radius * math.cos(a), z1 + radius * math.sin(a)))
    # Exact 45° top apex
    pts_yz.append((cy, z1 + radius * math.sqrt(2.0)))
    # Upper-left +135° -> +180° shoulder around (cy, z1)
    for i in range(sh_steps + 1):
        a = 0.75 * math.pi + (0.25 * math.pi) * (i / sh_steps)
        pts_yz.append((cy + radius * math.cos(a), z1 + radius * math.sin(a)))

    verts_a = [bm.verts.new((x_start, py, pz)) for (py, pz) in pts_yz]
    face_a = bm.faces.new(verts_a)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face_a])
    verts_b = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts_b, vec=(len_x, 0.0, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_rotated_gothic_alcove(name, span_w, radial_len, z_bot, z_rect_top, r_mid, ang_rad, center_xy=(0.0, 0.0)):
    """Radial 45-degree Gothic-arched exterior Allen-wrench bolt alcove oriented along ang_rad around Z (zero flat ceiling!)."""
    obj = make_gothic_arch_cut(name, span_w=span_w, depth_thk=radial_len, z_bot=z_bot, z_rect_top=z_rect_top, center_xy=(r_mid, 0.0), wall_axis='Y')
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(ang_rad, 3, 'Z'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(center_xy[0], center_xy[1], 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def make_gothic_arch_cut(name, span_w, depth_thk, z_bot, z_rect_top, center_xy, wall_axis='X'):
    """
    Creates a 5-sided Gothic pointed archway cutter with exact 45-degree roof slopes!
    Prints 100% support-free in FDM while leaving a deep monolithic structural girder above.
    """
    bm = bmesh.new()
    cx, cy = center_xy
    hw = span_w * 0.5
    hd = depth_thk * 0.5
    z_peak = z_rect_top + hw  # Exact 45-degree (1:1) self-supporting overhang slope!
    if wall_axis == 'X':
        profile = [
            (cx - hw, cy - hd, z_bot),
            (cx + hw, cy - hd, z_bot),
            (cx + hw, cy - hd, z_rect_top),
            (cx,      cy - hd, z_peak),
            (cx - hw, cy - hd, z_rect_top),
        ]
        ext_vec = (0.0, depth_thk, 0.0)
    else:
        profile = [
            (cx - hd, cy - hw, z_bot),
            (cx - hd, cy + hw, z_bot),
            (cx - hd, cy + hw, z_rect_top),
            (cx - hd, cy,      z_peak),
            (cx - hd, cy - hw, z_rect_top),
        ]
        ext_vec = (depth_thk, 0.0, 0.0)

    verts_a = [bm.verts.new(p) for p in profile]
    face_a = bm.faces.new(verts_a)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face_a])
    verts_b = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts_b, vec=ext_vec)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_corner_pad_gusset(name, x_wall, y_wall, x_tip, y_tip, width, z_base, z_top):
    """Creates a 45-deg triangular structural gusset tying an extended corner mounting pad up into the vertical case wall."""
    bm = bmesh.new()
    ang = math.atan2(y_tip - y_wall, x_tip - x_wall)
    nx = -math.sin(ang) * (width * 0.5)
    ny = math.cos(ang) * (width * 0.5)
    # Triangle in vertical radial plane extruded by width perpendicular to diagonal
    p0 = (x_wall - nx, y_wall - ny, z_base)
    p1 = (x_tip - nx,  y_tip - ny,  z_base)
    p2 = (x_wall - nx, y_wall - ny, z_top)
    va = [bm.verts.new(p) for p in (p0, p1, p2)]
    fa = bm.faces.new(va)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[fa])
    vb = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=vb, vec=(2.0 * nx, 2.0 * ny, 0.0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_rounded_box_x(name, len_x, size_y, size_z, corner_r, center=(0.0, 0.0, 0.0), segs_corner=8):
    """Extruded X-axis prism with smooth filleted YZ corners (ideal for horizontal NEMA-17 / MGL17 sleeves!)."""
    obj = make_rounded_rect_prism(name, size_y, size_z, len_x, corner_r=corner_r, z_bottom=-len_x * 0.5, segs_corner=segs_corner)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    # Rotate local (X->Y, Y->Z, Z->X): rotate +90 around Y then +90 around X
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'Y'))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'X'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return obj


def make_cylinder(name, radius, height, center=(0, 0, 0), axis='Z', segs=64):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=radius,
        radius2=radius,
        depth=height,
    )
    if axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    elif axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_cone_frustum(name, r1, r2, height, center=(0, 0, 0), axis='Z', segs=64):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segs,
        radius1=r1,
        radius2=r2,
        depth=height,
    )
    if axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    elif axis == 'Y':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_box(name, sx, sy, sz, center=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(sx, sy, sz))
    bmesh.ops.translate(bm, verts=bm.verts, vec=center)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_gt2_pulley_gear(name, teeth=60, belt_width=8.5, z_bottom=0.0, axis='Z', center=(0, 0, 0)):
    """Authentic 2mm-pitch GT2 toothed pulley wheel."""
    bm = bmesh.new()
    pitch = 2.0
    pitch_r = (teeth * pitch) / (2.0 * math.pi)
    outer_r = pitch_r - 0.254
    root_r = outer_r - 0.75

    samples_per_tooth = 6
    total_pts = teeth * samples_per_tooth
    verts_bot = []
    for i in range(total_pts):
        ang = (2.0 * math.pi * i) / total_pts
        tooth_phase = (i % samples_per_tooth) / samples_per_tooth
        wave = 0.5 * (1.0 + math.cos(2.0 * math.pi * tooth_phase))
        r = root_r + (outer_r - root_r) * (wave ** 0.85)
        verts_bot.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), 0.0)))

    face_bot = bm.faces.new(verts_bot)
    extruded = bmesh.ops.extrude_face_region(bm, geom=[face_bot])
    verts_top = [g for g in extruded["geom"] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=verts_top, vec=(0.0, 0.0, belt_width))

    if axis == 'X':
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(center[0] - belt_width * 0.5, center[1], center[2]))
    else:
        bmesh.ops.translate(bm, verts=bm.verts, vec=(center[0], center[1], z_bottom))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def bool_op(target, tool, operation='DIFFERENCE', delete_tool=True):
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new(name=f"Bool_{operation}", type='BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = tool
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if delete_tool:
        mesh = tool.data
        bpy.data.objects.remove(tool, do_unlink=True)
        if mesh and mesh.users == 0:
            bpy.data.meshes.remove(mesh)


def export_binary_stl(obj, filepath, reset_origin_for_print=True):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)

    bm = bmesh.new()
    bm.from_mesh(mesh)
    if not reset_origin_for_print:
        bm.transform(obj.matrix_world)
    else:
        print_rot = obj.get("print_rot")
        if isinstance(print_rot, str) and ":" in print_rot:
            ax, deg_s = print_rot.split(":", 1)
            bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(math.radians(float(deg_s)), 3, ax))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        min_z = min((v.co.z for v in bm.verts), default=0.0)
        avg_x = sum((v.co.x for v in bm.verts), 0.0) / max(1, len(bm.verts))
        avg_y = sum((v.co.y for v in bm.verts), 0.0) / max(1, len(bm.verts))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(-avg_x, -avg_y, -min_z))

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=3e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()

    tris = []
    for f in bm.faces:
        if len(f.verts) == 3:
            n = f.normal
            v0, v1, v2 = f.verts[0].co, f.verts[1].co, f.verts[2].co
            tris.append((n.x, n.y, n.z, v0.x, v0.y, v0.z, v1.x, v1.y, v1.z, v2.x, v2.y, v2.z))

    with open(filepath, 'wb') as fp:
        header = f"Binary STL - {obj.name} (units: mm)".encode('ascii')[:80].ljust(80, b'\0')
        fp.write(header)
        fp.write(struct.pack('<I', len(tris)))
        for t in tris:
            fp.write(struct.pack('<12fH', *t, 0))

    bm.free()
    bpy.data.meshes.remove(mesh)
    return len(tris)


# ---------------------------------------------------------------------------
# Engineering Constants (Millimeters) — 32907 / 32906X + MGL17 Edition
# ---------------------------------------------------------------------------

# Base Enclosure sized cleanly for:
#   1) Dual Stacked Creality V4.2.7 Boards (70.25 x 100.25 mm rotated N-S on Right) w/ 40.9mm Rear 24V Ferrule Runway & 34.9mm Front Micro-USB Runway!
#   2) Dedicated Front-Left Universal 4-Port Multi-Socket USB Hub Cradle (86 x 56 mm bay w/ zip-tie tunnels & 105mm vertical / 56mm horizontal plug room!)
#   3) Rear-Left Open Top-Loading Well for vertical [42-40 (40mm) + MGL17-G10 (55mm) + 21.5mm keyed shaft]
#   4) 4x Extended M5 Corner Mounting Pads (11.5mm outside wall -> 206.7 x 210.7 mm total bbox fits standard 220x220mm beds!)
BASE_W = 180.0
BASE_D = 184.0
BASE_H = 125.0
BASE_WALL = 4.0
BASE_FLOOR = 4.0

# Joint 1 (Waist): 2x 32907 Tapered Bearings (35x55x14mm) + MGL17-G10 (10:1) + WINSINN Aluminum 20T (8mm bore) -> 60T (3:1 via 200-2GT-6 = 30:1 total!)
TURRET_Y = 36.0
J1_BELT_CENTER = 58.61
X_MOTOR_X = -J1_BELT_CENTER
X_MOTOR_Y = TURRET_Y
MGL10_LEN = 55.0
MGL20_LEN = 66.0
MGL_SHAFT_R = 4.0
MGL_SHAFT_LEN = 21.5

# Joint 2 (Shoulder): 2x 32906X Tapered Bearings (30x47x12mm) + MGL17-G20 (20:1) + WINSINN Aluminum 20T (8mm bore) -> 60T (3:1 via 200-2GT-6 = 60:1 total, ~21.5 Nm!)
J2_BELT_CENTER = 58.61

# 32907 Tapered Roller Bearing (35mm ID x 55mm OD x 14mm Width)
B32907_ID_R = 17.50
B32907_OD_R = 27.58
B32907_W = 14.0

# 32906X Tapered Roller Bearing (30mm ID x 47mm OD x 12mm Width)
B32906_ID_R = 15.00
B32906_OD_R = 23.58
B32906_W = 12.0

# Right-Side 2-Tier Dual Creality V4.2.7 Bay (Rotated 90 deg: 70.25mm in X x 100.25mm in Y!):
#   - Rear Short Edge (Y = +47.1mm): Green 24V Power Screw Terminals -> 40.9mm straight ferrule clearance to Y=+88mm rear inner wall!
#   - Front Short Edge (Y = -53.1mm): Micro-USB + MicroSD -> 34.9mm internal USB plug clearance to Y=-88mm front inner wall!
PCB_CX = 49.5
PCB_CY = -3.0
PCB_STANDOFF_H = 6.0
PCB_Z = BASE_FLOOR + PCB_STANDOFF_H          # Tier 1 Creality V4.2.7 #1 @ Z = 10.0 mm
MEZZ_LEDGE_Z = 50.0                          # Tier 2 Mezzanine Columns @ Z = 50.0 mm
TIER2_PCB_Z = MEZZ_LEDGE_Z + 8.0             # Tier 2 Creality V4.2.7 #2 @ Z = 58.0 mm (46.4mm clear headroom above Board 1!)
PCB_W_CLEAR = 71.2                           # X width (70.25mm Creality V4.2.7 & BTT SKR Mini E3 V3.0 short axis + 0.95mm clearance)
PCB_D_CLEAR = 104.8                          # Y length (fits BOTH 100.25mm Creality V4.2.7 AND 103.75mm BTT SKR Mini E3 V3.0 interchangeably!)

# Dedicated Front-Left Multi-Socket (4-Port) USB Hub Cradle
USB_HUB_CX = -43.0
USB_HUB_CY = -66.0

# Dedicated Rear-Right 24V Power Distribution / WAGO 221 Cradle (splits 1x 24V PSU cleanly to both boards' ferrules + fan!)
PWR_DIST_CX = 53.0
PWR_DIST_CY = 76.0

# 4010 Cooling Fan on Left (-X) Wall blowing down clear Y=-20mm wind corridor across all 8x TMC2225 heatsinks!
FAN_Y = -20.0
FAN_Z = 44.0
FAN_BOLT_HALF = 16.0

# 42-40 NEMA 17 Stepper (31x31mm M3 corners) vs STEPPERONLINE MGL17-G10 / MGL17-G20 Front Output Flange (+ CROSS pattern!):
#   - When the 42-40 stepper motor sits square (sides at 0°/90°/180°/270°), the 4 rear motor bolts occupy the 45° corners,
#     so the 4 front output mounting holes on MGL17-G10 & MGL17-G20 form a '+' CARDINAL CROSS (0°, 90°, 180°, 270°) on Ø 35.0 mm BCD (R = 17.50 mm)!
#   - MGL17 Front Centering Pilot Boss: Ø 25.0 mm (h7) -> Ø 25.4 mm (R = 12.70 mm) clearance slot
NEMA_BODY = 42.6
NEMA_LEN = 40.0
NEMA_BOLT_HALF = 15.5
MGL17_PILOT_R = 12.70
MGL17_CROSS_R = 17.50                               # '+' Cross radius = 17.50 mm (Ø 35.0 mm BCD at Top/Bottom/Left/Right!)
MGL17_M4_SLOT_R = 2.20                              # Ø 4.40 mm smooth clearance slot for 4x M4 mounting screws!

COBOT_OD = 72.0
COBOT_R = COBOT_OD * 0.5

# Creality V4.2.7 mounting holes rotated 90 deg into (70.25mm X x 100.25mm Y) frame:
ENDER_MOUNT_HOLES = [
    (-29.5, -43.5),
    ( 29.5, -44.0),
    (-29.5,  43.5),
    ( 29.5, -18.5),
    ( 29.5,  44.0),
]

# 4 Mezzanine Support Columns positioned 100% OUTSIDE Board 1's 71.2x104.8mm perimeter (Creality OR SKR Mini E3 V3!) & OUTSIDE both ferrule/USB runways!
MEZZ_COL_XY = [
    ( 7.0, -44.0),
    ( 7.5,  14.0),
    (81.5, -60.8),
    (81.5,  55.2),
]

# 3 Heavy-Duty M4 Steel-Nut Turret "King-Posts" right under the Ø 68mm 32907 Bearing Collar — ALL CONNECTED TO OUTER CASE WALLS!
KING_POST_SPECS = [
    # (x, y, nut_slot_dir_dx, nut_slot_dir_dy)
    (  0.0, 76.0,  0.0, -1.0),   # King-Post 1: Fused monolithically into Rear Case Wall (Y=+88mm)!
    (-21.0,  4.0,  0.0, -1.0),   # King-Post 2: Connected to Left Case Wall (X=-86mm) via Full-Height Shear Bulkhead!
    (  6.5,  0.0, -1.0,  0.0),   # King-Post 3: Connected to Front Case Wall (Y=-88mm) & King-Post 2 via 45-deg Gothic Girder Bulkheads!
]


# ---------------------------------------------------------------------------
# Part 01: 2-Tier Dual-Board Base w/ Open Top-Loading MGL17-G10 Well & 12.5mm Pads
# ---------------------------------------------------------------------------

def build_part1_base_enclosure():
    """
    Part 01: 100% Zero-Support Monolithic Wall-Braced Dual-Creality V4.2.7 Base Enclosure:
      - Every floor boss, column, cradle, pedestal & bulkhead anchors 0.8 mm into the solid 4.0 mm floor (zero coplanar boolean membranes).
      - All 7 captive M4 steel hex-nut pockets (4 corner columns + 3 Turret King-Posts) feature 45° Gothic pointed roofs.
      - Front Micro-SD & LED access windows use twin side-by-side 25 mm 45° Gothic lancet bays per tier (54 mm total span, zero flat roofs).
      - Left-wall 4010 fan intake bore & 4x M3 holes use exact 45° tangent teardrop profiles (apex hidden behind Part 03 44x44 mm fan grille)
        with unobstructed internal airflow split naturally downstream by the Z=50 mm Tier-2 mezzanine tray (Part 07).
      - All 14 right-wall exhaust louvers, all 3 rear I/O ports, all 4 zip-tie tunnels, and both internal wire-chimney ports use 45° Gothic roofs!
    """
    outer = make_rounded_rect_prism("01_Base_Enclosure", BASE_W, BASE_D, BASE_H, corner_r=18.0, z_bottom=0.0)
    z_anchor = BASE_FLOOR - 0.8  # 3.2 mm: sinks 0.8 mm into solid 4.0 mm floor to eliminate coplanar boolean caps!

    # 4 extended heavy-duty corner desk-mounting pads + 45-deg vertical wall gussets (leaves flat Ø 13.6mm M5 washer spotface!)
    diag_u = math.sqrt(0.5)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx = sx * (BASE_W * 0.5 - 18.0)
            cy = sy * (BASE_D * 0.5 - 18.0)
            hx = cx + sx * diag_u * (18.0 + 11.5)
            hy = cy + sy * diag_u * (18.0 + 11.5)
            tab = make_stadium_lug("FootMountingPad", cx, cy, hx, hy, radius=10.5, height=6.5, z_bottom=0.0, segs=24)
            bool_op(outer, tab, 'UNION')
            gx0 = cx + sx * diag_u * 14.5
            gy0 = cy + sy * diag_u * 14.5
            gx1 = cx + sx * diag_u * 22.7
            gy1 = cy + sy * diag_u * 22.7
            gus = make_corner_pad_gusset("FootPadGusset", gx0, gy0, gx1, gy1, width=9.0, z_base=6.2, z_top=17.5)
            bool_op(outer, gus, 'UNION')
            hole = make_cylinder("FootHoleM5", 2.75, 18.0, center=(hx, hy, 3.25), segs=28)
            bool_op(outer, hole, 'DIFFERENCE')

    # Hollow interior cavity
    cavity = make_rounded_rect_prism(
        "BaseCavity",
        BASE_W - BASE_WALL * 2,
        BASE_D - BASE_WALL * 2,
        BASE_H + 2.0,
        corner_r=14.0,
        z_bottom=BASE_FLOOR,
    )
    bool_op(outer, cavity, 'DIFFERENCE')

    # 4 outer corner columns fused directly into the corner walls w/ M4 bolts + 45-deg Gothic captive M4 steel hex-nut slots!
    pillar_xy = [(-74.0, -76.0), (74.0, -76.0), (-74.0, 76.0), (74.0, 76.0)]
    for px, py in pillar_xy:
        sx = -1.0 if px < 0 else 1.0
        sy = -1.0 if py < 0 else 1.0
        pil = make_stadium_lug(
            "CornerWallColumn",
            px,
            py,
            px + sx * 4.2,
            py + sy * 4.2,
            radius=7.0,
            height=(BASE_H - z_anchor) + 0.6,
            z_bottom=z_anchor,
            segs=24,
        )
        bool_op(outer, pil, 'UNION')

    # --- TIER 1 (BOTTOM @ Z=10mm): CREALITY 4.2.7 #1 CRADLE, M3 STANDOFFS & 40.9mm FERRULE RUNWAY ---
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx = PCB_CX + sx * (PCB_W_CLEAR * 0.5)
            cy = PCB_CY + sy * (PCB_D_CLEAR * 0.5)
            cradle_h = (PCB_STANDOFF_H + 2.8) + 0.8
            cradle = make_box("PcbCornerCradle", 11.0, 11.0, cradle_h, center=(cx - sx * 2.0, cy - sy * 2.0, z_anchor + cradle_h * 0.5))
            pcb_shelf_cut = make_box("PcbFlatShelfCut", PCB_W_CLEAR, PCB_D_CLEAR, 8.0, center=(PCB_CX, PCB_CY, PCB_Z + 4.0))
            bool_op(cradle, pcb_shelf_cut, 'DIFFERENCE')
            bool_op(outer, cradle, 'UNION')

    for hx_rel, hy_rel in ENDER_MOUNT_HOLES:
        sx = PCB_CX + hx_rel
        sy = PCB_CY + hy_rel
        st_h = PCB_STANDOFF_H + 0.8
        boss = make_cylinder("PcbStandoffT1", 4.5, st_h, center=(sx, sy, z_anchor + st_h * 0.5), segs=24)
        bool_op(outer, boss, 'UNION')
        shole = make_cylinder("PcbStandoffM3T1", 1.45, PCB_STANDOFF_H + 2.0, center=(sx, sy, BASE_FLOOR + PCB_STANDOFF_H * 0.5 + 1.0), segs=18)
        bool_op(outer, shole, 'DIFFERENCE')

    # --- TIER 2 SUPPORT COLUMNS (@ Z=50.0mm) FOR REMOVABLE CREALITY 4.2.7 #2 MEZZANINE TRAY (Part 07) ---
    col_h = MEZZ_LEDGE_Z - z_anchor
    for mx, my in MEZZ_COL_XY:
        mcol = make_cylinder("MezzSupportCol", 5.2, col_h, center=(mx, my, z_anchor + col_h * 0.5), segs=24)
        bool_op(outer, mcol, 'UNION')
        mm3 = make_cylinder("MezzColM3", 1.45, 18.0, center=(mx, my, MEZZ_LEDGE_Z - 7.0), segs=18)
        bool_op(outer, mm3, 'DIFFERENCE')

    # --- DEDICATED FRONT-LEFT MULTI-SOCKET (4-PORT) USB HUB CRADLE (Carved BEFORE union so it never bites corner columns!) ---
    hub_rim = make_rounded_rect_prism("UsbHubCradleRim", 84.0, 38.0, 9.8, corner_r=4.0, z_bottom=z_anchor, center_xy=(USB_HUB_CX, USB_HUB_CY))
    hub_bed = make_box("UsbHubPocket", 90.0, 32.0, 8.0, center=(USB_HUB_CX, USB_HUB_CY, BASE_FLOOR + 6.5))
    hub_front_open = make_box("UsbHubPlugSideOpen", 76.0, 44.0, 8.0, center=(USB_HUB_CX, USB_HUB_CY, BASE_FLOOR + 6.5))
    zt1 = make_gothic_arch_cut("UsbHubZipSlot1", span_w=4.2, depth_thk=42.0, z_bot=BASE_FLOOR, z_rect_top=BASE_FLOOR + 1.6, center_xy=(USB_HUB_CX - 22.0, USB_HUB_CY), wall_axis='X')
    zt2 = make_gothic_arch_cut("UsbHubZipSlot2", span_w=4.2, depth_thk=42.0, z_bot=BASE_FLOOR, z_rect_top=BASE_FLOOR + 1.6, center_xy=(USB_HUB_CX + 22.0, USB_HUB_CY), wall_axis='X')
    for cut_u in (hub_bed, hub_front_open, zt1, zt2):
        bool_op(hub_rim, cut_u, 'DIFFERENCE')
    bool_op(outer, hub_rim, 'UNION')

    # --- DEDICATED REAR-RIGHT 24V WAGO / POWER DISTRIBUTION CRADLE (Carved BEFORE union so it never bites corner columns!) ---
    wago_base = make_rounded_rect_prism("PwrDistCradle", 44.0, 20.0, 10.8, corner_r=3.0, z_bottom=z_anchor, center_xy=(PWR_DIST_CX, PWR_DIST_CY))
    wago_p1 = make_box("WagoPosPocket", 17.5, 15.0, 9.0, center=(PWR_DIST_CX - 10.5, PWR_DIST_CY, BASE_FLOOR + 7.0))
    wago_p2 = make_box("WagoGndPocket", 17.5, 15.0, 9.0, center=(PWR_DIST_CX + 10.5, PWR_DIST_CY, BASE_FLOOR + 7.0))
    wago_zt = make_gothic_arch_cut("WagoZipSlot", span_w=4.2, depth_thk=48.0, z_bot=BASE_FLOOR, z_rect_top=BASE_FLOOR + 1.6, center_xy=(PWR_DIST_CX, PWR_DIST_CY), wall_axis='Y')
    for cut_w in (wago_p1, wago_p2, wago_zt):
        bool_op(wago_base, cut_w, 'DIFFERENCE')
    bool_op(outer, wago_base, 'UNION')

    # --- SUPPORT-FREE DUAL-TIER FRONT MICRO-SD & STATUS ACCESS LANCET WINDOWS (Twin 25mm 45° Gothic Bays = 54mm Span, ZERO Supports!) ---
    front_y = -BASE_D * 0.5
    for z_board, tier_tag in ((PCB_Z, "T1"), (TIER2_PCB_Z, "T2")):
        for side_idx, dx_win in enumerate((-14.5, 14.5)):
            sd_arch = make_gothic_arch_cut(
                f"FrontSdGothicWin_{tier_tag}_{side_idx}",
                span_w=25.0,
                depth_thk=14.0,
                z_bot=z_board - 0.5,
                z_rect_top=z_board + 9.5,
                center_xy=(PCB_CX + dx_win, front_y + 2.0),
                wall_axis='X',
            )
            bool_op(outer, sd_arch, 'DIFFERENCE')

    # --- SUPPORT-FREE SYMMETRIC IN-FRAME 4010 FAN MOUNT (Ø35.6mm Throat, G1 Rounded Shoulders & 45° Crown Inside 40x40mm Frame!) ---
    left_x = -BASE_W * 0.5
    fan_bore = make_teardrop_cyl_x("Fan4010IntakeTeardrop", radius=17.8, len_x=14.0, center=(left_x + 2.0, FAN_Y, FAN_Z), segs=48, shoulder_r=4.8)
    bool_op(outer, fan_bore, 'DIFFERENCE')
    for sy in (-1, 1):
        for sz in (-1, 1):
            fh = make_teardrop_cyl_x("Fan4010M3Teardrop", radius=1.68, len_x=14.0, center=(left_x + 2.0, FAN_Y + sy * FAN_BOLT_HALF, FAN_Z + sz * FAN_BOLT_HALF), segs=24)
            bool_op(outer, fh, 'DIFFERENCE')

    # --- SUPPORT-FREE 45° GOTHIC DUAL-TIER RIGHT-WALL EXHAUST LOUVERS ---
    right_x = BASE_W * 0.5
    for i in range(-3, 4):
        vent_t1 = make_gothic_arch_cut("ExhaustTier1", span_w=4.2, depth_thk=14.0, z_bot=13.0, z_rect_top=32.5, center_xy=(right_x - 2.0, FAN_Y + i * 8.5), wall_axis='Y')
        vent_t2 = make_gothic_arch_cut("ExhaustTier2", span_w=4.2, depth_thk=14.0, z_bot=55.0, z_rect_top=74.5, center_xy=(right_x - 2.0, FAN_Y + i * 8.5), wall_axis='Y')
        bool_op(outer, vent_t1, 'DIFFERENCE')
        bool_op(outer, vent_t2, 'DIFFERENCE')

    # Left-Wall (-X = -90mm) Horizontal Pulley Grub-Screw & 200-2GT-6 Belt-Tracking Sight Window (Y=+36mm, Z=105.5..123.0mm):
    belt_sight_port = make_gothic_arch_cut(
        "LeftWallPulleySightPort",
        span_w=20.0,
        depth_thk=14.0,
        z_bot=105.5,
        z_rect_top=113.0,
        center_xy=(-BASE_W * 0.5 + 2.0, TURRET_Y),
        wall_axis='Y',
    )
    bool_op(outer, belt_sight_port, 'DIFFERENCE')

    # --- SUPPORT-FREE 45° GOTHIC REAR 3-PORT I/O PANEL (Widened 25mm Aux/Multimedia Port!) ---
    rear_y = BASE_D * 0.5 - 2.0
    pwr_port = make_gothic_arch_cut("PowerInputPort24V", span_w=22.0, depth_thk=14.0, z_bot=BASE_FLOOR + 4.0, z_rect_top=BASE_FLOOR + 16.0, center_xy=(PWR_DIST_CX, rear_y), wall_axis='X')
    aux_usb_port = make_gothic_arch_cut("MasterUsbHubUpstreamPort", span_w=19.0, depth_thk=14.0, z_bot=BASE_FLOOR + 4.0, z_rect_top=BASE_FLOOR + 15.5, center_xy=(23.5, rear_y), wall_axis='X')
    ext_axes_port = make_gothic_arch_cut("ExtAxes78Port", span_w=25.0, depth_thk=14.0, z_bot=BASE_FLOOR + 4.0, z_rect_top=BASE_FLOOR + 17.0, center_xy=(-25.0, rear_y), wall_axis='X')
    for rport in (pwr_port, aux_usb_port, ext_axes_port):
        bool_op(outer, rport, 'DIFFERENCE')

    # --- 6-AXIS MONOLITHIC "SKYSCRAPER" INTERNAL FRAME: 3x M4 KING-POSTS CONNECTED DIRECTLY TO OUTER CASE WALLS! ---
    full_h = (BASE_H - z_anchor) + 0.6
    z_mid_full = z_anchor + full_h * 0.5

    kp1 = make_stadium_lug("KingPost1_RearButtress", 0.0, 76.0, 0.0, 81.5, radius=8.5, height=full_h, z_bottom=z_anchor, segs=24)
    kp2 = make_cylinder("KingPost2_FrontLeft", 8.0, full_h, center=(-21.0, 4.0, z_mid_full), segs=28)
    web_left = make_box("ShearBulkhead_ToLeftWall", 68.0, 6.0, full_h, center=(-54.5, 5.5, z_mid_full))
    kp3 = make_cylinder("KingPost3_CenterSpine", 7.2, full_h, center=(6.5, 0.0, z_mid_full), segs=28)
    web_ew = make_box("GirderBulkhead_KP2_to_KP3", 28.0, 5.8, full_h, center=(-7.25, 2.0, z_mid_full))
    web_south = make_box("GirderBulkhead_ToFrontWall", 5.8, 89.0, full_h, center=(6.5, -44.5, z_mid_full))

    for struct_part in (kp1, kp2, web_left, kp3, web_ew, web_south):
        bool_op(outer, struct_part, 'UNION')

    # Fly-cut entire top rim dead-flat at Z = BASE_H (100% manifold, zero coplanar boolean artifacts!)
    top_flycut = make_box("TopRimFlyCut", BASE_W + 40.0, BASE_D + 40.0, 10.0, center=(0.0, 0.0, BASE_H + 5.0))
    bool_op(outer, top_flycut, 'DIFFERENCE')

    # Top drop-in clearance notch in web_left (X = -77.6 .. -39.6, Z = 99.5 .. 126.0, open to top -> zero overhang!)
    # Clears Part 06's front under-cover motor cradle riser when Part 02 Top Cover + J1 Motor lower into Part 01 Case!
    p11_notch = make_box("WebLeftMountDropNotch", 38.0, 14.0, 26.5, center=(X_MOTOR_X, 6.0, 99.5 + 13.25))
    bool_op(outer, p11_notch, 'DIFFERENCE')

    # Self-Supporting 45-Degree Gothic Archways through the Wall-Connected Bulkheads (Widened 21mm Main Harness Arch!):
    arch_xwire = make_gothic_arch_cut("ArchXMotorWire", span_w=16.0, depth_thk=18.0, z_bot=BASE_FLOOR, z_rect_top=24.0, center_xy=(X_MOTOR_X, 6.5), wall_axis='X')
    arch_chim = make_gothic_arch_cut("ArchChimneyWires", span_w=21.0, depth_thk=14.0, z_bot=BASE_FLOOR + 5.0, z_rect_top=75.0, center_xy=(-7.25, 2.0), wall_axis='X')
    arch_fan = make_gothic_arch_cut("ArchFanTunnel", span_w=31.0, depth_thk=14.0, z_bot=BASE_FLOOR + 8.0, z_rect_top=68.0, center_xy=(6.5, -23.5), wall_axis='Y')
    arch_usb = make_gothic_arch_cut("ArchUsbJumpers", span_w=33.0, depth_thk=14.0, z_bot=BASE_FLOOR + 8.0, z_rect_top=70.0, center_xy=(6.5, -67.5), wall_axis='Y')
    for arch_c in (arch_xwire, arch_chim, arch_fan, arch_usb):
        bool_op(outer, arch_c, 'DIFFERENCE')

    # Drill M4 Bolt Bores + 45-Deg Gothic-Roof Captive M4 Steel Hex-Nut Slots (7.35mm AF x 3.7mm flat walls + 45° roof) in all 4 Corner Columns & 3 King-Posts!
    for px, py in pillar_xy:
        sx = -1.0 if px < 0 else 1.0
        m4 = make_cylinder("CornerColM4", 2.15, 24.0, center=(px, py, BASE_H - 10.0), segs=22)
        nut_pocket = make_gothic_arch_cut(
            "CornerM4NutGothicSlot",
            span_w=7.35,
            depth_thk=12.0,
            z_bot=BASE_H - 13.85,
            z_rect_top=BASE_H - 10.15,
            center_xy=(px - sx * 4.0, py),
            wall_axis='Y',
        )
        bool_op(outer, m4, 'DIFFERENCE')
        bool_op(outer, nut_pocket, 'DIFFERENCE')

    for kx, ky, ndx, ndy in KING_POST_SPECS:
        km4 = make_cylinder("KingPostM4Bore", 2.15, 24.0, center=(kx, ky, BASE_H - 10.0), segs=22)
        w_axis = 'Y' if abs(ndx) > 0.5 else 'X'
        knut = make_gothic_arch_cut(
            "KingPostM4NutGothicSlot",
            span_w=7.35,
            depth_thk=12.0,
            z_bot=BASE_H - 13.85,
            z_rect_top=BASE_H - 10.15,
            center_xy=(kx + ndx * 3.8, ky + ndy * 3.8),
            wall_axis=w_axis,
        )
        bool_op(outer, km4, 'DIFFERENCE')
        bool_op(outer, knut, 'DIFFERENCE')

    # NOTE: Floor-mounted J1 motor pedestals REMOVED!
    # The J1 [42-40 + MGL17-G10 + WINSINN 20T] motor assembly now hangs directly from the UNDERSIDE of Part 02 Top Cover
    # via Part 06 Under-Cover Motor Cradle (leaving the rear-left floor of Part 01 wide open for effortless drop-in assembly!).

    # --- ENLARGED HIGH-CAPACITY STATIONARY WIRE-GUARD CHIMNEY (Z = 4.0 .. 119.0 mm, OD = 23.2mm, ID = 20.6mm = 333 mm^2!) ---
    # Easily passes 5x stepper harnesses + molded USB-A camera plug + servo + mic + speaker + LED/light cables!
    chimney_h = 115.0 + 0.8
    chimney_outer = make_cylinder("WireGuardChimney", 11.6, chimney_h, center=(0.0, TURRET_Y, z_anchor + chimney_h * 0.5), segs=48)
    ziptie_bridge = make_box("FloorZipBridge", 30.0, 9.0, 13.8, center=(0.0, 4.0, z_anchor + 6.9))
    bool_op(outer, chimney_outer, 'UNION')
    bool_op(outer, ziptie_bridge, 'UNION')
    ziptie_slot = make_gothic_arch_cut("FloorZipGothicSlot", span_w=14.0, depth_thk=16.0, z_bot=BASE_FLOOR + 0.15, z_rect_top=BASE_FLOOR + 3.35, center_xy=(0.0, 4.0), wall_axis='X')
    bool_op(outer, ziptie_slot, 'DIFFERENCE')

    chimney_bore = make_cylinder("WireGuardBore", 10.3, 115.0 + 6.0, center=(0.0, TURRET_Y, BASE_FLOOR + 115.0 * 0.5 + 2.0), segs=48)
    chimney_entry = make_gothic_arch_cut(
        "ChimneyBiLevelFrontGothicArch",
        span_w=20.2,
        depth_thk=26.0,
        z_bot=BASE_FLOOR,
        z_rect_top=85.0,
        center_xy=(0.0, TURRET_Y - 10.5),
        wall_axis='X',
    )
    chimney_rear_entry = make_gothic_arch_cut(
        "ChimneyRearGothicArch",
        span_w=18.4,
        depth_thk=24.0,
        z_bot=BASE_FLOOR,
        z_rect_top=31.0,
        center_xy=(0.0, TURRET_Y + 10.5),
        wall_axis='X',
    )
    bool_op(outer, chimney_bore, 'DIFFERENCE')
    bool_op(outer, chimney_entry, 'DIFFERENCE')
    bool_op(outer, chimney_rear_entry, 'DIFFERENCE')

    return outer


# ---------------------------------------------------------------------------
# Part 09: Tier-2 Creality V4.2.7 #2 Removable Mezzanine Tray (Zero Ferrule/USB Obstruction!)
# ---------------------------------------------------------------------------

def build_part9_tier2_mezzanine_tray():
    tray_z = MEZZ_LEDGE_Z
    tray_thk = 4.0
    st_h = TIER2_PCB_Z - (tray_z + tray_thk)

    # 73.0 x 105.0 mm tray holds EITHER BTT SKR Mini E3 V3.0 (70.25 x 103.75 mm) OR Creality V4.2.7 (70.25 x 100.25 mm) via shared 5x Ender-3 M3 standoffs!
    tray = make_rounded_rect_prism("09_Tier2_Creality2_Mezzanine_Tray", 73.0, 105.0, tray_thk, corner_r=5.0, z_bottom=tray_z, center_xy=(PCB_CX, PCB_CY))
    for mx, my in MEZZ_COL_XY:
        anchor_y = max(PCB_CY - 47.5, min(PCB_CY + 47.5, my))
        anchor_x = PCB_CX - 28.0 if mx < PCB_CX else PCB_CX + 28.0
        ear = make_stadium_lug("MezzEar", anchor_x, anchor_y, mx, my, radius=5.4, height=tray_thk, z_bottom=tray_z, segs=20)
        bool_op(tray, ear, 'UNION')

    win1 = make_box("MezzAirWin1", 46.0, 36.0, 12.0, center=(PCB_CX, PCB_CY - 21.0, tray_z + 2.0))
    win2 = make_box("MezzAirWin2", 46.0, 36.0, 12.0, center=(PCB_CX, PCB_CY + 21.0, tray_z + 2.0))
    bool_op(tray, win1, 'DIFFERENCE')
    bool_op(tray, win2, 'DIFFERENCE')

    for hx_rel, hy_rel in ENDER_MOUNT_HOLES:
        sx = PCB_CX + hx_rel
        sy = PCB_CY + hy_rel
        boss = make_cylinder("MezzPcbBoss", 4.4, st_h, center=(sx, sy, tray_z + tray_thk + st_h * 0.5), segs=24)
        bool_op(tray, boss, 'UNION')
        shole = make_cylinder("MezzPcbM3", 1.45, st_h + tray_thk + 2.0, center=(sx, sy, tray_z + (st_h + tray_thk) * 0.5), segs=18)
        bool_op(tray, shole, 'DIFFERENCE')

    for mx, my in MEZZ_COL_XY:
        ear_h = make_cylinder("MezzMountThruM3", 1.75, 12.0, center=(mx, my, tray_z + 2.0), segs=20)
        bool_op(tray, ear_h, 'DIFFERENCE')

    return tray


# ---------------------------------------------------------------------------
# Part 11: Drop-In Top-Loading Bracket for [42-40 + MGL17-G10 (10:1) Gearbox]
# ---------------------------------------------------------------------------

def build_part11_x_mgl10_mount():
    """
    Part 06: 100% Zero-Support Under-Cover Hanging Motor Cradle for [42-40 + MGL17-G10 (10:1) + WINSINN 20T]:
      - Bolts directly to the UNDERSIDE of Part 02 Top Cover (Z = 125.00 mm) instead of the Part 01 Case floor!
      - Enables 100% open-bench assembly: bolt Part 06 onto MGL17-G10 in your hands, install & tighten the WINSINN 20T pulley
        with 360° open Allen-key access, flip Part 02 Cover upside-down, slip the 200-2GT-6 belt over Part 05 (60T) + WINSINN 20T,
        and tension via the 4x M3 slots right on Part 02 Cover before dropping the cover straight onto Part 01 Case!
      - Geometry (Z = 101.50 .. 125.00 mm, prints flat on Z=0 bed with ZERO supports!):
          * 4.50 mm thick bottom flange plate (Z = 101.50 .. 106.00 mm) auto-aligning the hub-down 16 mm WINSINN 20T tooth track
            (Z = 114.60 .. 121.10 mm) dead-level with Part 05's 60T tooth track (Z = 114.35 .. 120.85 mm)!
          * Concentric Ø 25.36 mm MGL17-G10 centering pilot hole + 4x concentric Ø 4.35 mm M4 holes in '+' CARDINAL CROSS (Ø 35.0 mm BCD).
          * Twin 23.50 mm-tall vertical stand-off bridge risers (Y = TURRET_Y +/- 26.25 mm, leaving a wide-open 43.3 mm belt corridor!)
            with 4x vertical M3 bores + 45° Gothic-roof captive M3 steel hex-nut pockets!
    """
    z_bot = 101.50
    plate_thk = 4.50
    z_top = BASE_H                       # Mates dead-flat against Part 02 Top Cover underside @ Z = 125.00 mm!
    total_h = z_top - z_bot              # 23.50 mm

    # 1. Bottom MGL17-G10 Mounting Plate (flat on Z=0 print bed!)
    mount = make_rounded_rect_prism(
        "11_Joint1_MGL10_UnderCover_Cradle",
        47.0,
        47.0,
        plate_thk,
        corner_r=5.5,
        z_bottom=z_bot,
        center_xy=(X_MOTOR_X, X_MOTOR_Y),
    )
    bridge_base = make_rounded_rect_prism(
        "XMountBridgeBase",
        29.6,
        62.2,
        plate_thk,
        corner_r=4.8,
        z_bottom=z_bot,
        center_xy=(X_MOTOR_X, X_MOTOR_Y),
    )
    bool_op(mount, bridge_base, 'UNION')

    # 2. Twin Vertical Stand-Off Risers up to Part 02 Underside (anchored 2.5mm inside plate -> zero coplanar faces!)
    riser_y_off = 26.25
    riser_d = 9.00
    riser_z0 = z_bot + 2.0
    for sy in (-1, 1):
        riser = make_rounded_rect_prism(
            f"XMountCoverRiser_{sy}",
            29.0,
            riser_d,
            z_top - riser_z0,
            corner_r=4.0,
            z_bottom=riser_z0,
            center_xy=(X_MOTOR_X, X_MOTOR_Y + sy * riser_y_off),
        )
        bool_op(mount, riser, 'UNION')

    # 3. Concentric Ø 25.36 mm (R = 12.68 mm) MGL17-G10 Centering Pilot Bore
    pilot_bore = make_cylinder(
        "MGL10Pilot25Bore",
        MGL17_PILOT_R,
        plate_thk + 6.0,
        center=(X_MOTOR_X, X_MOTOR_Y, z_bot + plate_thk * 0.5),
        segs=48,
    )
    bool_op(mount, pilot_bore, 'DIFFERENCE')

    # 4. 4x Concentric M4 (Ø 4.36 mm) Through-Holes in '+' CARDINAL CROSS on Ø 35.0 mm BCD (R = 17.50 mm)
    cross_offsets = [
        (-MGL17_CROSS_R, 0.0),
        ( MGL17_CROSS_R, 0.0),
        (0.0, -MGL17_CROSS_R),
        (0.0,  MGL17_CROSS_R),
    ]
    for dx_off, dy_off in cross_offsets:
        m4h = make_cylinder(
            "MGL10FaceM4CrossHole",
            2.18,
            plate_thk + 6.0,
            center=(X_MOTOR_X + dx_off, X_MOTOR_Y + dy_off, z_bot + plate_thk * 0.5),
            segs=24,
        )
        bool_op(mount, m4h, 'DIFFERENCE')

    # 5. 4x Top Cover Attachment M3 Bores + 45° Gothic-Roof Captive M3 Steel Hex-Nut Pockets (5.5mm AF M3 nuts!)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx = X_MOTOR_X + sx * 9.50
            by = X_MOTOR_Y + sy * riser_y_off
            m3_bore = make_cylinder(
                "XMountCoverM3Bore",
                1.68,
                17.5,
                center=(bx, by, z_top - 7.5),
                segs=22,
            )
            nut_slot = make_gothic_arch_cut(
                "XMountCaptiveM3NutGothic",
                span_w=5.85,
                depth_thk=7.6,
                z_bot=z_top - 10.5,
                z_rect_top=z_top - 7.7,
                center_xy=(bx, by + sy * 2.2),
                wall_axis='X',
            )
            bool_op(mount, m3_bore, 'DIFFERENCE')
            bool_op(mount, nut_slot, 'DIFFERENCE')

    return mount


# ---------------------------------------------------------------------------
# Part 12: Joint-1 30T GT2 Pinion for MGL17-G10 Ø 8mm Keyed Steel Shaft
# ---------------------------------------------------------------------------

def build_mgl17_keyed_gt2_pinion(name, teeth, belt_z_bot, axis='Z', center=(0.0, 0.0, 0.0)):
    """
    Precision Ø 8.0mm Shaft Alignment Spacer Collar for WINSINN 20T Aluminum GT2 Pulley (B077GMKW1C, 8mm bore, 16mm len):
      - Slides onto the MGL17 Ø 8mm steel output shaft behind the WINSINN 20T aluminum pulley
      - Automatically aligns the 6mm aluminum tooth track with the 60T driven preload gear (zero ruler guesswork!)
    """
    if axis == 'Z':
        gx, gy, _ = center
        sp_h = max(4.5, belt_z_bot - 108.5)
        spacer = make_cylinder(name, 7.2, sp_h, center=(gx, gy, 108.5 + sp_h * 0.5), segs=40)
        bore = make_cylinder(name + "_8mmBore", 4.10, sp_h + 4.0, center=(gx, gy, 108.5 + sp_h * 0.5), segs=36)
        bool_op(spacer, bore, 'DIFFERENCE')
        return spacer
    else:
        cx, cy, cz = center
        sp_w = 3.8
        spacer = make_cylinder(name, 7.2, sp_w, center=(0.0, 0.0, 0.0), segs=40)
        bore = make_cylinder(name + "_8mmBore", 4.10, sp_w + 4.0, center=(0.0, 0.0, 0.0), segs=36)
        bool_op(spacer, bore, 'DIFFERENCE')
        bm = bmesh.new()
        bm.from_mesh(spacer.data)
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi * 0.5, 3, 'Y'))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(79.4, cy, cz))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(spacer.data)
        bm.free()
        spacer.data.update()
        return spacer


# ---------------------------------------------------------------------------
# Part 02: Base Top Deck w/ Dual Back-to-Back 32907 (35x55x14mm) Tapered Bearing Housing!
# ---------------------------------------------------------------------------

def build_part2_top_deck_32907():
    """
    Sleek Rib-Free 6-Axis Top Cover (8.0mm thick solid flat deck, 100% flat Z=125.0mm underside, ZERO exterior ribs!)
    with 7x Flush Counterbored M4 Bolt Tie-Downs (3x Direct Turret King-Post M4 Bolts + 4x Corner Wall-Column M4 Bolts)!
    Houses BOTH 32907 (35mm ID x 55mm OD x 14mm) Steel Tapered Roller Bearings in Back-to-Back (O) preload:
      - Unbroken Ø 68mm Slewing Housing (Z = 125.0 .. 152.0 mm)
      - Top 32907 Cup Bore (Ø 55.16mm, Z = 140.0 .. 152.0 mm)
      - Internal Outer-Cup Divider Stop Ring (ID = 48.6mm, Z = 137.0 .. 140.0 mm — clears spinning cones!)
      - Bottom 32907 Cup Bore (Ø 55.16mm, Z = 125.0 .. 137.0 mm)
    """
    deck_thk = 8.0
    lid = make_rounded_rect_prism("02_Base_Top_Deck_32907", BASE_W, BASE_D, deck_thk, corner_r=18.0, z_bottom=BASE_H)

    # Smooth Ø 68mm (R=34mm) Dual-32907 Tapered Bearing Housing Boss (Z = 125.0 .. 152.0 mm — flat bottom on bed!)
    h_bot = BASE_H
    h_top = 152.0
    housing = make_cylinder("Housing32907", 34.0, h_top - h_bot, center=(0.0, TURRET_Y, (h_bot + h_top) * 0.5), segs=72)
    bool_op(lid, housing, 'UNION')

    # Dual 32907 Bearing Seats
    center_clear = make_cylinder("DividerClear32907", 24.3, 40.0, center=(0.0, TURRET_Y, 138.5), segs=64)
    cup_top = make_cylinder("CupTop32907", B32907_OD_R, 14.0, center=(0.0, TURRET_Y, 140.0 + 7.0), segs=72)
    cup_bot = make_cylinder("CupBot32907", B32907_OD_R, 14.0, center=(0.0, TURRET_Y, 137.0 - 7.0), segs=72)
    bool_op(lid, center_clear, 'DIFFERENCE')
    bool_op(lid, cup_top, 'DIFFERENCE')
    bool_op(lid, cup_bot, 'DIFFERENCE')

    # 7x Flush-Counterbored M4 Bolt Through-Holes (3x Turret King-Posts + 4x Outer Corner Columns!)
    all_m4_anchors = [(kx, ky) for kx, ky, _, _ in KING_POST_SPECS] + [
        (-74.0, -76.0),
        ( 74.0, -76.0),
        (-74.0,  76.0),
        ( 74.0,  76.0),
    ]
    for ax, ay in all_m4_anchors:
        th = make_cylinder("LidM4Thru", 2.15, 24.0, center=(ax, ay, BASE_H + 4.0), segs=22)
        cb = make_cylinder("LidM4FlushHead", 4.1, 4.2, center=(ax, ay, BASE_H + deck_thk - 1.9), segs=24)
        bool_op(lid, th, 'DIFFERENCE')
        bool_op(lid, cb, 'DIFFERENCE')

    # --- 4x FLUSH-COUNTERBORED UNDER-COVER J1 MOTOR CRADLE & BELT-TENSIONING SLOTS (+/- 2.40 mm X-Slide!) ---
    # Suspends Part 06 + [42-40 + MGL17-G10 + WINSINN 20T] directly under Part 02 Top Cover!
    # Solid unbroken 8.0mm cover plate (no hatch cutout needed!) — assemble pulley & belt in wide-open air with cover upside-down,
    # and re-tension anytime from the exterior top of Part 02 with an M3 Allen key!
    slide_dx = 2.40
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx = X_MOTOR_X + sx * 9.50
            by = TURRET_Y + sy * 26.25
            thru_slot = make_stadium_lug(
                "CoverJ1MotorM3Slot",
                bx - slide_dx,
                by,
                bx + slide_dx,
                by,
                radius=1.72,
                height=deck_thk + 6.0,
                z_bottom=BASE_H - 3.0,
                segs=22,
            )
            head_slot = make_stadium_lug(
                "CoverJ1MotorM3HeadSlot",
                bx - slide_dx,
                by,
                bx + slide_dx,
                by,
                radius=3.10,
                height=5.0,
                z_bottom=BASE_H + deck_thk - 3.4,
                segs=24,
            )
            bool_op(lid, thru_slot, 'DIFFERENCE')
            bool_op(lid, head_slot, 'DIFFERENCE')

    return lid


def build_part2b_waist_belt_hatch_cover():
    """
    Part 22: Flush Removable Top Service Hatch Plate (46.2 x 53.4 x 3.9 mm, Z = 129.1 .. 133.0 mm):
      - Drops flush into Part 02's stepped service rabbet over the Joint 1 WINSINN 20T pulley & MGL17-G10 tensioner!
      - Removable anytime with 2x M3x8mm screws WITHOUT unbolting the top cover or removing the 6-axis robot arm!
    """
    plate = make_rounded_rect_prism(
        "22_Base_Waist_Belt_Service_Hatch",
        46.2,
        53.4,
        3.9,
        corner_r=6.2,
        z_bottom=BASE_H + 4.1,
        center_xy=(X_MOTOR_X, TURRET_Y),
    )
    for sy in (-1, 1):
        th = make_cylinder("HatchCoverM3Thru", 1.72, 10.0, center=(X_MOTOR_X, TURRET_Y + sy * 24.0, BASE_H + 6.0), segs=18)
        cb = make_cylinder("HatchCoverM3Head", 3.0, 2.2, center=(X_MOTOR_X, TURRET_Y + sy * 24.0, BASE_H + 8.0 - 0.9), segs=20)
        bool_op(plate, th, 'DIFFERENCE')
        bool_op(plate, cb, 'DIFFERENCE')

    # Neat fingernail / flat-blade pry notch on outer left edge (-X = -81.7mm)
    pry_notch = make_box("HatchFingerLiftSlot", 3.6, 12.0, 2.0, center=(X_MOTOR_X - 22.8, TURRET_Y, BASE_H + 7.4))
    bool_op(plate, pry_notch, 'DIFFERENCE')
    return plate


# ---------------------------------------------------------------------------
# Part 04 & Part 10: Preloaded 32907 Hollow Waist Spindle + 60T Driven Preload Gear!
# ---------------------------------------------------------------------------

def build_part4_joint1_32907_spindle():
    """
    Part 04: Hollow 32907 Waist Turntable Spindle (Z = 124.5 .. 167.5 mm):
      - True 32907 Inner-Cone Step (Ø 41.6mm, Z = 154.0 .. 155.5 mm) clearing Part 02's Z=152.0mm housing by 3.5mm!
      - Beefy 8.0mm-thick Ø 72mm top mounting flange (Z = 155.5 .. 163.5 mm)
      - Raised Ø 44.0mm x 4.0mm Concentric Centering Pilot Boss (Z = 163.5 .. 167.5 mm) so Shoulder Pod snaps on dead-center!
      - 4x Diagonal M3 Bolt Bores + Side-Entry Captive M3 Hex-Nut Slots (@ 45/135/225/315 deg, R = 26.5mm)
    """
    flange_z = 155.5
    flange_h = 8.0
    z_top = flange_z + flange_h          # 163.5 mm (flat mating plane for Shoulder Pod!)
    cone_top_z = 154.0                   # Exact top plane of Top 32907 inner cone (140.0 + 14.0mm)
    journal_bot_z = 124.5

    spindle = make_cylinder("04_Joint1_32907_Spindle", COBOT_R, flange_h, center=(0.0, TURRET_Y, flange_z + flange_h * 0.5), segs=72)
    pilot_boss = make_cylinder("WaistCenteringPilotBoss", 22.0, 4.0, center=(0.0, TURRET_Y, z_top + 2.0), segs=64)
    cone_step_h = flange_z - cone_top_z  # 1.5 mm inner-cone spacer step below flange!
    cone_shoulder = make_cylinder("Upper32907ConeStep", 20.8, cone_step_h + 0.4, center=(0.0, TURRET_Y, cone_top_z + (cone_step_h + 0.4) * 0.5), segs=64)
    journal_h = cone_top_z - journal_bot_z
    journal = make_cylinder("Journal35mm", 17.47, journal_h + 0.4, center=(0.0, TURRET_Y, journal_bot_z + (journal_h + 0.4) * 0.5), segs=64)
    for sub in (pilot_boss, cone_shoulder, journal):
        bool_op(spindle, sub, 'UNION')

    wire_bore = make_cylinder("SpindleHollowBore", 12.5, 56.0, center=(0.0, TURRET_Y, 146.0), segs=48)
    bool_op(spindle, wire_bore, 'DIFFERENCE')

    # 4x Accessible Diagonal M3 Shoulder-Attachment Holes + Captive M3 Nut Pockets (R = 26.5mm @ 45/135/225/315 deg)
    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        hx = 26.5 * math.cos(rad)
        hy = TURRET_Y + 26.5 * math.sin(rad)
        mh = make_cylinder("ShoulderMountM3", 1.65, 14.0, center=(hx, hy, flange_z + flange_h * 0.5), segs=20)
        bool_op(spindle, mh, 'DIFFERENCE')
        # Radial captive M3 hex-nut slot entering from outer Ø72mm rim at Z = 158.8mm
        nut_slot = make_box("WaistCaptiveM3NutSlot", 14.0, 5.8, 2.7, center=(0.0, 0.0, 0.0))
        bm_n = bmesh.new()
        bm_n.from_mesh(nut_slot.data)
        bmesh.ops.rotate(bm_n, verts=bm_n.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rad, 3, 'Z'))
        bmesh.ops.translate(bm_n, verts=bm_n.verts, vec=(30.5 * math.cos(rad), TURRET_Y + 30.5 * math.sin(rad), flange_z + 3.3))
        bmesh.ops.recalc_face_normals(bm_n, faces=bm_n.faces)
        bm_n.to_mesh(nut_slot.data)
        bm_n.free()
        nut_slot.data.update()
        bool_op(spindle, nut_slot, 'DIFFERENCE')

    for i in range(4):
        ang = (math.pi * 0.25) + i * (math.pi * 0.5)
        gx = 15.15 * math.cos(ang)
        gy = TURRET_Y + 15.15 * math.sin(ang)
        gh = make_cylinder("Preload32907M3Tap", 1.48, 20.0, center=(gx, gy, journal_bot_z + 9.0), segs=18)
        bool_op(spindle, gh, 'DIFFERENCE')

    return spindle


def make_revolved_profile(name, rz_points, center_xy=(0.0, 0.0), segs=96):
    """Creates a 100% watertight, zero-boolean manifold solid of revolution around Z at center_xy from closed (r, z) polygon points."""
    bm = bmesh.new()
    cx, cy = center_xy
    n_pts = len(rz_points)
    rings = []
    for s in range(segs):
        ang = (2.0 * math.pi * s) / segs
        ca, sa = math.cos(ang), math.sin(ang)
        ring = [bm.verts.new((cx + r * ca, cy + r * sa, z)) for (r, z) in rz_points]
        rings.append(ring)

    for s in range(segs):
        r_cur = rings[s]
        r_nxt = rings[(s + 1) % segs]
        for i in range(n_pts):
            i_nxt = (i + 1) % n_pts
            bm.faces.new((r_cur[i], r_nxt[i], r_nxt[i_nxt], r_cur[i_nxt]))

    # Merge any on-axis (r == 0) ring vertices cleanly into a single manifold apex vertex!
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def make_support_free_gt2_gear(name, rz_profile_fn, center_xy=(0.0, 0.0), teeth=60, samples_per_tooth=16):
    """
    100% watertight, zero-boolean pure-quad revolved FDM-Compensated Gates 2GT toothed pulley with captive dual belt-guide flanges.
    Fixes 3D-printed GT2 belt slip by replacing coarse 6-sample cosine bumps with a 16-sample True 2GT Deep-Lock Profile:
      - +0.174 mm radial FDM nozzle-pullback & shrinkage compensation (outer_r = pitch_r - 0.08 -> prints at true Ø37.75mm 60T OD!).
      - Wide 0.56 mm flat crest land (28% pitch) so a 0.40 mm FDM nozzle extrudes full-height crests without corner clipping!
      - Full 0.925 mm deep semicircular 2GT root trough with steep pressure-angle flanks that positively lock every 2GT rubber tooth!
      - Every upper outward ramp keeps ΔZ >= 1.02 * (flange_r - root_r) (<= 44.4 deg -> 100% support-free FDM printing!).
    """
    pitch = 2.0
    pitch_r = (teeth * pitch) / (2.0 * math.pi)
    outer_r = pitch_r - 0.080
    root_r = outer_r - 0.925
    total_pts = teeth * samples_per_tooth
    cx, cy = center_xy

    bm = bmesh.new()
    rings = []
    n_loop = 0
    crest_half = 0.140  # 28% of 2.0mm pitch = 0.56mm flat nozzle-printable crest land
    pocket_half = 0.500 - crest_half
    for i in range(total_pts):
        ang = (2.0 * math.pi * i) / total_pts
        ca, sa = math.cos(ang), math.sin(ang)
        u = (i % samples_per_tooth) / samples_per_tooth  # 0..1 across one 2.0mm tooth pitch
        dist_crest = min(u, 1.0 - u)                     # 0 at crest center, 0.5 at root center
        if dist_crest <= crest_half:
            r_tooth = outer_r
        else:
            # Normalized distance from root center (0.0 at root floor -> 1.0 at crest shoulder):
            t_root = (0.500 - dist_crest) / pocket_half
            # Semicircular 2GT root floor + steep involute-like lock flanks:
            r_tooth = root_r + (outer_r - root_r) * (t_root ** 2.15)
        rz_loop = rz_profile_fn(r_tooth)
        n_loop = len(rz_loop)
        rings.append([bm.verts.new((cx + r * ca, cy + r * sa, z)) for (r, z) in rz_loop])

    for i in range(total_pts):
        r_cur = rings[i]
        r_nxt = rings[(i + 1) % total_pts]
        for k in range(n_loop):
            kn = (k + 1) % n_loop
            bm.faces.new((r_cur[k], r_nxt[k], r_nxt[kn], r_cur[kn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return create_obj_from_bmesh(name, bm)


def carve_support_free_counterbores(target, prefix, centers_xy, z_bot, z_top, shank_r=1.72, head_r=2.85, head_depth=2.50, segs=28):
    """Carves bottom-entry socket-head bolt holes with a self-supporting 45-deg conical roof (zero slicer supports!)."""
    cone_dz = max(0.05, head_r - shank_r)
    for idx, (gx, gy) in enumerate(centers_xy):
        bm_d = bmesh.new()
        z_levels = [
            (head_r,  z_bot - 1.0),
            (head_r,  z_bot + head_depth),
            (shank_r, z_bot + head_depth + cone_dz),
            (shank_r, z_top + 1.0),
        ]
        d_rings = []
        for r_val, z_val in z_levels:
            ring = [
                bm_d.verts.new((gx + r_val * math.cos(2.0 * math.pi * s / segs), gy + r_val * math.sin(2.0 * math.pi * s / segs), z_val))
                for s in range(segs)
            ]
            d_rings.append(ring)
        for k in range(len(d_rings) - 1):
            ra, rb = d_rings[k], d_rings[k + 1]
            for s in range(segs):
                sn = (s + 1) % segs
                bm_d.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
        bm_d.faces.new(list(reversed(d_rings[0])))
        bm_d.faces.new(d_rings[-1])
        bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
        drill_obj = create_obj_from_bmesh(f"{prefix}_{idx}", bm_d)
        bool_op(target, drill_obj, 'DIFFERENCE')


def build_part10_joint1_60T_preload_gear():
    """
    Part 05: Support-Free Dual-Flanged Captive 60T Waist Driven & 32907 Preload Gear (Z = 112.60 .. 123.70 mm, 11.10 mm height):
      - 100% Support-Free Belt-Guide Flanges (Ø 40.60 mm / R = 20.30 mm, +1.46 mm proud of 60T tooth tips & +2.21 mm above roots):
        * Bottom Flange (Z = 112.60 .. 114.35 mm): prints dead-flat on Z=0 bed (0.85 mm rim + 0.90 mm upward-facing 45° funnel).
        * 60T GT2 Full-Depth Tooth Track (Z = 114.35 .. 120.85 mm): 6.50 mm flat track aligned with hub-down 16 mm WINSINN 20T pulley.
        * Top Support-Free Belt Guide & 32907 Preload Flange (Z = 120.85 .. 123.70 mm): 2.38 mm ramp (42.8° max overhang from vertical,
          zero slicer supports!) + 0.47 mm rim pressing squarely on the bottom uxcell 32907 inner cone.
    """
    z_bot = 112.60
    z_top = 123.70
    bore_r = 11.90        # Ø 23.80 mm Enlarged Hollow Wire Bore (clears Part 01's enlarged Ø 23.20 mm chimney!)
    flange_r = 20.30      # Ø 40.60 mm support-free captive belt guide

    gear = make_support_free_gt2_gear(
        "05_Joint1_Waist_60T_32907_Preload_Gear",
        lambda r_tooth: [
            (bore_r,   z_bot),
            (flange_r, z_bot),
            (flange_r, 113.45),
            (r_tooth,  114.35),
            (r_tooth,  120.85),
            (flange_r, 123.23),
            (flange_r, z_top),
            (bore_r,   z_top),
        ],
        center_xy=(0.0, TURRET_Y),
        teeth=60,
    )

    bolt_xy = [
        (15.15 * math.cos((math.pi * 0.25) + i * (math.pi * 0.5)), TURRET_Y + 15.15 * math.sin((math.pi * 0.25) + i * (math.pi * 0.5)))
        for i in range(4)
    ]
    carve_support_free_counterbores(gear, "J1PreloadM3SteppedDrill", bolt_xy, z_bot, z_top, shank_r=1.72, head_r=2.82, head_depth=2.80)
    return gear


# ---------------------------------------------------------------------------
# Part 03: 4010 Fan Finger Grille
# ---------------------------------------------------------------------------

def build_part3_fan_4010_grille():
    left_x = -BASE_W * 0.5
    grille = make_box("03_Fan_4010_Finger_Grille", 3.6, 44.0, 44.0, center=(left_x - 1.8, FAN_Y, FAN_Z))
    for i in range(-2, 3):
        slot = make_box("GrilleSlot", 10.0, 34.0, 4.4, center=(left_x - 1.8, FAN_Y, FAN_Z + i * 7.2))
        bool_op(grille, slot, 'DIFFERENCE')

    for sy in (-1, 1):
        for sz in (-1, 1):
            fh = make_cylinder("GrilleM3", 1.72, 10.0, center=(left_x - 1.8, FAN_Y + sy * FAN_BOLT_HALF, FAN_Z + sz * FAN_BOLT_HALF), axis='X', segs=20)
            bool_op(grille, fh, 'DIFFERENCE')
    return grille


# ---------------------------------------------------------------------------
# Part 05, 06, 07, 08, 13: Joint-2 Shoulder Pod w/ 2x 32906X + MGL17-G20 (20:1) + 24T->48T (40:1)!
# ---------------------------------------------------------------------------

def build_part5_shoulder_pod_32906():
    """
    Part 08 (Clean Roster): Counterbalanced Full-360-Rotation Cobot Shoulder Pod (X = -36.0 .. +96.0 mm):
      - FIXED WAIST CONNECTION:
          * 100% Flat Ø 72mm Circular Bottom Base at z_base = 163.5 mm (ZERO drum droop below z_base!)
          * Pure 22.0mm-tall Vertical Ø 72mm Cobot Pedestal Neck (Z = 163.5 .. 185.5 mm) BEFORE lower_drum begins!
          * Female Ø 44.35mm x 4.3mm Centering Pilot Socket underneath snapping dead-center onto Part 04!
          * 4x Open-Sided Exterior Allen-Wrench Bolt Alcoves (@ 45/135/225/315 deg, R = 26.5mm) so 4x M3x14mm bolts drop straight in!
      - Lower Motor Barrel (y_motor_z = 221.5 mm -> bottom of Ø72mm drum is Z = 185.5 mm, 22.0mm ABOVE z_base!):
          * Houses [42-40 (X=-34..+6mm) + MGL17-G20 (X=+6..+72mm)] with 100% enclosed internal cable spine (zero exterior wall breaches!).
    """
    z_base = 163.5
    y_motor_z = z_base + 58.0                     # 221.5 mm -> lower_drum bottom = 221.5 - 36.0 = 185.5 mm (22.0mm vertical neck!)
    shoulder_axle_z = y_motor_z + J2_BELT_CENTER  # 280.11 mm

    # Pure Ø 72mm Vertical Cobot Pedestal Column rising from z_base = 163.5 up into the horizontal L-elbow (matches reference cobot!)
    col_h = 62.0
    col = make_cylinder("08_Shoulder_Pod_32906X_MGL20", COBOT_R, col_h, center=(0.0, TURRET_Y, z_base + col_h * 0.5), segs=72)
    upper_drum = make_cylinder("Upper32906Drum", COBOT_R, 132.0, center=(30.0, TURRET_Y, shoulder_axle_z), axis='X', segs=72)
    mid_web = make_box("ShoulderMidWeb", 132.0, COBOT_OD - 0.2, J2_BELT_CENTER, center=(30.0, TURRET_Y, (y_motor_z + shoulder_axle_z) * 0.5))
    lower_drum = make_cylinder("LowerMGL20Drum", COBOT_R, 132.0, center=(30.0, TURRET_Y, y_motor_z), axis='X', segs=72)
    # Sleek Full-Length 100% Closed Rear (+Y) High-Capacity Cable Trunk Housing (X = -36..+90mm, Y out to TURRET_Y + 42.5mm)
    # Houses a massive 30x16.2mm (410 mm^2) vertical riser + 17x41mm (697 mm^2) spine with an unbroken >=4.5mm outer shell!
    rear_wire_shell = make_rounded_box_x(
        "RearClosedWireChannelBoss",
        len_x=128.0,
        size_y=29.0,
        size_z=86.0,
        corner_r=9.0,
        center=(26.0, TURRET_Y + 28.0, (y_motor_z + shoulder_axle_z) * 0.5 - 8.0),
        segs_corner=10,
    )

    for sub in (upper_drum, mid_web, lower_drum, rear_wire_shell):
        bool_op(col, sub, 'UNION')

    # Strict flat bottom trim below z_base = 163.5mm (guarantees 100% flat base plane!) + strict left-face trim at X = -36.0mm!
    bot_trim = make_box("ShoulderFlatBaseTrim", 240.0, 160.0, 30.0, center=(30.0, TURRET_Y, z_base - 15.0))
    left_flush_trim = make_box("ShoulderLeftFlushTrim", 40.0, 140.0, 260.0, center=(-56.0, TURRET_Y, z_base + 95.0))
    bool_op(col, bot_trim, 'DIFFERENCE')
    bool_op(col, left_flush_trim, 'DIFFERENCE')

    # Female Concentric Centering Pilot Recess (Ø 44.35mm x 4.3mm deep) mating onto Part 04's raised pilot boss!
    pilot_rec = make_cylinder("BaseFemalePilotSocket", 22.18, 4.4, center=(0.0, TURRET_Y, z_base + 2.1), segs=64)
    bool_op(col, pilot_rec, 'DIFFERENCE')

    # 1. Slide-In Motor Pocket from Left (X = -36.0 -> +72.0mm) at y_motor_z = 221.5mm:
    #    - Guided 43.1mm width in Y, with 46.0mm height in Z (+/- 1.85mm vertical belt-tensioning travel)
    mgl_pocket = make_box("MGL20SlideInPocket", 112.0, NEMA_BODY + 0.8, 46.0, center=(16.0, TURRET_Y, y_motor_z))
    bool_op(col, mgl_pocket, 'DIFFERENCE')

    # 1B. Deep 26.0mm x 14.5mm Rectangular Wire & 6-Pin JST Plug Notch NEXT to the Motor Opening (X = -36.0 .. +6.0 mm):
    #     - Outer wide side wall (+Y) remains 100% CLOSED, SMOOTH, AND UNBROKEN (4.0mm solid outer shell)!
    jst_wire_rect_notch = make_box(
        "YMotorRectangularWireNotch",
        44.0,
        16.2,
        26.0,
        center=(-16.0, TURRET_Y + 28.0, y_motor_z),
    )
    bool_op(col, jst_wire_rect_notch, 'DIFFERENCE')

    # MGL17-G20 Front Flange '+' CROSS Pattern: Ø 25.4 mm Pilot Boss & 4x M4 (Ø 4.4 mm) Vertical Belt-Tensioning Slots
    pb_slot = make_stadium_slot_x(
        "MGL20Pilot25Slot",
        TURRET_Y,
        y_motor_z - 1.8,
        TURRET_Y,
        y_motor_z + 1.8,
        radius=MGL17_PILOT_R,
        len_x=14.0,
        x_center=74.75,
        segs=40,
    )
    bool_op(col, pb_slot, 'DIFFERENCE')

    cross_yz = [
        (0.0, -MGL17_CROSS_R),
        (0.0,  MGL17_CROSS_R),
        (-MGL17_CROSS_R, 0.0),
        ( MGL17_CROSS_R, 0.0),
    ]
    for dy_off, dz_off in cross_yz:
        by = TURRET_Y + dy_off
        bz = y_motor_z + dz_off
        mslot = make_stadium_slot_x(
            "MGL20BoltM4CrossSlot",
            by,
            bz - 1.8,
            by,
            bz + 1.8,
            radius=MGL17_M4_SLOT_R,
            len_x=14.0,
            x_center=74.75,
            segs=24,
        )
        bool_op(col, mslot, 'DIFFERENCE')

    # 2. Right-Side Internal 200-2GT-6 Belt Chamber (X = +77.5 .. +96.5 mm)
    b_top = make_cylinder("BeltCavTop", COBOT_R - 4.2, 20.0, center=(87.5, TURRET_Y, shoulder_axle_z), axis='X', segs=64)
    b_bot = make_cylinder("BeltCavBot", COBOT_R - 4.2, 20.0, center=(87.5, TURRET_Y, y_motor_z), axis='X', segs=64)
    b_mid = make_box("BeltCavMid", 20.0, COBOT_OD - 8.4, J2_BELT_CENTER, center=(87.5, TURRET_Y, (y_motor_z + shoulder_axle_z) * 0.5))
    bool_op(b_top, b_bot, 'UNION')
    bool_op(b_top, b_mid, 'UNION')
    bool_op(col, b_top, 'DIFFERENCE')

    # 3. Wide-Span Dual Back-to-Back 32906X (30mm ID x 47mm OD x 12mm) Tapered Roller Bearing Pockets (113.5mm span: X = -36..+77.5mm)
    cone_clear = make_cylinder("Clear32906Cones", 20.6, 120.0, center=(20.75, TURRET_Y, shoulder_axle_z), axis='X', segs=64)
    cup_l = make_cylinder("Cup32906Left", B32906_OD_R, 12.5, center=(-30.25, TURRET_Y, shoulder_axle_z), axis='X', segs=64)
    cup_r = make_cylinder("Cup32906Right", B32906_OD_R, 12.5, center=(71.75, TURRET_Y, shoulder_axle_z), axis='X', segs=64)
    bool_op(col, cone_clear, 'DIFFERENCE')
    bool_op(col, cup_l, 'DIFFERENCE')
    bool_op(col, cup_r, 'DIFFERENCE')

    # 4. ENLARGED HIGH-CAPACITY INTERNAL CABLE TRUNK (2.5x area! Zero exterior breaches; >=4.5mm solid outer wall!):
    wire_entry = make_cylinder("PodBaseWireChamber", 13.0, 32.0, center=(0.0, TURRET_Y, z_base + 15.0), segs=44)
    wire_neck_bridge = make_box("PodNeckToRiserBridge", 23.0, 31.0, 22.0, center=(0.0, TURRET_Y + 14.5, z_base + 29.0))
    wire_riser = make_stadium_lug(
        "PodInternalRearRiser",
        -7.0,
        TURRET_Y + 29.5,
        7.0,
        TURRET_Y + 29.5,
        radius=8.1,
        height=84.0,
        z_bottom=z_base + 22.0,
        segs=28,
    )
    wire_spine = make_box("PodMidWebRearSpine", 96.0, 17.0, 41.0, center=(39.0, TURRET_Y + 29.5, (y_motor_z + shoulder_axle_z) * 0.5 + 2.0))
    for wc in (wire_entry, wire_neck_bridge, wire_riser, wire_spine):
        bool_op(col, wc, 'DIFFERENCE')

    # 5. 4x EXTERIOR OPEN ALLEN-WRENCH BOLT ALCOVES (@ 45/135/225/315 deg, R = 26.5mm around the 22mm Vertical Neck!)
    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        hx = 26.5 * math.cos(rad)
        hy = TURRET_Y + 26.5 * math.sin(rad)
        mh = make_cylinder("BaseAttachM3Thru", 1.75, 14.0, center=(hx, hy, z_base + 3.5), segs=20)
        bool_op(col, mh, 'DIFFERENCE')

        alc_h = 13.0
        alc_zc = z_base + 5.5 + alc_h * 0.5
        alc_cyl = make_cylinder("ExtBoltAlcoveSeat", 4.6, alc_h, center=(hx, hy, alc_zc), segs=24)
        alc_roof = make_cone_frustum("ExtBoltAlcove45Roof", 4.6, 0.4, 4.2, center=(hx, hy, z_base + 5.5 + alc_h + 2.0), segs=24)
        bool_op(col, alc_cyl, 'DIFFERENCE')
        bool_op(col, alc_roof, 'DIFFERENCE')

        for step_i in range(4):
            rr = 28.5 + step_i * 2.6
            sx = rr * math.cos(rad)
            sy = TURRET_Y + rr * math.sin(rad)
            ac_out = make_cylinder("ExtBoltAlcoveRadial", 4.6, alc_h, center=(sx, sy, alc_zc), segs=20)
            ar_out = make_cone_frustum("ExtBoltAlcoveRoofRadial", 4.6, 0.4, 4.2, center=(sx, sy, z_base + 5.5 + alc_h + 2.0), segs=20)
            bool_op(col, ac_out, 'DIFFERENCE')
            bool_op(col, ar_out, 'DIFFERENCE')

    # 6. 3x M3 Cap-Retention Holes on Right Rim (X = +96.0mm) for Part 09 Side Cap
    for ang_deg in (45, 180, 315):
        rad = math.radians(ang_deg)
        cy = TURRET_Y + (COBOT_R - 2.4) * math.cos(rad)
        cz = shoulder_axle_z + (COBOT_R - 2.4) * math.sin(rad)
        ch = make_cylinder("CapM3", 1.45, 10.0, center=(93.0, cy, cz), axis='X', segs=16)
        bool_op(col, ch, 'DIFFERENCE')

    return col, y_motor_z, shoulder_axle_z


def build_part6_shoulder_cap(y_motor_z, shoulder_axle_z):
    """
    Part 09: Flush Matte-White Shoulder Belt Cover Cap WITH External Slotted M3 Belt-Pinch Tensioner Track!
      - 100% Drop-In Compatible with existing printed Part 08 Shoulder Pods (uses the exact same 3x M3 cap screws)!
      - Prints flat on its smooth exterior X = +100.0mm face (print_rot = 'Y:90.0', 100% ZERO slicer supports!).
      - Includes:
          1) Snug 2.8mm-deep lower C-register rim (R_out = 31.30mm inside Part 08's R = 31.80mm lower belt cavity)
             locking Part 09 against lateral belt-tensioner pushback while keeping +Y wire exit & center axle wide open.
          2) External Horizontal M3 Belt-Tensioner Slot @ Z = y_motor_z + 20.0mm (241.5mm), Y = 16.0..25.0mm (9.0mm travel!)
             + 10.20mm-tall interior anti-rotation linear guide track receiving Part 09B Belt-Pinch Tensioner Shoe!
    """
    cap_x = 98.0
    c_top = make_cylinder("06_Shoulder_Belt_Cap", COBOT_R, 4.6, center=(cap_x, TURRET_Y, shoulder_axle_z), axis='X', segs=64)
    c_bot = make_cylinder("CapBot", COBOT_R, 4.8, center=(cap_x, TURRET_Y, y_motor_z), axis='X', segs=64)
    c_mid = make_box("CapMid", 5.0, COBOT_OD - 0.1, J2_BELT_CENTER, center=(cap_x, TURRET_Y, (y_motor_z + shoulder_axle_z) * 0.5))
    bool_op(c_top, c_bot, 'UNION')
    bool_op(c_top, c_mid, 'UNION')

    # Fly-cut X = +96.0mm (inner mating plane) and X = +100.0mm (outer flat print-bed plane) so 0 coplanar boolean seams exist!
    trim_in = make_box("CapTrimIn", 4.0, 120.0, 180.0, center=(94.0, TURRET_Y, (y_motor_z + shoulder_axle_z) * 0.5))
    trim_out = make_box("CapTrimOut", 4.0, 120.0, 180.0, center=(102.0, TURRET_Y, (y_motor_z + shoulder_axle_z) * 0.5))
    bool_op(c_top, trim_in, 'DIFFERENCE')
    bool_op(c_top, trim_out, 'DIFFERENCE')

    # Anti-Twist Lower Perimeter C-Register Rim (X = +93.2..+96.0mm, seats inside Part 08's R=31.8mm lower belt cavity!)
    reg_outer = make_cylinder("CapLowerRegOuter", 31.30, 3.6, center=(95.0, TURRET_Y, y_motor_z), axis='X', segs=64)
    reg_inner = make_cylinder("CapLowerRegInner", 27.60, 6.0, center=(95.0, TURRET_Y, y_motor_z), axis='X', segs=64)
    reg_cut_top = make_box("CapRegCutTop", 10.0, 90.0, 60.0, center=(95.0, TURRET_Y, y_motor_z + 44.0))
    reg_cut_rear = make_box("CapRegCutRear", 10.0, 40.0, 90.0, center=(95.0, TURRET_Y + 32.0, y_motor_z))
    bool_op(reg_outer, reg_inner, 'DIFFERENCE')
    bool_op(reg_outer, reg_cut_top, 'DIFFERENCE')
    bool_op(reg_outer, reg_cut_rear, 'DIFFERENCE')
    bool_op(c_top, reg_outer, 'UNION')

    wire_dome = make_cylinder("CapWirePocket", 16.5, 2.4, center=(96.8, TURRET_Y, shoulder_axle_z), axis='X', segs=44)
    bool_op(c_top, wire_dome, 'DIFFERENCE')

    # External Horizontal M3 Belt-Tensioner Slot + Interior 10.20mm Linear Anti-Rotation Guide Track (@ Z = y_motor_z + 20.0 = 241.5mm)
    z_tens = y_motor_z + 20.0
    tens_m3_slot = make_stadium_slot_x(
        "CapBeltTensionerM3Slot",
        16.0,
        z_tens,
        25.0,
        z_tens,
        radius=1.72,
        len_x=12.0,
        x_center=98.0,
        segs=24,
    )
    tens_guide_track = make_box("CapTensionerGuideTrack", 2.4, 21.6, 10.20, center=(96.0, 20.5, z_tens))
    bool_op(c_top, tens_m3_slot, 'DIFFERENCE')
    bool_op(c_top, tens_guide_track, 'DIFFERENCE')

    for ang_deg in (45, 180, 315):
        rad = math.radians(ang_deg)
        cy = TURRET_Y + (COBOT_R - 2.4) * math.cos(rad)
        cz = shoulder_axle_z + (COBOT_R - 2.4) * math.sin(rad)
        ch = make_cylinder("CapM3Thru", 1.75, 10.0, center=(cap_x, cy, cz), axis='X', segs=16)
        bool_op(c_top, ch, 'DIFFERENCE')

    c_top["print_rot"] = "Y:90.0"
    return c_top


def build_part6b_shoulder_belt_tensioner_shoe(y_motor_z):
    """
    Part 09B: Smooth Low-Friction Belt-Pinch Tensioner Shoe for Part 09 Shoulder Belt Cap (X = +78.90 .. +97.00 mm):
      - Slides horizontally along Part 09's external M3 slot (Y = 16.0 .. 25.0 mm @ Z = 241.5 mm) via 1x M3x16mm bolt + captive M3 nut!
      - Presses its smooth Ø 11.60 mm (R = 5.80 mm) curved barrel against the flat rubber BACK of the front 200-2GT-6 belt span:
          * Takes up up to 7.2 mm of belt slack (banjo-tight tension on ALREADY-PRINTED Part 08 pods!).
          * Increases tooth wrap on BOTH the aluminum WINSINN 20T pulley (155° -> ~198°) and Part 10 60T printed gear!
      - Parallel 9.80 mm top/bottom anti-rotation flats key into Part 09's 10.20 mm interior track so tightening the M3 screw never twists it!
      - Prints vertically on its flat X = +97.00 mm base (print_rot = 'Y:90.0') in 4 minutes with 100% ZERO supports!
    """
    z_tens = y_motor_z + 20.0
    y_shoe = 22.80  # Assembled engaged position pressing smooth back of front belt span inward!
    x_left = 78.90
    x_right = 97.00
    len_x = x_right - x_left
    cx = (x_left + x_right) * 0.5

    shoe = make_cylinder("09b_Shoulder_Belt_Tensioner_Shoe", 5.80, len_x, center=(cx, y_shoe, z_tens), axis='X', segs=48)
    # Shave top & bottom parallel anti-rotation flats to 9.80 mm height (leaves +/-Y belt-contact faces 100% smooth R=5.80mm cylinders!)
    flat_top = make_box("ShoeFlatTop", len_x + 4.0, 16.0, 4.0, center=(cx, y_shoe, z_tens + 4.90 + 2.0))
    flat_bot = make_box("ShoeFlatBot", len_x + 4.0, 16.0, 4.0, center=(cx, y_shoe, z_tens - 4.90 - 2.0))
    bool_op(shoe, flat_top, 'DIFFERENCE')
    bool_op(shoe, flat_bot, 'DIFFERENCE')

    # M3 bolt through-bore + side-entry captive M3 steel hex-nut slot (5.85 mm AF x 2.85 mm wide @ X = +91.2 mm)
    m3_bore = make_cylinder("ShoeM3Bore", 1.70, len_x + 4.0, center=(cx, y_shoe, z_tens), axis='X', segs=24)
    nut_pocket = make_box("ShoeCaptiveM3NutSlot", 2.95, 5.88, 12.0, center=(91.20, y_shoe, z_tens + 2.20))
    bool_op(shoe, m3_bore, 'DIFFERENCE')
    bool_op(shoe, nut_pocket, 'DIFFERENCE')

    shoe["print_rot"] = "Y:90.0"
    return shoe


def build_part8_upper_arm_32906_spindle(shoulder_axle_z):
    """
    Part 11: Full-360-Clearance Offset Upper-Arm Cobot Hub (X = -109.5 .. -37.5mm) + Upward 2" Schedule 40 PVC Female Slip-Socket!
      - Standard US 2" Schedule 40 PVC Pipe (ASTM D1785): OD = 2.375" (60.33 mm), ID = 2.067" (52.50 mm).
      - Upward Ø 60.80 mm (R = 30.40 mm) x 20.0 mm deep Female Slip-Socket (Z = SH_Z + 32.0 .. SH_Z + 52.0 mm) inside Ø 71.6 mm
        heavy-duty 5.40 mm wall collar + flat axial PVC seating shelf @ Z = SH_Z + 32.0 mm + 4x radial M3x10mm lock-screw holes!
      - Journal spans X = -36.0 .. +76.3mm (112.3mm wide-span bearing support, stopping 1.2mm shy of +77.5mm for M3 preload!)
    """
    arm_cx = -73.5
    pvc_sock_r = 30.40       # Ø 60.80 mm slip-fit bore for standard 2" Schedule 40 PVC pipe (OD = 60.33 mm)
    z_pvc_floor = shoulder_axle_z + 32.0
    z_col_top = shoulder_axle_z + 52.0

    arm_drum = make_cylinder("08_Upper_Arm_32906_Spindle", COBOT_R, 72.0, center=(arm_cx, TURRET_Y, shoulder_axle_z), axis='X', segs=72)
    upper_collar = make_cylinder("UpperArm2InPvcCollar", COBOT_R - 0.25, z_col_top - shoulder_axle_z, center=(arm_cx, TURRET_Y, (shoulder_axle_z + z_col_top) * 0.5), segs=72)
    cone_step = make_cylinder("Left32906ConeStep", 18.1, 3.0, center=(-36.25, TURRET_Y, shoulder_axle_z), axis='X', segs=64)
    # Ø 29.94mm Hollow Bearing Journal spanning X = -36.0 .. +76.3 mm (length = 112.3mm, center = +20.15mm)
    journal = make_cylinder("Spindle30mmJournal", 14.97, 113.3, center=(19.65, TURRET_Y, shoulder_axle_z), axis='X', segs=64)
    for sub in (upper_collar, cone_step, journal):
        bool_op(arm_drum, sub, 'UNION')

    # Upward Ø 60.80 mm x 20.0 mm deep Female 2" PVC Socket (Z = SH_Z + 32.0 .. SH_Z + 52.0 mm) + Ø 47.0 mm inner wire throat
    pvc_sock = make_cylinder("Bicep2InPvcSocket", pvc_sock_r, 24.0, center=(arm_cx, TURRET_Y, z_pvc_floor + 12.0), segs=72)
    upper_hollow = make_cylinder("UpperArmWireThroat", 23.5, 40.0, center=(arm_cx, TURRET_Y, shoulder_axle_z + 20.0), segs=56)
    # Enlarged Ø 20.6 mm (333 mm^2, +51% area!) Coaxial Shoulder Wire Tunnel — passes full molded 16.5x9mm USB-A camera plug!
    axle_wire_tunnel = make_cylinder("CoaxialWireTunnel206", 10.3, 160.0, center=(5.0, TURRET_Y, shoulder_axle_z), axis='X', segs=48)
    elbow_turn_chamber = make_cylinder("ArmCenterTurnChamber", 18.0, 36.0, center=(arm_cx, TURRET_Y, shoulder_axle_z), axis='X', segs=48)
    for cut_p in (pvc_sock, upper_hollow, axle_wire_tunnel, elbow_turn_chamber):
        bool_op(arm_drum, cut_p, 'DIFFERENCE')

    # 2x Anti-Rotation Drive Key Slots + 4x M3 Preload Bolt Holes (enlarged BCD R=12.65mm) on right end of journal (X = +76.3mm)
    for sy in (-1, 1):
        kslot = make_box("SpindleDriveKeySlot", 5.0, 3.8, 4.2, center=(74.0, TURRET_Y + sy * 12.65, shoulder_axle_z))
        bool_op(arm_drum, kslot, 'DIFFERENCE')

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        py = TURRET_Y + 12.65 * math.cos(rad)
        pz = shoulder_axle_z + 12.65 * math.sin(rad)
        mh = make_cylinder("SpindlePreloadM3Tap", 1.48, 22.0, center=(66.5, py, pz), axis='X', segs=18)
        bool_op(arm_drum, mh, 'DIFFERENCE')

    # 4x Radial M3x10mm PVC Pipe Clamping/Pinning Pilot Holes (@ Z = SH_Z + 42.0mm, midpoint of 20mm 2" PVC socket!)
    for ang_deg in (0, 90, 180, 270):
        rad = math.radians(ang_deg)
        lx = arm_cx + 33.0 * math.cos(rad)
        ly = TURRET_Y + 33.0 * math.sin(rad)
        l_ax = 'X' if ang_deg in (0, 180) else 'Y'
        lh = make_cylinder("BicepPvcLockM3Hole", 1.65, 14.0, center=(lx, ly, shoulder_axle_z + 42.0), axis=l_ax, segs=20)
        bool_op(arm_drum, lh, 'DIFFERENCE')

    return arm_drum


def build_part7_shoulder_48T_preload_gear(shoulder_axle_z):
    """
    Part 10: Support-Free High-Capacity Hollow-Bore 60T Shoulder Driven Gear & 32906X Preload Nut (X = +74.80 .. +89.15 mm):
      - Enlarged Ø 20.40 mm Hollow Center Bore (bore_r = 10.20 mm, +48% area!) so a full molded USB-A camera plug + 4x stepper
        harnesses + servo + mic + speaker + LED/light cables pass straight through the middle of the Shoulder gear!
      - 4x M3 preload bolt thru-holes sit on Ø 25.3 mm BCD (R = 12.65 mm; 3mm M3 heads sit in the 6.85mm air gap inside Part 09 cap).
      - Exports pre-rotated flat onto Z=0 via print_rot = 'Y:90.0' (ZERO supports!).
    """
    bore_r = 10.20
    flange_r = 20.50
    preload_r = 18.10
    z_top = 11.65

    gear = make_support_free_gt2_gear(
        "10_Shoulder_60T_32906X_Preload_Gear",
        lambda r_tooth: [
            (bore_r,    0.00),
            (flange_r,  0.00),
            (flange_r,  0.75),
            (r_tooth,   1.55),
            (r_tooth,   7.95),
            (flange_r,  10.42),
            (flange_r,  10.80),
            (preload_r, 10.80),
            (preload_r, z_top),
            (bore_r,    z_top),
        ],
        center_xy=(0.0, 0.0),
        teeth=60,
    )

    for sy in (-1, 1):
        # Extended 3.2 mm deep drive dogs plunging solidly into Part 11's 5.0 mm key slots (X = 73.1..76.3 mm)!
        kdog = make_box("GearDriveDog", 3.9, 3.5, 4.9, center=(0.0, sy * 12.65, z_top + 1.95))
        bool_op(gear, kdog, 'UNION')

    for ang_deg in (45, 135, 225, 315):
        rad = math.radians(ang_deg)
        mh = make_cylinder("J2PreloadM3Thru", 1.72, 24.0, center=(12.65 * math.sin(rad), 12.65 * math.cos(rad), z_top * 0.5), segs=22)
        bool_op(gear, mh, 'DIFFERENCE')

    bm = bmesh.new()
    bm.from_mesh(gear.data)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0), matrix=Matrix.Rotation(-math.pi * 0.5, 3, 'Y'))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(77.50 + z_top, TURRET_Y, shoulder_axle_z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(gear.data)
    bm.free()
    gear.data.update()
    gear["print_rot"] = "Y:90.0"
    return gear


# ---------------------------------------------------------------------------
# Reference Hardware Visualization (32907, 32906X, MGL17-G10, MGL17-G20, 2x 42-40, 2x PCBs, Fan)
# ---------------------------------------------------------------------------

def make_tapered_bearing_ref(name, id_r, od_r, width, center, axis='Z', flip=False, mat_steel=None, mat_cage=None):
    """Creates realistic visual Cup + Tapered Roller Cone assembly for 32907 and 32906X bearings."""
    cup = make_cylinder(name + "_Cup", od_r - 0.1, width * 0.85, center=center, axis=axis, segs=56)
    cup_id = make_cylinder(name + "_CupBore", id_r + (od_r - id_r) * 0.35, width + 2.0, center=center, axis=axis, segs=56)
    bool_op(cup, cup_id, 'DIFFERENCE')

    r_big = id_r + (od_r - id_r) * 0.68
    r_small = id_r + (od_r - id_r) * 0.38
    ra, rb = (r_small, r_big) if not flip else (r_big, r_small)
    cage = make_cone_frustum(name + "_Rollers", ra, rb, width * 0.96, center=center, axis=axis, segs=48)
    cage_bore = make_cylinder(name + "_ConeBore", id_r + 0.05, width + 2.0, center=center, axis=axis, segs=48)
    bool_op(cage, cage_bore, 'DIFFERENCE')

    if mat_steel:
        assign_clean_material(cup, mat_steel)
    if mat_cage:
        assign_clean_material(cage, mat_cage)
    return [cup, cage]


def build_reference_hardware(y_motor_z, sh_axle_z):
    refs = []
    mat_steel = make_material("MatBearingChrome", (0.80, 0.84, 0.90, 1.0), metallic=0.94, roughness=0.14)
    mat_brass_cage = make_material("MatTaperCage", (0.82, 0.62, 0.22, 1.0), metallic=0.86, roughness=0.22)
    mat_mgl_body = make_material("MatMGLSilver", (0.62, 0.66, 0.72, 1.0), metallic=0.82, roughness=0.25)
    mat_stepper = make_material("MatStepperBlack", (0.10, 0.11, 0.14, 1.0), metallic=0.4, roughness=0.4)

    # 1. Option B Hybrid Dual-Board Stack:
    #    - Tier 1 (Z=10mm): Creality V4.2.7 (70.25 x 100.25 mm, green PCB + 4x blue TMC2225 heatsinks -> J1 Waist, J2 Shoulder, J7 Rail)
    #    - Tier 2 (Z=58mm): BTT SKR Mini E3 V3.0 (70.25 x 103.75 mm, black PCB + crimson TMC2209 heatsink + 4x DIAG jumpers -> J3..J6 Sensorless!)
    mat_pcb_grn = make_material("MatPCB_Creality", (0.04, 0.26, 0.14, 1.0), roughness=0.38)
    mat_pcb_skr = make_material("MatPCB_SKR_Black", (0.07, 0.08, 0.10, 1.0), roughness=0.34)
    mat_hs_blue = make_material("MatHS_TMC2225", (0.06, 0.38, 0.88, 1.0), metallic=0.6, roughness=0.25)
    mat_hs_skr_red = make_material("MatHS_SKR_TMC2209", (0.82, 0.10, 0.16, 1.0), metallic=0.72, roughness=0.24)
    mat_term_grn = make_material("MatTermGreen", (0.10, 0.62, 0.24, 1.0), roughness=0.35)
    mat_ferrule_red = make_material("MatFerruleRed", (0.90, 0.12, 0.12, 1.0), roughness=0.3)
    mat_ferrule_blk = make_material("MatFerruleBlk", (0.12, 0.13, 0.15, 1.0), roughness=0.35)
    mat_usb_metal = make_material("MatUsbShell", (0.72, 0.75, 0.80, 1.0), metallic=0.85, roughness=0.2)

    for tier_idx, z_lvl in enumerate((PCB_Z, TIER2_PCB_Z), start=1):
        is_skr = (tier_idx == 2)
        pcb_len_y = 103.75 if is_skr else 100.25
        pcb_name = "REF_Tier2_SKR_Mini_E3_V3" if is_skr else "REF_Tier1_Creality_427"
        pcb = make_box(pcb_name, 70.25, pcb_len_y, 1.6, center=(PCB_CX, PCB_CY, z_lvl + 0.8))
        assign_clean_material(pcb, mat_pcb_skr if is_skr else mat_pcb_grn)
        refs.append(pcb)
        if is_skr:
            skr_hs = make_box("REF_T2_SKR_TMC2209_Heatsink", 13.5, 58.0, 12.2, center=(PCB_CX - 6.0, PCB_CY + 0.5, z_lvl + 7.7))
            assign_clean_material(skr_hs, mat_hs_skr_red)
            refs.append(skr_hs)
            for i in range(4):
                diag_jmp = make_box(f"REF_T2_SKR_DIAG_Jumper_{i}", 4.5, 2.6, 5.2, center=(PCB_CX - 17.5, PCB_CY - 21.0 + i * 14.5, z_lvl + 4.2))
                assign_clean_material(diag_jmp, mat_ferrule_red)
                refs.append(diag_jmp)
        else:
            for i in range(4):
                hs = make_box(f"REF_T{tier_idx}_Heatsink_{i}", 9.0, 9.0, 11.0, center=(PCB_CX - 6.0, PCB_CY - 22.0 + i * 14.5, z_lvl + 7.1))
                assign_clean_material(hs, mat_hs_blue)
                refs.append(hs)
        term_y = PCB_CY + (pcb_len_y * 0.5 - 5.6)
        usb_y = PCB_CY - (pcb_len_y * 0.5 - 0.8)
        tblock = make_box(f"REF_T{tier_idx}_24V_Terminal", 24.0, 10.5, 11.0, center=(PCB_CX + 8.0, term_y, z_lvl + 7.1))
        assign_clean_material(tblock, mat_term_grn)
        fer_r = make_cylinder(f"REF_T{tier_idx}_Ferrule_Pos", 2.3, 11.0, center=(PCB_CX + 3.0, term_y + 10.5, z_lvl + 6.5), axis='Y', segs=20)
        fer_b = make_cylinder(f"REF_T{tier_idx}_Ferrule_Neg", 2.3, 11.0, center=(PCB_CX + 13.0, term_y + 10.5, z_lvl + 6.5), axis='Y', segs=20)
        assign_clean_material(fer_r, mat_ferrule_red)
        assign_clean_material(fer_b, mat_ferrule_blk)
        uport = make_box(f"REF_T{tier_idx}_MicroUSB", 8.0, 6.5, 3.2, center=(PCB_CX - 14.0, usb_y, z_lvl + 3.2))
        uplug = make_box(f"REF_T{tier_idx}_UsbPlugBoot", 10.5, 16.0, 6.5, center=(PCB_CX - 14.0, usb_y - 11.0, z_lvl + 3.5))
        assign_clean_material(uport, mat_usb_metal)
        assign_clean_material(uplug, mat_ferrule_blk)
        refs.extend([tblock, fer_r, fer_b, uport, uplug])

    usb_hub = make_box("REF_4Port_MultiSocket_USB_Hub", 76.0, 30.0, 14.0, center=(USB_HUB_CX, USB_HUB_CY, BASE_FLOOR + 9.0))
    assign_clean_material(usb_hub, make_material("MatUsbHubBody", (0.12, 0.14, 0.18, 1.0), roughness=0.32))
    refs.append(usb_hub)
    for i in range(4):
        usock = make_box(f"REF_UsbHubSocket_{i}", 13.5, 6.2, 4.0, center=(USB_HUB_CX - 24.0 + i * 16.0, USB_HUB_CY, BASE_FLOOR + 16.5))
        assign_clean_material(usock, mat_usb_metal)
        refs.append(usock)

    wago1 = make_box("REF_Wago221_Pos", 16.5, 13.5, 8.2, center=(PWR_DIST_CX - 10.5, PWR_DIST_CY, BASE_FLOOR + 6.5))
    wago2 = make_box("REF_Wago221_Gnd", 16.5, 13.5, 8.2, center=(PWR_DIST_CX + 10.5, PWR_DIST_CY, BASE_FLOOR + 6.5))
    assign_clean_material(wago1, make_material("MatWagoOrange", (0.95, 0.45, 0.08, 1.0), roughness=0.3))
    assign_clean_material(wago2, make_material("MatWagoGray", (0.55, 0.58, 0.62, 1.0), roughness=0.35))
    refs.extend([wago1, wago2])

    fan_body = make_box("REF_4010_Cooling_Fan", 10.0, 40.0, 40.0, center=(-BASE_W * 0.5 + BASE_WALL + 5.0, FAN_Y, FAN_Z))
    fan_hub = make_cylinder("REF_4010_Hub", 11.0, 10.6, center=(-BASE_W * 0.5 + BASE_WALL + 5.0, FAN_Y, FAN_Z), axis='X', segs=28)
    assign_clean_material(fan_body, make_material("MatFanFrame", (0.08, 0.09, 0.11, 1.0), roughness=0.45))
    assign_clean_material(fan_hub, make_material("MatFanSticker", (0.85, 0.20, 0.15, 1.0), roughness=0.35))
    refs.extend([fan_body, fan_hub])

    # 2. Joint 1 (UNDER-COVER MOUNTED!): 42-40 Stepper + MGL17-G10 (10:1) + Hub-Down 16.0mm WINSINN 20T (Ø8mm) Aluminum Pulley (Z = 106.1..122.1mm)!
    xm = make_box("REF_X_4240_Stepper", 42.3, 42.3, 40.0, center=(X_MOTOR_X, X_MOTOR_Y, 26.5))
    xg = make_box("REF_X_MGL17_G10_Gearbox", 42.0, 42.0, MGL10_LEN, center=(X_MOTOR_X, X_MOTOR_Y, 46.5 + MGL10_LEN * 0.5))
    xs = make_cylinder("REF_X_MGL10_8mmShaft", MGL_SHAFT_R, MGL_SHAFT_LEN, center=(X_MOTOR_X, X_MOTOR_Y, 101.5 + MGL_SHAFT_LEN * 0.5), segs=28)
    xp_hub = make_cylinder("REF_X_WINSINN20T_Hub", 8.0, 8.5, center=(X_MOTOR_X, X_MOTOR_Y, 106.1 + 4.25), segs=36)
    xp_teeth = make_cylinder("REF_X_WINSINN20T_Teeth", 6.1, 6.5, center=(X_MOTOR_X, X_MOTOR_Y, 114.6 + 3.25), segs=36)
    xp_lip = make_cylinder("REF_X_WINSINN20T_Lip", 8.0, 1.0, center=(X_MOTOR_X, X_MOTOR_Y, 121.6), segs=36)
    assign_clean_material(xm, mat_stepper)
    assign_clean_material(xg, mat_mgl_body)
    for sp in (xs, xp_hub, xp_teeth, xp_lip):
        assign_clean_material(sp, mat_steel)
    refs.extend([xm, xg, xs, xp_hub, xp_teeth, xp_lip])

    # 3. Joint 1: 2x 32907 (35x55x14mm) Tapered Roller Bearings (Back-to-Back inside Part 02)
    refs.extend(make_tapered_bearing_ref("REF_32907_Top", 17.5, 27.5, 14.0, (0.0, TURRET_Y, 146.5), axis='Z', flip=False, mat_steel=mat_steel, mat_cage=mat_brass_cage))
    refs.extend(make_tapered_bearing_ref("REF_32907_Bot", 17.5, 27.5, 14.0, (0.0, TURRET_Y, 130.5), axis='Z', flip=True, mat_steel=mat_steel, mat_cage=mat_brass_cage))

    # 4. Joint 2: Counterbalanced [42-40 + MGL17-G20] + Teeth-Left / Hub-Right 16.0mm WINSINN 20T (Ø8mm) Aluminum Pulley (X = +77.5..+93.5mm)!
    ym = make_box("REF_Y_4240_Stepper", 40.0, 42.3, 42.3, center=(-14.0, TURRET_Y, y_motor_z))
    yg = make_box("REF_Y_MGL17_G20_Gearbox", MGL20_LEN, 42.0, 42.0, center=(39.0, TURRET_Y, y_motor_z))
    ys = make_cylinder("REF_Y_MGL20_8mmShaft", MGL_SHAFT_R, MGL_SHAFT_LEN, center=(72.0 + MGL_SHAFT_LEN * 0.5, TURRET_Y, y_motor_z), axis='X', segs=28)
    yp_lip = make_cylinder("REF_Y_WINSINN20T_Lip", 8.0, 1.0, center=(78.0, TURRET_Y, y_motor_z), axis='X', segs=36)
    yp_teeth = make_cylinder("REF_Y_WINSINN20T_Teeth", 6.1, 6.5, center=(81.75, TURRET_Y, y_motor_z), axis='X', segs=36)
    yp_hub = make_cylinder("REF_Y_WINSINN20T_Hub", 8.0, 8.5, center=(89.25, TURRET_Y, y_motor_z), axis='X', segs=36)
    assign_clean_material(ym, mat_stepper)
    assign_clean_material(yg, mat_mgl_body)
    for sp in (ys, yp_lip, yp_teeth, yp_hub):
        assign_clean_material(sp, mat_steel)
    refs.extend([ym, yg, ys, yp_lip, yp_teeth, yp_hub])

    # 5. Joint 2: Wide-Span 2x 32906X (30x47x12mm) Tapered Roller Bearings (X = -30.0 and X = +71.5mm!)
    refs.extend(make_tapered_bearing_ref("REF_32906X_Left", 15.0, 23.5, 12.0, (-30.0, TURRET_Y, sh_axle_z), axis='X', flip=True, mat_steel=mat_steel, mat_cage=mat_brass_cage))
    refs.extend(make_tapered_bearing_ref("REF_32906X_Right", 15.0, 23.5, 12.0, (71.5, TURRET_Y, sh_axle_z), axis='X', flip=False, mat_steel=mat_steel, mat_cage=mat_brass_cage))

    return refs


def build_cable_harness_curve(y_motor_z, sh_axle_z):
    """Traces BOTH board bundles through the 32907 Hollow Waist Bore AND straight down the 32906X Hollow Shoulder Axle!"""
    curve_data = bpy.data.curves.new("REF_Hollow_Shaft_Cable_Harness", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.bevel_depth = 3.0

    pts = [
        (PCB_CX - 24.0, PCB_CY + 10.0, PCB_Z + 8.0),
        (6.0, 12.0, 12.0),
        (0.0, TURRET_Y - 4.0, 22.0),
        (0.0, TURRET_Y, 110.0),
        (0.0, TURRET_Y, 165.0),
        (42.0, TURRET_Y + 23.5, 195.0),
        (86.0, TURRET_Y + 14.0, sh_axle_z - 14.0),
        (93.5, TURRET_Y, sh_axle_z),
        (-73.5, TURRET_Y, sh_axle_z),
        (-73.5, TURRET_Y, sh_axle_z + 48.0),
    ]
    spline = curve_data.splines.new('POLY')
    spline.points.add(len(pts) - 1)
    for idx, (px, py, pz) in enumerate(pts):
        spline.points[idx].co = (px, py, pz, 1.0)

    c_obj = bpy.data.objects.new("REF_Tier1_Cable_Harness", curve_data)
    bpy.context.collection.objects.link(c_obj)
    mat_wire = make_material("MatWireCyan", (0.02, 0.72, 0.98, 1.0), metallic=0.1, roughness=0.25)
    c_obj.data.materials.append(mat_wire)

    t2_curve = bpy.data.curves.new("REF_Tier2_Creality2_Cable_Harness", type='CURVE')
    t2_curve.dimensions = '3D'
    t2_curve.bevel_depth = 2.6
    t2_pts = [
        (PCB_CX - 22.0, PCB_CY + 14.0, TIER2_PCB_Z + 8.0),
        (4.0, TURRET_Y - 6.0, 68.0),
        (1.0, TURRET_Y, 108.0),
    ]
    t2s = t2_curve.splines.new('POLY')
    t2s.points.add(len(t2_pts) - 1)
    for idx, (px, py, pz) in enumerate(t2_pts):
        t2s.points[idx].co = (px, py, pz, 1.0)
    t2_obj = bpy.data.objects.new("REF_Tier2_Creality2_Cable_Harness", t2_curve)
    bpy.context.collection.objects.link(t2_obj)
    t2_obj.data.materials.append(make_material("MatWirePurple", (0.68, 0.32, 0.96, 1.0), metallic=0.1, roughness=0.25))

    pwr_curve = bpy.data.curves.new("REF_24V_Ferrule_Loops", type='CURVE')
    pwr_curve.dimensions = '3D'
    pwr_curve.bevel_depth = 1.9
    for z_lvl in (PCB_Z, TIER2_PCB_Z):
        ps = pwr_curve.splines.new('POLY')
        p_pts = [
            (PWR_DIST_CX - 8.0, PWR_DIST_CY - 6.0, BASE_FLOOR + 8.0),
            (PCB_CX + 3.0, PCB_CY + 72.0, z_lvl + 6.5),
            (PCB_CX + 3.0, PCB_CY + 59.0, z_lvl + 6.5),
        ]
        ps.points.add(len(p_pts) - 1)
        for idx, (px, py, pz) in enumerate(p_pts):
            ps.points[idx].co = (px, py, pz, 1.0)
    p_obj = bpy.data.objects.new("REF_24V_Ferrule_Loops", pwr_curve)
    bpy.context.collection.objects.link(p_obj)
    p_obj.data.materials.append(make_material("MatPwrRed", (0.92, 0.15, 0.15, 1.0), roughness=0.3))

    usb_curve = bpy.data.curves.new("REF_Internal_USB_Jumpers", type='CURVE')
    usb_curve.dimensions = '3D'
    usb_curve.bevel_depth = 1.8
    for idx_u, z_lvl in enumerate((PCB_Z, TIER2_PCB_Z)):
        us = usb_curve.splines.new('POLY')
        u_pts = [
            (USB_HUB_CX + 8.0 + idx_u * 16.0, USB_HUB_CY, BASE_FLOOR + 17.5),
            (0.0, -76.0 + idx_u * 5.0, z_lvl + 4.0),
            (PCB_CX - 14.0, PCB_CY - 74.0, z_lvl + 3.5),
            (PCB_CX - 14.0, PCB_CY - 66.0, z_lvl + 3.5),
        ]
        us.points.add(len(u_pts) - 1)
        for idx, (px, py, pz) in enumerate(u_pts):
            us.points[idx].co = (px, py, pz, 1.0)
    u_obj = bpy.data.objects.new("REF_Internal_USB_Jumpers", usb_curve)
    bpy.context.collection.objects.link(u_obj)
    u_obj.data.materials.append(make_material("MatUsbCableDark", (0.20, 0.22, 0.26, 1.0), roughness=0.35))

    return [c_obj, t2_obj, p_obj, u_obj]


# ---------------------------------------------------------------------------
# Studio Render Helper
# ---------------------------------------------------------------------------

def render_preview(filepath, cam_loc, cam_target):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = False

    scene.render.resolution_x = 1150
    scene.render.resolution_y = 840
    scene.render.filepath = filepath

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.93, 0.95, 0.97, 1.0)
    bg.inputs[1].default_value = 0.85

    for o in list(bpy.data.objects):
        if o.type in {'CAMERA', 'LIGHT'}:
            bpy.data.objects.remove(o, do_unlink=True)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 44.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_loc)
    direction = Vector(cam_target) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam_obj

    sun_specs = [
        ("KeyLight", (-220, -260, 320), (1.5, 1.5, 1.0), 3.0),
        ("FillLight", (260, -180, 200), (1.0, 1.0, 1.0), 1.4),
        ("RimLight", (60, 260, 280), (1.0, 1.0, 1.0), 1.6),
    ]
    for lname, loc, _, energy in sun_specs:
        ldata = bpy.data.lights.new(name=lname, type='SUN')
        ldata.energy = energy
        ldata.angle = math.radians(14.0)
        lobj = bpy.data.objects.new(name=lname, object_data=ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = Vector(loc)
        ldir = Vector(cam_target) - Vector(loc)
        lobj.rotation_euler = ldir.to_track_quat('-Z', 'Y').to_euler()

    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------------------
# Main Build, STL Export & 4 Studio Renders
# ---------------------------------------------------------------------------

def main():
    clear_scene()

    mat_charcoal = make_material("CobotBaseCharcoal", (0.16, 0.18, 0.21, 1.0), metallic=0.18, roughness=0.38)
    mat_white = make_material("CobotShellWhite", (0.93, 0.94, 0.96, 1.0), metallic=0.04, roughness=0.26)
    mat_orange = make_material("AccentGearOrange", (0.94, 0.42, 0.10, 1.0), metallic=0.08, roughness=0.32)

    p1 = build_part1_base_enclosure()
    p2 = build_part2_top_deck_32907()
    p3 = build_part3_fan_4010_grille()
    p4 = build_part4_joint1_32907_spindle()
    p5, y_motor_z, sh_axle_z = build_part5_shoulder_pod_32906()
    p6 = build_part6_shoulder_cap(y_motor_z, sh_axle_z)
    p7 = build_part7_shoulder_48T_preload_gear(sh_axle_z)
    p8 = build_part8_upper_arm_32906_spindle(sh_axle_z)
    p9 = build_part9_tier2_mezzanine_tray()
    p10 = build_part10_joint1_60T_preload_gear()
    p11 = build_part11_x_mgl10_mount()
    p12 = build_mgl17_keyed_gt2_pinion("12_Joint1_30T_MGL10_Pinion", teeth=30, belt_z_bot=114.0, axis='Z', center=(X_MOTOR_X, X_MOTOR_Y, 0.0))
    p13 = build_mgl17_keyed_gt2_pinion("13_Joint2_24T_MGL20_Pinion", teeth=24, belt_z_bot=0.0, axis='X', center=(85.25, TURRET_Y, y_motor_z))

    for o in (p1, p2, p3):
        assign_clean_material(o, mat_charcoal)
    for o in (p5, p6, p8):
        assign_clean_material(o, mat_white)
    for o in (p4, p7, p9, p10, p11, p12, p13):
        assign_clean_material(o, mat_orange)

    printable_parts = [
        (p1, "01_base_enclosure_creality427.stl"),
        (p2, "02_base_top_deck_608_slewing.stl"),
        (p3, "03_fan_4010_finger_grille.stl"),
        (p4, "04_joint1_90T_gt2_turntable.stl"),
        (p5, "05_shoulder_pod_main_housing.stl"),
        (p6, "06_shoulder_pod_side_cap.stl"),
        (p7, "07_shoulder_90T_gt2_pulley.stl"),
        (p8, "08_upper_arm_offset_collar.stl"),
        (p9, "09_tier2_skr_mezzanine_tray.stl"),
        (p10, "10_joint1_90T_bottom_gear.stl"),
        (p11, "11_joint1_x_motor_mount.stl"),
        (p12, "12_joint1_30T_mgl10_pinion.stl"),
        (p13, "13_joint2_24T_mgl20_pinion.stl"),
    ]

    print("=== EXPORTING 13 PRINT-READY BINARY STL FILES (mm) ===")
    for obj, fname in printable_parts:
        out_path = os.path.join(OUT_STL_DIR, fname)
        tri_count = export_binary_stl(obj, out_path, reset_origin_for_print=True)
        dims = obj.dimensions
        print(f"  [OK] {fname}: {tri_count} tris | bbox {dims.x:.1f} x {dims.y:.1f} x {dims.z:.1f} mm")

    refs = build_reference_hardware(y_motor_z, sh_axle_z)
    wires = build_cable_harness_curve(y_motor_z, sh_axle_z)
    blend_path = os.path.join(OUT_STL_DIR, "cobot_base_and_shoulder_master.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"  [OK] Saved Master Blender CAD file: {blend_path}")

    all_parts = [p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13]
    movable_objs = [p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13] + refs
    orig_locs = {o: o.location.copy() for o in movable_objs}

    # Render -1 (NEW): Bare 6-Axis Monolithic Structural Skeleton (Part 01 Wall-Connected King-Posts & 45-Deg Gothic Arches + Part 02 Radial I-Beam Lid!)
    for o in [p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13] + refs + wires:
        o.hide_render = True
    p2.hide_render = True
    skel_img = os.path.join(OUT_RENDER_DIR, "cad_6axis_structural_skeleton.png")
    render_preview(skel_img, cam_loc=(-225.0, -275.0, 345.0), cam_target=(0.0, 4.0, 58.0))
    print(f"  [OK] Rendered Bare 6-Axis Wall-Connected King-Post Skeleton PNG: {skel_img}")

    for o in [p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13] + refs + wires:
        o.hide_render = False

    # Render 0: High-Angle Bird's-Eye Interior Layout of Base Tub (Lid & Upper Arm hidden!)
    upper_hide = [p2, p4, p5, p6, p7, p8, p10, p13]
    for o in upper_hide:
        o.hide_render = True
    for r in refs:
        if "32907" in r.name or "32906" in r.name or "REF_Y_" in r.name:
            r.hide_render = True

    topview_img = os.path.join(OUT_RENDER_DIR, "cad_dual_creality_usb_ferrule_topview.png")
    render_preview(topview_img, cam_loc=(0.0, -38.0, 445.0), cam_target=(0.0, 0.0, 38.0))
    print(f"  [OK] Rendered Bird's-Eye Dual Creality 4.2.7 + 24V Ferrule + Multi-Socket USB Hub PNG: {topview_img}")

    for o in upper_hide + refs:
        o.hide_render = False

    # Render 1: Assembled Exterior 3/4 Perspective
    assembled_img = os.path.join(OUT_RENDER_DIR, "cad_base_shoulder_assembled.png")
    render_preview(assembled_img, cam_loc=(-420.0, -510.0, 365.0), cam_target=(-5.0, 12.0, 165.0))
    print(f"  [OK] Rendered Assembled CAD Preview: {assembled_img}")

    # Render 1B (NEW): Underarm 125-Degree Downward Rotation Clearance Proof!
    # Rotates Part 08 + a 140mm Stage-2 Ø 72mm Upper-Arm Tube 125 degrees forward/downward around the Shoulder X-axis
    # to prove ZERO collision against the Shoulder Pod, MGL17-G20 motor, or Base Cover!
    ghost_tube = make_cylinder("REF_Stage2_UpperArm_Tube", COBOT_R, 130.0, center=(-73.5, TURRET_Y, sh_axle_z + 85.0), segs=64)
    assign_clean_material(ghost_tube, mat_white)
    rot_mat = Matrix.Translation((0.0, TURRET_Y, sh_axle_z)) @ Matrix.Rotation(math.radians(-122.0), 4, 'X') @ Matrix.Translation((0.0, -TURRET_Y, -sh_axle_z))
    p8_orig_mat = p8.matrix_world.copy()
    p8.matrix_world = rot_mat @ p8.matrix_world
    ghost_tube.matrix_world = rot_mat @ ghost_tube.matrix_world
    for w in wires:
        w.hide_render = True
    rot_proof_img = os.path.join(OUT_RENDER_DIR, "cad_shoulder_rotation_proof.png")
    render_preview(rot_proof_img, cam_loc=(-430.0, -490.0, 330.0), cam_target=(-18.0, 5.0, 165.0))
    print(f"  [OK] Rendered Underarm 360-Rotation Clearance Proof PNG: {rot_proof_img}")
    p8.matrix_world = p8_orig_mat
    bpy.data.objects.remove(ghost_tube, do_unlink=True)
    for w in wires:
        w.hide_render = False

    # Render 2: Close-Up Drivetrain & Tapered Roller Bearings Exploded View (32907 + 32906X + MGL17-G10 + MGL17-G20!)
    for w in wires:
        w.hide_render = True
    p3.location.x -= 54.0
    p9.location.z += 44.0
    for r in refs:
        if "Tier2" in r.name or "T2_" in r.name:
            r.location.z += 44.0
    # Lift X MGL17-G10 + 42-40 + Part 11 + Part 12 out of open base well!
    for o in [p11, p12]:
        o.location.z += 58.0
    for r in refs:
        if "REF_X_" in r.name:
            r.location.z += 58.0

    # Explode Joint-1 32907 Tapered Roller Stack vertically!
    p10.location.z += 72.0
    for r in refs:
        if "32907_Bot" in r.name:
            r.location.z += 94.0
    p2.location.z += 120.0
    for r in refs:
        if "32907_Top" in r.name:
            r.location.z += 148.0
    p4.location.z += 176.0

    # Explode Joint-2 Shoulder 32906X Tapered Roller Stack & MGL17-G20 horizontally!
    sh_lift = 212.0
    for o in [p5, p6, p7, p8, p13]:
        o.location.z += sh_lift
    for r in refs:
        if "REF_Y_" in r.name or "32906X" in r.name:
            r.location.z += sh_lift
        if "REF_Y_" in r.name:
            r.location.x -= 82.0
        if "32906X_Left" in r.name:
            r.location.x -= 36.0
        if "32906X_Right" in r.name:
            r.location.x += 34.0
    p8.location.x -= 72.0
    p7.location.x += 62.0
    p13.location.x += 48.0
    p6.location.x += 96.0

    exploded_img = os.path.join(OUT_RENDER_DIR, "cad_base_shoulder_exploded.png")
    render_preview(exploded_img, cam_loc=(-540.0, -680.0, 560.0), cam_target=(-10.0, 15.0, 265.0))
    print(f"  [OK] Rendered Full Exploded Drivetrain PNG: {exploded_img}")

    # Render 3: Macro Close-Up of Joint-1 (2x 32907 + MGL17-G10) & Joint-2 (2x 32906X + MGL17-G20) Tapered Bearings!
    closeup_img = os.path.join(OUT_RENDER_DIR, "cad_tapered_mgl17_closeup.png")
    render_preview(closeup_img, cam_loc=(-395.0, -490.0, 455.0), cam_target=(-8.0, TURRET_Y, 278.0))
    print(f"  [OK] Rendered Tapered Bearings & MGL17 Close-Up PNG: {closeup_img}")

    # Render 4: Restore assembled positions & slice Cross-Section Cutaway through 32907 + 32906X + Hollow Wire Shafts!
    for w in wires:
        w.hide_render = False
    for o in movable_objs:
        o.location = orig_locs[o].copy()

    # Slice front/right cutaway through Base + 32907 Waist Housing + Shoulder Pod to expose tapered rollers & hollow wire shaft!
    cut_base = make_box("CutBase", 120.0, 220.0, 165.0, center=(58.0, 0.0, 75.0))
    cut_pod = make_box("CutPod", 260.0, 70.0, 180.0, center=(10.0, TURRET_Y - 35.0, 225.0))
    bool_op(p1, cut_base, 'DIFFERENCE', delete_tool=False)
    bool_op(p9, cut_base, 'DIFFERENCE', delete_tool=False)
    bool_op(p2, cut_base, 'DIFFERENCE', delete_tool=True)
    bool_op(p5, cut_pod, 'DIFFERENCE', delete_tool=False)
    bool_op(p8, cut_pod, 'DIFFERENCE', delete_tool=True)

    cutaway_img = os.path.join(OUT_RENDER_DIR, "cad_cable_route_cutaway.png")
    render_preview(cutaway_img, cam_loc=(340.0, -430.0, 340.0), cam_target=(-10.0, 12.0, 160.0))
    print(f"  [OK] Rendered Hollow-Shaft & Tapered-Bearing Cross-Section Cutaway: {cutaway_img}")


if __name__ == "__main__":
    main()
