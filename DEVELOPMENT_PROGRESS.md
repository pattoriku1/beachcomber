# BEACHCOMBER: THE LAST KEEPER - DEVELOPMENT PROGRESS TRACKER

This document tracks the implementation status of the complete master development prompt. It serves as a handoff guide for AI collaborators continuing the project.

**Last Updated:** 2026-12-09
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
| 2 | Starting Gameplay | 🚧 IN PROGRESS | ~70% |
| 3 | Equipment & Economy | 🚧 IN PROGRESS | ~35% |
| 4 | World Construction | ⏳ PENDING | 0% |
| 5 | Graphics Overhaul | 🚧 IN PROGRESS | ~30% |
| 6 | Dynamic Lighting | 🚧 IN PROGRESS | ~40% |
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

**Overall Project Completion: ~30%**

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
## PHASE 3: EQUIPMENT AND ECONOMY 🚧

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
- **Files:** `game/app.py`
- **Implemented:**
  - ✅ Player starts inside home beside bed
  - ✅ Cabinet interaction to collect Keeper's Crafting Journal
  - ✅ Opening dialogue system in place
- **Needs Work:** 🔧 Full "waking up with nothing" opening sequence and initial dialogue

### Core Progression System ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/core_progression.py`, `game/app.py`, `game/hud.py`
- **Implemented:**
  - ✅ HP and Energy stats with HUD display
  - ✅ Survival bars rendering
  - ✅ Water collection and consumption effects
  - ✅ Seawater negative effects vs clean water restoration
  - ✅ Bonfire healing (gradual HP regeneration in radius)
  - ✅ Sleep recovery system
  - ✅ Save/load integration
- **Validation:** 140 tests passing
- **Test File:** `tests/test_core_progression.py`

### Six-Slot Hotbar ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/core_progression.py`, `game/hud.py`, `game/app.py`
- **Implemented:**
  - ✅ Six numbered slots (1-6 keyboard selection)
  - ✅ Selected slot highlighting
  - ✅ Item icons and quantities displayed
  - ✅ Hotbar HUD rendering
- **Needs Work:** 🔧 Equipment durability display, torch lifespan indicator, mouse wheel cycling

### Crafting System ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/core_progression.py`, `game/app.py`, `game/hud.py`, `game/house.py`
- **Implemented:**
  - ✅ Workbench interaction (E key when nearby)
  - ✅ Crafting journal/recipe discovery system
  - ✅ Crafting interface showing recipes and requirements
  - ✅ Material consumption on successful craft
  - ✅ Initial recipes: Torch (wood + stone), Bonfire (3 planks)
  - ✅ Recipe validation and ingredient checking
- **Needs Work:** 🔧 Expanded recipe catalog, blueprint system, station-specific crafting

### Torch System ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/core_progression.py`, `game/app.py`
- **Implemented:**
  - ✅ Torch crafting from wood + stone
  - ✅ 8-minute active lifespan tracking
  - ✅ Timer only decreases while equipped and lit
  - ✅ Torch extinguishes at zero lifespan
  - ✅ Save/load persistence
- **Needs Work:** 🔧 Visual flame animation, particles, warm amber lighting, handheld sprite animation

### Bonfire ✅
- **Status:** COMPLETE (Foundation)
- **Files:** `game/bonfire.py`, `game/core_progression.py`, `game/world.py`
- **Implemented:**
  - ✅ Crafting recipe (3 planks)
  - ✅ Placement system
  - ✅ Gradual HP healing within radius
  - ✅ Animated flames and ember sparks
  - ✅ Warm localized lighting
- **Needs Work:** 🔧 Fuel system (if designed), clearer fuel status display

### Flashlight ⏳
- **Status:** PENDING
- **Requirements:**
  - Purchasable from SHOP (not starting equipment)
  - F key toggle
  - V-shaped forward-facing beam (NOT circular halo)
  - Warm amber light
  - Proper directional lighting
  - Battery/condition system
- **Critical:** NO circular player halo allowed

### Water and Survival Systems 🚧
- **Status:** IN PROGRESS
- **Implemented:**
  - ✅ Water effects (clean water restores energy, seawater harms)
  - ✅ Energy consumption tracking
  - ✅ Water item types in core progression
- **Needs Implementation:**
  - ⏳ Coconut shell containers (findable, collectible)
  - ⏳ Solar Still crafting and placement
  - ⏳ Solar Still production mechanics (seawater → freshwater over time)
  - ⏳ Visible production progress
  - ⏳ Shallow water wading and drowning sequence
  - ⏳ Fainting system (preserves mission items, returns home)

### House Interior Redesign 🚧
- **Status:** IN PROGRESS
- **Files:** `game/house.py`
- **Implemented:**
  - ✅ Cabinet interaction point
  - ✅ Workbench interaction point
- **Needs Implementation:**
  - ⏳ Detailed furniture layout (bed, bedside table, desk, chair, chest)
  - ⏳ Closet/Boutique interaction (moved from market booth)
  - ⏳ Detailed wooden walls with beams and decorations
  - ⏳ Windows with curtains
  - ⏳ Shelves, paintings, photographs
  - ⏳ Individual wooden plank flooring with grain
  - ⏳ Rugs and proper lighting
  - ⏳ Make interior feel cozy and inhabited

---

## PHASE 3: EQUIPMENT AND ECONOMY 🚧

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

