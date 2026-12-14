r"""
export_cobot_smooth_webgl.py
----------------------------
Exports the FULL-RESOLUTION smooth-shaded 21-part 6-Axis Cobot + Reference Hardware
(4010 Red Fan Hub, 36 Green 8x8 LED Matrix Dots, Tapered Bearings, Stepper Motors, AI Camera)
directly from cobot_6axis_complete_master.blend into a zero-parse WebGL2 GPU VBO bundle:
  - c:\inetpub\Tool\assets\cobot_6axis_smooth.bin  (packed Float32 [px, py, pz, nx, ny, nz])
  - c:\inetpub\Tool\assets\cobot_6axis_smooth.json (link & PBR material draw-call manifest)

Uses 38-degree crease-angle auto-smooth normals so all tubular cobot cylinders have silky-smooth
Blender EEVEE specular highlights while flat end-caps, bolt alcoves, and louver slots stay razor-sharp!
"""

import bpy
import bmesh
import json
import math
import os
import struct
from mathutils import Vector

STL_DIR = r"c:\inetpub\Tool\stl"
MASTER_BLEND = os.path.join(STL_DIR, "cobot_6axis_complete_master.blend")
ASSETS_DIR = r"c:\inetpub\Tool\assets"
os.makedirs(ASSETS_DIR, exist_ok=True)

TURRET_Y = 36.0
SH_Z = 280.11
L1_LEN = 200.0
L2_LEN = 210.0
ELBOW_Z = SH_Z + L1_LEN          # 480.11 mm
J4_SPLIT_Z = ELBOW_Z + 56.0      # 536.11 mm
WRIST_Z = ELBOW_Z + L2_LEN       # 690.11 mm
J6_Z = WRIST_Z + 77.80           # 767.91 mm

PBR_MATERIALS = {
    "BaseCharcoal":     {"color": [0.46, 0.50, 0.55], "metallic": 0.12, "roughness": 0.42, "emission": 0.0,  "ghost": False},
    "CobotShellWhite":  {"color": [0.91, 0.93, 0.96], "metallic": 0.04, "roughness": 0.25, "emission": 0.0,  "ghost": True},
    "MatPvcPipe2In":    {"color": [0.76, 0.84, 0.92], "metallic": 0.04, "roughness": 0.20, "emission": 0.0,  "ghost": True},
    "MatPvcBlueStripe": {"color": [0.16, 0.52, 0.92], "metallic": 0.05, "roughness": 0.24, "emission": 0.12, "ghost": True},
    "AccentGearOrange": {"color": [0.93, 0.52, 0.22], "metallic": 0.10, "roughness": 0.34, "emission": 0.0,  "ghost": True},
    "LedMatrixBlack":   {"color": [0.16, 0.20, 0.24], "metallic": 0.15, "roughness": 0.38, "emission": 0.0,  "ghost": True},
    "LedMatrixGreen":   {"color": [0.35, 0.96, 0.55], "metallic": 0.0,  "roughness": 0.15, "emission": 0.65, "ghost": False},
    "AiCameraGlass":    {"color": [0.14, 0.42, 0.68], "metallic": 0.70, "roughness": 0.14, "emission": 0.15, "ghost": True},
    "MatStepperBlack":  {"color": [0.22, 0.26, 0.32], "metallic": 0.35, "roughness": 0.42, "emission": 0.0,  "ghost": True},
    "MatMGLSilver":     {"color": [0.64, 0.68, 0.74], "metallic": 0.75, "roughness": 0.28, "emission": 0.0,  "ghost": True},
    "MatFanFrame":      {"color": [0.16, 0.18, 0.22], "metallic": 0.10, "roughness": 0.48, "emission": 0.0,  "ghost": False},
    "MatFanSticker":    {"color": [0.88, 0.36, 0.28], "metallic": 0.05, "roughness": 0.35, "emission": 0.18, "ghost": False},
    "ChromeSteel32907": {"color": [0.78, 0.82, 0.88], "metallic": 0.85, "roughness": 0.18, "emission": 0.0,  "ghost": True},
    "MatBearingChrome": {"color": [0.78, 0.82, 0.88], "metallic": 0.85, "roughness": 0.18, "emission": 0.0,  "ghost": True},
    "RollerCageBrass":  {"color": [0.82, 0.64, 0.26], "metallic": 0.80, "roughness": 0.25, "emission": 0.0,  "ghost": True},
    "MatTaperCage":     {"color": [0.82, 0.64, 0.26], "metallic": 0.80, "roughness": 0.25, "emission": 0.0,  "ghost": True},
}


