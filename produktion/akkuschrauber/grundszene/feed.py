from pathlib import Path
import sys
import time

root=Path(sys.argv[1])
for i in range(1,451):
    path=root/'frames'/f'frame-{i:04d}.jpg'
    deadline=time.monotonic()+75
    while time.monotonic()<deadline:
        try:
            data=path.read_bytes()
            if data.endswith(b'\xff\xd9'):
                break
        except FileNotFoundError:
            pass
        time.sleep(.15)
    else:
        raise RuntimeError(f'Renderbild fehlt oder ist unvollständig: {path.name}')
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()
