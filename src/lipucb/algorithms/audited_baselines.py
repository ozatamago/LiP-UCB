"""Audited baseline variants with explicit, versioned selection rules.

Legacy variants remain available for reproducing previously saved runs.
"""
from __future__ import annotations
import math
import numpy as np
from lipucb.algorithms.calibrated_baselines import CalibratedFastTHOO
from lipucb.algorithms.grid_ucb import GridUCB


class ExactGridUCB(GridUCB):
    """GridUCB with exact maximization of the floating-point scores."""
    implementation_version = 'grid_exact_argmax_v1'

    def ask(self):
        untried = np.flatnonzero(self.counts == 0)
        if len(untried):
            index = int(self.rng.choice(untried) if self.random_initialization else untried[0])
        else:
            n = self.counts.astype(float)
            if self.beta_coefficient is not None:
                if self.sigma is None:
                    raise RuntimeError('a matched coefficient requires sigma')
                beta = self.beta_coefficient * math.log(int(self.counts.sum()) + 1.0)
                bonus = self.sigma * np.sqrt(2 * beta / n)
            elif self.sigma is None:
                bonus = self.exploration * np.sqrt(np.log(self.counts.sum() + 1.0) / n)
            else:
                bonus = self.sigma * np.sqrt(2 * np.log(math.pi**2 * len(n) * n**2 / (3*self.delta)) / n)
            scores = self.sums/n + bonus
            best = np.flatnonzero(scores == scores.max())
            index = int(self.rng.choice(best) if self.random_initialization else best[0])
        self._last_index = index
        return self.grid[index].copy()


class RefreshedMatchedTHOO(CalibratedFastTHOO):
    """Refresh all node indices when the common time-dependent beta changes.

    At decision s+1, every visited node uses beta_s=C log(s+1),
    where s is the number of completed observations. This is also the
    convention used by GridUCB and the LiP-UCB post-observation envelope.
    """
    implementation_version = 'hoo_matched_global_refresh_v1'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._nodes = []
        self._layers = []
        self._capacity = 2 * int(self.rounds) + 3
        self._counts = np.zeros(self._capacity)
        self._sums = np.zeros(self._capacity)
        self._smooth = np.zeros(self._capacity)
        self._left = np.full(self._capacity, -1, dtype=int)
        self._right = np.full(self._capacity, -1, dtype=int)
        self._u = np.full(self._capacity, np.inf)
        self._b = np.full(self._capacity, np.inf)
        self._register(self.partition.get_root())
        for node in self.partition.get_root().get_children():
            self._register(node)
        self._connect(self.partition.get_root())

    def _register(self, node):
        index = len(self._nodes)
        node.audit_index = index
        self._nodes.append(node)
        while len(self._layers) <= node.depth:
            self._layers.append(np.array([], dtype=int))
        self._layers[node.depth] = np.append(self._layers[node.depth], index)
        self._smooth[index] = self.nu * self.rho**node.depth

    def _connect(self, node):
        children = node.get_children()
        self._left[node.audit_index], self._right[node.audit_index] = [n.audit_index for n in children]

    def pull(self, time):
        node = self.partition.get_root()
        self.path = [node]
        while node.get_children() is not None:
            left, right = node.get_children()
            node = right if self._b[right.audit_index] >= self._b[left.audit_index] else left
            self.path.append(node)
        self.curr_node = node
        return node.get_cpoint()

    def updateAllTree(self, path, reward):
        self.updateRewardTree(path, reward)
        for node in path:
            i = node.audit_index
            self._counts[i] = node.visited_times
            self._sums[i] = node.reward_sum
        if path[-1].depth < self._truncation_depth:
            self.expand(path[-1])
            for node in path[-1].get_children():
                self._register(node)
            self._connect(path[-1])
        size = len(self._nodes)
        visited = np.flatnonzero(self._counts[:size])
        count = self._counts[visited]
        beta = float(self.beta_state['coefficient']) * math.log(self.beta_state['t'] + 1.)
        self._u[visited] = self._sums[visited]/count + self._smooth[visited] + self.sigma*np.sqrt(2*beta/count)
        self._b[:size] = self._u[:size]
        for layer in reversed(self._layers):
            parents = layer[self._left[layer] >= 0]
            if len(parents):
                self._b[parents] = np.minimum(self._u[parents], np.maximum(self._b[self._left[parents]], self._b[self._right[parents]]))


from PyXAB.algos.HCT import HCT, HCT_node
from lipucb.algorithms.pyxab_fast_hoo import FastTHOO
from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
from lipucb.algorithms.pyxab_baselines import _PyXABAlgorithm


