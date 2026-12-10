# BEACHCOMBER: THE LAST KEEPER - DEVELOPMENT PROGRESS TRACKER

This document tracks the implementation status of the complete master development prompt. It serves as a handoff guide for AI collaborators continuing the project.

**Last Updated:** 2026-12-10
**Current Branch:** `main`
**Project Status:** Major overhaul in progress

---

## ⚠️ IMPORTANT FOR AI COLLABORATORS

**YOU MUST UPDATE THIS FILE when working on any feature:**

1. **Before starting:** Mark your chosen feature/phase as 🚧 **IN PROGRESS**
2. **After completing:** Mark it as ✅ **COMPLETE** (with validation notes)
3. **If blocked:** Mark it as 🔧 **NEEDS WORK** (with explanation)
4. **Phase completion:** When ALL items in a phase are ✅, update the phase header status
5. **Always update:** The "Last Updated" date at the top
6. **Always record:** Your changes in `AI_CONTEXT.md` as well

**This file is the source of truth for project status. Keep it current!**

---

## PHASE OVERVIEW (Quick Status Reference)

| Phase | Name | Status | Progress |
|-------|------|--------|----------|
| 1 | Stabilization | ✅ COMPLETE | 100% |
| 2 | Starting Gameplay | 🚧 IN PROGRESS | ~50% |
| 3 | Equipment & Economy | ✅ COMPLETE | 100% |
| 4 | World Construction | 🚧 IN PROGRESS | ~5% |
| 5 | Graphics Overhaul | 🚧 IN PROGRESS | ~30% |
| 6 | Dynamic Lighting | 🚧 IN PROGRESS | ~45% |
| 7 | World Simulation | 🚧 IN PROGRESS | ~30% |
| 8 | NPC System | ⏳ PENDING | 0% |
| 9 | Main Story | 🚧 IN PROGRESS | ~15% |
| 10 | Islands & Exploration | ⏳ PENDING | 0% |
| 11 | Map & UI Systems | 🚧 IN PROGRESS | ~70% |
| 12 | Audio & Music | 🚧 IN PROGRESS | ~25% |
| 13 | Particles & Environment | 🚧 IN PROGRESS | ~50% |
| 14 | Mission & Progression | ⏳ PENDING | 0% |
| 15 | Save System | 🚧 IN PROGRESS | ~40% |
| 16 | Performance Optimization | ⏳ PENDING | 0% |

**Overall Project Completion: ~36% (rough average of phase estimates)**

**Current Focus:** Phase 2 — Starting Gameplay (survival and inventory foundations remain).

**UPDATE THIS TABLE when marking phases complete!**

---

## LEGEND

- ✅ **COMPLETE** - Fully implemented and tested
- 🚧 **IN PROGRESS** - Partially implemented or needs refinement
- ⏳ **PENDING** - Not yet started
- 🔧 **NEEDS WORK** - Implemented but requires fixes or improvements

### How to Update Status:
```markdown
# When starting work on a feature:
⏳ PENDING → 🚧 IN PROGRESS

# When feature is done and tested:
🚧 IN PROGRESS → ✅ COMPLETE

# When feature has issues:
🚧 IN PROGRESS → 🔧 NEEDS WORK

# When all items in a phase are ✅:
## PHASE 3: EQUIPMENT AND ECONOMY ✅

### Starter Equipment Handoff ✅
- **Status:** COMPLETE
- **Scope:** New Game starts without the detector and shovel; the opening note points to a persistent cottage pickup, while legacy saves retain access to equipment.
- **Validation:** `python -m unittest tests.test_new_game tests.test_watch tests.test_application_smoke` - 13 tests passed; full suite - 156 tests passed.
- **Files:** `game/app.py`, `game/upgrades.py`, `tests/test_new_game.py`
- **Limitations:** The manual desktop New Game flow was not played through in this pass.

### Physical Starter Kit Pickup ✅
- **Status:** COMPLETE
- **Scope:** Place the detector and shovel in the cottage and grant ownership only after interaction; keep an uncollected kit available across reloads.
- **Files:** `game/house.py`, `game/app.py`, `game/upgrades.py`, `tests/test_house.py`, `tests/test_new_game.py`
- **Validation:** House tests: 19 passed; full suite: 158 passed; `git diff --check`: passed.
- **Limitations:** The app loop is covered headlessly; no manual desktop playthrough was performed.

### Shovel Durability and Repair ✅
- **Status:** COMPLETE (first equipment type)
- **Scope:** Spend one shovel use per successful excavation, persist condition, prevent use when broken, show low-condition feedback, and add repair service to the upgrade shop.
- **Validation:** Focused equipment/shop/input/smoke tests: 27 passed; full suite: 163 passed; `git diff --check`: passed.
- **Follow-up:** Detector durability and the fifth shovel tier remain pending.

### Detector Durability and Repair 🚧
- **Status:** IN PROGRESS
- **Scope:** Detector scan uses are persisted; Scan (F4 by default) activates signal audio and visual feedback and spends one use per scan. The upgrade shop repairs the selected tool.
- **Validation:** Full suite: 165 tests passed; `git diff --check`: passed.
- **Remaining:** Manual playthrough and detector HUD/shop visual review.
    ↓
## PHASE 3: EQUIPMENT AND ECONOMY ✅
```

---

## PHASE 1: STABILIZATION ✅

### Original Crash Fix ✅
- **Status:** COMPLETE
- **Files:** `game/hud.py`
- **Details:** Fixed TypeError in `exchange_item_rects()` and `shop_upgrade_rects()` - replaced malformed `return tuple` line breaks with proper `tuple(...)` construction
- **Validation:** Game launches without crash, treasure exchange works correctly
- **Commit:** d7e8cb3

### Five-Tier Rarity System ✅
- **Status:** COMPLETE
- **Files:** `game/settings.py`, `game/treasure.py`, `game/treasure_art.py`, `game/ui.py`, `game/hud.py`
- **Implemented:**
  - ✅ Common, Uncommon, Rare, Epic, Mystery tiers (replaced old Legendary)
  - ✅ Mystery items marked as non-sellable with protection flags
  - ✅ Distinct visual frames and badges for each rarity (`draw_rarity_frame`, `draw_rarity_badge`)
  - ✅ Custom typography, borders, decorative symbols per rarity
  - ✅ Epic discovery banner system with timer
  - ✅ Expanded treasure catalog from 23 to 45 entries
  - ✅ Location-specific loot pools (beach, tide pools, shipwreck, grasslands)
  - ✅ Anti-repetition spawn history system
  - ✅ Protected Mystery items cannot be sold or accidentally discarded
- **Validation:** 134 tests passing

### Economy Balancing ✅
- **Status:** COMPLETE
- **Details:**
  - Common: 8-16 coins
  - Uncommon: 18-40 coins
  - Rare: 45-120 coins
  - Epic: 200-500 coins
  - Mystery: Not sellable
- **Notes:** Productive expeditions should yield 300-650 coins

---

## PHASE 2: STARTING GAMEPLAY 🚧

### Game Opening ✅
- **Status:** COMPLETE
- **Files:** `game/app.py`, `game/house.py`, `game/narrative.py`
- **Implemented:**
  - ✅ Confirmed New Game resets progression and starts inside the cottage with no tools
  - ✅ Player wakes beside the bed; the opening note establishes the storm, lighthouse goal, and danger after dark
  - ✅ Note directs the player to the field kit beside the chart table before leaving for the beach
  - ✅ Starter kit remains a separate, reachable pickup that grants and saves the detector and shovel
  - ✅ Continue and legacy save behavior remain separate from New Game reset behavior
- **Validation:** `python -m unittest tests.test_house tests.test_new_game tests.test_narrative tests.test_application_smoke` - 36 tests passed; full suite - 187 tests passed.

### 2026-12-10 - Codex (GPT-6) - Phase 2: Cottage Wake-Up Opening

**Status Change:** Game Opening IN PROGRESS → COMPLETE; Phase 2 remains in progress.

