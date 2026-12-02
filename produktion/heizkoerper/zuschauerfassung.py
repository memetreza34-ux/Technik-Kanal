from bisect import bisect_right
from pathlib import Path
import math
import subprocess
from PIL import Image, ImageDraw, ImageFilter

out = Path(__file__).parent
source = (out / "bewegung.py").read_text()
exec(compile(source[:source.index("for t in (.6,2.7,4.6,6.6):")], "bewegung.py", "exec"))

cold_paths = []
for lane, raw in enumerate(raw_paths):
    nodes = [(x*plate.width, y*plate.height) for x,y in raw[:6]]
    dx = (lane-2)*18
    dy = (lane-2)*8
    nodes += [(501+dx,933+dy), (503+dx,982+dy), (522+dx,1043+dy), (563+dx,1080+dy), (626+dx,1100+dy), (704+dx,1108+dy), (781+dx,1116+dy)]
    cold_paths.append(spline(nodes))

camera = [
    (0.0, 504, 768, 368),
    (0.50, 504, 773, 370),
    (2.12, 533, 943, 466),
    (2.80, 530, 937, 471),
    (4.38, 457, 847, 472),
    (6.12, 444, 775, 551),
    (9.57, 442, 764, 570),
]
camera_times = [key[0] for key in camera]
copy = [
    (0, 1.92, "Kalte Luft ", "sinkt.", blue),
    (1.92, 3.40, "Am Boden ", "zieht’s.", blue),
    (3.40, 5.60, "Der Heizkörper ", "wärmt die Luft.", gold),
    (5.60, 9.60, "Die warme Luft ", "steigt wieder auf.", gold),
]

def view(t):
    i = max(0, min(len(camera)-2, bisect_right(camera_times, t)-1))
    first, last = camera[i], camera[i+1]
    u = ease((t-first[0])/(last[0]-first[0]))
    return tuple(lerp(a,b,u) for a,b in zip(first[1:],last[1:]))

def vignette():
    layer = Image.new("RGBA",(width,height))
    pen = ImageDraw.Draw(layer)
    for y in range(height):
        alpha = round(140*ease((y-626)/280)+12*ease((150-y)/150))
        pen.line((0,y,width,y),fill=(8,15,28,alpha))
    return layer

shade = vignette()

def render(t):
    cx,cy,span = view(t)
    left, top = cx-span/2,cy-span*height/width/2
    scale = width/span
    frame = plate.transform((width,height),Image.Transform.AFFINE,
                            (1/scale,0,left,0,1/scale,top),Image.Resampling.BICUBIC).convert("RGBA")
    frame.alpha_composite(shade)

    def xy(p):
        return ((p[0]-left)*scale,(p[1]-top)*scale)

    heat = ease((t-3.18)/.77)
    layer = Image.new("RGBA", frame.size)
    halo = Image.new("RGBA", frame.size)
    ink, glowpen = ImageDraw.Draw(layer), ImageDraw.Draw(halo)
    if heat:
        for i in range(13):
            strength = heat*ease((t-3.11-i*.045)/.47)
            x,y = xy((319+i*20,923-i*.84))
            glowpen.ellipse((x-20,y-12,x+20,y+26),fill=(255,127,37,round(77*strength)))
            ink.line((x-5,y+1,x+6,y-2), fill=(255,193,101,round(128*strength)), width=2)
    cold = 1-ease((t-3.18)/.91)
    warm = ease((t-3.36)/.72)
    assemblies = [(cold_paths, cold, min(1,.43+t*.41),False),
                  (paths, warm, min(1,.53+max(0,t-3.44)*.35),True)]
    for bundle, strength, reach, heated in assemblies:
        if strength <= .005:
            continue
        def flow_color(path, f):
            return tone(path,f) if heated else blue

        for lane, path in enumerate(bundle):
            visibility = strength * (0.44, 0.70, 1, .84, .52)[lane]
            for j in range(54):
                f = j/54
                if f >= reach:
                    break
                a,b = xy(point(path,f)),xy(point(path,(j+1)/54))
                c = flow_color(path,f)
                alpha = round(141*visibility*ease(f/.07)*ease((reach-f)/.12))
                ink.line([a,b],fill=(*c,alpha),width=2)
            for k in range(9):
                f = (t*.47 + k*.115 + lane*.051) % 1
                if f > reach or f < .018:
                    continue
                alpha = round(255*visibility*ease(f/.065)*ease((reach-f)/.09))
                color = flow_color(path,f)
                for trail in range(6,0,-1):
                    a = xy(point(path,f-trail*.009))
                    b = xy(point(path,f-(trail-1)*.009))
                    ink.line([a,b],fill=(*color,round(alpha*(7-trail)*.14)),width=3)
                x,y = xy(point(path,f))
                radius = 2.5+visibility*1.6
                glowpen.ellipse((x-8,y-8,x+8,y+8),fill=(*color,alpha*2//3))
                ink.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(*color,alpha))
                ink.ellipse((x-1.6,y-1.6,x+1.6,y+1.6),fill=(243,248,255,alpha))
        for lane, start, span in [(1,.09,.27), (3,.64,.26)]:
            f = start+(t*.43)%span
            if f+.04 > reach:
                continue
            path = bundle[lane]
            x,y = xy(point(path,f))
            back = xy(point(path,f-.022))
            angle = math.atan2(y-back[1],x-back[0])
            c = flow_color(path,f)
            ends = [(x-22*math.cos(angle+d),y-22*math.sin(angle+d)) for d in (-.57,.57)]
            ink.line([ends[0],(x,y),ends[1]],fill=(*c,round(248*strength)),width=4,joint="curve")
    frame.alpha_composite(halo.filter(ImageFilter.GaussianBlur(10)))
    frame.alpha_composite(layer)
    for begin,end,white,accent,color in copy:
        if begin <= t < end:
            draw = ImageDraw.Draw(frame)
            x = (width-draw.textlength(white+accent,font=font))/2
            y = 723
            draw.text((x,y),white,font=font,fill=(250,247,240),stroke_width=2,stroke_fill=(19,24,33))
            draw.text((x+draw.textlength(white,font=font),y),accent,font=font,fill=color,stroke_width=2,stroke_fill=(19,24,33))
            break
    return frame.convert("RGB")

for t in (.4, 2.5, 4.25, 7.3):
    render(t).save(out / f"zuschauertest-{t}.jpg",quality=89)
video = out / "Heizkoerper-Zuschauerfassung.mp4"
codec = ["ffmpeg","-v","error","-nostdin","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}","-r",str(fps),"-i","-",
         "-an","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(video)]
with subprocess.Popen(codec,stdin=subprocess.PIPE) as encoder:
    for frame in range(288):
        encoder.stdin.write(render(frame/fps).tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise SystemExit("Fehler beim Videoexport")
