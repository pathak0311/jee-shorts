"""Upload previously rendered Shorts that are still waiting in out/pending.

Drips a few per run so a fresh channel isn't flooded and the YouTube API quota
(about 6 uploads/day on the default 10,000 units) is respected.

Usage:
    venv/bin/python -m pipeline.backlog [--limit 3] [--dry-run]
"""

import argparse
import os

from . import youtube
from .bank import load_status
from .notify import send_published
from .review import publish

DEFAULT_LIMIT = int(os.environ.get("SHORTS_BACKLOG_PER_RUN", "3"))


def run(limit: int = DEFAULT_LIMIT, dry_run: bool = False) -> int:
    if not youtube.configured():
        print("[backlog] YouTube not configured; skipping")
        return 0
    st = load_status()
    # pending_review = rendered backlog; approved + upload_error = a previous upload that failed
    todo = sorted(
        (q for q, s in st.items()
         if s["status"] == "pending_review" or (s["status"] == "approved" and s.get("upload_error"))),
        key=lambda q: st[q]["updated"],
    )
    print(f"[backlog] {len(todo)} waiting; uploading up to {limit}")
    done = 0
    for qid in todo[:limit]:
        if dry_run:
            print(f"[backlog] would upload {qid}")
            continue
        try:
            url = publish(qid)
        except Exception as e:
            print(f"[backlog] {qid} failed: {e}")
            if "quota" in str(e).lower() or "uploadLimitExceeded" in str(e):
                break  # no point trying the rest today
            continue
        done += 1
        print(f"[backlog] {qid} -> {url}")
        try:
            send_published(qid, url)
        except Exception as e:
            print(f"[backlog] telegram notify failed: {e}")
    return done


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    run(a.limit, a.dry_run)
