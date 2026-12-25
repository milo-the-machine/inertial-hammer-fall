"""Second round of experiments, most of them suggested by the outside review: how far the timing settings can move, where the kick really points,
how early a shot can be called, and which simpler versions fail. Same recordings, same C++ detector. -> variations.json
usage: python analysis/variations.py"""
import itertools, json
import numpy as np
from experiments import RECS, HERE, HZ, count, detect, resample, score, tot

U = np.array([0, -1, 0.]); V = {}
ang = lambda a, b: float(np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))))
unit = lambda v: v / np.linalg.norm(v)
ev = [detect(r.x) for r in RECS]
press = [[int(e['n']) for e in q if e['fired'] and r.label(e['n']) in r.want] for r, q in zip(RECS, ev)]

# 1. timing settings, one at a time
V['timing'] = {k: {str(v): tot(score(**{k: v})) for v in vals} for k, vals in dict(
    hold=(10, 30, 50, 60, 70, 91, 130, 170, 200, 210, 220), step=(1, 2, 3, 4, 5, 6), backms=(2, 3, 4, 5, 6, 7, 8, 9, 10, 12), peak=(1, 2, 3), wait=(1, 2, 3, 4, 5, 6, 8, 13, 16, 20)).items()}
V['together_share_calm_plus'] = tot(score(share=0, calm=1e9, plus=1e9)); V['side_2400'] = score(side=2400)

# 2. where the kick points
D = [np.array([r.x[n, :3] - r.x[n - 3, :3] for n in p]) for r, p in zip(RECS, press)]; m = unit(np.vstack(D).mean(0))
V['kick_direction'] = dict(presses=sum(map(len, D)), unit=m.round(3).tolist(), degrees_from_hand_set=round(ang(m, U), 1), per_recording=[round(ang(d.mean(0), U), 1) for d in D],
                           used_as_direction=tot(score(ax=m[0], ay=m[1], az=m[2])))
rng = np.random.default_rng(20261225); L = json.load(open(HERE / 'analysis' / 'results.json')).get('learned_axis', {})
V['learned_typical'] = {n: {k: dict(miss=float(np.median([a for a, _ in v['miss_false']])), false=float(np.median([b for _, b in v['miss_false']])), more_false_than_hand_set=sum(b > 1 for _, b in v['miss_false']),
                                    angle=[min(v['angle_from_ours']), max(v['angle_from_ours'])]) for k, v in L[n].items()} for n in ('presses_only', 'presses_and_handling') if n in L}

# 3. the simple way to learn the direction: sharpest change in each single-press period
A = []
for r in RECS[:2]:
    for (s, l), e in zip(r.sections, [s for s, _ in r.sections[1:]] + [len(r.x)]):
        if l.startswith('press'): d = r.x[s + 3:e, :3] - r.x[s:e - 3, :3]; A.append(round(ang(d[np.linalg.norm(d, axis=1).argmax()], U)))
V['sharpest_change'] = dict(degrees=A, over_90=sum(a >= 90 for a in A), of=len(A))

# 4. call it at the first wait from 1 to 6 ms at which every check passes
seen = [{} for _ in RECS]
for w in range(1, 7):
    for r, s in zip(RECS, seen):
        for e in detect(r.x, wait=w, hold=1):
            if e['fired']: s.setdefault(int(e['n']), w)
def held(ns):
    out = []; last = -999
    for n in sorted(ns):
        if n - last > 90: last = n; out.append(n)
    return out
V['first_moment'] = dict(total=tot([count(r, held(s)) for r, s in zip(RECS, seen)]), presses=sum(map(len, press)), called_by_ms={str(w): sum(s.get(n, 99) <= w for p, s in zip(press, seen) for n in p) for w in range(1, 7)})

# 5. spacing of the calls in each multi-press part
V['gaps_ms'] = {f'{r.letter} {l}': np.round(np.diff([n for n in p if r.label(n) == l]) / HZ * 1000).astype(int).tolist() for r, p in zip(RECS, press) for l, w in r.want.items() if w > 1}

# 6. reset: strongest opposite shove after each detection, against the same measure in still and aiming parts
f = [r.x[:, :3] @ U for r in RECS]; J = [np.r_[np.zeros(3), q[3:] - q[:-3]] for q in f]; null = []
for r, j in zip(RECS, J):
    for (s, l), e in zip(r.sections, [s for s, _ in r.sections[1:]] + [len(r.x)]):
        if l in ('still', 'aim'): null += [float(-j[a:a + 300].min()) for a in range(s + 500, e - 600, 150)]
