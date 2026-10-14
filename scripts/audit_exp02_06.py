"""Audit active result provenance without accepting stale records by filename."""
from pathlib import Path
import sys, json, hashlib
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import probe_calibration_production as prod
import probe_three_comparisons as s1
from _persist import Store, atomic_write_json
OUT=ROOT/'paper/manuscript_revision/TMLR_revision_v3/audits/exp02_06_20260930'
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    results={}; evidence=[]
    for stage, filename in [('e1','prod_e1.json'),('e2','prod_e2.json')]:
        rows=json.loads((prod.OUT/filename).read_text())
        n=0
        for tag,label,b,noise,seed,regret in rows:
            if label!='Zooming': continue
            algorithm='zooming_cover_stock' if tag=='e2_before' else 'zooming_cover_cal'
            key=prod.run_key((tag,label,algorithm,{},b,noise,seed))
            st=Store(prod.OUT,prod.STORE_STAGE.get(tag,tag));rec=st.load(key)
            assert rec and rec['summary']['final_cumulative_regret']==regret,(filename,key)
            p,h=st.paths(key)
            evidence.append({'key':key,'record_sha256':digest(p),'history_sha256':digest(h)})
            n+=1
        results[stage]=n
    rows=json.loads((s1.OUT/'three_eval.json').read_text());n=0
    for kind,label,coefficient,b,seed,regret in rows:
        if kind!='as_analysed' or label!='Zooming': continue
        key=s1.run_key((kind,label,coefficient,b,seed,{'algorithm':'zooming_cover_cal'}))
        st=Store(s1.STORE,'s1');rec=st.load(key)
        assert rec and rec['summary']['final_cumulative_regret']==regret
        p,h=st.paths(key);evidence.append({'key':key,'record_sha256':digest(p),'history_sha256':digest(h)});n+=1
    results['s1']=n
    assert results=={'e1':1400,'e2':2800,'s1':80},results
    atomic_write_json(OUT/'zooming_provenance.json',{'counts':results,'all_active_rows_match_cover_implementation':True,'records':evidence})
    ties={}
    for root,stage in [(prod.OUT,'e1'),(prod.OUT,'s1'),(ROOT/'results/revision_2026_09_26','ablation_4_2'),(ROOT/'results/revision_2026_09_26','oracle_4_3')]:
        counts=Counter(); missing=[]
        for p in (root/'runs'/stage).glob('*.json'):
            r=json.loads(p.read_text());config=r.get('config',{});key=r['key']
            name=config.get('algorithm',key.get('algorithm',''))
            if not name.startswith('lip_ucb'): continue
            tie=config.get('tie_break',key.get('tie_break'))
            counts[str(tie)]+=1
            if tie!='random':missing.append(str(p))
        ties[stage]={'counts':dict(counts),'nonrandom_records':missing}
    atomic_write_json(OUT/'lip_tie_provenance.json',ties)
    print(json.dumps({'zooming':results,'ties':ties},indent=2))
if __name__=='__main__':main()
