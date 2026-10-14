"""Exact one-dimensional noiseless Piyavskii--Shubert (PS) trajectories and the
horizon-independent bound R_T <= 2L (Theorem: noiseless PS, d = 1).

Envelope fhat_t(x) = min_i { f(x_i) + L |x - x_i| } on [0, 1], maximized exactly:
between two adjacent observed points x_i < x_j the envelope is the minimum of the
two adjacent cones (all other cones dominate them by the Lipschitz property), so
its maximum is at the cone intersection x = (x_i + x_j)/2 + (f_j - f_i)/(2L);
left of the smallest point and right of the largest point the envelope is
maximized at the endpoints 0 and 1. The argmax is therefore taken over these
candidates only, with deterministic leftmost / rightmost tie-breaking among
candidates whose envelope values agree up to an absolute tolerance of 1e-12.

Outputs (results/noiseless_ps_2L_20260930/):
  trajectories.npz  R_t prefixes for every (benchmark, x1, tie) run
  summary.json      L, f*, max_t R_t/(2L), R_T/(2L), saturation times
  tent_sweep.json   R_T for the tent family (1 - L|x - c|)_+ over L and c
"""
from __future__ import annotations
import heapq, json, math, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lipucb.experiment.registry import make_benchmark  # noqa: E402

OUT = ROOT / "results/noiseless_ps_2L_20260930"
BENCHMARKS = ("triangle_1d", "sine_1d", "triangle_peak08", "sine_peak08")
INITIAL = (0.0, 0.25, 0.5, 0.75, 1.0)
TIES = ("leftmost", "rightmost")
T_MAX = 100_000
ABS_TOL = 1e-12   # envelope values lie in [0, 1 + L]; ties within this are equal


def exact_ps(f, L, fstar, x1, tie, T):
    """Return the regret prefix R_t (t = 1..T) of exact PS started at x1."""
    xs = {}                 # x -> f(x)
    right = {}              # left endpoint -> right endpoint of a live interval
    heap = []               # (-value, candidate x, left key, right key)
    NEG, POS = -math.inf, math.inf

    def push(a, b):
        # interval (a, b); a = -inf or b = +inf for the boundary pieces
        if a == NEG:
            xc, val = 0.0, xs[b] + L * b
        elif b == POS:
            xc, val = 1.0, xs[a] + L * (1.0 - a)
        else:
            xc = 0.5 * (a + b) + (xs[b] - xs[a]) / (2.0 * L)
            xc = min(max(xc, a), b)
            val = xs[a] + L * (xc - a)
        right[a] = b
        # Quantised value as the primary key (ties within ABS_TOL fall into the
        # same bucket) and the candidate position as the secondary key, so the
        # leftmost / rightmost tie rule is resolved by the heap order itself.
        bucket = -math.floor(val / ABS_TOL + 0.5)
        heapq.heappush(heap, (bucket, xc if tie == "leftmost" else -xc, xc, a, b))

    def valid(entry):
        a, b = entry[3], entry[4]
        return right.get(a) == b

    regret = np.empty(T)
    x = float(x1); fx = float(f(x)); xs[x] = fx
    regret[0] = fstar - fx
    push(NEG, x); push(x, POS)
    for t in range(1, T):
        while not valid(heap[0]):
            heapq.heappop(heap)
        _, _, xc, a, b = heapq.heappop(heap)
        del right[a]
        if xc in xs:            # degenerate: same point again (interval of width 0)
            xc = math.nextafter(xc, 0.5)
        fx = float(f(xc)); xs[xc] = fx
        regret[t] = regret[t - 1] + (fstar - fx)
        push(a, xc); push(xc, b)
    return regret


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    arrays, summary = {}, {"T_max": T_MAX, "initial_points": INITIAL, "ties": TIES,
                           "abs_tol": ABS_TOL, "runs": []}
    for name in BENCHMARKS:
        b = make_benchmark(name)
        L = float(b.lipschitz_constant); fstar = float(b.optimum_value)
        f = lambda x, b=b: b.evaluate(np.array([x]))
        for x1 in INITIAL:
            for tie in TIES:
                t0 = time.time()
                R = exact_ps(f, L, fstar, x1, tie, T_MAX)
                key = f"{name}|x1={x1:g}|{tie}"
                arrays[key] = R.astype(np.float64)
                ratio = R / (2.0 * L)
                final = float(ratio[-1])
                sat99 = int(np.argmax(R >= 0.99 * R[-1])) + 1
                summary["runs"].append({
                    "benchmark": name, "L": L, "f_star": fstar, "x1": x1, "tie": tie,
                    "R_T_over_2L": final, "max_R_t_over_2L": float(ratio.max()),
                    "argmax_t": int(ratio.argmax()) + 1, "t_reach_99pct_of_final": sat99,
                    "R_T": float(R[-1]), "seconds": round(time.time() - t0, 2)})
                print(f"{key:40s} L={L:.4f} R_T/(2L)={final:.4f} max={ratio.max():.4f} "
                      f"t99={sat99} ({time.time()-t0:.1f}s)", flush=True)
    np.savez_compressed(OUT / "trajectories.npz", **arrays)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))

    # Tent family: explicit L dependence.
    sweep = []
    for Lt in (0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0):
        for c in (0.1, 0.3, 0.5, 0.7, 0.9):
            f = lambda x, Lt=Lt, c=c: max(0.0, 1.0 - Lt * abs(x - c))
            for x1 in (0.0, 0.5):
                for tie in TIES:
                    R = exact_ps(f, Lt, 1.0, x1, tie, 10_000)
                    sweep.append({"L": Lt, "c": c, "x1": x1, "tie": tie,
                                  "R_T": float(R[-1]), "max_R_t_over_2L": float(R.max() / (2 * Lt))})
        print(f"tent L={Lt}: max R_T/(2L) over c,x1,tie = "
              f"{max(r['R_T']/(2*Lt) for r in sweep if r['L']==Lt):.4f}", flush=True)
    (OUT / "tent_sweep.json").write_text(json.dumps({"T": 10_000, "runs": sweep}, indent=1))


if __name__ == "__main__":
    main()
