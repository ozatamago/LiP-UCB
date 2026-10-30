"""Tables for the restructured experiment section, computed only from stored runs.
Outputs: bernoulli_table.tex, gg_table.tex, numbers.json (in this directory)."""
import json,glob,csv,statistics,random,re,collections,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[5]; OUT=pathlib.Path(__file__).resolve().parent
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
(OUT/'bernoulli_table.tex').write_text('\n'.join(tex)+'\n')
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
# GG plug-in vs LiP-UCB, Gaussian, seeds 0-19
def final(f):
    with open(f) as h: return float(list(csv.DictReader(h))[-1]['cumulative_regret'])
gg=collections.defaultdict(dict)
for f in glob.glob(str(ROOT/'results/raw/paper/e5_gg/gg_ps_plugin_*_T10000_seed*.csv')):
    m=re.match(r'.*gg_ps_plugin_(.+)_(bernoulli|bounded_zero_mean|gaussian|rademacher|uniform)_T10000_seed(\d+)\.csv',f); gg[(m.group(1),m.group(2))][int(m.group(3))]=final(f)
gtex=[r'\begin{tabular}{llrrrl}',r'\toprule',r'問題 & 観測モデル & LiP-UCB & GG plug-in & 比 & 95\%信頼区間 \\',r'\midrule']
nz={'gaussian':'Gaussian','rademacher':'Rademacher','uniform':'一様','bernoulli':'Bernoulli','bounded_zero_mean':'非対称有界'}
for p in ['triangle_1d','sine_1d']:
    for n in ['gaussian','rademacher','uniform','bernoulli','bounded_zero_mean']:
        ma,mb,r,lo,hi,k=paired(D[(p,n,'LiP-UCB')],gg[(p,n)])
        numbers['gg'][f"{p}|{n}"]={'lip_median':ma,'gg_median':mb,'ratio':r,'ci':[lo,hi],'n':k}
        gtex.append(r'\texttt{'+p.replace('_','\\_')+'} & '+nz[n]+f' & {ma:.0f} & {mb:.0f} & {r:.2f} & [{lo:.2f}, {hi:.2f}] \\\\')
gtex+=[r'\bottomrule',r'\end{tabular}']
(OUT/'gg_table.tex').write_text('\n'.join(gtex)+'\n')
json.dump(numbers,open(OUT/'numbers.json','w'),indent=1,ensure_ascii=False)
print(json.dumps({'tally5':t5,'ranks5':dict(ranks),'bern_tally':numbers['bernoulli_tally']},ensure_ascii=False))
print(open(OUT/'gg_table.tex').read())
