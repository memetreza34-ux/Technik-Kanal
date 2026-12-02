from pathlib import Path
from subprocess import Popen, PIPE
import sys
import time
from timing import source_time

root=Path(sys.argv[1])
rough=False
picture=Path('/Volumes/T7/Technik-Ausgaben/.akkuschrauber-fluessig.wz0UDG')
reference=Path('/Volumes/T7/Technik-Ausgaben/.akkuschrauber-motion.rWHpSX')
plates=Path('/Volumes/T7/Technik-Ausgaben/.akkuschrauber-vergleich.Eot8kk')
step,width,height=(3,432,768) if rough else (1,1080,1920)
rate=str(30//step)
panel_h=int(round(568*height/1920/2))*2
panel_top=round(264*height/1920)
panel_lower=round(847*height/1920)
output=root/('Rohschnitt.mp4' if rough else 'Final-Synchron.mp4')

def frame(i):
    if i<=45:
        return picture/'intro-frames'/f'frame-{i:04d}.jpg'
    if 168<=i<=349 and not rough:
        return picture/'inner-frames'/f'frame-{i:04d}.jpg'
    index=round(source_time((i-1)/30)*30)+1 if rough else i
    return reference/'frames'/f'frame-{index:04d}.jpg'

def wait_frame(p):
    until=time.monotonic()+100
    while time.monotonic()<until:
        if p.is_file():
            data=p.read_bytes()
            if data.endswith(b'\xff\xd9'):
                return data
        time.sleep(.15)
    raise RuntimeError(f'Renderbild fehlt: {p}')

filters=[
 f'[0:v]scale={width}:{height}:flags=lanczos:out_color_matrix=bt709:out_range=tv,vignette=PI/13[base]',
 f'[2:v]scale={width}:{height}:flags=bilinear[shade]',
 f'[3:v]scale={width}:{panel_h}:flags=lanczos,setsar=1,tpad=start=6:start_mode=clone:stop=6:stop_mode=clone[upper]',
 f'[4:v]scale={width}:{panel_h}:flags=lanczos,setsar=1,tpad=start=6:start_mode=clone:stop=6:stop_mode=clone[lower]',
 f'color=c=0x0c131f:s={width}x{height}:r=30:d=2.6[back]',
 f'[back][upper]overlay=0:{panel_top}:shortest=1[cmpu]',
 f'[cmpu][lower]overlay=0:{panel_lower}:shortest=1,format=yuva420p,fade=t=in:s=0:n=6:alpha=1,fade=t=out:s=72:n=6:alpha=1,settb=1/30,setpts=PTS-STARTPTS+342[compare]',
 '[base][compare]overlay=0:0:eof_action=pass:repeatlast=0[composite]',
 f"[composite][shade]overlay=0:0:eof_action=repeat,ass={root/'fluid.ass'},format=yuv420p[v]",
]
args=['ffmpeg','-hide_banner','-v','warning','-y','-f','image2pipe','-framerate',rate,'-c:v','mjpeg','-i','pipe:0',
      '-i',str(root/'soundtrack.wav'),'-i',str(reference/'shade.png')]
for side in ('upper','lower'):
    args+=['-framerate','30','-start_number','349','-i',str(plates/side/'frame-%04d.jpg')]
args+=['-filter_complex',';'.join(filters),'-map','[v]','-map','1:a:0','-c:v','libx264','-threads','5',
       '-preset','veryfast','-crf','22' if rough else '17','-c:a','aac','-b:a','112k' if rough else '160k',
       '-ar','48000','-ac','1','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
       '-movflags','+faststart',str(output)]
with (root/(output.stem+'-encode.log')).open('wb') as log:
    with Popen(args,stdin=PIPE,stderr=log) as sub:
        try:
            for i in range(1,451,step):
                sub.stdin.write(wait_frame(frame(i)))
            sub.stdin.close()
        except BrokenPipeError:
            raise RuntimeError('FFmpeg hat das Lesen vorzeitig beendet.')
        if sub.wait():
            raise RuntimeError('FFmpeg-Export fehlgeschlagen.')
