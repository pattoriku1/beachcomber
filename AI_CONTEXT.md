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

### 2026-12-08 — GitHub Copilot (model not reported)

**Task:** Correct the oversized bed and table in the player-house interior.

**Files changed:**
- `game/house.py` — Reduced the bed and table footprints, artwork details, and matching collision geometry to better fit the player scale. Kept the bed interaction reachable from the existing approach point and positioned the lamp relative to the resized table.
- `tests/test_house.py` — Added regression coverage for furniture-to-player proportions and collision geometry containment.
- `AI_CONTEXT.md` — Recorded this handoff.

**Validation:**
- `python -m unittest tests.test_house` — 10 tests passed.
- `python -m unittest tests.test_controls` — 10 tests passed.
- `python -m unittest tests.test_controls.KeyboardBindingTests.test_settings_menu_capture_cancel_rebind_and_restore_defaults` — 1 test passed.
- `git diff --check` — passed.
- `python -m unittest discover -s tests -v` — Windows process exited with access-violation code `-1073741819` during `test_settings_menu_capture_cancel_rebind_and_restore_defaults`, after both application-smoke tests and 10 earlier controls tests passed. The affected controls test and entire controls file passed when run independently.
- `python -m unittest tests.test_house tests.test_application_smoke` — Windows process exited with access-violation code `-1073741819` after the house tests; the two application-smoke tests had passed in the full-suite run before its crash.

**Known state / follow-up:**
- The full suite remains unverified because of a Pygame/SDL access violation under mixed test execution on Windows. The changed house tests pass independently; investigate test-order/native SDL cleanup separately if full-suite validation is needed.

### 2026-12-08 — GitHub Copilot (model not reported)

**Task:** Redesign the player-house interior using the supplied cozy beach-cabin image as visual guidance.

**Files changed:**
- `game/house.py` — Replaced the sparse room rendering with a detailed Pygame-drawn wooden cabin: plank walls and floors, curtains and windows, teal and cream rugs, a teal-covered bed, bedside and center lanterns, bookcase, storage chest, kitchen with stove and sink, center table and stool, console with framed coastal art, tropical plants, a nautical banner, and paired entrance lanterns. Added clipped warm light pools and night tinting. Added collision rectangles for large furniture while preserving the existing bed and exit interaction areas.
- `game/app.py` — Passed the player draw callback and collision depth into the interior renderer so the player is composited behind or in front of furniture according to position.
- `tests/test_house.py` — Extended checks for unobstructed access to both bed and exit and verified player/furniture render ordering; retained coverage for house entry, exit, sleep progression, and persistence.
- `AI_CONTEXT.md` — Recorded this handoff.

**Validation:**
- `python -m unittest tests.test_house` — 11 tests passed, including enter/exit, bed access, sleep progression, save/load, and render depth.
- `python -m unittest tests.test_application_smoke` — 2 tests passed.
- `python -m unittest tests.test_controls` — 10 tests passed independently.
- `python -m compileall -q game\house.py game\app.py tests\test_house.py` — passed.
- `git diff --check` — passed.
- Rendered and visually inspected day and night interior previews at the game resolution; preview files were temporary and are not project assets.
- `python -m unittest discover -s tests` — Windows process exited with access-violation code `-1073741819` after 11 tests, before reaching the house tests. The controls suite passes when run independently; this is the same Pygame/SDL test-order issue noted in the preceding handoff.

**Known state / follow-up:**
- No save format, exterior-house, world-map, or sleep progression changes were made. Full discovery remains blocked by the Windows Pygame/SDL access violation; all directly relevant tests pass when run separately.

### 2026-12-08 — Codex (GPT-6)

**Task:** Prevent a stale cached Pygame font from hanging a second app run.

**Files changed:**
- `game/ui.py` — Added `clear_game_font_cache()` to release the module-level cached Pygame fonts.
- `game/app.py` — Clear the cached fonts during shutdown before calling `pygame.quit()`.
- `AI_CONTEXT.md` — Recorded this handoff and validation.

**Validation:**
- `python -m unittest tests.test_new_game.NewGameTests.test_confirm_resets_saved_progress_and_restart_stays_fresh` — 1 test passed.
- `python -m unittest tests.test_new_game` — 3 tests passed.

**Known state / follow-up:**
- No save format or New Game reset behavior changed. No unresolved issues from this fix.

### 2026-12-08 - Codex (GPT-6)

**Task:** Polish the cottage interior while preserving room layout and gameplay geometry.

**Files changed:**
- `game/house.py` - Muted and staggered the floor boards, softened the woven rugs and furniture shadows, reduced plant and bookshelf clutter, simplified wall decor, and aligned the compact kitchen fronts. Reworked the center table as a small chart workspace. Daylight no longer uses lantern glows; dusk and night use phase-matched lantern glass, window color, and warm light pools.
- `AI_CONTEXT.md` - Recorded this handoff and validation.

**Validation:**
- `python -m unittest tests.test_house` - 12 tests passed.
- `python -m unittest tests.test_new_game` - 3 tests passed.
- `git diff --check` - passed.
- Rendered day, evening, and night interior previews to the system temporary folder and inspected them. No project assets were created.

**Known state / follow-up:**
- `ROOM_RECT`, `FLOOR_RECT`, `INTERIOR_BOUNDS`, collision rectangles, bed access, exit access, sleep flow, and depth sorting were left unchanged. No save, story, or Sand Snake code changed.

### 2026-12-08 - Codex (GPT-6)

**Task:** Make Sand Snake movement and animation follow its actual path.

**Files changed:**
- `game/sand_snake.py` - Smoothly turns the heading toward measured displacement after existing movement and obstacle-avoidance steps. Builds body segment positions from interpolated Catmull-Rom samples of `trail_points`, adds a speed-responsive side-to-side slither and reduced idle motion, and rotates the sprite so its head follows the smoothed heading. Target selection, movement speeds, collision checks, territory, attacks, and defeat handling remain unchanged.
- `AI_CONTEXT.md` - Recorded this handoff and validation.

