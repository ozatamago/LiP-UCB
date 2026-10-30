# Table tab:bernoulli-nine (bold minima in v3 were added by hand; numbers are generated).
# I/O changes: repo root from this file's location; outputs -> reproduction/v3/out/
# (tab_bernoulli-nine.tex, restructure_numbers.json); the original's 20-seed GG section, which reads
# raw CSVs in results/raw/paper/e5_gg and is superseded by the 40-seed table, is dropped.
# Mirrors (byte-unchanged original): paper/manuscript_revision/TMLR_revision_v3/audits/experiment_section_restructure_20260930/make_tables.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""Tables for the restructured experiment section, computed only from stored runs.
Outputs: bernoulli_table.tex, gg_table.tex, numbers.json (in this directory)."""
import json,glob,csv,statistics,random,re,collections,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[3]; OUT=ROOT/'reproduction/v3/out'; OUT.mkdir(parents=True,exist_ok=True)
rows=json.load(open(ROOT/'results/exp03_06_20260930/prod_e1.json'))
D=collections.defaultdict(dict)
for fam,m,p,n,s,v in rows: D[(p,n,m)][s]=v
probs=['triangle_1d','sine_1d','triangle_peak08','sine_peak08','single_peak_2d_mid','multi_peak_2d','ridge_2d']
disp={'GridUCB coarse':'GridUCB coarse','GridUCB matched':'GridUCB matched','HOO':'HOO','Zooming':'Zooming','HCT':'HCT','POO':'POO','PCT':'GPO(HCT)','StoSOO':'StoSOO'}
order=['GridUCB coarse','GridUCB matched','HOO','Zooming','HCT','POO','PCT','StoSOO']
random.seed(0)
def paired(a,b,B=2000):
    seeds=sorted(set(a)&set(b)); ma=statistics.median([a[s] for s in seeds]); mb=statistics.median([b[s] for s in seeds])
    rs=sorted(statistics.median([a[s] for s in S])/statistics.median([b[s] for s in S]) for S in ([random.choice(seeds) for _ in seeds] for _ in range(B)))
    return ma,mb,ma/mb,rs[int(0.025*B)],rs[int(0.975*B)-1],len(seeds)
numbers={'bernoulli':{},'sigma_known_tallies':{},'ranks5':{},'gg':{}}
# Bernoulli table: medians of 9 methods, LiP-UCB ratio with CI star
tex=[r'\begin{tabular}{l'+'r'*9+'}',r'\toprule',r'問題 & LiP-UCB & '+' & '.join(disp[m] for m in order)+r' \\',r'\midrule']
tally={m:[0,0,0] for m in order}
for p in probs:
    lip=D[(p,'bernoulli','LiP-UCB')]; cells=[f"{statistics.median(lip.values()):.0f}"]
    for m in order:
        ma,mb,r,lo,hi,n=paired(lip,D[(p,'bernoulli',m)])
        k=0 if hi<1 else (1 if lo>1 else 2); tally[m][k]+=1
        cells.append(f"{mb:.0f}")
        numbers['bernoulli'][f"{p}|{m}"]={'lip_median':ma,'other_median':mb,'ratio':r,'ci':[lo,hi],'n':n}
    tex.append(r'\texttt{'+p.replace('_','\\_')+'} & '+' & '.join(cells)+r' \\')
tex+= [r'\midrule', r'LiP-UCBの勝・負・未決 & & '+' & '.join(f"{t[0]}/{t[1]}/{t[2]}" for m,t in ((m,tally[m]) for m in order))+r' \\', r'\bottomrule',r'\end{tabular}']
(OUT/'tab_bernoulli-nine.tex').write_text('\n'.join(tex)+'\n')
numbers['bernoulli_tally']={disp[m]:tally[m] for m in order}
# sigma-known tallies and ranks
five=['LiP-UCB','GridUCB coarse','GridUCB matched','Zooming','StoSOO']; noises=['gaussian','rademacher','uniform','bernoulli','bounded_zero_mean']
t5={m:[0,0,0] for m in five[1:]}; rng={m:[9,0] for m in five[1:]}; ranks=collections.Counter()
for p in probs:
    for n in noises:
        lip=D[(p,n,'LiP-UCB')]; meds={m:statistics.median(D[(p,n,m)].values()) for m in five}
        ranks[1+sum(meds[m]<meds['LiP-UCB'] for m in five)]+=1
        for m in five[1:]:
            ma,mb,r,lo,hi,_=paired(lip,D[(p,n,m)]); t5[m][0 if hi<1 else (1 if lo>1 else 2)]+=1
            rng[m][0]=min(rng[m][0],r); rng[m][1]=max(rng[m][1],r)
numbers['sigma_known_tallies']={m:{'tally':t5[m],'ratio_range':rng[m]} for m in five[1:]}; numbers['ranks5']=dict(ranks)
# (GG section dropped: raw-CSV input; see tab_gg_comparison.py)
json.dump(numbers,open(OUT/'restructure_numbers.json','w'),indent=1,ensure_ascii=False)
print(json.dumps({'tally5':t5,'ranks5':dict(ranks),'bern_tally':numbers['bernoulli_tally']},ensure_ascii=False))

