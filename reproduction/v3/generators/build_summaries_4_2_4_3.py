# NEEDS RAW DATA: rebuilds results/revision_2026_09_26/summary_4_2.json and summary_4_3.json from the
# raw run stores results/revision_2026_09_26/runs/{ablation_4_2,oracle_4_3}/ (json records).
# Mirrors (byte-unchanged originals): scripts/report_revision_42.py and scripts/report_revision_43.py,
# whose main() is called unchanged; the only change is the module-level SUMMARY path, redirected to
# reproduction/v3/out/raw_rebuild/ (the originals overwrite the committed summaries in place).
# Reports whether each rebuilt file is identical (bytes and parsed JSON) to the committed one.
import sys, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'reproduction/v3/out/raw_rebuild'; OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / 'scripts'))
import report_revision_42 as r42
import report_revision_43 as r43
for mod, name in [(r42, 'summary_4_2.json'), (r43, 'summary_4_3.json')]:
    mod.SUMMARY = OUT / name
    sys.argv = [mod.__file__]
    mod.main()
    new, old = OUT / name, ROOT / 'results/revision_2026_09_26' / name
    print(name, 'bytes identical:', new.read_bytes() == old.read_bytes(),
          '| JSON equal:', json.loads(new.read_text()) == json.loads(old.read_text()))
