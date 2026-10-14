"""Regression tests for audit findings on maximization and global clocks."""
import math
import numpy as np
import pytest
from lipucb.algorithms.audited_baselines import ExactGridUCB
from lipucb.experiment.registry import make_algorithm, make_benchmark


def test_near_tie_does_not_override_strict_score_maximum():
    algo=ExactGridUCB(((0.,1.),), np.random.default_rng(0), grid_size=2, sigma=0.)
    algo.counts[:]=1
    algo.sums[:]=[0.5,0.500002]
    assert np.isclose(*algo.sums)
    assert algo.ask()[0]==1.


def test_matched_hoo_refreshes_off_path_nodes_at_common_clock():
    algo=make_algorithm('hoo_matched_v2',make_benchmark('triangle_1d'),np.random.default_rng(0),
                        dict(horizon=10000,sigma=.1,confidence_coefficient_hoo=.5))
    for t in range(1,60):
        x=algo.pull(t)
        algo.receive_reward(t, float(x[0]))
        for layer in algo._algo.partition.get_node_list():
            for node in layer:
                if node.visited_times:
                    expected=node.reward_sum/node.visited_times + algo._algo.nu*algo._algo.rho**node.depth + .1*math.sqrt(2*.5*math.log(t+1)/node.visited_times)
                    assert algo._algo._u[node.audit_index]==pytest.approx(expected)


def test_reference_hoo_stops_at_prescribed_depth():
    from lipucb.algorithms.audited_baselines import ReferenceTHOO
    from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
    a=ReferenceTHOO(nu=1,rho=.5,rounds=100,domain=[[0.,1.]],partition=DeterministicBinaryPartition)
    for t in range(1,101):
        a.pull(t);a.receive_reward(t,.5)
    assert a.partition.get_depth()==a._truncation_depth


def test_hct_refreshes_before_epoch_boundary_selection():
    from lipucb.algorithms.audited_baselines import ReferenceHCT
    a=ReferenceHCT(nu=1,rho=.5,domain=[[0.,1.]])
    assert a.c==pytest.approx(2/math.sqrt(.5))
    assert a.c1==pytest.approx((.5/3)**(1/8))
    for t in range(1,130):
        a.pull(t)
        epoch=2**(int(math.floor(math.log2(t)))+1)
        assert a._epoch==epoch
        for layer in a.partition.get_node_list():
            for n in layer:
                if n.visited_times:
                    expected=n.mean_reward+a.nu*a.rho**n.depth+a.c*math.sqrt(math.log(epoch/(a.c1*a.delta))/n.visited_times)
                    assert n.u_value==pytest.approx(expected)
        a.receive_reward(t,.3)


@pytest.mark.parametrize('name',['hct_reference','poo_hct_reference','gpo_hct_reference'])
def test_each_base_hct_uses_its_own_rho(name):
    a=make_algorithm(name,make_benchmark('triangle_1d'),np.random.default_rng(0),
                     dict(horizon=1000,sigma=.1,delta=.05))
    for t in range(1,250):
        a.pull(t);a.receive_reward(t,.3)
    inner=a._algo
    bases=getattr(inner,'V_algo',None) or [getattr(inner,'curr_algo',inner)]
    for b in bases:
        assert b.c==pytest.approx(2/math.sqrt(1-b.rho))


def test_vectorized_matched_hoo_matches_full_tree_refresh():
    from lipucb.algorithms.calibrated_baselines import CalibratedFastTHOO
    from lipucb.algorithms.audited_baselines import RefreshedMatchedTHOO
    from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
    class Slow(CalibratedFastTHOO):
        def updateAllTree(self,path,reward):
            self.updateRewardTree(path,reward)
            if path[-1].depth < self._truncation_depth:
                self.expand(path[-1])
            self.updateUvalueTree();self.updateBackwardTree()
    kwargs=dict(nu=2.,rho=.5,rounds=1000,domain=[[0.,1.]],partition=DeterministicBinaryPartition,sigma=.1,beta_coefficient=.25)
    fast=RefreshedMatchedTHOO(**kwargs);slow=Slow(**kwargs)
    rng=np.random.default_rng(40)
    for t in range(1,1001):
        x=fast.pull(t);assert x==slow.pull(t)
        reward=.5+math.sin(5*x[0])*.4+float(rng.normal())*.1
        for a in (fast,slow):
            a.set_round(t);a.receive_reward(t,reward)
        for fl,sl in zip(fast.partition.get_node_list(),slow.partition.get_node_list()):
            for f,s in zip(fl,sl):
                if f.depth > 0:
                    assert fast._b[f.audit_index]==pytest.approx(s.b_value)
