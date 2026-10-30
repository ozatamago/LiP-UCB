"""Run the GG plug-in PS baseline (Remark 4 candidate elimination) for seeds 20-39.

Extends results/raw/paper/e5_gg (seeds 0-19) to 40 seeds for the comparison
table. ps_rule="remark4" reproduces the stored e5_gg runs exactly (verified on
triangle_1d/gaussian seed 0: 490.76689010333865).
"""
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from lipucb.experiment.runner import SingleRunConfig, run_single

NOISES = ("gaussian", "rademacher", "uniform", "bernoulli", "bounded_zero_mean")
OUT = "results/gg_seeds20_39_20261006/raw"

def main():
    jobs = [SingleRunConfig(algorithm="gg_ps_plugin", benchmark=b, noise=n, horizon=10000,
                            seed=s, noise_sigma=0.1, output_dir=OUT, ps_rule="remark4")
            for s in range(20, 40) for n in NOISES for b in ("triangle_1d", "sine_1d")]
    t0 = time.time()
    with ProcessPoolExecutor(6) as ex:
        for f in as_completed([ex.submit(run_single, j) for j in jobs]):
            f.result()
    print(len(jobs), "runs in", round(time.time() - t0, 1), "s")

if __name__ == "__main__":
    main()
