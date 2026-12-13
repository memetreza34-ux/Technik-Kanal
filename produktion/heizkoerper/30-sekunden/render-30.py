from bisect import bisect_right
from pathlib import Path
import json
import math
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

out = Path(__file__).parent
base = out.parent / "bewegung.py"
base_text = base.read_text()
shared = {"__file__": str(base)}
exec(compile(base_text[:base_text.index("for t in (.6,2.7,4.6,6.6):")], str(base), "exec"), shared)
spline, point = shared["spline"], shared["point"]
ease, lerp, tone = shared["ease"], shared["lerp"], shared["tone"]
room = shared["plate"]
floor = Image.open(out / "fussboden.png").convert("RGB")
paths, raw_paths = shared["paths"], shared["raw_paths"]
blue, gold = (73,211,255), (255,163,66)
width, height, fps = 720,1280,30
font = ImageFont.truetype(shared["font_path"],38)

cold_paths, room_paths = [], []
for lane, raw in enumerate(raw_paths):
    coords = [(x*room.width,y*room.height) for x,y in raw]
    dx = (lane-2)*18
    dy = (lane-2)*8
    cold_paths.append(spline(coords[:6]+[(501+dx,933+dy),(503+dx,982+dy),(522+dx,1043+dy),(567+dx,1074+dy),
                                        (626+dx,1088+dy),(690+dx,1091+dy),(765+dx,1126+dy),(819+dx,1137+dy)]))
    x,y = coords[-1]
    room_paths.append(spline(coords+[(x-28+dx,y-38+dy),(x-85+dx,y-60+dy),(x-121+dx,y-50+dy)]))

text = (out / "script-fliesstext.txt").read_text().splitlines()
words = json.loads((out / "audio/captions.json").read_text())
lengths = [len(line.split()) for line in text]
assert len(words) == sum(lengths), "Wortzahl der Untertitel stimmt nicht"
line_words = []
offset = 0
for length in lengths:
    line_words.append(words[offset:offset+length])
    offset += length
starts = [0.0] + [round(part[0]["startMs"]/1000,3) for part in line_words[1:]]
assert len(starts) == 7 and all(a < b for a,b in zip(starts, starts[1:]))
cuts = starts + [30.0]
(out / "satzzeiten.json").write_text(json.dumps(list(zip(text, cuts[:-1],cuts[1:])),ensure_ascii=False,indent=2))
camera = [
    ((437,874,539),(461,801,493)),
    ((478,725,334),(505,748,370)),
    ((507,773,369),(514,880,509)),
    ((590,1249,390),(619,1234,376)),
    ((466,932,356),(460,897,440)),
    ((453,858,464),(443,769,552)),
    ((441,765,555),(440,754,579)),
]
shade = Image.new("RGBA",(width,height))
shade_ink = ImageDraw.Draw(shade)
for y in range(height):
    alpha = round(136*ease((y-840)/365)+25*ease((183-y)/183))
    shade_ink.line((0,y,width,y),fill=(7,14,24,alpha))

