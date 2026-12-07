"""Entrypoint for the Astral Age Sprint entry.

Copies the pre-rendered keyframes sheet (keyframes.jpg, made from
video.mp4 with the exact commands in RULES.txt) to the output directory
as entry.png and prints its path. Standard library only.
"""
import os
import shutil

src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'keyframes.jpg')
out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
os.makedirs(out_dir, exist_ok=True)
out = os.path.join(out_dir, 'entry.png')
if not os.path.isfile(src):
    raise SystemExit('keyframes.jpg missing next to main.py')
shutil.copyfile(src, out)
print(out)
print('bytes:', os.path.getsize(out))
