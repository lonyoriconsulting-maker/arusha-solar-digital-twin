"""
solar_farm_10x10.py  -  Phase 2 / TASK 003: 10x10 procedural solar farm
Blender 4.2 (BLENDER_EEVEE_NEXT) | bpy, bmesh, mathutils, math, pathlib only

Run:
  & "C:\\Program Files\\Blender Foundation\\Blender 4.2\\blender.exe" --python "D:\\blender-3d\\projects\\03_solar_farm\\solar_farm_10x10.py"
Headless:
  & "C:\\Program Files\\Blender Foundation\\Blender 4.2\\blender.exe" -b --python "D:\\blender-3d\\projects\\03_solar_farm\\solar_farm_10x10.py"
"""

import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector, noise

# ----------------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------------
PROJECT_ROOT = Path(r"D:\blender-3d")
OUT_BLEND = PROJECT_ROOT / "projects" / "04_solar_digital_twin" / "solar_digital_twin.blend"
OUT_GLB = PROJECT_ROOT / "renders" / "final" / "solar_digital_twin.glb"
LAT_DEG = -3.3869              # Arusha, Tanzania
DAY_OF_YEAR = 339              # December 5
PANEL_RATED_KW = 0.45          # 450W per module (100 modules = 45 kW farm)
PREVIEW_DIR = PROJECT_ROOT / "renders" / "previews"
RENDER_PREVIEW = True          # False = build + save only

# Array
N_COLS, N_ROWS = 10, 10
COL_GAP = 0.6                  # E-W gap between panel ends (m), for maintenance/wiring
TILT_MAX_DEG = 35.0
DESIGN_MIN_SUN_ELEV_DEG = 20.0 # no inter-row shading above this sun elevation at max tilt
PAD_MARGIN = 8.0               # flat terrain margin around the array (fence/road space, Phase 4)

# Tracker geometry (metres) - same as Phase 1
BASE_SIZE = (0.6, 0.6, 0.1)
POST_HEIGHT = 1.25
POST_SECTION = 0.12
FRAME_SIZE = (2.0, 1.2, 0.05)
CELL_COLS, CELL_ROWS = 6, 4
FRAME_MARGIN = 0.04
CELL_GAP = 0.01
CELL_THICK = 0.004
LAMINATE_THICK = 0.002
TORQUE_RADIUS = 0.04

# Tilt animation (degrees at frames 1 / 60 / 120) - replaced by astronomy in Phase 3
TILT_KEYS = ((1, 12.0), (60, 35.0), (120, 12.0))

# Terrain
TERRAIN_HALF = 45.0            # 90 m x 90 m
TERRAIN_SEGMENTS = 120
TERRAIN_AMPLITUDE = 3.0


# ----------------------------------------------------------------------------
# LAYOUT MATH
# ----------------------------------------------------------------------------
def compute_row_pitch(chord, tilt_deg, min_sun_elev_deg):
    """Smallest row pitch (rounded up to 0.1 m) with no shading above min_sun_elev."""
    th = math.radians(tilt_deg)
    el = math.radians(min_sun_elev_deg)
    pitch = chord * math.cos(th) + chord * math.sin(th) / math.tan(el)
    return math.ceil(pitch * 10.0) / 10.0


def min_unshaded_elevation(pitch, chord, tilt_deg):
    """Sun elevation (deg) below which a row starts shading the next one."""
    th = math.radians(tilt_deg)
    gap = pitch - chord * math.cos(th)
    return math.degrees(math.atan2(chord * math.sin(th), gap))


# ----------------------------------------------------------------------------
# SCENE CLEANUP
# ----------------------------------------------------------------------------
def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    for datablocks in (bpy.data.meshes, bpy.data.materials, bpy.data.lights,
                       bpy.data.cameras, bpy.data.worlds):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


# ----------------------------------------------------------------------------
# NODE HELPERS
# ----------------------------------------------------------------------------
def node(nt, type_name, x, y, **props):
    n = nt.nodes.new(type_name)
    n.location = (x, y)
    for key, val in props.items():
        setattr(n, key, val)
    return n


def link(nt, out_socket, in_socket):
    nt.links.new(out_socket, in_socket)


