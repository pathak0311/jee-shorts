"""Question bank: bank/questions.jsonl (immutable imports) + bank/status.json (pipeline state).

Usage:
    venv/bin/python -m pipeline.bank import-jeebench path/to/dataset.json
    venv/bin/python -m pipeline.bank list [--status pending_review]
    venv/bin/python -m pipeline.bank next

Bank entry (one JSON object per line):
    {"qid": "jeeadv-2016-p1-20", "origin": "JEEBench (MIT)",
     "source": {"exam": "JEE Advanced", "year": 2016, "session": "Paper 1", "question_no": null},
     "type": "MCQ", "text": "... $\\LaTeX$ ...", "options": ["(A) ...", ...], "answer": "C",
     "image": null, "shorts_ok": true}
Hand-added entries may set "image" (path relative to bank/) instead of "text", and "source": null.
"""

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK_DIR = ROOT / "bank"
QUESTIONS = BANK_DIR / "questions.jsonl"
STATUS = BANK_DIR / "status.json"

# Picked in this order; single-answer formats explain best in under a minute.
TYPE_PRIORITY = ["MCQ", "Integer", "Numeric", "MCQ(multiple)"]
# Formats that don't fit a 60 s vertical video.
UNSUITABLE = re.compile(r"List-I|LIST-I|Column|figure|graph shown|plot shown|paragraph", re.I)
MAX_STEM_CHARS = 600
MAX_OPTIONS_CHARS = 400

OPTION_RE = re.compile(r"\n\s*\(([A-D])\)\s*(.*?)(?=\n\s*\([A-D]\)|\Z)", re.S)
DESC_RE = re.compile(r"JEE Adv (\d{4}) Paper (\d)")


def load_bank() -> list[dict]:
    if not QUESTIONS.exists():
        return []
    return [json.loads(line) for line in QUESTIONS.read_text().splitlines() if line.strip()]


def load_status() -> dict:
    return json.loads(STATUS.read_text()) if STATUS.exists() else {}


def set_status(qid: str, status: str, **extra) -> None:
    all_status = load_status()
    entry = all_status.get(qid, {})
    entry.update(extra, status=status, updated=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    all_status[qid] = entry
    STATUS.write_text(json.dumps(all_status, indent=2, ensure_ascii=False))


def _parse_jeebench(item: dict) -> dict:
    year, paper = DESC_RE.match(item["description"]).groups()
    text = item["question"].strip()
    options = []
    if item["type"].startswith("MCQ"):
        first = re.search(r"\n\s*\(A\)", text)
        stem = text[: first.start()].strip() if first else text
        options = [f"({k}) {v.strip()}" for k, v in OPTION_RE.findall(text[first.start():] if first else "")]
        text = stem
    shorts_ok = (
        not UNSUITABLE.search(text)
        and len(text) <= MAX_STEM_CHARS
        and sum(len(o) for o in options) <= MAX_OPTIONS_CHARS
        and (not item["type"].startswith("MCQ") or len(options) == 4)
    )
    return {
        "qid": f"jeeadv-{year}-p{paper}-{item['index']}",
        "origin": "JEEBench (MIT)",
        "source": {"exam": "JEE Advanced", "year": int(year), "session": f"Paper {paper}", "question_no": None},
        "type": item["type"],
        "text": text,
        "options": options,
        "answer": item["gold"],
        "image": None,
        "shorts_ok": shorts_ok,
    }


def import_jeebench(dataset: Path) -> None:
    items = [i for i in json.loads(dataset.read_text()) if i["subject"] == "chem"]
    existing = {q["qid"] for q in load_bank()}
    new = [q for q in map(_parse_jeebench, items) if q["qid"] not in existing]
    BANK_DIR.mkdir(exist_ok=True)
    with QUESTIONS.open("a") as f:
        for q in new:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    print(f"[bank] imported {len(new)} chemistry questions ({sum(q['shorts_ok'] for q in new)} Shorts-suitable)")


def next_question() -> dict | None:
    """Highest-priority suitable question that the pipeline hasn't touched yet."""
    status = load_status()
    candidates = [q for q in load_bank() if q["shorts_ok"] and q["qid"] not in status]
    candidates.sort(
        key=lambda q: (
            TYPE_PRIORITY.index(q["type"]) if q["type"] in TYPE_PRIORITY else 99,
            -(q["source"] or {}).get("year", 0),
        )
    )
    return candidates[0] if candidates else None


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    imp = sub.add_parser("import-jeebench")
    imp.add_argument("dataset", type=Path)
    lst = sub.add_parser("list")
    lst.add_argument("--status")
    sub.add_parser("next")
    args = ap.parse_args()

    if args.cmd == "import-jeebench":
        import_jeebench(args.dataset)
    elif args.cmd == "list":
        status = load_status()
        for q in load_bank():
            st = status.get(q["qid"], {}).get("status", "new")
            if args.status and st != args.status:
                continue
            print(f"{q['qid']:28} {q['type']:14} {st:15} {'' if q['shorts_ok'] else '(skip)'}")
    elif args.cmd == "next":
        print(json.dumps(next_question(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
