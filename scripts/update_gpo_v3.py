"""Integrate verified GPO runs into a v3-only result overlay and manuscript."""
from pathlib import Path
import json, re, shutil, hashlib
import numpy as np
import probe_calibration_production as prod
from _persist import atomic_write_json
from _stats import paired_ratio
from rerun_gpo_hct import OUT
ROOT=prod.ROOT
V3=ROOT/'paper/manuscript_revision/TMLR_revision_v3'
AUDIT=V3/'audits/pct_gpo_20260930'


def overlay():
    assert json.loads((OUT/'completion.json').read_text())['complete']
    assert json.loads((OUT/'history_validation.json').read_text())['runs']==2880
    report={}
    for target,filename in [('prod_e1.json','gpo_hct_e1.json'),('prod_e2.json','gpo_hct_e2_before.json')]:
        original=json.loads((prod.OUT/target).read_text())
        updated=json.loads((OUT/filename).read_text())
        if target=='prod_e2.json':
            updated += [['e2_after']+r[1:] for r in json.loads((OUT/'gpo_hct_e1.json').read_text())]
        mapping={tuple(r[:5]):r for r in updated}
        assert {tuple(r[:5]) for r in original if r[1]=='PCT'}==set(mapping)
        rows=[mapping[tuple(r[:5])] if r[1]=='PCT' else r for r in original]
        assert [r for r in rows if r[1]!='PCT']==[r for r in original if r[1]!='PCT']
        atomic_write_json(OUT/target,rows)
        report[target]={'replaced':len(mapping),'other_rows_unchanged':True,
                        'original_sha256':hashlib.sha256((prod.OUT/target).read_bytes()).hexdigest()}
    atomic_write_json(OUT/'overlay_integration.json',report)