def math_node(nt, op, x, y, a=None, b=None, c=None):
    n = node(nt, "ShaderNodeMath", x, y, operation=op)
    for idx, val in enumerate((a, b, c)):
        if val is not None:
            n.inputs[idx].default_value = val
    return n


def set_in(n, name, value):
    if name in n.inputs:
        n.inputs[name].default_value = value
    else:
        print(f"[warn] input '{name}' not found on {n.name}")


def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = node(nt, "ShaderNodeOutputMaterial", 1000, 0)
    bsdf = node(nt, "ShaderNodeBsdfPrincipled", 700, 0)
    link(nt, bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


# ----------------------------------------------------------------------------
# MATERIALS (Phase 1)
# ----------------------------------------------------------------------------
def make_metal(name, color, rough_base, rough_var, brush_scale):
    mat, nt, bsdf = new_material(name)
    tc = node(nt, "ShaderNodeTexCoord", -1300, 0)
    mp = node(nt, "ShaderNodeMapping", -1100, 0)
    mp.inputs["Scale"].default_value = brush_scale
    noise_tex = node(nt, "ShaderNodeTexNoise", -900, 0)
    noise_tex.inputs["Scale"].default_value = 6.0
    noise_tex.inputs["Detail"].default_value = 8.0
    noise_tex.inputs["Roughness"].default_value = 0.6
    link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    link(nt, mp.outputs["Vector"], noise_tex.inputs["Vector"])

    rough = math_node(nt, "MULTIPLY_ADD", -550, 200, None, rough_var, rough_base)
    link(nt, noise_tex.outputs["Fac"], rough.inputs[0])

    bump = node(nt, "ShaderNodeBump", -450, -150)
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.005
    link(nt, noise_tex.outputs["Fac"], bump.inputs["Height"])

    set_in(bsdf, "Base Color", (*color, 1.0))
    set_in(bsdf, "Metallic", 1.0)
    link(nt, rough.outputs["Value"], bsdf.inputs["Roughness"])
    link(nt, bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_noise_surface(name, c_dark, c_light, roughness, noise_scale,
                       bump_scale, bump_strength):
    mat, nt, bsdf = new_material(name)
    tc = node(nt, "ShaderNodeTexCoord", -1300, 0)
    n1 = node(nt, "ShaderNodeTexNoise", -1000, 200)
    n1.inputs["Scale"].default_value = noise_scale
    n1.inputs["Detail"].default_value = 12.0
    n1.inputs["Roughness"].default_value = 0.6
    ramp = node(nt, "ShaderNodeValToRGB", -700, 200)
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*c_dark, 1.0)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (*c_light, 1.0)
    link(nt, tc.outputs["Object"], n1.inputs["Vector"])
    link(nt, n1.outputs["Fac"], ramp.inputs["Fac"])

    n2 = node(nt, "ShaderNodeTexNoise", -1000, -150)
    n2.inputs["Scale"].default_value = bump_scale
    n2.inputs["Detail"].default_value = 6.0
    link(nt, tc.outputs["Object"], n2.inputs["Vector"])
    bump = node(nt, "ShaderNodeBump", -650, -150)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.01
    link(nt, n2.outputs["Fac"], bump.inputs["Height"])

    link(nt, ramp.outputs["Color"], bsdf.inputs["Base Color"])
    link(nt, bump.outputs["Normal"], bsdf.inputs["Normal"])
    set_in(bsdf, "Roughness", roughness)
    set_in(bsdf, "Specular IOR Level", 0.2)
    return mat


def make_pv_cell():
    mat, nt, bsdf = new_material("Mat_PV_Cell_Mono")
    tc = node(nt, "ShaderNodeTexCoord", -1900, 0)
    sep = node(nt, "ShaderNodeSeparateXYZ", -1700, 0)
    link(nt, tc.outputs["Generated"], sep.inputs["Vector"])

    m1 = math_node(nt, "MULTIPLY", -1500, 300, None, 3.0)
    link(nt, sep.outputs["X"], m1.inputs[0])
    w1 = math_node(nt, "WRAP", -1300, 300, None, 1.0, 0.0)
    link(nt, m1.outputs["Value"], w1.inputs[0])
    s1 = math_node(nt, "SUBTRACT", -1100, 300, None, 0.5)
    link(nt, w1.outputs["Value"], s1.inputs[0])
    a1 = math_node(nt, "ABSOLUTE", -900, 300)
    link(nt, s1.outputs["Value"], a1.inputs[0])
    busbar = math_node(nt, "LESS_THAN", -700, 300, None, 0.02)
    link(nt, a1.outputs["Value"], busbar.inputs[0])

    m2 = math_node(nt, "MULTIPLY", -1500, 0, None, 36.0)
    link(nt, sep.outputs["Y"], m2.inputs[0])
    w2 = math_node(nt, "WRAP", -1300, 0, None, 1.0, 0.0)
    link(nt, m2.outputs["Value"], w2.inputs[0])
    s2 = math_node(nt, "SUBTRACT", -1100, 0, None, 0.5)
    link(nt, w2.outputs["Value"], s2.inputs[0])
    a2 = math_node(nt, "ABSOLUTE", -900, 0)
    link(nt, s2.outputs["Value"], a2.inputs[0])
    fingers = math_node(nt, "LESS_THAN", -700, 0, None, 0.05)
    link(nt, a2.outputs["Value"], fingers.inputs[0])

    lines = math_node(nt, "MAXIMUM", -500, 150)
    link(nt, busbar.outputs["Value"], lines.inputs[0])
    link(nt, fingers.outputs["Value"], lines.inputs[1])

    objinfo = node(nt, "ShaderNodeObjectInfo", -1100, -350)
    blue = node(nt, "ShaderNodeMixRGB", -700, -350)
    blue.inputs["Color1"].default_value = (0.010, 0.028, 0.110, 1.0)
    blue.inputs["Color2"].default_value = (0.022, 0.055, 0.170, 1.0)
    link(nt, objinfo.outputs["Random"], blue.inputs["Fac"])

    final = node(nt, "ShaderNodeMixRGB", -300, 0)
    final.inputs["Color2"].default_value = (0.78, 0.80, 0.83, 1.0)
    link(nt, lines.outputs["Value"], final.inputs["Fac"])
    link(nt, blue.outputs["Color"], final.inputs["Color1"])

    rough = math_node(nt, "MULTIPLY_ADD", -300, 250, None, 0.28, 0.12)
    link(nt, lines.outputs["Value"], rough.inputs[0])

    link(nt, final.outputs["Color"], bsdf.inputs["Base Color"])
    link(nt, lines.outputs["Value"], bsdf.inputs["Metallic"])
    link(nt, rough.outputs["Value"], bsdf.inputs["Roughness"])
    set_in(bsdf, "Coat Weight", 0.5)
    set_in(bsdf, "Coat Roughness", 0.03)
    return mat


def make_laminate():
    mat, nt, bsdf = new_material("Mat_Laminate_Backsheet")
    set_in(bsdf, "Base Color", (0.008, 0.010, 0.018, 1.0))
    set_in(bsdf, "Roughness", 0.3)
    return mat


def build_materials():
    return {
        "aluminum": make_metal("Mat_Aluminum_Frame", (0.82, 0.83, 0.85), 0.28, 0.12, (2.0, 60.0, 2.0)),
        "steel": make_metal("Mat_Galvanized_Steel", (0.60, 0.62, 0.64), 0.38, 0.15, (3.0, 3.0, 40.0)),
        "concrete": make_noise_surface("Mat_Concrete_Base", (0.30, 0.30, 0.29), (0.52, 0.51, 0.48),
                                       0.9, 6.0, 90.0, 0.35),
        "soil": make_noise_surface("Mat_Ground_Laterite", (0.18, 0.07, 0.035), (0.34, 0.15, 0.07),
                                   0.95, 0.35, 8.0, 0.4),
        "laminate": make_laminate(),
        "cell": make_pv_cell(),
    }


# ----------------------------------------------------------------------------
# GEOMETRY HELPERS
# ----------------------------------------------------------------------------
def box_mesh(name, sx, sy, sz):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def tube_mesh_x(name, radius, length, segments=16):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments,
                          radius1=radius, radius2=radius, depth=length)
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0.0, 0.0, 0.0),
                     matrix=Matrix.Rotation(math.pi / 2.0, 3, "Y"))
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def add_object(name, data, coll, location, material=None):
    obj = bpy.data.objects.new(name, data)
    coll.objects.link(obj)
    obj.location = location
    if material is not None and data is not None:
        data.materials.append(material)
    return obj


