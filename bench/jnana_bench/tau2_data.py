"""tau2 reads a small data tree (its English language pack) at run time, and a `pip install`
of tau2 from git does not ship it. This fetches just that folder from the PINNED commit into
`bench/tau2_data` (about 700 KB; the full tau2 data directory is 880 MB and not needed).

    python -m jnana_bench.tau2_data
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import jnana_bench

TAU2_REPO = "https://github.com/sierra-research/tau2-bench"
NEEDED = "data/tau2/multilingual/en"


def data_dir() -> Path:
    return Path(os.environ["TAU2_DATA_DIR"])


def present() -> bool:
    return (data_dir() / "tau2" / "multilingual" / "en" / "pack.yaml").is_file()


def ensure() -> None:
    """Fetch the language pack if it is missing. Raises RuntimeError with the reason if it cannot."""
    if present():
        return
    commit = jnana_bench.TAU2_COMMIT
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "tau2"
        steps = [
            ["git", "init", "-q", str(work)],
            ["git", "-C", str(work), "remote", "add", "origin", TAU2_REPO],
            ["git", "-C", str(work), "config", "core.sparseCheckout", "true"],
            ["git", "-C", str(work), "sparse-checkout", "set", NEEDED],
            ["git", "-C", str(work), "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", commit],
            ["git", "-C", str(work), "checkout", "-q", "FETCH_HEAD"],
        ]
        for step in steps:
            done = subprocess.run(step, capture_output=True, text=True)
            if done.returncode != 0:
                raise RuntimeError(f"could not fetch tau2 data ({' '.join(step[:4])}): {done.stderr.strip()[:300]}")
        source = work / NEEDED
        if not (source / "pack.yaml").is_file():
            raise RuntimeError(f"{NEEDED}/pack.yaml missing at tau2 commit {commit}")
        target = data_dir() / "tau2" / "multilingual" / "en"
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, target, dirs_exist_ok=True)


if __name__ == "__main__":
    try:
        ensure()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
    print(f"tau2 data ready in {data_dir()}")
