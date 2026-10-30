# Tables tab:prod-suite, tab:prod-gaussian-absolute and tab:tuned.
# The original patches the pre-integration v3 source (audits/integration_20260930/main.before.tex)
# and writes a staged manuscript; this copy keeps that logic and then extracts the three tables.
# I/O changes: repo root from this file's location; scripts/ on sys.path; the staged manuscript
# and paper_summary.json -> reproduction/v3/out/ (the original overwrote
# results/exp03_06_20260930/paper_summary.json and audits/exp02_06_20260930/updated_main.tex);
# the two input asserts on completion.json / history_validation.json (not committed; 15.9 MB) are
# disabled; a final block writes out/tab_prod-suite.tex (the four sigma-known rows printed in v3,
# selected as in the 2026-09-30 restructure), out/tab_prod-gaussian-absolute.tex and out/tab_tuned.tex.
# Mirrors (byte-unchanged original): scripts/update_exp03_06_v3.py
# Changes vs. the original are limited to the I/O lines listed above; plotting/table code is unchanged.
"""Update only the v3 Japanese experimental text from verified audit results."""
from pathlib import Path
from types import SimpleNamespace
import ast,json,re
import numpy as np
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts'))
DEST=ROOT/'reproduction/v3/out';DEST.mkdir(parents=True,exist_ok=True)
OUT=ROOT/'results/exp03_06_20260930'
module=ast.parse((ROOT/'scripts/probe_calibration_production.py').read_text())
settings={}
for node in module.body:
    if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in {'SUITE','NOISES','CALIBRATED','TWO_D'}:
        settings[node.targets[0].id]=ast.literal_eval(node.value)
prod=SimpleNamespace(**settings)
from _stats import paired_ratio
from _persist import atomic_write_json
V3=ROOT/'paper/manuscript_revision/TMLR_revision_v3'
AUDIT=V3/'audits/exp02_06_20260930'
NAMES={'PCT':'GPO(HCT)'}

def replace_once(s,old,new):
    assert old in s,old[:100]
    return s.replace(old,new,1)


