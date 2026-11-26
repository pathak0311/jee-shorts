# JEE Chemistry Shorts — Pipeline Plan

Goal: one JEE chemistry question in, one 1080×1920 YouTube Short (≤60 s) out.
Format: **Hook → Question (pause & try) → Step-by-step solution with native chemistry visuals → Answer reveal → CTA.**

This builds on `shorts-poc/` (already proves RDKit → SVG, edge-tts → SRT, Remotion render on this Pi)
and borrows the orchestration pattern from `rapbattle-reel/` (`settings.yaml`, per-run dirs, logs, cron).

---

## 1. Architecture

```
questions/inbox/*.json|png
        │
 [1] ingest ──► question.json (text, options, image, topic, answer key)
        │
 [2] solve + storyboard (OpenClaw agent / Claude) ──► storyboard.json (typed scenes)
        │
 [3] validate (RDKit parse, answer == key, durations, schema) ──► fail → needs_review/
        │
 [4] assets: RDKit SVG + atom coords JSON, KaTeX/mhchem, per-scene TTS + word timings
        │
 [5] Remotion render (calculateMetadata sets durations from audio) ──► short.mp4
        │
 [6] review gate (you approve) ──► [7] upload to YouTube as private/scheduled
```

Python orchestrates (like `rapbattle-reel/src/pipeline.py`); Remotion only renders from props.

## 2. The key artifact: `storyboard.json`

The LLM never writes video code — it emits a typed scene list. Each scene type maps to one
React component. This is what makes "draw chemistry natively" reliable.

```json
{
  "id": "jee-adv-2023-p1-q5",
  "hook": "90% of JEE aspirants get this wrong",
  "question": { "text": "...", "options": ["A ...", "B ..."], "image": "question.png" },
  "answer": "A",
  "scenes": [
    { "type": "question", "narration": "Pause and try this one.", "countdown": 5 },
    { "type": "molecule", "smiles": "CC(=C)C=C", "label": "Isoprene unit",
      "highlight_atoms": [1, 2], "narration": "Natural rubber is polyisoprene..." },
    { "type": "reaction", "reactants": ["CC(=CCC)C"], "reagents": "O3, Zn/H2O",
      "products": ["CC(=O)CCC=O"], "narration": "Ozonolysis cleaves each C=C..." },
    { "type": "mechanism", "smiles": "CC(=O)CCC=O",
      "arrows": [{ "from": "bond:3-4", "to": "atom:6" }], "narration": "The enolate attacks..." },
    { "type": "equation", "latex": "\\ce{2NO2 <=> N2O4}\\quad K_p = \\frac{p_{N_2O_4}}{p_{NO_2}^2}",
      "narration": "..." },
    { "type": "plot", "kind": "energy_profile|titration|arrhenius", "data": {...}, "narration": "..." },
    { "type": "answer", "option": "A", "narration": "So the answer is option A." },
    { "type": "cta", "narration": "Follow for a JEE question every day." }
  ]
}
```

Scene types to support, in priority order (covers most JEE chem):

| Scene | Used for | Tech |
|---|---|---|
| `question` | Question card + options + countdown | Remotion text / `<Img>` |
| `molecule` | Organic structures, highlighted atoms/groups | RDKit → SVG + atom/bond coords JSON |
| `reaction` | A + B → C with reagents over arrow | RDKit `ReactionFromSmarts` or 3 molecule SVGs laid out in React |
| `mechanism` | Curly arrows between atoms/bonds | Coords JSON + animated SVG bezier in React |
| `equation` | Physical chem numericals, balanced equations | KaTeX + `mhchem` (`\ce{}`), revealed line by line |
| `plot` | Energy profiles, titration curves, Arrhenius, phase diagrams | SVG drawn in React (animated path), no matplotlib |
| `table` / `periodic` | Inorganic trends, periodic table highlight | React component |
| `answer`, `cta` | Reveal + subscribe | Remotion |

Later: `orbital` (MO / crystal field splitting diagrams as React templates), `3d` (`@remotion/three` for VSEPR shapes).

## 3. Stage details

**[1] Ingest.** Start with a hand-curated JSON bank (question text, options, answer key, year/paper)
— don't OCR at first. If you only have images, have the agent transcribe once into the bank and you
spot-check. Keep the official answer key: it's the ground truth for [3].

**[2] Solve + storyboard.** Reuse `call_openclaw_extraction()` from `main.py`, but:
- prompt with the scene schema above + 2 worked examples (few-shot), require JSON only;
- target 110–140 words of narration total (≈45–55 s at edge-tts pace);
- one idea per scene, ≤25 words narration per scene.

