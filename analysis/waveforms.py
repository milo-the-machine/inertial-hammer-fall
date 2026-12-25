"""Average shapes for the figures: along-barrel acceleration around a release, a trigger reset and a metal tap. -> waveforms.json"""
import json
import numpy as np
from experiments import RECS, HERE, HZ, detect
U = np.array([0, -1, 0.]); pre, post = 12, 34; out = {}
def cut(r, i): w = r.x[i - pre:i + post, :3]; rest = np.median(r.x[i - 16:i - 5, :3], 0); w = w - rest; a = w @ U; return a, np.linalg.norm(w - a[:, None] * U, axis=1)
S = dict(release=[], reset=[], tap=[])
for r in RECS:
    ev = detect(r.x); n = [int(e['n']) for e in ev if e['fired']]; f = r.x[:, :3] @ U; J = np.r_[np.zeros(3), f[3:] - f[:-3]]
    for a, b in zip(n, n[1:] + [len(f)]):
        S['release'].append(cut(r, a)); seg = -J[a + 40:min(b - 20, a + 1500)]
        if len(seg) > 5 and (k := a + 40 + int(seg.argmax())) + post < len(f): S['reset'].append(cut(r, k))
    for e in ev:
        if not e['fired'] and r.label(e['n']) in ('tap', 'metal_x0') and e['side'] > 1000 and int(e['n']) + post < len(f): S['tap'].append(cut(r, int(e['n'])))
for k, v in S.items():
    A = np.array([a for a, _ in v]); B = np.array([b for _, b in v]); q = lambda M, p: np.quantile(M, p, axis=0).round(0).tolist()
    out[k] = dict(n=len(v), ms=((np.arange(-pre, post)) / HZ * 1000).round(2).tolist(), along=q(A, .5), along_lo=q(A, .1), along_hi=q(A, .9), across=q(B, .5)); print(k, len(v), out[k]['along'][8:26], 'across', out[k]['across'][8:20])
json.dump(out, open(HERE / 'analysis' / 'waveforms.json', 'w'))
