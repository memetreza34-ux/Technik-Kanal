import json
import math
from pathlib import Path
import struct
import sys
import zlib

root = Path(sys.argv[1])
template = r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Speech,Helvetica Neue,66,&H00FAF7F2,&H006BD9FF,&H1E090706,&H73060402,-1,0,0,0,100,100,0,0,1,5,2.5,5,0,0,0,1
Style: Heading,Helvetica Neue,48,&H00F5F3EE,&H006BD9FF,&H27090604,&H69000000,-1,0,0,0,100,100,.2,0,1,3.6,1.7,5,0,0,0,1
Style: Marker,Helvetica Neue,30,&H00F8F6F0,&H006BD9FF,&H000B0C10,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
Style: Vector,Arial,30,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
cues = [
    (.03,.68,'Der |Bit|'), (.68,1.11,'dreht sich.'),
    (1.11,1.76,'Warum stehen'), (1.76,2.21,'die |Spulen|'), (2.21,2.72,'still?'),
    (3.26,4.42,'Drei |zeitversetzte|'),(4.42,4.91,'Ströme'),
    (4.91,5.61,'lassen ihr'), (5.61,6.19,'|Magnetfeld|'), (6.19,7.14,'im |Kreis| wandern.'),
    (7.65,8.51,'Der |Rotor|'),(8.51,9.43,'ist ein Magnet.'),
    (9.53,10.07,'Er folgt'),(10.07,10.76,'dem |Feld|.'),
    (10.96,11.58,'Das |Getriebe|'),(11.58,12.32,'senkt die Drehzahl'),
    (12.32,12.75,'am Bit'),(12.75,13.29,'und erhöht'),(13.29,14.15,'das |Drehmoment|.'),
]
headings=[
    (.16,2.89,'Im |Akkuschrauber|'),
    (3.16,5.21,'1 · |Spulen|'),
    (5.34,10.10,'2 · |Drehfeld|'),
    (10.96,13.81,'3 · |Getriebe|'),
]
def stamp(t):
    n=round(t*100)
    return f'0:{n//6000:02}:{(n//100)%60:02}.{n%100:02}'

def event(layer,t1,t2,style,body):
    return f'Dialogue: {layer},{stamp(t1)},{stamp(t2)},{style},,0,0,0,,{body}\n'

def gold(s):
    words=s.split('|')
    return ''.join(w if i%2==0 else r'{\c&H6BD9FF&}'+w+r'{\c&HFAF7F2&}' for i,w in enumerate(words))

def polygon(points):
    return 'm '+ ' l '.join(f'{round(x)} {round(y)}' for x,y in points)

def line(p1,p2,width=2.0):
    x,y=p1
    a,b=p2
    norm=math.hypot(a-x,b-y)
    ox,oy=-(b-y)*width/(2*max(norm,.1)),(a-x)*width/(2*max(norm,.1))
    return polygon([(x+ox,y+oy),(x-ox,y-oy),(a-ox,b-oy),(a+ox,b+oy)])

def circle(x,y,r):
    return polygon([(x+r*math.cos(i*math.tau/14),y+r*math.sin(i*math.tau/14)) for i in range(14)])

def shape(t1,t2,layer,co,path):
    return event(layer,t1,t2,'Vector',r'{\an7\pos(0,0)\bord0\shad0\1c&H'+co+r'&\p1}'+path+r'{\p0}')

events=template
for a,b,s in cues:
    events+=event(6,a,b,'Speech',r'{\pos(517,1452)}'+gold(s))
for a,b,s in headings:
    events+=event(5,a,b,'Heading',r'{\pos(528,280)\fad(115,120)}'+gold(s))

marker_widths={'Kupferspule':188,'Magnetrotor':195,'Planetenrad':182,'Rotor':173,'Bit':135}
for title, frame, end, x, y in json.loads((root/'markers.json').read_text()):
    if not (75<x<987 and (205 if title=='Rotor' else 380)<y<(1620 if title=='Bit' else 1310)):
        continue
    t1,t2=frame/30,end/30
    width=marker_widths[title]
    side=1 if x+108+width/2<937 else -1
    tx=max(93+width/2,min(948-width/2,x+side*(94+width*.48)))
    ty=max(270 if title=='Rotor' else 415,min(1280 if title=='Bit' else 1160,y-67))
    tab_edge=tx-side*width/2
    elbow=(x+side*48,ty)
    # Two short segments connect the label to the moving part.
    events+=shape(t1,t2,1,'FFDCC0',line((x,y),elbow,2.4))
    events+=shape(t1,t2,1,'FFDCC0',line(elbow,(tab_edge,ty),2.4))
    events+=shape(t1,t2,2,'1C160D',circle(x,y,10))
    events+=shape(t1,t2,3,{'Rotor':'FFCF72','Bit':'63CFFF'}.get(title,'70DEFF'),circle(x,y,6.2))
    l,r,top,bot=tx-width/2,tx+width/2,ty-22,ty+22
    events+=shape(t1,t2,3,'15100B',polygon([(l+5,top),(r-5,top),(r,top+5),(r,bot-5),(r-5,bot),(l+5,bot),(l,bot-5),(l,top+5)]))
    events+=event(4,t1,t2,'Marker',fr'{{\pos({tx:.1f},{ty:.1f})}}'+{'Rotor':'Rotor · 4×','Bit':'Bit · 1×'}.get(title,title))
(root/'motion.ass').write_text(events)

def png_chunk(name,data):
    return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)

def shade(y):
    top=.64*max(0,1-y/437)**2
    bottom=.94*max(0,(y-1040)/(1920-1040))**1.45
    return round(255*min(.98,top+bottom))

raw=b''.join(b'\x00'+bytes((4,7,16,shade(y)))*1080 for y in range(1920))
png=(b'\x89PNG\r\n\x1a\n'+png_chunk(b'IHDR',struct.pack('>IIBBBBB',1080,1920,8,6,0,0,0))+
     png_chunk(b'IDAT',zlib.compress(raw,5))+png_chunk(b'IEND',b''))
(root/'shade.png').write_bytes(png)
