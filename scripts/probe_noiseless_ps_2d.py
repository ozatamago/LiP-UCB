"""Two-dimensional noiseless Piyavskii--Shubert (PS) trajectories and the bound
R_T <= 3 sqrt(d) L T^{(d-1)/d} = 3 sqrt(2) L sqrt(T)  (Theorem: noiseless PS, d = 2).

Envelope  E_t(x) = min_i { f(x_i) + L ||x - x_i||_2 }  on [0,1]^2.
Maximisation (deterministic, no random numbers):
  1. coarse grid of N x N points (N = 1001, spacing h = 1e-3), kept incrementally
     (E0 <- min(E0, new cone));
  2. every coarse point whose value is within L*h/sqrt(2) of the coarse maximum is a
     candidate cell (the true maximum of an L-Lipschitz function lies within that
     tolerance of the best grid value); candidate cells are grouped into 8-connected
     components and each component is represented by its best cell; at most K = 8
     components (chosen lexicographically) are refined;
  3. each candidate is refined on `levels` = 2 successive local grids of M x M points
     (M = 81), the second centred at the first argmax with radius equal to one local
     spacing; only cones that can attain the minimum on the local square are used
     (lower bound f_i + L*max(0, dist - r*sqrt2) <= E(centre) + L*r*sqrt2).
     Final resolution 2h/(M-1)^2 ~ 6e-7.
  4. ties: candidates whose refined value agrees with the best within ABS_TOL are tied;
     the lexicographically smallest ("lexmin") or largest ("lexmax") point is taken.
Efficiency: a cone dominated everywhere by another (f_i - f_j >= L||x_i - x_j||, which
includes repeated queries of the same point) is dropped at insertion, and the coarse
grid is updated only inside the ball of radius (max E - f_t)/L around the new point,
the only region where the new cone can lower the envelope (the new cell of the
additively weighted Voronoi diagram).
Diagnostics: a brute-force check on a 1501 x 1501 grid at a few steps (using all cones,
independent of the pruning), and the number of steps on which more than K components
of near-maximal coarse cells existed (then the K lexicographically extreme ones are refined).

Outputs (results/noiseless_ps_2d_20261006/):
  trajectories.npz  R_t prefixes (t = 1..T) for every (benchmark, x1, tie) run
  summary.json      L, f*, R_T/(3 sqrt2 L sqrt T), max_t R_t/(3 sqrt2 L sqrt t),
                    log-log slopes, diagnostics
  tent2d_sweep.json R_T for the 2-D tent family (1 - L||x - c||)_+ over L and c
"""
from __future__ import annotations
import json, math, sys, time, platform
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy import ndimage
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lipucb.experiment.registry import make_benchmark  # noqa: E402

OUT = ROOT / "results/noiseless_ps_2d_20261006"
BENCHMARKS = ("single_peak_2d_mid", "multi_peak_2d", "ridge_2d")
INITIAL = ((0.0, 0.0), (1.0, 1.0), (0.5, 0.5), (0.25, 0.75), (0.75, 0.25))
TIES = ("lexmin", "lexmax")
T_MAX = 10_000
N, K, M, LEVELS = 1001, 8, 81, 2
ABS_TOL = 1e-9
CHECK_STEPS = (2, 5, 10, 30, 100, 300, 1000, 3000)
SQ2 = math.sqrt(2.0)