class ReferenceTHOO(FastTHOO):
    """Bubeck et al. (2011), Section 4.3, including its depth stopping rule."""
    implementation_version = 'truncated_hoo_reference_v1'

    def updateAllTree(self, path, reward):
        self.updateRewardTree(path, reward)
        for node in path:
            node.compute_u_value(nu=self.nu, rho=self.rho, rounds=self.rounds)
        if path[-1].depth < self._truncation_depth:
            self.expand(path[-1])
        for node in reversed(path):
            children=node.get_children()
            node.update_b_value(node.u_value if children is None else
                                min(node.u_value,max(c.b_value for c in children)))


class ReferenceHCTNode(HCT_node):
    """An incremental mean; statistics belong only to the queried node."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.reward_sum=0.

    def update_reward(self,reward):
        self.visited_times+=1
        self.reward_sum+=float(reward)
        self.mean_reward=self.reward_sum/self.visited_times

    def compute_u_value(self,nu,rho,c,delta_tilde):
        self.u_value=(self.mean_reward+nu*rho**self.depth+
                      c*math.sqrt(math.log(1/delta_tilde)/self.visited_times)
                      if self.visited_times else math.inf)


class ReferenceHCT(HCT):
    """HCT-iid with the constants and refresh-before-traversal in Algorithm 1.

    The confidence proof uses a 1/2-sub-Gaussian noise bound, sufficient
    for all five observation models in this experiment. It does not replace
    c by sqrt(2)*sigma. The confidence epoch is (2^j, 2^(j+1)].
    """
    implementation_version='hct_reference_constants_refresh_v1'

    def __init__(self,nu=1.,rho=.5,delta=.05,domain=None,
                 partition=DeterministicBinaryPartition):
        self.partition=partition(domain=domain,node=ReferenceHCTNode)
        self.iteration=1
        self.nu=float(nu);self.rho=float(rho);self.delta=float(delta)
        self.c=2/math.sqrt(1-self.rho)
        self.c1=(self.rho/(3*self.nu))**(1/8)
        self.tau_h=[0]
        self._epoch=None
        self.expand(self.partition.get_root())

    def pull(self,time):
        # Local time is essential when this learner is paused by POO/GPO.
        epoch=1 << self.iteration.bit_length()
        self._delta_tilde=min(1.,self.c1*self.delta/epoch)
        if epoch!=self._epoch:
            for layer in self.partition.get_node_list():
                for node in layer:
                    node.compute_u_value(self.nu,self.rho,self.c,self._delta_tilde)
            self.updateBackwardTree()
            self._epoch=epoch
        self.tau_h=[0.]+[math.ceil(self.c**2*math.log(1/self._delta_tilde)*
                                  self.rho**(-2*h)/self.nu**2)
                        for h in range(1,self.partition.get_depth()+1)]
        node=self.partition.get_root();self.path=[node]
        while node.visited_times>=self.tau_h[node.depth] and node.get_children() is not None:
            # Match PyXAB's last-child tie convention.
            node=max(reversed(node.get_children()),key=lambda child:child.b_value)
            self.path.append(node)
        self.curr_node=node
        return node.get_cpoint()

    def receive_reward(self,time,reward):
        node=self.curr_node
        node.update_reward(reward)
        node.compute_u_value(self.nu,self.rho,self.c,self._delta_tilde)
        if node.get_children() is None and node.visited_times>=self.tau_h[node.depth]:
            self.expand(node)
        self.updateBackwardTree()
        self.iteration+=1


class ReferenceTreeBandit(_PyXABAlgorithm):
    """Adapters with conservative published constants for the main suite."""
    implementation_version='reference_tree_suite_v1'
    confidence_noise_proxy=.5

    def __init__(self,name,bounds,rng,horizon,nu,rho,sigma,delta=.05):
        if not 0<sigma<=self.confidence_noise_proxy:
            raise ValueError('reference suite requires 0 < sigma <= 0.5')
        super().__init__(name=name,bounds=bounds,rng=rng)
        self.sigma=sigma;self.delta=delta
        domain=[[a,b] for a,b in bounds]
        if name=='hoo_reference':
            inner=ReferenceTHOO(nu=nu,rho=rho,rounds=horizon,domain=domain,
                               partition=DeterministicBinaryPartition)
        elif name=='hct_reference':
            inner=ReferenceHCT(nu=nu,rho=rho,delta=delta,domain=domain)
        else:
            class Base(ReferenceHCT):
                def __init__(self,**kwargs):
                    super().__init__(delta=delta,**kwargs)
            Base.__name__='HCT'
            if name=='poo_hct_reference':
                from PyXAB.algos.POO import POO
                inner=POO(numax=nu,rhomax=max(.9,rho),rounds=horizon,domain=domain,
                          partition=DeterministicBinaryPartition,algo=Base)
            elif name=='gpo_hct_reference':
                from lipucb.algorithms.corrected_gpo import CorrectedGPO
                inner=CorrectedGPO(numax=nu,rhomax=max(.9,rho),rounds=horizon,
                                    domain=domain,partition=DeterministicBinaryPartition,
                                    algo=Base,rng=rng)
            else:
                raise ValueError(name)
        self._set_algo(inner)
