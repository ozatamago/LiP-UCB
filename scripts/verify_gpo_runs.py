"""Validate new GPO histories against their keyed records and true regret."""
import hashlib
import json
import numpy as np
from _persist import Store, atomic_write_json
from rerun_gpo_hct import OUT, specs
import probe_calibration_production as prod
import probe_three_comparisons as s1
from verify_zooming_runs import loss_for
from lipucb.experiment.registry import make_benchmark


def main():
    keys=[(stage,prod.run_key(spec)) for stage,algo in [('e1','gpo_hct_cal'),('e2_before','gpo_hct_geocal')]
          for spec in specs(stage,algo)]
    keys += [('s1',s1.run_key(('as_analysed','PCT',None,b,s1.EVAL_BASE+i,{'algorithm':'gpo_hct_cal'})))
             for b in s1.BENCHMARKS for i in range(40)]
    entries=[]; error=0.
    for stage,key in keys:
        store=Store(OUT,stage);rec=store.load(key)
        assert rec is not None,(stage,key)
        p,h=store.paths(key)
        with np.load(h) as z: x,y=z['x'],z['reward']
        b=make_benchmark(key['benchmark'])
        assert x.shape==(10000,b.dimension) and y.shape==(10000,)
        assert np.isfinite(x).all() and np.isfinite(y).all()
        assert np.all((x>=0)&(x<=1))
        means=[]; candidates=[]
        for phase in range(21):
            start=phase*476
            train=x[start:start+238]
            validation=x[start+238:start+476]
            candidate=validation[0]
            assert np.all(validation==candidate)
            assert np.any(np.all(train==candidate,axis=1))
            means.append(float(y[start+238:start+476].mean()))
            candidates.append(candidate)
        best=np.flatnonzero(np.isclose(means,max(means),atol=1e-12,rtol=0))
        assert any(np.all(x[9996:]==candidates[i]) for i in best)
        losses=loss_for(key['benchmark'],x)
        for i in [0,238,475,476,9995,9999]:
            np.testing.assert_allclose(losses[i],b.optimum_value-b.evaluate(x[i]),atol=1e-14)
        err=abs(float(np.cumsum(losses)[-1])-rec['summary']['final_cumulative_regret'])
        assert err<1e-8
        error=max(error,err)
        assert rec['algorithm']['resolved']['implementation_version']=='gpo_hct_scheduler_v1'
        entries.append({'stage':stage,'key':key,'record_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                        'history_sha256':hashlib.sha256(h.read_bytes()).hexdigest()})
    assert len(entries)==2880
    atomic_write_json(OUT/'history_validation.json',{'runs':len(entries),'max_endpoint_error':error,'all_validation_blocks_and_remainder_verified':True,'records':entries})
    print('Verified 2880 keyed histories, implementation versions, and regret endpoints')

if __name__=='__main__':main()
