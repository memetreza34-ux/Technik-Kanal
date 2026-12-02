from bisect import bisect_right
from pathlib import Path
import json
import math
import re
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

out = Path(__file__).parent
base = out.parent.parent / "bewegung.py"
base_text = base.read_text()
shared = {"__file__": str(base)}
exec(compile(base_text[:base_text.index("for t in (.6,2.7,4.6,6.6):")], str(base), "exec"), shared)
plate = shared["plate"]
spline, point = shared["spline"], shared["point"]
ease, lerp, tone = shared["ease"], shared["lerp"], shared["tone"]
blue, gold = (67,207,255),(255,167,68)
width,height,fps = 720,1280,30
font = ImageFont.truetype(shared["font_path"],38)

cold_paths, warm_paths = [], []
for lane,raw in enumerate(shared["raw_paths"]):
    coords = [(x*plate.width,y*plate.height) for x,y in raw]
    dx,dy = (lane-2)*18,(lane-2)*8
    cold_paths.append(spline(coords[:6]+[(510+dx,947+dy),(510+dx,990+dy),(526+dx,1042+dy),
                                        (570+dx,1074+dy),(626+dx,1091+dy),(706+dx,1112+dy),(797+dx,1137+dy)]))
    x,y = coords[-1]
    warm_paths.append(spline(coords+[(x-28+dx,y-38+dy),(x-85+dx,y-64+dy),(x-121+dx,y-70+dy)]))

text = (out/"script-fliesstext.txt").read_text().strip()
sentences = re.split(r"(?<=[.!?])\s+",text)
lengths = [len(line.split()) for line in sentences]
words = json.loads((out/"audio/captions.json").read_text())
assert len(words) == sum(lengths) and len(lengths) == 7
offset = 0
groups = []
onsets = []
for length in lengths:
    line = words[offset:offset+length]
    onsets.append(line[0]["startMs"]/1000)
    for i in range(0,len(line),3):
        part = line[i:i+3]
        groups.append((part[0]["startMs"]/1000,part))
    offset += length
marks = [group[0] for group in groups]
question, draft, glass, drop, radiator, rise, answer = onsets
assert 0 <= question < draft < glass < drop < radiator < rise < answer < 30

keyframes = [
    (0, 441, 852, 538),
    (draft, 470, 792, 486),
    (glass+.8, 504, 739, 372),
    (drop+.6, 508, 807, 414),
    (radiator-.35, 538, 944, 477),
    (rise-.45, 468, 861, 426),
    (answer-.15, 447, 788, 535),
    (30, 442, 759, 575),
]
assert all(a[0] < b[0] for a,b in zip(keyframes,keyframes[1:]))
key_times = [k[0] for k in keyframes]

def velocities(axis):
    secants = [(b[axis]-a[axis])/(b[0]-a[0]) for a,b in zip(keyframes,keyframes[1:])]
    return [0]+[2*a*b/(a+b) if a*b>0 else 0 for a,b in zip(secants,secants[1:])]+[0]

camera_velocity = [velocities(axis) for axis in (1,2,3)]

def camera(t):
    i = max(0,min(len(keyframes)-2,bisect_right(key_times,t)-1))
    a,b = keyframes[i:i+2]
    d = b[0]-a[0]
    u = (t-a[0])/d
    u2,u3 = u*u,u*u*u
    return tuple((2*u3-3*u2+1)*a[axis]+(u3-2*u2+u)*d*v[i]
                 +(-2*u3+3*u2)*b[axis]+(u3-u2)*d*v[i+1]
                 for axis,v in enumerate(camera_velocity,1))

shade = Image.new("RGBA",(width,height))
shade_ink = ImageDraw.Draw(shade)
for y in range(height):
    alpha = round(125*ease((y-819)/415)+23*ease((171-y)/171))
    shade_ink.line((0,y,width,y),fill=(6,13,26,alpha))

