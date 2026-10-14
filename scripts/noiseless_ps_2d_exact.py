"""Exact noiseless PS in two dimensions by incremental maintenance of envelope vertices.

The envelope U_t(x) = min_i (f_i + L ||x - x_i||) is the lower envelope of cones.  Over the
unit square its maximizer is a vertex of the arrangement: an additively weighted Voronoi
(Apollonius) vertex where three cones are equal, a point of a domain edge where two cones
are equal, or a corner (one or two active cones cannot be maximal elsewhere, because the
minimum then increases along the bisector or along the edge).

Incremental update.  Adding the observation (x_t, f_t) lowers U only inside the closed disc
B_t of radius r_t = (max U_{t-1} - f_t) / L around x_t.  Outside B_t the arrangement, hence its
vertices and their values, is unchanged.  Inside B_t only cones with
f_i + L dist(x_i, B_t) <= max U_{t-1} can be active, so the new vertices inside B_t are
enumerated in closed form from those cones only and scored exactly with the same cones.
The maintained list therefore contains every vertex of the current arrangement with its
exact value, and the selected point is the lexicographic extreme among the vertices whose
value is within ABS_TOL of the maximum.  No grid is used for the selection.  Deterministic;
floating point only (closed-form roots).  A brute-force 1501^2 grid evaluation at a few
rounds is kept as an audit: the grid maximum is a lower bound and must not exceed the
selected value by more than rounding.
"""
import sys, time, json, math, platform
from itertools import combinations
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lipucb.experiment.registry import make_benchmark  # noqa: E402

OUT = ROOT / "results/noiseless_ps_2d_exact_20261006"
BENCHMARKS = ["single_peak_2d_mid", "multi_peak_2d", "ridge_2d"]
INITIAL = [(0.0, 0.0), (1.0, 1.0), (0.5, 0.5), (0.25, 0.75), (0.75, 0.25)]
TIES = ["lexmin", "lexmax"]
T_MAX = 10_000
ABS_TOL = 1e-9        # ties: candidates within this value of the maximum
VERT_TOL = 1e-7       # a candidate is a vertex if the active cones agree within this (after Newton polishing)
CHECK_STEPS = (2, 5, 10, 30, 100, 300, 1000, 3000)
SQ2 = math.sqrt(2.0)
CORNERS = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], float)


def _stable_roots(a, b, c):
    """Real roots of a x^2 + b x + c = 0, elementwise, with the cancellation-free formula.
    Returns (r1, r2, disc); non-existent roots are NaN."""
    lin = np.abs(a) < 1e-14
    disc = b * b - 4 * a * c
    sq = np.sqrt(np.maximum(disc, 0.0))
    q = -0.5 * (b + np.where(b >= 0, sq, -sq))
    with np.errstate(divide="ignore", invalid="ignore"):
        r1 = np.where(lin, -c / np.where(np.abs(b) > 1e-14, b, np.nan), q / np.where(lin, 1.0, a))
        r2 = np.where(lin, np.nan, c / np.where(np.abs(q) > 0, q, np.nan))
    bad = ~lin & (disc < -1e-12)
    r1 = np.where(bad, np.nan, r1); r2 = np.where(bad, np.nan, r2)
    return r1, r2, disc


def _polish(C, P, W, tri, iters=4):
    """Newton iterations on ||x-p_i|| + w_i = r (i = 0,1,2) for each candidate row."""
    x = C.copy(); r = None
    for _ in range(iters):
        d = [np.hypot(x[:, 0] - P[tri[:, k], 0], x[:, 1] - P[tri[:, k], 1]) for k in range(3)]
        g = [d[k] + W[tri[:, k]] for k in range(3)]
        r = (g[0] + g[1] + g[2]) / 3.0
        # Jacobian of F_k = d_k + w_k - r w.r.t. (x, y, r): ((x-p_k)/d_k, (y-p_k)/d_k, -1)
        J = np.empty((C.shape[0], 3, 3)); Fv = np.empty((C.shape[0], 3))
        for k in range(3):
            dk = np.where(d[k] > 1e-300, d[k], 1e-300)
            J[:, k, 0] = (x[:, 0] - P[tri[:, k], 0]) / dk; J[:, k, 1] = (x[:, 1] - P[tri[:, k], 1]) / dk; J[:, k, 2] = -1.0
            Fv[:, k] = g[k] - r
        try:
            step = np.linalg.solve(J, Fv[:, :, None])[:, :, 0]
        except np.linalg.LinAlgError:
            return x
        ok = np.isfinite(step).all(axis=1) & (np.abs(step[:, :2]).max(axis=1) < 1e-3)
        x[ok] -= step[ok, :2]
    return x


