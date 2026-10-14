"""Verify every active audit row against exact keys and saved trajectories."""
from pathlib import Path
import json,hashlib
import numpy as np
from _persist import Store,atomic_write_json,run_id
from run_exp03_06 import OUT,OLD,configure
import probe_calibration_production as prod
import probe_three_comparisons as s1
from verify_zooming_runs import loss_for
from lipucb.experiment.registry import make_benchmark

def main():
    assert json.loads((OUT/'completion.json').read_text())['complete'];configure()
    entries={};row_count=0;new_count=0;max_error=0.
    for p in sorted(OUT.glob('*.plan.json')):
        plan=json.loads(p.read_text());family=plan['family']
        rows=json.loads(p.with_name(p.name.removesuffix('.plan.json')).read_text())
        index={tuple(r[:5]):r[5] for r in rows};assert len(index)==len(plan['specs'])
        for spec in plan['specs']:
            key=prod.run_key(spec) if family=='prod' else s1.run_key(spec)
            stage=prod.STORE_STAGE.get(spec[0],spec[0]) if family=='prod' else 's1'
            store=Store(OUT,stage);r=store.load(key)
            if r is None:store=Store(OLD,stage);r=store.load(key)
            assert r is not None,key
            rowkey=(spec[0],spec[1],spec[4],spec[5],spec[6]) if family=='prod' else tuple(spec[:5])
            assert index[rowkey]==r['summary']['final_cumulative_regret']
            row_count+=1;identifier=stage+'/'+run_id(key)
            if identifier in entries:continue
            rp,hp=store.paths(key)
            with np.load(hp) as h:x=h['x'];reward=h['reward']
            bm=make_benchmark(key['benchmark']);assert x.shape==(10000,bm.dimension) and reward.shape==(10000,)
            assert np.isfinite(x).all() and np.isfinite(reward).all() and ((x>=0)&(x<=1)).all()
            losses=loss_for(key['benchmark'],x)
            for i in [0,237,9999]:np.testing.assert_allclose(losses[i],bm.optimum_value-bm.evaluate(x[i]),atol=1e-14)
            err=abs(float(np.cumsum(losses)[-1])-index[rowkey]);max_error=max(max_error,err);assert err<1e-8
            is_new=store.dir.parent.parent==OUT
            if is_new:
                new_count+=1;meta=r['algorithm']['resolved'];assert meta.get('implementation_version'),rp
                algo=r['config']['algorithm']
                if algo.endswith('_reference'):assert meta['confidence_noise_proxy']==.5
                if algo=='gpo_hct_reference':
                    candidates=[];means=[]
                    for phase in range(21):
                        start=phase*476;v=x[start+238:start+476];candidate=v[0]
                        assert (v==candidate).all() and np.any(np.all(x[start:start+238]==candidate,axis=1))
                        candidates.append(candidate);means.append(reward[start+238:start+476].mean())
                    best=np.flatnonzero(np.isclose(means,max(means),atol=1e-12,rtol=0))
                    assert any(np.all(x[9996:]==candidates[i]) for i in best)
            entries[identifier]={'key':key,'record':str(rp),'record_sha256':hashlib.sha256(rp.read_bytes()).hexdigest(),'history_sha256':hashlib.sha256(hp.read_bytes()).hexdigest(),'new':is_new}
        print(p.name,'verified',len(rows),flush=True)
    atomic_write_json(OUT/'history_validation.json',{'all_valid':True,'rows':row_count,'unique_runs':len(entries),'new_runs':new_count,'reused_runs':len(entries)-new_count,'max_endpoint_error':max_error,'records':entries})
    print('Validated',row_count,'rows,',len(entries),'unique runs; new:',new_count,flush=True)
if __name__=='__main__':main()