### Tidefinder ⏳
- **Status:** PENDING (Critical Equipment)
- **Requirements:**
  - NOT owned at game start (discovered through exploration)
  - Audio beeps, visual indicators, proximity feedback
  - Signal intensity changes with distance (NO manual mode selection)
  - Five permanent upgrade tiers (Mk. I through Mk. V)
  - Detection radius: 5→7→9→12→15 tiles
  - Upgrade costs: Starting→350→800→1500→2600 coins
  - Durability system (1 use per completed scan)
  - Cave Easter egg: strange distorted signals near sealed cave
  - Works with Tideglass Lens for advanced detection

### Shovel 🚧
- **Status:** IN PROGRESS (Critical Equipment)
- **Requirements:**
  - Craftable at workbench (planks + 3 metal scraps)
  - Five upgrade tiers with exact progression:
    1. Basic: 6 sec dig, 25 uses
    2. Reinforced: 5 sec, 35 uses (250 coins)
    3. Steel: 4 sec, 45 uses (550 coins)
    4. Tempered: 3 sec, 60 uses (1000 coins)
    5. Precision: 2 sec, 75 uses (1800 coins)
  - Left-click once initiates full dig animation
  - Character turns toward target, strikes ground, retrieves item
  - Visibly held in hand with proper alignment
  - Ground difficulty variations (soft/wet/compacted/rocky sand)
  - ✅ Durability: one use per successful excavation, persisted across saves
  - ✅ Empty shovel is unusable; HUD warns at or below 20% condition
  - ✅ Repair at UPGRADE booth, priced by tier and missing uses

### Equipment Durability System 🚧
- **Status:** IN PROGRESS (Shovel complete; detector pending)
- **Requirements:**
  - ✅ Visible shovel condition in gameplay HUD and UPGRADE booth
  - ✅ Low-condition warning at 20%; unusable at 0% without deleting the tool
  - ✅ Repair at UPGRADE booth; cost scales with tier and missing uses
  - ✅ Repairs restore full condition and are cheaper than the next shovel upgrade
  - ✅ Shovel upgrades and condition persist in existing save format
  - ⏳ Add detector scan actions, durability, and repairs

### Shop System 🚧
- **Status:** IN PROGRESS
- **Files:** `game/hud.py` (SELL interface renamed from TREASURE EXCHANGE)
- **Implemented:**
  - ✅ SELL booth functional
  - ✅ Protected mission items cannot be sold
  - ✅ Reserved quantity system for mission materials
- **Needs Implementation:**
  - ⏳ SHOP booth (flashlights, batteries, supplies, materials, containers)
  - ⏳ UPGRADE booth (Tidefinder, Shovel, future equipment upgrades)
  - ⏳ Proper booth architecture (roofs, awnings, counters, signs, merchandise)
  - ⏳ NPC vendors at each booth
  - ⏳ Shop hours and NPC schedules

### Boutique / Customization ⏳
- **Status:** PENDING
- **Requirements:**
  - Moved from market booth to closet inside player's house
  - E interaction to open
  - Hairstyles, hair colors, clothing, accessories
  - Cosmetic outfits and equipment appearances
  - No unfair gameplay advantages
  - Visual updates to player sprite
  - Purchase with coins

---

## PHASE 4: WORLD CONSTRUCTION 🚧

### Havenreach Island Expansion ⏳
- **Status:** PENDING (Critical)
- **Current:** Small basic map
- **Required:** Much larger hand-designed world with recognizable landmarks
- **Locations Needed:**
  - Player's home (coastal wooden house with yard, path)
  - Beach Market (3 booths: SELL, SHOP, UPGRADE)
  - Boat Cove (The Wayward - damaged boat on eastern shore)
  - Tide Pools (coastal pools with marine life, tide-dependent)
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

### Flashlight V-Shaped Beam ⏳
- **Status:** PENDING (Critical)
- **Requirements:**
  - Directional forward-facing V-shaped or fan-shaped beam
  - Narrow origin near player, expanding outward
  - Correct facing direction with smooth rotation
  - Adjustable range and width
  - Bright center with soft edges
  - Natural distance falloff
  - Warm amber illumination
  - Actual environmental illumination inside beam
  - Light occlusion from walls/obstacles where practical
  - **CRITICAL:** NO circular halo, NO round disk, NO radial spotlight, NO combining circular + beam
  - Use cached polygonal mask or cone texture with alpha falloff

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

### IMMEDIATE (Phase 1-3 Completion)
1. Remove starting equipment (Tidefinder, Shovel, Flashlight)
2. Implement "waking up with nothing" opening dialogue
3. Gate Day/Time HUD behind Captain's Stopped Watch discovery
4. Add beach material gathering nodes (wood, stone)
5. Implement Tidefinder discovery and ownership system
6. Implement Shovel crafting and upgrade system
7. Implement Flashlight purchase and V-SHAPED beam (remove circular halo)
8. Complete equipment durability and repair system
9. Implement SHOP and UPGRADE booths with purchase mechanics
10. Complete house interior redesign with Boutique closet

### HIGH PRIORITY (Phase 4-6)
1. Expand Havenreach Island map (critical - world too small)
2. Create all major locations (Boat Cove, Sealed Cave, Tide Pools, Shipwreck, Grasslands)
3. Place The Wayward (damaged boat)
4. Implement Sealed Cave entrance with interaction
5. Implement Tidefinder cave Easter egg (distorted signals)
6. Complete player character animations with held equipment
7. Replace flashlight with proper V-shaped directional beam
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
**Last Updated:** 2026-12-08  
**Next Major Milestone:** Complete Phase 3 (Equipment Economy) and Phase 4 (World Expansion)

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