def apollonius_batch(P, W, tri):
    """For each row (i,j,k): points x with ||x-P_i|| + W_i = r for all three sites (up to 2)."""
    p0, p1, p2 = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
    w0, w1, w2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
    a1, a2 = 2.0 * (p1 - p0), 2.0 * (p2 - p0)
    b1, b2 = 2.0 * (w1 - w0), 2.0 * (w2 - w0)
    c1 = (p1 * p1).sum(1) - (p0 * p0).sum(1) - (w1 * w1 - w0 * w0)
    c2 = (p2 * p2).sum(1) - (p0 * p0).sum(1) - (w2 * w2 - w0 * w0)
    det = a1[:, 0] * a2[:, 1] - a1[:, 1] * a2[:, 0]
    ok = np.abs(det) >= 1e-14
    det = np.where(ok, det, 1.0)
    x0 = np.stack([a2[:, 1] * c1 - a1[:, 1] * c2, -a2[:, 0] * c1 + a1[:, 0] * c2], 1) / det[:, None]
    x1 = np.stack([a2[:, 1] * b1 - a1[:, 1] * b2, -a2[:, 0] * b1 + a1[:, 0] * b2], 1) / det[:, None]
    d0 = x0 - p0
    qa = (x1 * x1).sum(1) - 1.0; qb = 2.0 * ((d0 * x1).sum(1) + w0); qc = (d0 * d0).sum(1) - w0 * w0
    r1, r2, disc = _stable_roots(qa, qb, qc)
    wmax = np.maximum(np.maximum(w0, w1), w2)
    out, rows = [], []
    for r in (r1, r2):
        good = ok & np.isfinite(r) & (disc >= -1e-12) & (r >= wmax - 1e-12)
        if good.any():
            out.append(x0[good] + r[good, None] * x1[good]); rows.append(tri[good])
    if not out:
        return np.empty((0, 2))
    C = np.vstack(out); T3 = np.vstack(rows)
    return _polish(C, P, W, T3)


def edge_pairs_batch(P, W, pr):
    """Points on the four domain edges where the cones of each pair (a,b) are equal."""
    pa, pb, wa, wb = P[pr[:, 0]], P[pr[:, 1]], W[pr[:, 0]], W[pr[:, 1]]
    k = wb - wa
    pts = []
    for axis in (0, 1):
        o = 1 - axis
        for val in (0.0, 1.0):
            da, db = val - pa[:, axis], val - pb[:, axis]
            ua, ub = pa[:, o], pb[:, o]
            alpha = -2 * ua + 2 * ub
            beta = ua * ua + da * da - ub * ub - db * db - k * k
            A2 = alpha * alpha - 4 * k * k
            B2 = 2 * alpha * beta + 8 * k * k * ub
            C2 = beta * beta - 4 * k * k * (ub * ub + db * db)
            s1, s2, disc = _stable_roots(A2, B2, C2)
            for s in (s1, s2):
                good = np.isfinite(s) & (disc >= -1e-12) & (s >= -1e-12) & (s <= 1 + 1e-12)
                if good.any():
                    x = np.empty((int(good.sum()), 2)); x[:, axis] = val; x[:, o] = np.clip(s[good], 0.0, 1.0)
                    pts.append(x)
    return np.vstack(pts) if pts else np.empty((0, 2))


