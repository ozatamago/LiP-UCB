"""Update only Zooming-dependent English camera results from complete data."""
from pathlib import Path
import json
import re
import numpy as np
from _persist import atomic_write_json
import probe_calibration_production as prod
from rerun_zooming_cover import OUT as AUDIT

EN=prod.ROOT/'paper/manuscript_revision/report_experiments/english_camera_2026_09_28'

def main():
    assert json.loads((AUDIT/'completion.json').read_text())['complete']
    assert (AUDIT/'integration.json').exists()
    summary=json.loads((prod.OUT/'prod_summary.json').read_text())
    rows=json.loads((prod.OUT/'prod_e1.json').read_text())
    cells={}
    for _,method,b,n,seed,regret in rows:
        cells.setdefault((b,n,method),{})[seed]=regret
    methods=[x[0] for x in prod.CALIBRATED]
    summary_lines=[]
    for m in methods[1:]:
        tally=summary['E1_tally'][m]
        ratios=[v['vs'][m]['ratio_median']['ratio'] for v in summary['E1'].values()]
        summary_lines.append(f"{m} & {tally['win']} & {tally['loss']} & {tally['unresolved']} & {min(ratios):.3f}--{max(ratios):.3f} " + r'\\')
    absolute_lines=[]
    for b in prod.SUITE:
        samples=[np.array(list(cells[(b,'gaussian',m)].values())) for m in methods]
        best=int(np.argmin([v.mean() for v in samples]))
        values=[]
        for i,v in enumerate(samples):
            value=f'{v.mean():.1f} '+r'\pm '+f'{v.std(ddof=1):.1f}'
            if i==best:value=r'\boldsymbol{'+value+'}'
            values.append('$'+value+'$')
        absolute_lines.append(r'\texttt{'+b.replace('_',r'\_')+'} & '+' & '.join(values)+r' \\[4pt]')
    for name in ['table_prod_suite_en.tex','table_prod_summary_en.tex','table_prod_gaussian_absolute_en.tex']:
        p=EN/name;s=p.read_text()
        for line in summary_lines:
            method=line.split(' & ')[0]
            s=re.sub(r'^'+re.escape(method)+r' & .*$',lambda _:line,s,flags=re.M)
        for line in absolute_lines:
            prefix=line.split(' & ')[0]
            s=re.sub(r'^'+re.escape(prefix)+r' & .*$',lambda _:line,s,flags=re.M)
        if 'Zooming used the sub-Gaussian' not in s:
            s=s.replace(r'\caption{',r'\caption{',1)
            start=s.index(r'\caption{')
            # Insert inside the existing caption before its first bold heading.
            pos=s.index(r'\textbf{',start)
            # A final sentence, immediately before the caption closing newline.
            end=s.index('}\n',pos)
            s=s[:end]+r' Zooming used the sub-Gaussian extension specified in Appendix~\ref{par:zooming-implementation}.'+s[end:]
        p.write_text(s)
    ranks=[]
    for b in prod.SUITE:
        for n in prod.NOISES:
            med=np.array([np.median(list(cells[b,n,m].values())) for m in methods])
            ranks.append(1+int(np.sum(med<med[0])))
    rankdist={str(r):ranks.count(r) for r in sorted(set(ranks))}
    z=summary['E1_tally']['Zooming']
    source=(EN/'camera_en.tex').read_text()
    source=source.replace('In the main experiment, each method used the constants specified by its own analysis.',
        'In the main experiment, methods used analysis-based constants; the sub-Gaussian extension used for Zooming is specified in Appendix~\\ref{par:zooming-implementation}.')
    source=source.replace('Every method used constants from its respective analysis rather than a common exploration coefficient;',
        'The methods used analysis-based constants, including the stated sub-Gaussian extension for Zooming, rather than a common exploration coefficient;')
    source=source.replace('smaller mean regret than GridUCB with a matched number of arms, HCT, POO, and StoSOO on all four problems.', 'smaller mean regret than GridUCB with a matched number of arms, Zooming, HCT, POO, and StoSOO on all four problems.')
    start=source.index('The full suite extends the comparison beyond these four Gaussian-noise settings.')
    end=source.index('\n\n',start)
    paragraph=r'''The full suite extends the comparison beyond these four Gaussian-noise settings. Table~\ref{tab:prod-suite} summarizes the 35 problem--observation combinations using ratios of medians and paired bootstrap confidence intervals. LiP-UCB won against StoSOO in all 35 conditions and against POO in 34. It had 20 wins and 15 losses against both GridUCB with a matched number of arms and HCT. Against Zooming, it had @ZW@ wins, @ZL@ losses, and @ZU@ inconclusive comparisons. It lost more often than it won against HOO and GridUCB with a coarse grid (9 wins and 26 losses each) and PCT (12 wins and 20 losses). Among the nine methods, its median-regret rank ranged from @MIN@ to @MAX@, with first place in @FIRST@ conditions. These results do not establish uniform superiority across the suite.'''
    for key,value in {'@ZW@':z['win'],'@ZL@':z['loss'],'@ZU@':z['unresolved'],'@MIN@':min(ranks),'@MAX@':max(ranks),'@FIRST@':ranks.count(1)}.items():paragraph=paragraph.replace(key,str(value))
    source=source[:start]+paragraph+source[end:]
    old='LiP-UCB did not have the smallest mean among all nine methods on any of these four problems.'
    winners=[]
    for b in ['triangle_peak08','sine_peak08','single_peak_2d_mid','ridge_2d']:
        means=[np.mean(list(cells[b,'gaussian',m].values())) for m in methods]
        if np.argmin(means)==0:winners.append(b)
    if winners:
        winnertext=', '.join(r'\texttt{'+b.replace('_',r'\_')+'}' for b in winners)
        source=source.replace(old, f"Among these four problems, LiP-UCB had the smallest mean among all nine methods on {winnertext}.")
    source=source.replace('These results were consistent with the expectation based on analysis constants, while also reflecting differences between the algorithms.',
        'The results depended on both the method and the problem. They do not isolate the contribution of analysis constants from that of algorithm design.')
    source=source.replace("The other five methods also use the confidence radius to decide when to split a cell, so changing $C$ changes their partitions.",
        "For Zooming, the confidence radius also determines which points are covered and when a new arm is activated. For HCT, PCT, POO, and StoSOO, it affects partition refinement. Changing the coefficient therefore changes more than the selection bonus for these methods.")
    marker=r'\subsection{Statistics and comparisons across observation models}'
    if r'\label{par:zooming-implementation}' not in source:
        source=source.replace(marker,marker+'\n'+r'\input{zooming_implementation_en.tex}'+'\n')
    source=source.replace('The confidence radii have the form $\\sigma\\sqrt{2\\beta/N}$, with $\\sigma$ calibrated to the observation model\'s sub-Gaussian parameter.',
        'The confidence radii use a sub-Gaussian bound calibrated to the observation model; Zooming uses the phase-dependent radius specified above.')
    source=source.replace('The theoretical bound controls the $(1-\\delta)$ quantile of $R_T$',
        'The LiP-UCB high-probability bound controls the $(1-\\delta)$ quantile of $R_T$')
    (EN/'camera_en.tex').write_text(source)
    atomic_write_json(AUDIT/'updated_claims.json',{'zooming_tally':z,'lip_median_rank_distribution':rankdist,
        'gaussian_main_mean_winners':winners,
        'gaussian_zooming':{b:{'mean':float(np.mean(list(cells[b,'gaussian','Zooming'].values()))),
                            'sd':float(np.std(list(cells[b,'gaussian','Zooming'].values()),ddof=1))} for b in prod.SUITE}})
    print((AUDIT/'updated_claims.json').read_text())

if __name__=='__main__':main()
