"""Compare validated audit runs with legacy indexes without editing the manuscript."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from _stats import paired_ratio,describe
from _persist import atomic_write_json
from run_exp03_06 import OUT,OLD
import probe_calibration_production as prod
import probe_three_comparisons as s1


def e1_cells(root):
    cells={}
    for _,method,bench,noise,seed,regret in json.loads((root/'prod_e1.json').read_text()):
        cells.setdefault((bench,noise,method),{})[seed]=regret
    return cells


def summarize_e1(cells):
    methods=[r[0] for r in prod.CALIBRATED]
    tallies={m:{'win':0,'loss':0,'unresolved':0,'median_ratio_range':[]} for m in methods[1:]}
    ranks=[];gaussian={}
    for bench in prod.SUITE:
        for noise in prod.NOISES:
            values={m:np.array([cells[bench,noise,m][seed] for seed in range(40)]) for m in methods}
            ranks.append(1+sum(np.median(values[m])<np.median(values['LiP-UCB']) for m in methods[1:]))
            if noise=='gaussian':gaussian[bench]={m:describe(values[m])|{'sample_sd':float(values[m].std(ddof=1))} for m in methods}
            for m in methods[1:]:
                ratio=paired_ratio(values['LiP-UCB'],values[m],boot=10_000)
                result='win' if ratio['hi']<1 else 'loss' if ratio['lo']>1 else 'unresolved'
                tallies[m][result]+=1;tallies[m]['median_ratio_range'].append(ratio['ratio'])
    for v in tallies.values():
        v['median_ratio_range']=[min(v['median_ratio_range']),max(v['median_ratio_range'])]
    return {'tallies':tallies,'ranks':{str(k):ranks.count(k) for k in range(1,len(methods)+1)},'gaussian':gaussian}


def tuned_summary():
    new=json.loads((OUT/'three_eval.json').read_text());old=json.loads((OLD/'s1/three_eval.json').read_text())
    selections=json.loads((OUT/'s1_selection.json').read_text());oldselect=json.loads((OLD/'s1/three_selection.json').read_text())
    e4=json.loads((OUT/'prod_e4.json').read_text());old4=json.loads((OLD/'prod_e4.json').read_text())
    sel4=json.loads((OUT/'prod_e4_selection.json').read_text());oldsel4=json.loads((OLD/'prod_e4_selection.json').read_text())
    result={'selections':{'new_s1':selections,'old_s1':oldselect,'new_e4':sel4,'old_e4':oldsel4},'comparisons':{}}
    for bench in (*s1.BENCHMARKS,prod.TWO_D):
        group={}
        for version,rows,rows4,choice,choice4 in [('old',old,old4,oldselect,oldsel4),('new',new,e4,selections,sel4)]:
            values={};cs={}
            for method in ['LiP-UCB','GridUCB','HOO']:
                if bench==prod.TWO_D:
                    label='GridUCB matched' if method=='GridUCB' else method
                    c=choice4[label]['coefficient'];v=sorted((r[4],r[5]) for r in rows4 if r[1]==f'{label}@{c}')
                else:
                    c=choice[f'{bench}|{method}'];v=sorted((r[4],r[5]) for r in rows if r[0]=='tuned' and r[1]==method and r[2]==c and r[3]==bench)
                assert len(v)==400,(version,bench,method,len(v))
                cs[method]=c;values[method]=np.array([x[1] for x in v])
            group[version]={'selected_c':cs,'methods':{m:describe(v) for m,v in values.items()},
                            'lip_vs':{m:{stat:paired_ratio(values['LiP-UCB'],values[m],stat,boot=10_000) for stat in ('median','p95')} for m in ('GridUCB','HOO')}}
        result['comparisons'][bench]=group
    return result


def main():
    assert json.loads((OUT/'completion.json').read_text())['complete']
    assert json.loads((OUT/'history_validation.json').read_text())['all_valid']
    summary={'e1':{'old':summarize_e1(e1_cells(OLD)),'new':summarize_e1(e1_cells(OUT))},
             'tuned':tuned_summary()}
    atomic_write_json(OUT/'results_report.json',summary)
    for method,now in summary['e1']['new']['tallies'].items():
        before=summary['e1']['old']['tallies'][method]
        print(method,'old',*(before[x] for x in ('win','loss','unresolved')),'new',*(now[x] for x in ('win','loss','unresolved')))
    print('rank counts',summary['e1']['old']['ranks'],summary['e1']['new']['ranks'])
    for bench,groups in summary['tuned']['comparisons'].items():
        print(bench)
        for version,v in groups.items():
            print(' ',version,'C*',v['selected_c'])
            for m,stats in v['lip_vs'].items():print(' ',m,{x:(round(y['ratio'],3),round(y['lo'],3),round(y['hi'],3)) for x,y in stats.items()})

if __name__=='__main__':main()
