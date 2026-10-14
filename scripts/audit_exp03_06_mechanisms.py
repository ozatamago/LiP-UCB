"""Small reproducible witnesses for the baseline corrections."""
import sys,math,json
from pathlib import Path
import numpy as np
from lipucb.algorithms.grid_ucb import GridUCB
from lipucb.algorithms.audited_baselines import ExactGridUCB,ReferenceTHOO
from lipucb.algorithms.pyxab_fast_hoo import FastTHOO
from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition
from lipucb.experiment.registry import make_algorithm,make_benchmark
from _persist import atomic_write_json
out={}
for cls in [GridUCB,ExactGridUCB]:
 a=cls(((0.,1.),),np.random.default_rng(0),grid_size=2,sigma=0.)
 a.counts[:]=1;a.sums[:]=[.5,.500002]
 out[cls.__name__]={'scores':a.sums.tolist(),'choice':a.ask().tolist()}
for cls in [FastTHOO,ReferenceTHOO]:
 a=cls(nu=1,rho=.5,rounds=100,domain=[[0.,1.]],partition=DeterministicBinaryPartition)
 for t in range(1,101):a.pull(t);a.receive_reward(t,.5)
 out[cls.__name__]={'specified_depth':a._truncation_depth,'actual_depth':a.partition.get_depth()}
a=make_algorithm('hoo_cal',make_benchmark('triangle_1d'),np.random.default_rng(0),dict(horizon=10000,sigma=.1,confidence_coefficient_hoo=.5))
for t in range(1,20):a.pull(t);a.receive_reward(t,.4)
witnesses=[]
for layer in a._algo.partition.get_node_list():
 for node in layer:
  if node.visited_times:
   current=node.mean_reward+a._algo.nu*a._algo.rho**node.depth+.1*math.sqrt(math.log(20)/node.visited_times)
   if abs(current-node.u_value)>1e-10:
    witnesses.append({'depth':node.depth,'visits':node.visited_times,'stored_u':node.u_value,'current_u':current})
assert witnesses
out['legacy_matched_hoo_off_path']=witnesses[:4]
atomic_write_json(Path('paper/manuscript_revision/TMLR_revision_v3/audits/exp02_06_20260930/mechanism_reproduction.json'),out)
print(json.dumps(out,indent=2))
