"""Behavioral regression tests for the GPO phase/reward protocol."""
import numpy as np
import pytest
from lipucb.algorithms.corrected_gpo import CorrectedGPO


class SpyHCT:
    instances = []

    def __init__(self, **kwargs):
        self.rho = kwargs['rho']
        self.rewards = []
        self.pulls = []
        self.instances.append(self)
        self.identity = len(self.instances)

    def pull(self, time):
        self.pulls.append(time)
        return [self.identity + time / 10000]

    def receive_reward(self, time, reward):
        self.rewards.append((time, reward))


@pytest.mark.parametrize('budget', [10, 101, 1000, 10000])
def test_every_instance_trains_and_validates_including_last(budget):
    SpyHCT.instances = []
    g = CorrectedGPO(numax=1, rhomax=.9, rounds=budget, domain=[[0, 1]],
                     partition=object, algo=SpyHCT, rng=np.random.default_rng(7))
    for t in range(1, budget + 1):
        point = g.pull(t)
        # Last phase has the best validation value, catching premature choice.
        g.receive_reward(t, float(g.phase))
    h = g.half_phase_length
    assert len(SpyHCT.instances) == g.N
    assert all(x.pulls == list(range(1, h + 1)) for x in SpyHCT.instances)
    assert all(len(x.rewards) == h for x in SpyHCT.instances)
    assert all(x['training'] == x['validation'] == h for x in g.phase_records)
    assert g.V_reward == list(range(1, g.N + 1))
    assert g.get_last_point() == g.V_x[-1]
    assert all(int(x[0]) == i for i, x in enumerate(g.V_x, 1))
    assert g.completed_evaluations == budget
    with pytest.raises(RuntimeError):
        g.pull(budget + 1)


def test_protocol_rejects_unmatched_calls():
    g = CorrectedGPO(numax=1, rhomax=.9, rounds=100, domain=[[0, 1]],
                     partition=object, algo=SpyHCT, rng=np.random.default_rng(1))
    with pytest.raises(RuntimeError):
        g.receive_reward(1, 0)
    g.pull(1)
    with pytest.raises(RuntimeError):
        g.pull(2)

@pytest.mark.parametrize('name', ['gpo_hct_cal', 'gpo_hct_geocal'])
def test_registry_uses_corrected_scheduler_and_preserves_base_parameters(name):
    from lipucb.experiment.registry import make_algorithm, make_benchmark
    a = make_algorithm(name, make_benchmark('triangle_1d'),
                       np.random.default_rng(0), {'horizon': 1000, 'sigma': .15, 'delta': .05})
    g = a._algo
    assert isinstance(g, CorrectedGPO)
    for t in range(1, 1001):
        a.pull(t)
        a.receive_reward(t, .5)
    assert len(g.phase_records) == g.N
    if name.endswith('_cal'):
        assert g.curr_algo.c == pytest.approx(2**.5 * .15)
        assert g.curr_algo.delta == .05