**Files Changed:**
- `game/narrative.py` - Added the opening pages that establish waking without gear, the storm-washed note, the lighthouse objective, and the starter-kit location.
- `game/house.py` - Added a safe starting position at the foot of the bed, used only by the confirmed New Game flow.
- `game/app.py` - Starts New Game at the bedside and uses the five-page opening dialogue.
- `tests/test_house.py`, `tests/test_new_game.py`, `tests/test_narrative.py` - Cover the bed spawn, walk from the new spawn to the kit, and opening text.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Recorded the completed opening and remaining Phase 2 work.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_house tests.test_new_game tests.test_narrative tests.test_application_smoke` - 36 tests passed.
- `python -m unittest discover -s tests` - 187 tests passed.
- `git diff --check` - passed (line-ending normalization warning only).

**Known Issues/Limitations:**
- The intro is delivered as typed dialogue over the cottage scene, without a dedicated wake-up animation. Survival stats, water systems, torch, and hotbar remain Phase 2 work.

**Next Suggested Work:**
- Continue Phase 2 with the core survival stats and persistence foundation.

### Core Progression System 🚧
- **Status:** IN PROGRESS (saved health/energy foundation and basic recovery are implemented)
- **Files:** `game/core_progression.py`, `game/app.py`, `game/hud.py`
- **Implemented:**
  - ✅ Persisted health and energy stats with bounded adjustment APIs
  - ✅ Health and energy bars in the gameplay HUD
  - ✅ Successful digs consume energy; zero energy blocks further digging
  - ✅ Sleeping restores both stats; nearby bonfires restore them gradually
  - ✅ Confirmed New Game resets survival stats; Continue loads them
- **Needs Implementation:** Water inventory/hydration effects, gameplay health-damage sources, and broader survival rules.
- **Validation:** Core progression, sleep, new game, survival HUD, and app tests: 20 passed; full suite: 190 passed.

### 2026-12-10 - Codex (GPT-6) - Phase 2: Health and Energy Foundation

**Status Change:** Core Progression PENDING → IN PROGRESS; Phase 2 remains in progress.

**Files Changed:**
- `game/core_progression.py` - Added saved health/energy state, validated damage/heal/consume/restore APIs, sleep recovery, and New Game reset.
- `game/app.py` - Integrated New Game reset, sleep restoration, five energy per successful dig, exhaustion feedback, bonfire recovery, and save points.
- `game/hud.py` - Added health and energy bars.
- `tests/test_core_progression.py`, `tests/test_survival.py`, `tests/test_new_game.py`, `tests/test_house.py`, `tests/test_controls.py`, `tests/test_application_smoke.py` - Covered save/load, bounds, resets, HUD, sleep recovery, and isolated app save paths.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Recorded the Phase 2 increment and remaining survival requirements.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_house.HouseTests.test_app_sleep_cancel_confirm_progress_and_monster_safety tests.test_new_game tests.test_core_progression tests.test_survival` - 20 tests passed.
- `python -m unittest discover -s tests` - 190 tests passed.
- `git diff --check` - passed (line-ending normalization warning only).

**Known Issues/Limitations:**
- Health damage has an API but no current gameplay hazard applies it; water/hydration remains unimplemented. Rest at bonfires or sleep to restore energy after digging.

**Next Suggested Work:**
- Add the water/hydration inventory and collection/consumption loop, then connect health damage to gameplay hazards.

### Six-Slot Hotbar ⏳
- **Status:** PENDING (no six-slot inventory or hotbar implementation found in the current game code)
- **Needs Implementation:** Slot inventory, selection/highlighting, item icons and quantities, number-key selection, and mouse-wheel cycling.

### Crafting System 🚧
- **Status:** IN PROGRESS (the cottage workbench supports the Phase 3 shovel recipe; a general recipe system is not present)
- **Implemented:** Shovel crafting consumes one plank and three metal scraps at the workbench.
- **Needs Implementation:** General recipe discovery, recipe UI, material validation/consumption across recipes, and station-specific crafting.

### Torch System ⏳
- **Status:** PENDING (no torch item, lifespan, or equipped-light behavior found in the current game code)
- **Needs Implementation:** Torch crafting, active lifespan, equipped/light state, visuals, and save persistence.

### Bonfire ✅
- **Status:** COMPLETE (run-local driftwood gathering, placement, fuel, protection, and lighting)
- **Files:** `game/bonfire.py`, `game/app.py`, `game/world.py`
- **Implemented:**
  - ✅ Gather driftwood and build/refuel fires
  - ✅ Placement system with a four-fire limit
  - ✅ Animated flames, embers, and warm localized lighting
  - ✅ Fuel timer and nearby protection from night creatures
- **Needs Work:** Integration with a player health/recovery system, which is not present in this checkout.

### Flashlight ✅
- **Status:** COMPLETE (shop purchase, configurable toggle, rechargeable battery, and warm directional cone are implemented)
- **Implemented:**
  - ✅ Purchasable from the Supply Shop; not starting equipment
  - ✅ Configurable toggle (L by default)
  - ✅ Forward-facing cone reveals the environment with no circular player halo
  - ✅ Warm amber illumination inside the beam
  - ✅ Battery charge and rechargeable packs
- **Validation:** `python -m unittest tests.test_night tests.test_application_smoke` - 23 tests passed; full suite - 185 tests passed.

### 2026-12-10 - Codex (GPT-6) - Phase 2: Flashlight Beam Refinement

**Status Change:** Phase 2 flashlight IN PROGRESS → COMPLETE; Phase 2 overall remains in progress.

**Files Changed:**
- `game/day_night.py` - Removed the circular player light, retained the facing-direction cone, and added cached warm amber falloff inside the cone.
- `tests/test_night.py` - Added coverage that the cone warms/reveals its forward area while leaving the surrounding halo dark.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Corrected Phase 2 inventory/survival status and recorded this milestone.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_night tests.test_application_smoke` - 23 tests passed.
- `python -m unittest discover -s tests` - 185 tests passed.
- `git diff --check` - passed (line-ending normalization warning only).

**Known Issues/Limitations:**
- The beam uses four cardinal directions; smooth rotation, adjustable range/width, and obstacle occlusion remain Phase 6 refinements.

**Next Suggested Work:**
- Continue Phase 2 by implementing the missing core progression and hotbar foundations.

### Water and Survival Systems ⏳
- **Status:** PENDING (no player health/energy/water inventory or consumption system found in the current checkout)
- **Needs Implementation:**
  - ⏳ Clean-water and seawater effects, plus energy consumption
  - ⏳ Water containers and Solar Still crafting/production
  - ⏳ Shallow-water wading, drowning, and fainting/return-home behavior
  - ⏳ Persistence that protects mission items during fainting

### House Interior Redesign 🚧
- **Status:** IN PROGRESS
- **Files:** `game/house.py`
- **Implemented:**
  - ✅ Cabinet interaction point
  - ✅ Workbench interaction point
- **Needs Implementation:**
  - ⏳ Detailed furniture layout (bed, bedside table, desk, chair, chest)
  - ✅ Closet interaction and wardrobe access moved from the market to the cottage
  - ⏳ Detailed wooden walls with beams and decorations
  - ⏳ Windows with curtains
  - ⏳ Shelves, paintings, photographs
  - ⏳ Individual wooden plank flooring with grain
  - ⏳ Rugs and proper lighting
  - ⏳ Make interior feel cozy and inhabited

---

## PHASE 3: EQUIPMENT AND ECONOMY ✅

### Input Manager ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/input_manager.py`, `game/app.py`, `game/player.py`
- **Implemented:**
  - ✅ Centralized logical action system
  - ✅ Keyboard binding management
  - ✅ Held/pressed/released state tracking
  - ✅ Movement vector generation
  - ✅ Mouse state tracking
- **Validation:** 102 tests passing
- **Test File:** `tests/test_input_manager.py`

### Tidefinder ✅
- **Status:** COMPLETE
- **Requirements:**
  - ✅ Not owned in New Game until collected from the cottage starter kit
  - ✅ Audio beeps, visual indicators, and proximity feedback
  - ✅ Signal intensity changes with distance without manual signal modes
  - ✅ Five permanent upgrade tiers (Mk. I through Mk. V)
  - ✅ Detection radius: 5→7→9→12→15 tiles
  - ✅ Upgrade costs: Starting→350→800→1500→2600 coins
  - ✅ Durability system (one use per scan activation)
  - ✅ Cave Easter egg: distorted audio signal near the unopened Sealed Passage
  - ✅ Optional Tideglass Lens unlocks directional target guidance at Mk. V

### Shovel ✅
- **Status:** COMPLETE (workbench crafting, five tiers, timed digging, held tool, terrain effort, and repairs)
- **Requirements:**
  - ✅ Craftable at the cottage workbench using 1 plank and 3 metal scraps
  - ✅ Five tier progression values, prices, and uses are implemented:
    1. Basic: 6 sec dig, 25 uses
    2. Reinforced: 5 sec, 35 uses (250 coins)
    3. Steel: 4 sec, 45 uses (550 coins)
    4. Tempered: 3 sec, 60 uses (1000 coins)
    5. Precision: 2 sec, 75 uses (1800 coins)
  - ✅ Dig action runs a complete timed animation and retrieves on completion
  - ✅ Character faces the nearest buried target and visibly holds the shovel while digging
  - ✅ Ground effort varies across wet, soft, compacted, and rocky regions
  - ✅ Durability: one use per successful excavation, persisted across saves
  - ✅ Empty shovel is unusable; HUD warns at or below 20% condition
  - ✅ Repair at UPGRADE booth, priced by tier and missing uses
  - ✅ Crafting the shovel at the workbench from planks and three metal scraps