def main():
    bpy.ops.wm.open_mainfile(filepath=MASTER_BLEND)

    group_defs = [
        {
            "id": "base_static",
            "pivot_loc": (0.0, 0.0, 0.0),
            "prefixes": ("01_", "02_", "03_", "11_Joint1_MGL10", "REF_4010_", "REF_32907_", "REF_X_"),
        },
        {
            "id": "j1_shoulder",
            "pivot_loc": (0.0, 0.0, 0.0),
            "prefixes": ("04_", "05_Joint1", "08_Shoulder_Pod", "06_Shoulder_Belt_Cap", "10_Shoulder_60T", "REF_Y_4240", "REF_Y_MGL17", "REF_32906X"),
        },
        {
            "id": "j2_upper_arm",
            "pivot_loc": (0.0, 0.0, SH_Z),
            "prefixes": ("08_Upper_Arm", "12_Upper_Arm", "13_Upper_Arm", "REF_J3_32907", "REF_2in_PVC_Bicep"),
        },
        {
            "id": "j3_forearm_base",
            "pivot_loc": (0.0, 0.0, ELBOW_Z),
            "prefixes": ("14_Joint3", "15_Forearm"),
        },
        {
            "id": "j4_forearm_roll",
            "pivot_loc": (2.5, 0.0, J4_SPLIT_Z),
            "prefixes": ("16a_Forearm", "16b_Forearm", "17_Forearm", "REF_2in_PVC_Forearm"),
        },
        {
            "id": "j5_head_pod",
            "pivot_loc": (69.0, 0.0, WRIST_Z),
            "prefixes": ("18_Joint5", "19_Cobot_Head", "20_Joint6", "REF_8x8_LED", "REF_LED_"),
        },
        {
            "id": "j6_tool_flange",
            "pivot_loc": (69.0, 0.0, J6_Z),
            "prefixes": ("21_Joint6", "REF_AI_USB_Camera", "REF_AI_Camera_Lens", "REF_8mm_Flange"),
        },
    ]

    cos_thresh = math.cos(math.radians(38.0))
    float_chunks = []
    current_vert_offset = 0
    manifest_links = {}

    for g in group_defs:
        px, py, pz = g["pivot_loc"]
        matched = [
            o for o in bpy.data.objects
            if o.type == 'MESH' and any(o.name.startswith(pref) for pref in g["prefixes"])
        ]

        # Group sub-batches by material name to minimize WebGL draw calls!
        by_mat = {}
        for obj in matched:
            raw_mname = obj.data.materials[0].name if obj.data.materials else "CobotShellWhite"
            # Strip .001 suffixes if any
            base_mname = raw_mname.split(".")[0]
            if base_mname not in PBR_MATERIALS:
                base_mname = "CobotShellWhite"
            by_mat.setdefault(base_mname, []).append(obj)

        batches = []
        for mname, objs in by_mat.items():
            batch_start = current_vert_offset
            batch_verts = 0

            for obj in objs:
                bm = bmesh.new()
                bm.from_mesh(obj.data)
                bmesh.ops.triangulate(bm, faces=bm.faces)
                bm.faces.ensure_lookup_table()
                bm.verts.ensure_lookup_table()
                bm.normal_update()

                mw = obj.matrix_world
                rot3 = mw.to_3x3()

                for f in bm.faces:
                    fn = f.normal
                    if fn.length < 1e-6:
                        continue
                    #Rigid 180-deg Z rotation preserves right-handed winding!
                    for v in f.verts:
                        acc = Vector((0.0, 0.0, 0.0))
                        for lf in v.link_faces:
                            if fn.dot(lf.normal) >= cos_thresh:
                                acc += lf.normal
                        ln = acc.normalized() if acc.length > 1e-6 else fn

                        wco = mw @ v.co
                        wn = (rot3 @ ln).normalized()

                        # Transform Blender World -> Web Studio Local Pivot Frame (180-deg Z rotation)
                        xl = -wco.x - px
                        yl = (TURRET_Y - wco.y) - py
                        zl = wco.z - pz

                        nx = -wn.x
                        ny = -wn.y
                        nz = wn.z

                        float_chunks.append(struct.pack("<6f", xl, yl, zl, nx, ny, nz))
                        batch_verts += 1

                bm.free()

            if batch_verts > 0:
                pbr = PBR_MATERIALS[mname]
                batches.append({
                    "material": mname,
                    "color": pbr["color"],
                    "metallic": pbr["metallic"],
                    "roughness": pbr["roughness"],
                    "emission": pbr["emission"],
                    "ghost": pbr["ghost"],
                    "first": batch_start,
                    "count": batch_verts,
                })
                current_vert_offset += batch_verts

        manifest_links[g["id"]] = batches
        link_tris = sum(b["count"] for b in batches) // 3
        print(f"  [WEBGL SMOOTH EXPORT] {g['id']}: {link_tris} smooth tris across {len(batches)} material batches")

    bin_path = os.path.join(ASSETS_DIR, "cobot_6axis_smooth.bin")
    stl_vbo_path = os.path.join(STL_DIR, "cobot_6axis_vbo.stl")
    raw_bytes = b"".join(float_chunks)
    with open(bin_path, "wb") as bf:
        bf.write(raw_bytes)
    with open(stl_vbo_path, "wb") as sf:
        sf.write(raw_bytes)

    manifest_obj = {
        "totalVertices": current_vert_offset,
        "totalTriangles": current_vert_offset // 3,
        "strideBytes": 24,
        "links": manifest_links,
    }
    json_path = os.path.join(ASSETS_DIR, "cobot_6axis_smooth.json")
    js_man_path = r"c:\inetpub\Tool\js\cobotSmoothManifest.js"
    json_str = json.dumps(manifest_obj, indent=2)
    with open(json_path, "w", encoding="utf-8") as jf:
        jf.write(json_str)
    with open(js_man_path, "w", encoding="utf-8") as mf:
        mf.write("export const COBOT_SMOOTH_MANIFEST = " + json_str + ";\n")

    mb_size = os.path.getsize(bin_path) / (1024 * 1024)
    print(f"  [OK] Wrote {current_vert_offset // 3} full-resolution smooth triangles -> {bin_path} ({mb_size:.2f} MB)")


if __name__ == "__main__":
    main()