**[3] Validate (the part that keeps you from posting wrong chemistry).**
- `Chem.MolFromSmiles` must succeed for every SMILES; canonicalise.
- LLM answer must equal the answer key → else `needs_review/`.
- Optional second pass: a separate agent call re-solves blind and must agree.
- JSON schema check (pydantic) + total duration ≤ 58 s.

**[4] Assets.**
- RDKit `MolDraw2DSVG` per molecule (already in POC). Also dump `mol.GetConformer()` 2D coords
  and bond list to JSON, so React can draw bonds stroke-by-stroke, glow highlighted atoms and anchor
  mechanism arrows. Use a dark palette (`opts.setAtomPalette`, white bonds).
- **TTS per scene**, not one file: `edge_tts` → `scene_03.mp3` + word boundaries. Scene duration =
  audio length + 0.3 s padding. Convert word boundaries to Remotion `Caption[]` JSON (not SRT).
- Voice: try `en-IN-PrabhatNeural` / `en-IN-NeerjaNeural` — Indian English fits the JEE audience.

**[5] Render.** One `JeeShort` composition that maps `scenes[]` → `<Series>` of components.
- `calculateMetadata` reads scene durations from props → total `durationInFrames`
  (fixes the POC's hard-coded `8 * fps`).
- Captions: `@remotion/captions` `createTikTokStyleCaptions` for word-highlighted captions.
  Load caption JSON via props (or `delayRender`/`continueRender`) — the POC fetches in a bare
  `useEffect`, so early frames can render with no captions.
- Layout zones from POC (hook 15% / content 60% / captions 25%) are good; keep content clear of
  the Shorts UI on the right edge and bottom ~250 px.
- Pi: 4 cores / 7.7 GB → `--concurrency=2`; ~1,700 frames should take a few minutes. Fine for 1/day.
- Background music: low-volume royalty-free bed (YouTube Audio Library), ducked under voice.

**[6] Review gate.** Render to `output/pending/`, send yourself the MP4 + storyboard (Telegram/
OpenClaw message). Approve → moves to `output/approved/`. Keep this until accuracy is proven over
~30 videos; wrong chemistry kills an edu channel.

**[7] Publish.** YouTube Data API v3 `videos.insert`, `privacyStatus: private` + `publishAt`,
title `#JEE #Chemistry …`, description with the full solution text. OAuth token stored like the
other creds. Daily cron, same as `rapbattle-reel/scripts/run_daily.py`.

## 4. Proposed layout

```
jee-chem-shorts/            (evolve shorts-poc into this)
  config/settings.yaml      voice, fps, palette, cadence, paths
  bank/questions.jsonl      curated questions + answer keys
  pipeline/
    ingest.py  storyboard.py  validate.py  chem_assets.py  tts.py  render.py  publish.py
    schema.py               pydantic models for storyboard
  remotion/
    src/Root.tsx            JeeShort + calculateMetadata
    src/scenes/             Question, Molecule, Reaction, Mechanism, Equation, Plot, Answer, Cta
    src/lib/                MoleculeSvg (coords → animated bonds), CurlyArrow, Captions
  runs/<date>_<id>/         storyboard.json, svgs, audio, props.json, short.mp4
  logs/
```

## 5. Milestones

1. **M1 – Data-driven POC** ✅ done 2026-10-24. Storyboard schema (`pipeline/schema.py`), per-scene
   edge-tts + word captions, `calculateMetadata`, `<Series>` of question/molecule/reaction/equation/
   answer/cta scenes. Example: `storyboards/diazo-coupling-dimethylanilines.json` (the question in
   `public/question.png` is diazo coupling, not ozonolysis as the old cached script claimed).

   ```bash
   venv/bin/python -m pipeline.build storyboards/<id>.json           # assets + props + render -> out/<id>.mp4
   venv/bin/python -m pipeline.build storyboards/<id>.json --no-render
   npm run dev                                                        # Studio; paste props.json as input props
   ```
   Highlight tip: `highlight_smarts` entries with atom maps (`[NX3]c1cc[cH:1]cc1`) highlight only
   the mapped atoms.
2. **M2 – Native chemistry animation** ✅ done 2026-10-24. `pipeline/chem_assets.py` exports RDKit
   2D coords + Kekulé bonds + highlights + lone pairs as JSON; `src/components/MoleculeView.tsx`
   draws bonds in BFS order, ring double bonds inside the ring, element-coloured labels, pulsing
   highlights, lone-pair dots (`"lone_pairs": true`). Storyboards take an optional
   `"source": {"exam": "JEE Main", "year": 2024, "session": "27 Jan, Shift 1"}` shown as a header pill.
   - **Manim** (skills installed: `manim-composer`, `manimce-best-practices`): use it for scenes
     React can't do well (3D VSEPR/orbitals, energy-profile curves, MO diagrams) by rendering a clip
     and embedding it with `<OffthreadVideo>` as a `manim` scene type. Needs
     `sudo apt install libcairo2-dev libpango1.0-dev ffmpeg` (+ `texlive-latex-extra` for MathTex).
3. **M3 – Automation** ✅ done 2026-10-24.
   - **Bank** (`pipeline/bank.py`): `bank/questions.jsonl` seeded with JEEBench (IIT Delhi, MIT):
     156 JEE Advanced 2016–2023 chemistry questions with paper + answer key (102 Shorts-suitable),
     plus hand-added entries (`image` + `source: null`). State lives in `bank/status.json`.
   - **Generator** (`pipeline/storyboard_gen.py`): OpenClaw agent `main` in a fresh session per
     question; gets the answer key; output must pass the pydantic schema and a KaTeX render check
     (`scripts/check_tex.cjs`), else errors go back to the model (3 attempts).
     Model: agent default, or `SHORTS_LLM_MODEL` / `--model microsoft-foundry/gpt-5`.
   - **Daily** (`pipeline/daily.py`, cron 06:30 via `scripts/run_daily.sh`, logs in `logs/`):
     next question → storyboard → render to `out/pending/<qid>.mp4` + `<qid>.md` review note.
   - **Review** (`pipeline/review.py`): `list`, `approve`, `reject --reason`, `retry`.
   - Supports MCQ, MCQ(multiple), Integer, Numeric; text questions render with inline KaTeX.
   - **Speech vs captions** (`pipeline/speech.py`): narration markup `{Λₘ°|lambda m nought}` (display|spoken)
     plus a lexicon (Ka, pH, vs, NMe2…). TTS speaks the spoken form; captions show the display form,
     aligned to the TTS word timings, and caption pages never cross scenes.
   - **Manim scenes** (`manim_scenes/`, `pipeline/manim_render.py`): `"type": "manim"` + `template` +
     `params` + `cues` (narration words that trigger each step). Templates: `weak_electrolyte`,
     `linear_plot`. Runs in a micromamba env (`~/.local/share/mamba/envs/manim`, no sudo); math via
     matplotlib mathtext, so no LaTeX install. Add templates to `manim_scenes/templates.py` and
     `MANIM_TEMPLATES` in `pipeline/schema.py`, and describe them in the generator prompt.
   - **Telegram review** (`pipeline/notify.py`): each daily run sends the video + script to the owner's
     Telegram with inline buttons ✅ Approve / ❌ Reject / 🔁 Regenerate (callback values
     `shorts:<action>:<id>`). Presses are handled by the OpenClaw plugin in `openclaw-plugin/`
     (Telegram interactive handler, namespace `shorts`), which runs `pipeline.review` / `run_daily.sh`
     directly, with no LLM involved. Install once: `openclaw plugins install --link ./openclaw-plugin`.
     The skill `~/.openclaw/workspace/skills/jee-shorts-review/` handles typed follow-ups
     ("reason <id> <text>", "pending shorts", "new short").
   - **YouTube** (`pipeline/youtube.py`): `approve` uploads (privacy `SHORTS_YT_PRIVACY`, default public,
     category Education). One-time OAuth: client JSON at `~/.config/jee-shorts/client_secret.json`, then
     `pipeline.youtube auth` over `ssh -L 8765:localhost:8765`.
4. **M4 – Mechanisms & plots**: curly-arrow scene, energy-profile/titration plots.
5. **M5 – Publish**: YouTube upload, scheduling, metadata templates.

## 6. Things to fix / decide

- `ffmpeg`/`ffprobe` aren't on the system; Remotion ships its own, but the Python side needs
  `sudo apt install ffmpeg` for audio duration/mixing (or use `mutagen` to read MP3 length).
- Question source & copyright: JEE PYQs are widely reused, but don't copy coaching-institute
  solution images — regenerate everything (the pipeline already does).
- Remotion license: free for individuals / companies ≤3 people; check `licensing` if that changes.
- Remotion skills: linked into `~/.claude/skills/` (`remotion-best-practices`, `-markup`,
  `-captions`, `-create`, …) so Claude Code sessions pick them up.
