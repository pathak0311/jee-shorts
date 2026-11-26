"""Reads a JSON array of mathtext strings on stdin; prints [{latex, error}] for ones
matplotlib can't parse. Run inside the `manim` env (it has matplotlib)."""

import json
import sys

from matplotlib.mathtext import MathTextParser

parser = MathTextParser("path")
errors = []
for tex in json.load(sys.stdin):
    try:
        parser.parse(f"${tex}$")
    except Exception as e:  # noqa: BLE001 - report any parse failure back to the model
        errors.append({"latex": tex, "error": str(e).splitlines()[-1][:200]})
print(json.dumps(errors))
