"""Exact (closed-form) maximization of the 2-D noiseless PS envelope.

The envelope U(x) = min_i (f_i + L ||x - x_i||) is the lower envelope of cones.  Over the
square, its maximizer is (i) an additively weighted Voronoi (Apollonius) vertex where three
cones are equal, (ii) a point of a domain edge where two cones are equal, or (iii) a corner.
A single active cone cannot be maximal in the interior or on an edge, and two active cones
cannot be maximal in the interior, because the minimum then increases along the bisector.
Hence the global maximizer is one of finitely many candidates computable in closed form.

Localization is certified by the coarse grid as in probe_noiseless_ps_2d.py: the maximizer
lies in a cell whose grid value is >= emax - L h / sqrt2.  Within such a component only the
cones with f_i + L dist(x_i, component) <= emax + L h / sqrt2 can be active, so the candidate
set is enumerated from those cones only, and every candidate is scored with the full envelope.
No component cap is used.  Deterministic.  Floating point only (closed-form roots)."""
import sys, time, json
from itertools import combinations
from pathlib import Path
import numpy as np
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_noiseless_ps_2d as base
from probe_noiseless_ps_2d import PS2D, N, ABS_TOL, SQ2

SITE_TOL = 1e-9
M_ENUM = 14        # enumerate triples directly when at most this many cones are relevant
M_LOC = 81         # local re-localization grid: points along the longer box side
MAX_PTS = 4001     # cap on local grid points per axis
MAX_DEPTH = 6