class PS2D:
    def __init__(self, f, L, tie, T):
        self.f, self.L, self.tie, self.T = f, L, tie, T
        g = np.linspace(0.0, 1.0, N)
        GX, GY = np.meshgrid(g, g, indexing="ij")
        self.px, self.py = GX.ravel(), GY.ravel()
        self.h = 1.0 / (N - 1)
        self.g = g; self.emax = np.inf
        self.E0 = np.full(N * N, np.inf)
        self.X = np.empty((T, 2)); self.F = np.empty(T); self.t = 0
        self.act = np.empty(T, dtype=np.int64); self.n_act = 0; self.n_dropped = 0   # active (non-dominated) cones
        self.n_over_K = 0; self.max_cand = 0; self.checks = []

    def add(self, x):
        """Observe f at x; keep only non-dominated cones; update the coarse grid locally."""
        x = np.clip(np.asarray(x, float), 0.0, 1.0)
        fx = float(self.f(x))
        self.X[self.t] = x; self.F[self.t] = fx; self.t += 1
        # Cone i is dominated by cone j everywhere iff f_i - f_j >= L ||x_i - x_j||
        # (duplicates are the equality case).  Dominated cones never attain the envelope.
        if self.n_act:
            A = self.act[:self.n_act]
            d = np.hypot(self.X[A, 0] - x[0], self.X[A, 1] - x[1])
            if np.any(fx - self.F[A] >= self.L * d - 1e-15):
                new_dominated = True
            else:
                new_dominated = False
                keep = ~(self.F[A] - fx >= self.L * d - 1e-15)
                self.n_dropped += int((~keep).sum())
                self.act[:keep.sum()] = A[keep]; self.n_act = int(keep.sum())
        else:
            new_dominated = False
        if not new_dominated:
            self.act[self.n_act] = self.t - 1; self.n_act += 1
        # The new cone lowers the envelope only where fx + L||g - x|| < E0(g) <= emax,
        # i.e. inside the ball of radius (emax - fx)/L around x: update that window only.
        emax = np.inf if self.t == 1 else self.emax
        if np.isinf(emax):
            np.minimum(self.E0, fx + self.L * np.hypot(self.px - x[0], self.py - x[1]), out=self.E0)
        else:
            rad = (emax - fx) / self.L
            i0 = max(0, int(np.floor((x[0] - rad) / self.h))); i1 = min(N - 1, int(np.ceil((x[0] + rad) / self.h)))
            j0 = max(0, int(np.floor((x[1] - rad) / self.h))); j1 = min(N - 1, int(np.ceil((x[1] + rad) / self.h)))
            E = self.E0.reshape(N, N)[i0:i1 + 1, j0:j1 + 1]
            gx = self.g[i0:i1 + 1, None]; gy = self.g[None, j0:j1 + 1]
            np.minimum(E, fx + self.L * np.hypot(gx - x[0], gy - x[1]), out=E)
        self.emax = float(self.E0.max())
        return fx

    def env_at(self, p):
        A = self.act[:self.n_act]
        d = np.hypot(self.X[A, 0] - p[0], self.X[A, 1] - p[1])
        return float(np.min(self.F[A] + self.L * d))

    def refine(self, centre, r, levels):
        c = np.asarray(centre, float)
        for _ in range(levels):
            A = self.act[:self.n_act]
            dc = np.hypot(self.X[A, 0] - c[0], self.X[A, 1] - c[1])
            lower = self.F[A] + self.L * np.maximum(0.0, dc - r * SQ2)
            upper = self.env_at(c) + self.L * r * SQ2
            rel = A[lower <= upper + 1e-12]
            gx = np.clip(np.linspace(c[0] - r, c[0] + r, M), 0.0, 1.0)
            gy = np.clip(np.linspace(c[1] - r, c[1] + r, M), 0.0, 1.0)
            LX, LY = np.meshgrid(gx, gy, indexing="ij")
            lx, ly = LX.ravel(), LY.ravel()
            E = np.full(lx.size, np.inf)
            for i in rel:
                np.minimum(E, self.F[i] + self.L * np.hypot(lx - self.X[i, 0], ly - self.X[i, 1]), out=E)
            vmax = E.max()
            tied = np.flatnonzero(E >= vmax - ABS_TOL)
            pts = np.stack([lx[tied], ly[tied]], 1)
            order = np.lexsort((pts[:, 1], pts[:, 0]))
            j = tied[order[0] if self.tie == "lexmin" else order[-1]]
            c = np.array([lx[j], ly[j]]); r = 2.0 * r / (M - 1)
        return float(E[j]), c

    def select(self):
        emax = self.emax
        tol = self.L * self.h / SQ2 + 1e-12
        mask = (self.E0 >= emax - tol).reshape(N, N)
        # Near-maximal coarse cells are grouped into 8-connected components (ties along a
        # curve, e.g. the ridge of ridge_2d, form one component); each component is
        # represented by its cell of largest E0 (lexicographic tie rule inside the component).
        labels, n_comp = ndimage.label(mask, structure=np.ones((3, 3), int))
        self.max_cand = max(self.max_cand, n_comp)
        lab = labels.ravel()
        reps = []
        for comp in range(1, n_comp + 1):
            idx = np.flatnonzero(lab == comp)
            best = idx[self.E0[idx] >= self.E0[idx].max() - 1e-12]
            order = np.lexsort((self.py[best], self.px[best]))
            reps.append(best[order[0] if self.tie == "lexmin" else order[-1]])
        reps = np.array(reps)
        if reps.size > K:
            self.n_over_K += 1
            order = np.lexsort((self.py[reps], self.px[reps]))
            reps = reps[order[:K] if self.tie == "lexmin" else order[-K:]]
        vals, pts = [], []
        for idx in reps:
            v, pt = self.refine((self.px[idx], self.py[idx]), self.h, LEVELS)
            vals.append(v); pts.append(pt)
        vals = np.array(vals); pts = np.array(pts)
        tied = np.flatnonzero(vals >= vals.max() - ABS_TOL)
        order = np.lexsort((pts[tied, 1], pts[tied, 0]))
        j = tied[order[0] if self.tie == "lexmin" else order[-1]]
        return pts[j], float(vals[j])

    def brute_check(self, chosen_val, n=1501):
        g = np.linspace(0.0, 1.0, n)
        GX, GY = np.meshgrid(g, g, indexing="ij"); gx, gy = GX.ravel(), GY.ravel()
        E = np.full(gx.size, np.inf)
        for i in range(self.t):
            np.minimum(E, self.F[i] + self.L * np.hypot(gx - self.X[i, 0], gy - self.X[i, 1]), out=E)
        return float(E.max()) - chosen_val   # > L*spacing/sqrt2 would indicate a missed maximum