def technical(s):
    s=replace_once(s,'各手法には、それぞれの解析が定める定数を用いた。',r'各手法の信頼半径、分割、および最大化の設定を付録~\ref{app:experimental_implementation_details}に示す。HOOとHCTには原論文の定数を用い、両手法では全観測モデルに有効なsub-Gaussian上界\(1/2\)を使った。')
    old='''主実験では、各手法に、それ自身の解析が定める定数を用いた。
各信頼半径のノイズスケールには、表~\\ref{tab:observation_models}のsub-Gaussianパラメータ\\(\\sigma\\)を設定した。
各ベースラインは、それ自身の和集合上界の構造を保つ。
すなわち、信頼限界が何を被覆するか、および失敗確率をどのように分割するかは、各手法の解析に従う。'''
    new=r'''LiP-UCBとGridUCBには、表~\ref{tab:observation_models}のsub-Gaussianパラメータ\(\sigma\)と、それぞれの和集合上界による信頼半径を用いた。StoSOOとZoomingのノイズスケールの扱いは以下に示す。
HOOとHCT、およびHCTを用いるPOOとGPOには、原論文の定数を維持するため、全観測モデルに有効なsub-Gaussian上界\(\bar\sigma=1/2\)を用いた。これらの手法では、実際の\(\sigma\)が小さくても信頼半径を縮めない。
この選択は報酬の有界性を仮定するものではない。\(N\)回の観測の標本平均\(\widehat\mu_N\)について、\(\sigma\le1/2\)ならば
\[
 \Pr\{|\widehat\mu_N-\mu|>a\}
 \le 2\exp\!\left(-\frac{Na^2}{2\sigma^2}\right)
 \le 2\exp(-2Na^2),\qquad a>0
\]
となる。したがって、原論文の有界観測の証明で用いる濃度評価を、その定数を変えずに適用できる。適応的な照会についても、条件付きsub-Gaussian性から対応するマルチンゲールの評価が得られる。
本稿で測定する量は累積擬リグレットである。POO、GPO、StoSOOの単純リグレットの保証を、累積リグレットの保証として解釈するものではない。'''
    s=replace_once(s,old,new)
    s=replace_once(s,'同点の場合は、索引が最小の点を選ぶ。','浮動小数点で計算したスコアの最大値を選び、最大値が等しい点が複数ある場合だけ、索引が最小の点を選ぶ。近い値を同点にまとめる許容幅は設けない。')
    begin=s.index('HOOは、PyXABの\\texttt{T\\_HOO}')
    end=s.index('\\paragraph{GPO(HCT)',begin)
    s=s[:begin]+r'''HOOには、\citet{bubeck2011xarmed}のSection~4.3の打ち切り版を用いた。ノードの観測数を\(N\)とすると、信頼項は\(\sqrt{2\log T/N}\)である。固定された\(\log T\)は、この版の指定に従う。最大深さは
\[
 D_T=\left\lceil\frac{(\log T)/2-\log(1/\nu)}{\log(1/\rho)}\right\rceil
\]
とし、深さ\(D_T\)のノードは分割しない。信頼項の時刻が固定されているため、上界の更新を選択した経路に限定しても全木更新と同じ選択になる。

HCTには、\citet{azar2014hct}のHCT-iidの定数
\[
 c=\frac{2}{\sqrt{1-\rho}},\qquad
 c_1=\left(\frac{\rho}{3\nu}\right)^{1/8},\qquad \delta=0.05
\]
を用いた。学習器の局所時刻を\(t\)とし、\(t^+=2^{\lfloor\log_2t\rfloor+1}\)、\(\widetilde\delta(t^+)=\min\{1,c_1\delta/t^+\}\)とする。深さ\(h\)のノードの信頼項は\(c\sqrt{\log(1/\widetilde\delta(t^+))/N}\)、分割に必要な観測数は\(\lceil c^2\log(1/\widetilde\delta(t^+))\rho^{-2h}/\nu^2\rceil\)である。\(t^+\)が変わるときは、次の照会点を選ぶ前に全ノードの上界を更新する。POOとGPOの各HCTも、その学習器自身の\(\rho\)から\(c\)を計算し、局所時刻を使う。

PyXAB~0.3.0に基づく実装の監査では、HOOの打ち切りが1段深く、HCTの全木更新が照会点の選択後に行われていることを確認した。これらを上記の規則に直した。また、HCTの定数を単に\(\sqrt2\sigma\)へ置換する設定は原論文の指定と異なるため使用しない。修正版は別の実装IDで保存し、対象の主実験を再実行した。

StoSOOの信頼項には、\(\sigma\sqrt{2\log(Tk/\delta)/N}\)を用いた。これは、原論文の\([0,1]\)有界観測の半径に\(2\sigma\)を掛けたもので、sub-Gaussianの濃度評価によって同じ和集合上界が得られる。\(\delta=0.05\)、\(h_{\max}=100\)、\(k=\lceil T/(\log T)^3\rceil\)とした。\(k\)は分割前にノードを観測する回数の上限である。この設定は\citet{valko2013stoso}の一般パラメータに対するTheorem~1に対応し、特定の\(h_{\max}\)や\(\delta\)を指定する漸近的な系の設定とは区別する。

'''+s[end:]
    s=s.replace(r'基礎HCTの信頼半径の設定は本節に記載した $c=\sqrt2\sigma$、$\delta=0.05$を用いた。',r'基礎HCTの信頼半径には、各候補の $\rho_i$ に対する $c_i=2/\sqrt{1-\rho_i}$ と $\delta=0.05$を用いた。')
    # The calibration-direction experiment remains archived, not a main-suite comparison.
    s=s.replace('較正前との比較も両側に修正済みの同じスケジューラを用いた。','')
    s=s.replace(r'信頼項\(\sigma\sqrt{2\log T/N}\)',r'信頼項\(\sqrt{2\log T/N}\)；深さ\(D_T\)で打ち切り')
    s=s.replace(r'\(c=\sqrt2\sigma\)；\(\delta=0.05\)',r'\(c=2/\sqrt{1-\rho}\)；\(\delta=0.05\)')
    s=s.replace(r'\(c=\sqrt2\sigma\)、\(\delta=0.05\)のHCT',r'各候補の\(\rho\)から\(c=2/\sqrt{1-\rho}\)を定めるHCT（\(\delta=0.05\)）')
    s=replace_once(s,'それ以降は、\\(\\overline f_t\\)の格子上の最大化点が複数あるとき、その中から一様ランダムに選ぶ。',r'それ以降は、格子上の最大上界値との差が\(\eta=10^{-12}\)以内の点から一様ランダムに選ぶ。この浮動小数点の許容幅を含めた最大化誤差は\(L\rho(\mathcal G)+\eta\)以下であり、主実験の全35条件で\(L\rho(\mathcal G)+\eta\le\varepsilon_M/4\)を確認した。実行記録でも一様ランダムな同点処理が使われたことを照合した。')
    s=s.replace(r'粗い上界\(L(T-1)\rho(\mathcal G)\)',r'粗い上界\((T-1)\{L\rho(\mathcal G)+\eta\}\)')
    begin=s.index('この依存性のもとでは、LiP-UCBとHOOの和集合上界の違いだけで')
    end=s.index('\\subsection{詳細な結果}',begin)
    s=s[:begin]+r'''ただし、HOOとHCTは本節の\(\bar\sigma=1/2\)に基づく設定であり、実際の\(\sigma\)を用いるLiP-UCBとはノイズ上界の保守性も異なる。観測された性能差を、和集合上界の大きさだけによる差として説明することはできない。

'''+s[end:]
    marker='この設定は探索係数をそろえるものであり、定理で用いる信頼半径とは異なる。'
    s=replace_once(s,marker,marker+r'''
ここで\(t\)は観測済みの回数であり、\(t+1\)回目の照会に用いる上界を\(\beta_t=C\log(t+1)\)で計算する。GridUCBの総観測数と、LiP-UCBの観測後の更新時刻を、この規約でそろえた。
HOOでは\(\beta_t\)が増加するため、毎回、選択経路外も含む全ノードの信頼上界と、その子ノードから計算する上界を更新する。固定した\(\log T\)の場合の経路内だけの更新は用いない。修正後の実装について、係数の選択に用いる実行と、その係数の評価に用いる実行を両方やり直した。''')
    s=s.replace('すべての手法に、それぞれの解析に基づく定数を用いた。',r'各手法の設定は付録~\ref{app:experimental_implementation_details}に従う。')
    s=s.replace('各手法の解析に基づく定数を用いた35条件の比較。','主実験の設定を用いた35条件の比較。')
    s=s.replace('各手法には、それ自身の解析に基づく定数を用い、',r'各手法には付録~\ref{app:experimental_implementation_details}の設定を用い、')
    return s