**Validation:**
- `python -m unittest tests.test_night.SandSnakeTests` - 8 tests passed.
- `python -m unittest tests.test_application_smoke` - 2 tests passed.
- `git diff --check` - passed.
- Rendered and inspected temporary horizontal, vertical, and turning poses; no project assets were created.

**Known state / follow-up:**
- No save data or serialization changed. No unresolved issues were found in the focused tests or render checks.

### 2026-12-08 - Codex (GPT-6)

**Task:** Polish the environment and nighttime encounters, and add automatic cottage doorway transitions.

**Files changed:**
- `game/grass_field.py` - Replaced the evenly spaced bank decoration pass with seeded irregular details, changed grass texture marks to pixel clusters, added subtle wind movement, and gave trees, bushes, rocks, and flowers varied blocky silhouettes. Object placement, counts, dimensions, and collision footprints were not changed.
- `game/shoreline.py` - Varied the foam clumps with small pixel bands and flecks while preserving coastline and water collision geometry.
- `game/world.py` - Passed elapsed time into grass rendering and changed sand grains to small highlighted pixel clusters; world and terrain dimensions remain unchanged.
- `game/night_monster.py` - Added a short non-state emergence ripple and grass-wisp effect. Reduced hidden cooldown ranges slightly while retaining territory checks, warning timing, chase speed, attack timing, and bonfire protection.
- `game/sand_snake.py` - Added non-graphic sand flecks during emergence and modestly shortened cooldowns/increased the random warning chance with survival difficulty. The recently added trail-based slithering, obstacle movement, territory, attack timing, and save behavior remain intact.
- `game/house.py` - Added directional doorway threshold checks and a safe doorstep spawn position without changing room dimensions or collision geometry.
- `game/app.py` - Replaced cottage E entry/exit with fades triggered at doorway thresholds, added a short release lock to prevent immediate bounce-back, paused monster/NPC/wildlife updates during the transition, and retained E for the bed and other interactions.
- `game/hud.py` - Reworded the cottage hint to describe walking through the doorway.
- `tests/test_house.py` - Added threshold direction/safe-spawn coverage and extended the app-loop sleep test to exercise automatic entry and exit and confirm monster updates pause during transitions.
- `AI_CONTEXT.md` - Appended this handoff entry without removing earlier history.

**Validation:**
- `python -m unittest tests.test_house` - 13 tests passed.
- `python -m unittest tests.test_night.SandSnakeTests` - 8 tests passed.
- `python -m unittest tests.test_night` - 19 tests passed.
- `python -m unittest tests.test_application_smoke` - 2 tests passed.
- `python -m unittest tests.test_marketplace` - 10 tests passed.
- `python -m unittest tests.test_new_game` - 3 tests passed.
- `git diff --check` - passed.
- Rendered beach and grassland scenes at midday, dusk, and night using Pygame surfaces; inspected the previews from the system temporary directory. Terrain edges and nighttime visibility were present. No project image assets were created.

**Known state / follow-up:**
- No save formats, world dimensions, terrain boundaries, object placements, collision footprints, or bonfire-to-Sand-Snake behavior changed.
- The render check used direct scene rendering rather than a full interactive playthrough. A manual gameplay pass should still confirm the door feel and monster pacing on the target machine.
- No new audio code was needed; existing generated positional warning and Sand Snake emergence cues already cover both encounters.
- Existing unrelated workspace changes and the untracked `Microsoft/` directory were left untouched.

### 2026-12-08 - Codex (GPT-6)

**Task:** Start the cottage pixel-art asset pipeline with an optional bed sprite.

**Files changed:**
- `game/asset_loader.py` - Added a small cached PNG loader rooted at `assets/`. It preserves PNG alpha, uses nearest-neighbor scaling through `pygame.transform.scale`, returns `None` for missing optional art, and exposes `clear_png_cache()`.
- `game/house.py` - Added an optional bed sprite draw path at `assets/cottage/interior/furniture/bed.png`, sized 176 x 136 at screen position (235, 207). The contact shadow remains separate, and the existing procedural bed renderer is retained as the missing-asset fallback. Bed collision, interaction, and depth geometry are unchanged.
- `assets/cottage/interior/` - Added the organized interior asset folders and readme guidance. The bed PNG has not been supplied or created.
- `tests/test_asset_loader.py` - Added checks for RGBA transparency, nearest-neighbor scaling, caching, missing-file behavior, and path/size validation.
- `tests/test_house.py` - Added a focused check for the bed sprite placement, fixed geometry, and procedural fallback.
- `AI_CONTEXT.md` - Appended this handoff without replacing prior entries.

**Validation:**
- `python -m unittest tests.test_asset_loader` - 4 tests passed.
- `python -m unittest tests.test_house` - 14 tests passed.
- `git diff --check` - passed.

**Known state / follow-up:**
- The bed artwork remains pending. Until the 176 x 136 transparent RGBA PNG is provided, the game continues to draw the procedural bed. No room dimensions, furniture collision rectangles, bed access, interaction areas, or depth sorting changed.

### 2026-12-08 - Codex (GPT-6)

**Task:** Integrate the supplied cottage bed PNG through the cached asset loader.

**Files changed:**
- `assets/cottage/interior/furniture/bed.png` - Added the supplied 176 x 136 transparent PNG at the path used by the existing bed sprite renderer.
- `assets/cottage/interior/furniture/README.md` - Updated the bed note to record that the sprite is integrated and the procedural fallback remains available.
- `tests/test_house.py` - Added a check that the real PNG loads and is drawn at the reserved bed sprite offset; retained coverage for the procedural fallback and fixed bed geometry.
- `AI_CONTEXT.md` - Appended this follow-up without replacing prior history.

**Validation:**
- `python -m unittest tests.test_house` - 15 tests passed.
- `git diff --check` - passed.

**Known state / follow-up:**
- Bed placement, depth anchor, collision rectangle, interaction area, and procedural fallback are unchanged. No other furniture or gameplay systems were modified.

### 2026-12-09 - Codex (GPT-6)

**Task:** Continue the supplied pixel-art integration, improve outdoor terrain and water, and address dense-area rendering lag.

