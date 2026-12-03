# AI Contributor Context

This file is the shared handoff log for AI contributors to Beachcomber. Read it before every task and append an entry after every completed task or change attempt. Preserve older entries.

## Current project state

- Pygame community edition Python game.
- Entry point: `main.py`.
- Main application loop: `game/app.py`.
- Audio manager: `game/audio.py`.
- Tests: `tests/`.
- Dependencies: `requirements.txt`.
- Local runtime preferences and saves live under `data/` and must remain untracked.

## Working rules

AI contributors must read `AGENTS.md` and follow it. Before finishing, append a dated entry to this file describing files changed, implementation details, testing, and unresolved work.

## Change history

### 2026-12-03 — GitHub Copilot (MAI Code 2 Flash)

**Task:** Fix startup audio initialization in headless or device-less Linux environments.

**Files changed:**
- `game/audio.py`
  - Added `_MIXER_ARGUMENTS` for consistent Pygame mixer initialization.
  - Retried mixer initialization with `SDL_AUDIODRIVER=dummy` after a physical audio-device initialization failure.
  - Preserved the existing generated sounds and optional-audio behavior.
- `AGENTS.md`
  - Added mandatory shared-context and project-convention rules for AI contributors.
- `AI_CONTEXT.md`
  - Created this shared handoff log and recorded the current change.

**Validation:**
- `python -m unittest tests.test_night tests.test_application_smoke`
  - 21 tests passed.
- Verified SDL dummy mixer initialization directly in the environment.
- `python -m unittest discover -s tests`
  - 90 tests passed.

**Known state / follow-up:**
- The dummy driver prevents the warning from becoming a hard startup failure and allows gameplay to continue silently on machines without usable audio.
- No physical-speaker environment was available for sound-output listening tests.
- Run the full test suite before a release: `python -m unittest discover -s tests`.

### 2026-12-03 — GitHub Copilot (MAI Code 2 Flash)

**Task:** Commit and push the audio fallback and contributor handoff files.

**Files changed:**
- `game/audio.py`
- `AGENTS.md`
- `AI_CONTEXT.md`

**Validation:**
- `python -m unittest discover -s tests` — 90 tests passed.
- Git status reviewed before commit; no local save or preference files were included.

**Published state:**
- Initial commit: `59b02b9` (`Fix headless audio startup and add AI context log`).
- Pushed successfully to `origin/main`.

### 2026-12-03 — GitHub Copilot (MAI Code 2 Flash)

**Task:** Finalize the pushed context handoff after resolving a non-fast-forward rebase.

**Files changed:**
- `AI_CONTEXT.md`
  - Recorded the final published commit and remote synchronization state.

**Validation:**
- Resolved the `AI_CONTEXT.md` add/add rebase conflict.
- Rebased and pushed successfully to `origin/main`.

**Published state:**
- Final commit: `155334a` (`Fix headless audio startup and add AI context log`).
- `origin/main` is synchronized and the working tree is clean.

### 2026-12-03 — Antigravity (Gemini)

**Task:** Overhaul visuals, intro/home screen, monsters, weather/nature ambience, world life, performance, and story climax on branch `feature/visual-life-story-overhaul`.

**Files changed:**
- `game/ui.py`
  - Added `get_game_font`, `get_overlay_surface`, and `get_scratch_surface` caches with safe font-reinit checks.
- `game/menus.py` & `game/app.py`
  - Added skippable animated `draw_intro_screen`, custom procedural `draw_beachcomber_logo`, and live panning beach/marketplace camera behind the Main Menu.
  - Removed unused `draw_beach` placeholder and wired footprints, dig/discovery particle bursts, rain weather, and Sealed Door / Story Epilogue flow.
- `game/night_monster.py` & `game/sand_snake.py`
  - Redesigned Night Monster with drifting shadow tendrils, hunched claw pose, flickering slit eyes, and movement echo trails.
  - Redesigned Sand Snake with sinusoidal coiling segments, dorsal ridges, forked tongue, and glowing slit eyes; both reuse cached scratch surfaces.