def add_bevel(obj, width, segments=2):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"


# ----------------------------------------------------------------------------
# MASTER TRACKER COLLECTIONS (built once, instanced 100x)
# ----------------------------------------------------------------------------
def build_masters(scene, mats):
    """Returns (static_master, tilt_master, pivot_height)."""
    static_master = bpy.data.collections.new("MASTER_Tracker_Static")
    tilt_master = bpy.data.collections.new("MASTER_Tracker_Tilt")
    scene.collection.children.link(static_master)
    scene.collection.children.link(tilt_master)

    # Static part: origin at ground level under the post
    base = add_object("Ground_Base", box_mesh("Mesh_Base", *BASE_SIZE), static_master,
                      (0, 0, BASE_SIZE[2] / 2), material=mats["concrete"])
    add_bevel(base, 0.006)
    post_z0 = BASE_SIZE[2]
    post = add_object("Support_Post",
                      box_mesh("Mesh_Post", POST_SECTION, POST_SECTION, POST_HEIGHT),
                      static_master, (0, 0, post_z0 + POST_HEIGHT / 2), material=mats["steel"])
    add_bevel(post, 0.004)
    pivot_height = post_z0 + POST_HEIGHT

    # Tilting part: origin = hinge pivot (X axis)
    add_object("Torque_Tube", tube_mesh_x("Mesh_Torque", TORQUE_RADIUS, FRAME_SIZE[0]),
               tilt_master, (0, 0, 0), material=mats["steel"])

    frame_z = TORQUE_RADIUS + FRAME_SIZE[2] / 2
    frame_top = frame_z + FRAME_SIZE[2] / 2
    frame = add_object("Panel_Frame", box_mesh("Mesh_Frame", *FRAME_SIZE), tilt_master,
                       (0, 0, frame_z), material=mats["aluminum"])
    add_bevel(frame, 0.004)

    lam_w = FRAME_SIZE[0] - 2 * FRAME_MARGIN
    lam_h = FRAME_SIZE[1] - 2 * FRAME_MARGIN
    lam_z = frame_top + LAMINATE_THICK / 2
    add_object("Panel_Laminate", box_mesh("Mesh_Laminate", lam_w, lam_h, LAMINATE_THICK),
               tilt_master, (0, 0, lam_z), material=mats["laminate"])

    pitch_x = lam_w / CELL_COLS
    pitch_y = lam_h / CELL_ROWS
    cell_mesh = box_mesh("Mesh_Solar_Cell", pitch_x - CELL_GAP, pitch_y - CELL_GAP, CELL_THICK)
    cell_mesh.materials.append(mats["cell"])
    cell_z = lam_z + LAMINATE_THICK / 2 + CELL_THICK / 2
    for r in range(CELL_ROWS):
        for c in range(CELL_COLS):
            x = -lam_w / 2 + pitch_x * (c + 0.5)
            y = -lam_h / 2 + pitch_y * (r + 0.5)
            add_object(f"Solar_Cell_R{r + 1}C{c + 1}", cell_mesh, tilt_master, (x, y, cell_z))

    return static_master, tilt_master, pivot_height