**Files changed:**
- `game/asset_loader.py` - Added cached path resolution, highlighted-pixel extraction for water details, and feathered terrain tile processing. PNG loading and nearest-neighbor scale results remain cached; optional-asset fallbacks remain available.
- `game/house.py` - Integrated the supplied cottage furniture and decoration crops for the bookshelf, kitchen, storage, windows, wall art, rugs, plants, lanterns, and table/stool. Kept procedural fallbacks and existing room, collision, access, sleep, and depth geometry.
- `game/grass_field.py` - Added softened grass tile overlays and subtle atlas-sprite sway for trees, bushes, and flowers.
- `game/shoreline.py` - Added animated water-tile highlights and shoreline foam sprites over the existing water layers.
- `game/river.py` - Added cached bridge scaling and restrained moving river highlights while preserving the bridge footprint and fallback.
- `game/world.py` - Added sparse, jittered sand texture overlays; cached the zoomed pier; introduced spatially indexed static drawables, visible-object reuse across depth passes, direct cached atlas blits, and cached procedural fallback surfaces. Added a spatial collision candidate query while retaining the existing solid rectangles and their order. Simplified the palm contact shadow to an ellipse.
- `game/app.py` - Supplies nearby solid rectangles to player movement based on the maximum step for the current frame; movement resolution remains unchanged.
- `tests/test_asset_loader.py` - Covers highlight and feathered tile extraction, caching, and invalid arguments.
- `tests/test_house.py` - Covers atlas furniture use, the existing layout geometry, and procedural fallback.
- `tests/test_locations.py` - Covers collision-index results and existing world/atlas behavior.
- `tests/test_controls.py` - Updated the cottage hint assertion to match the existing walk-through doorway prompt.
- `AI_CONTEXT.md` - Appended this handoff entry without replacing prior history.

The previously extracted 116 sprite crops from the supplied cottage and outdoor atlases were used; no new crop files were produced in this phase.

**Validation:**
- `python -m unittest tests.test_asset_loader tests.test_graphics tests.test_locations tests.test_house` - 38 tests passed.
- `python -m unittest discover -s tests` - 154 tests passed.
- `python -m compileall -q game tests` - passed.
- `git diff --check` - passed.
- Rendered and visually inspected temporary 1280 x 720 beach, river, field, and cottage previews. The beach tile overlay was thinned and rechecked after the first preview exposed visible square patches.
- World-render benchmark (1280 x 720 surface; 24 warm-up and 160 measured frames; ground plus both depth passes): empty view improved from 5.856 ms mean / 170.8 render-only FPS to 6.989 ms / 143.1 FPS; dense view improved from 77.517 ms / 12.9 FPS to 12.857 ms / 77.8 FPS, with 14.844 ms p95 after the change. The dense camera showed 75 static objects. These figures measure world rendering passes, not the complete application loop.

**Known state / follow-up:**
- The dense render pass now fits within a 60 Hz frame budget in this direct-render benchmark. Full interactive gameplay FPS was not measured; movement, collision footprints, save data, and game progression were not changed.
- The supplied `screenshots.pdf` could not be rendered in this environment because no PDF viewer/converter was available. The supplied sprite sheets and generated scene previews were reviewed instead.
- The ocean still shows a mild repeating wave-tile motif, and the cottage keeps an open central walking area. A full interactive visual pass on the target machine remains useful.

### 2026-12-08 - Codex (GPT-6)

**Task:** Inspect and integrate the supplied cottage and outdoor pixel-art atlases in small batches.

**Files changed:**
- `assets/source_sheets/` - Preserved exact copies of both supplied 1536 x 1024 RGBA PNG atlases. Their SHA-256 hashes match the originals.
- `tools/extract_pixel_art_atlases.py` - Added explicit crop names and source rectangles for 116 atlas sprites. Existing outputs are skipped rather than overwritten.
- `assets/` - Added the requested cottage and environment folder structure, extracted PNG sprites, and asset/source-sheet guidance. Atlas source alpha is retained; the contact-sheet review found transparent backgrounds with only near-invisible alpha-1 fringe pixels. Some overlapping items are named and retained as reference groups.
- `game/house.py` - Integrated the seafoam rug asset at the existing bed-rug area with nearest-neighbor scaling and the prior procedural rug as fallback.
- `game/grass_field.py` - Added deterministic atlas variations for trees, bushes, field rocks, and flowers, plus a few grass clump accents. Existing object positions and collision data remain unchanged, with procedural fallback retained.
- `game/world.py` - Integrated atlas sprites for palms, rocks, chairs, driftwood, plants, fences, signs, and the fixed coastal dock. The dock uses a rotated bridge sprite; its rowboat animation remains procedural.
- `game/river.py` - Integrated the rotated arch bridge sprite inside the existing bridge rectangle, retaining the procedural bridge fallback.
- `tests/test_house.py` and `tests/test_locations.py` - Added coverage for the cottage rug, outdoor sprite rendering, unchanged object/bridge geometry, and procedural fallbacks.
- `AI_CONTEXT.md` - Appended this entry without replacing prior history.

**Validation:**
- `python tools\extract_pixel_art_atlases.py` - Extracted 0 new crops on the repeat run; 116 existing atlas crops were left untouched.
- `python -m unittest tests.test_house` - 16 tests passed.
- `python -m unittest tests.test_locations` - 10 tests passed.
- `python -m unittest tests.test_asset_loader` - 4 tests passed.
- `python -m unittest tests.test_application_smoke` - 2 tests passed.
- `python -m unittest tests.test_marketplace` - 10 tests passed.
- `git diff --check` - passed.
- Rendered and inspected temporary cottage, grassland, river-bridge, and dock previews.

**Known state / follow-up:**
- Terrain and water tile crops are preserved but not yet used in rendering. They need a clipped, non-repeating treatment that respects the existing animated shoreline, river, and terrain edges. No room/world dimensions, object placements, collision rectangles, camera behavior, save data, or progression changed.

### 2026-12-09 - Codex (GPT-6)

**Task:** Add a persisted starter-equipment handoff to the New Game opening.