class PS2DExact:
    def __init__(self, f, L, tie, T):
        self.f, self.L, self.tie, self.T = f, L, tie, T
        self.X = np.empty((T, 2)); self.F = np.empty(T); self.t = 0
        self.act = np.empty(T, dtype=np.int64); self.n_act = 0; self.n_dropped = 0
        cap = 4096
        self.V = np.empty((cap, 2)); self.VU = np.empty(cap); self.nv = 0   # vertex list and values
        self.emax = np.inf
        self.max_rel = 0; self.max_nv = 0; self.max_new = 0; self.checks = []

    def _append(self, pts, vals):
        n = pts.shape[0]
        if self.nv + n > self.V.shape[0]:
            cap = max(2 * self.V.shape[0], self.nv + n)
            V = np.empty((cap, 2)); V[:self.nv] = self.V[:self.nv]; self.V = V
            VU = np.empty(cap); VU[:self.nv] = self.VU[:self.nv]; self.VU = VU
        self.V[self.nv:self.nv + n] = pts; self.VU[self.nv:self.nv + n] = vals; self.nv += n

    def add(self, x):
        x = np.clip(np.asarray(x, float), 0.0, 1.0)
        fx = float(self.f(x))
        self.X[self.t] = x; self.F[self.t] = fx; self.t += 1
        if self.n_act:
            A = self.act[:self.n_act]
            d = np.hypot(self.X[A, 0] - x[0], self.X[A, 1] - x[1])
            if np.any(fx - self.F[A] >= self.L * d - 1e-15):
                return fx                      # dominated: the envelope does not change
            keep = ~(self.F[A] - fx >= self.L * d - 1e-15)
            self.n_dropped += int((~keep).sum())
            self.act[:keep.sum()] = A[keep]; self.n_act = int(keep.sum())
        self.act[self.n_act] = self.t - 1; self.n_act += 1
        A = self.act[:self.n_act]
        XA, FA = self.X[A], self.F[A]
        if self.nv == 0:                       # first observation: the vertices are the corners
            U = FA[0] + self.L * np.hypot(CORNERS[:, 0] - XA[0, 0], CORNERS[:, 1] - XA[0, 1])
            self._append(CORNERS, U); self.emax = float(U.max()); return fx
        emax_old = self.emax
        r = (emax_old - fx) / self.L + 1e-12   # closed disc where the envelope can change
        # drop the stored vertices inside the disc; everything outside is unchanged
        inside = np.hypot(self.V[:self.nv, 0] - x[0], self.V[:self.nv, 1] - x[1]) <= r
        if inside.any():
            k = int((~inside).sum()); self.V[:k] = self.V[:self.nv][~inside]; self.VU[:k] = self.VU[:self.nv][~inside]; self.nv = k
        # cones that can be active inside the disc
        dist_to_disc = np.maximum(0.0, np.hypot(XA[:, 0] - x[0], XA[:, 1] - x[1]) - r)
        rel = np.flatnonzero(FA + self.L * dist_to_disc <= emax_old + 1e-12)
        self.max_rel = max(self.max_rel, rel.size)
        P, W = XA[rel], FA[rel] / self.L
        m = rel.size
        cands = []
        box_touches_edge = (x[0] - r <= 0.0) or (x[1] - r <= 0.0) or (x[0] + r >= 1.0) or (x[1] + r >= 1.0)
        if m >= 3:
            tri = np.array(list(combinations(range(m), 3)), dtype=np.int64)
            v = apollonius_batch(P, W, tri)
            if v.size:
                cands.append(v)
        if box_touches_edge:
            cands.append(CORNERS)
            if m >= 2:
                pr = np.array(list(combinations(range(m), 2)), dtype=np.int64)
                e = edge_pairs_batch(P, W, pr)
                if e.size:
                    cands.append(e)
        if cands:
            C = np.vstack(cands)
            inb = (np.hypot(C[:, 0] - x[0], C[:, 1] - x[1]) <= r) & (C[:, 0] >= -1e-12) & (C[:, 0] <= 1 + 1e-12) \
                  & (C[:, 1] >= -1e-12) & (C[:, 1] <= 1 + 1e-12)
            C = np.clip(C[inb], 0.0, 1.0)
            if C.shape[0]:
                D = np.hypot(C[:, None, 0] - P[None, :, 0], C[:, None, 1] - P[None, :, 1]) + W[None, :]
                U = D.min(axis=1) * self.L
                # keep only true vertices of the envelope: at least three cones (or two on an edge,
                # or one at a corner) attain the minimum there
                nmin = (D <= D.min(axis=1)[:, None] + VERT_TOL).sum(axis=1)
                on_edge = (C[:, 0] <= 1e-12) | (C[:, 0] >= 1 - 1e-12) | (C[:, 1] <= 1e-12) | (C[:, 1] >= 1 - 1e-12)
                at_corner = ((C[:, 0] <= 1e-12) | (C[:, 0] >= 1 - 1e-12)) & ((C[:, 1] <= 1e-12) | (C[:, 1] >= 1 - 1e-12))
                isv = (nmin >= 3) | (on_edge & (nmin >= 2)) | at_corner
                self.max_new = max(self.max_new, int(isv.sum()))
                self._append(C[isv], U[isv])
        self.max_nv = max(self.max_nv, self.nv)
        self.emax = float(self.VU[:self.nv].max())
        return fx

    def select(self):
        vmax = self.emax
        tied = np.flatnonzero(self.VU[:self.nv] >= vmax - ABS_TOL)
        C = self.V[tied]
        order = np.lexsort((C[:, 1], C[:, 0]))
        j = order[0] if self.tie == "lexmin" else order[-1]
        return C[j].copy(), vmax

    def brute_check(self, chosen_val, n=1501):
        g = np.linspace(0.0, 1.0, n)
        GX, GY = np.meshgrid(g, g, indexing="ij"); gx, gy = GX.ravel(), GY.ravel()
        E = np.full(gx.size, np.inf)
        for i in range(self.t):
            np.minimum(E, self.F[i] + self.L * np.hypot(gx - self.X[i, 0], gy - self.X[i, 1]), out=E)
        return float(E.max()) - chosen_val   # <= 0 up to rounding when the selection is exact


