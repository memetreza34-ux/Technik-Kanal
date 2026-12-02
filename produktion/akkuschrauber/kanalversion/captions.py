from pathlib import Path
import json
import re
import sys

root,old=map(Path,sys.argv[1:])
cue_path=root/'cues.json'
content=[line for line in (old/'fluid.ass').read_text().splitlines() if not line.startswith('Dialogue: 6,')]
def stamp(t):
    n=round(t*100)
    return f'0:{n//6000:02}:{n//100%60:02}.{n%100:02}'
def highlighted(text):
    return re.sub(r'\|([^|]+)\|',lambda m:r'{\c&H6BD9FF&}'+m[1]+r'{\c&HFAF7F2&}',text)

previous=0
for start,end,words in json.loads(cue_path.read_text()):
    if not previous<=start<end<=15:
        raise ValueError(f'Ungültiger Untertitelzeitraum {start} bis {end}: {words}')
    previous=end
    content.append(f'Dialogue: 6,{stamp(start)},{stamp(end)},Speech,,0,0,0,,'+r'{\pos(517,1452)}'+highlighted(words))
(root/'fluid.ass').write_text('\n'.join(content)+'\n')