def render(t):
    cx,cy,span = camera(t)
    left,top = cx-span/2,cy-span*height/width/2
    scale = width/span
    frame = plate.transform((width,height),Image.Transform.AFFINE,
                            (1/scale,0,left,0,1/scale,top),Image.Resampling.BICUBIC).convert("RGBA")
    frame.alpha_composite(shade)

    def xy(p):
        return ((p[0]-left)*scale,(p[1]-top)*scale)

    layer = Image.new("RGBA",frame.size)
    halo = Image.new("RGBA",frame.size)
    ink,glow = ImageDraw.Draw(layer),ImageDraw.Draw(halo)

    def dot(p,c,a,r):
        x,y = xy(p)
        glow.ellipse((x-8,y-8,x+8,y+8),fill=(*c,a*2//3))
        ink.ellipse((x-r,y-r,x+r,y+r),fill=(*c,a))
        ink.ellipse((x-1.6,y-1.6,x+1.6,y+1.6),fill=(241,249,255,a))

    def flow(bundle,reach,warmed,strength):
        if strength < .012:
            return
        for lane,path in enumerate(bundle):
            visibility = strength*(.45,.70,1,.82,.59)[lane]
            color = (lambda f: tone(path,f)) if warmed else (lambda f: blue)
            for k in range(47):
                f = k/47
                if f >= reach:
                    break
                a = round(140*visibility*ease(f/.08)*ease((reach-f)/.085))
                ink.line([xy(point(path,f)),xy(point(path,(k+1)/47))],fill=(*color(f),a),width=2)
            for k in range(9):
                f = (t*.32+k*.111+lane*.063)%1
                if not .015 < f < reach:
                    continue
                a = round(248*visibility*ease(f/.075)*ease((reach-f)/.082))
                c = color(f)
                points = [xy(point(path,max(0,f-.028))),xy(point(path,f))]
                ink.line(points,fill=(*c,round(a*.55)),width=2)
                dot(point(path,f),c,a,2.8+visibility*1.6)
            if lane in (1,3):
                f = (.13 if lane==1 else .61)+(t*.27)%.22
                if f+.05 < reach:
                    x,y = xy(point(path,f))
                    px,py = xy(point(path,f-.023))
                    theta = math.atan2(y-py,x-px)
                    ends = [(x-22*math.cos(theta+d),y-22*math.sin(theta+d)) for d in (-.58,.58)]
                    ink.line([ends[0],(x,y),ends[1]],fill=(*color(f),round(235*strength)),width=4,joint="curve")

    chill = ease((t-glass+.15)/.7)*(1-ease((t-drop+.1)/1.20))
    if chill:
        for i in range(24):
            u = (t*.46+i*.078)%1
            color = tuple(int(lerp(w,b,ease(u))) for w,b in zip((240,213,167),blue))
            x = lerp(597+(i%5)*12,479+(i%6)*12,ease(u))
            y = 650+(i%9)*16+u*18
            dot((x,y),color,round(210*chill*ease(u/.15)*ease((1-u)/.2)),3.1)
    heat = ease((t-radiator+.16)/1.08)
    if heat:
        for i in range(14):
            ramp = heat*ease((t-radiator+.14-i*.042)/.50)
            x,y = xy((317+i*20,923-i*.84))
            glow.ellipse((x-22,y-12,x+22,y+22),fill=(255,128,30,round(103*ramp)))
            ink.line((x-5,y+2,x+7,y-1),fill=(255,196,90,round(165*ramp)),width=2)
    cold_reach = .25+.75*ease((t-drop+.52)/max(1.0,radiator-drop-.3))
    cold_strength = (.42+.58*ease((t-glass+.4)/2.0))*(1-heat)
    warm_reach = .57+.43*ease((t-radiator)/max(1.5,answer-radiator-.6))
    flow(cold_paths,cold_reach,False,cold_strength)
    flow(warm_paths,warm_reach,True,heat)
    frame.alpha_composite(halo.filter(ImageFilter.GaussianBlur(10)))
    frame.alpha_composite(layer)

    i = bisect_right(marks,t)-1
    if i >= 0:
        start,part = groups[i]
        end = min(part[-1]["endMs"]/1000+.28,marks[i+1] if i+1<len(marks) else 30)
        alpha = round(255*ease((t-start)/.11)*ease((end-t)/.10))
        if alpha > 0:
            pen = ImageDraw.Draw(frame)
            items = [w["text"].strip() for w in part]
            x = (width-pen.textlength(" ".join(items),font=font))/2
            overlay = Image.new("RGBA",frame.size)
            pen = ImageDraw.Draw(overlay)
            active = max(0,bisect_right([w["startMs"]/1000 for w in part],t)-1)
            hue = blue if glass <= t < radiator else gold
            for j,item in enumerate(items):
                pen.text((x,960),item,font=font,fill=(*(hue if j==active else (253,251,245)),alpha),
                         stroke_width=2,stroke_fill=(16,25,37,alpha))
                x+=pen.textlength(item+" ",font=font)
            frame.alpha_composite(overlay)
    return frame.convert("RGB")

for i,t in enumerate((question+1.1,glass+1.1,drop+2.2,radiator+1.5,answer+1.05),1):
    render(t).save(out/f"ansicht-{i}.jpg",quality=89)
(out/"zeiten.json").write_text(json.dumps(list(zip(sentences,onsets)),ensure_ascii=False,indent=2))
video = out/"Heizkoerper-30s-Fliessende-Kamerafahrt.mp4"
codec = ["ffmpeg","-v","error","-nostdin","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}","-r",str(fps),"-i","-",
         "-i",str(out/"audio/voiceover.wav"),"-map","0:v","-map","1:a","-af","apad","-t","30",
         "-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",str(video)]
with subprocess.Popen(codec,stdin=subprocess.PIPE) as encoder:
    for frame in range(30*fps):
        encoder.stdin.write(render(frame/fps).tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise SystemExit("Fehler beim Videoexport")
