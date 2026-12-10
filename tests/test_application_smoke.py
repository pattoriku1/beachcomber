"""Headless end-to-end checks for the app loop and story-record artwork."""

import os
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import app as beachcomber_app
from game import settings
from game.bonfire import BonfireSystem
from game.collection import CollectionBook
from game.core_progression import CoreProgression
from game.customization import CosmeticWardrobe
from game.day_night import DayNightCycle
from game.house import HouseProgress
from game.locations import LOCATION_IDS
from game.narrative import HISTORICAL_RECORDS_BY_ID, STORY_NPCS
from game.night_monster import NightMonster
from game.player import Player
from game.preferences import GamePreferences
from game.sand_snake import SandSnake
from game.session import GameSession
from game.story import StoryJournal
from game.treasure import TREASURE_CATALOG, Treasure, TreasureField
from game.upgrades import UpgradeManager
from game.world import BeachWorld


class ApplicationSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_record_artwork_is_visible_and_interactable(self):
        world = BeachWorld(Player().rect)
        world.set_unlocked_locations(LOCATION_IDS)

        for record_id in ("inhabitants_inscription", "sealed_record"):
            record = HISTORICAL_RECORDS_BY_ID[record_id]
            rect = pygame.Rect(*record.rect)
            overlapping_props = [
                item
                for item in world.objects
                if getattr(item, "location_id", None) == record.location_id
                and getattr(item, "record_id", None) is None
                and item.rect.colliderect(rect)
            ]
            self.assertEqual(overlapping_props, [], record_id)
            self.assertEqual(world.nearby_historical_record(rect), record)

        notebook = HISTORICAL_RECORDS_BY_ID["research_notebook"]
        vines = next(item for item in world.objects if item.kind == "ruins_vines")
        self.assertTrue(pygame.Rect(*notebook.rect).colliderect(vines.rect))
        self.assertGreater(
            pygame.Rect(*notebook.rect).bottom,
            vines.rect.bottom,
        )

    def test_main_loop_runs_gameplay_interactions_and_shutdown(self):
        with tempfile.TemporaryDirectory() as folder:
            save_root = Path(folder)
            players, initial_positions, worlds, fields, fires, sessions, cycles = (
                [],
                [],
                [],
                [],
                [],
                [],
                [],
            )
            state = {
                "frame": -1,
                "moved_player": None,
                "journal_opened": False,
                "npc_dialogue_opened": False,
                "night_market_phase": None,
                "market_rejected": False,
                "bonfire_built": False,
                "force_attack": True,
                "attack_reaction_seen": False,
                "force_death": False,
                "death_events": 0,
            }

            def position_player(player, center):
                x = round(
                    center[0]
                    - settings.PLAYER_COLLISION_OFFSET[0]
                    - settings.PLAYER_COLLISION_WIDTH / 2
                )
                y = round(
                    center[1]
                    - settings.PLAYER_COLLISION_OFFSET[1]
                    - settings.PLAYER_COLLISION_HEIGHT / 2
                )
                player.position.update(x, y)
                player.rect.topleft = (x, y)
                player.collision_rect.topleft = (
                    x + settings.PLAYER_COLLISION_OFFSET[0],
                    y + settings.PLAYER_COLLISION_OFFSET[1],
                )

            def make_player():
                player = Player()
                players.append(player)
                initial_positions.append(player.position.copy())
                return player

            def make_world(*args):
                world = BeachWorld(*args)
                worlds.append(world)
                return world

            def make_field(count, player_rect, world_bounds, obstacles):
                self.assertEqual(count, settings.TREASURE_COUNT)
                field = TreasureField(
                    0,
                    player_rect,
                    world_bounds,
                    obstacles,
                )
                field.treasures.append(
                    Treasure(
                        pygame.Vector2(players[-1].collision_rect.center),
                        TREASURE_CATALOG[0],
                        "Working",
                        12,
                    )
                )
                fields.append(field)
                return field

            def make_fire_system(world):
                fire_system = BonfireSystem(world)
                fires.append(fire_system)
                return fire_system

            def make_session():
                session = GameSession()
                sessions.append(session)
                return session

            def make_cycle(**kwargs):
                kwargs["start_hour"] = 17.99
                kwargs["day_duration_seconds"] = 10
                cycle = DayNightCycle(**kwargs)
                cycles.append(cycle)
                return cycle

            def store_factory(store_class, filename):
                def create_store():
                    store = store_class(save_root / filename)
                    if store_class is UpgradeManager:
                        # Keep the app-loop smoke test fast; tier timing and
                        # progression are covered by the equipment tests.
                        current_upgrade = store.current_upgrade
                        store.current_upgrade = lambda key: (
                            SimpleNamespace(level=1, value=0.3, price=0)
                            if key == "shovel"
                            else current_upgrade(key)
                        )
                    return store

                return create_store

            class Clock:
                def __init__(self):
                    self.ticks = iter((1000, 1000, *([16] * 48)))

                def tick(self, frame_rate):
                    self.assert_frame_rate(frame_rate)
                    return next(self.ticks)

                @staticmethod
                def assert_frame_rate(frame_rate):
                    if frame_rate != settings.FPS:
                        raise AssertionError("Unexpected application frame rate.")

            def next_events():
                frame = state["frame"] + 1
                state["frame"] = frame
                player = players[-1] if players else None
                world = worlds[0] if worlds else None

                if frame == 1 and player is not None:
                    state["attack_reaction_seen"] = player.hit_timer > 0
                elif frame == 3 and player is not None:
                    state["moved_player"] = player.position.copy()
                    position_player(player, STORY_NPCS[1].position)
                elif frame == 5 and player is not None and world is not None:
                    position_player(
                        player,
                        world.market_locations[0].counter_rect.center,
                    )
                    state["night_market_phase"] = cycles[0].phase
                elif frame == 6 and player is not None and fires:
                    fire_system = fires[0]
                    fire_system.driftwood = fire_system.BUILD_COST
                    fire_position = next(
                        (
                            (x, y)
                            for y in range(
                                settings.BEACH_OBJECT_MIN_Y + 45,
                                settings.BEACH_ZONE_BOTTOM - 40,
                                35,
                            )
                            for x in range(80, settings.WORLD_WIDTH - 80, 45)
                            if fire_system.can_place((x, y))
                        ),
                        None,
                    )
                    self.assertIsNotNone(fire_position)
                    offsets = {
                        "up": (0, -64),
                        "down": (0, 64),
                        "left": (-64, 0),
                        "right": (64, 0),
                    }
                    offset = offsets[player.animation.pose.direction]
                    position_player(
                        player,
                        (
                            fire_position[0] - offset[0],
                            fire_position[1] - offset[1],
                        ),
                    )
                elif frame == 8 and fires:
                    state["bonfire_built"] = (
                        len(fires[0].bonfires) == 1
                        and fires[0].bonfires[0].burning
                    )
                    state["force_death"] = True
                elif frame == 42:
                    self.assertEqual(sessions[0].end_reason, "caught")

                events = {
                    0: [
                        pygame.event.Event(
                            pygame.KEYDOWN,
                            key=pygame.K_RETURN,
                        ),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE),
                    ],
                    1: [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_SPACE),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j),
                    ],
                    2: [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_j),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RIGHT),
                    ],
                    3: [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_RIGHT),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
                    ],
                    4: [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_ESCAPE),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
                    ],
                    5: [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_e),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e),
                    ],
                    6: pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b),
                    7: pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                    42: [
                        pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN),
                        pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN),
                    ],
                    43: pygame.event.Event(pygame.QUIT),
                }
                event = events.get(frame)
                if event is None:
                    return []
                return event if isinstance(event, list) else [event]

            real_draw_story = beachcomber_app.draw_story_journal
            real_draw_dialogue = beachcomber_app.draw_dialogue_box
            real_draw_hud = beachcomber_app.draw_game_hud

            def draw_story(*args, **kwargs):
                state["journal_opened"] = True
                return real_draw_story(*args, **kwargs)

            def draw_dialogue(*args, **kwargs):
                state["npc_dialogue_opened"] = True
                return real_draw_dialogue(*args, **kwargs)

            def draw_hud(*args, **kwargs):
                state["market_rejected"] |= (
                    args[2] == "The marketplace is closed until sunrise."
                )
                return real_draw_hud(*args, **kwargs)

            def monster_update(
                monster,
                delta_time,
                is_night,
                player_rect,
                survival_days=0,
                protected_areas=(),
                safe_areas=(),
            ):
                self.assertIsInstance(monster, NightMonster)
                self.assertGreaterEqual(delta_time, 0)
                self.assertIsNotNone(player_rect)
                self.assertGreaterEqual(survival_days, 0)
                self.assertIsNotNone(protected_areas)
                self.assertIsNotNone(safe_areas)
                if state["force_attack"]:
                    state["force_attack"] = False
                    monster.attack_timer = NightMonster.ATTACK_SECONDS
                if is_night and state["force_death"]:
                    state["force_death"] = False
                    state["death_events"] += 1
                    return True
                return False

            def snake_update(
                snake,
                delta_time,
                is_night,
                player_rect,
                survival_days=0,
                safe_areas=(),
            ):
                self.assertIsInstance(snake, SandSnake)
                self.assertGreaterEqual(delta_time, 0)
                self.assertIsNotNone(player_rect)
                self.assertGreaterEqual(survival_days, 0)
                self.assertIsNotNone(safe_areas)
                self.assertIsInstance(is_night, bool)
                return False

            stores = (
                ("CollectionBook", CollectionBook, "collection.json"),
                ("CoreProgression", CoreProgression, "core_progression.json"),
                ("StoryJournal", StoryJournal, "story.json"),
                ("UpgradeManager", UpgradeManager, "upgrades.json"),
                ("CosmeticWardrobe", CosmeticWardrobe, "cosmetics.json"),
                ("HouseProgress", HouseProgress, "house.json"),
                ("GamePreferences", GamePreferences, "settings.json"),
            )
            replacements = {
                name: store_factory(store_class, filename)
                for name, store_class, filename in stores
            }
            replacements.update(
                {
                    "Player": make_player,
                    "BeachWorld": make_world,
                    "TreasureField": make_field,
                    "BonfireSystem": make_fire_system,
                    "GameSession": make_session,
                    "DayNightCycle": make_cycle,
                    "draw_story_journal": draw_story,
                    "draw_dialogue_box": draw_dialogue,
                    "draw_game_hud": draw_hud,
                }
            )

            with ExitStack() as patches:
                for name, replacement in replacements.items():
                    patches.enter_context(
                        patch.object(beachcomber_app, name, replacement)
                    )
                patches.enter_context(
                    patch.object(
                        beachcomber_app.NightMonster,
                        "update",
                        new=monster_update,
                    )
                )
                patches.enter_context(
                    patch.object(SandSnake, "update", new=snake_update)
                )
                patches.enter_context(
                    patch.object(pygame.time, "Clock", Clock)
                )
                patches.enter_context(
                    patch.object(pygame.event, "get", side_effect=next_events)
                )
                try:
                    beachcomber_app.run()
                    self.assertFalse(pygame.get_init())
                finally:
                    pygame.init()

            self.assertEqual(len(sessions), 2)
            self.assertEqual(sessions[0].end_reason, "caught")
            self.assertIsNone(sessions[1].end_reason)
            self.assertEqual(state["death_events"], 1)
            self.assertGreater(
                state["moved_player"].x,
                initial_positions[1].x,
            )
            self.assertTrue(state["journal_opened"])
            self.assertTrue(state["npc_dialogue_opened"])
            self.assertEqual(state["night_market_phase"], "night")
            self.assertTrue(state["market_rejected"])
            self.assertTrue(state["bonfire_built"])
            self.assertTrue(state["attack_reaction_seen"])
            self.assertEqual(sessions[0].treasures_collected, 1)

            collection = CollectionBook(save_root / "collection.json")
            self.assertEqual(collection.quantity(TREASURE_CATALOG[0].index), 1)
            progression = UpgradeManager(save_root / "upgrades.json")
            self.assertEqual(len(progression.carried_treasures), 1)


if __name__ == "__main__":
    unittest.main()
