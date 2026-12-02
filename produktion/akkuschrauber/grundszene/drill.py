
import bpy
import math
import os
import random
import sys
from pathlib import Path
from math import sin, cos, pi
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
utility_source=Path('/tmp/technik-motor/motor.py').read_text()
utility_start=utility_source.index('def material(')
utility_end=utility_source.index('# Workshop')
exec(utility_source[utility_start:utility_end])

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(3503)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x=720
scene.render.resolution_y=1280
scene.render.resolution_percentage=100
scene.render.fps=30
scene.frame_start,scene.frame_end=1,450
scene.render.image_settings.file_format='JPEG'
scene.render.image_settings.quality=96
scene.render.use_compositing=False
scene.render.threads_mode='FIXED'
scene.render.threads=6
scene.eevee.taa_render_samples=10
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.05
world=bpy.data.worlds.new('Workshop shadows')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(.037,.064,.11,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=.28
scene.world=world

abs_yellow=material('Textured amber body',(.78,.315,.026),.13,.36,texture=125)
abs_dark=material('Tool grip elastomer',(.021,.026,.029),.035,.61,texture=110)
abs_grey=material('Collar moulding',(.075,.084,.088),.09,.38,texture=82)
edge_metal=material('Hardened milled steel',(.34,.43,.47),.81,.30,texture=66)
spring_steel=material('Zinc plated steel',(.54,.62,.69),.74,.26,texture=64)
black_steel=material('Blackened gear casing',(.053,.074,.090),.68,.40,texture=90)
laminated=material('Laminated stator stack',(.101,.132,.163),.77,.37,texture=66)
satin=material('Satin bronze sun gear',(.72,.32,.075),.69,.33,texture=90)
brass=material('Warm machined gear',(.57,.30,.094),.73,.34,texture=83)
copper_plain=material('Lacquered copper',(.63,.238,.062),.73,.32)
blue_pole=material('South pole satin blue',(.023,.26,.54),.22,.34)
red_pole=material('North pole burnt red',(.60,.085,.036),.23,.37)
white_ink=material('White engraved ink',(.75,.80,.84),.10,.5)
dark_ink=material('Dark engraved ink',(.035,.050,.062),.0,.52)
field_cyan=material('Lit field line',(.027,.56,1),0,.3,2.8)
field_light=material('Lit current bead',(.09,.67,1),0,.28,4.3)
orange_glow=material('Warm motion tracer',(1,.48,.074),0,.35,3.2)
screen_green=material('Power-status LED',(.13,.8,.43),0,.37,2.5)
oak=material('Smoothed natural oak',(.36,.19,.085),.015,.54,texture=4.8,grain=(.43,8.9,2.8))
oak_end=material('Oak endgrain',(.22,.108,.046),.01,.57,texture=9,grain=(1,5.4,7.9))
bench=material('Dark workshop table',(.08,.045,.026),.04,.58,texture=5.5,grain=(.3,8,5.2))
wall=material('Blue-grey panel wall',(.026,.047,.067),.02,.76,texture=7)
shelf=material('Industrial rubber blue',(.042,.075,.095),.14,.58,texture=15)
bulb=material('Warm LED panel',(1,.47,.13),0,.23,3.6)
blue_window=material('Cool window',(.034,.128,.28),.17,.28,.2)
shaving=material('Wood curl',(.62,.37,.17),.0,.54,texture=10)
phase_colors=((.05,.59,1),(.96,.35,.055),(.62,.13,1))
phase_mats=[]
for index, color in enumerate(phase_colors):
    mat=copper_plain.copy()
    mat.name='Phase '+str(index+1)
    emission=mat.node_tree.nodes.get('Principled BSDF').inputs
    emission['Emission Color'].default_value=(*color,1)
    phase_mats.append((mat,emission['Emission Strength']))

def merge(parent,name,members):
    if len(members)<2:
        return
    bpy.ops.object.select_all(action='DESELECT')
    for member in members:
        member.select_set(True)
    bpy.context.view_layer.objects.active=next(obj for obj in members if obj.type=='MESH')
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    group=bpy.context.object
    group.name=name
    group.parent=parent

def hmesh(name,rows,angles,mat,parent):
    points=[(r*cos(a),y,r*sin(a)) for y,r in rows for a in angles]
    n=len(angles)
    faces=[]
    for j in range(len(rows)-1):
        for i in range(n-1):
            k=j*n+i
            faces.append((k,k+n,k+n+1,k+1))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(points,[],faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth=True
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    finish(obj,name,mat,parent)
    mod=obj.modifiers.new('Case thickness','SOLIDIFY')
    mod.thickness=.034
    bevel(obj,.016,2)
    return obj

def discgear(name,n,r,front,back,mat,parent,internal=False):
    outline=[]
    for tooth in range(n):
        for f,on in ((0,0),(.15,0),(.26,1),(.67,1),(.78,0)):
            a=2*pi*(tooth+f)/n
            if internal:
                outer,inner=r+.104,r+(.019 if not on else -.013)
            else:
                outer,inner=r+(.014 if on else -.014),r*.37
            outline.append((a,outer,inner))
    vertices=[]
    for a,r_out,r_in in outline:
        vertices.extend([(rad*cos(a),y,rad*sin(a)) for rad,y in ((r_out,front),(r_in,front),(r_out,back),(r_in,back))])
    faces=[]
    for i in range(len(outline)):
        a,b=4*i,4*((i+1)%len(outline))
        faces.extend(((a,b,b+1,a+1),(a+2,a+3,b+3,b+2),(a,a+2,b+2,b),(a+1,b+1,b+3,a+3)))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    bevel(obj,.0045,2)
    return finish(obj,name,mat,parent)

def helix(radius,lo,hi,wraps,x=0,z=0,taper=lambda u:1.0,y0=0,n=168):
    return [(x+radius*taper(i/n)*cos(i/n*wraps*2*pi),y0+lo+(hi-lo)*i/n,z+radius*taper(i/n)*sin(i/n*wraps*2*pi)) for i in range(n+1)]

def orient_to_z(obj):
    obj.rotation_euler.x=pi/2

# Bench, board and distant tool-wall.
box('Workshop workbench',(0,0,-.23),(10.7,6.9,.29),bench,.066)
box('Oak endgrain edge',(0,-.1,-.112),(3.65,2.46,.194),oak_end,.046)
box('Oak top',(0,-.1,-.017),(3.65,2.46,.064),oak,.027)
for x in (-1.05,-.30,.67,1.29):
    box('Oak lamination joint',(x,-.1,.015),(.008,2.38,.008),oak_end,.002)
box('Wall',(0,3.75,2.52),(10.3,.2,6.2),wall,.041)
for i in range(-7,8):
    box('Wall panel join',(i*.68,3.62,2.55),(.019,.046,5.95),shelf,.009)
box('Back shelf',(1.15,3.34,1.24),(7.3,.78,.084),bench,.035)
box('Workshop window',(-1.66,3.61,2.74),(2.52,.11,2.22),blue_window,.06)
for x in (-2.91,-1.66,-.41):
    box('Window upright',(x,3.53,2.74),(.058,.16,2.19),shelf,.012)
for z in (1.67,2.74,3.8):
    box('Window rail',(-1.66,3.52,z),(2.57,.16,.064),shelf,.012)
for j in range(5):
    x=1.2+j*.44
    h=.23+(j%3)*.12
    box('Spare parts bin',(x,3.33,1.29+h/2),(.39,.56,h),shelf if j%2==0 else abs_grey,.033)
    box('Bin pull',(x,3.03,1.34+h/2),(.107,.022,.041),edge_metal,.007)
box('Bench lamp housing',(-1.26,1.9,2.97),(1.38,.32,.115),black_steel,.042)
box('Bench lamp strip',(-1.26,1.9,2.903),(1.28,.22,.02),bulb,.016)
pipe('Bench lamp support',[(-1.96,2.08,-.04),(-1.96,2.08,2.67),(-1.95,2.05,2.83),(-1.84,1.99,2.96),(-1.53,1.9,2.99)],.032,black_steel)
for i in range(12):
    a=random.uniform(0,2*pi)
    r=random.uniform(.18,.64)
    x,y=r*cos(a),r*sin(a)
    pts=[(x+.018*cos(n/5),y+.014*sin(n/5),.018+.009*sin(pi*n/18)) for n in range(19)]
    pipe('Fine wood shavings',pts,random.uniform(.0013,.0034),shaving)
for x,y,angle in ((-1.32,.60,.62),(1.14,-.52,-.30)):
    g=empty('Bench fastener',(x,y,.05))
    g.rotation_euler.z=angle
    box('Fastener shaft',(0,0,0),(.24,.051,.051),edge_metal,.006,g)
    cylinder('Fastener head',(-.13,0,0),.057,.043,spring_steel,g,nr=6,axis='X')
merge(None,'Bench environment',[o for o in scene.objects if o.type in {'MESH','CURVE'} and o.parent is None])

# The screw sits on a real thread and moves with the tool.
screw=empty('Steel wood screw',(0,0,.218))
screw.rotation_euler.x=pi/2
cylinder('Thread root',(0,-.135,0),.053,.266,spring_steel,screw)
cylinder('Countersunk lip',(0,-.005,0),.103,.031,spring_steel,screw)
bpy.ops.mesh.primitive_cone_add(vertices=64,radius1=.102,radius2=.046,depth=.079,location=(0,-.05,0),rotation=(pi/2,0,0))
finish(bpy.context.object,'Countersunk head',spring_steel,screw)
for r in (.0,pi/2):
    cut=box('Drive recess',(0,.012,0),(.080,.008,.017),black_steel,.003,screw)
    cut.rotation_euler.y=r
pipe('Screw thread',helix(.061,-.265,-.086,3.35,taper=lambda u:min(1,.42+u*3)),.011,spring_steel,screw)
merge(screw,'Complete screw',list(screw.children))

# The drill stays recognizable as the case moves out of the view.
rig=empty('Cordless drill',(0,0,2.58))
left=empty('Left moulding',(0,0,0),rig)
right=empty('Right moulding',(0,0,0),rig)
profile=[(-.42,.445),(-.355,.516),(-.22,.559),(.06,.574),(.88,.573),(1.05,.555),(1.12,.50),(1.24,.436),(1.34,.329)]
for direction,side in ((1,right),(-1,left)):
    a0=(-pi/2 if direction==1 else pi/2)+.011
    angles=[a0+(pi-.021)*j/42 for j in range(43)]
    hmesh('Amber drill shell',profile,angles,abs_yellow,side)
    ring('Safety nose rubber',.568,.496,-.258,-.059,a0,pi-.022,abs_dark,side,.015)
    ring('Rear cap rubber',.483,.389,1.094,1.258,a0,pi-.024,abs_dark,side,.025)
    for k in range(5):
        y=.665+k*.076
        strip=box('Rear motor vent',(direction*.514,y,.155),(.108,.033,.17),abs_dark,.014,side,direction*-.26)
        strip.rotation_euler.z=direction*.12
    for y,z in ((-.02,.25),(.95,-.19),(1.05,.24)):
        cylinder('Body assembly screw',(direction*.503,y,z),.024,.03,black_steel,side,nr=8,axis='X',fillet=.003)
    box('Side protection band',(direction*.494,.36,-.23),(.134,.56,.108),abs_dark,.025,side,direction*.18)
    box('Side amber badge',(direction*.522,.36,.001),(.109,.35,.15),abs_grey,.029,side,direction*.04)
grip=box('Grip spine',(.98,.634,.0),(1.11,.54,.51),abs_yellow,.128,right)
grip.rotation_euler.z=.18
grip=box('Dark rubber grip',(1.15,.721,.004),(.86,.58,.53),abs_dark,.115,right)
grip.rotation_euler.z=.18
for i in range(7):
    box('Moulded grip rib',(.86+i*.093,.713+i*.016,-.26),(.038,.33,.016),abs_grey,.008,right)
switch=box('Trigger',(.680,.326,-.002),(.235,.122,.335),abs_dark,.033,right)
switch.rotation_euler.z=.15
box('Forward reverse switch',(.582,.337,-.277),(.145,.142,.077),abs_grey,.026,right)
box('Battery base',(1.681,.814,.004),(.43,.94,.66),abs_dark,.104,right)
box('Battery seam',(1.540,.814,.005),(.11,.916,.648),abs_yellow,.034,right)
box('Battery status panel',(1.774,.412,-.021),(.216,.036,.271),abs_grey,.039,right)
for i in range(3):
    box('Battery charge light',(1.765,.388,-.087+i*.062),(.056,.011,.028),screen_green,.012,right)
for side in (left,right):
    merge(side,'Moulded drill cover',list(side.children))

# Active transparent view: six fixed wound teeth and a permanent-magnet rotor.
motor=empty('Stator section',(0,.55,0),rig)
ring('Main stator housing',.532,.474,-.284,.371,0,2*pi,black_steel,motor,.018)
ring('Cold steel stator face',.549,.492,-.334,-.279,0,2*pi,edge_metal,motor,.009)
for j in range(20):
    y=-.27+j*.031
    ring('Steel lamination',.484,.426,y,y+.024,0,2*pi,laminated if j%3 else edge_metal,motor,.001,count=50)
for k in range(6):
    a=pi/6+k*pi/3
    m=phase_mats[k*2%3][0]
    ring('Winding tooth',.473,.319,-.296,.332,a-.155,.310,edge_metal,motor,.010)
    for n in range(9):
        rad=.356+n*.012
        tangent=.100+n*.001
        pts=[]
        for j in range(32):
            q=2*pi*j/32
            u=tangent*math.copysign(abs(cos(q))**.48,cos(q))
            v=.337*math.copysign(abs(sin(q))**.56,sin(q))
            r=rad+.067*(abs(v)/.337)**5
            pts.append((r*cos(a)-u*sin(a),.015+v,r*sin(a)+u*cos(a)))
        pipe('Form-wound copper coil',pts,.0072,m,motor,True)
    a+=pi/6
    cylinder('Stator face bolt',place_polar(.516,a,-.351),.017,.025,black_steel,motor,nr=6,fillet=.003)
merge(motor,'Fixed stator laminations and windings',list(motor.children))
rotor=empty('Permanent-magnet rotor',(0,0,0),motor)
cylinder('Rotor laminated core',(0,.006,0),.282,.56,laminated,rotor)
for k,mat in enumerate((red_pole,blue_pole)):
    a=pi*k+.020
    ring('Magnet shoe',.287,.109,-.304,.294,a,pi-.04,mat,rotor,.013)
    ring('Retainer metal chime',.286,.277,-.313,-.300,a,pi-.04,edge_metal,rotor,.002)
    text_plate('N' if k==0 else 'S',(0,-.316,.162 if k==0 else -.211),.073,white_ink,rotor)
cylinder('Rotor centre retainer',(0,-.324,0),.103,.11,edge_metal,rotor)
cylinder('Motor output shaft',(0,-.453,0),.069,.368,spring_steel,rotor)
box('Motor shaft key',(.064,-.54,.011),(.025,.21,.021),brass,.005,rotor)
merge(rotor,'Two-pole rotor and shaft',list(rotor.children))

field=empty('Rotating field graphic',(0,-.369,0),motor)
for start in (.10,pi+.10):
    length=2.38
    pipe('Cyan rotating flux',[(.309*cos(start+length*j/54),0,.309*sin(start+length*j/54)) for j in range(55)],.009,field_cyan,field)
    a=start+length
    pipe('Direction of field',[place_polar(.342,a-.205,0),place_polar(.309,a+.04,0),place_polar(.276,a-.205,0)],.0095,field_cyan,field)
beads=[]
for j in range(12):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1)
    o=finish(bpy.context.object,'Moving flux beads',field_light,field)
    beads.append(o)

# Planetary reduction and separate chuck.
gear=empty('Planetary gear stage',(0,-.43,0),rig)
ring('Outer bearing seat',.475,.401,-.206,.28,0,2*pi,black_steel,gear,.023)
ring('Reduction stage front rim',.476,.421,-.252,-.205,0,2*pi,edge_metal,gear,.01)
r_pitch=.335
discgear('Stationary 45-tooth annulus',45,r_pitch,-.218,-.050,black_steel,gear,True)
ring('Anodised outer ring',.486,.448,.018,.196,0,2*pi,abs_yellow,gear,.01)
for k in range(7):
    a=k*2*pi/7
    cylinder('Reduction housing screw',place_polar(.452,a,-.260),.019,.024,spring_steel,gear,nr=6,fillet=.002)
merge(gear,'Fixed planetary annulus housing',list(gear.children))
sun=empty('15-tooth input sun',(0,0,0),gear)
discgear('Input sun gear',15,r_pitch/3,-.217,-.036,satin,sun)
cylinder('Centre sun shaft',(0,-.232,0),.051,.16,edge_metal,sun)
carrier=empty('Output planet carrier',(0,0,0),gear)
cylinder('Carrier wheel',(0,.025,0),.324,.102,brass,carrier)
planet_objects=[]
for k in range(3):
    a=k*2*pi/3+pi/2
    child=empty('Planet axle '+str(k+1),place_polar(2*r_pitch/3,a,0),carrier)
    discgear('15-tooth planet wheel',15,r_pitch/3,-.220,-.052,brass,child)
    cylinder('Planet shaft cap',(0,-.235,0),.041,.042,spring_steel,child)
    planet_objects.append(child)
chuck=empty('Collet and bit',(0,-.365,0),gear)
cylinder('Drill collar',(0,-.153,0),.371,.298,abs_dark,chuck)
cylinder('Moulded chuck',(0,-.404,0),.290,.353,abs_dark,chuck)
cylinder('Chuck nose ring',(0,-.590,0),.223,.108,black_steel,chuck)
cylinder('Chuck tip',(0,-.684,0),.110,.095,edge_metal,chuck)
for k in range(24):
    a=k*2*pi/24
    box('Chuck grip flute',place_polar(.290,a,-.402),(.029,.216,.021),abs_grey,.009,chuck,-a)
cylinder('Hex bit',(0,-.855,0),.042,.35,spring_steel,chuck,nr=6,fillet=.005)
cylinder('Bit neck',(0,-1.067,0),.026,.13,edge_metal,chuck,nr=8,fillet=.004)
cylinder('Driver tip',(0,-1.157,0),.027,.059,black_steel,chuck,nr=6,fillet=.004)
merge(chuck,'Textured chuck and steel bit',list(chuck.children))
trace=empty('Slow output angle tracer',(0,-.286,0),gear)
for a in (.2,pi+.2):
    pipe('Orange output motion trace',[place_polar(.392,a+1.27*j/25,0) for j in range(26)],.0082,orange_glow,trace)
    end=a+1.27
    pipe('Orange output direction',[place_polar(.422,end-.14,0),place_polar(.392,end+.035,0),place_polar(.362,end-.14,0)],.0082,orange_glow,trace)

# Film lighting with a separate key on the wood and a cool rim for the dark housing.
light('Off-camera warm key',(-3.65,-4.0,5.5),(1,.70,.46),780,3.7,target=(0,0,1.53))
light('Steel edge and copper separation',(3.7,-1.30,5.25),(.29,.64,1),990,3.0,target=(0,0,1.91))
light('Golden workshop practical',(-1.34,1.78,2.83),(1,.49,.22),186,1.7,target=(0,-.4,.51))
light('Soft blue window fill',(-3.5,3.1,4.2),(.25,.44,1),295,3.0,target=(0,0,2.14))
light('Steel face fill',(0,-4.1,1.15),(.72,.86,1),106,3.0,target=(0,0,1.76))
light('Screw key',(-1.7,-1.55,.96),(1,.64,.35),95,1.29,target=(0,0,.16))
spot=light('Field reflection',(0,0,2),(.035,.56,1),0,.28,kind='POINT')

camera_data=bpy.data.cameras.new('Portrait camera')
camera=bpy.data.objects.new('Portrait camera',camera_data)
scene.collection.objects.link(camera)
scene.camera=camera
camera_data.sensor_fit='VERTICAL'
camera_data.clip_end=35
focus=empty('Focus plane',(0,0,0))
camera_data.dof.use_dof=True
camera_data.dof.focus_object=focus

def sm(x):
    x=max(0.0,min(1.0,x))
    return x*x*(3-2*x)

def lerp(a,b,f):
    return a+(b-a)*f

def blend(a,b,u):
    return tuple(lerp(x,y,u) for x,y in zip(a,b))

def camera_pose(t):
    if t<1.05:
        u=sm(t/1.05)
        return (blend((1.32,-2.47,.83),(.96,-2.12,.73),u),blend((0,0,.41),(0,0,.35),u),(.0,.0,.27),54,6.3)
    if t<3.333333:
        u=sm((t-1.41)/1.89)
        return (blend((3.01,-5.35,2.68),(.50,-3.57,2.48),u),
                blend((.44,0,1.77),(0,.14,2.01),u),blend((.08,0,1.72),(0,.31,2.13),u),lerp(34,49,u),8.0)
    if t<8.033333:
        u=sm((t-3.33)/4.70)
        return (blend((.50,-3.57,2.48),(-.28,-3.37,2.33),u),
                (0,.14,2.01),(0,.29,2.15),lerp(49,50,u),8.0)
    if t<10.933333:
        u=sm((t-8.03)/2.9)
        return (blend((.48,-2.70,2.25),(-.21,-2.54,2.19),u),
                (0,.07,2.00),(0,.20,2.19),57,9.0)
    if t<13.8:
        u=sm((t-10.93)/2.86)
        return (blend((2.59,-3.21,2.47),(1.96,-3.32,2.33),u),
                (1.26,-.65,1.57),(1.25,-.70,1.76),53,10.5)
    u=sm((t-13.80)/1.20)
    return (blend((1.38,-2.51,.80),(1.60,-2.68,.91),u),(0,0,.35),(0,0,.24),54,6.3)

def animate(t):
    intro=t<13.8
    reveal=sm((t-1.53)/1.44) if intro else 0.0
    tip=-1.9815
    head_z=.218-.115*sm(t/1.04)-.091*sm((t-13.8)/.95)
    screw.location.z=head_z
    screw.rotation_euler.z=-(.115*sm(t/1.04)+.091*sm((t-13.8)/.95))/.055*2*pi
    tilt=lerp(pi/2,.21,reveal)
    rig.location=(0,0,lerp(-tip+head_z+.006,2.087,reveal)+.23*sm((t-14.68)/.30))
    rig.rotation_euler=(tilt,0,.035*reveal)
    for sign,side in ((-1,left),(1,right)):
        side.location=(sign*1.41*reveal,.18*reveal,-.33*reveal)
        side.rotation_euler.y=sign*.35*reveal
        keep=1-sm((t-2.72)/.58) if intro else 1.0
        side.scale=(keep,keep,keep)
    gear.location=(1.31*reveal,-.43-.12*reveal,-.02-.18*reveal)
    separation=sm((t-2.16)/.93) if intro else 0.0
    chuck.location=(.24*separation,-.365-.26*separation,-.66*separation)
    turn=1.8*(t-3.5)+.42*max(0.0,t-5.56)
    spin=turn if reveal>.98 else -screw.rotation_euler.z*4
    rotor.rotation_euler.y=-spin+.16
    rotor_show=(1-sm((t-2.15)/.43))+sm((t-7.95)/.38)
    rotor_show=min(1.0,rotor_show) if intro else 1.0
    rotor.location.y=-.64*(1-sm((t-8.15)/.77))*sm((t-7.95)/.34) if intro else 0
    rotor.scale=(rotor_show,rotor_show,rotor_show)
    phase_visibility=sm((t-2.85)/.48)*(1-.84*sm((t-7.78)/.65)) if intro else 0
    for k, (_,strength) in enumerate(phase_mats):
        gain=(.5+.5*cos(turn-k*2*pi/3))**4
        strength.default_value=phase_visibility*(.1+3.3*gain)
    field_show=sm((t-5.12)/.40)*(1-sm((t-10.64)/.30)) if intro else 0
    field.scale=(field_show,field_show,field_show)
    field.rotation_euler.y=-turn
    for k,o in enumerate(beads):
        a=(k*.73+.79*t)%(2*pi)
        o.location=place_polar(.310,a,-.014)
        scale=(.004+.004*(.5+.5*sin(t*3+k)))*field_show
        o.scale=(scale,scale,scale)
    sun.rotation_euler.y=-spin
    carrier.rotation_euler.y=-spin/4
    for k,p in enumerate(planet_objects):
        p.rotation_euler.y=spin*.75+pi/15+k*(2*pi/3)
    chuck.rotation_euler.y=carrier.rotation_euler.y if intro and reveal>.98 else screw.rotation_euler.z
    show_trace=sm((t-11.39)/.42) if intro else 0
    trace.scale=(show_trace,show_trace,show_trace)
    trace.rotation_euler.y=-spin/4
    where,look,focal,lens,fstop=camera_pose(t)
    camera.location=where
    camera.rotation_euler=(Vector(look)-camera.location).to_track_quat('-Z','Y').to_euler()
    camera_data.lens=lens
    camera_data.dof.aperture_fstop=fstop
    focus.location=focal
    spot.location=(0,-.14,2.210)
    spot.data.energy=field_show*10.0

args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if args and args[0]=='preview':
    scene.render.resolution_percentage=55
    scene.render.image_settings.file_format='PNG'
    for stamp in args[1:]:
        animate(float(stamp))
        scene.render.filepath=str(ROOT/f'preview-{stamp}.png')
        bpy.ops.render.render(write_still=True)
else:
    output=ROOT/'frames'
    output.mkdir(exist_ok=True)
    def pose_for_frame(current):
        animate((current.frame_current-1)/30)
    bpy.app.handlers.frame_change_pre.append(pose_for_frame)
    scene.render.filepath=str(output/'frame-')
    if len(args)==2 and args[0]=='range':
        scene.frame_start,scene.frame_end=map(int,args[1].split(':'))
    bpy.ops.render.render(animation=True)
