"""Promote complete, audited PCT runs while preserving every other row."""
from __future__ import annotations
import hashlib
import json
import shutil
from pathlib import Path
import probe_calibration_production as prod
import probe_three_comparisons as s1
from _persist import Store, atomic_write_json
from rerun_gpo_hct import OUT, specs


def replace_rows(path, replacement, is_target):
    old = json.loads(path.read_text())
    new_by_key = {tuple(row[:5]):row for row in replacement}
    targets = [row for row in old if is_target(row)]
    assert set(new_by_key) == {tuple(row[:5]) for row in targets}
    new = [new_by_key[tuple(row[:5])] if is_target(row) else row for row in old]
    assert [r for r in new if not is_target(r)] == [r for r in old if not is_target(r)]
    atomic_write_json(path,new)
    return {'rows':len(new),'replaced':len(targets),'other_rows_unchanged':True}


def main():
    complete=json.loads((OUT/'completion.json').read_text())
    assert complete['complete'] and complete['expected_runs']==2880
    assert json.loads((OUT/'history_validation.json').read_text())['runs']==2880
    checks=[]
    for stage, algorithm in [('e1','gpo_hct_cal'),('e2_before','gpo_hct_geocal')]:
        checks += [(stage,prod.run_key(spec)) for spec in specs(stage,algorithm)]
    jobs=[('as_analysed','PCT',None,b,s1.EVAL_BASE+i,{'algorithm':'gpo_hct_cal'})
          for b in s1.BENCHMARKS for i in range(s1.EVAL_SEEDS)]
    checks += [('s1',s1.run_key(spec)) for spec in jobs]
    for stage,key in checks:
        source=Store(OUT,stage); target=Store(prod.OUT,stage)
        assert source.load(key) is not None
        for src,dst in zip(source.paths(key),target.paths(key)):
            if dst.exists():
                assert hashlib.sha256(src.read_bytes()).digest()==hashlib.sha256(dst.read_bytes()).digest()
            else:
                shutil.copy2(src,dst)
    e1=json.loads((OUT/'gpo_hct_e1.json').read_text())
    before=json.loads((OUT/'gpo_hct_e2_before.json').read_text())
    after=[['e2_after']+row[1:] for row in e1]
    backup = OUT / 'previous_indexes'
    backup.mkdir(exist_ok=True)
    for path in [prod.OUT/'prod_e1.json', prod.OUT/'prod_e2.json', s1.OUT/'three_eval.json']:
        target = backup/path.name
        if not target.exists(): shutil.copy2(path,target)
    report={
        'e1':replace_rows(prod.OUT/'prod_e1.json',e1,lambda r:r[1]=='PCT'),
        'e2':replace_rows(prod.OUT/'prod_e2.json',before+after,lambda r:r[1]=='PCT'),
        's1':replace_rows(s1.OUT/'three_eval.json',json.loads((OUT/'gpo_hct_s1.json').read_text()),
                          lambda r:r[0]=='as_analysed' and r[1]=='PCT')}
    for filename in ['probe_calibration_production.py','probe_three_comparisons.py']:
        path=prod.ROOT/'scripts'/filename
        source=path.read_text().replace('"pct_cal"','"gpo_hct_cal"')
        if filename=='probe_calibration_production.py':
            source=source.replace('"pct_geocal"','"gpo_hct_geocal"')
        path.write_text(source)
    atomic_write_json(OUT/'integration.json',report)
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
