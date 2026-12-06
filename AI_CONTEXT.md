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

### 2026-12-06 — GitHub Copilot (GPT-6 Luna)

**Task:** Add the Phase 1 centralized input manager foundation.

**Files changed:**
- `game/input_manager.py` — Added logical gameplay actions, keyboard bindings, held/pressed/released action state, movement vectors, mouse state tracking, and reset support.
- `game/app.py` — Routed movement and existing gameplay action keys through `InputManager`; retained existing menu navigation and mouse UI event handling.
- `game/player.py` — Changed the update input to a logical movement vector while preserving movement normalization, speed, collision, and animation behavior.
- `tests/test_input_manager.py` — Added focused tests for bindings, held movement, simultaneous keys, edge-triggered actions, release, and clearing.
- `tests/test_locations.py` and `tests/test_house.py` — Updated movement test inputs to use logical vectors.
- `tests/test_application_smoke.py` — Updated the app-loop fixture to send key events and explicit releases for held-key semantics.
- `AI_CONTEXT.md` — Recorded this implementation and validation.

**Validation:**
- `python -m unittest tests.test_input_manager tests.test_application_smoke` — 10 tests passed.
- `python -m unittest discover -s tests` — 102 tests passed.

**Known state / follow-up:**
- The app loop was exercised through its headless smoke test; an interactive desktop session was not launched in this environment.
- Touch input and Android packaging are intentionally out of scope for this phase.

### 2026-12-06 — GitHub Copilot

**Task:** Add PC keyboard customization to the Settings menu (Phase 2).

**Files changed:**
- `game/input_manager.py` — Added configurable key bindings, reserved/unsupported key validation, duplicate detection, binding capture/cancellation, and binding serialization helpers.
- `game/preferences.py` — Added optional keyboard bindings to the existing version-1 settings JSON; older files use defaults and invalid bindings fall back safely. Restoring defaults persists immediately.
- `game/menus.py` — Added the Controls submenu with current binding labels, rebind actions, status text, and restore-defaults navigation.
- `game/app.py` — Connected Controls navigation, input capture, validation feedback, and preferences persistence to the existing application loop.
- `tests/test_controls.py` — Added coverage for defaults, custom movement keys, duplicate/reserved keys, capture/cancellation, settings compatibility, invalid fallback, persistence, and default restoration.
- `tests/test_night.py` — Updated the settings-menu option count for the Controls entry.
- `AI_CONTEXT.md` — Recorded this handoff.

**Validation:**
- `python -m unittest tests.test_controls tests.test_night.NightPersistenceTests.test_settings_menu_renders_all_audio_controls_in_window` — 9 tests passed.
- `python -m unittest discover -s tests` — 110 tests passed.
- `git diff --check` — passed.
- Brief `python main.py` startup check — process started and remained active after five seconds; it exited before the later cleanup check, with no startup traceback observed. The interactive Controls screen was not manually operated; the headless app-loop test covers capture, cancellation, rebinding, saving, and restoring defaults.

**Known state / follow-up:**
- Touchscreen controls and Android packaging remain out of scope.
- Debug remains fixed to F3 and is not included in the player-facing rebinding list.

### 2026-12-06 — GitHub Copilot

**Task:** Synchronize player-facing keyboard hints with custom bindings (Phase 2.1).

**Files changed:**
- `game/input_manager.py` — Added centralized action-binding labels, including readable Enter, Escape, and arrow-key names.
- `game/hud.py` — Updated gameplay, contextual interaction, map, dialogue, collection, journal, and exchange hints to use configured bindings; wrapped dynamic text to fit its panels.
- `game/menus.py` — Updated pause/results hints to show the configured Pause key while retaining Escape as the fixed menu shortcut; wrapped hints to fit.
- `game/app.py` — Passed the active input-manager bindings to HUD and overlay renderers; generated movement and interaction hints inside the cottage from those bindings.
- `game/house.py` — Wrapped the cottage prompt to keep longer custom movement labels inside the screen.
- `tests/test_controls.py` — Added coverage for default/custom/restored labels, multiple keys, gameplay/display source consistency, persisted bindings, and contextual/map/dialogue hints.
- `tests/test_survival.py` and `tests/test_watch.py` — Extended font test doubles for the measurement methods now used by bounded HUD text layout.
- `AI_CONTEXT.md` — Recorded this handoff.