def run(args):
    name, x1, tie, T = args
    t0 = time.time()
    if name.startswith("hard2d|"):
        _, Ls, cx, cy, rho = name.split("|"); L = float(Ls); c = np.array([float(cx), float(cy)]); a = L * float(rho); fstar = a
        f = lambda x: max(0.0, a - L * float(np.hypot(x[0] - c[0], x[1] - c[1])))
    else:
        b = make_benchmark(name); L = float(b.lipschitz_constant); fstar = float(b.optimum_value)
        f = lambda x, b=b: b.evaluate(np.asarray(x))
    ps = PS2DExact(f, L, tie, T)
    R = np.empty(T)
    fx = ps.add(x1); R[0] = fstar - fx
    for t in range(1, T):
        x, v = ps.select()
        if t in CHECK_STEPS:
            ps.checks.append({"t": t, "brute_max_minus_chosen": ps.brute_check(v)})
        fx = ps.add(x)
        R[t] = R[t - 1] + (fstar - fx)
    return {"name": name, "x1": list(x1), "tie": tie, "L": L, "f_star": fstar, "R": R,
            "max_relevant_cones": ps.max_rel, "max_vertices": ps.max_nv, "max_new_vertices_per_round": ps.max_new,
            "checks": ps.checks, "n_active_cones_final": ps.n_act, "seconds": round(time.time() - t0, 1)}


def slope(R, lo, hi):
    t = np.arange(1, R.size + 1); m = (t >= lo) & (t <= hi) & (R > 0)
    return float(np.polyfit(np.log(t[m]), np.log(R[m]), 1)[0])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    bound = lambda L, t: 3.0 * SQ2 * L * np.sqrt(t)
    jobs = [(b, x1, tie, T_MAX) for b in BENCHMARKS for x1 in INITIAL for tie in TIES]
    arrays, summary = {}, {"method": "exact (incremental envelope vertices)", "T_max": T_MAX, "initial_points": INITIAL,
                           "ties": TIES, "abs_tol": ABS_TOL, "check_steps": CHECK_STEPS,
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
                   "max_relevant_cones": r["max_relevant_cones"], "max_vertices": r["max_vertices"],
                   "max_new_vertices_per_round": r["max_new_vertices_per_round"],
                   "n_active_cones_final": r["n_active_cones_final"],
                   "brute_checks": r["checks"], "seconds": r["seconds"]}
            summary["runs"].append(rec)
            worst = max(c["brute_max_minus_chosen"] for c in r["checks"])
            print(f"{key:45s} R_T={R[-1]:8.2f} R_T/bound={ratio[-1]:.3f} max={ratio.max():.3f} "
                  f"slope[T/10,T]={rec['slope_T/10_T']:.3f} worst_brute_gap={worst:.2e} ({r['seconds']}s)", flush=True)
    np.savez_compressed(OUT / "trajectories.npz", **arrays)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))

    centres = [(0.5 + 0.3 * i + 0.0137, 0.5 + 0.3 * j + 0.0291) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    T_values = [100, 300, 1000, 3000]
    hard, jobs = [], []
    for T in T_values:
        rho = 1.0 / math.sqrt(2.0 * math.pi * T)
        for c in centres:
            jobs.append((f"hard2d|1.0|{c[0]}|{c[1]}|{rho}", (0.0, 0.0), "lexmin", T))
    with ProcessPoolExecutor(6) as ex:
        for r in ex.map(run, jobs):
            _, Ls, cx, cy, rho = r["name"].split("|"); T = r["R"].size
            hard.append({"T": T, "L": 1.0, "c": [float(cx), float(cy)], "a_T": float(rho),
                         "R_T": float(r["R"][-1]), "R_T_over_a_T_T": float(r["R"][-1] / (float(rho) * T)),
                         "R_T_over_bound": float(r["R"][-1] / bound(1.0, T)),
                         "worst_brute_gap": max(c["brute_max_minus_chosen"] for c in r["checks"]), "seconds": r["seconds"]})
            print(f"hard T={T} c=({float(cx):.3f},{float(cy):.3f}) R_T={r['R'][-1]:.3f} R_T/(a_T T)={hard[-1]['R_T_over_a_T_T']:.3f} ({r['seconds']}s)", flush=True)
    (OUT / "hard2d_sweep.json").write_text(json.dumps({"T_values": T_values, "centres": centres, "runs": hard}, indent=1))


if __name__ == "__main__":
    main()
