"""Verify the intermediate pack, apply R4 and compare the result with the release."""

import argparse
import json
from pathlib import Path

from pmx import MODELS
from r4 import check, clavicle, fit
from verify import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="49-file pre-fit pack")
    parser.add_argument("--output", type=Path, default=Path("rebuilt-models"))
    parser.add_argument("--reports", type=Path, default=Path("rebuilt-qa"))
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Measure an existing output without regenerating it",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O to enable geometric assertions")
    src, dst, qa = args.source.resolve(), args.output.resolve(), args.reports.resolve()
    if dst == src or src in dst.parents or dst in src.parents:
        parser.error("Use separate input and output trees")
    if not args.check_only and dst.exists():
        parser.error("Choose an unused output directory")
    if qa.exists() or src in qa.parents or dst in qa.parents or qa == dst:
        parser.error("Choose a fresh reports directory outside the input and output")
    verify(src, baseline=True)
    if not args.check_only:
        dst.mkdir(parents=True, exist_ok=False)
        for who in MODELS.values():
            print(who, fit.build(who, src, dst), "vertices")
    verify(dst, r4=True)
    structure = {who: check.check(who, src, dst) for who in MODELS.values()}
    heights = {who: clavicle.measure(who, dst) for who in MODELS.values()}
    qa.mkdir(parents=True, exist_ok=False)
    for name, data in [("structure", structure), ("clavicle", heights)]:
        (qa / (name + ".json")).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print("PASS  surface, seams, UVs, alternate state, rig and clavicle alignment")


if __name__ == "__main__":
    main()
