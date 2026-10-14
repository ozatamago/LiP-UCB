"""Durable storage for revision experiments.

Raw outputs for Major Issues 4.1-4.3 were once written to a session
scratchpad under /private/tmp, which macOS purged; only the aggregated LaTeX
tables survived.  Everything written through this module lives under the
repository's ``results/`` tree instead, and is written so a run can be
audited on its own:

  runs/<experiment>/<id>.json   the run's key, full config, benchmark, the
                                algorithm parameters read back off the
                                constructed object, the global NumPy seed,
                                final regrets and any diagnostic payload
  runs/<experiment>/<id>.npz    the history: every point queried and every
                                observed reward, from which every regret
                                series can be recomputed exactly
  provenance/<stamp>.json       per launch: argv, git commit and dirty paths,
                                interpreter and library versions, SHA-256 of
                                every source file
  provenance/<stamp>.tar.gz     per launch: a snapshot of src/ and scripts/

A per-round CSV costs about 1.15 MB at T = 1e4; the compressed history is
about 90 KB, which is what makes keeping every history affordable at all on
this disk.

A run counts as done only when its record parses AND its stored key equals
the key being asked for AND its history exists.  A file merely being present
is not enough: that is how a stale result gets silently reused.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import sys
import tarfile
import time
from pathlib import Path
from typing import Any, Iterator

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

REVISION = ROOT / "results" / "revision_2026_09_26"
MIN_FREE_BYTES = 3 * 1024**3


def _canonical(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def run_id(key: dict[str, Any]) -> str:
    return hashlib.sha1(_canonical(key).encode()).hexdigest()[:20]


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def atomic_write_json(path: Path, obj: Any) -> None:
    _atomic_write_bytes(path, json.dumps(obj, indent=1, sort_keys=True,
                                         default=str).encode())


def check_disk(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    free = shutil.disk_usage(path).free
    if free < MIN_FREE_BYTES:
        raise RuntimeError(
            f"only {free / 1024**3:.1f} GiB free under {path}; refusing to "
            f"write more run histories")


class Store:
    """One experiment's run directory."""

    def __init__(self, root: Path, experiment: str) -> None:
        self.dir = Path(root) / "runs" / experiment
        self.dir.mkdir(parents=True, exist_ok=True)

    def paths(self, key: dict[str, Any]) -> tuple[Path, Path]:
        rid = run_id(key)
        return self.dir / f"{rid}.json", self.dir / f"{rid}.npz"

    def load(self, key: dict[str, Any]) -> dict[str, Any] | None:
        record_path, history_path = self.paths(key)
        if not (record_path.exists() and history_path.exists()):
            return None
        try:
            record = json.loads(record_path.read_text())
        except (OSError, json.JSONDecodeError):
            return None
        if _canonical(record.get("key")) != _canonical(key):
            return None
        return record

    def save(self, key: dict[str, Any], result: dict[str, Any] | None = None,
             *, history: dict[str, np.ndarray] | None = None,
             extra: dict[str, Any] | None = None,
             summary: dict[str, Any] | None = None) -> dict[str, Any]:
        """Write the history first and the record last, so a record never
        points at a history that was not written."""
        check_disk(self.dir)
        record_path, history_path = self.paths(key)
        if history is None:
            h = result["history"]
            history = {"x": np.asarray(h["x"], dtype=np.float64),
                       "reward": np.asarray(h["reward"], dtype=np.float64)}
        buf = io.BytesIO()
        np.savez_compressed(buf, **history)
        _atomic_write_bytes(history_path, buf.getvalue())
        record: dict[str, Any] = {"key": key, "written_utc": _utc()}
        if result is not None:
            record.update(config=result["config"],
                          benchmark=result["benchmark"],
                          algorithm=result.get("algorithm"),
                          global_numpy_seed=result.get("global_numpy_seed"),
                          summary={k: v for k, v in result["summary"].items()
                                   if k in ("final_cumulative_regret",
                                            "final_simple_regret",
                                            "best_true_value", "best_x")})
        if summary is not None:
            record.setdefault("summary", {}).update(summary)
        if extra is not None:
            record["extra"] = extra
        atomic_write_json(record_path, record)
        return record

    def records(self) -> Iterator[dict[str, Any]]:
        for path in sorted(self.dir.glob("*.json")):
            try:
                yield json.loads(path.read_text())
            except (OSError, json.JSONDecodeError):
                continue


def _utc() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def write_provenance(root: Path, label: str, extra: dict | None = None) -> Path:
    """Record exactly which source produced the runs of this launch."""
    from lipucb.experiment.runner import _environment_metadata

    root = Path(root)
    stamp = time.strftime("%Y%m%dT%H%M%S") + f"_{label}"
    hashes = {}
    for sub in ("src", "scripts"):
        for path in sorted((ROOT / sub).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            hashes[str(path.relative_to(ROOT))] = hashlib.sha256(
                path.read_bytes()).hexdigest()
    prov = {"label": label, "argv": sys.argv, "started_utc": _utc(),
            "environment": _environment_metadata(),
            "source_sha256": hashes, "extra": extra or {}}
    out = root / "provenance"
    atomic_write_json(out / f"{stamp}.json", prov)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for sub in ("src", "scripts"):
            tar.add(ROOT / sub, arcname=sub,
                    filter=lambda ti: None if "__pycache__" in ti.name else ti)
    _atomic_write_bytes(out / f"{stamp}.tar.gz", buf.getvalue())
    return out / f"{stamp}.json"
