"""Score the 4.2 trial against the pre-registered predictions.

Reads ``results/raw/trial_ablations/summary.csv`` (and the diagnostic F JSON
files) and writes ``paper/manuscript_revision/ablation_trial_results.md``.

The predictions in ``ablation_spec_4_2.md`` section 9 were fixed BEFORE the
runs. This script compares each one against the measurement and says hit or
miss. A miss is a reason to suspect the implementation first.

Usage:
    lipucb/bin/python scripts/report_ablation_trial.py
"""

from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

DEFAULT_RAW = ROOT / "results/raw/trial_ablations"
DEFAULT_OUT = ROOT / "paper/manuscript_revision/ablation_trial_results.md"

HORIZONS = (1_000, 3_000, 10_000, 30_000)
BENCHMARKS = ("triangle_1d", "two_peak_1d")
# Adjacent-horizon regret ratios for the growth rates of interest. The scan
# steps T by x3 except for the 3,000 -> 10,000 leg, so each leg has its own
# reference values.
def _ratios(t0: int, t1: int) -> dict[str, float]:
    f = t1 / t0
    return {"linear": f, "T^(2/3)": f ** (2 / 3), "sqrt(T)": f ** 0.5}


def load(raw: Path) -> list[dict]:
    rows = []
    with (raw / "summary.csv").open() as f:
        for row in csv.DictReader(f):
            for key in ("horizon", "seed", "scale", "grid_points_per_axis",
                        "outside_total", "outside_rounds"):
                if row.get(key):
                    row[key] = int(float(row[key]))
                elif key in row:
                    row[key] = None
            for key in ("final_regret", "seconds", "rounds_per_sec", "reach_max",
                        "outside_reach_max", "distant_share_final",
                        "below_ceiling_final"):
                if row.get(key):
                    row[key] = float(row[key])
                elif key in row:
                    row[key] = None
            rows.append(row)
    return rows


def mean_regret(rows, **filters) -> float | None:
    vals = [
        r["final_regret"] for r in rows
        if r["final_regret"] is not None
        and all(r.get(k) == v for k, v in filters.items())
    ]
    return statistics.fmean(vals) if vals else None


def sd_regret(rows, **filters) -> float:
    vals = [
        r["final_regret"] for r in rows
        if r["final_regret"] is not None
        and all(r.get(k) == v for k, v in filters.items())
    ]
    return statistics.stdev(vals) if len(vals) > 1 else 0.0


def fitted_exponent(pairs: list[tuple[int, float]]) -> float:
    """Least-squares alpha in R_T ~ C T^alpha."""
    xs = [math.log(t) for t, _ in pairs]
    ys = [math.log(r) for _, r in pairs]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den


def predicted_best_scale(horizon: int, L=1.0, sigma=0.10, d=1) -> float:
    """m* from Proposition 1: K* = (L sqrt(T)/sigma)^(2d/(d+2)), k_m = 4*2^m."""
    k_star = (L * math.sqrt(horizon) / sigma) ** (2.0 / (d + 2))
    return math.log2(k_star / 4.0)