# ----------------------------------------------------------------------------
# SYNCHRONIZED TRACKING (one controller drives all pivots)
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# PHASE 3: SOLAR ASTRONOMY & BACKTRACKING DIGITAL TWIN
# ----------------------------------------------------------------------------
def solar_position(lat_deg, day_of_year, solar_hour):
    """Returns (elevation_deg, azimuth_deg_from_north_cw) for local solar time."""
    lat = math.radians(lat_deg)
    decl = math.radians(23.44 * math.sin(math.radians((360.0 / 365.0) * (day_of_year - 81))))
    ha = math.radians(15.0 * (solar_hour - 12.0))
    sin_el = math.sin(lat) * math.sin(decl) + math.cos(lat) * math.cos(decl) * math.cos(ha)
    el = math.asin(max(-1.0, min(1.0, sin_el)))
    cos_az = (math.sin(decl) - math.sin(el) * math.sin(lat)) / max(1e-6, math.cos(el) * math.cos(lat))
    az = math.acos(max(-1.0, min(1.0, cos_az)))
    if solar_hour > 12.0:
        az = 2.0 * math.pi - az
    return math.degrees(el), math.degrees(az)


def compute_tracker_tilt(el_deg, az_deg, chord, pitch_y, max_tilt_deg):
    """Optimal X-axis tilt (deg) with anti-shading backtracking."""
    if el_deg <= 0.5:
        return 0.0
    el = math.radians(el_deg)
    az = math.radians(az_deg)
    # Sun vector in Blender world (+X=East, +Y=North, +Z=Up)
    sy = math.cos(el) * math.cos(az)
    sz = math.sin(el)
    ideal_rad = math.atan2(-sy, sz)
    ideal_deg = max(-max_tilt_deg, min(max_tilt_deg, math.degrees(ideal_rad)))
    # Backtracking: flatten tilt if shadow from adjacent row would overlap
    min_el = min_unshaded_elevation(pitch_y, chord, abs(ideal_deg))
    if el_deg < min_el and min_el > 0.5:
        scale = max(0.0, el_deg / min_el)
        ideal_deg *= scale
    return ideal_deg


