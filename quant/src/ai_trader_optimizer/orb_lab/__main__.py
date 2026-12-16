"""Command line of the ORB Lab: `run <hypothesis.json>` or `judge <dataset> [--out FILE]`."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .lab import judge, run


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("hypothesis", type=Path)
    r.add_argument("--workers", type=int, default=4)
    j = sub.add_parser("judge")
    j.add_argument("dataset")
    j.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.cmd == "run":
        print(f"{run(a.hypothesis, a.workers)} essais mesurés")
        return 0
    report = judge(a.dataset)
    if a.out:
        a.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