def run(args):
    name, x1, tie, T = args
    t0 = time.time()
    if name.startswith("hard2d|"):
        _, Ls, cx, cy, rho = name.split("|"); L = float(Ls); c = np.array([float(cx), float(cy)]); a = L * float(rho); fstar = a
        f = lambda x: max(0.0, a - L * float(np.hypot(x[0] - c[0], x[1] - c[1])))
    elif name.startswith("tent2d|"):
        _, Ls, cx, cy = name.split("|"); L = float(Ls); c = np.array([float(cx), float(cy)]); fstar = 1.0
        f = lambda x: max(0.0, 1.0 - L * float(np.hypot(x[0] - c[0], x[1] - c[1])))
    else:
        b = make_benchmark(name); L = float(b.lipschitz_constant); fstar = float(b.optimum_value)
        f = lambda x, b=b: b.evaluate(np.asarray(x))
    ps = PS2D(f, L, tie, T)
    R = np.empty(T)
    fx = ps.add(x1); R[0] = fstar - fx
    for t in range(1, T):
        x, v = ps.select()
        if t in CHECK_STEPS:
            ps.checks.append({"t": t, "brute_max_minus_chosen": ps.brute_check(v)})
        fx = ps.add(x)
        R[t] = R[t - 1] + (fstar - fx)
    return {"name": name, "x1": list(x1), "tie": tie, "L": L, "f_star": fstar, "R": R,
            "n_over_K": ps.n_over_K, "max_cand": ps.max_cand, "checks": ps.checks,
            "n_active_cones_final": ps.n_act, "n_dominated_dropped": ps.n_dropped + (T - ps.n_act - ps.n_dropped),
            "seconds": round(time.time() - t0, 1)}