V['reset_null'] = dict(windows=len(null), window_ms=round(300 / HZ * 1000), over_300mg=sum(v > 300 for v in null), median_mg=round(float(np.median(null))) if null else None)

# 7. versions with less information
def one_axis(q, j, full):
    out = []; last = -999
    for i in range(200, len(q) - 14):
        if j[i] > 450 and j[i] >= j[i - 1] and j[i] > j[i + 1] and q[i] - q[i:i + 8].min() > 1400 and i - last > 90:
            if not full or (np.abs(j[i - 12:i - 4]).max() < 1500 and (-j[i - 10:i - 2]).max() < 1000 and np.abs(j[i - 100:i - 15]).max() < 5000): last = i; out.append(i)
    return out
def no_direction(x, jump=450, back=1400, twist=160):
    a = x[:, :3]; w = np.linalg.norm(x[:, 3:], axis=1); d = np.zeros_like(a); d[3:] = a[3:] - a[:-3]; t = np.linalg.norm(d, axis=1); out = []; last = -999
    for i in range(200, len(a) - 14):
        if t[i] > jump and t[i] >= t[i - 1] and t[i] > t[i + 1] and i - last > 90:
            q = a[i:i + 8] @ (d[i] / t[i])
            if q[0] - q.min() > back and w[i - 10:i + 11].max() < twist and t[i - 12:i - 4].max() < 1500 and t[i - 100:i - 15].max() < 5000: last = i; out.append(i)
    return out
V['no_gyroscope'] = tot(score(twist=1e9))
V['one_axis'] = {n: tot([count(r, one_axis(q, j, k)) for r, q, j in zip(RECS, f, J)]) for n, k in (('jump_back_hold', False), ('plus_quiet_checks', True))}
V['no_direction'] = dict(same_limits=tot([count(r, no_direction(r.x)) for r in RECS]), best_with_hindsight=min((tot([count(r, no_direction(r.x, *g)) for r in RECS]) for g in itertools.product((450, 700, 900), (1400, 1800, 2200), (100, 130, 160))), key=sum))

# 8. other rates
def best(xs, hz, **kw): return min((tot(score(xs=xs, hz=hz, jump=450 * a, back=1400 * b, share=c, **kw)) for a, b, c in itertools.product((1, .75, .5, .35, .25, .15, .08), (1, .75, .5, .35, .25, .15, .08), (.55, .35, .15))), key=sum)
V['100_a_second_wider_window'] = best([resample(r.x, 100) for r in RECS], 100, backms=21, wait=31)
V['half_rate'] = dict(every_second_reading=best([r.x[::2] for r in RECS], HZ / 2), average_of_pairs=best([(r.x[:len(r.x) // 2 * 2:2] + r.x[1::2][:len(r.x) // 2]) / 2 for r in RECS], HZ / 2))
def faster(x, k):
    n = len(x) - len(x) % 2; x = x[:n]; ramp = np.linspace(0, 1, n)[:, None]; tr = x[0] * (1 - ramp) + x[-1] * ramp; X = np.fft.rfft(x - tr, axis=0)
    Y = np.zeros((k * n // 2 + 1, 6), complex); Y[:len(X)] = X; r2 = np.linspace(0, 1, k * n)[:, None]; return np.fft.irfft(Y, k * n, axis=0) * k + x[0] * (1 - r2) + x[-1] * r2
V['faster_same_limits'] = {str(k): tot(score(xs=[faster(r.x, k) for r in RECS], hz=HZ * k)) for k in (2, 4, 6, 8)}

# 9. flaws in the recordings
V['recordings'] = {r.letter: dict(readings_at_range_limit=int((np.abs(r.x[:, :3]) >= 15990).any(1).sum()), typical_g=round(float(np.median(np.linalg.norm(r.x[:, :3], axis=1))) / 1000, 3), gyro_offset_dps=round(float(np.linalg.norm(np.median(r.x[:, 3:], 0))), 1)) for r in RECS}

json.dump(V, open(HERE / 'analysis' / 'variations.json', 'w'), indent=1, default=lambda o: o.item() if hasattr(o, 'item') else list(o))
for k, v in V.items(): print(k, '->', json.dumps(v, default=lambda o: o.item() if hasattr(o, 'item') else list(o)))
