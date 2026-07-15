from lipucb.benchmarks.base import Benchmark
from lipucb.benchmarks.functions_1d import Sine1D, Triangle1D
from lipucb.benchmarks.functions_2d import MultiPeak2D, SinglePeak2D
from lipucb.benchmarks.noise import BernoulliNoise, GaussianNoise, NoNoise

__all__ = [
    "Benchmark",
    "BernoulliNoise",
    "GaussianNoise",
    "MultiPeak2D",
    "NoNoise",
    "Sine1D",
    "SinglePeak2D",
    "Triangle1D",
]