def sun_direction_to_euler(el_deg, az_deg):
    """Converts solar elevation/azimuth to Blender Sun_Light Euler rotation."""
    el = math.radians(max(1.0, el_deg))
    az = math.radians(az_deg)
    sun_vec = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    return (-sun_vec).to_track_quat("-Z", "Y").to_euler("XYZ")


def animate_digital_twin(scene, controller, sun_obj, chord, pitch_y):
    """Keyframes Sun_Light & Tracker_Array_Control from 06:00 to 18:00 and prints telemetry."""
    telemetry = []
    for step in range(13):
        hour = 6.0 + step
        frame = 1 + step * 10 if step < 12 else 120
        el_deg, az_deg = solar_position(LAT_DEG, DAY_OF_YEAR, hour)
        tilt_deg = compute_tracker_tilt(el_deg, az_deg, chord, pitch_y, TILT_MAX_DEG)

        controller.rotation_euler.x = math.radians(tilt_deg)
        controller.keyframe_insert(data_path="rotation_euler", index=0, frame=frame)

        sun_obj.rotation_euler = sun_direction_to_euler(el_deg, az_deg)
        sun_obj.keyframe_insert(data_path="rotation_euler", frame=frame)

        # Estimate farm output (kW) using cosine incidence + atmospheric airmass factor
        irr_factor = max(0.0, math.sin(math.radians(el_deg))) ** 0.85
        kw = (N_COLS * N_ROWS) * PANEL_RATED_KW * irr_factor
        telemetry.append((frame, hour, el_deg, az_deg, tilt_deg, kw))
    return telemetry


def build_controller(farm_coll, y_front):
    ctrl = bpy.data.objects.new("Tracker_Array_Control", None)
    ctrl.empty_display_type = "ARROWS"
    ctrl.empty_display_size = 1.5
    farm_coll.objects.link(ctrl)
    ctrl.location = (0.0, y_front, 0.0)
    ctrl.rotation_mode = "XYZ"
    for frame_no, deg in TILT_KEYS:
        ctrl.rotation_euler.x = math.radians(deg)
        ctrl.keyframe_insert(data_path="rotation_euler", index=0, frame=frame_no)
    return ctrl


def add_tilt_driver(obj, controller):
    fcurve = obj.driver_add("rotation_euler", 0)
    drv = fcurve.driver
    drv.type = "AVERAGE"
    var = drv.variables.new()
    var.name = "tilt"
    var.type = "SINGLE_PROP"
    tgt = var.targets[0]
    tgt.id_type = "OBJECT"
    tgt.id = controller
    tgt.data_path = "rotation_euler[0]"


def make_instance(name, collection, farm_coll, location, size):
    obj = bpy.data.objects.new(name, None)
    obj.instance_type = "COLLECTION"
    obj.instance_collection = collection
    obj.empty_display_size = size
    farm_coll.objects.link(obj)
    obj.location = location
    obj.rotation_mode = "XYZ"
    return obj


