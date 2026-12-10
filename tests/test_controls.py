"""Tests for configurable keyboard bindings and their settings UI."""

import json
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
from game.collection import CollectionBook
from game.core_progression import CoreProgression
from game.customization import CosmeticWardrobe
from game.house import HouseProgress
from game.input_manager import (
    Action,
    BindingCaptureStatus,
    DEFAULT_KEY_BINDINGS,
    InputManager,
    default_key_bindings,
    display_action_binding,
    display_key_name,
    serialize_key_bindings,
)
from game.hud import draw_dialogue_box, draw_expanded_map, draw_game_hud
from game.preferences import GamePreferences
from game.story import StoryJournal
from game.upgrades import UpgradeManager


class KeyboardBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def test_default_and_custom_bindings_drive_logical_movement(self):
        manager = InputManager()
        self.assertEqual(manager.key_bindings, DEFAULT_KEY_BINDINGS)

        manager.set_binding(Action.MOVE_LEFT, pygame.K_q)
        manager.process_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q)
        )

        self.assertEqual(manager.movement_vector(), pygame.Vector2(-1, 0))
        self.assertFalse(manager.is_held(Action.MOVE_RIGHT))

    def test_duplicate_and_reserved_keys_are_rejected(self):
        manager = InputManager()
        with self.assertRaisesRegex(ValueError, "already assigned"):
            manager.set_binding(Action.MOVE_LEFT, pygame.K_d)
        with self.assertRaisesRegex(ValueError, "reserved"):
            manager.set_binding(Action.MOVE_LEFT, pygame.K_RETURN)

    def test_capture_can_be_cancelled_without_changing_the_binding(self):
        manager = InputManager()
        original = manager.binding_for(Action.OPEN_BONFIRE)
        manager.begin_binding_capture(Action.OPEN_BONFIRE)

        event = manager.process_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)
        )

        self.assertEqual(
            event.binding_capture_status,
            BindingCaptureStatus.CANCELLED,
        )
        self.assertEqual(manager.binding_for(Action.OPEN_BONFIRE), original)
        self.assertIsNone(manager.capturing_action)

    def test_capture_rejects_duplicates_then_assigns_without_gameplay_input(self):
        manager = InputManager()
        manager.begin_binding_capture(Action.MOVE_LEFT)

        duplicate = manager.process_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d)
        )
        self.assertEqual(
            duplicate.binding_capture_status,
            BindingCaptureStatus.REJECTED,
        )
        self.assertEqual(manager.capturing_action, Action.MOVE_LEFT)

        assigned = manager.process_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q)
        )
        self.assertEqual(
            assigned.binding_capture_status,
            BindingCaptureStatus.ASSIGNED,
        )
        self.assertEqual(assigned.pressed_actions, frozenset())
        self.assertEqual(manager.movement_vector(), pygame.Vector2())

        manager.process_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q)
        )
        self.assertEqual(manager.movement_vector(), pygame.Vector2(-1, 0))

    def test_preferences_save_load_and_restore_custom_bindings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            preferences = GamePreferences(path)
            manager = InputManager()
            manager.set_binding(Action.MOVE_LEFT, pygame.K_q)
            manager.set_binding(Action.DIG, pygame.K_f)
            preferences.set_key_bindings(manager.key_bindings)
            preferences.save()

            reloaded = GamePreferences(path)
            self.assertEqual(
                reloaded.key_bindings[Action.MOVE_LEFT],
                (pygame.K_q,),
            )
            reloaded_manager = InputManager(reloaded.key_bindings)
            self.assertEqual(
                display_action_binding(Action.DIG, reloaded_manager.key_bindings),
                "F",
            )

            reloaded.restore_default_key_bindings()
            restored = GamePreferences(path)
            self.assertEqual(restored.key_bindings, DEFAULT_KEY_BINDINGS)
            self.assertEqual(
                display_action_binding(
                    Action.DIG,
                    InputManager(restored.key_bindings).key_bindings,
                ),
                "SPACE",
            )

    def test_control_hints_track_default_custom_and_restored_bindings(self):
        manager = InputManager()
        self.assertEqual(
            display_action_binding(Action.DIG, manager.key_bindings),
            "SPACE",
        )
        self.assertEqual(
            display_action_binding(Action.MOVE_LEFT, manager.key_bindings),
            "A / LEFT ARROW",
        )
        self.assertEqual(display_key_name(pygame.K_RETURN), "ENTER")

        font = pygame.font.Font(None, 24)

        class RecordingFont:
            def __init__(self):
                self.rendered = []

            def render(self, text, *args, **kwargs):
                self.rendered.append(text)
                return font.render(text, *args, **kwargs)

            def size(self, text):
                return font.size(text)

            def get_linesize(self):
                return font.get_linesize()

        def hud_labels(key_bindings):
            screen = pygame.Surface(
                (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
            )
            recording_font = RecordingFont()
            draw_game_hud(
                screen,
                recording_font,
                "",
                0,
                0,
                0,
                1,
                0,
                10,
                0.0,
                key_bindings=key_bindings,
            )
            return recording_font.rendered

        self.assertTrue(
            any("SPACE: Dig" in text for text in hud_labels(manager.key_bindings))
        )

        manager.set_binding(Action.DIG, pygame.K_f)
        manager.process_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f)
        )
        self.assertTrue(manager.is_held(Action.DIG))
        self.assertTrue(
            any("F: Dig" in text for text in hud_labels(manager.key_bindings))
        )

        manager.reset_bindings()
        self.assertTrue(
            any("SPACE: Dig" in text for text in hud_labels(manager.key_bindings))
        )

        long_binding_manager = InputManager()
        for action, key in (
            (Action.PAUSE, pygame.K_PAGEUP),
            (Action.OPEN_INVENTORY, pygame.K_PAGEDOWN),
            (Action.OPEN_JOURNAL, pygame.K_BACKSPACE),
            (Action.INTERACT, pygame.K_LEFTBRACKET),
            (Action.OPEN_BONFIRE, pygame.K_RIGHTBRACKET),
            (Action.DIG, pygame.K_BACKSLASH),
        ):
            long_binding_manager.set_binding(action, key)
        rendered_lines = hud_labels(long_binding_manager.key_bindings)
        self.assertTrue(
            all(
                font.size(text)[0] <= settings.WINDOW_WIDTH - 40
                for text in rendered_lines
            )
        )

    def test_contextual_map_and_dialogue_hints_use_custom_bindings(self):
        manager = InputManager()
        manager.set_binding(Action.INTERACT, pygame.K_q)
        manager.set_binding(Action.DIG, pygame.K_f)
        manager.set_binding(Action.OPEN_MAP, pygame.K_t)

        font = pygame.font.Font(None, 24)

        class RecordingFont:
            def __init__(self):
                self.rendered = []

            def render(self, text, *args, **kwargs):
                self.rendered.append(text)
                return font.render(text, *args, **kwargs)

            def size(self, text):
                return font.size(text)

            def get_linesize(self):
                return font.get_linesize()

        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        recording_font = RecordingFont()
        draw_game_hud(
            screen,
            recording_font,
            "",
            0,
            0,
            0,
            1,
            0,
            10,
            0.0,
            nearby_house=True,
            key_bindings=manager.key_bindings,
        )
        self.assertIn(
            "Walk through the doorway to enter your beach cottage",
            recording_font.rendered,
        )

        dialogue = SimpleNamespace(
            speaker="Guide",
            page_number=1,
            pages=("First page", "Second page"),
            visible_text="First page",
            text="First page",
            typing_complete=True,
        )
        recording_font.rendered.clear()
        draw_dialogue_box(
            screen,
            recording_font,
            recording_font,
            dialogue,
            key_bindings=manager.key_bindings,
        )
        self.assertTrue(
            any(
                "Q / F / ENTER / Click: Continue" in text
                for text in recording_font.rendered
            )
        )

        recording_font.rendered.clear()
        with patch(
            "game.hud.get_game_font",
            return_value=recording_font,
        ):
            draw_expanded_map(
                screen,
                pygame.Rect(0, 0, 100, 100),
                pygame.Vector2(50, 50),
                0.0,
                key_bindings=manager.key_bindings,
            )
        self.assertIn("Release T to close", recording_font.rendered)

    def test_old_settings_without_bindings_load_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text(
                json.dumps(
                    {
                        "version": 1,
                        "master_volume": 0.7,
                        "sfx_volume": 0.6,
                        "ambient_volume": 0.5,
                        "monster_volume": 0.4,
                        "muted": False,
                    }
                ),
                encoding="utf-8",
            )

            preferences = GamePreferences(path)

            self.assertEqual(preferences.key_bindings, DEFAULT_KEY_BINDINGS)
            self.assertFalse(preferences.key_bindings_invalid)

    def test_invalid_or_duplicate_saved_bindings_fall_back_to_defaults(self):
        for invalid_value in ("not-a-key", pygame.K_d):
            with self.subTest(invalid_value=invalid_value):
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / "settings.json"
                    serialized = serialize_key_bindings(DEFAULT_KEY_BINDINGS)
                    serialized[Action.MOVE_LEFT.value] = [invalid_value]
                    if invalid_value == pygame.K_d:
                        serialized[Action.MOVE_RIGHT.value] = [pygame.K_d]
                    path.write_text(
                        json.dumps(
                            {
                                "version": 1,
                                "master_volume": 0.3,
                                "sfx_volume": 0.8,
                                "ambient_volume": 0.55,
                                "monster_volume": 0.8,
                                "muted": False,
                                "key_bindings": serialized,
                            }
                        ),
                        encoding="utf-8",
                    )

                    preferences = GamePreferences(path)

                    self.assertEqual(
                        preferences.key_bindings,
                        DEFAULT_KEY_BINDINGS,
                    )
                    self.assertTrue(preferences.key_bindings_invalid)
                    self.assertEqual(preferences.master_volume, 0.3)

    def test_settings_menu_capture_cancel_rebind_and_restore_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            save_root = Path(folder)
            paths = {
                "collection": save_root / "collection.json",
                "core_progression": save_root / "core_progression.json",
                "house": save_root / "house.json",
                "story": save_root / "story.json",
                "upgrades": save_root / "upgrades.json",
                "cosmetics": save_root / "cosmetics.json",
                "settings": save_root / "settings.json",
            }
            frame = {"index": -1}
            custom_saved_bindings = []
            cancel_snapshot = []
            events_by_frame = {
                0: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)],
                1: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)],
                2: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)],
                3: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)],
                4: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                11: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                12: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                13: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)],
                15: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                16: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_q)],
                17: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)],
                18: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                19: [
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)
                    for _ in range(14)
                ],
                20: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
                21: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)],
                22: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)],
                23: [pygame.event.Event(pygame.QUIT)],
            }
            for index in range(5, 11):
                events_by_frame[index] = [
                    pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN)
                ]

            def next_events():
                frame["index"] += 1
                return events_by_frame.get(frame["index"], [])

            class Clock:
                def tick(self, frame_rate):
                    if frame_rate != settings.FPS:
                        raise AssertionError("Unexpected application frame rate.")
                    return 16

            def store_factory(store_class, name):
                return lambda: store_class(paths[name])

            real_draw_controls = beachcomber_app.draw_controls_menu

            def observe_controls(*args, **kwargs):
                bindings = args[5]
                capturing_action = args[6]
                if frame["index"] == 13:
                    cancel_snapshot.append(
                        (capturing_action, dict(bindings))
                    )
                if bindings[Action.MOVE_LEFT] == (pygame.K_q,):
                    custom_saved_bindings.append(
                        GamePreferences(paths["settings"]).key_bindings
                    )
                return real_draw_controls(*args, **kwargs)

            replacements = {
                "CollectionBook": store_factory(CollectionBook, "collection"),
                "CoreProgression": store_factory(CoreProgression, "core_progression"),
                "HouseProgress": store_factory(HouseProgress, "house"),
                "StoryJournal": store_factory(StoryJournal, "story"),
                "UpgradeManager": store_factory(UpgradeManager, "upgrades"),
                "CosmeticWardrobe": store_factory(CosmeticWardrobe, "cosmetics"),
                "GamePreferences": store_factory(GamePreferences, "settings"),
                "draw_controls_menu": observe_controls,
            }

            with ExitStack() as patches:
                for name, replacement in replacements.items():
                    patches.enter_context(
                        patch.object(beachcomber_app, name, replacement)
                    )
                patches.enter_context(patch.object(pygame.time, "Clock", Clock))
                patches.enter_context(
                    patch.object(pygame.event, "get", side_effect=next_events)
                )
                try:
                    beachcomber_app.run()
                    self.assertFalse(pygame.get_init())
                finally:
                    pygame.init()

            self.assertEqual(cancel_snapshot[0][0], None)
            self.assertEqual(
                cancel_snapshot[0][1][Action.MOVE_LEFT],
                DEFAULT_KEY_BINDINGS[Action.MOVE_LEFT],
            )
            self.assertTrue(custom_saved_bindings)
            self.assertEqual(
                custom_saved_bindings[0][Action.MOVE_LEFT],
                (pygame.K_q,),
            )
            self.assertEqual(
                GamePreferences(paths["settings"]).key_bindings,
                DEFAULT_KEY_BINDINGS,
            )


if __name__ == "__main__":
    unittest.main()