### Equipment Durability System ✅
- **Status:** COMPLETE (shovel and detector durability; other equipment progression is tracked separately)
- **Requirements:**
  - ✅ Visible shovel condition in gameplay HUD and UPGRADE booth
  - ✅ Low-condition warning at 20%; unusable at 0% without deleting the tool
  - ✅ Repair at UPGRADE booth; cost scales with tier and missing uses
  - ✅ Repairs restore full condition and are cheaper than the next shovel upgrade
  - ✅ Shovel upgrades and condition persist in existing save format
  - ✅ Explicit detector scan action, 25-use durability, persistence, HUD/shop condition, and repair pricing

### 2026-12-10 - Codex (GPT-6) - Phase 3: Detector Durability and Controls Fixes

**Status Change:** Equipment durability system IN PROGRESS → COMPLETE; Phase 3 remains in progress.

**Files Changed:**
- `game/upgrades.py`, `game/app.py`, `game/hud.py`, `game/input_manager.py`, `game/menus.py`
- `tests/test_equipment.py`, `tests/test_input_manager.py`, `tests/test_controls.py`
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md`

**Implemented:**
- Added a configurable Detector Scan action (F4 by default), which spends one detector use per activation.
- Persisted detector condition, blocked scans at zero, displayed condition in the HUD and upgrade booth, and added booth repair with cost based on missing uses.
- Kept older upgrade saves and settings without detector fields/actions compatible by applying full condition/default scan binding.
- Fixed the controls restore-default navigation test after adding the scan row, and moved controls buttons below the final action row.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_input_manager tests.test_controls tests.test_equipment tests.test_application_smoke` - 29 tests passed.
- `python -m unittest discover -s tests` - 169 tests passed.
- `git diff --check` - passed (Git reported line-ending normalization warnings only).
- No interactive desktop playthrough was performed.

**Known Issues/Limitations:**
- Full Tidefinder progression, the fifth shovel tier, and manual desktop playtesting remain future work.

**Next Suggested Work:**
- Continue Phase 3 with remaining equipment tiers and Tidefinder progression.

### 2026-12-10 - Codex (GPT-6) - Phase 3: Complete Shovel Tier Progression

**Status Change:** Five-tier shovel economy IN PROGRESS → COMPLETE; shovel feature remains IN PROGRESS for crafting, animation, held tool art, and terrain difficulty.

**Files Changed:**
- `game/upgrades.py` - Implemented the documented five shovel tiers with 6/5/4/3/2 second dig times, 250/550/1000/1800 coin upgrade costs, and 25/35/45/60/75 uses.
- `game/hud.py` - Clarified that R repairs the selected tool.
- `tests/test_equipment.py` - Covered each tier and save persistence at the fifth tier; aligned legacy durability coverage with the 250-coin second tier.
- `tests/test_application_smoke.py` - Kept the app-loop test fast with a fixture-only dig duration while leaving live upgrade data unchanged.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Recorded the completed tier progression and outstanding shovel work.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_equipment tests.test_application_smoke tests.test_marketplace` - 21 tests passed.
- `python -m unittest discover -s tests` - 170 tests passed.
- `git diff --check` - passed (line-ending normalization warnings only).

**Known Issues/Limitations:**
- Shovel crafting, full dig animation, held shovel artwork, and ground difficulty variations are still pending. No interactive desktop playthrough was performed.

**Next Suggested Work:**
- Continue Phase 3 with shovel crafting/visual behavior or Tidefinder progression.

### 2026-12-10 - Codex (GPT-6) - Phase 3: Tidefinder Upgrade Progression

**Status Change:** Tidefinder PENDING → IN PROGRESS; tier economy, range scaling, and scan feedback are implemented, with cave/lens discovery features remaining.

**Files Changed:**
- `game/upgrades.py` - Added five range tiers (5/7/9/12/15 tiles) and the documented upgrade prices (350/800/1500/2600 coins); expose range in world pixels to signal systems.
- `game/app.py` - Pass the active Tidefinder range to the detector audio and visual feedback.
- `tests/test_equipment.py` - Check all detector tier values, costs, derived signal ranges, and tier-five save persistence.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Updated handoff status.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_equipment tests.test_watch tests.test_night tests.test_application_smoke` - 38 tests passed.
- `python -m unittest discover -s tests` - 171 tests passed.
- `python -m unittest tests.test_equipment` after the Tidefinder Mk. I-V shop label update - 10 tests passed.
- `git diff --check` - passed (line-ending normalization warnings only).

**Known Issues/Limitations:**
- Distorted cave signal and Tideglass Lens interaction remain unimplemented. No interactive playthrough was performed.

**Next Suggested Work:**
- Implement the cave signal and lens interaction, or continue the remaining shovel crafting/visual systems.

### 2026-12-10 - Codex (GPT-6) - Phase 3: Cave Signal and Digging Feedback

**Status Change:** Tidefinder cave signal and shovel digging feedback requirements IN PROGRESS → COMPLETE; Phase 3 remains in progress.

**Files Changed:**
- `game/world.py` - Detects the anomaly only near an unlocked, unopened Sealed Passage.
- `game/audio.py` - Adds a generated, irregular low tone for the cave signal; audio remains optional.
- `game/app.py` - Connects detector scans to the anomaly cue and applies each treasure's ground effort multiplier.
- `game/treasure.py` - Assigns wet, soft, compacted, and rocky sand by world region and defines their dig-time multipliers.
- `game/animation.py`, `game/player.py` - Turn the player toward the target while the existing digging pose and held shovel render.
- `tests/test_watch.py`, `tests/test_locations.py`, `tests/test_equipment.py` - Cover distorted audio selection, cave signal range/open state, terrain effort, and target-facing dig animation.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Recorded completion of these specific requirements and remaining Phase 3 work.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_equipment tests.test_watch tests.test_locations tests.test_application_smoke` - 34 tests passed.
- `python -m unittest discover -s tests` - 175 tests passed.
- `git diff --check` - passed (line-ending normalization warnings only).

**Known Issues/Limitations:**
- Tideglass Lens interaction and workbench shovel crafting remain. No interactive desktop playthrough was performed.

**Next Suggested Work:**
- Continue Phase 3 with workbench crafting and remaining shop/wardrobe requirements.

### Shop System ✅
- **Status:** COMPLETE
- **Files:** `game/hud.py` (SELL interface renamed from TREASURE EXCHANGE)
- **Implemented:**
  - ✅ SELL booth functional
  - ✅ Protected mission items cannot be sold
  - ✅ Reserved quantity system for mission materials
  - ✅ Supply Shop upgrades, tool repair, and purchase of planks/metal scraps
  - ✅ Three market counters, named vendors, and marketplace opening/closing hours
- **Implemented:**
  - ✅ Supply catalog: flashlight, rechargeable battery packs, field repair kits, dry bags, planks, and metal scraps
  - ✅ Separate Supply Shop and Upgrade Booth screens; vendors follow marketplace opening/closing hours

### Boutique / Customization ✅
- **Status:** COMPLETE
- **Requirements:**
  - ✅ Wardrobe accessed from the closet inside the player's house
  - ✅ Interactable wardrobe UI with category and item selection
  - ✅ Hairstyles, hair colors, clothing, accessories, and backpacks
  - ✅ Cosmetic-only benefits; purchases use coins
  - ✅ Equipped cosmetics update the player sprite

### 2026-12-10 - Codex (GPT-6) - Phase 3: Workbench Shovel Crafting

**Status Change:** Shovel workbench recipe IN PROGRESS → COMPLETE; Phase 3 remains in progress.

**Files Changed:**
- `game/upgrades.py` - Added persisted material inventory, material purchases, legacy-save defaults, and the 1-plank/3-scrap shovel recipe.
- `game/house.py` - Added a reachable workbench interaction zone at the cottage field table.
- `game/app.py` - Added the workbench prompt/crafting interaction and Supply Shop purchases by mouse or number keys.
- `game/hud.py` - Added material balances, two purchase buttons, and keyboard hints to the Supply Shop.
- `tests/test_equipment.py`, `tests/test_house.py` - Covered material purchase/save/craft behavior, older-save defaults, and workbench reachability.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Updated the Phase 3 handoff.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_house tests.test_equipment tests.test_marketplace tests.test_application_smoke` - 45 tests passed.
- `python -m unittest discover -s tests` - 177 tests passed.
- `git diff --check` - passed (line-ending normalization warnings only).

**Known Issues/Limitations:**
- Materials can be purchased at the Supply Shop; beach salvage gathering is not implemented. Tideglass Lens interaction and moving the wardrobe into the cottage closet remain. No desktop playthrough was performed.