**Validation:**
- `python -m unittest tests.test_controls` — 10 tests passed.
- `python -m unittest tests.test_controls tests.test_narrative tests.test_story tests.test_survival tests.test_watch tests.test_treasure_art` — 45 tests passed.
- `python -m unittest discover -s tests` — 112 tests passed.
- `git diff --check` — passed.

**Known state / follow-up:**
- Remaining fixed keyboard hints describe non-rebindable UI navigation and shortcuts (for example arrows/Enter/Escape, Space in shop/wardrobe, and U/C). No stale player-facing labels for configurable gameplay actions were found.
- No known text overflow from the rendered custom-binding hints; an interactive visual playthrough was not performed.

### 2026-12-06 — GitHub Copilot

**Task:** Add the first Android touchscreen controls (Phase 3).

**Files changed:**
- `game/mobile_controls.py` — Added conservative Android environment detection and a fixed virtual joystick with dead zone, diagonal movement, thumb clamping, plus Dig and Interact buttons with pressed feedback.
- `game/input_manager.py` — Added touch-event delegation and per-finger logical action aggregation; clearing input or losing focus releases touch state without changing keyboard and mouse handling.
- `game/app.py` — Integrated mobile controls during gameplay and cottage play, hid them on the expanded map and outside gameplay, routed touch Dig/Interact presses through existing action handling, and cleared touch state on focus loss and activity changes.
- `tests/test_mobile_controls.py` — Added focused tests for joystick direction/dead zone/release, multitouch and finger ownership, touch action press/release transitions, reset/focus-loss handling, desktop behavior when disabled, and Android detection.
- `AI_CONTEXT.md` — Recorded this handoff.

**Touch-to-action mapping:**
- The fixed joystick emits `MOVE_LEFT`, `MOVE_RIGHT`, `MOVE_UP`, and `MOVE_DOWN`, including diagonals.
- The right-side buttons emit existing `DIG` and `INTERACT` actions. No Jump action exists in the logical input system, so no Jump button was added.
- Touch actions are aggregated with keyboard actions through `InputManager`; finger identity is tracked as `(touch_id, finger_id)`.

**Validation:**
- `python -m unittest tests.test_mobile_controls` — 6 tests passed before the final edge-case addition.
- `python -m unittest tests.test_mobile_controls tests.test_input_manager tests.test_controls` — 25 tests passed.
- `python -m unittest discover -s tests` — 119 tests passed.
- `git diff --check` — passed.
- The full suite includes the application smoke tests. No real Android device or Android runtime was available for testing.

**Known state / limitations:**
- Controls are enabled when `sys.platform == "android"` or `ANDROID_ARGUMENT` is present; deployment-specific detection still needs verification on the eventual Android build.
- The existing fixed landscape game resolution is unchanged. Android packaging, orientation enforcement, and real-device touch calibration are not part of this phase.
- No interactive Android or visual layout test was performed; behavior is validated with Pygame event and rendering tests on Windows.

### 2026-12-06 — GitHub Copilot

**Task:** Add an opt-in Windows testing mode for mobile controls (Phase 3.1).

**Files changed:**
- `game/mobile_controls.py` — Added the development override helper and a one-pointer mouse-to-finger adapter, limited to clicks that begin on the virtual controls.
- `game/app.py` — Enables mobile controls when Android is detected or the explicit development override is active; routes captured mouse events through the existing touch/input path.
- `tests/test_mobile_controls.py` — Added coverage for override defaults and opt-in behavior, Android detection, control bounds, mouse joystick movement/release, action-button press feedback, and disabled-mode mouse behavior.
- `AI_CONTEXT.md` — Recorded this handoff and the desktop testing instructions.

