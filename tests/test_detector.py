"""Checks that the published detector still gives the published answers, and that the data holds motion and nothing else."""
import json, pathlib, sys
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(HERE / 'analysis'))
from experiments import RECS, detect, score, tot

ok = 0
def check(name, cond):
    global ok
    print(('pass  ' if cond else 'FAIL  ') + name); ok += cond
    if not cond: sys.exit(1)

for l in 'ABCD':
    z = np.load(HERE / 'data' / f'{l}.npz'); check(f'recording {l}: motion only, six columns, no sound', z.files == ['imu'] and z['imu'].ndim == 2 and z['imu'].shape[1] == 6)
check('95 presses asked for', sum(sum(r.want.values()) for r in RECS) == 95)
check('published result: 1 missed, 1 false', score() == [(0, 0), (0, 0), (0, 1), (1, 0)])
check('deciding after 6 ms gives the same result', score(wait=6) == score())
still = np.tile([0, 0, 1000, 0, 0, 0.], (5000, 1)); check('a still gun never fires', not detect(still))
rng = np.random.default_rng(0); check('sensor noise never fires', not any(e['fired'] for e in detect(still + rng.normal(size=still.shape) * [8, 8, 8, .3, .3, .3])))
# turning sensor and settings together must change nothing
q, _ = np.linalg.qr(rng.normal(size=(3, 3))); q *= np.sign(np.linalg.det(q)); r = RECS[0]; u = q @ np.array([0, -1, 0.])
a = [int(e['n']) for e in detect(r.x) if e['fired']]; b = [int(e['n']) for e in detect(np.c_[r.x[:, :3] @ q.T, r.x[:, 3:] @ q.T], ax=u[0], ay=u[1], az=u[2]) if e['fired']]
check('any mounting angle works when the direction is set to match', a == b)
check('upside-down barrel direction does not work, so direction matters', tot(score(ay=1))[0] > 20)
print(ok, 'checks passed')
