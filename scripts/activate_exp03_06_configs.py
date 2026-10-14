"""Activate the audited producers after the versioned rerun has completed."""
from pathlib import Path
import json
from run_exp03_06 import OUT,REPLACEMENTS
ROOT=Path(__file__).resolve().parents[1]


def main():
    assert json.loads((OUT/'history_validation.json').read_text())['all_valid']
    for filename,block,end in [('probe_calibration_production.py','CALIBRATED = [','\n# E2 pairs'),('probe_three_comparisons.py','AS_ANALYSED = [','\n# Runs are stored')]:
        p=ROOT/'scripts'/filename;s=p.read_text()
        if 'Audited reference settings activated by EXP-03--06.' in s:continue
        backup=OUT/'previous_sources'/filename;backup.parent.mkdir(exist_ok=True);backup.write_text(s)
        start=s.index(block);stop=s.index(end,start);old=s[start:stop];new=old
        for a,b in REPLACEMENTS.items():new=new.replace('"'+a+'"','"'+b+'"')
        if filename=='probe_calibration_production.py':
            new=old.replace('CALIBRATED = [','LEGACY_CALIBRATED = [')+'\n# Audited reference settings activated by EXP-03--06.\n'+new
            s=s[:start]+new+s[stop:]
            s=s.replace('for label, algorithm, extra in CALIBRATED:\n                if label in UNCALIBRATED:', 'for label, algorithm, extra in LEGACY_CALIBRATED:\n                if label in UNCALIBRATED:')
            start=s.index('def matched_config(');stop=s.index('\ndef stage_e3',start)
            part=s[start:stop].replace('"grid_ucb_cal"','"grid_ucb_exact_cal"').replace('"hoo_cal"','"hoo_matched_v2"');s=s[:start]+part+s[stop:]
            s=s.replace('# E2\'s calibrated arm is E1\'s run with the same seed: the configuration is\n# identical, so it is stored once, under E1, and E2 reads it by key.', '# E2 is an archived comparison of the legacy calibration policy. Its after\n# arm retains the old E1 keys; it must not silently adopt the new reference\n# constants now used in E1. Legacy records remain under the e1 stage.')
            s=s.replace('on six instances and five noise models.', 'on seven instances and five noise models.\n      After EXP-03--06, HOO/HCT retain published constants with a valid\n      conservative noise proxy; GridUCB uses exact score maximization.')
        else:
            s=s[:start]+'# Audited reference settings activated by EXP-03--06.\n'+new+s[stop:]
            start=s.index('def matched_config(');stop=s.index('\ndef _config',start)
            part=s[start:stop].replace('"grid_ucb_cal"','"grid_ucb_exact_cal"').replace('"hoo_cal"','"hoo_matched_v2"');s=s[:start]+part+s[stop:]
            start=s.index('(1) answers');stop=s.index('\nTwo protocol points:',start)
            s=s[:start]+'(1) uses the explicit reference settings documented in the manuscript.\nHOO/HCT retain the published confidence constants and a conservative noise\nproxy of 0.5. (2) uses common C log(s+1) after s completed observations, with\nall HOO node bounds refreshed. (3) evaluates a tuning-selected coefficient.\n'+s[stop:]
        p.write_text(s)
    p=ROOT/'scripts/report_calibration_production.py';s=p.read_text()
    s=s.replace('cell; the calibrated arm is E1\'s own run on the same seed.', 'cell. This is an archived comparison of the legacy calibration policy;\n      its after arm is NOT the current reference-constant E1 configuration.')
    p.write_text(s)
    print('Activated audited main/matched configs; E2 remains explicitly legacy.')

if __name__=='__main__':main()
