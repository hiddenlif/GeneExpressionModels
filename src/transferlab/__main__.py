import argparse
from pathlib import Path

from .analysis import run
from .data import fetch

parser = argparse.ArgumentParser(
    description="Reproduce public-cohort model transport analysis"
)
parser.add_argument("command", choices=["fetch", "run"])
parser.add_argument("--root", type=Path, default=Path("."))
parser.add_argument("--output", type=Path, default=Path("artifacts/run"))
args = parser.parse_args()
if args.command == "fetch":
    fetch(args.root)
else:
    run(args.root, args.output)