**Next Suggested Work:**
- Finish the remaining Phase 3 shop inventory and Tideglass Lens integration, then move customization to the home closet.

### 2026-12-10 - Codex (GPT-6) - Phase 3: Tideglass Lens and Home Wardrobe

**Status Change:** Tidefinder Lens integration and Boutique/Customization IN PROGRESS → COMPLETE; Phase 3 remains in progress.

**Files Changed:**
- `game/upgrades.py` - Persisted Tideglass Lens ownership and gated its one-time purchase on owning a Mk. V Tidefinder.
- `game/detector_indicator.py` - Added a bearing line and endpoint marker to the scan indicator when the Lens is installed and treasure is in range.
- `game/app.py`, `game/hud.py` - Added Lens purchase actions in the Upgrade booth and moved wardrobe access to the home closet; the old market boutique directs players home.
- `game/house.py` - Added closet furniture, collision, and a reachable interaction area.
- `game/world.py`, `game/npcs.py` - Renamed the third market stall/vendor as the Upgrade Booth.
- `tests/test_equipment.py`, `tests/test_house.py` - Covered Lens prerequisites/persistence and closet approach reachability.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Updated Phase 3 status and follow-up.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_house tests.test_controls tests.test_equipment tests.test_marketplace tests.test_application_smoke` - 56 tests passed before the final Lens change.
- `python -m unittest discover -s tests` - 179 tests passed after all changes.
- `git diff --check` - passed (line-ending normalization warnings only).

**Known Issues/Limitations:**
- The Supply Shop still lacks flashlights, batteries, survival supplies, and containers. Supply and Upgrade booths currently open the shared shop interface. No manual desktop playthrough was performed.

**Next Suggested Work:**
- Add the remaining Supply Shop catalog and separate its view from the Upgrade booth, then re-audit Phase 3 completion criteria.

---

### 2026-12-10 - Codex (GPT-6) - Phase 3: Supply Shop and Flashlight

**Status Change:** Supply Shop IN PROGRESS → COMPLETE; all tracked Phase 3 requirements are complete.

**Files Changed:**
- `game/app.py`, `game/hud.py` - Added separate Supply Shop and Upgrade Booth views, purchase handling, flashlight toggle/charge integration, HUD status, and periodic charge persistence.
- `game/upgrades.py` - Added flashlight ownership and charge, battery packs, field repair kits, dry bag capacity, and saved supply purchases.
- `game/input_manager.py`, `game/menus.py`, `game/item_art.py` - Added configurable flashlight control (L by default), control label, and flashlight icon.
- `game/day_night.py` - Made the player directional light conditional on flashlight activation.
- `tests/test_equipment.py`, `tests/test_controls.py` - Covered supply purchases, charge/dry-bag persistence, field repairs, and the additional control row.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Recorded Phase 3 completion and handoff state.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_equipment tests.test_controls tests.test_input_manager tests.test_night tests.test_application_smoke` - 58 tests passed.
- `python -m unittest discover -s tests` - 182 tests passed.
- `git diff --check` - passed (line-ending normalization warnings only).

**Known Issues/Limitations:**
- No interactive desktop playthrough was performed. Supply materials remain coin-purchased; beach salvage gathering is not part of the active Phase 3 checklist.

**Next Suggested Work:**
- Begin Phase 4: World Construction.

## PHASE 4: WORLD CONSTRUCTION 🚧

### 2026-12-10 - Codex (GPT-6) - Phase 4: Tide-Dependent Coastal Pools

**Status Change:** Phase 4 PENDING → IN PROGRESS (~5%); tide-pool landmark work is implemented, while island expansion remains active.

**Files Changed:**
- `game/world.py` - Added three intentionally placed shoreline pools, a semidiurnal tide calculation, visible high/low water changes, and low-tide crab/shell details.
- `game/app.py` - Updates the pool state from the in-game clock.
- `tests/test_locations.py` - Covers tide extrema, rising/falling phases, pool placement count, and invalid hours.
- `DEVELOPMENT_PROGRESS.md`, `AI_CONTEXT.md` - Recorded the Phase 4 start and remaining work.

**Validation:**
- `python -m compileall -q game tests` - passed.
- `python -m unittest tests.test_locations tests.test_application_smoke` - 17 tests passed.
- `python -m unittest discover -s tests` - 184 tests passed.
- `git diff --check` - passed (line-ending normalization warning only).

**Known Issues/Limitations:**
- Tide-pool creatures are visual scenery, not collectible or interactive. Other Phase 4 locations, including Boat Cove and The Wayward, remain unimplemented.

**Next Suggested Work:**
- Continue Havenreach expansion with the damaged Wayward boat and its staged restoration system.

### Havenreach Island Expansion 🚧
- **Status:** IN PROGRESS (Critical)
- **Current:** Small basic map with three new tide-dependent pools
- **Required:** Much larger hand-designed world with recognizable landmarks
- **Locations Needed:**
  - Player's home (coastal wooden house with yard, path)
  - Beach Market (3 booths: SELL, SHOP, UPGRADE)
  - Boat Cove (The Wayward - damaged boat on eastern shore)
  - ✅ Tide Pools (three fixed coastal pools; waterline and exposed marine life respond to the tide)
  - Shipwreck Cove (salvage location, cargo, debris)
  - Northern Grasslands (large inland region, wildlife, clearings)
  - Sealed Cave (secluded entrance, massive stones, ancient markings)
  - Natural pathways connecting regions
  - Environmental clusters and distinct regions
  - NO large empty areas

### World Terrain Improvements ⏳
- **Status:** PENDING
- **Requirements:**
  - Multiple sand variations (wet/dry transitions)
  - Proper shoreline with foam and waves
  - Shell clusters, starfish, pebbles, driftwood
  - Footprints (exist but need integration)
  - Rocks, tropical plants, palm trees, grass, flowers
  - Beach furniture and wooden structures
  - Intentional composition (not random scattering)

### Sealed Cave ⏳
- **Status:** PENDING (Critical Story Location)
- **Requirements:**
  - Recognizable detailed entrance
  - Massive blocking stones with ancient markings
  - Overgrown roots, mineral formations, glowing symbols
  - Interaction dialogue that changes with story progress
  - Tidefinder Easter egg: distorted signals from beginning
  - Cannot enter until appropriate story milestone
  - NO simple black oval or generic hole

### The Wayward (Boat) ⏳
- **Status:** PENDING (Critical)
- **Requirements:**
  - Damaged boat in Boat Cove on eastern/southeastern shore
  - Surrounded by debris: broken planks, ropes, rocks, driftwood, old dock
  - Five restoration stages (Hull, Mast/Sail, Steering, Navigation, Sea-ready)
  - Materials from gathering, crafting, NPCs, salvage, missions
  - Cannot be instantly repaired with common materials
  - Some components require missions and island discoveries
  - Visible changes as stages complete
  - Permanent boat with upgrades (not multiple boats)
  - Boat upgrades unlock new destinations

---

## PHASE 5: GRAPHICS OVERHAUL 🚧

### Overall Art Direction 🚧
- **Status:** IN PROGRESS
- **Current State:** Procedurally generated graphics with some improvements
- **Implemented:**
  - ✅ Night Monster redesign (shadow tendrils, glowing eyes, echo trails)
  - ✅ Sand Snake redesign (coiling segments, dorsal ridges, forked tongue)
  - ✅ Beach footprints (live fading system)
  - ✅ Bonfire ember sparks
  - ✅ Dig/discovery particle effects
  - ✅ Coastal pier with bobbing rowboat
  - ✅ Flowerbeds
  - ✅ Updated market stall colors
  - ✅ Varied shells, stones, starfish, driftwood, pebbles
- **Still Needed:**
  - ⏳ Consistent pixel density across all assets
  - ⏳ Proper outlines and rich color palettes
  - ⏳ Multiple shading levels
  - ⏳ Detailed sprites for all items
  - ⏳ 45 unique hand-drawn treasure sprites (currently procedural variants)
  - ⏳ Building architecture (not basic rectangles)
  - ⏳ Avoid flat repetitive terrain

### Ocean Improvements 🚧
- **Status:** IN PROGRESS
- **Implemented:**
  - ✅ Basic animated water frames
  - ✅ Shoreline foam
- **Needs:**
  - ⏳ Wave movement
  - ⏳ Ripples and splashes
  - ⏳ Reflections
  - ⏳ Water color variation
  - ⏳ Weather-dependent appearance
  - ⏳ Moving surface highlights
  - ⏳ Wet sand effects