**Files changed:**
- `game/upgrades.py` - Added detector and shovel ownership state, save/load support, grant/query helpers, and New Game reset behavior. Existing version-1 upgrade saves without ownership data retain both tools.
- `game/app.py` - New Game locks detector and shovel use until the opening note is completed, then grants and saves the starter kit and displays a pickup message.
- `tests/test_new_game.py` - Covered locked equipment after reset, grant/persistence after the opening note, and legacy-save compatibility.
- `DEVELOPMENT_PROGRESS.md` - Marked the starter-equipment handoff complete and updated phase progress and validation notes.
- `AI_CONTEXT.md` - Appended this handoff without replacing prior history.

**Validation:**
- `python -m unittest tests.test_new_game tests.test_watch tests.test_application_smoke` - 13 tests passed.
- `python -m unittest discover -s tests` - 156 tests passed.
- `git diff --check` - passed.

**Known state / follow-up:**
- The physical starter kit and interaction are implemented in the follow-up handoff below. Durability and repair remain unimplemented. An interactive desktop playthrough was not performed.

### 2026-12-09 - Codex (GPT-6)

**Task:** Make the detector and shovel a physical cottage pickup.

**Files changed:**
- `game/house.py` - Added an accessible starter-kit location and interaction area, a procedural detector/shovel kit drawing, and optional kit rendering in the depth-sorted cottage interior.
- `game/app.py` - The opening note points to the kit; the configured Interact action collects it, grants both tools, and shows pickup feedback. Tools remain unavailable before collection.
- `game/upgrades.py` - Persisted whether the kit remains available and added a one-time atomic collection method. New Game resets both tools to unowned with the kit available; legacy saves continue to own both tools.
- `tests/test_house.py` - Covered the kit's reachability from the cottage spawn and its optional draw path.
- `tests/test_new_game.py` - Covered collecting the kit through the app loop and persistence of an uncollected kit across reloads.
- `DEVELOPMENT_PROGRESS.md` - Recorded completion, validation, and updated Phase 2/3 estimates.
- `AI_CONTEXT.md` - Appended this handoff without replacing prior history.

**Validation:**
- `python -m unittest tests.test_house` - 19 tests passed.
- `python -m unittest discover -s tests` - 158 tests passed.
- `git diff --check` - passed.

**Known state / follow-up:**
- The kit is procedurally drawn. Durability and repair remain unimplemented. The app flow was covered with headless events; no manual desktop playthrough was performed.

### 2026-12-10 - Codex (GPT-6)

**Task:** Fix Controls reset regression and finish detector durability integration.

**Files changed:**
- `game/input_manager.py` - Added the configurable Detector Scan action, defaulting to F4.
- `game/menus.py` - Added the Detector Scan label to the Controls menu.
- `game/upgrades.py` - Persisted 25 detector scan uses, consumption, repair cost, and repair behavior; old saves default to a full detector.
- `game/app.py` - Scan input activates proximity feedback and consumes one use; R/button repair targets the selected detector or shovel. Fixed default-controls restoration persistence.
- `game/hud.py` - Shows detector condition and low-use state; shows selected repair and tool uses in the shop.
- `DEVELOPMENT_PROGRESS.md` - Recorded detector durability as in progress and updated the date.
- `AI_CONTEXT.md` - Appended this handoff without replacing prior history.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_controls tests.test_input_manager tests.test_equipment tests.test_marketplace tests.test_watch tests.test_application_smoke` - 41 tests passed.
- `python -m unittest discover -s tests` - 165 tests passed.
- `git diff --check` - passed.

**Known state / follow-up:**
- Detector scanning and repair are connected and covered by existing app smoke and equipment data tests; dedicated detector durability tests and manual visual review remain useful follow-up.

### 2026-12-09 - Codex (GPT-6)

**Task:** Add persisted shovel durability and repair at the upgrade shop.

**Files changed:**
- `game/upgrades.py` - Added tier-based shovel use limits, persisted durability, one-use consumption, repair pricing based on tier and missing uses, repair transactions, and safe full-condition defaults for older saves. Buying a shovel upgrade increases its maximum uses and restores it.
- `game/app.py` - Charges one use after a successful excavation, blocks digging with an unowned or broken shovel, warns at low condition, and connects the upgrade shop's repair button and R shortcut.
- `game/hud.py` - Displays shovel uses and condition warning color in the gameplay HUD and upgrade shop; added a separate repair button.
- `tests/test_equipment.py` - Added checks for use persistence, broken-state blocking, repair pricing/restore, upgrade capacity, legacy-save defaults, and shop rendering/layout.
- `DEVELOPMENT_PROGRESS.md` - Marked shovel durability/repair complete, left the overall equipment durability system in progress, and recorded validation.
- `AI_CONTEXT.md` - Appended this handoff without replacing prior history.

**Validation:**
- `python -m unittest tests.test_equipment tests.test_marketplace tests.test_controls tests.test_application_smoke` - 27 tests passed.
- `python -m unittest discover -s tests` - 163 tests passed.
- `git diff --check` - passed.

**Known state / follow-up:**
- Detector durability is still pending because the detector currently scans passively and has no discrete completed-scan action to charge. The shovel currently has four upgrade levels; the planned fifth tier remains future work. No manual desktop playthrough was performed.

### 2026-12-09 - Codex (GPT-6)

**Task:** Apply targeted visual polish to the cottage, river bridge, beach deck, sand texture, fire, and nighttime lighting.

**Files changed:**
- `game/house.py` - Enlarged the bed sprite from 176 x 136 to 202 x 154 and adjusted its visible rectangle, solid collision footprint, and approach interaction area together. The enlarged bed remains blocked while retaining a reachable approach; player size, other furniture, depth sorting, and sleep interaction are unchanged.
- `game/river.py` - Replaced the rotated bridge crop with the supplied wooden bridge asset, trimmed to its nontransparent bounds, and scaled to the existing bridge footprint. The collision and traversal geometry remain unchanged; the procedural bridge remains the missing-asset fallback.
- `game/world.py` - Kept sand tile placement derived from world coordinates, reduced tile opacity from 72/100 to 22/30, and softened the feather from 12 to 32 pixels to reduce visible square patches. Turned the coastal deck to the bridge sprite's natural horizontal orientation, retained its center location, replaced the block shadow with an oval water shadow, and placed a small cached rowboat sprite beside it. Existing object/collision behavior remains unchanged.
- `game/bonfire.py` - Uses the cached pixel-art campfire sprite, adds restrained animated flame and embers, caches zoomed sprites and flickering glow surfaces, and retains a procedural fallback and unlit look.
- `game/day_night.py` - Softened the world terrain tint boundaries and made the flashlight beam a cached, facing-direction cone with a smaller nearby light pool and a softer falloff.
- `game/app.py` - Applies the warm bonfire glow above the nighttime grade so it remains visible.
- `assets/source_sheets/pixel_art_wooden_bridge_asset.png` - Preserved the supplied bridge source image.
- `assets/environment/structures/bridge_supplied.png` - Added an alpha-trimmed crop from the provided bridge asset.
- `assets/environment/structures/rowboat.png` - Added a small project-authored pixel-art rowboat.
- `assets/environment/README.md` - Documented the supplied and project-authored structure art.
- `tests/test_house.py`, `tests/test_locations.py`, and `tests/test_night.py` - Updated bed layout checks and added sand camera-stability, dock sizing, and directional light-mask coverage.
- `AI_CONTEXT.md` - Appended this dated handoff without replacing prior history.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest discover -s tests` - 165 tests passed.
- `git diff --check` - passed.
- Rendered and inspected temporary cottage, river crossing, and shoreline/dock scenes, including day and night lighting. The enlarged bed has a clear walk-up area; the supplied bridge spans the riverbanks; the boat sits beside the shoreline deck; softened sand texture no longer shows the earlier strong rectangular patches.
- World-render benchmark at 1280 x 720, 24 warm-up and 160 measured frames: empty view 5.912 ms mean / 6.616 ms p95; dense view with 66 visible static drawables 8.583 ms mean / 10.150 ms p95. This is render-only (ground plus both depth passes), not full application FPS. The prior recorded dense render was 12.857 ms mean with 75 visible objects; the scene counts differ, so the figures are indicative rather than a controlled before/after comparison.

