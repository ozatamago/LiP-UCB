"""Run versioned audit corrections; reuse only identical immutable run keys."""
from __future__ import annotations
import argparse, json, sys, statistics
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe_calibration_production as prod
import probe_three_comparisons as s1
from _persist import Store, atomic_write_json, write_provenance, run_id
OUT=prod.ROOT/'results/exp03_06_20260930'
OLD=prod.OUT
REPLACEMENTS={'grid_ucb_cal':'grid_ucb_exact_cal','hoo_cal':'hoo_reference',
              'hct_cal':'hct_reference','poo_cal':'poo_hct_reference','gpo_hct_cal':'gpo_hct_reference'}
OLD_MATCHED_S1=s1.matched_config
OLD_MATCHED_PROD=prod.matched_config

def s1_matched(method,c):
    result=OLD_MATCHED_S1(method,c)
    result['algorithm']={'grid_ucb_cal':'grid_ucb_exact_cal','hoo_cal':'hoo_matched_v2'}.get(result['algorithm'],result['algorithm'])
    return result

def prod_matched(method,c):
    algo,extra=OLD_MATCHED_PROD(method,c)
    return {'grid_ucb_cal':'grid_ucb_exact_cal','hoo_cal':'hoo_matched_v2'}.get(algo,algo),extra

def configure():
    s1.matched_config=s1_matched
    prod.matched_config=prod_matched


def execute(job):
    family,spec=job
    if family=='prod':
        key=prod.run_key(spec);stage=prod.STORE_STAGE.get(spec[0],spec[0]);fn=prod.job
    else:
        key=s1.run_key(spec);stage='s1';fn=s1.job
    rec=Store(OLD,stage).load(key)
    if rec is not None:
        if family=='prod': row=[spec[0],spec[1],spec[4],spec[5],spec[6],rec['summary']['final_cumulative_regret']]
        else:row=list(spec[:5])+[rec['summary']['final_cumulative_regret']]
        return row,True
    rec=Store(OUT,stage).load(key)
    row=fn(spec,str(OUT))
    return row,rec is not None


def run_block(pool,family,specs,filename):
    rows=[];reused=0
    pending=[pool.submit(execute,(family,s)) for s in specs]
    for i,f in enumerate(as_completed(pending),1):
        row,reuse=f.result();rows.append(row);reused+=reuse
        if i%100==0 or i==len(specs):
            atomic_write_json(OUT/filename,sorted(rows,key=lambda r:str(r[:5])))
            print(f'{filename}: {i}/{len(specs)} reused={reused}',flush=True)
    atomic_write_json(OUT/(filename+'.plan.json'),{'family':family,'specs':specs,'count':len(specs)})
    return rows


def select_s1(rows):
    cells={}
    for _,m,c,b,seed,r in rows:cells.setdefault((b,m,c),[]).append(r)
    return {(b,m):min(s1.COEFFICIENTS,key=lambda c:statistics.median(cells[b,m,c]))
            for b in s1.BENCHMARKS for m in s1.MATCHED}


def main():
    p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=8);args=p.parse_args()
    OUT.mkdir(exist_ok=True,parents=True);configure()
    write_provenance(OUT,'exp03_06',{'policy':'published HOO/HCT constants; exact GridUCB; globally refreshed matched HOO'})
    with ProcessPoolExecutor(max_workers=args.workers,initializer=configure) as pool:
        tuning=[('matched',m,c,b,seed,None) for b in s1.BENCHMARKS for m in s1.MATCHED for c in s1.COEFFICIENTS for seed in range(16)]
        tuned=run_block(pool,'s1',tuning,'three_tuning.json')
        e3=[]
        for m in prod.MATCHED:
            for c in prod.COEFFICIENTS:
                a,e=prod_matched(m,c)
                e3.extend(('e3',f'{m}@{c}',a,e,prod.TWO_D,'gaussian',seed) for seed in range(40))
        e3rows=run_block(pool,'prod',e3,'prod_e3.json')
        best=select_s1(tuned)
        selection={f'{b}|{m}':c for (b,m),c in best.items()}
        atomic_write_json(OUT/'s1_selection.json',selection)
        evaljobs=[('matched',m,c,b,1000+seed,None) for b in s1.BENCHMARKS for m in s1.MATCHED for c in s1.COEFFICIENTS for seed in range(40)]
        evaljobs += [('tuned',m,best[b,m],b,1000+seed,None) for b in s1.BENCHMARKS for m in s1.MATCHED for seed in range(400)]
        evaljobs += [('as_analysed',m,None,b,1000+seed,dict(algorithm=REPLACEMENTS.get(a,a),**e)) for b in s1.BENCHMARKS for m,a,e in s1.AS_ANALYSED for seed in range(40)]
        run_block(pool,'s1',evaljobs,'three_eval.json')
        cells={}
        for _,m,b,n,seed,r in e3rows:cells.setdefault(m,[]).append(r)
        e4=[];selection={}
        for m in prod.MATCHED:
            c=min(prod.COEFFICIENTS,key=lambda c:statistics.median(cells[f'{m}@{c}']))
            selection[m]={'coefficient':c,'tuning_median':statistics.median(cells[f'{m}@{c}']),'tuning_seeds':40}
            a,e=prod_matched(m,c)
            e4.extend(('e4',f'{m}@{c}',a,e,prod.TWO_D,'gaussian',10000+seed) for seed in range(400))
        atomic_write_json(OUT/'prod_e4_selection.json',selection)
        run_block(pool,'prod',e4,'prod_e4.json')
        e1=[('e1',m,REPLACEMENTS.get(a,a),e,b,n,seed) for b in prod.SUITE for n in prod.NOISES for m,a,e in prod.CALIBRATED for seed in range(40)]
        run_block(pool,'prod',e1,'prod_e1.json')
    allplans=list(OUT.glob('*.plan.json'));counts={}
    for pth in allplans:
        plan=json.loads(pth.read_text());counts[pth.name]=plan['count']
        for spec in plan['specs']:
            family=plan['family'];key=prod.run_key(spec) if family=='prod' else s1.run_key(spec)
            stage=prod.STORE_STAGE.get(spec[0],spec[0]) if family=='prod' else 's1'
            assert Store(OUT,stage).load(key) or Store(OLD,stage).load(key)
    atomic_write_json(OUT/'completion.json',{'complete':True,'counts':counts})
    print('COMPLETE',counts,flush=True)
if __name__=='__main__':main()
