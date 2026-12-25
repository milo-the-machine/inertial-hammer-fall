"""Every number in the write-up comes from here. Runs the C++ detector over the recordings and writes results.json.
usage: make experiments   (or: python analysis/experiments.py)"""
import json, pathlib, subprocess, tempfile, itertools
from concurrent.futures import ThreadPoolExecutor
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent.parent
REPLAY = HERE / 'build' / 'replay'
TMP = pathlib.Path(tempfile.mkdtemp(prefix='hammerfall-'))
HZ = 986.2
KEYS = ('n', 'jump', 'side', 'back', 'size', 'twist', 'calm', 'plus', 'after', 'fired')


class Rec:
    def __init__(self, letter):
        m = json.load(open(HERE / 'data' / f'{letter}.json')); r = np.load(HERE / 'data' / f'{letter}.npz')['imu'].astype(float)
        self.letter, self.want, self.sections = letter, m['presses_asked'], m['sections']
        self.x = np.c_[r[:, :3] * m['acc_mg_per_count'], r[:, 3:] * m['gyro_dps_per_count']]

    def label(self, n):                                               # which spoken instruction was in force at sample n
        return [l for s, l in self.sections if n >= s][-1]


RECS = [Rec(l) for l in 'ABCD']


def detect(x, hz=HZ, **cfg):
    f = tempfile.NamedTemporaryFile(dir=TMP, suffix='.f32', delete=False); x.astype('<f4').tofile(f); f.close()
    out = subprocess.run([REPLAY, f.name, f'hz={hz}', *(f'{k}={v}' for k, v in cfg.items())], capture_output=True, text=True, check=True).stdout
    pathlib.Path(f.name).unlink()
    return [dict(zip(KEYS, map(float, l.split()))) for l in out.splitlines()]


def count(rec, fired_at):
    """Presses were counted per spoken section, not timed one by one. A section short of its count is a miss, over is a false shot.
    A miss and a false shot inside the same section would cancel; we cannot see that from counts alone."""
    c = {}
    for n in fired_at:
        l = rec.label(n); c[l] = c.get(l, 0) + 1
    miss = sum(max(w - c.get(l, 0), 0) for l, w in rec.want.items())
    false = sum(max(k - rec.want.get(l, 0), 0) for l, k in c.items())
    return miss, false


def score(recs=RECS, hz=HZ, xs=None, **cfg):
    out = []
    for i, r in enumerate(recs):
        x = r.x if xs is None else xs[i]
        out.append(count(r, [e['n'] * HZ / hz for e in detect(x, hz, **cfg) if e['fired']]))
    return out


