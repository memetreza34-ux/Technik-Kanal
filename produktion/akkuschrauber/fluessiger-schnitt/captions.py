from pathlib import Path
import re
import sys
from timing import target_time

root=Path(sys.argv[1])
previous=Path('/Volumes/T7/Technik-Ausgaben/.akkuschrauber-vergleich.Eot8kk/final.ass')

def read_time(stamp):
    h,m,s=stamp.split(':')
    return 3600*int(h)+60*int(m)+float(s)

def stamp(t):
    n=round(t*100)
    return f'0:{n//6000:02}:{n//100%60:02}.{n%100:02}'

content=[]
for row in previous.read_text().splitlines():
    if not row.startswith('Dialogue: '):
        content.append(row)
        continue
    c=row[10:].split(',',9)
    layer,a,b=c[:3]
    if layer=='6':
        continue
    if read_time(a)>=11.6:
        if layer=='5':
            c[1]=stamp(11.48)
            c[2]=stamp(13.98)
            c[9]=c[9].replace('}',r'\fad(170,180)}',1)
        else:
            continue
    else:
        begin=target_time(read_time(a))
        end=min(11.49,target_time(read_time(b)))
        if begin>=end:
            continue
        c[1],c[2]=stamp(begin),stamp(end)
    content.append('Dialogue: '+','.join(c))

speech=[
(.05,1.16,'Der |Bit| dreht sich.'),
(1.16,1.99,'Warum stehen die'),
(1.99,2.87,'|Spulen| still?'),
(2.88,4.15,'Drei |zeitversetzte|'),
(4.15,5.10,'Ströme lassen ihr'),
(5.10,5.66,'|Magnetfeld|'),
(5.66,7.00,'im |Kreis| wandern.'),
(7.00,7.68,'Der |Rotor|'),
(7.68,8.84,'ist ein Magnet.'),
(8.84,10.0,'Er folgt dem |Feld|.'),
(10.0,11.02,'Das |Getriebe| senkt'),
(11.02,12.12,'die |Drehzahl| am Bit'),
(12.12,12.72,'und erhöht'),
(12.72,13.53,'das |Drehmoment|.'),
]
def gold(text):
    return re.sub(r'\|([^|]+)\|',lambda m:r'{\c&H6BD9FF&}'+m[1]+r'{\c&HFAF7F2&}',text)

for a,b,text in speech:
    lead=r'{\pos(517,1452)}'
    content.append(f'Dialogue: 6,{stamp(a)},{stamp(b)},Speech,,0,0,0,,{lead}{gold(text)}')

(root/'fluid.ass').write_text('\n'.join(content)+'\n')
