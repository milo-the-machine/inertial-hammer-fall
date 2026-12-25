"""Can the detector learn which way it was mounted? Tested at random angles. (A simpler method that failed is in variations.py, part 3.)
Learned on recording A only (single presses, one per spoken cue). Scored on B, C and D, which the learning never sees.
usage: python analysis/learn_axis.py   -> adds 'learned_axis' to results.json"""
import json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from experiments import RECS, HERE, detect, score, tot


def sphere(n):                                                        # n directions spread evenly
    i = np.arange(n) + .5; p = np.arccos(1 - 2 * i / n); t = np.pi * (1 + 5 ** .5) * i
    return np.c_[np.cos(t) * np.sin(p), np.sin(t) * np.sin(p), np.cos(p)]


def grade(x, spans, u, quiet=()):
    """Run the real detector with barrel direction u. Good directions give exactly one release per cue, with room to spare."""
    good = 0; room = []
    for a, b in spans:
        f = [e for e in detect(x[max(0, a - 250):b], ax=u[0], ay=u[1], az=u[2]) if e['fired']]
        good += len(f) == 1; good -= max(0, len(f) - 1)
        if len(f) == 1: room.append(min(f[0]['back'] / 1400, f[0]['jump'] / 450, 1800 / max(f[0]['side'], 1)))
    for a, b in quiet:                                                # handling with no press: every release here is a mistake
        good -= sum(e['fired'] for e in detect(x[max(0, a - 250):b], ax=u[0], ay=u[1], az=u[2]))
    return good, (float(np.mean(room)) if room else 0.)


def learn(x, spans, quiet=(), n=400):
    """Try directions all over the sphere, keep the ones that work best, average them, then refine nearby."""
    U = sphere(n)
    for spread in (None, 12, 5):
        if spread: r = np.radians(spread); rng = np.random.default_rng(1); U = u + rng.normal(size=(80, 3)) * r; U /= np.linalg.norm(U, axis=1)[:, None]
        with ThreadPoolExecutor(12) as ex: g = list(ex.map(lambda q: grade(x, spans, q, quiet), U))
        top = max(a for a, _ in g); w = np.array([b if a == top else 0 for a, b in g]); best = U[int(w.argmax())]
        w = w * (U @ best > np.cos(np.radians(35))) ; w = np.where(w >= .9 * w.max(), w, 0)
        u = (U * w[:, None]).sum(0); u /= np.linalg.norm(u)
    return u, top


if __name__ == '__main__':
    rng = np.random.default_rng(20261225)
    def rot():
        q = rng.normal(size=4); q /= np.linalg.norm(q); w, x, y, z = q
        return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
    A = RECS[0]; ends = [s for s, _ in A.sections[1:]] + [len(A.x)]; sec = {l: (s, e) for (s, l), e in zip(A.sections, ends)}
    out = {}; quiet = [sec[k] for k in ('grip', 'tap', 'set')]           # about 22 s of gripping, tapping and setting it down
    for name, q in (('presses_only', ()), ('presses_and_handling', quiet)):
        out[name] = {}
        for k in (3, 5, 10):
            ang = []; err = []
            for trial in range(10):
                M = rot(); xs = [np.c_[r.x[:, :3] @ M.T, r.x[:, 3:] @ M.T] for r in RECS]; pick = sorted(rng.choice(10, k, replace=False))
                u, top = learn(xs[0], [sec[f'press{p + 1}'] for p in pick], q); true = M @ np.array([0, -1, 0.])
                ang.append(round(float(np.degrees(np.arccos(np.clip(u @ true, -1, 1)))), 1)); err.append(tot(score(RECS[1:], xs=xs[1:], ax=u[0], ay=u[1], az=u[2])))
            out[name][str(k)] = dict(angle_from_ours=ang, miss_false=err, presses_scored=80); print(name, k, 'angle', ang, 'errors', err, flush=True)
    b = tot(score(RECS[1:])); out['fixed_axis_same_recordings'] = b; print('hand-set direction on the same three', b)
    p = HERE / 'analysis' / 'results.json'; R = json.load(open(p)); R['learned_axis'] = out; json.dump(R, open(p, 'w'), indent=1)