def resample(x, hz):
    n = len(x) - len(x) % 2; x = x[:n]; ramp = np.linspace(0, 1, n)[:, None]; tr = x[0] * (1 - ramp) + x[-1] * ramp
    X = np.fft.rfft(x - tr, axis=0); f = np.fft.rfftfreq(n, 1 / HZ)
    if hz < HZ: X *= (1 / np.sqrt(1 + (f / (0.42 * hz)) ** 8))[:, None]
    Y = np.zeros((4 * n // 2 * 2 // 2 + 1, x.shape[1]), complex); Y[:len(X)] = X; y = np.fft.irfft(Y, 4 * n, axis=0) * 4      # 4x finer, then read between
    t = np.arange(0, n - 2, HZ / hz) * 4; i = t.astype(int); w = (t - i)[:, None]; v = y[i] * (1 - w) + y[i + 1] * w
    q = t / 4 / (n - 1); return v + x[0] * (1 - q[:, None]) + x[-1] * q[:, None]


tot = lambda s: (int(sum(a for a, _ in s)), int(sum(b for _, b in s)))
R = {}

if __name__ == '__main__':
    # 0. how much data, and the shipped rule on it
    ev = [detect(r.x) for r in RECS]
    R['data'] = dict(presses=sum(sum(r.want.values()) for r in RECS), seconds=round(sum(len(r.x) for r in RECS) / HZ, 1), samples=sum(len(r.x) for r in RECS),
                     jolts_judged=sum(map(len, ev)), seconds_no_press=round(sum(sum((b - a) for (a, l), b in zip(r.sections, [s for s, _ in r.sections[1:]] + [len(r.x)]) if l not in r.want) for r in RECS) / HZ, 1))
    base = score(); R['shipped'] = dict(per_recording=base, total=tot(base))

    # 1. what each limit is worth: remove one at a time
    off = dict(share=0, side=1e9, back=-1e9, size=1e9, twist=1e9, calm=1e9, plus=1e9, after=1e9, hold=1)
    R['remove_one'] = {k: dict(per_recording=(s := score(**{k: v})), total=tot(s)) for k, v in off.items()}
    s = score(**{k: v for k, v in off.items() if k != 'hold'}); R['jump_and_hold_only'] = dict(per_recording=s, total=tot(s))
    s = score(ay=1); R['axis_backwards'] = dict(per_recording=s, total=tot(s))

    # 2. how far each limit can move before the result changes
    R['room'] = {}
    span = dict(jump=range(100, 1600, 25), share=np.round(np.arange(0, 1.6, .05), 2), side=range(800, 4001, 100), back=range(400, 2400, 50), size=range(3000, 12001, 500),
                twist=range(80, 401, 10), calm=range(300, 5001, 100), plus=range(100, 3001, 100), after=range(500, 12001, 500))
    for k, v in span.items():
        with ThreadPoolExecutor(12) as ex: t = list(ex.map(lambda q: tot(score(**{k: q})), v))
        good = [q for q, z in zip(v, t) if z[0] <= tot(base)[0] and z[1] <= tot(base)[1]]
        R['room'][k] = dict(low=float(min(good)), high=float(max(good)), curve=[(float(q), *z) for q, z in zip(v, t)])

    # 3. the obvious simple method: one threshold on how hard the hit is. Best threshold picked with hindsight on all the data.
    def simple(r, thr, tw=None):
        a = np.linalg.norm(r.x[:, :3] - np.array([np.convolve(r.x[:, d], np.ones(201) / 201, 'same') for d in range(3)]).T, axis=1); g = np.linalg.norm(r.x[:, 3:], axis=1); out = []; last = -999
        for i in np.where(a > thr)[0]:
            if i - last > 90 and i > 200:
                last = i
                if tw is None or g[max(0, i - 10):i + 11].max() < tw: out.append(i)
        return out
    cand = [(sum(z), t, z) for t in range(400, 6001, 50) if (z := tot([count(r, simple(r, t)) for r in RECS])) or True]
    b = min(cand); R['simple_threshold'] = dict(best_mg=b[1], miss=b[2][0], false=b[2][1])
    cand = [(sum(z), t, w, z) for t in range(400, 4001, 100) for w in (100, 130, 160, 200, 250) if (z := tot([count(r, simple(r, t, w)) for r in RECS])) or True]
    b = min(cand); R['simple_threshold_plus_twist'] = dict(best_mg=b[1], best_twist=b[2], miss=b[3][0], false=b[3][1])

    # 4. a matched template: average release shape, learned from three recordings, tried on the fourth
    def shape(r, i): w = r.x[i - 6:i + 12, :3]; w = w - np.median(r.x[i - 16:i - 5, :3], 0); return w.ravel()
    T = {}
    jolts = [[int(e['n']) for e in detect(r.x) if e['n'] > 220 and e['n'] < len(r.x) - 30] for r in RECS]
    fired = [[int(e['n']) for e in q if e['fired']] for q in ev]
    for h in range(4):
        tr = [j for j in range(4) if j != h]; m = np.mean([shape(RECS[j], i) for j in tr for i in fired[j]], 0); m /= np.linalg.norm(m)
        def run(j, c, lo):
            out = []; last = -999
            for i in jolts[j]:
                v = shape(RECS[j], i); z = np.linalg.norm(v)
                if v @ m / z > c and z > lo and i - last > 90: last = i; out.append(i)
            return out
        best = min((sum(tot([count(RECS[j], run(j, c, lo)) for j in tr])), -c, lo) for c in np.arange(.3, .95, .05) for lo in range(500, 6001, 500))
        T['ABCD'[h]] = count(RECS[h], run(h, -best[1], best[2]))
    R['template_on_unseen'] = dict(per_recording=T, total=tot(T.values()))

    # 5. slower sensors. Low-pass then resample, the way a slower chip setting would behave.
    R['rate'] = {}
    for hz in (986.2, 900, 833, 750, 667, 500, 400, 333, 250, 200, 100):
        xs = [resample(r.x, hz) if hz != 986.2 else r.x for r in RECS]; same = score(xs=xs, hz=hz)
        # second line: re-tune the three size limits for this rate (hindsight, so this flatters the slow sensor)
        with ThreadPoolExecutor(12) as ex:
            grid = list(itertools.product((1, .75, .5, .35, .25, .15), (1, .75, .5, .35, .25, .15), (.55, .35, .15)))
            res = list(ex.map(lambda g: tot(score(xs=xs, hz=hz, jump=450 * g[0], back=1400 * g[1], share=g[2])), grid))
        z = min(res, key=sum); R['rate'][str(hz)] = dict(same_limits=tot(same), retuned=z)

    # 6. smaller range: clip the accelerometer
    R['range_g'] = {str(g): tot(score(xs=[np.c_[np.clip(r.x[:, :3], -g * 1000, g * 1000), r.x[:, 3:]] for r in RECS])) for g in (16, 8, 6, 4, 3, 2)}

    # 7. how wrong can the barrel direction be? (learning it is in learn_axis.py)
    R['axis_error'] = {}                                              # how wrong can the direction be?
    for deg in (0, 5, 10, 15, 20, 25, 30, 40):
        z = []
        for ph in np.arange(0, 360, 45):
            a, p = np.radians(deg), np.radians(ph); z.append(tot(score(ax=np.sin(a) * np.cos(p), ay=-np.cos(a), az=np.sin(a) * np.sin(p))))
        R['axis_error'][str(deg)] = dict(miss_mean=float(np.mean([m for m, _ in z])), false_mean=float(np.mean([f for _, f in z])), worst=max(z, key=sum))

    # 8. decide sooner
    core = dict(share=0, calm=1e9, plus=1e9, size=1e9)              # the checks that change the result by more than one
    R['core'] = dict(per_recording=(s := score(**core)), total=tot(s)); R['core_fast'] = dict(per_recording=(s := score(**core, wait=6)), total=tot(s))
    R['wait'] = {str(w): dict(total=tot(s := score(wait=w)), per_recording=s) for w in (4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 16)}

    # 8b. honest check: pick the limits on three recordings, try them on the fourth
    J = [detect(r.x, jump=100, wait=6) for r in RECS]; A = [np.array([[e[k] for k in KEYS[:-1]] for e in q]) for q in J]
    def apply(j, P):
        a = A[j]; ok = (a[:, 1] > P[0]) & (a[:, 2] < P[1]) & (a[:, 3] > P[2]) & (a[:, 5] < P[3]) & (a[:, 8] < 5000); last = -999; out = []
        for n in a[ok, 0]:
            if n - last > 90: last = n; out.append(n)
        return count(RECS[j], out)
    G = list(itertools.product((200, 300, 400, 450, 500, 600), (1400, 1600, 1800, 2100, 2400, 2800), (1000, 1100, 1200, 1300, 1400, 1500, 1600), (110, 130, 145, 160, 180, 210)))
    Z = np.array([[apply(j, g) for j in range(4)] for g in G]); L = {}
    for h in range(4):
        o = [j for j in range(4) if j != h]; e = Z[:, o].sum((1, 2)); tie = np.where(e == e.min())[0]
        mid = np.median(np.array(G)[tie], 0); pick = tie[np.abs((np.array(G)[tie] - mid) / mid).sum(1).argmin()]      # the most central of the tied winners
        L['ABCD'[h]] = dict(limits=G[pick], train_errors=int(e.min()), unseen=[int(v) for v in Z[pick, h]], tied=len(tie), unseen_worst_tie=[int(v) for v in Z[tie, h][Z[tie, h].sum(1).argmax()]])
    R['unseen'] = dict(folds=L, total=[sum(v['unseen'][q] for v in L.values()) for q in (0, 1)])

    # 9. how far the aim point has moved, from rotation alone, by the time a light could flash. 10 ft.
    MM = 3048 * np.pi / 180; mv = {t: [] for t in range(0, 41)}
    for r, q in zip(RECS, ev):
        g = r.x[:, 3:]; w = 200; k = len(g) // w; b = g[:k * w].reshape(k, w, 3); sd = b.std(1).max(1); g = g - np.median(b.mean(1)[sd <= np.quantile(sd, .05)], 0)
        for e in q:
            if e['fired']:
                i = int(e['n']); c = np.cumsum(g[i - 4:i + 45, [0, 2]], 0) / HZ * MM
                for t in mv: mv[t].append(float(np.hypot(*c[4 + t])))
    R['aim_drift_mm_at_10ft'] = {str(t): dict(median=round(float(np.median(v)), 1), p90=round(float(np.quantile(v, .9)), 1), worst=round(max(v), 1)) for t, v in mv.items()}

    # 10. trigger reset: the first shove the OTHER way, after each detected release
    gap = []; rs = []
    for r, q in zip(RECS, ev):
        f = r.x[:, :3] @ np.array([0, -1, 0.]); J = np.r_[np.zeros(3), f[3:] - f[:-3]]
        n = [int(e['n']) for e in q if e['fired']]
        for a, b in zip(n, n[1:] + [len(f)]):
            seg = -J[a + 40:min(b - 20, a + 1500)]
            if len(seg) > 5: k = int(seg.argmax()); gap.append((k + 40) / HZ * 1000); rs.append(float(seg[k]))
    R['reset'] = dict(n=len(gap), over_300mg=int(sum(v > 300 for v in rs)), median_ms=round(float(np.median(gap)), 0), median_mg=round(float(np.median(rs)), 0))

    # 11. the numbers seen in real presses, for anyone choosing limits
    P = [e for q in ev for e in q if e['fired']]
    R['seen_in_shots'] = {k: dict(min=round(min(e[k] for e in P)), median=round(float(np.median([e[k] for e in P]))), max=round(max(e[k] for e in P))) for k in KEYS[1:-1]}
    m = [e for e in ev[3] if not e['fired'] and RECS[3].label(e['n']) == 'hard_x10' and e['back'] > 1400 and all(abs(e['n'] - f['n']) > 95 for f in ev[3] if f['fired'])]; R['the_miss'] = m
    old = HERE / 'analysis' / 'results.json'
    if old.exists() and 'learned_axis' in (o := json.load(open(old))): R['learned_axis'] = o['learned_axis']      # made by learn_axis.py
    json.dump(R, open(HERE / 'analysis' / 'results.json', 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o))
    for k, v in R.items(): print(k, '->', json.dumps(v, default=lambda o: o.item() if hasattr(o, 'item') else list(o))[:1500])
