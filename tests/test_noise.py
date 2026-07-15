import pytest
import numpy as np

from lipucb.noise import (
    BernoulliNoise,
    BoundedZeroMeanNoise,
    GaussianNoise,
    NoNoise,
    RademacherNoise,
    UniformNoise,
)


def test_no_noise_returns_value_unchanged() -> None:
    noise = NoNoise()

    assert noise.sample(np.random.default_rng(0)) == 0.0
    assert noise.observe(0.42, np.random.default_rng(0)) == 0.42


def test_gaussian_noise_is_reproducible_with_fixed_seed() -> None:
    noise = GaussianNoise(sigma=0.1)
    rng = np.random.default_rng(0)

    assert noise.sample(rng) == pytest.approx(0.01257302210933933)


def test_gaussian_noise_rejects_negative_sigma() -> None:
    with pytest.raises(ValueError):
        GaussianNoise(sigma=-0.1)


def test_bernoulli_noise_is_reproducible_with_fixed_seed() -> None:
    noise = BernoulliNoise()
    rng = np.random.default_rng(0)

    assert noise.observe(0.8, rng) == 1.0


def test_bernoulli_noise_requires_normalized_rewards() -> None:
    noise = BernoulliNoise()

    with pytest.raises(ValueError):
        noise.observe(1.1, np.random.default_rng(0))


def test_rademacher_noise_samples_scaled_signs() -> None:
    noise = RademacherNoise(sigma=0.2)
    rng = np.random.default_rng(0)

    samples = [noise.sample(rng) for _ in range(10)]

    assert set(samples).issubset({-0.2, 0.2})


def test_uniform_noise_uses_variance_scale() -> None:
    noise = UniformNoise(sigma=0.2)
    rng = np.random.default_rng(0)

    sample = noise.sample(rng)

    assert -noise.half_width <= sample <= noise.half_width
    assert noise.half_width == pytest.approx(np.sqrt(3.0) * 0.2)


def test_bounded_zero_mean_noise_has_asymmetric_support() -> None:
    noise = BoundedZeroMeanNoise(sigma=0.2)
    rng = np.random.default_rng(0)

    samples = [noise.sample(rng) for _ in range(20)]

    assert set(samples).issubset({-0.2, 0.4})


@pytest.mark.parametrize("noise_cls", [RademacherNoise, UniformNoise, BoundedZeroMeanNoise])
def test_scaled_subgaussian_noises_reject_negative_sigma(noise_cls) -> None:
    with pytest.raises(ValueError):
        noise_cls(sigma=-0.1)
