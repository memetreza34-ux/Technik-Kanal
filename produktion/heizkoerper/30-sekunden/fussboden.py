import bpy, json, math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path

out = Path(__file__).parent
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 900
scene.render.resolution_y = 1600
scene.render.resolution_percentage = 100
scene.world.color = (.055, .058, .085)
scene.view_settings.view_transform = "AgX"

def mat(name, color, roughness=.5, metallic=0, emission=None):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if emission:
        shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = emission
    return material

def box(name, xyz, dimensions, material, radius=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=xyz)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(material)
    if radius:
        bevel = ob.modifiers.new("Kanten", "BEVEL")
        bevel.width = radius
        bevel.segments = 4
        ob.modifiers.new("Normalen", "WEIGHTED_NORMAL")
    return ob

wall = mat("Putz", (.19,.23,.27), .92)
wood = mat("Warmes Eichenholz", (.21,.084,.034), .5)
darkwood = mat("Dunkles Holz", (.081,.038,.019))
trim = mat("Fensterrahmen", (.53,.57,.60), .42)
seal = mat("Dichtung", (.024,.04,.055))
glass = mat("Kalte Scheibe", (.045,.13,.24), .18, .28, .10)
heat = mat("Emaille", (.68,.70,.65), .29, .16)
slot = mat("Lamellenschatten", (.04,.044,.045))
pipe = mat("Messing", (.42,.24,.093), .29, .65)
sky = mat("Fernlicht", (.09,.28,.66), emission=1.5)
room = mat("Warmer Lichtpunkt", (.69,.29,.085), emission=3)

box("Rückwand", (0,-.18,2), (9,.25,5), wall)
box("Boden", (0,2,-.08), (9,8,.16), wood)
for i in range(-10,11):
    box("Fuge", (i*.40,2,.002), (.004,8,.003), darkwood, 0)
box("Sockelleiste", (0,.01,.095), (9,.12,.19), trim)
box("Fensterausschnitt", (0,-.015,2.13), (2.66,.15,2.16), seal, .035)
box("Scheibe", (0,.069,2.14), (2.48,.026,2.0), glass, .011)
for x,z,sx,sz in [(-1.28,2.14,.11,2.10),(1.28,2.14,.11,2.10),(0,2.14,.081,2.10),(0,3.16,2.68,.125),(0,1.10,2.68,.125)]:
    box("Fensterprofil", (x,.13,z), (sx,.15,sz), trim, .023)
box("Fensterbank", (0,.19,1.072), (2.86,.42,.09), wood)
for i in range(13):
    x = -1.14 + i*.183
    z = 1.44 + ((i*11)%7)*.14
    box("Licht hinter der Scheibe", (x,.084,z), (.019,.002,.033), sky if i%4 else room, .003)
box("Heizkörper", (0,.405,.603), (2.10,.28,.67), heat, .06)
box("Gittersteg", (0,.43,.937), (1.98,.16,.017), slot, .007)
for i in range(26):
    x = -0.935 + i*.0748
    box("Lamelle", (x,.55,.603), (.048,.075,.596), heat, .023)
    box("Oberer Steg", (x,.43,.952), (.034,.166,.019), heat, .008)
box("Thermostatbasis", (1.083,.405,.816), (.10,.09,.09), pipe)
box("Thermostat", (1.177,.405,.816), (.15,.117,.117), trim, .044)
for x in (-.77,.88):
    box("Anschluss", (x,.35,.197), (.047,.055,.26), pipe, .017)
    box("Abdeckung", (x,.35,.07), (.092,.092,.03), trim, .01)

def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()

def area(name, xyz, color, energy, size, target):
    bpy.ops.object.light_add(type="AREA", location=xyz)
    light = bpy.context.object
    light.name = name
    light.data.color = color
    light.data.energy = energy
    light.data.shape = "DISK"
    light.data.size = size
    aim(light, target)

area("Blaue Nacht", (-2.35,1.10,3.39), (.26,.56,1), 420, 2.3, (0,.21,1.50))
area("Warmer Raum", (2.05,2.75,2.15), (1,.57,.23), 365, 2.7, (0,.3,.80))
area("Weiches Fülllicht", (.4,4.0,4.2), (.67,.78,1), 112, 3.6, (0,.4,1.5))

bpy.ops.object.camera_add(location=(3.55,9.3,2.49))
camera = bpy.context.object
camera.data.lens = 60
camera.data.sensor_fit = "HORIZONTAL"
aim(camera, (0,.26,1.68))
scene.camera = camera
bpy.context.view_layer.update()
paths = []
for lane in range(5):
    dx = (lane-2)*.145
    nodes = [
        (-.71+dx,.235,2.73),(-.74+dx,.244,2.42),(-.73+dx,.25,2.07),
        (-.69+dx,.28,1.72),(-.63+dx,.32,1.40),(-.54+dx,.50,1.19),
        (-.34+dx,.595,1.05),(-.08+dx,.65,1.01),(.17+dx,.72,1.12),
        (.36+dx,.78,1.37),(.46+dx,.86,1.65),(.53+dx,.93,1.96),
        (.67+dx,1.07,2.25),(.78+dx,1.25,2.50)
    ]
    screen = [world_to_camera_view(scene, camera, Vector(point)) for point in nodes]
    paths.append([[p.x, 1-p.y] for p in screen])
(out/"paths.json").write_text(json.dumps(paths))

sock = mat("Dunkelblaue Hausschuhe", (.038,.081,.12), .69)
sole = mat("Gummisohle", (.021,.027,.039), .86)
trouser = mat("Grauer Hosenstoff", (.065,.087,.11), .93)
for x,y in [(-1.06,1.58),(-1.45,1.71)]:
    slipper = box("Hausschuh", (x,y,.084), (.212,.37,.14), sock, .066)
    slipper.rotation_euler.z = -.26
    base = box("Sohle", (x,y,.026), (.219,.377,.041), sole, .019)
    base.rotation_euler.z = -.26
    leg = box("Hosenbein", (x,y+.108,.65), (.198,.194,1.18), trouser, .086)
    leg.rotation_euler.z = -.26
    box("Saum", (x,y+.108,.172), (.204,.203,.053), trouser, .022)
marker = world_to_camera_view(scene,camera,Vector((-1.18,1.38,.10)))
(out/"fuesse-punkt.json").write_text(json.dumps([marker.x,1-marker.y]))
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = str(out/"fussboden.png")
bpy.ops.render.render(write_still=True)
