"""Locate the original fold review and read the two target tables."""
from pathlib import Path
import os, csv


def locate():
    if "FOLD_REVIEW" in os.environ:
        return Path(os.environ["FOLD_REVIEW"])
    for p in Path(__file__).resolve().parents:
        rev = p / "reviews" / "2026-12-19-dr4-fold-review"
        if (rev / "host-stars.csv").is_file():
            return rev
    raise FileNotFoundError(
        "Set FOLD_REVIEW to the path of the 2026-12-19-dr4-fold-review directory"
    )


REV = locate()
targets = [
    r
    for f in ("host-stars", "ground-survey")
    for r in csv.DictReader((REV / f"{f}.csv").open(encoding="utf8"))
]
assert len(targets) == len(set(x["tic"] for x in targets)) == 920