### Player Character Animation ⏳
- **Status:** PENDING
- **Requirements:**
  - Improved proportions and silhouette
  - Better clothing detail and shading
  - Walking animation refinement
  - Idle animation
  - Interaction animations
  - Tool-use animations (shovel, Tidefinder)
  - Visibly held equipment (torch, flashlight, shovel, Tidefinder)
  - Proper hand alignment (no floating objects)
  - Equipment must change sprite appearance

### Structure Designs ⏳
- **Status:** PENDING
- **Requirements:**
  - Market stalls: detailed roofs, awnings, beams, counters, signs
  - Player home: detailed walls, roof, windows, doors, decorations
  - Ancient sanctum: pillars, arches, stairs, carved stones, markings
  - Cave entrance: detailed as described above
  - All buildings need proper architecture (not geometric blocks)

---

## PHASE 6: DYNAMIC LIGHTING 🚧

### Day/Night Cycle ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/day_night.py`
- **Implemented:**
  - ✅ 4-stage daylight cycle (Dawn, Day, Sunset, Night)
  - ✅ Keyframe lighting interpolation
  - ✅ Gradual transitions
  - ✅ Time-based progression
- **Needs Refinement:** 🔧 More distinct lighting per time (golden sunset, blue night, warm morning)

### Flashlight V-Shaped Beam 🚧
- **Status:** IN PROGRESS (core directional warm cone is implemented; advanced controls and occlusion remain)
- **Implemented:**
  - ✅ Facing-direction cone with cached alpha falloff
  - ✅ Warm amber illumination reveals the environment inside the cone
  - ✅ No circular halo around the player
- **Remaining:**
  - ⏳ Smooth rotation and adjustable range/width
  - ⏳ Practical occlusion from walls and obstacles

### Local Light Sources 🚧
- **Status:** IN PROGRESS
- **Implemented:**
  - ✅ Bonfire warm light with animated flames
  - ✅ Basic localized illumination
- **Needs:**
  - ⏳ Torch warm amber light
  - ⏳ Lantern lighting
  - ⏳ Window lights from buildings
  - ⏳ Each source: appropriate intensity, falloff, color
  - ⏳ Warm amber/gold/orange/cream tones

---

## PHASE 7: WORLD SIMULATION 🚧

### Captain's Stopped Watch ⏳
- **Status:** PENDING (Critical Story Mechanic)
- **Requirements:**
  - NOT displayed at game start
  - Discoverable Mystery item
  - Discovery animation and unique presentation
  - Watch begins ticking, hands move
  - Permanently unlocks time/day HUD display
  - Format: `☀ Day 12 | 6:28 PM | Sunset`
  - Protected story item (cannot sell/discard)
  - HUD hidden until watch discovered
  - Save/load preserves discovery state

### Day Progression System 🚧
- **Status:** IN PROGRESS
- **Implemented:**
  - ✅ Internal time tracking
  - ✅ Day/Time/Weather HUD badge (but should be gated by Watch)
- **Needs:**
  - ⏳ Day advances when player sleeps
  - ⏳ Time naturally progresses during gameplay
  - ⏳ NPC routines tied to time
  - ⏳ Shop hours
  - ⏳ Mission schedules (some NPCs need days to complete work)
  - ⏳ Save/load preserves time, watch state, day count

### Tide System ⏳
- **Status:** PENDING
- **Requirements:**
  - Four states: Low, Rising, High, Falling
  - Low tide: reveals tide pools, rocks, special collectibles, more shoreline
  - High tide: submerges paths, changes appearance, hides objects
  - Gradual transitions
  - Predictable schedule (player can plan after getting watch)
  - Affects exploration and resource availability

### Weather System 🚧
- **Status:** IN PROGRESS
- **Files:** `game/day_night.py`, `game/effects.py`, `game/audio.py`
- **Implemented:**
  - ✅ Rain and storm states with rare cooldown-based selection
  - ✅ Rain visual effects (droplets, splashes)
  - ✅ Lightning during storms
  - ✅ Rain and storm audio ambience
  - ✅ Gradual transitions (clouds → rain → intensity → stop)
- **Daily Distribution Target:**
  - Clear: 90%
  - Rain: 8%
  - Storm: 2%
- **Needs Refinement:** 🔧 Better weather history and cooldowns, NPC reactions