**Known state / follow-up:**
- Save data, save formats, treasure, shops, story, collection progression, and gameplay geometry were not changed. The PDF's full page renders were not available in this environment; the pasted issue list and the separately attached bridge image were used as supplied references. A manual interactive playthrough on the target machine remains useful.

### 2026-12-09 - Codex (GPT-6)

**Task:** Publish the staged pixel-art asset integration and related game updates to `origin/main`.

**Files changed:**
- Staged work includes `DEVELOPMENT_PROGRESS.md`, the `assets/` pixel-art collections and documentation, `game/` asset loading and rendering updates, `tests/` updates, and the atlas extraction utility under `tools/`.
- `AI_CONTEXT.md` - Recorded this handoff before publication.
- Excluded the staged `Microsoft/Windows/PowerShell/ModuleAnalysisCache` machine-generated cache from publication; the local file is retained.

**Validation:**
- Reviewed the staged file list and commit status. No tests were run for this push task.

**Known state / follow-up:**
- Commit and push are pending Git write/network permission.

### 2026-12-10 — Codex (GPT-6)

**Task:** Continue Phase 3 equipment development by finishing detector durability and resolving the controls regression introduced by the new scan binding.

**Files changed:**
- `game/upgrades.py` — Added saved detector condition, scan-use consumption, exhausted-detector behavior, and repair pricing/restoration.
- `game/input_manager.py` — Added the Detector Scan action and retained compatibility with saved bindings created before that action existed.
- `game/app.py` — Connected scan input and selected equipment repair behavior to gameplay and the upgrade booth.
- `game/hud.py` and `game/menus.py` — Display detector condition/repair state and prevent the last controls row from overlapping its buttons.
- `tests/test_equipment.py`, `tests/test_input_manager.py`, and `tests/test_controls.py` — Covered detector persistence/repair/legacy saves, legacy keyboard settings, and the updated controls navigation.
- `DEVELOPMENT_PROGRESS.md` — Marked equipment durability complete and recorded this validation.

**Validation:**
- `python -m compileall -q game tests` — passed.
- `python -m unittest tests.test_input_manager tests.test_controls tests.test_equipment tests.test_application_smoke` — 29 tests passed.
- `python -m unittest discover -s tests` — 169 tests passed.
- `git diff --check` — passed; Git emitted line-ending normalization warnings for existing mixed line endings.

**Known state / follow-up:**
- No interactive desktop playthrough was performed. Tidefinder progression and the fifth shovel tier remain unfinished. The untracked `Microsoft/` directory is machine-generated PowerShell cache data and was left untouched.

### 2026-12-10 — Codex (GPT-6)

**Task:** Continue Phase 3 by completing the documented five-tier shovel progression.

**Files changed:**
- `game/upgrades.py` — Set shovel dig times to 6/5/4/3/2 seconds, upgrade costs to 0/250/550/1000/1800 coins, and maximum condition to 25/35/45/60/75 uses.
- `game/hud.py` — Updated the shop hint to say R repairs the selected tool, matching the detector and shovel repair behavior.
- `tests/test_equipment.py` — Added assertions for all five tiers and persistence at tier five; updated tier-two funding in the legacy save check.
- `tests/test_application_smoke.py` — Used a fixture-only fast dig duration so the app smoke test remains independent of balance timing.
- `DEVELOPMENT_PROGRESS.md` — Recorded the completed tier progression and outstanding shovel feature work.

**Validation:**
- `python -m compileall -q game tests` — passed.
- `python -m unittest tests.test_equipment tests.test_application_smoke tests.test_marketplace` — 21 tests passed.
- `python -m unittest discover -s tests` — 170 tests passed.

**Known state / follow-up:**
- Shovel crafting, complete dig animation, held tool artwork, and ground difficulty variations remain. Tidefinder progression and an interactive playthrough also remain outstanding.

### 2026-12-10 — Codex (GPT-6)

**Task:** Continue Phase 3 by implementing the Tidefinder's five upgrade tiers and range scaling.

