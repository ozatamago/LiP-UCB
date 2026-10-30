import sys
ja=open('japanese_source_step88.tex',encoding='utf-8').read().split('\n')
s,e,f=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
t=open(f,encoding='utf-8').read()
if t.endswith('\n'): t=t[:-1]
en=t.split('\n')
for i in range(e-s+1):
    j=ja[s-1+i]; g=en[i] if i<len(en) else '<<MISSING>>'
    if j==g: print(f'{s+i}= {j}')
    else: print(f'{s+i}J {j}\n{s+i}E {g}')