### Island Signs (Event System) ⏳
- **Status:** PENDING
- **Requirements:**
  - Custom visual notification system for events
  - Examples: "The tide has withdrawn...", "A signal beyond the shore...", "The grasslands have gone quiet."
  - Weather, tide, wildlife, treasure, NPC, story, exploration events
  - Story-aware (don't announce unlocked events)
  - Custom visual design and sounds

---

## PHASE 8: NPC SYSTEM ⏳

### NPC Framework ⏳
- **Status:** PENDING (Critical for Living World)
- **Requirements:**
  - Each NPC needs: home, work location, daily schedule
  - Walking behavior between locations
  - Idle animations
  - Interaction animations
  - Unique personality and dialogue
  - Event reactions
  - Story memory (remembers player actions)

### NPC Daily Routines ⏳
- **Schedule Requirements:**
  - Morning: open stalls, prepare workspaces
  - Daytime: fish, gather, work
  - Afternoon: socialize, walk, errands
  - Evening: close shops, return home
  - Night: sleep or stay indoors
- NPCs must physically move (not just animate in place)

### Contextual NPC Behavior ⏳
- **Requirements:**
  - Rain: seek shelter, close stalls, protect merchandise
  - Storm: avoid dangerous areas, secure equipment, stay indoors
  - Strange sounds: stop work, look toward source, discuss
  - Creature sighting: become frightened, avoid grasslands, share rumors
  - Boat restoration: transport materials, inspect boat, perform repairs
  - Special discoveries: approach, observe, comment

### Named NPCs ⏳
- **Existing Characters (preserve identities):**
  - Elias: fishes near shore, knows about previous keeper
  - Theo: manages supplies, helps with equipment
  - Marnie: handles selling, appreciates unusual objects
  - Lulu: cosmetics and clothing (Boutique)
- **Status:** Need to verify current roles before implementing

### NPC Story Reactions ⏳
- **Requirements:**
  - Individual reactions to Shorebound rescue
  - Elias recognizes previous keeper
  - Theo temporarily closes shop to visit
  - Marnie expresses disbelief
  - Residents discuss revelation
  - Some relieved, some frightened, some reveal withheld information
  - Schedules temporarily change, gradually return to normal
  - Dialogue reflects: time, weather, missions, discoveries, story events

---

## PHASE 9: MAIN STORY 🚧

### The Shorebound (Previous Keeper Monster) 🚧
- **Status:** IN PROGRESS (Graphics Done, Behavior Needs Work)
- **Files:** `game/night_monster.py`
- **Implemented:**
  - ✅ Redesigned visual appearance (shadow tendrils, hunched pose, glowing eyes, echo trails)
- **Needs:**
  - ⏳ Appears only at night in northern grasslands
  - ⏳ Unique behaviors: wandering, examining cave, reacting to Tidefinder, retreating from light
  - ⏳ Human-like actions hinting at identity (sitting, holding head, looking toward house)
  - ⏳ NOT a basic monster that constantly attacks
  - ⏳ Progressive dialogue changes when approaching cave

### Sealed Cave Easter Egg ⏳
- **Status:** PENDING
- **Requirements:**
  - From beginning: Tidefinder produces strange sounds near cave
  - Distorted beeps, static, low-frequency tones, flickering indicators
  - Unusual repeated patterns
  - No explicit mission marker explaining it
  - After rescue: old keeper recognizes the frequency

### Resonance Vial ⏳
- **Status:** PENDING (Critical Story Item)
- **Requirements:**
  - Mystery item, not ordinary weapon
  - Recipe/acquisition depends on:
    - Previous keeper records
    - Farwake discoveries
    - Tideglass Lens progression
    - Special components
    - NPC investigations
  - Used once to interrupt signal affecting Shorebound
  - Triggers transformation cinematic

### Transformation Cinematic ⏳
- **Status:** PENDING (Critical Story Moment)
- **Requirements:**
  - Real animated in-game cutscene (not static text)
  - Seven scene sequence:
    1. Final encounter (player finds monster, recognizes signal)
    2. Throwing vial (animation, blue-golden flash, particles)
    3. Transformation (gradual animation, NOT instant sprite swap)
    4. Revelation (dialogue between player and old keeper)
    5. Returning home (supporting keeper, fade to black)
    6. Passing through night (audio transitions, advance day once)
    7. Morning at home (keeper recovering in bed, morning light)
  - Smooth camera movement and appropriate zoom
  - Distinct dialogue positioning
  - Unique audio for sequence
  - Hold-to-skip after first viewing
  - Consumes Resonance Vial exactly once
  - Saves story state, never replays
  - Must handle save consistency during cutscene

### Old Keeper Recovery ⏳
- **Status:** PENDING
- **Requirements:**
  - Gradual recovery over multiple days
  - First morning: weak, confused, stays in bed
  - Following days: sitting, moving, examining, recovering memories
  - Later: active research partner
  - Can: explain Tidefinder tech, analyze signals, reveal journal info, provide missions, help with boat, discuss Resonance Vial, investigate cave
  - Has own schedule: inspects grasslands, visits cave, examines maps, reads records, interacts with NPCs
  - Memory remains incomplete (player must discover some facts)

---

## PHASE 10: ISLANDS & EXPLORATION ⏳

### Farwake Island ⏳
- **Status:** PENDING (Critical - First Destination)
- **Requirements:**
  - First destination reached using The Wayward
  - Substantially different environment from Havenreach
  - Dense coastal forest
  - Rocky shoreline
  - Abandoned research outpost
  - Old equipment, hidden pathways, special resources
  - Environmental puzzles
  - Major discovery: **Tideglass Lens** (Mystery item)

### Tideglass Lens ⏳
- **Status:** PENDING (Critical Story Item)
- **Requirements:**
  - Protected Mystery item from Farwake
  - Connects with Tidefinder for upgrades:
    - Advanced scanning capabilities
    - Recognizes unusual signal types
    - Enables new special discoveries
    - Previously inaccessible treasures become detectable
  - Not sellable, advances main storyline

### Tidemark (The Town Beyond the Fog) ⏳
- **Status:** PENDING (Major Story Event)
- **Requirements:**
  - Major event: "A Light Beyond the Fog"
  - Occurs after: keeper rescue, Farwake exploration, navigation progression
  - Tidefinder detects unfamiliar signal one night
  - Distant cluster of lights beyond eastern horizon
  - Settlement not on old maps
  - Full functional secondary hub with:
    - Coastal houses, streets, market, shops, inn
    - Town square, docks, boat workshop, archive
    - NPC homes, hidden pathways, landmarks
  - Residents insist town existed for generations
  - Previous keeper finds his name in town archive (predating disappearance)
  - He doesn't remember visiting
  - Mystery not immediately explained

### Additional Islands ⏳
- **Status:** PENDING
- **Planned:**
  - **Driftglass Cay:** Shipwrecks, cargo, salvage, maritime antiques, rare/epic discoveries
  - **Greenhollow Isle:** Dense jungle, wildlife, ancient ruins, hidden passages, rare natural objects
  - **Greywatch Island:** Abandoned lighthouse, weather station, navigation facilities, historical records, special events
  - **The Stillward:** Mysterious late-game location, strong unusual signals, rare artifacts, major story clues, unresolved mysteries
- **Requirements:**
  - Hand-designed, visually distinct environments
  - Randomized treasure positions within designed areas
  - Unlock through boat improvements and story progression
  - Proper boat travel transitions between islands

---

## PHASE 11: MAP & UI SYSTEMS 🚧

### Minimap System ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/hud.py`, `game/app.py`
- **Implemented:**
  - ✅ Upper-right corner minimap
  - ✅ Displays actual nearby terrain
  - ✅ Player position and direction
  - ✅ Fog of war (dark overlay on undiscovered 16×16 cells)
  - ✅ Discovered areas remain mapped
  - ✅ Persistent across save/load
  - ✅ Updates as player moves
  - ✅ No structure icons in minimap (only expanded map)
- **Validation:** Successfully implemented and tested

### Expanded Map (Hold TAB) ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/hud.py`, `game/app.py`
- **Implemented:**
  - ✅ Hold TAB to open larger centered map
  - ✅ Releases immediately when TAB released (not toggle)
  - ✅ Shows real terrain: ocean, shoreline, beach, wet sand, grass, river, bridge
  - ✅ Dark fog overlay on undiscovered areas
  - ✅ Landmark icons (house, market, bonfire, story locations)
  - ✅ Icons only visible in explored/discovered cells
  - ✅ Player position marked
  - ✅ Gameplay partially visible behind map
  - ✅ Subtle background darkening
  - ✅ Does NOT occupy entire screen
- **Validation:** 134 tests passing

### Mission Tracker ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/hud.py`, `game/app.py`
- **Implemented:**
  - ✅ Positioned left of minimap
  - ✅ Compact, subtle presentation (no bulky background)
  - ✅ Displays current mission, objective, progress
  - ✅ Hides/repositions when expanded map open
  - ✅ No overlap with day/time HUD or other UI

---

## PHASE 12: AUDIO & MUSIC 🚧

### Background Music System 🚧
- **Status:** IN PROGRESS
- **Files:** `game/audio.py`
- **Implemented:**
  - ✅ Procedural ambient sounds (surf, breeze, rain)
  - ✅ Day ambience and night ambience
  - ✅ Rain and storm ambience
  - ✅ Seagull cues
  - ✅ Crossfading between themes
- **Critical Issue:** Current music is short repetitive loop
- **Required Tracks (60-120+ seconds each):**
  - ⏳ Main menu: "First Steps"
  - ⏳ Beach daytime: "Beyond the Shore"
  - ⏳ Tide pools: "Little Discoveries"
  - ⏳ Rocky coast: "Where the Wind Travels"
  - ⏳ Shipwreck: "Secrets Beneath the Sand"
  - ⏳ Hidden cave: "The Hidden Depths"
  - ⏳ Nighttime beach: "When the Ocean Sleeps"
  - ⏳ Grasslands at night: "A Stranger in the Grass"
  - ⏳ Tidemark: "Lights Through the Fog"
  - ⏳ Transformation: "The Keeper Returns"
  - ⏳ Post-rescue morning: "A Home Remembered"
  - ⏳ Storm: Storm-specific atmosphere
- **Requirements:**
  - Complete instrumental compositions (original 16-bit coastal adventure style)
  - Natural seamless looping
  - Smooth transitions between themes
  - Appropriate background volume
  - Separate from effects and ambience
  - Modular music manager
  - NO three-second loops, NO abrupt endings

### Sound Effects ⏳
- **Status:** PENDING (Beyond Basic Implementation)
- **Needs:**
  - Tidefinder beeps and signals
  - Shovel digging
  - Footsteps on different surfaces
  - Item collection
  - Crafting sounds
  - Equipment durability warnings
  - Discovery notifications
  - UI interactions
  - Weather sounds (enhanced)
  - Cave ambience
  - Creature audio
  - Cinematic sequence audio

---

## PHASE 13: PARTICLES & ENVIRONMENTAL LIFE 🚧

### Implemented Effects ✅
- **Status:** COMPLETE
- **Files:** `game/effects.py`, `game/world.py`, `game/bonfire.py`
- **Implemented:**
  - ✅ Beach footprints (live fading system)
  - ✅ Bonfire ember sparks
  - ✅ Dig particle effects
  - ✅ Discovery particle bursts
  - ✅ Rain droplets and splashes
  - ✅ Storm effects with lightning

### Additional Particles Needed ⏳
- **Beach:**
  - ⏳ Wave animations
  - ⏳ Sea spray
  - ⏳ Floating leaves
- **Grasslands:**
  - ⏳ Swaying tall grass
  - ⏳ Moving flowers
  - ⏳ Butterflies
  - ⏳ Small insects
  - ⏳ Wind effects
- **Night:**
  - ⏳ Fireflies
  - ⏳ Small glowing particles
  - ⏳ Subtle stars
  - ⏳ Lantern flicker
- **Rain:**
  - ✅ Droplets and splashes (implemented)
  - ⏳ Water ripples
  - ⏳ Wet surface effects
  - ⏳ Wind-blown leaves
- **Requirements:**
  - Efficient particle pooling
  - Reasonable limits
  - Don't substitute for proper environmental assets

### Wildlife and Ambient Life ⏳
- **Status:** PENDING
- **Requirements:**
  - Beach: waves, foam, crabs, seagulls, sea spray
  - Grasslands: swaying grass, butterflies, insects, wildlife
  - Tide pools: small crabs, starfish, sea life
  - World must feel alive even when player stands still

---

## PHASE 14: MISSION & PROGRESSION SYSTEMS ⏳

### Mission Framework ⏳
- **Status:** PENDING (Critical)
- **Requirements:**
  - Support for: main story quests, NPC requests, crafting objectives, boat restoration, exploration, collection missions, treasure hunts, environmental puzzles, expedition contracts
  - Mission tracker displays: current mission, objective, progress, required resources, next step
  - Completion updates: inventory, protected materials, NPC relationships, story flags, world events, unlock conditions, rewards
  - Time-based missions: some tasks require passage of time (NPC repairs overnight, recovery time, boat installations, rare events, tide opportunities)
  - Provide other activities while waiting (no forced standing around)

### First Mission: A Little Light ⏳
- **Status:** PENDING
- **Requirements:**
  - Objective: prepare for nighttime
  - Gather wood and stone from beach (easy to identify and pick up)
  - Return to workbench
  - Craft first torch
  - Tutorial explains gathering and crafting naturally
  - Contextual instructions

### Complete Campaign Structure ⏳
- **Status:** PENDING
- **Planned Chapters:**
  1. **The New Keeper:** Start home, discover journal, workbench, gather resources, craft torch, prepare for night
  2. **The Buried Signals:** Obtain Tidefinder, learn scanning, craft shovel, discover treasures, encounter cave signals, explore grasslands
  3. **The Broken Vessel:** Discover The Wayward, start restoration, help NPCs, gather components
  4. **Farwake Island:** Complete boat restoration, travel to Farwake, explore, find Tideglass Lens, unlock advanced detection
  5. **The Shorebound:** Investigate creature, discover cave clues, obtain Resonance Vial, transform monster, rescue keeper, trigger NPC reactions
  6. **The Town Beyond the Fog:** Receive distant light event, investigate signal, improve boat, discover Tidemark, meet residents, investigate archive
  7. **Echoes Beyond the Shore:** Investigate new signals, visit additional islands, complete expeditions, discover artifacts
  8. **The Uncharted Waters:** Open-ended exploration, more islands, NPC storylines, rare collectibles, boat upgrades, special events, unresolved mysteries
- **Playtime Targets:**
  - Main campaign: 3-5 hours
  - Campaign + side quests: 6-10 hours
  - Completionist: 10-15+ hours

---

## PHASE 15: SAVE SYSTEM & DATA INTEGRITY 🚧

### Core Save System ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/core_progression.py`, `game/app.py`
- **Implemented:**
  - ✅ HP and Energy
  - ✅ Materials and crafting recipes
  - ✅ Hotbar contents
  - ✅ Torch lifespan
  - ✅ Water effects state
  - ✅ Save/load integration
- **Needs Expansion:**
  - ⏳ Day and time
  - ⏳ Watch discovery state
  - ⏳ Equipment ownership, tiers, durability
  - ⏳ Flashlight condition
  - ⏳ Missions and reserved quantities
  - ⏳ NPC schedules and story states
  - ⏳ Boat condition and upgrades
  - ⏳ Discovered islands
  - ⏳ Explored map regions
  - ⏳ Collectible spawn state
  - ⏳ Collection journal
  - ⏳ Tide state
  - ⏳ Weather state
  - ⏳ World events
  - ⏳ Old keeper rescue
  - ⏳ Cutscene completion
  - ⏳ Tidemark discovery

### Save Migration ⏳
- **Status:** PENDING
- **Requirements:**
  - Implement migrations for old save formats
  - Missing new fields use safe defaults
  - Don't invalidate existing saves
  - Unique story items remain protected
  - No treasure duplication through loading/respawning
  - Completed cinematics never replay after loading

---

## PHASE 16: PERFORMANCE OPTIMIZATION ⏳

### Performance Targets ⏳
- **Status:** PENDING
- **Target:** Stable 60 FPS
- **Requirements:**
  - Preload image and audio assets
  - Cache scaled sprites
  - Cache transformed surfaces
  - Cache lighting masks
  - Reuse particle resources
  - Avoid unnecessary surface creation
  - Avoid expensive per-pixel operations every frame
  - Cull off-screen objects
  - Optimize tile rendering
  - Limit particle counts
  - Optimize NPC navigation
  - Avoid unnecessary world updates
  - Keep saving efficient
  - Use profiling to identify bottlenecks
  - Don't reduce graphics quality to avoid optimization

---

## KNOWN ISSUES & TECHNICAL DEBT

### Critical Issues 🔧
1. **Flashlight circular halo:** Current flashlight creates circular player halo - MUST be replaced with V-shaped directional beam
2. **Music loop:** Background music is short repetitive loop - needs complete 60-120 second tracks
3. **Starting equipment:** Player shouldn't start with Tidefinder/shovel/flashlight - needs proper discovery progression
4. **Watch HUD gating:** Day/Time HUD currently visible from start - should be gated by Captain's Stopped Watch discovery

### Integration Needed 🔧
1. **Opening sequence:** Need full "waking up with nothing" dialogue and no-equipment start
2. **First mission:** "A Little Light" tutorial not fully implemented
3. **Material gathering:** Beach materials (wood, stone) need proper node system
4. **Tidefinder/Shovel ownership:** Need to integrate with existing or new equipment economy system
5. **NPC integration:** Market booths need proper NPC vendors with schedules

### Visual Polish Needed 🔧
1. **Hand-drawn assets:** 45 treasure sprites currently use procedural variants - need unique pixel art
2. **Building architecture:** Structures need detailed pixel art (not geometric blocks)
3. **Player animations:** Equipment holding animations not yet implemented
4. **House interior:** Cabinet and workbench exist but interior needs full redesign

---

## TESTING STATUS

### Test Files
- ✅ `tests/test_core_progression.py` (140 tests passing)
- ✅ `tests/test_input_manager.py` (102 tests passing)
- ✅ `tests/test_marketplace.py` (exchange/shop validation)
- ✅ `tests/test_story.py` (story progression, weather, sealed door)
- ✅ `tests/test_narrative.py` (NPC dialogue, epilogue)
- ✅ Full suite: 134-140 tests passing consistently

### Manual Testing Required ⏳
- Full new game playthrough from opening
- Equipment progression flow
- Crafting and resource gathering
- NPC schedules and interactions
- Story sequence validation
- Boat restoration
- Island travel
- Cinematic sequences
- Save/load with all systems
- Performance profiling

---

## IMPLEMENTATION PRIORITY GUIDE

### IMMEDIATE (Phase 2: Starting Gameplay)
1. Add water collection, storage, and hydration effects.
2. Implement the six-slot hotbar and item selection.
3. Add the torch item, crafting flow, active lifespan, and save persistence.
4. Connect health damage to gameplay hazards and finish survival rules.
5. Expand general crafting beyond the current shovel workbench recipe.

### HIGH PRIORITY (Phase 4-6)
1. Expand Havenreach Island map (critical - world too small).
2. Build out major locations (Boat Cove, Sealed Cave, Shipwreck, and Grasslands); tide pools are implemented.
3. Place The Wayward (damaged boat) and implement its restoration stages.
4. Implement the Sealed Cave entrance and interaction.
5. Implement Tidefinder cave Easter egg (distorted signals)
6. Complete player character animations with held equipment
7. Refine the flashlight beam with smooth facing, adjustable dimensions, and obstacle occlusion.
8. Implement drowning system and shallow water
9. Implement fainting system
10. Implement Solar Still crafting and production

### MEDIUM PRIORITY (Phase 7-9)
1. Implement Captain's Stopped Watch discovery and HUD unlock
2. Implement tide system (4 states affecting world)
3. Improve weather transitions and NPC reactions
4. Implement Island Signs event notification system
5. Implement full NPC framework (schedules, movement, behavior)
6. Add named NPC vendors to market booths
7. Implement Shorebound behavior (not just visuals)
8. Implement Resonance Vial acquisition
9. Implement transformation cinematic (7-scene sequence)
10. Implement Old Keeper recovery progression

### LONG-TERM (Phase 10-13)
1. Implement boat restoration system (5 stages)
2. Create Farwake Island
3. Implement Tideglass Lens discovery
4. Implement boat travel system
5. Create "Light Beyond the Fog" event
6. Create Tidemark town (full secondary hub)
7. Create additional islands (Driftglass, Greenhollow, Greywatch, Stillward)
8. Commission/create original soundtrack (12+ tracks, 60-120 sec each)
9. Implement complete mission/quest system
10. Create all 8 campaign chapters

---

## COLLABORATION NOTES FOR AI CONTRIBUTORS

### Before Starting Work
1. Read `AGENTS.md` for project conventions
2. **Read this `DEVELOPMENT_PROGRESS.md`** for current status
3. Read `AI_CONTEXT.md` for recent changes
4. Run test suite: `py -m unittest discover -s tests`
5. Check git status: ensure working on correct branch
6. **Choose a phase/feature and mark it 🚧 IN PROGRESS** before starting

### During Implementation
1. Follow existing code patterns and architecture
2. Preserve working functionality
3. Maintain save compatibility where possible
4. Add tests for new systems
5. Update progress markers in this file
6. Don't claim completion without validation

### After Completing Work
1. Run full test suite: `py -m unittest discover -s tests`
2. Perform manual testing where appropriate
3. **UPDATE THIS FILE (DEVELOPMENT_PROGRESS.md):**
   - Change ⏳ **PENDING** → 🚧 **IN PROGRESS** when starting a feature
   - Change 🚧 **IN PROGRESS** → ✅ **COMPLETE** when fully done and tested
   - Change to 🔧 **NEEDS WORK** if implemented but has issues
   - Update the **Phase header status** (e.g., change Phase 3 from 🚧 to ✅ when all items complete)
   - Add validation notes and test counts
   - Document any known limitations
4. Add detailed entry to AI_CONTEXT.md
5. Document: files changed, what was implemented, validation results, known issues
6. Take screenshots for visual changes (store in `docs/screenshots/` if needed)
7. Commit with clear message
8. Update the "Last Updated" date at the top of this document

### Critical Reminders
- **NO circular flashlight halo** - must be V-shaped directional beam
- **NO three-second music loops** - need complete 60-120 sec tracks
- **Mystery items are NEVER sellable** - always protected
- **Tidefinder has NO manual signal mode selection** - intensity changes with distance
- **Cinematic must be animated** - not static text
- **Player starts with NOTHING** - no equipment at game opening
- **Watch gates time HUD** - don't show time before watch discovered
- **Hand-designed world** - no pure procedural generation
- **Preserve existing saves** - implement migrations

---

## FINAL CREATIVE VISION

Beachcomber should feel like a living coastal world. The player begins with nothing, gradually discovers their equipment, develops their home, builds relationships, hunts treasures, restores a boat, and explores the Hushwater Archipelago. They encounter mysterious signals, discover the grassland monster is the missing keeper, and eventually restore him. But the rescue only reveals a larger mystery.

The game rewards patience, observation, preparation, exploration, crafting, discovery, and meaningful progression. Every location should feel intentionally designed. Every NPC should feel like a person living in the world. Every major discovery should have consequences. The environment should be colorful, rich, animated, and atmospheric.

**Target:** Polished indie coastal survival and mystery RPG with recognizable world, gameplay identity, and original soundtrack.

**Playtime:** 3-15+ hours depending on completion level.

**NOT:** Short prototype with disconnected features.

---

**Document Version:** 1.0  
**Last Updated:** 2026-12-10
**Next Major Milestone:** Complete Phase 2 survival and inventory foundations, then continue Phase 4 world expansion and Wayward restoration.

---

## UPDATE LOG TEMPLATE

**When you complete work, copy this template and fill it out at the end of this section:**

```markdown
### [Date] - [Your AI Name] - [Phase X: Feature Name]

**Status Change:** ⏳/🚧/🔧 → ✅ COMPLETE

**Files Changed:**
- file1.py
- file2.py

**Implemented:**
- Feature 1
- Feature 2
- Feature 3

**Validation:**
- Test command: `py -m unittest discover -s tests`
- Test results: X tests passing
- Manual testing: [describe what you tested]

**Updated in DEVELOPMENT_PROGRESS.md:**
- [X] Changed feature status to ✅
- [X] Updated phase progress percentage
- [X] Updated "Last Updated" date
- [X] Added entry to AI_CONTEXT.md

**Known Issues/Limitations:**
- None / [describe any issues]

**Next Suggested Work:**
- [What should be done next]
```

---

## COMPLETED WORK LOG

### 2026-12-10 - Codex (GPT-6) - Progress tracker refresh and publication

**Status:** Refreshed priorities and milestone text to match the current checkout; Phase 2 remains in progress, Phase 3 is complete, and Phase 4 has started.

**Files Changed:**
- `DEVELOPMENT_PROGRESS.md` - Removed stale Phase 1-3 tasks from the immediate list, recorded current Phase 2 needs, and refreshed the next milestone date and wording.
- `AI_CONTEXT.md` - Appended this handoff.

**Validation:**
- `git diff --check` - pending.
- Existing implementation validation is recorded in the Phase 2 and Phase 4 entries above; no tests were run for this documentation and publishing task.

**Known Issues/Limitations:**
- Phase 2 water, hotbar, torch, and broader survival systems remain incomplete. Phase 4 still needs island expansion and the Wayward restoration feature.

**Next Suggested Work:**
- Continue the Phase 2 survival and inventory foundations, then build out Phase 4 locations and boat restoration.

### 2026-12-09 - Codex (GPT-6) - Phase 3: Shovel Durability and Repair

**Status Change:** Shovel durability and repair IN PROGRESS → COMPLETE; overall equipment durability remains IN PROGRESS.

**Files Changed:**
- `game/upgrades.py`
- `game/app.py`
- `game/hud.py`
- `tests/test_equipment.py`
- `DEVELOPMENT_PROGRESS.md`
- `AI_CONTEXT.md`

**Implemented:**
- Persisted shovel uses by upgrade tier: 25, 35, 45, or 60 uses.
- A successful excavation spends one use. At zero uses the shovel remains owned but cannot dig.
- Added a low-condition warning at 20% and condition displays in the gameplay HUD and upgrade shop.
- Added a tier and missing-condition based repair service, available by button or R key while the market is open.
- Tool upgrades increase maximum shovel uses and restore it; older saves default to full durability at their saved tier.

**Validation:**
- `python -m unittest tests.test_equipment tests.test_marketplace tests.test_controls tests.test_application_smoke` - 27 tests passed.
- `python -m unittest discover -s tests` - 163 tests passed.
- `git diff --check` - passed.

**Known Issues/Limitations:**
- Detector durability is not implemented because its current passive scan has no discrete completed-scan action. Shovel upgrade catalog still has four tiers; the fifth planned tier remains future work.
- No manual desktop playthrough was performed.

**Next Suggested Work:**
- Add an explicit detector scan action, then implement detector durability and repairs. Continue with the fifth shovel upgrade tier.

### 2026-12-09 - Codex (GPT-6) - Phase 2/3: Physical Starter Kit Pickup

**Status Change:** Physical starter kit IN PROGRESS → COMPLETE

**Files Changed:**
- `game/house.py`
- `game/app.py`
- `game/upgrades.py`
- `tests/test_house.py`
- `tests/test_new_game.py`
- `DEVELOPMENT_PROGRESS.md`
- `AI_CONTEXT.md`

**Implemented:**
- Drew the detector and shovel kit beside the cottage chart table and added a nearby interaction hint.
- The player collects both tools with the configured Interact action. Ownership stays locked until collection.
- Saved kit availability so an uncollected New Game kit remains available after reload; legacy saves continue to own both tools.

**Validation:**
- `python -m unittest tests.test_house` - 19 tests passed.
- `python -m unittest discover -s tests` - 158 tests passed.
- `git diff --check` - passed.
- No manual desktop playthrough was performed.

**Known Issues/Limitations:**
- Kit artwork is drawn procedurally. Equipment durability and repair are still pending.

**Next Suggested Work:**
- Implement the equipment durability and repair loop.

### 2026-12-09 - Codex (GPT-6) - Phase 2/3: Starter Equipment Handoff

**Status Change:** Starter equipment handoff IN PROGRESS → COMPLETE

**Files Changed:**
- `game/app.py`
- `game/upgrades.py`
- `tests/test_new_game.py`
- `DEVELOPMENT_PROGRESS.md`
- `AI_CONTEXT.md`

**Implemented:**
- New Game resets detector and shovel ownership to locked, then grants and saves both tools when the opening note finishes.
- Detector use and digging are gated on ownership during the handoff.
- Older upgrade saves without ownership fields retain both tools, preserving existing runs.

**Validation:**
- `python -m unittest tests.test_new_game tests.test_watch tests.test_application_smoke` - 13 tests passed.
- `python -m unittest discover -s tests` - 156 tests passed.
- `git diff --check` - passed after removing trailing whitespace from the updated date line.
- Manual desktop playthrough was not performed.

**Known Issues/Limitations:**
- The kit is a simple in-world procedural drawing. Equipment durability and repair remain unimplemented; no manual desktop playthrough was performed.

**Next Suggested Work:**
- Implement the planned equipment durability and repair loop.

### 2026-12-08 - Kiro (Claude Sonnet 4.5) - Initial Progress Tracker Creation

**Status:** Created comprehensive progress tracking document

**Files Changed:**
- DEVELOPMENT_PROGRESS.md (new)

**Implemented:**
- Complete 16-phase breakdown with status markers
- Quick reference phase overview table
- Detailed status for each subsystem
- Clear collaboration instructions for AI contributors
- Status update guidelines and templates
- Known issues and technical debt sections
- Implementation priority guide
- Testing status overview

**Purpose:**
This document helps AI collaborators understand project status and continue work systematically. It consolidates the massive master development prompt into trackable, actionable phases.

**Next Suggested Work:**
- Phase 3: Complete equipment economy (Tidefinder, Shovel, Flashlight)
- Phase 4: Havenreach world expansion (critical - map too small)
- Fix critical issues: starting equipment, watch HUD gating, V-shaped flashlight beam