**Files changed:**
- `game/upgrades.py` — Replaced the four generic detector upgrades with five Tidefinder tiers: 5/7/9/12/15 tiles, priced at 0/350/800/1500/2600 coins. Added a pixel-range accessor for detector feedback systems so save data still stores the tier number.
- `game/app.py` — Uses the active pixel range for detector audio and ground indicator feedback.
- `game/hud.py` — Identifies the current upgrade as Tidefinder Mk. I through Mk. V and lists range in tiles.
- `tests/test_equipment.py` — Validates all five tier values/costs, pixel conversions, and saved tier-five progression.
- `DEVELOPMENT_PROGRESS.md` — Marked implemented Tidefinder progression and feedback as complete requirements; left cave and lens features pending.

**Validation:**
- `python -m compileall -q game tests` — passed.
- `python -m unittest tests.test_equipment tests.test_watch tests.test_night tests.test_application_smoke` — 38 tests passed.
- `python -m unittest discover -s tests` — 171 tests passed.
- `python -m unittest tests.test_equipment` after the Mk label adjustment — 10 tests passed.
- `git diff --check` — passed; Git reported line-ending normalization warnings only.

**Known state / follow-up:**
- The Tidefinder's cave distortion easter egg and Tideglass Lens interaction remain pending. Shovel crafting/visual behavior and interactive desktop playtesting also remain.

### 2026-12-10 — Codex (GPT-6)

**Task:** Continue Phase 3 with the Sealed Passage Tidefinder anomaly and regional shovel digging behavior.

**Files changed:**
- `game/world.py` — Added a proximity query for the anomaly that requires the passage to be unlocked and the door to remain unopened.
- `game/audio.py` — Added an irregular, generated distorted detector cue; no required audio asset was added.
- `game/app.py` — Connects an active detector scan near the passage to the anomaly and applies terrain effort to dig timing. The player receives the nearest treasure as a facing target while digging.
- `game/treasure.py` — Added ground types for wet, soft, compacted, and rocky areas and their dig-time multipliers.
- `game/animation.py`, `game/player.py` — Orient the digging animation toward its target.
- `tests/test_watch.py`, `tests/test_locations.py`, `tests/test_equipment.py` — Cover the anomaly cue, passage/open state, regional terrain, dig-effort multiplier, and player facing.
- `DEVELOPMENT_PROGRESS.md` — Marked the cave signal and digging feedback checklist items complete; workbench crafting and Tideglass Lens remain.

**Validation:**
- `python -m compileall -q game tests` — passed.
- `python -m unittest tests.test_equipment tests.test_watch tests.test_locations tests.test_application_smoke` — 34 tests passed.
- `python -m unittest discover -s tests` — 175 tests passed.
- `git diff --check` — passed; Git reported line-ending normalization warnings only.

**Known state / follow-up:**
- Phase 3 remains active. Workbench shovel crafting and Tideglass Lens integration are pending, as are missing shop inventory and moving the wardrobe into the cottage closet. No interactive desktop playthrough was performed.

**Progress continuation — same date:**
- `game/world.py`, `game/audio.py`, and `game/app.py` now connect an active Tidefinder scan near an unlocked, unopened Sealed Passage to a generated distorted signal.
- `game/treasure.py` assigns wet, soft, compacted, or rocky ground by world region; ground affects digging time. The digging pose now faces the nearest target, with the existing held shovel drawing during the pose.
- Added tests in `tests/test_locations.py`, `tests/test_watch.py`, and `tests/test_equipment.py` for anomaly gating/audio, ground assignments and effort, and facing direction.
- Validation after these changes: `python -m compileall -q game tests` passed; focused suite passed 34 tests; full suite passed 175 tests; `git diff --check` passed with line-ending warnings only.
- These items clear the documented cave-signal and shovel digging-feedback requirements. Workbench crafting, Tideglass Lens interaction, full supply inventory, and relocating the wardrobe into the cottage closet remain before Phase 3 can be marked complete.

### 2026-12-10 — Codex (GPT-6)

**Task:** Continue Phase 3 by adding a saved materials economy and the cottage workbench shovel recipe.

**Files changed:**
- `game/upgrades.py` — Persisted plank and metal-scrap balances, added coin purchases, defaulted older saves to zero stock, and implemented shovel crafting from one plank plus three scraps. Crafting repairs a broken shovel or grants one when unowned.
- `game/house.py` — Added a clear approach interaction zone for the cottage field table/workbench.
- `game/app.py` — Connected the workbench prompt and craft action; added mouse and 1/2-key material purchasing in the Supply Shop.
- `game/hud.py` — Shows material balances and purchase actions/prices in the Supply Shop.
- `tests/test_equipment.py`, `tests/test_house.py` — Added material transaction/save/crafting and workbench interaction coverage, including legacy-save defaults.
- `DEVELOPMENT_PROGRESS.md` — Marked the shovel recipe complete and updated Shop/Boutique status based on implemented functionality.

**Validation:**
- `python -m compileall -q game tests` — passed.
- `python -m unittest tests.test_house tests.test_equipment tests.test_marketplace tests.test_application_smoke` — 45 tests passed.
- `python -m unittest discover -s tests` — 177 tests passed.
- `git diff --check` — passed; Git reported line-ending normalization warnings only.

**Known state / follow-up:**
- Material stock is currently purchased at the Supply Shop; salvage gathering is still absent. Tideglass Lens integration, expanded supply inventory, a separate UPGRADE booth, and moving the wardrobe into the home closet remain before Phase 3 completion.

### 2026-12-10 — Codex (GPT-6)

**Task:** Continue Phase 3 by completing Tideglass Lens detection and moving wardrobe access into the cottage closet.

**Files changed:**
- `game/upgrades.py` — Added saved Tideglass Lens ownership and a one-time purchase that requires an owned Mk. V Tidefinder.
- `game/detector_indicator.py` — Uses the Lens to draw a bearing line and marker toward treasure within scan range.
- `game/hud.py`, `game/app.py` — Added the Lens purchase button and key binding in the Upgrade booth; moved wardrobe access to the cottage and kept cosmetic purchases available at home.
- `game/house.py` — Added procedural closet art, collision, and a reachable approach.
- `game/world.py`, `game/npcs.py` — Converted the third marketplace stall/vendor to the Upgrade Booth.
- `tests/test_equipment.py`, `tests/test_house.py` — Covered Lens tier gate/save persistence and closet interaction reachability.
- `DEVELOPMENT_PROGRESS.md` — Marked Tidefinder Lens support and Boutique/Customization complete; clarified remaining Supply Shop work.