def build_array(farm_coll, static_master, tilt_master, pivot_height,
                pitch_x, pitch_y, controller):
    tilts = []
    for j in range(N_ROWS):
        y = (j - (N_ROWS - 1) / 2.0) * pitch_y
        for i in range(N_COLS):
            x = (i - (N_COLS - 1) / 2.0) * pitch_x
            tag = f"R{j + 1:02d}_C{i + 1:02d}"
            make_instance(f"Tracker_{tag}_Static", static_master, farm_coll, (x, y, 0.0), 0.2)
            tilt = make_instance(f"Tracker_{tag}_Tilt", tilt_master, farm_coll,
                                 (x, y, pivot_height), 0.2)
            add_tilt_driver(tilt, controller)
            tilts.append(tilt)
    return tilts


# ----------------------------------------------------------------------------
# TERRAIN
# ----------------------------------------------------------------------------
def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def terrain_height(x, y, pad_x, pad_y):
    dx = max(abs(x) - pad_x, 0.0)
    dy = max(abs(y) - pad_y, 0.0)
    blend = smoothstep(0.0, 14.0, math.hypot(dx, dy))
    n1 = noise.noise(Vector((x * 0.035, y * 0.035, 1.7)))
    n2 = noise.noise(Vector((x * 0.18, y * 0.18, 5.3)))
    rise = (n1 * 0.5 + 0.5) * TERRAIN_AMPLITUDE + n2 * 0.15
    return -0.01 + blend * rise


def build_terrain(coll, mat, pad_x, pad_y):
    seg = TERRAIN_SEGMENTS
    step = 2.0 * TERRAIN_HALF / seg
    bm = bmesh.new()
    grid = []
    for j in range(seg + 1):
        row = []
        y = -TERRAIN_HALF + j * step
        for i in range(seg + 1):
            x = -TERRAIN_HALF + i * step
            row.append(bm.verts.new((x, y, terrain_height(x, y, pad_x, pad_y))))
        grid.append(row)
    for j in range(seg):
        for i in range(seg):
            face = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
            face.smooth = True
    mesh = bpy.data.meshes.new("Mesh_Terrain")
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return add_object("Terrain_Ground", mesh, coll, (0, 0, 0), material=mat)


# ----------------------------------------------------------------------------
# ENVIRONMENT, CAMERAS, RENDER SETTINGS
# ----------------------------------------------------------------------------
def make_camera(scene, coll, name, location, target, lens):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    cam_data.clip_end = 500.0
    cam = bpy.data.objects.new(name, cam_data)
    coll.objects.link(cam)
    cam.location = location
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    return cam


def make_target(coll, name, location):
    t = bpy.data.objects.new(name, None)
    t.empty_display_type = "PLAIN_AXES"
    t.empty_display_size = 0.3
    coll.objects.link(t)
    t.location = location
    return t


def build_environment(scene, coll, pitch_y):
    world = bpy.data.worlds.new("World_Farm")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.42, 0.60, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    scene.world = world

    sun_data = bpy.data.lights.new("Sun_Light", "SUN")
    sun_data.energy = 4.0
    sun_data.angle = math.radians(0.526)
    sun = bpy.data.objects.new("Sun_Light", sun_data)
    coll.objects.link(sun)
    sun.location = (0, -20, 40)
    sun.rotation_euler = (math.radians(55), 0.0, math.radians(-25))

    center = make_target(coll, "Target_Farm_Center", (0, 0, 0.5))
    y_front = -(N_ROWS - 1) / 2.0 * pitch_y
    closeup_target = make_target(coll, "Target_Closeup", (0, y_front + pitch_y * 1.5, 1.4))
    cam_over = make_camera(scene, coll, "Camera_Overview", (22.0, -44.0, 17.0), center, 40)
    cam_close = make_camera(scene, coll, "Camera_Closeup", (4.5, y_front - 6.5, 2.4),
                            closeup_target, 35)
    scene.camera = cam_over

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    try:
        scene.eevee.taa_render_samples = 48
        scene.eevee.use_raytracing = True
    except AttributeError as exc:
        print(f"[warn] EEVEE setting skipped: {exc}")
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        pass
    scene.frame_start = 1
    scene.frame_end = 120
    return cam_over, cam_close


def hide_masters(*collections):
    layer_root = bpy.context.view_layer.layer_collection
    for coll in collections:
        lc = layer_root.children.get(coll.name)
        if lc is not None:
            lc.exclude = True     # excluded collections can still be instanced


