"""Reconstruct all new regrets and check stored configurations and histories."""
import hashlib
import json
from pathlib import Path
import numpy as np
from lipucb.experiment.registry import make_benchmark
from _persist import Store, atomic_write_json
from rerun_zooming_cover import OUT, specs
import probe_calibration_production as prod
import probe_three_comparisons as s1


def loss_for(bench,x):
    if bench in ('triangle_1d','triangle_peak08'):return np.abs(x[:,0]-.3)
    if bench=='sine_1d':return .5-.5*np.sin(4*np.pi*x[:,0])
    if bench=='sine_peak08':return .4-.4*np.sin(4*np.pi*x[:,0])
    if bench=='single_peak_2d_mid':return .5*np.minimum(1,np.linalg.norm(x-[.3,.7],axis=1))
    if bench=='ridge_2d':return np.abs(x[:,0]-.5)
    centers=np.array([[.25,.25],[.75,.7],[.4,.85]])
    return np.minimum(1,np.linalg.norm(x[:,None,:]-centers[None,:,:],axis=2).min(axis=1))


def main():
    keys=[(stage,prod.run_key(spec)) for stage,algo in [('e1','zooming_cover_cal'),('e2_before','zooming_cover_stock')]
          for spec in specs(stage,algo)]
    keys += [('s1',s1.run_key(('as_analysed','Zooming',None,b,s1.EVAL_BASE+i,{'algorithm':'zooming_cover_cal'})))
             for b in s1.BENCHMARKS for i in range(40)]
    records=[]; error=0.; sine_positive={}
    for stage,key in keys:
        store=Store(OUT,stage);record=store.load(key)
        assert record is not None
        p,h=store.paths(key)
        with np.load(h) as z:x,y=z['x'],z['reward']
        b=make_benchmark(key['benchmark'])
        assert x.shape==(10000,b.dimension) and y.shape==(10000,)
        assert np.isfinite(x).all() and np.isfinite(y).all()
        assert np.all((x>=0)&(x<=1))
        losses=loss_for(key['benchmark'],x)
        for i in [0,1,2,6,254,1022,4999,8190,9999]:
            np.testing.assert_allclose(losses[i],b.optimum_value-b.evaluate(x[i]),atol=1e-14)
        e=abs(float(np.cumsum(losses)[-1])-record['summary']['final_cumulative_regret'])
        assert e<1e-8
        error=max(error,e)
        assert record['algorithm']['resolved']['implementation_version']=='cover_zooming_v1'
        assert record['algorithm']['resolved']['sigma']==key['algo_sigma']
        if stage=='e1' and key['noise']=='gaussian' and key['benchmark'].startswith('sine'):
            sine_positive[f"{key['benchmark']}|{key['seed']}"]=int((np.sin(4*np.pi*x[:,0])>1e-12).sum())
        records.append({'stage':stage,'key':key,'record_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),
                        'history_sha256':hashlib.sha256(h.read_bytes()).hexdigest()})
    # sigma=0.5 makes calibrated and stock algorithms identical, round by round.
    for b in prod.SUITE:
        for seed in range(40):
            arrays=[]
            for stage,algo in [('e1','zooming_cover_cal'),('e2_before','zooming_cover_stock')]:
                key=prod.run_key((stage,'Zooming',algo,{},b,'bernoulli',seed))
                arrays.append(np.load(Store(OUT,stage).paths(key)[1]))
            assert all(np.array_equal(arrays[0][k],arrays[1][k]) for k in ['x','reward'])
            for z in arrays:z.close()
    assert len(records)==2880 and len(sine_positive)==80 and min(sine_positive.values())>0
    atomic_write_json(OUT/'history_validation.json',{'runs':len(records),'max_endpoint_error':error,
        'bernoulli_calibrated_stock_identical_runs':280,
        'all_sine_gaussian_runs_enter_positive_sine_region':True,
        'sine_positive_region_round_counts':sine_positive,'records':records})
    print('2880 histories verified; 280 Bernoulli pairs identical; all 80 Sine Gaussian runs escape the old excluded region')

if __name__=='__main__':main()
