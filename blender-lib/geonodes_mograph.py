"""
Wisonaut Geometry Nodes Motion Graphics Library (Blender 5.2+)

Inspiriert von Ducky 3D's Cinema-4D-Style Geometry-Nodes-Systemen:
- Proximity-Reactive Beveled Tile Grid (wie Apple Keynote / C4D MoGraph Fields)
- 4D-Noise Animated Tech Dot Matrix (wie Kurzgesagt / Vox / Tech-Stage-Backdrops)
- Real CC0 GLTF/GLB Asset Importer + Auto-Normalize (Boden + Bounding-Box-Skalierung)

Reiner Code, 0 Credits, lauffähig in Blender 5.2+ (Cycles & EEVEE).
"""

import math
import os
import bpy
from mathutils import Vector


def _ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def _link_exclusively(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def _create_beveled_tile_prototype(name, size=0.18, height=0.055, bevel_width=0.014, material=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -50.0))
    tile = bpy.context.active_object
    tile.name = name
    tile.scale = (size, size, height)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    bev = tile.modifiers.new("TileBevel", "BEVEL")
    bev.width = bevel_width
    bev.segments = 3
    bev.limit_method = "NONE"

    for poly in tile.data.polygons:
        poly.use_smooth = True

    if material is not None:
        tile.data.materials.clear()
        tile.data.materials.append(material)

    tile.hide_viewport = True
    tile.hide_render = True
    return tile


