"""Re-evaluate only Zooming in a separate, versioned durable store."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_calibration_production as prod
import probe_three_comparisons as s1
from _persist import Store, atomic_write_json, write_provenance
from concurrent.futures import ProcessPoolExecutor, as_completed

OUT = prod.ROOT / 'results/zooming_reimplementation_20260928'

def specs(stage, algorithm):
    return [(stage, 'Zooming', algorithm, {}, b, n, seed)
            for seed in range(40) for b in prod.SUITE for n in prod.NOISES]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', type=int, default=6)
    args = parser.parse_args()
    prod.run_jobs(specs('e1', 'zooming_cover_cal'), OUT/'zooming_e1.json',
                  every=40, workers=args.workers)
    prod.run_jobs(specs('e2_before', 'zooming_cover_stock'), OUT/'zooming_e2_before.json',
                  every=40, workers=args.workers)
    jobs = [('as_analysed', 'Zooming', None, b, s1.EVAL_BASE + seed,
             {'algorithm': 'zooming_cover_cal'})
            for b in s1.BENCHMARKS for seed in range(s1.EVAL_SEEDS)]
    write_provenance(OUT, 'zooming_s1', {'runs_total': len(jobs)})
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(s1.job, jobs, [str(OUT)]*len(jobs)))
    atomic_write_json(OUT/'zooming_s1.json', rows)
    expected = [(Store(OUT, stage), prod.run_key(spec))
                for stage, algo in [('e1','zooming_cover_cal'),('e2_before','zooming_cover_stock')]
                for spec in specs(stage, algo)]
    expected += [(Store(OUT,'s1'), s1.run_key(spec)) for spec in jobs]
    assert len(expected) == 2880
    assert all(store.load(key) is not None for store,key in expected)
    atomic_write_json(OUT/'completion.json', {'complete':True,'expected_runs':len(expected),
                                            'e1':1400,'e2_before':1400,'s1':80})
    print('COMPLETE: 2880 exact-key records and histories',flush=True)

if __name__ == '__main__':
    main()
