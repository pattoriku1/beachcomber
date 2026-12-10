"""Tests for Android touch input and virtual control layouts."""

import json
import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from game import settings
from game.input_manager import Action, InputManager
from game.menus import (
    MOBILE_CONTROLS_OPTIONS,
    draw_mobile_controls_layout_editor,
    draw_mobile_controls_menu,
    mobile_controls_layout_button_rects,
    mobile_controls_option_rects,
)
from game.mobile_controls import (
    MOBILE_CONTROLS_TEST_ENV,
    MobileControls,
    default_mobile_control_settings,
    is_android_environment,
    is_mobile_controls_test_mode,
    normalize_mobile_control_settings,
    should_enable_mobile_controls,
)
from game.preferences import GamePreferences


class MobileControlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    def make_touch_event(
        self,
        event_type,
        finger_id,
        position,
        touch_id=0,
    ):
        return pygame.event.Event(
            event_type,
            touch_id=touch_id,
            finger_id=finger_id,
            x=position[0] / settings.WINDOW_WIDTH,
            y=position[1] / settings.WINDOW_HEIGHT,
            dx=0.0,
            dy=0.0,
        )

    def make_manager(self, enabled=True):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=enabled,
        )
        manager = InputManager()
        manager.set_touch_handler(controls.process_event, controls.reset)
        return manager, controls

    def test_configure_copies_joystick_center_for_thumb(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
        )
        original_center = pygame.Vector2(
            controls.joystick_center.x,
            controls.joystick_center.y,
        )

        self.assertEqual(controls.thumb_position, original_center)
        self.assertIsNot(controls.thumb_position, controls.joystick_center)

        controls.thumb_position.x += 1
        self.assertEqual(controls.joystick_center, original_center)

    def process_mouse_event(self, controls, manager, event):
        consumed, touch_event = controls.process_mouse_event(event)
        if touch_event is not None:
            return consumed, manager.process_event(touch_event)
        return consumed, None

    def test_joystick_dead_zone_direction_diagonal_and_release(self):
        manager, controls = self.make_manager()
        center = controls.joystick_center
        finger_id = 11

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                finger_id,
                center + (controls.dead_zone * 0.5, 0),
            )
        )
        self.assertEqual(manager.movement_vector(), pygame.Vector2())

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERMOTION,
                finger_id,
                center + (-controls.joystick_radius * 0.75, 0),
            )
        )
        self.assertEqual(manager.movement_vector(), pygame.Vector2(-1, 0))
        self.assertLessEqual(
            controls.thumb_position.distance_to(center),
            controls.thumb_travel,
        )

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERMOTION,
                finger_id,
                center + (-50, -50),
            )
        )
        self.assertEqual(manager.movement_vector(), pygame.Vector2(-1, -1))

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERUP,
                finger_id,
                center + (-50, -50),
            )
        )
        self.assertEqual(manager.movement_vector(), pygame.Vector2())
        self.assertEqual(controls.thumb_position, center)

    def test_joystick_and_buttons_support_simultaneous_fingers(self):
        manager, controls = self.make_manager()
        joystick_finger = (0, 21)
        dig_finger_one = (0, 22)
        dig_finger_two = (1, 22)
        interact_finger = (0, 23)

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                joystick_finger[1],
                controls.joystick_center + (-50, 0),
                joystick_finger[0],
            )
        )
        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                dig_finger_one[1],
                controls.button_centers[Action.DIG],
                dig_finger_one[0],
            )
        )
        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                dig_finger_two[1],
                controls.button_centers[Action.DIG],
                dig_finger_two[0],
            )
        )
        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                interact_finger[1],
                controls.button_centers[Action.INTERACT],
                interact_finger[0],
            )
        )

        self.assertEqual(manager.movement_vector(), pygame.Vector2(-1, 0))
        self.assertTrue(manager.is_held(Action.DIG))
        self.assertTrue(manager.is_held(Action.INTERACT))

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERUP,
                dig_finger_one[1],
                controls.button_centers[Action.DIG],
                dig_finger_one[0],
            )
        )
        self.assertTrue(manager.is_held(Action.DIG))
        self.assertEqual(manager.movement_vector(), pygame.Vector2(-1, 0))

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERUP,
                joystick_finger[1],
                controls.joystick_center,
                joystick_finger[0],
            )
        )
        self.assertEqual(manager.movement_vector(), pygame.Vector2())
        self.assertTrue(manager.is_held(Action.DIG))

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERUP,
                dig_finger_two[1],
                controls.button_centers[Action.DIG],
                dig_finger_two[0],
            )
        )
        self.assertFalse(manager.is_held(Action.DIG))
        self.assertTrue(manager.is_held(Action.INTERACT))

    def test_non_owner_finger_does_not_change_joystick_state(self):
        manager, controls = self.make_manager()
        joystick_center = controls.joystick_center
        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                31,
                joystick_center + (-50, 0),
            )
        )
        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                32,
                joystick_center + (50, 0),
            )
        )
        manager.process_event(
            self.make_touch_event(
                pygame.FINGERUP,
                32,
                joystick_center + (50, 0),
            )
        )

        self.assertEqual(manager.movement_vector(), pygame.Vector2(-1, 0))

    def test_action_button_emits_one_press_until_released(self):
        manager, controls = self.make_manager()
        center = controls.button_centers[Action.INTERACT]

        pressed = manager.process_event(
            self.make_touch_event(pygame.FINGERDOWN, 35, center)
        )
        self.assertEqual(pressed.pressed_actions, {Action.INTERACT})

        held = manager.process_event(
            self.make_touch_event(
                pygame.FINGERMOTION,
                35,
                center + (8, 0),
            )
        )
        self.assertFalse(held.pressed_actions)
        self.assertTrue(manager.is_held(Action.INTERACT))

        released = manager.process_event(
            self.make_touch_event(pygame.FINGERUP, 35, center)
        )
        self.assertEqual(released.released_actions, {Action.INTERACT})
        self.assertFalse(manager.is_held(Action.INTERACT))

    def test_reset_and_focus_loss_clear_touch_keyboard_and_mouse_state(self):
        manager, controls = self.make_manager()
        joystick_center = controls.joystick_center
        dig_center = controls.button_centers[Action.DIG]
        for event in (
            self.make_touch_event(
                pygame.FINGERDOWN,
                41,
                joystick_center + (-50, 0),
            ),
            self.make_touch_event(pygame.FINGERDOWN, 42, dig_center),
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d),
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(30, 40),
            ),
        ):
            manager.process_event(event)

        manager.clear()
        self.assertEqual(manager.movement_vector(), pygame.Vector2())
        self.assertFalse(manager.is_held(Action.DIG))
        self.assertEqual(controls.thumb_position, joystick_center)
        self.assertFalse(controls._finger_roles)

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                43,
                joystick_center + (50, 0),
            )
        )
        manager.process_event(
            pygame.event.Event(pygame.WINDOWFOCUSLOST)
        )
        self.assertEqual(manager.movement_vector(), pygame.Vector2())
        self.assertFalse(controls._finger_roles)
        self.assertEqual(controls.thumb_position, joystick_center)
        self.assertEqual(manager.mouse_buttons, set())

    def test_disabled_controls_are_hidden_and_desktop_input_still_works(self):
        manager, controls = self.make_manager(enabled=False)
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        screen.fill((17, 29, 41))
        controls.draw(screen, pygame.font.Font(None, 22))
        for position in (
            controls.joystick_center,
            controls.button_centers[Action.DIG],
        ):
            pixel = (round(position.x), round(position.y))
            self.assertEqual(screen.get_at(pixel)[:3], (17, 29, 41))

        manager.process_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                51,
                controls.joystick_center + (50, 0),
            )
        )
        self.assertEqual(manager.movement_vector(), pygame.Vector2())

        keyboard_event = manager.process_event(
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_e)
        )
        manager.process_event(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(30, 40),
            )
        )
        self.assertEqual(keyboard_event.pressed_actions, {Action.INTERACT})
        self.assertEqual(manager.mouse_buttons, {1})

    def test_android_detection_uses_platform_and_android_environment(self):
        self.assertTrue(is_android_environment("android", {}))
        self.assertTrue(
            is_android_environment(
                "linux",
                {"ANDROID_ARGUMENT": "/data/user/0/game"},
            )
        )
        self.assertFalse(is_android_environment("win32", {}))
        self.assertFalse(is_android_environment("linux", {}))

    def test_control_layout_fits_fixed_game_window(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=True,
        )
        circles = [
            (controls.joystick_center, controls.joystick_radius),
            *(
                (center, controls.button_radius)
                for center in controls.button_centers.values()
            ),
        ]
        for center, radius in circles:
            self.assertGreaterEqual(center.x - radius, 0)
            self.assertGreaterEqual(center.y - radius, 0)
            self.assertLessEqual(center.x + radius, settings.WINDOW_WIDTH)
            self.assertLessEqual(center.y + radius, settings.WINDOW_HEIGHT)

    def test_mobile_controls_menus_render_within_the_game_window(self):
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        font = pygame.font.Font(None, 26)
        small_font = pygame.font.Font(None, 20)
        title_font = pygame.font.Font(None, 40)
        draw_mobile_controls_menu(
            screen,
            font,
            small_font,
            title_font,
            0,
            default_mobile_control_settings(),
        )
        draw_mobile_controls_layout_editor(
            screen,
            font,
            small_font,
            title_font,
        )
        for rect in (
            *mobile_controls_option_rects(),
            *mobile_controls_layout_button_rects(),
        ):
            self.assertGreaterEqual(rect.left, 0)
            self.assertGreaterEqual(rect.top, 0)
            self.assertLessEqual(rect.right, settings.WINDOW_WIDTH)
            self.assertLessEqual(rect.bottom, settings.WINDOW_HEIGHT)
        self.assertEqual(len(MOBILE_CONTROLS_OPTIONS), 6)

    def test_mobile_control_defaults_and_size_choices_update_hitboxes(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            testing_mode=True,
        )
        defaults = default_mobile_control_settings()
        self.assertEqual(controls.get_settings(), defaults)
        manager = InputManager()
        manager.set_touch_handler(controls.process_event, controls.reset)
        previous_joystick_radius = 0
        previous_button_radius = 0

        for size in ("small", "medium", "large"):
            control_settings = controls.get_settings()
            control_settings["joystick_size"] = size
            control_settings["button_size"] = size
            controls.configure(control_settings)
            self.assertGreater(controls.joystick_radius, previous_joystick_radius)
            self.assertGreater(controls.button_radius, previous_button_radius)
            previous_joystick_radius = controls.joystick_radius
            previous_button_radius = controls.button_radius

            joystick_center = controls.joystick_center
            manager.process_event(
                self.make_touch_event(
                    pygame.FINGERDOWN,
                    61,
                    joystick_center + (controls.joystick_radius - 1, 0),
                )
            )
            self.assertEqual(manager.movement_vector(), pygame.Vector2(1, 0))
            manager.process_event(
                self.make_touch_event(
                    pygame.FINGERUP,
                    61,
                    joystick_center,
                )
            )

            dig_center = controls.button_centers[Action.DIG]
            manager.process_event(
                self.make_touch_event(
                    pygame.FINGERDOWN,
                    62,
                    dig_center + (controls.button_radius - 1, 0),
                )
            )
            self.assertTrue(manager.is_held(Action.DIG))
            manager.process_event(
                self.make_touch_event(
                    pygame.FINGERUP,
                    62,
                    dig_center,
                )
            )
            mouse_position = (
                round(dig_center.x + controls.button_radius - 1),
                round(dig_center.y),
            )
            consumed, touch_event = controls.process_mouse_event(
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=mouse_position,
                )
            )
            self.assertTrue(consumed)
            manager.process_event(touch_event)
            self.assertTrue(manager.is_held(Action.DIG))
            _, touch_event = controls.process_mouse_event(
                pygame.event.Event(
                    pygame.MOUSEBUTTONUP,
                    button=1,
                    pos=mouse_position,
                )
            )
            manager.process_event(touch_event)
            self.assertFalse(manager.is_held(Action.DIG))

    def test_opacity_levels_apply_to_control_rendering_only(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
        )
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        font = pygame.font.Font(None, 22)
        background = (17, 29, 41)
        center = controls.button_centers[Action.DIG]
        sample = (
            round(center.x + controls.button_radius * 0.5),
            round(center.y),
        )
        sample_colors = {}
        for opacity in (40, 60, 80, 100):
            control_settings = controls.get_settings()
            control_settings["opacity"] = opacity
            controls.configure(control_settings)
            screen.fill(background)
            controls.draw(screen, font)
            sample_colors[opacity] = screen.get_at(sample)[:3]

        self.assertGreater(
            sum(abs(value - background[index]) for index, value in enumerate(
                sample_colors[100]
            )),
            sum(abs(value - background[index]) for index, value in enumerate(
                sample_colors[40]
            )),
        )

    def test_custom_positions_are_persisted_and_respected(self):
        control_settings = default_mobile_control_settings()
        control_settings["positions"] = {
            "joystick": (0.25, 0.55),
            "dig": (0.72, 0.62),
            "interact": (0.91, 0.62),
        }
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            control_settings=control_settings,
        )

        self.assertAlmostEqual(controls.joystick_center.x, 0.25 * settings.WINDOW_WIDTH)
        self.assertAlmostEqual(controls.joystick_center.y, 0.55 * settings.WINDOW_HEIGHT)
        self.assertAlmostEqual(
            controls.button_centers[Action.DIG].x,
            0.72 * settings.WINDOW_WIDTH,
        )
        self.assertAlmostEqual(
            controls.button_centers[Action.INTERACT].x,
            0.91 * settings.WINDOW_WIDTH,
        )
        self.assertGreaterEqual(
            controls.button_centers[Action.INTERACT].distance_to(
                controls.button_centers[Action.DIG]
            ),
            controls.button_radius * 2 + 14,
        )

    def test_layout_drag_clamps_bounds_prevents_overlap_and_emits_no_actions(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=True,
        )
        manager = InputManager()
        manager.set_touch_handler(controls.process_event, controls.reset)
        controls.begin_layout_edit()

        joystick_center = controls.joystick_center.copy()
        self.assertTrue(
            controls.process_layout_event(
                self.make_touch_event(
                    pygame.FINGERDOWN,
                    71,
                    joystick_center,
                )
            )
        )
        self.assertTrue(
            controls.process_layout_event(
                self.make_touch_event(
                    pygame.FINGERMOTION,
                    71,
                    (-100, -100),
                )
            )
        )
        self.assertGreaterEqual(
            controls.joystick_center.x,
            controls.joystick_radius + 12,
        )
        self.assertGreaterEqual(
            controls.joystick_center.y,
            controls.joystick_radius + 12,
        )
        self.assertFalse(manager.is_held(Action.MOVE_LEFT))
        self.assertFalse(manager.is_held(Action.DIG))

        controls.process_layout_event(
            self.make_touch_event(
                pygame.FINGERUP,
                71,
                (-100, -100),
            )
        )
        dig_center = controls.button_centers[Action.DIG].copy()
        interact_center = controls.button_centers[Action.INTERACT].copy()
        controls.process_layout_event(
            self.make_touch_event(
                pygame.FINGERDOWN,
                72,
                dig_center,
            )
        )
        controls.process_layout_event(
            self.make_touch_event(
                pygame.FINGERMOTION,
                72,
                interact_center,
            )
        )
        self.assertEqual(controls.button_centers[Action.DIG], dig_center)
        self.assertGreaterEqual(
            controls.button_centers[Action.DIG].distance_to(
                controls.button_centers[Action.INTERACT]
            ),
            controls.button_radius * 2 + 14,
        )
        controls.cancel_layout_edit()

    def test_mouse_layout_drag_is_available_only_in_testing_mode(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=True,
            testing_mode=True,
        )
        controls.begin_layout_edit()
        original = controls.button_centers[Action.INTERACT].copy()
        self.assertTrue(
            controls.process_layout_event(
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=(round(original.x), round(original.y)),
                )
            )
        )
        self.assertTrue(
            controls.process_layout_event(
                pygame.event.Event(
                    pygame.MOUSEMOTION,
                    pos=(round(original.x - 100), round(original.y - 100)),
                    rel=(-100, -100),
                    buttons=(1, 0, 0),
                )
            )
        )
        self.assertNotEqual(
            controls.button_centers[Action.INTERACT],
            original,
        )
        self.assertTrue(
            controls.process_layout_event(
                pygame.event.Event(
                    pygame.MOUSEBUTTONUP,
                    button=1,
                    pos=(round(original.x - 100), round(original.y - 100)),
                )
            )
        )
        controls.cancel_layout_edit()

        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=True,
            testing_mode=False,
        )
        controls.begin_layout_edit()
        original = controls.button_centers[Action.INTERACT].copy()
        self.assertFalse(
            controls.process_layout_event(
                pygame.event.Event(
                    pygame.MOUSEBUTTONDOWN,
                    button=1,
                    pos=(round(original.x), round(original.y)),
                )
            )
        )
        self.assertEqual(controls.button_centers[Action.INTERACT], original)

    def test_cancel_layout_edit_restores_positions(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=True,
        )
        original_settings = controls.get_settings()
        controls.begin_layout_edit()
        center = controls.button_centers[Action.DIG].copy()
        controls.process_layout_event(
            self.make_touch_event(pygame.FINGERDOWN, 81, center)
        )
        controls.process_layout_event(
            self.make_touch_event(
                pygame.FINGERMOTION,
                81,
                center + (-100, -100),
            )
        )
        controls.process_layout_event(
            self.make_touch_event(
                pygame.FINGERUP,
                81,
                center + (-100, -100),
            )
        )
        controls.cancel_layout_edit()
        self.assertEqual(controls.get_settings(), original_settings)

    def test_preferences_load_save_defaults_and_invalid_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            preferences = GamePreferences(path)
            defaults = default_mobile_control_settings()
            self.assertEqual(preferences.mobile_control_settings, defaults)
            self.assertFalse(preferences.mobile_control_settings_invalid)

            customized = normalize_mobile_control_settings(
                {
                    "joystick_size": "small",
                    "button_size": "large",
                    "opacity": 60,
                    "positions": {
                        "joystick": (0.25, 0.55),
                        "dig": (0.72, 0.62),
                        "interact": (0.91, 0.62),
                    },
                }
            )
            preferences.set_mobile_control_settings(customized)
            preferences.save()
            reloaded = GamePreferences(path)
            self.assertEqual(reloaded.mobile_control_settings, customized)
            self.assertEqual(reloaded.key_bindings, preferences.key_bindings)

            reloaded.restore_default_mobile_control_layout()
            reset = GamePreferences(path)
            self.assertEqual(
                reset.mobile_control_settings["joystick_size"],
                "medium",
            )
            self.assertEqual(
                reset.mobile_control_settings["button_size"],
                "medium",
            )
            self.assertEqual(
                reset.mobile_control_settings["positions"],
                defaults["positions"],
            )
            self.assertEqual(reset.mobile_control_settings["opacity"], 60)

            invalid_data = json.loads(path.read_text(encoding="utf-8"))
            invalid_data["mobile_controls"] = {
                "joystick_size": "gigantic",
                "button_size": "medium",
                "opacity": 60,
            }
            path.write_text(json.dumps(invalid_data), encoding="utf-8")
            invalid = GamePreferences(path)
            self.assertEqual(invalid.mobile_control_settings, defaults)
            self.assertTrue(invalid.mobile_control_settings_invalid)

    def test_missing_mobile_settings_fields_use_defaults(self):
        defaults = default_mobile_control_settings()
        partial = normalize_mobile_control_settings(
            {"joystick_size": "small"}
        )
        self.assertEqual(partial["joystick_size"], "small")
        self.assertEqual(partial["button_size"], defaults["button_size"])
        self.assertEqual(partial["opacity"], defaults["opacity"])
        self.assertEqual(partial["positions"], defaults["positions"])

    def test_legacy_settings_receive_mobile_defaults(self):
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
            self.assertEqual(
                preferences.mobile_control_settings,
                default_mobile_control_settings(),
            )
            self.assertFalse(preferences.mobile_control_settings_invalid)

    def test_development_override_is_opt_in_and_preserves_android_detection(self):
        enabled_environment = {MOBILE_CONTROLS_TEST_ENV: "1"}
        disabled_environment = {MOBILE_CONTROLS_TEST_ENV: "0"}

        self.assertFalse(is_mobile_controls_test_mode({}))
        self.assertFalse(should_enable_mobile_controls("win32", {}))
        self.assertTrue(is_mobile_controls_test_mode(enabled_environment))
        self.assertTrue(
            should_enable_mobile_controls("win32", enabled_environment)
        )
        self.assertFalse(is_mobile_controls_test_mode(disabled_environment))
        self.assertFalse(
            should_enable_mobile_controls("win32", disabled_environment)
        )
        self.assertTrue(should_enable_mobile_controls("android", {}))
        self.assertTrue(
            should_enable_mobile_controls(
                "linux",
                {"ANDROID_ARGUMENT": "/data/user/0/game"},
            )
        )

    def test_mouse_simulates_one_joystick_pointer_and_returns_to_center(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=True,
            testing_mode=True,
        )
        manager = InputManager()
        manager.set_touch_handler(controls.process_event, controls.reset)
        center = controls.joystick_center

        consumed, _ = self.process_mouse_event(
            controls,
            manager,
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=(round(center.x), round(center.y)),
            ),
        )
        self.assertTrue(consumed)

        consumed, _ = self.process_mouse_event(
            controls,
            manager,
            pygame.event.Event(
                pygame.MOUSEMOTION,
                pos=(round(center.x - 50), round(center.y)),
                rel=(-50, 0),
                buttons=(1, 0, 0),
            ),
        )
        self.assertTrue(consumed)
        self.assertEqual(manager.movement_vector(), pygame.Vector2(-1, 0))
        self.assertLessEqual(
            controls.thumb_position.distance_to(center),
            controls.thumb_travel,
        )

        consumed, _ = self.process_mouse_event(
            controls,
            manager,
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=tuple(controls.button_centers[Action.DIG]),
            ),
        )
        self.assertTrue(consumed)
        self.assertFalse(manager.is_held(Action.DIG))

        consumed, _ = self.process_mouse_event(
            controls,
            manager,
            pygame.event.Event(
                pygame.MOUSEBUTTONUP,
                button=1,
                pos=(round(center.x - 50), round(center.y)),
            ),
        )
        self.assertTrue(consumed)
        self.assertEqual(manager.movement_vector(), pygame.Vector2())
        self.assertEqual(controls.thumb_position, center)

    def test_mouse_simulates_action_button_press_and_release(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=True,
            testing_mode=True,
        )
        manager = InputManager()
        manager.set_touch_handler(controls.process_event, controls.reset)
        action = Action.INTERACT
        center = controls.button_centers[action]
        screen = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
        )
        font = pygame.font.Font(None, 22)
        sample = (
            round(center.x + controls.button_radius * 0.5),
            round(center.y),
        )

        screen.fill((17, 29, 41))
        controls.draw(screen, font)
        unpressed_color = screen.get_at(sample)

        consumed, input_event = self.process_mouse_event(
            controls,
            manager,
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                button=1,
                pos=tuple(center),
            ),
        )
        self.assertTrue(consumed)
        self.assertEqual(input_event.pressed_actions, {action})
        self.assertTrue(manager.is_held(action))
        screen.fill((17, 29, 41))
        controls.draw(screen, font)
        pressed_color = screen.get_at(sample)
        self.assertNotEqual(pressed_color, unpressed_color)

        consumed, input_event = self.process_mouse_event(
            controls,
            manager,
            pygame.event.Event(
                pygame.MOUSEBUTTONUP,
                button=1,
                pos=tuple(center),
            ),
        )
        self.assertTrue(consumed)
        self.assertEqual(input_event.released_actions, {action})
        self.assertFalse(manager.is_held(action))

    def test_mouse_simulation_is_disabled_outside_development_mode(self):
        controls = MobileControls(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            enabled=True,
            testing_mode=False,
        )
        manager = InputManager()
        manager.set_touch_handler(controls.process_event, controls.reset)
        event = pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            button=1,
            pos=(
                round(controls.joystick_center.x),
                round(controls.joystick_center.y),
            ),
        )

        consumed, touch_event = self.process_mouse_event(
            controls,
            manager,
            event,
        )
        self.assertFalse(consumed)
        self.assertIsNone(touch_event)

        manager.process_event(event)
        self.assertEqual(manager.mouse_buttons, {1})
        self.assertEqual(manager.movement_vector(), pygame.Vector2())


if __name__ == "__main__":
    unittest.main()