**Enable on Windows (PowerShell):**
```powershell
$env:BEACHCOMBER_TEST_MOBILE_CONTROLS = "1"
python main.py
```
The override accepts `1`, `true`, `yes`, or `on` (case-insensitive). It is unset by default and is not saved in player preferences.

**Disable / return to normal desktop mode:**
```powershell
Remove-Item Env:BEACHCOMBER_TEST_MOBILE_CONTROLS
```
Alternatively, set it to `"0"`. Restart the game after changing the environment. Android detection remains active independently of this override.

**Mouse simulation:**
- Hold the left mouse button on the joystick base and drag to move; release to center the thumb.
- Hold the left mouse button on DIG or USE to simulate that action. Clicks that begin outside the virtual controls continue through normal mouse/UI handling.
- This simulates one pointer only; it cannot reproduce simultaneous joystick-plus-button multitouch.

**Validation:**
- `python -m unittest tests.test_mobile_controls` — 12 tests passed.
- `python -m unittest tests.test_input_manager` — 8 tests passed.
- `python -m unittest discover -s tests` — 124 tests passed.
- `git diff --check` — passed.
- Pygame surface tests checked the 1280×720 control bounds and visible pressed-button feedback. No interactive Windows visual session or Android device test was performed.

**Known limitations:**
- The mouse adapter is enabled only by the explicit environment override; it does not alter production Android detection or default desktop mouse behavior.
- A single mouse pointer cannot test multitouch. Real Android testing is still needed for device-specific touch behavior.

### 2026-12-06 — GitHub Copilot (model not reported)

**Task:** Add persistent mobile-control customization (Phase 4).

**Files changed:**
- `game/mobile_controls.py` — Added validated Small/Medium/Large joystick and button sizes, opacity levels, normalized control positions, size-aware hitboxes, constrained layout dragging, and editor preview support.
- `game/preferences.py` — Added optional `mobile_controls` data to the existing version-1 settings JSON; old files receive defaults, invalid values fall back safely, and layout reset restores default sizes and positions while preserving opacity.
- `game/menus.py` — Added the Settings → Mobile Controls submenu and a dedicated layout editor with Done/Cancel controls.
- `game/app.py` — Connected preference loading/saving, immediate size and opacity updates, layout edit/save/cancel/reset flows, and touch/mouse editor event routing.
- `tests/test_mobile_controls.py` — Added customization, persistence, invalid/partial-value fallback, boundary, hitbox, editor interaction, and menu rendering coverage.
- `tests/test_night.py` — Updated the Settings menu option-count expectation for the new entry.
- `AI_CONTEXT.md` — Recorded the Phase 4 implementation and validation.

**Behavior:**
- Open Settings → Mobile Controls to change joystick size, shared Dig/Interact button size, and opacity (40%, 60%, 80%, or 100%; default 100%).
- Select Edit Control Layout, drag a control with touch on Android or mouse in desktop mobile-controls testing mode, then choose Done/press Enter to save or Cancel/press Escape to restore the entry layout.
- Reset Layout restores default sizes and positions while retaining the selected opacity.
- Preferences are stored in the existing settings JSON under `mobile_controls`; the format version is unchanged. Positions are normalized to the window and constrained to screen bounds with spacing between controls.
- Android detection and the opt-in `BEACHCOMBER_TEST_MOBILE_CONTROLS` override were not changed.

**Validation:**
- `python -m unittest tests.test_mobile_controls` — 22 tests passed.
- `python -m unittest tests.test_controls` — 10 tests passed.
- `python -m unittest discover -s tests` — 134 tests passed.
- `git diff --check` — passed.
- Menu rendering and layout bounds were exercised with Pygame surface tests. No interactive Windows session or actual Android device was available for visual/device verification.

**Known limitations / follow-up:**
- The mouse editor is available only in the existing desktop testing mode and simulates one pointer; it does not verify Android multitouch.
- Manually verify touch navigation into Settings → Mobile Controls, dragging each control, and persistence across a restart on the target Android build.
- Android packaging, orientation enforcement, and actual Android-device compatibility remain unverified and out of scope.
