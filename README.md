# jee-shorts

Automated JEE chemistry/physics YouTube Shorts. One question in, one 1080x1920 video (about 50 s) out, uploaded to YouTube automatically (set `SHORTS_AUTO_UPLOAD=0` to put a Telegram review gate back).

```
question bank ─► storyboard (LLM, schema-validated) ─► assets (RDKit molecules, TTS, Manim) ─► Remotion render
                                                                                                    │
                                          YouTube upload (public) ──► Telegram notification ◄────────┘
```

The model never writes video code. It emits a typed storyboard (hook, question, solution scenes, answer, CTA), validated by `pipeline/schema.py`; each scene type maps to one React component. The question and answer key come from the bank, so the explanation is anchored to the official answer.

## Layout

- `pipeline/` - Python orchestration
  - `bank.py` - question bank and per-question status
  - `storyboard_gen.py` - question → storyboard via an OpenClaw agent, with validation retries
  - `chem_assets.py`, `speech.py`, `tts.py`, `manim_render.py` - molecule SVGs, narration with word timings (edge-tts), physics/maths clips
  - `build.py` - assets + Remotion render
  - `daily.py` - one automated run (cron entry point)
  - `notify.py`, `review.py`, `youtube.py` - Telegram messages, manual approve/reject/retry, YouTube upload
  - `backlog.py` - drips already-rendered videos to YouTube a few per run
- `src/` - Remotion composition (`JeeShort.tsx`) and one component per scene type in `src/scenes/`
- `manim_scenes/` - Manim templates for physics and maths scenes
- `openclaw-plugin/` - OpenClaw plugin that handles the Approve / Reject / Regenerate buttons
- `storyboards/` - two worked examples used as few-shot prompts
- `bank/questions.sample.jsonl` - three sample questions showing the bank format
- `PIPELINE_PLAN.md` - design notes

## Setup

```bash
npm ci
python3 -m venv venv && venv/bin/pip install -r requirements.txt
```

Manim is optional and runs from its own micromamba env (see `pipeline/manim_render.py`).

Bring your own question bank as `bank/questions.jsonl` (format in `bank/questions.sample.jsonl`; `python -m pipeline.bank import-jeebench <dataset.json>` imports [JEEBench](https://github.com/dair-iitd/jeebench), MIT). The full bank is not included in this repo.

## Run

```bash
venv/bin/python -m pipeline.daily                  # next question → out/pending/
venv/bin/python -m pipeline.daily --qid <qid>      # a specific one
venv/bin/python -m pipeline.backlog --limit 3       # upload rendered-but-unpublished videos
venv/bin/python -m pipeline.review list|approve|reject|retry   # manual flow when SHORTS_AUTO_UPLOAD=0
bash scripts/run_daily.sh                          # cron entry (logs to logs/)
```

Configuration is by environment variable and local files, nothing is committed:

- `SHORTS_TELEGRAM_TARGET` - chat id for notifications (skipped if unset)
- `SHORTS_AUTO_UPLOAD` - `1` (default) uploads straight after render; `0` waits for manual approval
- `SHORTS_BACKLOG_PER_RUN` - how many backlog videos to upload per run (default 3)
- `SHORTS_YT_PRIVACY` - `public` (default), `unlisted` or `private`
- `SHORTS_OWNER_ID` - Telegram user id allowed to press the review buttons (set in the OpenClaw gateway environment)
- `~/.config/jee-shorts/client_secret.json` - YouTube OAuth client; run `python -m pipeline.youtube auth-url` then `auth-finish` once (works headless)

On a Raspberry Pi, render with `--concurrency=1 --chromium-options="--disable-dev-shm-usage"`.

## License

MIT, see `LICENSE`. Sample questions in `bank/questions.sample.jsonl` come from JEEBench (MIT).
