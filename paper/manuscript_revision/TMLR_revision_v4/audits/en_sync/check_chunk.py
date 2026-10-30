"""Structural check of an English chunk against the Japanese source lines.

usage: python3 check_chunk.py JA_TEX START END EN_CHUNK
START/END are 1-indexed inclusive line numbers in JA_TEX.
Checks, line by line:
  * same number of lines;
  * lines without Japanese characters must be byte-identical;
  * inline math ($...$, \(...\)), \ref/\eqref/\label/\cite* keys and \begin/\end environments
    must agree as multisets (order differences are reported as notes);
  * no Japanese characters left in English.
"""
import re, sys, collections

JP = re.compile(r'[\u3000-\u303f\u3040-\u30ff\u4e00-\u9fff\uff00-\uffef]')
MATH = re.compile(r'(?<!\\)\$(?:[^$\\]|\\.)+?(?<!\\)\$|\\\((?:.|\n)+?\\\)')
KEYS = re.compile(r'\\(ref|eqref|label|cite[tp]?|citealp|citeauthor|citeyear)\*?(?:\[[^\]]*\])*\{([^}]*)\}')
ENV = re.compile(r'\\(begin|end)\{([^}]*)\}')

def feats(line):
    math = MATH.findall(line)
    keys = [f'{k}:{v}' for k, v in KEYS.findall(line)]
    envs = [f'{a}:{b}' for a, b in ENV.findall(line)]
    return math, keys, envs

ja_path, s, e, en_path = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
ja = open(ja_path, encoding='utf-8').read().split('\n')[s-1:e]
en_text = open(en_path, encoding='utf-8').read()
if en_text.endswith('\n'):
    en_text = en_text[:-1]
en = en_text.split('\n')
problems = notes = 0
if len(ja) != len(en):
    print(f'LINE COUNT: ja={len(ja)} en={len(en)}')
    problems += 1
for i, (j, g) in enumerate(zip(ja, en)):
    n = s + i
    if JP.search(g):
        print(f'[{n}] JAPANESE LEFT: {g[:120]}'); problems += 1
    if not JP.search(j):
        if j != g:
            print(f'[{n}] NON-JAPANESE LINE CHANGED\n  ja: {j[:160]}\n  en: {g[:160]}'); problems += 1
        continue
    for name, a, b in zip(('math', 'keys', 'envs'), feats(j), feats(g)):
        ca, cb = collections.Counter(a), collections.Counter(b)
        if ca != cb:
            print(f'[{n}] {name} DIFFER\n  only ja: {list((ca-cb).elements())}\n  only en: {list((cb-ca).elements())}')
            problems += 1
        elif a != b:
            print(f'[{n}] note: {name} order differs'); notes += 1
print(f'== {problems} problems, {notes} order notes')