class PS2DExact(PS2D):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.max_rel = 0; self.max_cands = 0; self.n_relocalize = 0

    # ---- closed-form candidates (vectorized over all triples / pairs) ----------------
    @staticmethod
    def _apollonius_batch(P, W, tri):
        """For each row (i,j,k) of tri: points x with ||x-P_i||+W_i = r for all three sites."""
        p0, p1, p2 = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]
        w0, w1, w2 = W[tri[:, 0]], W[tri[:, 1]], W[tri[:, 2]]
        a1, a2 = 2.0 * (p1 - p0), 2.0 * (p2 - p0)                       # rows of A
        b1, b2 = 2.0 * (w1 - w0), 2.0 * (w2 - w0)
        c1 = (p1 * p1).sum(1) - (p0 * p0).sum(1) - (w1 * w1 - w0 * w0)
        c2 = (p2 * p2).sum(1) - (p0 * p0).sum(1) - (w2 * w2 - w0 * w0)
        det = a1[:, 0] * a2[:, 1] - a1[:, 1] * a2[:, 0]
        ok = np.abs(det) >= 1e-14
        det = np.where(ok, det, 1.0)
        # x = x0 + r x1 with A x0 = c, A x1 = b
        x0 = np.stack([(a2[:, 1] * c1 - a1[:, 1] * c2), (-a2[:, 0] * c1 + a1[:, 0] * c2)], 1) / det[:, None]
        x1 = np.stack([(a2[:, 1] * b1 - a1[:, 1] * b2), (-a2[:, 0] * b1 + a1[:, 0] * b2)], 1) / det[:, None]
        d0 = x0 - p0
        qa = (x1 * x1).sum(1) - 1.0; qb = 2.0 * ((d0 * x1).sum(1) + w0); qc = (d0 * d0).sum(1) - w0 * w0
        lin = np.abs(qa) < 1e-14
        disc = qb * qb - 4 * qa * qc
        sq = np.sqrt(np.maximum(disc, 0.0))
        qa_s = np.where(lin, 1.0, qa)
        r1 = np.where(lin, -qc / np.where(np.abs(qb) > 1e-14, qb, np.inf), (-qb - sq) / (2 * qa_s))
        r2 = np.where(lin, np.nan, (-qb + sq) / (2 * qa_s))
        wmax = np.maximum(np.maximum(w0, w1, ), w2)
        out = []
        for r in (r1, r2):
            good = ok & np.isfinite(r) & (disc >= -1e-12) & (r >= wmax - 1e-12)
            if good.any():
                out.append(x0[good] + r[good, None] * x1[good])
        return np.vstack(out) if out else np.empty((0, 2))

    @staticmethod
    def _edge_pairs_batch(P, W, pr):
        """Points on the four domain edges where the cones of each pair (a,b) in pr are equal."""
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
                lin = np.abs(A2) < 1e-14
                disc = B2 * B2 - 4 * A2 * C2
                sq = np.sqrt(np.maximum(disc, 0.0)); A2s = np.where(lin, 1.0, A2)
                s1 = np.where(lin, -C2 / np.where(np.abs(B2) > 1e-14, B2, np.inf), (-B2 - sq) / (2 * A2s))
                s2 = np.where(lin, np.nan, (-B2 + sq) / (2 * A2s))
                for s in (s1, s2):
                    good = np.isfinite(s) & (disc >= -1e-12) & (s >= -1e-12) & (s <= 1 + 1e-12)
                    if good.any():
                        x = np.empty((good.sum(), 2)); x[:, axis] = val; x[:, o] = np.clip(s[good], 0.0, 1.0)
                        pts.append(x)
        return np.vstack(pts) if pts else np.empty((0, 2))

    # ---- hierarchical certified localization -------------------------------------
    def _enumerate(self, P, W, lo, hi):
        """Closed-form candidates of the envelope of the cones (P, W) inside the box [lo, hi]."""
        m = P.shape[0]
        touches_edge = lo[0] <= 0.0 or lo[1] <= 0.0 or hi[0] >= 1.0 or hi[1] >= 1.0
        cands = [np.array([[0, 0], [0, 1], [1, 0], [1, 1]], float)] if touches_edge else []
        if m >= 3:
            tri = np.array(list(combinations(range(m), 3)), dtype=np.int64)
            v = self._apollonius_batch(P, W, tri)
            if v.size:
                cands.append(v)
        if m >= 2 and touches_edge:
            pr = np.array(list(combinations(range(m), 2)), dtype=np.int64)
            e = self._edge_pairs_batch(P, W, pr)
            if e.size:
                cands.append(e)
        if not cands:
            return np.empty((0, 2))
        C = np.vstack(cands)
        inb = (C[:, 0] >= lo[0] - 1e-12) & (C[:, 0] <= hi[0] + 1e-12) & (C[:, 1] >= lo[1] - 1e-12) & (C[:, 1] <= hi[1] + 1e-12)
        return np.clip(C[inb], 0.0, 1.0)

    def _box(self, lo, hi, ub, depth=0):
        """Exact maximum of the envelope over the box [lo, hi], given an upper bound ub on it.

        Returns (value, points) with points the maximizers (within ABS_TOL) inside the box.
        Only cones that can attain a value <= ub somewhere in the box can be active there."""
        XA, FA, WA = self._XA, self._FA, self._WA
        dx = np.maximum(0.0, np.maximum(lo[0] - XA[:, 0], XA[:, 0] - hi[0]))
        dy = np.maximum(0.0, np.maximum(lo[1] - XA[:, 1], XA[:, 1] - hi[1]))
        rel = np.flatnonzero(FA + self.L * np.hypot(dx, dy) <= ub + SITE_TOL)
        self.max_rel = max(self.max_rel, rel.size)
        P, W = XA[rel], WA[rel]
        m = rel.size
        if m <= M_ENUM or depth >= MAX_DEPTH:
            C = self._enumerate(P, W, lo, hi)
            if C.shape[0] == 0:
                return -np.inf, C
            D = np.hypot(C[:, None, 0] - P[None, :, 0], C[:, None, 1] - P[None, :, 1])
            U = (W[None, :] + D).min(axis=1) * self.L
            v = U.max()
            return float(v), C[U >= v - ABS_TOL]
        # Too many cones: re-localize on a finer local grid restricted to this box.
        size = hi - lo
        hl = min(self.h / 4.0, max(size[0], size[1]) / (M_LOC - 1))
        nx = int(min(MAX_PTS, max(2, np.ceil(size[0] / hl) + 1))); ny = int(min(MAX_PTS, max(2, np.ceil(size[1] / hl) + 1)))
        gx = np.linspace(lo[0], hi[0], nx); gy = np.linspace(lo[1], hi[1], ny)
        hx = gx[1] - gx[0]; hy = gy[1] - gy[0]; half_diag = 0.5 * np.hypot(hx, hy)
        E = np.full((nx, ny), np.inf)
        GX, GY = gx[:, None], gy[None, :]
        for i in range(m):
            np.minimum(E, W[i] + np.hypot(GX - P[i, 0], GY - P[i, 1]), out=E)
        E *= self.L
        emax_loc = float(E.max())
        tol = self.L * half_diag + 1e-12
        mask = E >= emax_loc - tol
        labels, n = ndimage.label(mask, structure=np.ones((3, 3), int))
        self.n_relocalize += 1
        best_v, best_pts = -np.inf, []
        for sl in ndimage.find_objects(labels):
            slo = np.array([max(lo[0], gx[sl[0].start] - hx), max(lo[1], gy[sl[1].start] - hy)])
            shi = np.array([min(hi[0], gx[sl[0].stop - 1] + hx), min(hi[1], gy[sl[1].stop - 1] + hy)])
            v, pts = self._box(slo, shi, min(ub, emax_loc + tol), depth + 1)
            if v > best_v + ABS_TOL:
                best_v, best_pts = v, [pts]
            elif v >= best_v - ABS_TOL and pts.size:
                best_pts.append(pts); best_v = max(best_v, v)
        return best_v, (np.vstack(best_pts) if best_pts else np.empty((0, 2)))

    def select(self):
        emax = self.emax
        tol = self.L * self.h / SQ2 + 1e-12
        mask = (self.E0 >= emax - tol).reshape(N, N)
        labels, n_comp = ndimage.label(mask, structure=np.ones((3, 3), int))
        self.max_cand = max(self.max_cand, n_comp)
        A = self.act[:self.n_act]
        self._XA, self._FA = self.X[A], self.F[A]; self._WA = self._FA / self.L
        best_val, best_pts = -np.inf, []
        for sl in ndimage.find_objects(labels):
            lo = np.array([max(0.0, self.g[sl[0].start] - self.h), max(0.0, self.g[sl[1].start] - self.h)])
            hi = np.array([min(1.0, self.g[sl[0].stop - 1] + self.h), min(1.0, self.g[sl[1].stop - 1] + self.h)])
            v, pts = self._box(lo, hi, emax + tol)
            if v > best_val + ABS_TOL:
                best_val, best_pts = v, [pts]
            elif v >= best_val - ABS_TOL and pts.size:
                best_pts.append(pts); best_val = max(best_val, v)
        assert best_val >= emax - 1e-9, (best_val, emax)   # the exact max is never below the coarse grid max
        C = np.vstack(best_pts)
        order = np.lexsort((C[:, 1], C[:, 0]))
        j = order[0] if self.tie == "lexmin" else order[-1]
        return C[j], float(best_val)