**Validation:**
- `python -m compileall -q game tests` — passed.
- `python -m unittest tests.test_house tests.test_controls tests.test_equipment tests.test_marketplace tests.test_application_smoke` — 56 tests passed before the Lens change.
- `python -m unittest discover -s tests` — 179 tests passed after all changes.
- `git diff --check` — passed; Git reported line-ending normalization warnings only.

**Known state / follow-up:**
- The Supply Shop still lacks flashlight, battery, survival supply, and container items. Supply and Upgrade booths currently share one shop screen. Workbench crafting uses purchased materials; beach salvage gathering is not implemented. Phase 3 remains active, with no interactive desktop playthrough performed.

**Phase continuation:**
- The Lens and home-closet changes above complete the Tideglass Lens and Boutique checklist items. Remaining tracked Phase 3 work is the expanded Supply Shop catalog and separate Supply/Upgrade shop views. Materials are currently coin-purchased; no beach salvage nodes have been added.
- Revalidation after the Lens and closet changes: `python -m compileall -q game tests` passed; `python -m unittest discover -s tests` passed 179 tests; `git diff --check` passed with line-ending normalization warnings only.

## 2026-12-10 — Codex (GPT-6) — Phase 3 completion: supply catalog and flashlight

**Task:** Complete the remaining active Phase 3 Shop System requirements and finish the phase.

**Files changed:**
- `game/app.py` — Split Supply Shop and Upgrade Booth app states and transaction screens; wired supply purchases, flashlight toggle and charge drain, periodic charge saves, and flashlight HUD state.
- `game/hud.py` — Added a six-item Supply Shop catalog, flashlight status and control hint, and used the saved dry-bag capacity.
- `game/upgrades.py` — Added saved flashlight ownership/charge, capped battery packs, field repair kits, dry-bag capacity, and compatibility defaults for older saves.
- `game/input_manager.py`, `game/menus.py` — Added configurable flashlight action with L as its default binding and a controls-menu label.
- `game/day_night.py`, `game/item_art.py` — Connected the directional player light to flashlight activation and added its HUD icon.
- `tests/test_equipment.py`, `tests/test_controls.py` — Added supply progression/persistence/repair coverage and updated controls navigation for the new action.
- `DEVELOPMENT_PROGRESS.md` — Marked tracked Phase 3 categories complete and appended a completion entry.

**Validation:** `python -m compileall -q game tests` passed; focused equipment/controls/input/night/application tests passed (58 tests); `python -m unittest discover -s tests` passed (182 tests); `git diff --check` passed with line-ending normalization warnings only.

**Handoff:** All active Phase 3 checklist items are complete. The Supply Shop sells flashlight, battery packs, field repair kits, dry bags, planks, and metal scraps; the Upgrade Booth has its own screen. Flashlight charge persists in saves. No interactive desktop playthrough was performed. Beach salvage gathering is outside the tracked Phase 3 requirements. Next phase: Phase 4 World Construction.

## 2026-12-10 — Codex (GPT-6) — Development tracker refresh

**Task:** Bring the progress overview in line with Phase 3 completion and audit flashlight status against the implementation.

**Files changed:**
- `DEVELOPMENT_PROGRESS.md` — Marked Phase 3 complete (100%), refreshed the rough overall estimate and next focus, and updated Phase 2/6 flashlight entries to distinguish the working shop purchase, configurable toggle, battery charge, and directional cone from the remaining circular halo and lighting refinements.

**Validation:** `git diff --check` passed. This documentation-only update did not run the test suite.

**Handoff:** Phase 4 World Construction remains pending. The flashlight still needs the circular halo removed and warm amber lighting added; do not treat the detailed Phase 6 beam requirements as complete.

## 2026-12-10 — Codex (GPT-6) — Phase 4 tide pools

**Task:** Start Phase 4 with tide-dependent pools as a world landmark.

**Files changed:**
- `game/world.py` — Added three hand-placed shoreline rock pools and a 12.42-hour periodic tide model. Pool water size/color follows tide level; low tide reveals small crab and shell details.
- `game/app.py` — Synchronizes pool tide state to the in-game clock during play and from the saved starting hour.
- `tests/test_locations.py` — Covers high/low extrema, flood/ebb directions, pool placement count, and invalid clock values.
- `DEVELOPMENT_PROGRESS.md` — Started Phase 4, marked the tide-pool landmark implemented, and recorded validation/follow-up.

**Validation:** `python -m compileall -q game tests` passed; `python -m unittest tests.test_locations tests.test_application_smoke` passed (17 tests); `python -m unittest discover -s tests` passed (184 tests); `git diff --check` passed with a line-ending normalization warning for an existing modified test file.

**Known limitations / next work:** Tide-pool creatures are visual only. Boat Cove and the staged Wayward restoration, the remaining island locations, and broader terrain composition remain. Next: implement the Wayward restoration feature.

## 2026-12-10 — Codex (GPT-6) — Phase 2 flashlight refinement and tracker audit

**Task:** Complete the flashlight's core directional lighting and correct Phase 2 tracker entries against the current checkout.

**Files changed:**
- `game/day_night.py` — Removed the circular halo from player lighting; retained a cached facing cone and added warm amber falloff within it.
- `tests/test_night.py` — Added a regression test for the illuminated cone, amber light, and unlit surrounding area.
- `DEVELOPMENT_PROGRESS.md` — Marked the core flashlight feature complete, listed Phase 6 beam refinements, and corrected stale Phase 2 claims: the hotbar, core survival module, and torch system are not present; general crafting remains partial.

**Validation:** `python -m compileall -q game tests` passed; `python -m unittest tests.test_night tests.test_application_smoke` passed (23 tests); `python -m unittest discover -s tests` passed (185 tests); `git diff --check` passed with a line-ending normalization warning for an existing modified test file.