def render(t):
    scene = bisect_right(starts,t)-1
    elapsed = t-cuts[scene]
    phase = ease(elapsed/(cuts[scene+1]-cuts[scene]))
    cx,cy,span = [lerp(a,b,phase) for a,b in zip(*camera[scene])]
    left, top = cx-span/2,cy-span*height/width/2
    scale = width/span
    plate = floor if scene==3 else room
    frame = plate.transform((width,height),Image.Transform.AFFINE,
                            (1/scale,0,left,0,1/scale,top),Image.Resampling.BICUBIC).convert("RGBA")
    frame.alpha_composite(shade)

    def xy(p):
        return ((p[0]-left)*scale,(p[1]-top)*scale)

    layer = Image.new("RGBA",frame.size)
    halo = Image.new("RGBA",frame.size)
    ink, glow = ImageDraw.Draw(layer),ImageDraw.Draw(halo)

    def dot(p,color,alpha,radius):
        x,y = xy(p)
        glow.ellipse((x-9,y-9,x+9,y+9),fill=(*color,alpha*2//3))
        ink.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(*color,alpha))
        ink.ellipse((x-1.6,y-1.6,x+1.6,y+1.6),fill=(245,249,255,alpha))

    def highlight_heat(level):
        for i in range(14):
            x,y = xy((317+i*20,923-i*.84))
            ramp = level * ease((elapsed-i*.04)/.62)
            glow.ellipse((x-22,y-12,x+22,y+22),fill=(255,128,35,round(90*ramp)))
            ink.line((x-5,y+2,x+7,y-1),fill=(255,194,88,round(150*ramp)),width=2)

    def arrow(path,f,color,opacity):
        x,y = xy(point(path,f))
        px,py = xy(point(path,f-.025))
        angle = math.atan2(y-py,x-px)
        ends = [(x-22*math.cos(angle+d),y-22*math.sin(angle+d)) for d in (-.58,.58)]
        ink.line([ends[0],(x,y),ends[1]],fill=(*color,opacity),width=4,joint="curve")

    def flow(bundle,reach,is_warm=False,strength=1, lower=0):
        for lane,path in enumerate(bundle):
            factor = strength*(.44,.72,1,.81,.55)[lane]
            color_for = (lambda f: tone(path,f)) if is_warm else (lambda f: blue)
            for k in range(58):
                f = k/58
                if f < lower or f >= reach:
                    continue
                alpha = round(135*factor*ease((f-lower)/.09)*ease((reach-f)/.085))
                ink.line([xy(point(path,f)),xy(point(path,(k+1)/58))],fill=(*color_for(f),alpha),width=2)
            for k in range(10):
                f = (elapsed*.36+k*.103+lane*.067)%1
                if not lower+.009 <= f < reach:
                    continue
                strength_at = factor*ease((f-lower)/.065)*ease((reach-f)/.075)
                alpha = round(247*strength_at)
                color = color_for(f)
                for trail in range(5,0,-1):
                    a,b = max(lower,f-trail*.008), max(lower,f-(trail-1)*.008)
                    ink.line([xy(point(path,a)),xy(point(path,b))],fill=(*color_for(a),round(alpha*(6-trail)*.16)),width=3)
                dot(point(path,f),color,alpha,2.7+factor*1.6)
            if lane in (1,3):
                f = (.18 if lane==1 else .66)+(elapsed*.22)% .18
                if lower+.03 < f < reach-.035:
                    arrow(path,f,color_for(f),round(235*strength))

    if scene == 0:
        highlight_heat(.65)
        flow(paths,.83,True,.90,.48)
        flow(cold_paths,.31,False,.42)
    elif scene == 1:
        for i in range(26):
            fraction = (elapsed*.44+i*.061)%1
            color = tuple(int(lerp(w,b,ease(fraction))) for w,b in zip((240,213,167),blue))
            x = lerp(596+(i%5)*12,479+(i%6)*12,ease(fraction))
            y = 650+(i%9)*16+fraction*18
            dot((x,y),color,round(208*ease(fraction/.16)*ease((1-fraction)/.22)),3.1)
        flow(cold_paths,.24+phase*.10,strength=.5)
    elif scene == 2:
        flow(cold_paths,.34+phase*.43)
    elif scene == 3:
        flow(cold_paths,.99,lower=.36)
    elif scene == 4:
        highlight_heat(1)
        flow(paths,.64+phase*.20,True,strength=.96,lower=.25)
    elif scene == 5:
        highlight_heat(.84)
        flow(room_paths,.77+phase*.23,True,strength=1,lower=.35)
    else:
        highlight_heat(.84)
        flow(paths,1,True)
    frame.alpha_composite(halo.filter(ImageFilter.GaussianBlur(10)))
    frame.alpha_composite(layer)
    draw = ImageDraw.Draw(frame)
    current = line_words[scene]
    index = max(0,bisect_right([w["startMs"] for w in current],t*1000)-1)
    group = (index//3)*3
    window = current[group:group+3]
    if current[0]["startMs"]/1000-.08 <= t <= current[-1]["endMs"]/1000+.40:
        parts = [w["text"].strip() for w in window]
        whole = " ".join(parts)
        x = (width-draw.textlength(whole,font=font))/2
        for relative, part in enumerate(parts):
            accent = blue if scene in (1,2,3) else gold
            draw.text((x,963),part,font=font,fill=accent if group+relative == index else (253,251,245),
                      stroke_width=2,stroke_fill=(16,25,37))
            x += draw.textlength(part+" ",font=font)
    return frame.convert("RGB")

for i, (start,end) in enumerate(zip(cuts,cuts[1:])):
    render((start+end)/2).save(out / f"satz-{i+1}.jpg",quality=88)

video = out / "Heizkoerper-30-Sekunden.mp4"
argv = ["ffmpeg","-v","error","-nostdin","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}","-r",str(fps),"-i","-",
        "-i",str(out/"audio/voiceover.wav"),"-map","0:v","-map","1:a","-af","apad","-t","30",
        "-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",str(video)]
with subprocess.Popen(argv,stdin=subprocess.PIPE) as encoder:
    for frame in range(30*fps):
        encoder.stdin.write(render(frame/fps).tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise SystemExit("Fehler beim Videoexport")
