#!/usr/bin/env python3
"""Smoke test for one batch: gives each effect its own window, renders a mid-effect still for each,
and builds a contact sheet.

usage: python tests/smoke.py <batch-module.py> <clip.mp4> <outdir> [--video]
The clip is looped so every effect gets a 3 second window. Exits non-zero if anything fails to render.
"""
import glob, json, os, subprocess, sys
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import core

batch, clip, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
before = set(core.EFFECTS)
import importlib.util
spec = importlib.util.spec_from_file_location('b', os.path.join(ROOT, 'effects', os.path.basename(batch)))
mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
names = [n for n in core.EFFECTS if n not in before]
WIN = 3.0
plan = [{'fx': n, 'start': i * WIN + 0.2, 'end': (i + 1) * WIN} for i, n in enumerate(names)]
json.dump({'effects': plan}, open(os.path.join(out, 'plan.json'), 'w'), indent=1)

long = os.path.join(out, 'long.mp4')
need = len(names) * WIN + 0.5
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-stream_loop', '-1', '-i', clip, '-t', str(need), '-c:v', 'libx264', '-crf', '18', '-an', long], check=True)

mids = [p['start'] + 1.3 for p in plan]
py = sys.executable


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode:
        tail = [l for l in r.stderr.splitlines() if not l.startswith(('INFO', 'WARNING', 'W0', 'I0', '[ WARN'))][-8:]
        sys.exit('FAIL while rendering:\n' + '\n'.join(tail))
run([py, os.path.join(ROOT, 'scripts', 'fx.py'), '--plan', os.path.join(out, 'plan.json'), long, os.path.join(out, 'still.png'),
     '--still', ','.join(f'{m:.2f}' for m in mids), '--width', '720'])
tiles = []
for n, m in zip(names, mids):
    p = os.path.join(out, f'still_{m:.2f}.png')
    if not os.path.exists(p): sys.exit(f'FAIL: no frame for {n}')
    im = cv2.imread(p); im = cv2.resize(im, (360, int(im.shape[0] * 360 / im.shape[1])))
    cv2.putText(im, n, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 4); cv2.putText(im, n, (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    tiles.append(im)
while len(tiles) % 5: tiles.append(np.zeros_like(tiles[0]))
sheet = np.vstack([np.hstack(tiles[i:i + 5]) for i in range(0, len(tiles), 5)])
cv2.imwrite(os.path.join(out, 'sheet.jpg'), sheet)
print(f'OK: {len(names)} effects rendered -> {os.path.join(out, "sheet.jpg")}')
if '--video' in sys.argv:
    final = os.path.join(out, 'batch.mp4')
    run([py, os.path.join(ROOT, 'scripts', 'fx.py'), '--plan', os.path.join(out, 'plan.json'), long, final, '--width', '720'])
    print('video ->', final)
