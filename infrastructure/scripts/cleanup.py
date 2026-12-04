"""Run when workers are stopped, never during active scans."""

import argparse, shutil, time
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--workspace", default="/data")
p.add_argument("--older-than-hours", type=int, default=24)
p.add_argument("--workers-stopped", action="store_true", required=True)
args = p.parse_args()
for item in Path(args.workspace).iterdir():
    if (
        item.is_dir()
        and item.name.startswith(("scan-", "fix-", "patch-"))
        and time.time() - item.stat().st_mtime > args.older_than_hours * 3600
    ):
        shutil.rmtree(item)
