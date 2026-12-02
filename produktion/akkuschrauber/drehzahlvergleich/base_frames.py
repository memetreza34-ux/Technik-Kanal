from pathlib import Path
import sys

root,original=map(Path,sys.argv[1:])
for i in range(1,451):
    folder=root/'intro-frames' if i<=33 else original/'frames'
    sys.stdout.buffer.write((folder/f'frame-{i:04d}.jpg').read_bytes())