**Known issues / follow-up:** The flashlight currently faces four cardinal directions; smooth rotation, adjustable beam dimensions, and obstacle occlusion remain. Phase 2 still needs its core survival progression and six-slot inventory/hotbar foundations. The focused tracker refresh corrects the prior ~70% estimate to roughly 40% based on the absent systems and remaining requirements.

## 2026-12-10 — Codex (GPT-6) — Phase 2 cottage wake-up opening

**Task:** Complete the New Game wake-up sequence and start the player at the bedside without equipment.

**Files changed:**
- `game/narrative.py` — Added five opening pages: waking without tools/supplies, the washed-up note, lighthouse objective, nighttime warning, and the field-kit direction.
- `game/house.py` — Added an optional interior spawn position and a collision-safe bedside spawn for New Game; ordinary Continue/house entry remains at its existing spawn.
- `game/app.py` — Uses the bedside spawn and opening dialogue after a confirmed New Game reset.
- `tests/test_house.py`, `tests/test_new_game.py`, `tests/test_narrative.py` — Verify bedside proximity/safety, starter-kit collection after walking from the new spawn, and opening text.
- `DEVELOPMENT_PROGRESS.md` — Marked Game Opening complete and updated Phase 2 progress.

**Validation:** `python -m compileall -q game tests` passed; `python -m unittest tests.test_house tests.test_new_game tests.test_narrative tests.test_application_smoke` passed (36 tests); `python -m unittest discover -s tests` passed (187 tests); `git diff --check` passed with a line-ending normalization warning for an existing modified test file.

**Known limitation / next work:** Opening is typed dialogue over the cottage scene and has no dedicated wake-up animation. The Phase 2 core survival system, water systems, torch, and hotbar remain incomplete.

## 2026-12-10 — Codex (GPT-6) — Phase 2 health and energy foundation

**Task:** Implement the saved health/energy foundation and connect it to the HUD, digging, bonfire rest, and sleep.

**Files changed:**
- `game/core_progression.py` — Added bounded health/energy state, validation, atomic persistence, reset, and sleep recovery.
- `game/app.py` — Integrates New Game reset, full sleep recovery, energy cost per successful excavation, exhaustion feedback, nearby bonfire recovery, and save points.
- `game/hud.py` — Added compact health and energy bars.
- `tests/test_core_progression.py` — Covers defaults, bounded updates, persistence, recovery/reset, and invalid values.
- `tests/test_survival.py` — Covers survival HUD rendering.
- `tests/test_new_game.py`, `tests/test_house.py`, `tests/test_controls.py`, `tests/test_application_smoke.py` — Isolate the new save file; verify New Game resets stats and sleep restores damaged/depleted stats.
- `DEVELOPMENT_PROGRESS.md` — Marked Core Progression in progress and updated Phase 2 estimates/follow-up.

**Validation:** `python -m compileall -q game tests` passed; focused core/sleep/new-game/survival tests passed (20 tests); `python -m unittest discover -s tests` passed (190 tests); `git diff --check` passed with a line-ending normalization warning for an existing modified test file.

**Known limitations / next work:** There is no water/hydration inventory or gameplay hazard applying health damage yet. Digging consumes five energy; sleeping restores all stats, while nearby bonfires gradually restore them. Continue with water collection/consumption, then connect damage to hazards.

## 2026-12-10 — Codex (GPT-6) — Android compatibility audit

**Task:** Assess the existing Beachcomber project for an Android port before implementation.

**Files changed:**
- `AI_CONTEXT.md` — Appended this audit handoff; no game source or build configuration was changed.

**Findings:**
- The app has one runtime dependency, `pygame-ce>=2.5.8,<3`; no separate Python packages are listed.
- Existing mobile controls cover a virtual joystick, Dig, and Interact during gameplay, with saved size/opacity/layout settings and a desktop preview mode. Inventory and Menu touch buttons are not implemented, and most menus/dialogue/shop interactions remain mouse-only.
- Rendering starts at fixed 1280×720 landscape dimensions. Device-size adaptation, Android lifecycle pause/resume, Android persistent storage, and Android packaging configuration are absent.
- Saves/preferences default to `<project>/data/*.json`, which is not a writable Android APK location. Assets resolve relative to `__file__`, which needs packaging verification. Audio is optional and synthesized when external WAV assets are absent; Android mixer/audio behavior is unverified.
- Rendering is mostly Pygame software drawing with cached asset loading and some lighting surfaces. No Android performance measurements exist.
- Buildozer/python-for-android is the best first packaging route because it packages SDL applications without replacing the game engine, but the current pygame-ce dependency is a material build risk: the p4a pygame-ce recipe pull request remains open, and pygame-ce's current Meson build configuration reports Android as unsupported. A recipe/fork/toolchain proof-of-concept is required before investing in broad port changes.

**Validation:** Read-only source/configuration inspection and documentation/repository web research. No tests were run because this was an audit-only task.

**Unresolved / recommended next work:** Prove an arm64 APK can compile and launch using the chosen pygame-ce/p4a recipe. Then incrementally add Android app-private save paths with careful desktop-save migration policy, focus/pause handling, full touch UI actions, responsive landscape scaling, and device profiling. Do not claim mobile support until tested on an actual Android device.

### 2026-12-10 - Codex (GPT-6)

**Task:** Refresh the development tracker and publish the pending Phase 2 and Phase 4 work.

**Files changed:**
- `DEVELOPMENT_PROGRESS.md` - Updated the immediate priorities to reflect the remaining Phase 2 survival and inventory work, revised Phase 4 location priorities, and refreshed the next milestone date and scope. The file also contains the current Phase 2 and Phase 4 completion notes and validation history from the implementation work.
- `AI_CONTEXT.md` - Appended this handoff without replacing prior history.
- Pending source and test changes are documented in the preceding Phase 2 and Phase 3 entries; no additional implementation was made in this tracker refresh.

**Validation:**
- `git diff --check` - passed after removing trailing whitespace from the refreshed date line.
- No tests were run for this documentation and publishing task. Existing feature test results are recorded above.

**Known state / follow-up:**
- Phase 2 remains incomplete: water/hydration, six-slot hotbar, torch, and broader survival rules remain.
- Phase 3 is complete. Phase 4 is in progress; island expansion and Wayward restoration remain.