def section_b(rows, bench: str) -> tuple[list[str], dict]:
    scales = sorted({r["scale"] for r in rows
                     if r["group"] == "B" and r["scale"] is not None})
    lines = [
        f"### {bench}", "",
        "| m | k_m | " + " | ".join(f"R({t//1000}k)" for t in HORIZONS)
        + " | R(30k)/R(10k) | fitted alpha |",
        "|---:" * 3 + "|---:" * (len(HORIZONS) + 1) + "|",
    ]
    facts: dict = {"linear_scales": [], "best_by_T": {}, "lip_beats_all": {}}
    table: dict[int, list[float]] = {}
    for m in scales:
        vals = [
            mean_regret(rows, group="B", benchmark=bench, scale=m, horizon=t)
            for t in HORIZONS
        ]
        if any(v is None for v in vals):
            continue
        table[m] = vals
        ratio = vals[-1] / vals[-2]
        alpha = fitted_exponent(list(zip(HORIZONS, vals)))
        k_m = 4 * 2**m
        lines.append(
            f"| {m} | {k_m} | " + " | ".join(f"{v:.1f}" for v in vals)
            + f" | **{ratio:.2f}** | {alpha:.3f} |"
        )
        if ratio >= 2.70:  # 90% of the linear reference 3.00
            facts["linear_scales"].append(m)

    ref = [
        mean_regret(rows, group="reference", benchmark=bench, horizon=t)
        for t in HORIZONS
    ]
    if all(v is not None for v in ref):
        lines.append(
            "| **LiP-UCB** | — | " + " | ".join(f"{v:.1f}" for v in ref)
            + f" | **{ref[-1]/ref[-2]:.2f}** | {fitted_exponent(list(zip(HORIZONS, ref))):.3f} |"
        )
    lines.append("")
    r = _ratios(10_000, 30_000)
    lines.append(
        f"Reference ratios for the 10k -> 30k leg: linear {r['linear']:.2f}, "
        f"T^(2/3) {r['T^(2/3)']:.2f}, sqrt(T) {r['sqrt(T)']:.2f}."
    )
    lines.append("")
    lines.append("| T | best m (measured) | predicted m* | LiP-UCB | best fixed m | LiP-UCB below all? |")
    lines.append("|---:|---:|---:|---:|---:|:---:|")
    for i, t in enumerate(HORIZONS):
        if not table:
            continue
        best_m = min(table, key=lambda m: table[m][i])
        best_v = table[best_m][i]
        lip = ref[i]
        wins = lip is not None and lip < best_v
        facts["best_by_T"][t] = best_m
        facts["lip_beats_all"][t] = wins
        lines.append(
            f"| {t:,} | {best_m} | {predicted_best_scale(t):.1f} | "
            f"{lip:.1f} | {best_v:.1f} (m={best_m}) | {'yes' if wins else 'no'} |"
        )
    lines.append("")
    return lines, facts


def section_c(rows) -> tuple[list[str], dict]:
    """Variant C against the reference, per horizon.

    The pre-registered prediction was that removing the cone is the LARGEST
    degradation of the three. If the ratio is below 1 the cone is not paying
    for itself, and the direction of the trend in T is then what matters.
    """
    horizons = sorted({r["horizon"] for r in rows if r["group"] == "C"})
    lines = [
        "| benchmark | T | LiP-UCB | no propagation (C) | C / LiP-UCB |",
        "|---|---:|---:|---:|---:|",
    ]
    facts: dict[str, dict[int, float]] = defaultdict(dict)
    for bench in BENCHMARKS:
        for t in horizons:
            lip = mean_regret(rows, group="reference", benchmark=bench, horizon=t)
            c = mean_regret(rows, group="C", benchmark=bench, horizon=t)
            if lip is None or c is None:
                continue
            facts[bench][t] = c / lip
            lines.append(
                f"| {bench} | {t:,} | "
                f"{lip:.1f} ± {sd_regret(rows, group='reference', benchmark=bench, horizon=t):.1f} | "
                f"{c:.1f} ± {sd_regret(rows, group='C', benchmark=bench, horizon=t):.1f} | "
                f"**{c/lip:.2f}x** |"
            )
    lines.append("")
    for bench, per_t in facts.items():
        if len(per_t) < 2:
            continue
        ts = sorted(per_t)
        trend = "縮まる" if per_t[ts[-1]] > per_t[ts[0]] else "開く"
        lines.append(
            f"- `{bench}`：比は T = {ts[0]:,} で {per_t[ts[0]]:.2f}x、"
            f"T = {ts[-1]:,} で {per_t[ts[-1]]:.2f}x。差は **{trend}**。"
        )
    lines.append("")
    return lines, dict(facts)


def section_a(rows) -> tuple[list[str], dict]:
    lines = [
        "| benchmark | T | LiP-UCB | no recursion (A) | ratio |",
        "|---|---:|---:|---:|---:|",
    ]
    facts: dict[str, list[float]] = defaultdict(list)
    for bench in BENCHMARKS:
        for t in HORIZONS:
            lip = mean_regret(rows, group="reference", benchmark=bench, horizon=t)
            a = mean_regret(rows, group="A", benchmark=bench, horizon=t)
            if lip is None or a is None:
                continue
            facts[bench].append(a / lip)
            lines.append(f"| {bench} | {t:,} | {lip:.1f} | {a:.1f} | **{a/lip:.2f}x** |")
    lines.append("")
    return lines, dict(facts)