# ----------------------------------------------------------------------------
# MAIN
# ----------------------------------------------------------------------------
def main():
    clear_scene()
    scene = bpy.context.scene

    chord = FRAME_SIZE[1]
    pitch_x = FRAME_SIZE[0] + COL_GAP
    pitch_y = compute_row_pitch(chord, TILT_MAX_DEG, DESIGN_MIN_SUN_ELEV_DEG)
    farm_w = (N_COLS - 1) * pitch_x + FRAME_SIZE[0]
    farm_d = (N_ROWS - 1) * pitch_y + chord
    pad_x = farm_w / 2.0 + PAD_MARGIN
    pad_y = farm_d / 2.0 + PAD_MARGIN

    mats = build_materials()
    farm_coll = bpy.data.collections.new("Solar_Farm")
    scene.collection.children.link(farm_coll)

    static_master, tilt_master, pivot_height = build_masters(scene, mats)
    y_front = -(N_ROWS - 1) / 2.0 * pitch_y - 3.0
    controller = build_controller(farm_coll, y_front)
    tilts = build_array(farm_coll, static_master, tilt_master, pivot_height,
                        pitch_x, pitch_y, controller)
    build_terrain(farm_coll, mats["soil"], pad_x, pad_y)
    cam_over, cam_close = build_environment(scene, farm_coll, pitch_y)
    sun_obj = bpy.data.objects['Sun_Light']
    telemetry = animate_digital_twin(scene, controller, sun_obj, chord, pitch_y)
    hide_masters(static_master, tilt_master)

    scene.frame_set(60)
    bpy.context.view_layer.update()

    OUT_BLEND.parent.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    

    # ---- report ----
    depsgraph = bpy.context.evaluated_depsgraph_get()
    tilt_deg = math.degrees(tilts[0].evaluated_get(depsgraph).rotation_euler.x)
    drivers = sum(1 for o in bpy.data.objects if o.animation_data and o.animation_data.drivers)
    instances = sum(1 for o in bpy.data.objects if o.instance_type == "COLLECTION")
    print("=" * 60)
    print(f"[OK] Saved: {OUT_BLEND}")
    print(f"[OK] Trackers: {len(tilts)} | instance empties: {instances} | drivers: {drivers}")
    print(f"[OK] Mesh datablocks: {len(bpy.data.meshes)} | cell mesh users: "
          f"{bpy.data.meshes['Mesh_Solar_Cell'].users}")
    print(f"[OK] Pitch X: {pitch_x:.2f} m | Pitch Y (rows): {pitch_y:.2f} m | "
          f"farm footprint: {farm_w:.1f} x {farm_d:.1f} m")
    print(f"[OK] Shading starts below sun elevation {min_unshaded_elevation(pitch_y, chord, TILT_MAX_DEG):.1f} deg "
          f"(design target {DESIGN_MIN_SUN_ELEV_DEG:.0f} deg)")
    print(f"[OK] Tilt at frame 60 (evaluated): {tilt_deg:.1f} deg")
    print("=" * 60)

    print("\n--- ARUSHA DIGITAL TWIN TELEMETRY (DEC 5 | -3.39 S, 36.68 E) ---")
    print("Frame | Hour  | Sun Elev | Sun Azim | Tracker Tilt | Est. Output")
    for fr, hr, el, az, tl, kw in telemetry:
        print(f" {fr:3d}  | {int(hr):02d}:00 |  {el:6.1f}° |  {az:6.1f}° |    {tl:+6.1f}°   |  {kw:5.1f} kW")
    print("=" * 60)

    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
    OUT_GLB.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(OUT_GLB), export_format="GLB", export_animations=True)
    print(f"[OK] Real-Time XR/Web Asset Exported: {OUT_GLB}")

    if RENDER_PREVIEW:
        for label, cam in (("overview", cam_over), ("closeup", cam_close)):
            scene.camera = cam
            scene.render.filepath = str(PREVIEW_DIR / f"solar_farm_{label}.png")
            bpy.ops.render.render(write_still=True)
            print(f"[OK] Preview: {scene.render.filepath}")


if __name__ == "__main__":
    main()