def run_exact(name, x1, tie, T, check_steps=()):
    t0 = time.time()
    b = base.make_benchmark(name); L = float(b.lipschitz_constant); fstar = float(b.optimum_value)
    f = lambda x, b=b: b.evaluate(np.asarray(x))
    ps = PS2DExact(f, L, tie, T)
    R = np.empty(T); fx = ps.add(x1); R[0] = fstar - fx
    for t in range(1, T):
        x, v = ps.select()
        if t in check_steps:
            ps.checks.append({"t": t, "brute_max_minus_chosen": ps.brute_check(v)})
        fx = ps.add(x); R[t] = R[t - 1] + (fstar - fx)
    return {"name": name, "x1": list(x1), "tie": tie, "R": R, "seconds": round(time.time() - t0, 1),
            "max_components": ps.max_cand, "max_relevant_sites": ps.max_rel, "n_relocalize": ps.n_relocalize,
            "checks": ps.checks, "n_active_cones_final": ps.n_act}


if __name__ == "__main__":
    name, T = sys.argv[1], int(sys.argv[2])
    r = run_exact(name, (0.0, 0.0), "lexmin", T, check_steps=(2, 5, 10, 30, 100, 300, 1000, 3000))
    print(json.dumps({k: v for k, v in r.items() if k != "R"}, indent=1))
    print("R_T =", r["R"][-1])
