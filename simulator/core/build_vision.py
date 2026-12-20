"""Build the isolated N657 intensity analysis kernel for the local browser."""
import base64
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
src=here.parent.parent/'firmware/targets/n657'
files=[here/'vision_port.c',src/'vision.c',src/'vision.h',src/'stream.h',src/'line.h',
       src.parent.parent/'tvp5150_start.h']
inputs=hashlib.sha256(b''.join(f.read_bytes() for f in files)).hexdigest()
with tempfile.TemporaryDirectory() as folder:
    out=Path(folder)/'vision.wasm'
    subprocess.run([os.getenv('CLANG','clang-19'),'--target=wasm32','-std=c11','-ffreestanding',
                    '-fno-builtin','-ffunction-sections','-nostdlib','-Oz','-Wall','-Wextra','-Werror',
                    '-I'+str(src),'-I'+str(src.parent.parent),
                    '-Wl,--no-entry,--export-memory,--strip-all,--gc-sections',
                    *['-Wl,--export='+n for n in 'samples edges_out light across down inspect'.split()],
                    *files[:2],'-o',out],check=True)
    raw=out.read_bytes()
dest=here/'vision.js'
data=(f'// Generated from N657 vision.c by build_vision.py\n// input sha256 {inputs}\n'
      f'// wasm sha256 {hashlib.sha256(raw).hexdigest()}\n'
      f'globalThis.NuronVision="{base64.b64encode(raw).decode()}";\n')
if sys.argv[1:]==['--check']:
    if dest.read_text()!=data:
        sys.exit('Vision kernel is stale')
elif not sys.argv[1:]:
    dest.write_text(data)
else:
    sys.exit('Use --check or no arguments')
print(data.splitlines()[2])
