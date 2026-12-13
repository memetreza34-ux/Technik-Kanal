from bisect import bisect_right
from pathlib import Path
import json
import math
import subprocess
from PIL import Image, ImageDraw, ImageFilter, ImageFont

out = Path(__file__).parent
width, height, fps = 540, 960, 30
plate = Image.open(out / "raum.png").convert("RGB")
raw_paths = json.loads((out / "paths.json").read_text())
font_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
font = ImageFont.truetype(font_path, 29)

def clamp(value):
    return min(1, max(0, value))

def ease(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)

def lerp(a, b, t):
    return a + (b - a) * t

def pairwise(points):
    return zip(points, points[1:])

def spline(points):
    positions = []
    for i, (p1,p2) in enumerate(pairwise(points)):
        p0, p3 = points[max(0,i-1)], points[min(i+2,len(points)-1)]
        for j in range(12):
            t = j/12
            positions.append(tuple(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
                                   for a,b,c,d in zip(p0,p1,p2,p3)))
    positions.append(points[-1])
    distances = [0.0]
    for a,b in pairwise(positions):
        distances.append(distances[-1]+math.dist(a,b))
    return positions, [d/distances[-1] for d in distances], distances[7*12]/distances[-1]

paths = [spline([(x*plate.width,y*plate.height) for x,y in raw]) for raw in raw_paths]
blue, gold = (59,204,255), (255,156,56)
captions = [
    (0.0, 1.65, ("Warum unter dem ", "Fenster?"), (250,197,88)),
    (1.65, 3.45, ("Kalte Luft ", "sinkt."), blue),
    (3.45, 5.2, ("Hier nimmt sie ", "Wärme auf."), gold),
    (5.2, 8.4, ("Warme Luft ", "steigt auf."), gold),
]

def point(path, fraction):
    positions, distances, _ = path
    fraction = clamp(fraction)
    i = max(0,min(len(distances)-2,bisect_right(distances,fraction)-1))
    u = (fraction-distances[i])/(distances[i+1]-distances[i])
    return tuple(lerp(a,b,u) for a,b in zip(positions[i],positions[i+1]))

def tone(path, fraction):
    mix = ease((fraction-path[2]+.05)/.11)
    return tuple(round(lerp(a,b,mix)) for a,b in zip(blue,gold))

def draw_frame(t):
    pull = ease((t-1.6)/3.35)
    span = lerp(350, 566, pull)
    center_x = lerp(500, 442, pull)
    center_y = lerp(727, 760, pull)
    left, top = center_x-span/2, center_y-span*height/width/2
    scale = width/span
    frame = plate.transform((width,height), Image.Transform.AFFINE,
                            (1/scale,0,left,0,1/scale,top), Image.Resampling.BICUBIC).convert("RGBA")
    frame.alpha_composite(shade)
    overlay = Image.new("RGBA", frame.size)
    glow = Image.new("RGBA", frame.size)
    ink, halo = ImageDraw.Draw(overlay), ImageDraw.Draw(glow)

    def xy(p):
        return ((p[0]-left)*scale,(p[1]-top)*scale)

    reach = min(1, .32+t*.145)
    for lane, path in enumerate(paths):
        lane_alpha = (0.53,0.70,0.99,0.82,0.58)[lane]
        for j in range(37):
            f = j/37
            if f >= reach:
                break
            alpha = round(80 * lane_alpha * ease(f/.11) * ease((reach-f)/.16))
            if alpha:
                a, b = xy(point(path,f)), xy(point(path,min(reach,(j+1)/37)))
                ink.line([a,b], fill=(*tone(path,f),alpha), width=2)
        for k in range(10):
            f = (t*.30 + k*.102 + lane*.064) % 1
            if not .012 < f < reach:
                continue
            alpha = round(236*lane_alpha*ease(f/.10)*ease((reach-f)/.085))
            xy_now = xy(point(path,f))
            color = tone(path,f)
            for trail in range(6,0,-1):
                g = max(0,f-trail*.009)
                a, b = xy(point(path,g)), xy(point(path,g+.009))
                ink.line([a,b], fill=(*tone(path,g),round(alpha*(7-trail)*.106)), width=2)
            x,y = xy_now
            radius = 2.2 + lane_alpha*1.5
            halo.ellipse((x-8,y-8,x+8,y+8), fill=(*color,alpha//2))
            ink.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(*color,alpha))
            ink.ellipse((x-1.2,y-1.2,x+1.2,y+1.2),fill=(234,247,251,alpha))
    # Two traveling arrowheads reinforce the airflow direction as the view opens.
    for lane, f in ((1,.17+(t*.19)% .20),(3,.69+(t*.17)%.23)):
        if f+.025 > reach:
            continue
        path = paths[lane]
        x,y = xy(point(path,f))
        px,py = xy(point(path,f-.023))
        angle = math.atan2(y-py,x-px)
        color = tone(path,f)
        ends = [(x-14*math.cos(angle+d),y-14*math.sin(angle+d)) for d in (-.57,.57)]
        ink.line([ends[0],(x,y),ends[1]],fill=(*color,225),width=3,joint="curve")
    frame.alpha_composite(glow.filter(ImageFilter.GaussianBlur(8)))
    frame.alpha_composite(overlay)
    for start, end, words, accent in captions:
        if start <= t < end:
            draw = ImageDraw.Draw(frame)
            box_width = draw.textlength("".join(words),font=font)
            x = (width-box_width)/2
            y = 723
            for word,color in zip(words,((251,249,245),accent)):
                draw.text((x,y),word,font=font,fill=color,stroke_width=2,stroke_fill=(19,24,33))
                x += draw.textlength(word,font=font)
            break
    return frame.convert("RGB")

shade = Image.new("RGBA",(width,height))
shade_draw = ImageDraw.Draw(shade)
for y in range(height):
    alpha = round(104*ease((y-575)/310)+18*ease((178-y)/178))
    shade_draw.line((0,y,width,y),fill=(7,13,25,alpha))
for t in (.6,2.7,4.6,6.6):
    draw_frame(t).save(out / f"bild-{t:.1f}.jpg",quality=90)

command = ["ffmpeg","-v","error","-nostdin","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}","-r",str(fps),"-i","-",
           "-an","-c:v","libx264","-preset","fast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(out/"Heizkoerper-Luftstrom-Rohschnitt.mp4")]
with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
    for frame in range(252):
        encoder.stdin.write(draw_frame(frame/fps).tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise SystemExit("Fehler beim Videoexport")