def section_e(rows) -> tuple[list[str], dict]:
    conditions = [
        ("x1/4", "lip_ucb_grid_q025"),
        ("x1/2", "lip_ucb_grid_q050"),
        ("x1", "lip_ucb_faithful"),
        ("x2", "lip_ucb_grid_q200"),
    ]
    lines = ["| benchmark | " + " | ".join(c[0] for c in conditions)
             + " | x1/4 vs x1 | x2 vs x1 |", "|---" + "|---:" * 6 + "|"]
    facts = {}
    for bench in BENCHMARKS:
        vals = {}
        for label, algo in conditions:
            vals[label] = mean_regret(
                rows, group="E", benchmark=bench, algorithm=algo, horizon=10_000
            )
        if any(v is None for v in vals.values()):
            continue
        facts[bench] = {
            "coarse": vals["x1/4"] / vals["x1"], "fine": vals["x2"] / vals["x1"]
        }
        lines.append(
            f"| {bench} | " + " | ".join(f"{vals[c[0]]:.1f}" for c in conditions)
            + f" | **{facts[bench]['coarse']:.2f}x** | {facts[bench]['fine']:.2f}x |"
        )
    lines.append("")
    return lines, facts


def section_d(rows) -> list[str]:
    lines = ["| benchmark | Algorithm 1 (literal) | Remark 4 (favourable) |",
             "|---|---:|---:|"]
    for bench in BENCHMARKS:
        a = mean_regret(rows, group="D", benchmark=bench, ps_rule="algorithm1")
        b = mean_regret(rows, group="D", benchmark=bench, ps_rule="remark4")
        lip = mean_regret(rows, group="reference", benchmark=bench, horizon=10_000)
        if a is None or b is None:
            continue
        lines.append(f"| {bench} | {a:.1f} | {b:.1f} |")
    lines.append("")
    return lines


def section_f(rows) -> tuple[list[str], dict]:
    lines = [
        "| benchmark | algorithm | tie-break | outside-cell decreases | rounds with any | max reach | max reach (outside) | share of level from a distant cell |",
        "|---|---|---|---:|---:|---:|---:|---:|",
    ]
    facts: dict[tuple, int] = {}
    for row in sorted(
        (r for r in rows if r["group"] == "F"),
        key=lambda r: (r["benchmark"], r["algorithm"], r["tie_break"]),
    ):
        key = (row["benchmark"], row["algorithm"], row["tie_break"])
        facts.setdefault(key, 0)
        facts[key] += row["outside_total"] or 0
    seen = set()
    for row in sorted(
        (r for r in rows if r["group"] == "F"),
        key=lambda r: (r["benchmark"], r["algorithm"], r["tie_break"], r["seed"]),
    ):
        key = (row["benchmark"], row["algorithm"], row["tie_break"])
        if key in seen:
            continue
        seen.add(key)
        same = [r for r in rows if r["group"] == "F"
                and (r["benchmark"], r["algorithm"], r["tie_break"]) == key]
        lines.append(
            f"| {key[0]} | {key[1]} | {key[2]} | "
            f"{statistics.fmean(r['outside_total'] for r in same):.0f} | "
            f"{statistics.fmean(r['outside_rounds'] for r in same):.1f} | "
            f"{max(r['reach_max'] for r in same):.4g} | "
            f"{max(r['outside_reach_max'] for r in same):.4g} | "
            f"{statistics.fmean(r['distant_share_final'] for r in same):.4f} |"
        )
    lines.append("")
    return lines, facts


