"""Review gate for rendered Shorts.

Usage:
    venv/bin/python -m pipeline.review list
    venv/bin/python -m pipeline.review approve <qid>      # also uploads to YouTube when configured
    venv/bin/python -m pipeline.review reject <qid> --reason "wrong mechanism"
    venv/bin/python -m pipeline.review retry <qid>     # forget status so the next run regenerates it
"""

import argparse
import json
import shutil
from pathlib import Path

from . import youtube
from .bank import load_status, set_status, STATUS

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out"


def _move(qid: str, to: str) -> str:
    dest = OUT / to
    dest.mkdir(parents=True, exist_ok=True)
    for ext in (".mp4", ".md"):
        src = OUT / "pending" / f"{qid}{ext}"
        if src.exists():
            shutil.move(src, dest / src.name)
    return str((dest / f"{qid}.mp4").relative_to(ROOT))


def publish(qid: str) -> str:
    """Move a pending video to out/approved, upload it to YouTube, mark it uploaded. Returns the URL.

    Raises on upload failure (status stays 'approved' with upload_error; retry with pipeline.youtube upload).
    """
    set_status(qid, "approved", video=_move(qid, "approved"))
    try:
        url = youtube.upload(qid)
    except Exception as e:
        set_status(qid, "approved", upload_error=str(e)[:300])
        raise
    set_status(qid, "uploaded", youtube=url)
    return url


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    for name in ("approve", "reject", "retry"):
        p = sub.add_parser(name)
        p.add_argument("qid")
        if name == "reject":
            p.add_argument("--reason", required=True)
    args = ap.parse_args()

    status = load_status()
    if args.cmd == "list":
        for qid, s in status.items():
            print(f"{qid:32} {s['status']:15} {s.get('video', s.get('error', ''))}")
        return
    if args.qid not in status:
        raise SystemExit(f"{args.qid} has no pipeline status")
    if args.cmd == "approve":
        if status[args.qid]["status"] in ("approved", "uploaded"):
            raise SystemExit(f"{args.qid} is already {status[args.qid]['status']}")
        set_status(args.qid, "approved", video=_move(args.qid, "approved"))
        if not youtube.configured():
            print("[review] YouTube not configured; video kept in out/approved (run `pipeline.youtube auth`)")
        else:
            try:
                url = youtube.upload(args.qid)
            except Exception as e:  # keep the approval; upload can be retried with pipeline.youtube upload
                set_status(args.qid, "approved", upload_error=str(e)[:300])
                raise SystemExit(f"[review] approved, but YouTube upload failed: {e}")
            set_status(args.qid, "uploaded", youtube=url)
            print(f"[review] uploaded: {url}")
    elif args.cmd == "reject":
        set_status(args.qid, "rejected", reason=args.reason, video=_move(args.qid, "rejected"))
    elif args.cmd == "retry":
        status.pop(args.qid)
        STATUS.write_text(json.dumps(status, indent=2, ensure_ascii=False))
    print(f"[review] {args.qid}: {args.cmd} done")


if __name__ == "__main__":
    main()
