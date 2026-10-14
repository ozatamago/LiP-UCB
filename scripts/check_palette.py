"""Palette check: OKLab separation under colour-vision deficiency, contrast.

The reference validator for this ships as a node script; node is not on this
machine, so the same six checks are implemented here.  The point of having it
as a file rather than an ad-hoc snippet is that a figure's palette can be
re-checked when it changes, instead of being eyeballed.

  dE      OKLab distance x100 between a pair
  CVD     Vienot 1999 dichromat simulation (deutan, protan, tritan)
  contrast  WCAG relative luminance ratio against the surface

Thresholds: CVD dE >= 8 (>= 6 only with a secondary encoding), normal-vision
dE >= 15, contrast >= 3.0 for a line or a fill edge.

Usage:
    lipucb/bin/python scripts/check_palette.py "#2a78d6,#9a988f" [--ramp]
"""

from __future__ import annotations

import argparse
import itertools

import numpy as np

M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
               [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
               [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])

# Vienot 1999: LMS transform and the dichromat projection planes.
RGB2LMS = np.array([[17.8824, 43.5161, 4.11935],
                    [3.45565, 27.1554, 3.86714],
                    [0.0299566, 0.184309, 1.46709]])
PLANES = {
    "deutan": np.array([[1.0, 0.0, 0.0],
                        [0.494207, 0.0, 1.24827],
                        [0.0, 0.0, 1.0]]),
    "protan": np.array([[0.0, 2.02344, -2.52581],
                        [0.0, 1.0, 0.0],
                        [0.0, 0.0, 1.0]]),
    "tritan": np.array([[1.0, 0.0, 0.0],
                        [0.0, 1.0, 0.0],
                        [-0.395913, 0.801109, 0.0]]),
}


def to_rgb(hex_colour):
    h = hex_colour.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def linear(rgb):
    return np.where(rgb <= 0.04045, rgb / 12.92,
                    ((rgb + 0.055) / 1.055) ** 2.4)


def oklab(rgb):
    lms = np.cbrt(M1 @ linear(rgb))
    return M2 @ lms


def delta_e(a, b):
    return float(np.linalg.norm(oklab(a) - oklab(b)) * 100)


def simulate(rgb, kind):
    lms = RGB2LMS @ linear(rgb)
    out = np.linalg.solve(RGB2LMS, PLANES[kind] @ lms)
    return np.clip(out, 0.0, 1.0)


def luminance(rgb):
    return float(np.array([0.2126, 0.7152, 0.0722]) @ linear(rgb))


def contrast(rgb, surface):
    a, b = luminance(rgb) + 0.05, luminance(surface) + 0.05
    return max(a, b) / min(a, b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("palette")
    ap.add_argument("--surface", default="#ffffff")
    ap.add_argument("--ramp", action="store_true",
                    help="ordered series: only adjacent pairs must separate")
    args = ap.parse_args()

    colours = [c.strip() for c in args.palette.split(",") if c.strip()]
    rgbs = [to_rgb(c) for c in colours]
    surface = to_rgb(args.surface)
    pairs = (list(zip(range(len(colours) - 1), range(1, len(colours))))
             if args.ramp else list(itertools.combinations(
                 range(len(colours)), 2)))

    print(f"{'colour':>10}{'contrast':>10}  verdict")
    worst_contrast = 99.0
    for c, rgb in zip(colours, rgbs):
        ratio = contrast(rgb, surface)
        worst_contrast = min(worst_contrast, ratio)
        print(f"{c:>10}{ratio:>10.2f}  {'PASS' if ratio >= 3.0 else 'FAIL'}")

    print(f"\n{'pair':>22}{'normal':>9}{'deutan':>9}{'protan':>9}"
          f"{'tritan':>9}  verdict")
    worst_cvd, worst_normal = 99.0, 99.0
    for i, j in pairs:
        n = delta_e(rgbs[i], rgbs[j])
        cv = {k: delta_e(simulate(rgbs[i], k), simulate(rgbs[j], k))
              for k in PLANES}
        low = min(cv.values())
        worst_cvd, worst_normal = min(worst_cvd, low), min(worst_normal, n)
        verdict = ("PASS" if low >= 8 and n >= 15 else
                   "WEAK (needs secondary encoding)" if low >= 6 and n >= 15
                   else "FAIL")
        print(f"{colours[i] + '/' + colours[j]:>22}{n:>9.1f}"
              + "".join(f"{cv[k]:>9.1f}" for k in ("deutan", "protan",
                                                   "tritan"))
              + f"  {verdict}")
    print(f"\nworst contrast {worst_contrast:.2f} (floor 3.0), "
          f"worst normal dE {worst_normal:.1f} (floor 15), "
          f"worst CVD dE {worst_cvd:.1f} (target 8)")


if __name__ == "__main__":
    main()
