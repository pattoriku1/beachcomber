"""Tests for physical-key translation into logical input actions."""

import unittest

import pygame

from game.input_manager import (
    Action,
    DEFAULT_KEY_BINDINGS,
    InputManager,
    deserialize_key_bindings,
    serialize_key_bindings,
)


class InputManagerTests(unittest.TestCase):
    def setUp(self):
        self.input_manager = InputManager()

    @staticmethod
    def key_event(event_type, key):
        return pygame.event.Event(event_type, key=key)

    def test_keyboard_bindings_map_to_logical_actions(self):
        event = self.input_manager.process_event(
            self.key_event(pygame.KEYDOWN, pygame.K_e)
        )

        self.assertEqual(event.pressed_actions, {Action.INTERACT})
        self.assertTrue(self.input_manager.is_held(Action.INTERACT))

    def test_legacy_saved_bindings_default_the_new_scan_action(self):
        legacy = serialize_key_bindings(DEFAULT_KEY_BINDINGS)
        legacy.pop(Action.SCAN.value)

        restored = deserialize_key_bindings(legacy)

        self.assertEqual(restored, DEFAULT_KEY_BINDINGS)

    def test_gameplay_keys_map_to_their_actions(self):
        bindings = (
            (pygame.K_SPACE, Action.DIG),
            (pygame.K_TAB, Action.OPEN_MAP),
            (pygame.K_m, Action.TOGGLE_MINIMAP),
            (pygame.K_F3, Action.TOGGLE_DEBUG),
            (pygame.K_i, Action.OPEN_INVENTORY),
            (pygame.K_j, Action.OPEN_JOURNAL),
            (pygame.K_b, Action.OPEN_BONFIRE),
            (pygame.K_ESCAPE, Action.PAUSE),
        )

        for key, action in bindings:
            with self.subTest(key=key):
                manager = InputManager()
                event = manager.process_event(
                    self.key_event(pygame.KEYDOWN, key)
                )
                self.assertEqual(event.pressed_actions, {action})

    def test_movement_actions_remain_held_until_key_release(self):
        self.input_manager.process_event(
            self.key_event(pygame.KEYDOWN, pygame.K_a)
        )
        self.assertEqual(
            self.input_manager.movement_vector(),
            pygame.Vector2(-1, 0),
        )

        self.input_manager.process_event(
            self.key_event(pygame.KEYUP, pygame.K_a)
        )
        self.assertEqual(
            self.input_manager.movement_vector(),
            pygame.Vector2(0, 0),
        )

    def test_multiple_movement_keys_combine_and_alias_release_is_safe(self):
        for key in (pygame.K_a, pygame.K_LEFT, pygame.K_w, pygame.K_d):
            self.input_manager.process_event(
                self.key_event(pygame.KEYDOWN, key)
            )

        self.assertEqual(
            self.input_manager.movement_vector(),
            pygame.Vector2(0, -1),
        )

        self.input_manager.process_event(
            self.key_event(pygame.KEYUP, pygame.K_a)
        )
        self.assertEqual(
            self.input_manager.movement_vector(),
            pygame.Vector2(0, -1),
        )
        self.input_manager.process_event(
            self.key_event(pygame.KEYUP, pygame.K_LEFT)
        )
        self.assertEqual(
            self.input_manager.movement_vector(),
            pygame.Vector2(1, -1),
        )

    def test_one_time_action_does_not_repeat_while_key_is_held(self):
        first = self.input_manager.process_event(
            self.key_event(pygame.KEYDOWN, pygame.K_i)
        )
        repeated = self.input_manager.process_event(
            self.key_event(pygame.KEYDOWN, pygame.K_i)
        )

        self.assertEqual(first.pressed_actions, {Action.OPEN_INVENTORY})
        self.assertEqual(repeated.pressed_actions, set())
        self.assertTrue(self.input_manager.was_pressed(Action.OPEN_INVENTORY))

        self.input_manager.begin_frame()
        self.assertFalse(self.input_manager.was_pressed(Action.OPEN_INVENTORY))
        self.assertTrue(self.input_manager.is_held(Action.OPEN_INVENTORY))

    def test_key_release_reports_action_release_and_clears_held_state(self):
        self.input_manager.process_event(
            self.key_event(pygame.KEYDOWN, pygame.K_ESCAPE)
        )
        released = self.input_manager.process_event(
            self.key_event(pygame.KEYUP, pygame.K_ESCAPE)
        )

        self.assertEqual(released.released_actions, {Action.PAUSE})
        self.assertFalse(self.input_manager.is_held(Action.PAUSE))
        self.assertTrue(self.input_manager.was_released(Action.PAUSE))

    def test_clear_resets_keyboard_and_mouse_state(self):
        self.input_manager.process_event(
            self.key_event(pygame.KEYDOWN, pygame.K_SPACE)
        )
        self.input_manager.process_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(20, 30),
            )
        )

        self.input_manager.clear()

        self.assertEqual(self.input_manager.movement_vector(), pygame.Vector2())
        self.assertFalse(self.input_manager.is_held(Action.DIG))
        self.assertEqual(self.input_manager.mouse_buttons, set())
        self.assertIsNone(self.input_manager.mouse_position)

    def test_mouse_events_remain_available_to_existing_ui_handling(self):
        self.input_manager.process_event(
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(20, 30))
        )
        self.assertEqual(self.input_manager.mouse_position, (20, 30))
        self.assertEqual(self.input_manager.mouse_buttons, {1})

        self.input_manager.process_event(
            pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=(24, 35))
        )
        self.assertEqual(self.input_manager.mouse_position, (24, 35))
        self.assertEqual(self.input_manager.mouse_buttons, set())


if __name__ == "__main__":
    unittest.main()