def create_proximity_tile_material(
    name="Wisonaut_ProximityTile_Mat",
    base_color=(0.045, 0.060, 0.085, 1.0),
    active_color=(0.06, 0.62, 1.0, 1.0),
    emission_strength=2.6,
    attr_name="prox_factor",
):
    """Shader, der das gespeicherte Geometry-Nodes-Attribut `prox_factor` liest,
    um Kacheln in der Nähe des Effectors aufleuchten und farblich shiften zu lassen."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (620, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    bsdf.inputs["Metallic"].default_value = 0.25
    bsdf.inputs["Roughness"].default_value = 0.28
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.45
        bsdf.inputs["Coat Roughness"].default_value = 0.12

    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.location = (-420, 100)
    attr.attribute_name = attr_name

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-160, 140)
    ramp.color_ramp.elements[0].position = 0.05
    ramp.color_ramp.elements[0].color = base_color
    ramp.color_ramp.elements[1].position = 0.88
    ramp.color_ramp.elements[1].color = active_color

    math_em = nt.nodes.new("ShaderNodeMath")
    math_em.operation = "MULTIPLY"
    math_em.location = (20, -120)
    math_em.inputs[1].default_value = emission_strength

    nt.links.new(attr.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(attr.outputs["Fac"], math_em.inputs[0])
    nt.links.new(math_em.outputs["Value"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_geonodes_proximity_tiles(
    name="GeoNodes_ProximityTiles",
    size_x=4.6,
    size_y=4.6,
    count_x=22,
    count_y=22,
    tile_size=0.185,
    tile_height=0.06,
    lift_height=0.22,
    proximity_radius=1.35,
    effector_location=(0.0, 0.0, 0.35),
    noise_amp=0.045,
    location=(0.0, 0.0, 0.0),
    base_color=(0.045, 0.060, 0.088, 1.0),
    active_color=(0.06, 0.65, 1.0, 1.0),
    emission_strength=2.2,
    collection_name="MoGraph_GeoNodes",
):
    """
    Erzeugt ein echtes Ducky-3D-Geometry-Nodes-Raster aus abgerundeten 3D-Kacheln,
    die per `GeometryNodeProximity` (Abstand zu einem Effector-Objekt) + 4D-Noise
    sanft anheben, skalieren und über ein gespeichertes Attribut (`prox_factor`)
    im Shader aufleuchten.

    Gibt `(grid_obj, effector_obj, noise_w_input_socket_or_node)` zurück.
    """
    col = _ensure_collection(collection_name)

    # 1. Effector-Target (kleine unsichtbare Referenz-Sphere, animierbar!)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.08, location=effector_location)
    effector = bpy.context.active_object
    effector.name = f"{name}_Effector"
    effector.hide_render = True
    effector.display_type = "WIRE"
    _link_exclusively(effector, col)

    # 2. Kachel-Prototyp mit Proximity-Shader
    tile_mat = create_proximity_tile_material(
        name=f"{name}_Mat",
        base_color=base_color,
        active_color=active_color,
        emission_strength=emission_strength,
        attr_name="prox_factor",
    )
    proto = _create_beveled_tile_prototype(
        name=f"{name}_TileProto",
        size=tile_size,
        height=tile_height,
        bevel_width=tile_size * 0.08,
        material=tile_mat,
    )
    _link_exclusively(proto, col)

    # 3. Host-Objekt mit Geometry-Nodes-Modifier
    mesh = bpy.data.meshes.new(f"{name}_HostMesh")
    host = bpy.data.objects.new(name, mesh)
    host.location = location
    col.objects.link(host)

    mod = host.modifiers.new(name="Wisonaut_MoGraph_GeoNodes", type="NODES")
    ng = bpy.data.node_groups.new(name=f"{name}_Tree", type="GeometryNodeTree")
    mod.node_group = ng

    # Interface (Blender 4.0+/5.2 API)
    ng.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    nodes = ng.nodes
    links = ng.links

    n_out = nodes.new("NodeGroupOutput")
    n_out.location = (1150, 0)

    n_grid = nodes.new("GeometryNodeMeshGrid")
    n_grid.location = (-780, 120)
    n_grid.inputs["Size X"].default_value = size_x
    n_grid.inputs["Size Y"].default_value = size_y
    n_grid.inputs["Vertices X"].default_value = count_x
    n_grid.inputs["Vertices Y"].default_value = count_y

    n_obj_eff = nodes.new("GeometryNodeObjectInfo")
    n_obj_eff.location = (-780, -180)
    n_obj_eff.transform_space = "RELATIVE"
    n_obj_eff.inputs["Object"].default_value = effector

    n_prox = nodes.new("GeometryNodeProximity")
    n_prox.location = (-520, -160)
    n_prox.target_element = "FACES"

    # Distanz [0 .. proximity_radius] → Faktor [1.0 .. 0.0] mit Smoothstep!
    n_map = nodes.new("ShaderNodeMapRange")
    n_map.location = (-280, -140)
    n_map.interpolation_type = "SMOOTHERSTEP"
    n_map.clamp = True
    n_map.inputs["From Min"].default_value = 0.0
    n_map.inputs["From Max"].default_value = proximity_radius
    n_map.inputs["To Min"].default_value = 1.0
    n_map.inputs["To Max"].default_value = 0.0

    # Sanftes 4D-Noise für lebendige organische Mikro-Bewegung
    n_pos = nodes.new("GeometryNodeInputPosition")
    n_pos.location = (-780, -440)

    n_noise = nodes.new("ShaderNodeTexNoise")
    n_noise.location = (-520, -420)
    n_noise.noise_dimensions = "4D"
    n_noise.inputs["Scale"].default_value = 0.85
    n_noise.inputs["Detail"].default_value = 2.0
    n_noise.inputs["W"].default_value = 0.35

    n_noise_sub = nodes.new("ShaderNodeMath")
    n_noise_sub.operation = "SUBTRACT"
    n_noise_sub.location = (-280, -420)
    n_noise_sub.inputs[1].default_value = 0.5

    n_noise_mul = nodes.new("ShaderNodeMath")
    n_noise_mul.operation = "MULTIPLY"
    n_noise_mul.location = (-80, -420)
    n_noise_mul.inputs[1].default_value = noise_amp * 2.0

    # Z-Lift = prox_factor * lift_height + noise_z
    n_lift_mul = nodes.new("ShaderNodeMath")
    n_lift_mul.operation = "MULTIPLY"
    n_lift_mul.location = (-60, -140)
    n_lift_mul.inputs[1].default_value = lift_height

    n_z_add = nodes.new("ShaderNodeMath")
    n_z_add.operation = "ADD"
    n_z_add.location = (140, -180)

    n_comb_off = nodes.new("ShaderNodeCombineXYZ")
    n_comb_off.location = (320, -180)

    n_set_pos = nodes.new("GeometryNodeSetPosition")
    n_set_pos.location = (280, 120)

    # Instanz-Skalierung: in Effector-Nähe leicht größer (0.86 → 1.06)
    n_scale_map = nodes.new("ShaderNodeMapRange")
    n_scale_map.location = (120, -420)
    n_scale_map.interpolation_type = "SMOOTHSTEP"
    n_scale_map.inputs["From Min"].default_value = 0.0
    n_scale_map.inputs["From Max"].default_value = 1.0
    n_scale_map.inputs["To Min"].default_value = 0.84
    n_scale_map.inputs["To Max"].default_value = 1.05

    n_comb_scale = nodes.new("ShaderNodeCombineXYZ")
    n_comb_scale.location = (320, -420)

    # Kachel-Instanzen auf Grid-Punkten
    n_proto_info = nodes.new("GeometryNodeObjectInfo")
    n_proto_info.location = (140, 340)
    n_proto_info.inputs["Object"].default_value = proto

    n_inst = nodes.new("GeometryNodeInstanceOnPoints")
    n_inst.location = (540, 120)

    # Store `prox_factor` auf den Instanzen + Realize für ShaderNodeAttribute!
    n_store = nodes.new("GeometryNodeStoreNamedAttribute")
    n_store.location = (760, 120)
    n_store.data_type = "FLOAT"
    n_store.domain = "INSTANCE"
    n_store.inputs["Name"].default_value = "prox_factor"

    n_realize = nodes.new("GeometryNodeRealizeInstances")
    n_realize.location = (960, 120)

    # Links verbinden
    links.new(n_obj_eff.outputs["Geometry"], n_prox.inputs["Geometry"])
    links.new(n_prox.outputs["Distance"], n_map.inputs["Value"])

    links.new(n_pos.outputs["Position"], n_noise.inputs["Vector"])
    links.new(n_noise.outputs["Fac"], n_noise_sub.inputs[0])
    links.new(n_noise_sub.outputs["Value"], n_noise_mul.inputs[0])

    links.new(n_map.outputs["Result"], n_lift_mul.inputs[0])
    links.new(n_lift_mul.outputs["Value"], n_z_add.inputs[0])
    links.new(n_noise_mul.outputs["Value"], n_z_add.inputs[1])
    links.new(n_z_add.outputs["Value"], n_comb_off.inputs["Z"])

    links.new(n_grid.outputs["Mesh"], n_set_pos.inputs["Geometry"])
    links.new(n_comb_off.outputs["Vector"], n_set_pos.inputs["Offset"])

    links.new(n_map.outputs["Result"], n_scale_map.inputs["Value"])
    links.new(n_scale_map.outputs["Result"], n_comb_scale.inputs["X"])
    links.new(n_scale_map.outputs["Result"], n_comb_scale.inputs["Y"])
    links.new(n_scale_map.outputs["Result"], n_comb_scale.inputs["Z"])

    links.new(n_set_pos.outputs["Geometry"], n_inst.inputs["Points"])
    links.new(n_proto_info.outputs["Geometry"], n_inst.inputs["Instance"])
    links.new(n_comb_scale.outputs["Vector"], n_inst.inputs["Scale"])

    links.new(n_inst.outputs["Instances"], n_store.inputs["Geometry"])
    links.new(n_map.outputs["Result"], n_store.inputs["Value"])

    links.new(n_store.outputs["Geometry"], n_realize.inputs["Geometry"])
    links.new(n_realize.outputs["Geometry"], n_out.inputs["Geometry"])

    return host, effector, n_noise


def import_cc0_model(
    gltf_path,
    target_height=1.2,
    location=(0.0, 0.0, 0.0),
    rotation_z_deg=0.0,
    collection_name="CC0_Hero_Assets",
):
    """
    Importiert ein echtes CC0/Sketchfab/CAD `.gltf`/`.glb`-Modell in Blender,
    gruppiert alle Teil-Meshes sauber unter einem Parent-Empty, normalisiert die
    Höhe auf `target_height` und setzt die Unterkante exakt auf `location[2]`.
    """
    if not os.path.exists(gltf_path):
        raise FileNotFoundError(f"GLTF/GLB nicht gefunden: {gltf_path}")

    col = _ensure_collection(collection_name)
    before = set(bpy.data.objects)

    bpy.ops.import_scene.gltf(filepath=gltf_path)
    imported = [obj for obj in bpy.data.objects if obj not in before]
    if not imported:
        raise RuntimeError(f"Keine Objekte aus {gltf_path} importiert.")

    # Root-Empty erstellen
    root_name = f"CC0_{os.path.splitext(os.path.basename(gltf_path))[0]}"
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    col.objects.link(root)

    top_level = [o for o in imported if o.parent is None]
    for obj in imported:
        _link_exclusively(obj, col)
    for obj in top_level:
        obj.parent = root

    bpy.context.view_layer.update()

    # World-Bounding-Box aller importierten Meshes berechnen
    mesh_objs = [o for o in imported if o.type == "MESH"]
    xs, ys, zs = [], [], []
    for mo in mesh_objs:
        for corner in mo.bound_box:
            w = mo.matrix_world @ Vector(corner)
            xs.append(w.x)
            ys.append(w.y)
            zs.append(w.z)

    if xs and ys and zs:
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        min_z, max_z = min(zs), max(zs)
        curr_h = max(max_z - min_z, 1e-4)
        scale_fac = target_height / curr_h
        cx = (min_x + max_x) * 0.5
        cy = (min_y + max_y) * 0.5

        for obj in top_level:
            obj.location.x -= cx
            obj.location.y -= cy
            obj.location.z -= min_z

        root.scale = (scale_fac, scale_fac, scale_fac)

    root.location = location
    root.rotation_euler = (0.0, 0.0, math.radians(rotation_z_deg))
    bpy.context.view_layer.update()
    return root, imported