def slope(R, lo, hi):
    t = np.arange(1, R.size + 1); m = (t >= lo) & (t <= hi) & (R > 0)
    return float(np.polyfit(np.log(t[m]), np.log(R[m]), 1)[0])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bound = lambda L, t: 3.0 * SQ2 * L * np.sqrt(t)
    jobs = [(b, x1, tie, T_MAX) for b in BENCHMARKS for x1 in INITIAL for tie in TIES]
    arrays, summary = {}, {"T_max": T_MAX, "initial_points": INITIAL, "ties": TIES, "N": N, "K": K,
                           "M": M, "levels": LEVELS, "abs_tol": ABS_TOL, "check_steps": CHECK_STEPS,
                           "python": platform.python_version(), "numpy": np.__version__, "runs": []}
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(run, jobs):
            R = r["R"]; L = r["L"]; t = np.arange(1, T_MAX + 1)
            key = f"{r['name']}|x1={r['x1'][0]:g},{r['x1'][1]:g}|{r['tie']}"
            arrays[key] = R
            ratio = R / bound(L, t)
            rec = {"benchmark": r["name"], "L": L, "f_star": r["f_star"], "x1": r["x1"], "tie": r["tie"],
                   "R_T": float(R[-1]), "R_T_over_bound": float(ratio[-1]),
                   "max_R_t_over_bound": float(ratio.max()), "argmax_t": int(ratio.argmax()) + 1,
                   "slope_T/100_T/10": slope(R, T_MAX // 100, T_MAX // 10),
                   "slope_T/10_T": slope(R, T_MAX // 10, T_MAX),
                   "n_steps_over_K_candidates": r["n_over_K"], "max_candidates": r["max_cand"],
                   "n_active_cones_final": r["n_active_cones_final"],
                   "brute_checks": r["checks"], "seconds": r["seconds"]}
            summary["runs"].append(rec)
            print(f"{key:45s} R_T={R[-1]:8.2f} R_T/bound={ratio[-1]:.3f} max={ratio.max():.3f} "
                  f"slope[T/10,T]={rec['slope_T/10_T']:.3f} overK={r['n_over_K']} ({r['seconds']}s)", flush=True)
    np.savez_compressed(OUT / "trajectories.npz", **arrays)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))

    # 2-D tent family: explicit L dependence at fixed T.
    T_tent = 2_000
    jobs = [(f"tent2d|{Lt}|{c[0]}|{c[1]}", x1, tie, T_tent)
            for Lt in (0.5, 1.0, 2.0, 4.0) for c in ((0.3, 0.7), (0.5, 0.5), (0.85, 0.15))
            for x1 in ((0.0, 0.0),) for tie in ("lexmin",)]
    sweep = []
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(run, jobs):
            R = r["R"]
            sweep.append({"L": r["L"], "c": r["name"].split("|")[2:], "x1": r["x1"], "tie": r["tie"],
                          "R_T": float(R[-1]), "R_T_over_bound": float(R[-1] / bound(r["L"], T_tent)),
                          "max_R_t_over_bound": float((R / bound(r["L"], np.arange(1, T_tent + 1))).max()),
                          "n_steps_over_K_candidates": r["n_over_K"]})
            print(f"tent L={r['L']} c={r['name'].split('|')[2:]} R_T={R[-1]:.2f} ratio={sweep[-1]['R_T_over_bound']:.3f}", flush=True)
    (OUT / "tent2d_sweep.json").write_text(json.dumps({"T": T_tent, "runs": sweep}, indent=1))

    # Hard family from the lower-bound construction: f_c(x) = (a_T - L||x - c||)_+ with
    # a_T = L rho_T, rho_T = (2 pi T)^{-1/2}, so that T balls of radius rho_T cover at most
    # half of [0,1]^2.  Nine deterministic centres (3 x 3 lattice shifted off the grid).
    centres = [(0.5 + 0.3 * i + 0.0137, 0.5 + 0.3 * j + 0.0291) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    hard = []
    jobs = []
    for T in (100, 300, 1000, 3000):
        rho = 1.0 / math.sqrt(2.0 * math.pi * T)
        for c in centres:
            jobs.append((f"hard2d|1.0|{c[0]}|{c[1]}|{rho}", (0.0, 0.0), "lexmin", T))
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(run, jobs):
            _, Ls, cx, cy, rho = r["name"].split("|"); T = r["R"].size
            hard.append({"T": T, "L": 1.0, "c": [float(cx), float(cy)], "a_T": float(rho),
                         "R_T": float(r["R"][-1]), "R_T_over_a_T_T": float(r["R"][-1] / (float(rho) * T)),
                         "R_T_over_bound": float(r["R"][-1] / bound(1.0, T))})
            print(f"hard T={T} c=({float(cx):.3f},{float(cy):.3f}) R_T={r['R'][-1]:.3f} R_T/(a_T T)={hard[-1]['R_T_over_a_T_T']:.3f}", flush=True)
    (OUT / "hard2d_sweep.json").write_text(json.dumps({"T_values": [100, 300, 1000, 3000], "centres": centres, "runs": hard}, indent=1))


if __name__ == "__main__":
    main()