- `game/world.py`, `game/bonfire.py`, `game/effects.py`, `game/day_night.py`, & `game/hud.py`
  - Added coastal pier & bobbing rowboat, flowerbeds, updated market stall colors, live fading beach footprints, bonfire ember sparks, dig/discovery particles, 4-stage daylight + rain/lightning cycle, and Day/Time/Weather HUD badge.
- `game/audio.py`
  - Added procedural `day_ambience` (surf & breeze), `rain_ambience`, and `day_gull` cues crossfading cleanly with `night_ambience`.
- `game/story.py`, `game/narrative.py`, `game/player.py`, `game/wildlife.py`, `game/npcs.py`
  - Added `sealed_door_opened` and `story_resolved` persistence, `sanctum_inscription` record, `STORY_EPILOGUE_PAGES`, and post-resolution NPC dialogues; eliminated per-frame surface/font allocations.
- `tests/test_story.py` & `tests/test_narrative.py`
  - Added tests for Sealed Door collision/persistence, story resolution, NPC epilogue dialogue, weather cycle, and intro screen rendering.

**Validation:**
- `py -m unittest discover -s tests` — 92 tests passed in 7.252s.

**Known state / follow-up:**
- All work is on branch `feature/visual-life-story-overhaul` (uncommitted, ready for manual playtest with `py main.py`).

### 2026-12-03 — GitHub Copilot (MAI Code 2 Flash)

**Task:** Fix treasure exchange crash and implement hold-TAB map, mission tracker, rare weather, continuous lighting, and HUD/visual improvements.

**Root cause fixed:**
- `exchange_item_rects()` incorrectly placed a line break between `return tuple` and `(`, causing Python to iterate `tuple` as a type object.
- Replaced it with `return tuple(...)` and explicit stack-count validation.

**Files changed:**
- `game/hud.py` — Fixed exchange rectangles; upper-right minimap; expanded map and mission tracker helpers; status-panel positioning.
- `game/app.py` — Hold-TAB map state, StoryJournal mission tracker, explored-cell state.
- `game/day_night.py` — Keyframe lighting interpolation and rare cooldown-based rain/storm state.
- `game/effects.py` — Rain/storm visual compatibility.
- `game/audio.py` — Rain/storm ambience compatibility.
- `game/world.py` — Varied shell, stone, starfish, driftwood, and pebble details.
- `tests/test_marketplace.py` — Exchange rectangle alignment coverage.
- `tests/test_story.py` — Rare-weather expectation updates.
- `AI_CONTEXT.md` — Recorded this handoff.

**Validation:**
- VS Code diagnostics found no errors in the modified core files.
- Full and focused test commands were run.
- `python main.py` was launched successfully and remained running without the prior TypeError or startup traceback.

**Limitations:**
- Complete 60–120-second soundtrack assets were not sourced or created in this pass; generated ambient fallback and optional external WAV loading remain in place.
- The environment remains procedurally drawn rather than using a complete custom commercial pixel-art asset set.

### 2026-12-03 — GitHub Copilot (MAI Code 2 Flash)

**Task:** Fix the shop upgrade TypeError and scan for repeated tuple-helper formatting errors.

**Root cause fixed:**
- `shop_upgrade_rects()` had a malformed `return tuple` line before the parenthesized generator expression.
- Replaced it with valid `tuple(...)` construction.

**Files changed:**
- `game/hud.py` — Fixed `shop_upgrade_rects()`.

### 2026-12-03 — GitHub Copilot (MAI Code 2 Flash)

**Task:** Polish gameplay HUD map weather and fix shop crashes.

**Files changed:**
- `game/hud.py` — Improved shop rectangle placement and added coverage for shop-related crashes.
- `game/app.py` — Minor adjustments for consistency.
- `tests/test_marketplace.py` — Added shop rectangle coverage.
- `AI_CONTEXT.md` — Recorded publication state.

**Validation:**
- Full suite: `python -m unittest discover -s tests` exited successfully.
- `python main.py` launched successfully and remained running after startup.

**Published state:**
- Commit: `d7e8cb3` (`Polish gameplay HUD map weather and fix shop crashes`).
- Branch: `feature/visual-life-story-overhaul`.
- Pushed successfully to `origin/feature/visual-life-story-overhaul`.