def update():
    rows=json.loads((OUT/'prod_e1.json').read_text())
    cells={}
    for _,m,b,n,seed,r in rows: cells.setdefault((b,n,m),{})[seed]=r
    methods=[x[0] for x in prod.CALIBRATED]
    tally=dict(win=0,loss=0,unresolved=0);ratios=[];cellstats={}
    for b in prod.SUITE:
        for n in prod.NOISES:
            a=[cells[b,n,'LiP-UCB'][i] for i in range(40)]
            c=[cells[b,n,'PCT'][i] for i in range(40)]
            q=paired_ratio(a,c,'median');ratios.append(q['ratio']);cellstats[b+'|'+n]=q
            tally['win' if q['excludes_one'] and q['ratio']<1 else 'loss' if q['excludes_one'] else 'unresolved']+=1
    ranks=[]
    for b in prod.SUITE:
        for n in prod.NOISES:
            med=[np.median(list(cells[b,n,m].values())) for m in methods]
            ranks.append(1+sum(bool(v<med[0]) for v in med[1:]))
    p=V3/'japanese_reference/main.tex';backup=AUDIT/'before_main.tex'
    if not backup.exists():
        shutil.copy2(p,backup)
        shutil.copy2(V3/'compiled_pdfs/LiP-UCB_japanese_reference.pdf',AUDIT/'before_main.pdf')
    s=backup.read_text()
    newline=f"GPO(HCT) & {tally['win']} & {tally['loss']} & {tally['unresolved']} & {min(ratios):.3f}--{max(ratios):.3f} "+r'\\'
    s=re.sub(r'^PCT & .*$',lambda _:newline,s,flags=re.M)
    for b in prod.SUITE:
        samples=[np.array([cells[b,'gaussian',m][i] for i in range(40)]) for m in methods]
        best=int(np.argmin([v.mean() for v in samples]));values=[]
        for i,v in enumerate(samples):
            value=f'{v.mean():.1f} '+r'\pm '+f'{v.std(ddof=1):.1f}'
            if i==best:value=r'\boldsymbol{'+value+'}'
            values.append('$'+value+'$')
        prefix=r'\texttt{'+b.replace('_',r'\_')+'}'
        line=prefix+' & '+' & '.join(values)+r' \\[4pt]'
        # Match only the nine-method absolute-regret rows.
        s=re.sub(r'^'+re.escape(prefix)+r' & .*\\pm.*$',lambda _:line,s,count=1,flags=re.M)
    s=s.replace('HOOと粗い格子のGridUCBに対しては、いずれも9勝26敗で負け越し、PCTに対しても12勝20敗で負け越した。',
      f"HOOと粗い格子のGridUCBに対しては、いずれも9勝26敗だった。GPO(HCT)に対しては{tally['win']}勝{tally['loss']}敗、未決{tally['unresolved']}だった。")
    s=re.sub(r'9手法の中でのLiP-UCBのリグレット中央値の順位は.*?条件だった。',
      f'9手法の中でのLiP-UCBのリグレット中央値の順位は{min(ranks)}位から{max(ranks)}位にわたり、1位となったのは{ranks.count(1)}条件だった。',s)
    s=s.replace('PCT','GPO(HCT)')
    para=r'''\paragraph{GPO(HCT)の実装と上流スケジューラの修正}
\label{par:gpo-implementation}
Shangら\citep{shang2019general_parallel_optimization}のPCTはPOO(HCT)を指し、同論文のAlgorithm~5のGPO(HCT)とは区別される。PyXAB~0.3.0の\texttt{PCT}クラスはGPOにHCTを渡す実装であるため、本稿ではこの比較手法をGPO(HCT)と表記する。
上流のGPOでは、\texttt{pull}内でフェーズを切り替えてカウンタを0に戻した直後に、\texttt{receive\_reward}がカウンタを1に進める。そのため、カウンタが0のときに行う次のHCTの生成が実行されない。また、最終フェーズでは学習・検証の報酬を処理する前に候補を選択する分岐があった。

この制御をリポジトリ内のスケジューラで置き換え、各フェーズの報酬を受け取った後にだけフェーズを切り替えるようにした。Algorithm~5に従い、$N=\lceil(D_{\max}/2)\log((T/2)/\log(T/2))\rceil$、$D_{\max}=\log2/\log(1/\rho_{\max})$ とし、各 $i=1,\ldots,N$ で $\rho_i=\rho_{\max}^{2N/(2i+1)}$ のHCTを新たに生成する。各HCTに $h=\lfloor T/(2N)\rfloor$ 回の学習予算を与え、学習中に照会した $h$ 点から一様に選んだ点を、続く $h$ 回の独立な観測で検証する。検証観測はHCTの学習には用いない。全候補の検証が終わった後、検証平均が最大の点を選ぶ（同点では候補順）。残る $T-2Nh$ 回もその点を照会し、すべての評価を累積リグレットに含める。本実験の $T=10^4$ と $\rho_{\max}=0.9$ では $N=21$、$h=238$、残りは4回である。基礎HCTの信頼半径の設定は表~\ref{tab:baseline-settings}に記載した値を用いた。

修正前の実装ではHCTが1個しか生成されなかったのに対し、修正版では21個すべてについて238回の学習と238回の検証が行われることを確認した。各フェーズの照会数、報酬の振り分け、最終フェーズの候補選択、総予算を回帰テストで検査した。旧実装の数値は使用せず、主実験の35条件それぞれ40試行を修正版で再実行して、表と軌跡図を再生成した。較正前との比較も両側に修正済みの同じスケジューラを用いた。

'''
    # The existing implementation table has a stable label checked below.
    # Use a local description rather than guessing a table label.
    para=para.replace(r'表~\ref{tab:baseline-settings}に記載した値',r'本節に記載した $c=\sqrt2\sigma$、$\delta=0.05$')
    pos=s.index('\\paragraph',s.index('POOとGPO(HCT)は')) if '\\paragraph' in s[s.index('POOとGPO(HCT)は'):] else s.index('\\subsection{統計的手法}')
    s=s[:pos]+para+s[pos:]
    s=s.replace('POO, GPO(HCT) & PyXAB 0.3.0 &',r'POO, GPO(HCT) & \shortstack{PyXAB 0.3.0\\GPO制御を修正} &')
    s=s.replace('POO, GPO(HCT) & '+r'\shortstack',r'\shortstack{POO\\GPO(HCT)} & \shortstack')
    s=s.replace('腕数をそろえたGridUCB、Zooming、HCT、POO、StoSOOの平均リグレットより小さかった。',
                '腕数をそろえたGridUCB、Zooming、HCT、POO、GPO(HCT)、StoSOOの平均リグレットより小さかった。')
    p.write_text(s)
    atomic_write_json(OUT/'paper_summary.json',{'gpo_tally':tally,'ratio_range':[min(ratios),max(ratios)],
        'ranks':ranks,'cells':cellstats,'display_name':'GPO(HCT)','legacy_internal_label':'PCT'})
    print(json.dumps({'gpo_tally':tally,'ranks':{i:ranks.count(i) for i in sorted(set(ranks))}},indent=2))

if __name__=='__main__':
    overlay();update()
