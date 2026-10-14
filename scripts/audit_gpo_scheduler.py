"""Reproduce the upstream GPO failure and inspect the corrected schedule."""
import json
import sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from PyXAB.algos.GPO import GPO
from PyXAB.algos.HCT import HCT
from lipucb.algorithms.corrected_gpo import CorrectedGPO
from lipucb.algorithms.deterministic_partition import DeterministicBinaryPartition


def main():
    report = {}
    for label, cls in [('upstream', GPO), ('corrected', CorrectedGPO)]:
        instances = []
        class TracedHCT(HCT):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.training_rewards = 0
                instances.append(self)
            def receive_reward(self, time, reward):
                self.training_rewards += 1
                return super().receive_reward(time, reward)
        TracedHCT.__name__ = 'HCT'
        kwargs = dict(numax=1, rhomax=.9, rounds=10000, domain=[[0,1]],
                      partition=DeterministicBinaryPartition, algo=TracedHCT)
        if label == 'corrected':
            kwargs['rng'] = np.random.default_rng(0)
        g = cls(**kwargs)
        for t in range(1,10001):
            x = g.pull(t)
            g.receive_reward(t, 1-abs(x[0]-.8))
        report[label] = dict(instances=len(instances), N=int(g.N),
            half_phase_length=int(g.half_phase_length),
            training_rewards=[x.training_rewards for x in instances],
            rho=[float(x.rho) for x in instances],
            phase_records=getattr(g,'phase_records',None))
    p=ROOT/'paper/manuscript_revision/TMLR_revision_v3/audits/pct_gpo_20260930/reproduction.json'
    p.write_text(json.dumps(report,indent=2))
    print(json.dumps({k:{a:v[a] for a in ['instances','N','half_phase_length','training_rewards']} for k,v in report.items()},indent=2))

if __name__=='__main__': main()
