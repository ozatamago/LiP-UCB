"""Promote verified audit records without deleting legacy runs or indexes."""
from pathlib import Path
import hashlib,json,shutil
from _persist import atomic_write_json
from run_exp03_06 import OUT,OLD


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    validation=json.loads((OUT/'history_validation.json').read_text())
    assert validation['all_valid']
    backups=OUT/'previous_indexes';backups.mkdir(exist_ok=True)
    copied=0
    for entry in validation['records'].values():
        if not entry['new']:continue
        source=Path(entry['record']);target=OLD/source.relative_to(OUT)
        target.parent.mkdir(parents=True,exist_ok=True)
        for src,dst in [(source,target),(source.with_suffix('.npz'),target.with_suffix('.npz'))]:
            if dst.exists():assert digest(src)==digest(dst),(src,dst)
            else:shutil.copy2(src,dst);copied+=1
    mappings={f:OLD/f for f in ['prod_e1.json','prod_e3.json','prod_e4.json','prod_e4_selection.json']}
    mappings.update({f:OLD/'s1'/f for f in ['three_tuning.json','three_eval.json']})
    mappings['s1_selection.json']=OLD/'s1'/'three_selection.json'
    ledger=[]
    for name,target in mappings.items():
        backup=backups/target.relative_to(OLD);backup.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and not backup.exists():shutil.copy2(target,backup)
        atomic_write_json(target,json.loads((OUT/name).read_text()))
        ledger.append({'source':str(OUT/name),'target':str(target),'sha256':digest(target),'previous':str(backup)})
    atomic_write_json(OUT/'promotion.json',{'promoted':True,'copied_files':copied,'indexes':ledger,'legacy_e2_preserved':True})
    print('Promoted',len(ledger),'indexes;',copied,'new files; legacy records retained.')

if __name__=='__main__':main()