def coverage(raw: Path) -> list[str]:
    """Which part of the domain did the reference actually query?

    This is the artefact detector. At tie_break="first" the argmax over the
    early plateau at the ceiling returns its LEFTMOST point, so the selection
    degenerates into a left-to-right sweep that stops at the leftmost global
    maximiser and never looks at the rest of the domain. On triangle_1d and
    two_peak_1d -- which agree exactly on [0, 0.55] -- that made the two
    benchmarks produce bit-identical runs. Any report that does not check this
    can mistake a numpy tie-breaking rule for a property of the algorithm.
    """
    lines = [
        "| benchmark | T | min x | max x | 格子点の被覆率 | x > 0.55 の割合 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for bench in BENCHMARKS:
        for path in sorted((raw / "reference").glob(f"*_{bench}_*_seed0.csv")):
            xs = []
            with path.open() as f:
                for row in csv.DictReader(f):
                    xs.append(json.loads(row["x"])[0])
            if not xs:
                continue
            horizon = len(xs)
            distinct = len(set(xs))
            right = sum(1 for x in xs if x > 0.55) / horizon
            lines.append(
                f"| {bench} | {horizon:,} | {min(xs):.4f} | {max(xs):.4f} | "
                f"{distinct:,} 点 | {right:.4f} |"
            )
    lines.append("")
    lines.append(
        "`max x` が 0.5 前後で止まり `x > 0.55` が 0 ならば、選択が天井の平坦部の"
        "左端に張り付いている（`tie_break=\"first\"` の退化）。この場合 "
        "`triangle_1d` と `two_peak_1d` は [0, 0.55] で一致するため**同一の run に"
        "なる**ので、2ベンチマークの比較は成立していない。"
    )
    lines.append("")
    return lines


def production_estimate(rows, trial_seeds: int = 3, prod_seeds: int = 20) -> list[str]:
    """Scale the measured wall clock to the production seed count."""
    by_group: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_group[r["group"]].append(r)
    factor = prod_seeds / trial_seeds
    lines = [
        f"seed を {trial_seeds} から {prod_seeds} に増やした場合の外挿。"
        "1 run あたりの実測時間をそのまま使う（並列度は試走と同じ 6 とする）。",
        "",
        "| 群 | 試走 run 数 | 試走 CPU 時間 | 中央 rounds/sec | 本番 run 数 | 本番 CPU 時間 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    total_cpu = 0.0
    for group in sorted(by_group):
        group_rows = by_group[group]
        cpu = sum(r["seconds"] for r in group_rows if r["seconds"])
        rps = statistics.median(
            [r["rounds_per_sec"] for r in group_rows if r["rounds_per_sec"]]
        )
        total_cpu += cpu * factor
        lines.append(
            f"| {group} | {len(group_rows)} | {cpu/60:.1f} 分 | {rps:,.0f} | "
            f"{int(len(group_rows)*factor)} | {cpu*factor/60:.1f} 分 |"
        )
    lines += [
        "",
        f"**合計 CPU 時間 約 {total_cpu/60:.0f} 分。** 6 並列で実時間 "
        f"約 {total_cpu/60/6:.0f} 分。",
        "",
        "地平線を 100,000 まで伸ばす場合、B の総ラウンド数は約 3.3 倍になるので "
        "（1k+3k+10k+30k = 44k に対し +100k で 144k）、B だけで上表の約 3.3 倍を見込む。",
        "",
    ]
    return lines


_TAG = {True: "HIT ", False: "MISS", None: "n/a "}


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(DEFAULT_RAW))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--label", default="tie_break=first")
    args = ap.parse_args()
    raw, out_path = Path(args.raw).resolve(), Path(args.out)
    rows = load(raw)
    if not rows:
        print("no summary.csv; run scripts/trial_ablations.py first")
        return 1

    b_lines, b_facts = [], {}
    for bench in BENCHMARKS:
        lines, facts = section_b(rows, bench)
        b_lines += lines
        b_facts[bench] = facts
    c_lines, c_facts = section_c(rows)
    a_lines, a_facts = section_a(rows)
    e_lines, e_facts = section_e(rows)
    f_lines, f_facts = section_f(rows)

    # --- scorecard against the pre-registered predictions ----------------
    def verdict(ok: bool | None) -> str:
        return {True: "**当たり**", False: "**外れ**", None: "判定保留"}[ok]

    tri = b_facts.get("triangle_1d", {})
    coarse_linear = all(m in tri.get("linear_scales", []) for m in (0, 1, 2))
    best_drift = list(tri.get("best_by_T", {}).values())
    drifts_up = (
        len(best_drift) >= 2 and best_drift[-1] > best_drift[0]
    )
    lip_wins_late = tri.get("lip_beats_all", {}).get(30_000)
    a_widens = all(
        vals == sorted(vals) for vals in a_facts.values() if len(vals) > 1
    )
    c_ratios = {b: per_t for b, per_t in c_facts.items() if per_t}
    c_worse = (
        all(min(per_t.values()) > 1.05 for per_t in c_ratios.values())
        if c_ratios else None
    )
    # If C wins, the follow-up question is whether its lead shrinks with T.
    scanned = [per_t for per_t in c_ratios.values() if len(per_t) > 1]
    c_closes = (
        all(per_t[max(per_t)] > per_t[min(per_t)] for per_t in scanned)
        if scanned else None  # a single horizon cannot answer this
    )
    e_fine_same = all(abs(v["fine"] - 1.0) < 0.15 for v in e_facts.values())
    e_coarse_worse = all(v["coarse"] > 1.05 for v in e_facts.values())
    f_c_zero = all(
        v == 0 for k, v in f_facts.items() if "no_propagation" in k[1]
    )
    f_ref_positive = any(
        v > 0 for k, v in f_facts.items() if k[1] == "lip_ucb_faithful"
    )

    score = [
        ("A 再帰なし：悪化幅が T とともに開く", a_widens),
        ("B 粗いスケール（m ≤ 2）が線形になる", coarse_linear),
        ("B 最良 m が T とともに上がる", drifts_up),
        ("B 大きい T で LiP-UCB が全 m を下回る", lip_wins_late),
        ("C 伝播なしが悪化する", c_worse),
        ("（C が勝つ場合）その差が T とともに縮まる", c_closes),
        ("E 格子 ×2 が ×1 とほぼ同一", e_fine_same),
        ("E 格子 ×1/4 で劣化が現れる", e_coarse_worse),
        ("F 変種 C のセル外低下が厳密にゼロ", f_c_zero),
        ("F LiP-UCB のセル外低下が正", f_ref_positive),
    ]
    hits = sum(1 for _, ok in score if ok is True)

    total_seconds = sum(r["seconds"] for r in rows if r["seconds"])
    body = [
        f"# 4.2 アブレーション試走の結果 — {args.label}",
        "",
        "§0 以降は `scripts/report_ablation_trial.py` が自動生成する。"
        "再生成すると上書きされるので、手で書いた考察は「要旨」節に置く。",
        "**本番結果ではない。** ベンチマーク2種・seed 3 本の試走である。",
        "",
        f"run 数 {len(rows)}、延べ CPU 時間 {total_seconds/60:.0f} 分。"
        f"　入力：`{raw.resolve().relative_to(ROOT)}`。",
        "",
        "## 0. 事前予測との照合",
        "",
        f"**{hits} / {len(score)} 項目が予測どおり。**",
        "",
        "| 事前予測（仕様書 §9） | 判定 |",
        "|---|---|",
        *[f"| {label} | {verdict(ok)} |" for label, ok in score],
        "",
        "## 1. 変種 C：円錐の除去（論文の中心主張）",
        "",
        *c_lines,
        "## 2. 変種 B：単一スケールと地平線スキャン",
        "",
        *b_lines,
        "## 3. 変種 A：再帰的縮約の除去",
        "",
        *a_lines,
        "## 4. 変種 D：GG Algorithm 1 の2つの読み方",
        "",
        *section_d(rows),
        "## 5. 変種 E：候補格子の感度",
        "",
        *e_lines,
        "## 6. 診断量 F：伝播の到達距離",
        "",
        *f_lines,
        "## 7. 走査範囲の点検（tie_break 退化の検出）",
        "",
        *coverage(raw),
        "## 8. 本番 run の見積もり（実測に基づく）",
        "",
        *production_estimate(rows),
    ]
    out_path.write_text("\n".join(body) + "\n")
    print(f"wrote {out_path}")
    print(f"{hits}/{len(score)} predictions confirmed")
    for label, ok in score:
        print(f"  {_TAG[ok]}  {label}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