def main():
    # Disabled input asserts (files not committed):
    # assert json.loads((OUT/'completion.json').read_text())['complete']
    # assert json.loads((OUT/'history_validation.json').read_text())['all_valid']
    s=technical((V3/'audits/integration_20260930/main.before.tex').read_text())
    rows=json.loads((OUT/'prod_e1.json').read_text());cells={}
    for _,m,b,n,seed,r in rows:cells.setdefault((b,n,m),{})[seed]=r
    methods=[x[0] for x in prod.CALIBRATED];report={};ranks=[]
    for m in methods[1:]:
        tally={'win':0,'loss':0,'unresolved':0};qs=[]
        for b in prod.SUITE:
            for n in prod.NOISES:
                q=paired_ratio([cells[b,n,'LiP-UCB'][i] for i in range(40)],[cells[b,n,m][i] for i in range(40)],'median')
                qs.append(q['ratio']);tally['win' if q['hi']<1 else 'loss' if q['lo']>1 else 'unresolved']+=1
        report[m]={'tally':tally,'range':[min(qs),max(qs)]}
        line=f"{NAMES.get(m,m)} & {tally['win']} & {tally['loss']} & {tally['unresolved']} & {min(qs):.3f}--{max(qs):.3f} "+r'\\'
        s=re.sub(r'^'+re.escape(NAMES.get(m,m))+r' & \d+ & \d+ & \d+ & .*$',lambda _:line,s,flags=re.M)
    for b in prod.SUITE:
        for n in prod.NOISES:
            med=[np.median(list(cells[b,n,m].values())) for m in methods];ranks.append(1+sum(x<med[0] for x in med[1:]))
        a=[np.array([cells[b,'gaussian',m][i] for i in range(40)]) for m in methods];best=int(np.argmin([v.mean() for v in a]));vals=[]
        for i,v in enumerate(a):
            val=f'{v.mean():.1f} '+r'\pm '+f'{v.std(ddof=1):.1f}'
            if i==best:val=r'\boldsymbol{'+val+'}'
            vals.append('$'+val+'$')
        prefix=r'\texttt{'+b.replace('_',r'\_')+'}'
        s=re.sub(r'^'+re.escape(prefix)+r' & .*\\pm.*$',lambda _:prefix+' & '+' & '.join(vals)+r' \\[4pt]',s,count=1,flags=re.M)
    begin=s.index('LiP-UCBは、StoSOOに35条件すべてで勝ち');end=s.index('これらの結果は、この問題',begin)
    text=''
    for m in methods[1:]:
        t=report[m]['tally'];text+=f"{NAMES.get(m,m)}に対するLiP-UCBの勝・負・未決は、それぞれ{t['win']}・{t['loss']}・{t['unresolved']}条件だった。\n"
    text+=f'9手法の中でのLiP-UCBのリグレット中央値の順位は{min(ranks)}位から{max(ranks)}位にわたり、1位となったのは{ranks.count(1)}条件だった。\n'
    s=s[:begin]+text+s[end:]
    mainbenches=['triangle_peak08','sine_peak08','single_peak_2d_mid','ridge_2d']
    allbetter=[NAMES.get(m,m) for m in methods[1:] if all(np.mean(list(cells[b,'gaussian','LiP-UCB'].values()))<np.mean(list(cells[b,'gaussian',m].values())) for b in mainbenches)]
    begin=s.index('四つすべての問題で、LiP-UCBの平均リグレット');end=s.index('35通りの組合せ全体でも',begin)
    s=s[:begin]+('四つすべての問題で、LiP-UCBの平均リグレットは、'+ '、'.join(allbetter)+'より小さかった。\n' if allbetter else '平均リグレットの大小関係は、比較手法と問題によって異なった。\n')+s[end:]
    tuned={};selectors=json.loads((OUT/'s1_selection.json').read_text());ev=json.loads((OUT/'three_eval.json').read_text());sel2=json.loads((OUT/'prod_e4_selection.json').read_text());ev2=json.loads((OUT/'prod_e4.json').read_text())
    for b in ['triangle_1d','sine_1d','single_peak_2d_mid']:
        groups={}
        for m in ['LiP-UCB','GridUCB','HOO']:
            if b==prod.TWO_D:
                label='GridUCB matched' if m=='GridUCB' else m;c=sel2[label]['coefficient'];vals=sorted((r[4],r[5]) for r in ev2 if r[1]==f'{label}@{c}')
            else:
                c=selectors[f'{b}|{m}'];vals=sorted((r[4],r[5]) for r in ev if r[0]=='tuned' and r[1]==m and r[2]==c and r[3]==b)
            assert len(vals)==400
            groups[m]={'c':c,'seed':[v[0] for v in vals],'values':np.array([v[1] for v in vals])}
        assert groups['LiP-UCB']['seed']==groups['GridUCB']['seed']==groups['HOO']['seed']
        tuned[b]={'groups':{m:{'c':g['c'],'mean':float(g['values'].mean()),'median':float(np.median(g['values'])),'q1':float(np.percentile(g['values'],25)),'q3':float(np.percentile(g['values'],75)),'p95':float(np.percentile(g['values'],95))} for m,g in groups.items()},'ratios':{m:{stat:paired_ratio(groups['LiP-UCB']['values'],groups[m]['values'],stat) for stat in ['median','p95']} for m in ['GridUCB','HOO']}}
    begin=s.index('\\multicolumn{5}{l}{\\texttt{triangle\\_1d}}',s.index('\\label{tab:tuned}'));end=s.index('\\bottomrule',begin)
    lines=[]
    for b,info in tuned.items():
        lines.append(r'\multicolumn{5}{l}{\texttt{'+b.replace('_',r'\_')+r'}} \\')
        gs=info['groups'];mins={v:min(g[v] for g in gs.values()) for v in ['mean','median','p95']}
        for m,g in gs.items():
            f=lambda k:r'\textbf{'+f'{g[k]:.1f}'+'}' if g[k]==mins[k] else f'{g[k]:.1f}'
            lines.append(r'\quad '+m+f" & ${g['c']:g}$ & "+f('mean')+' & '+f('median')+f" [{g['q1']:.1f}, {g['q3']:.1f}] & "+f('p95')+r' \\')
        lines.append(r'\addlinespace')
        for m,qs in info['ratios'].items():
            def band(q):return f"{q['ratio']:.2f}"+(r'\,$^\ast$' if q['excludes_one'] else '')+f" [{q['lo']:.2f}, {q['hi']:.2f}]"
            lines.append(r'\quad \emph{LiP-UCB / '+m+r'} & & & '+band(qs['median'])+' & '+band(qs['p95'])+r' \\')
        lines.append(r'\midrule')
    s=s[:begin]+'\n'.join(lines[:-1])+'\n'+s[end:]
    begin=s.index('次に、各手法をそれぞれの\\(C^\\star\\)');end=s.index('\\begin{figure}',begin)
    desc=r'次に、各手法をそれぞれの\(C^\star\)で実行し、\(n=400\)回の評価用の実行で比較した（表~\ref{tab:tuned}）。'+'\n'
    for b in ['triangle_1d','sine_1d']:
        desc+=r'\texttt{'+b.replace('_',r'\_')+'}では、'
        desc+='、'.join(m+f"に対するLiP-UCBの中央値の比は\\({q['median']['ratio']:.2f}\\)、\\(p_{{95}}\\)の比は\\({q['p95']['ratio']:.2f}\\)" for m,q in tuned[b]['ratios'].items())+'だった。\n'
    desc+='これらは同じ問題と係数における評価用累積リグレットの分布の比較であり、中央値についての大小関係が上側の分位点でも成り立つとは限らない。\n\n'
    s=s[:begin]+desc+s[end:]
    # Update the common-C example from its own 40 evaluation runs.
    ratio=lambda c:np.median([r[5] for r in ev if r[0]=='matched' and r[1]=='LiP-UCB' and r[2]==c and r[3]=='triangle_1d'])/np.median([r[5] for r in ev if r[0]=='matched' and r[1]=='GridUCB' and r[2]==c and r[3]=='triangle_1d'])
    s=s.replace(r'\(C=0.002\)で\(3.47\)、\(C=1\)で\(0.71\)',f'\\(C=0.002\\)で\\({ratio(.002):.2f}\\)、\\(C=1\\)で\\({ratio(1.):.2f}\\)')
    begin=s.index('GridUCBに対するLiP-UCBの累積リグレット中央値の比は',s.index('\\paragraph{2次元の問題}'));end=s.index('\\begin{table}',begin)
    desc=''
    for m,qs in tuned[prod.TWO_D]['ratios'].items():
        for stat,kind in [('median','中央値'),('p95',r'\(p_{95}\)')]:
            q=qs[stat];desc+=f"{m}に対するLiP-UCBの{kind}の比は\\({q['ratio']:.2f}\\)で、95\\%信頼区間は\\([{q['lo']:.2f},{q['hi']:.2f}]\\)だった。"
            desc+=('区間は1を含まなかった。' if q['excludes_one'] else '区間が1を含むため、この比較では差を検出しなかった。')+'\n'
    s=s[:begin]+desc+'\n'+s[end:]
    (DEST/'updated_main.tex').write_text(s)
    atomic_write_json(DEST/'paper_summary.json',{'e1':report,'ranks':[int(r) for r in ranks],'tuned':tuned,'main_all_better':allbetter})
    print('Wrote staged manuscript and verified-data summary')
def extract_tables():
    """Added: cut the three v3 tables out of the staged manuscript."""
    s=(DEST/'updated_main.tex').read_text()
    def block(label):
        i=s.index('\\label{'+label+'}');j=min(x for x in [s.find('\\end{table}',i),s.find('\\end{sidewaystable}',i)] if x>0)
        return s[i:j]
    keep=['GridUCB coarse','GridUCB matched','Zooming','StoSOO']
    rows={l.split(' & ')[0]:l for l in block('tab:prod-suite').splitlines() if ' & ' in l}
    (DEST/'tab_prod-suite.tex').write_text('\n'.join(rows[k] for k in keep)+'\n')
    (DEST/'tab_prod-gaussian-absolute.tex').write_text('\n'.join(l for l in block('tab:prod-gaussian-absolute').splitlines() if '\\pm' in l and l.startswith('\\texttt'))+'\n')
    (DEST/'tab_tuned.tex').write_text(block('tab:tuned'))
    print('wrote', DEST/'tab_prod-suite.tex', DEST/'tab_prod-gaussian-absolute.tex', DEST/'tab_tuned.tex')
if __name__=='__main__':
    main();extract_tables()
