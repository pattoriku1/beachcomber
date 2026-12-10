"""Android-only virtual controls that emit logical gameplay actions."""

import math
import os
import sys

import pygame

from game import settings
from game.input_manager import Action


_BUTTON_ACTIONS = (Action.DIG, Action.INTERACT)
_BUTTON_LABELS = {
    Action.DIG: "DIG",
    Action.INTERACT: "USE",
}
MOBILE_CONTROLS_TEST_ENV = "BEACHCOMBER_TEST_MOBILE_CONTROLS"
MOBILE_CONTROL_SIZE_OPTIONS = ("small", "medium", "large")
MOBILE_CONTROL_OPACITY_LEVELS = (40, 60, 80, 100)
_SIZE_SCALES = {
    "small": 0.78,
    "medium": 1.0,
    "large": 1.22,
}
_LAYOUT_NAMES = ("joystick", "dig", "interact")
_LAYOUT_GAP = 14
_LAYOUT_MARGIN = 12


def is_android_environment(platform=None, environ=None):
    """Conservatively detect Android using Python-for-Android indicators."""
    platform = sys.platform if platform is None else platform
    environ = os.environ if environ is None else environ
    return platform == "android" or bool(environ.get("ANDROID_ARGUMENT"))


def is_mobile_controls_test_mode(environ=None):
    """Return whether the development-only mobile controls override is set."""
    environ = os.environ if environ is None else environ
    value = environ.get(MOBILE_CONTROLS_TEST_ENV, "").strip().lower()
    return value in {"1", "true", "yes", "on"}


def should_enable_mobile_controls(platform=None, environ=None):
    """Enable controls on Android or when explicitly requested for testing."""
    return is_android_environment(platform, environ) or is_mobile_controls_test_mode(
        environ
    )


def default_mobile_control_settings():
    """Return fresh defaults, including the original lower-corner layout."""
    width = settings.WINDOW_WIDTH
    height = settings.WINDOW_HEIGHT
    joystick_radius = min(
        82,
        round(width * 0.11),
        round(height * 0.16),
    )
    button_radius = max(28, min(44, round(height * 0.06)))
    interact_center = (width - button_radius - 22, height - button_radius - 28)
    dig_center = (
        min(
            width - 160,
            interact_center[0] - 2 * button_radius - _LAYOUT_GAP,
        ),
        interact_center[1],
    )
    return {
        "joystick_size": "medium",
        "button_size": "medium",
        "opacity": 100,
        "positions": {
            "joystick": (
                (joystick_radius + 28) / width,
                (height - joystick_radius - 24) / height,
            ),
            "dig": (dig_center[0] / width, dig_center[1] / height),
            "interact": (
                interact_center[0] / width,
                interact_center[1] / height,
            ),
        },
    }


def normalize_mobile_control_settings(data):
    """Validate persisted settings and fill omitted fields with defaults."""
    if not isinstance(data, dict):
        raise ValueError("Mobile control settings must be an object.")
    if set(data) - {"joystick_size", "button_size", "opacity", "positions"}:
        raise ValueError("Mobile control settings contain unknown options.")

    normalized = default_mobile_control_settings()
    for name in ("joystick_size", "button_size"):
        value = data.get(name, normalized[name])
        if not isinstance(value, str) or value not in MOBILE_CONTROL_SIZE_OPTIONS:
            raise ValueError(f"{name} must be small, medium, or large.")
        normalized[name] = value

    opacity = data.get("opacity", normalized["opacity"])
    if type(opacity) is not int or opacity not in MOBILE_CONTROL_OPACITY_LEVELS:
        raise ValueError("Mobile control opacity is invalid.")
    normalized["opacity"] = opacity

    positions = data.get("positions", {})
    if not isinstance(positions, dict) or set(positions) - set(_LAYOUT_NAMES):
        raise ValueError("Mobile control positions are invalid.")
    for name in _LAYOUT_NAMES:
        value = positions.get(name, normalized["positions"][name])
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            raise ValueError(f"The {name} position must have two coordinates.")
        if any(
            isinstance(coordinate, bool)
            or not isinstance(coordinate, (int, float))
            or not math.isfinite(coordinate)
            or not 0 <= coordinate <= 1
            for coordinate in value
        ):
            raise ValueError(f"The {name} position is outside the game area.")
        normalized["positions"][name] = tuple(float(v) for v in value)
    return normalized


class MobileControls:
    """Track virtual gameplay controls with an optional desktop preview."""

    def __init__(
        self,
        screen_size,
        enabled=True,
        testing_mode=False,
        control_settings=None,
    ):
        self.width, self.height = screen_size
        self.enabled = bool(enabled)
        self.testing_mode = bool(testing_mode)
        self.active = self.enabled
        self._base_joystick_radius = min(
            82,
            round(self.width * 0.11),
            round(self.height * 0.16),
        )
        self._base_button_radius = max(
            28,
            min(44, round(self.height * 0.06)),
        )
        self.control_settings = default_mobile_control_settings()
        self.opacity = self.control_settings["opacity"]
        self.joystick_radius = self._base_joystick_radius
        self.thumb_radius = max(12, round(self.joystick_radius * 0.34))
        self.thumb_travel = self.joystick_radius - self.thumb_radius
        self.dead_zone = self.joystick_radius * 0.24
        self.joystick_center = pygame.Vector2()
        self.thumb_position = pygame.Vector2()
        self.button_radius = self._base_button_radius
        self.button_centers = {}
        self._finger_roles = {}
        self._joystick_finger = None
        self._mouse_pointer_active = False
        self.layout_editing = False
        self._layout_snapshot = None
        self._layout_pointer = None
        self._dragging_control = None
        self._layout_drag_offset = pygame.Vector2()
        self._overlay = pygame.Surface(
            (self.width, self.height),
            pygame.SRCALPHA,
        )
        self.configure(
            default_mobile_control_settings()
            if control_settings is None
            else control_settings
        )

    def configure(self, control_settings):
        """Apply validated settings and recalculate visual and touch geometry."""
        self.control_settings = normalize_mobile_control_settings(
            control_settings
        )
        self.opacity = self.control_settings["opacity"]
        self.joystick_radius = max(
            24,
            round(
                self._base_joystick_radius
                * _SIZE_SCALES[self.control_settings["joystick_size"]]
            ),
        )
        self.thumb_radius = max(12, round(self.joystick_radius * 0.34))
        self.thumb_travel = self.joystick_radius - self.thumb_radius
        self.dead_zone = self.joystick_radius * 0.24
        self.button_radius = max(
            20,
            round(
                self._base_button_radius
                * _SIZE_SCALES[self.control_settings["button_size"]]
            ),
        )

        default_positions = default_mobile_control_settings()["positions"]
        configured_positions = self.control_settings["positions"]
        centers = {
            name: self._clamp_center(
                name,
                pygame.Vector2(
                    configured_positions[name][0] * self.width,
                    configured_positions[name][1] * self.height,
                ),
            )
            for name in _LAYOUT_NAMES
        }
        if not self._positions_are_valid(centers):
            centers = self._default_layout_centers()
            if configured_positions != default_positions:
                self.control_settings["positions"] = default_positions
        elif configured_positions != default_positions:
            self.control_settings["positions"] = self._normalized_positions(
                centers
            )

        self.joystick_center = centers["joystick"]
        self.button_centers = {
            Action.DIG: centers["dig"],
            Action.INTERACT: centers["interact"],
        }
        self.thumb_position = pygame.Vector2(
            self.joystick_center.x,
            self.joystick_center.y,
        )
        self.reset()

    def get_settings(self):
        """Return a validated copy suitable for persistence."""
        return normalize_mobile_control_settings(self.control_settings)

    def reset_layout(self):
        """Restore default sizes and positions while retaining opacity."""
        defaults = default_mobile_control_settings()
        defaults["opacity"] = self.opacity
        self.configure(defaults)

    def begin_layout_edit(self):
        """Enter the editor and retain a snapshot for cancellation."""
        self.layout_editing = True
        self._layout_snapshot = self.get_settings()
        self._layout_pointer = None
        self._dragging_control = None
        self.reset()

    def finish_layout_edit(self):
        """Finish editing and return the resulting layout settings."""
        self.layout_editing = False
        self._layout_snapshot = None
        self._layout_pointer = None
        self._dragging_control = None
        return self.get_settings()

    def cancel_layout_edit(self):
        """Discard edited positions and restore the entry snapshot."""
        snapshot = self._layout_snapshot
        if snapshot is not None:
            self.configure(snapshot)
        self.layout_editing = False
        self._layout_snapshot = None
        self._layout_pointer = None
        self._dragging_control = None

    def _center_for(self, name):
        if name == "joystick":
            return self.joystick_center
        return self.button_centers[
            Action.DIG if name == "dig" else Action.INTERACT
        ]

    def _radius_for(self, name):
        return (
            self.joystick_radius
            if name == "joystick"
            else self.button_radius
        )

    def _clamp_center(self, name, center):
        radius = self._radius_for(name)
        minimum_x = radius + _LAYOUT_MARGIN
        minimum_y = radius + _LAYOUT_MARGIN
        maximum_x = self.width - radius - _LAYOUT_MARGIN
        maximum_y = self.height - radius - _LAYOUT_MARGIN
        return pygame.Vector2(
            max(minimum_x, min(maximum_x, center.x)),
            max(minimum_y, min(maximum_y, center.y)),
        )

    def _default_layout_centers(self):
        joystick = pygame.Vector2(
            self.joystick_radius + 28,
            self.height - self.joystick_radius - 24,
        )
        interact = pygame.Vector2(
            self.width - self.button_radius - 22,
            self.height - self.button_radius - 28,
        )
        dig = pygame.Vector2(
            min(
                self.width - 160,
                interact.x - 2 * self.button_radius - _LAYOUT_GAP,
            ),
            interact.y,
        )
        return {
            "joystick": self._clamp_center("joystick", joystick),
            "dig": self._clamp_center("dig", dig),
            "interact": self._clamp_center("interact", interact),
        }

    def _positions_are_valid(self, centers):
        for index, name in enumerate(_LAYOUT_NAMES):
            radius = self._radius_for(name)
            center = centers[name]
            if (
                center.x < radius + _LAYOUT_MARGIN
                or center.x > self.width - radius - _LAYOUT_MARGIN
                or center.y < radius + _LAYOUT_MARGIN
                or center.y > self.height - radius - _LAYOUT_MARGIN
            ):
                return False
            for other_name in _LAYOUT_NAMES[index + 1:]:
                required_gap = (
                    radius
                    + self._radius_for(other_name)
                    + _LAYOUT_GAP
                )
                if center.distance_to(centers[other_name]) < required_gap:
                    return False
        return True

    def _normalized_positions(self, centers):
        return {
            name: (
                centers[name].x / self.width,
                centers[name].y / self.height,
            )
            for name in _LAYOUT_NAMES
        }

    def set_active(self, active):
        """Enable controls only while gameplay is accepting movement input."""
        active = self.enabled and bool(active)
        if active == self.active:
            return False
        self.active = active
        self.reset()
        return True

    def process_event(self, event):
        """Return the actions currently owned by this individual finger."""
        if not self.enabled or not self.active:
            return frozenset()

        identity = (event.touch_id, event.finger_id)
        if event.type == pygame.FINGERDOWN:
            if identity in self._finger_roles:
                return self._actions_for_finger(identity)
            position = self._event_position(event)
            if (
                self._joystick_finger is None
                and position.distance_to(self.joystick_center)
                <= self.joystick_radius
            ):
                self._finger_roles[identity] = ("joystick", None)
                self._joystick_finger = identity
                self._update_joystick(position)
                return self._actions_for_finger(identity)

            for action, center in self.button_centers.items():
                if position.distance_to(center) <= self.button_radius:
                    self._finger_roles[identity] = ("button", action)
                    return frozenset((action,))
            return frozenset()

        if event.type == pygame.FINGERMOTION:
            role = self._finger_roles.get(identity)
            if role is None:
                return frozenset()
            if role[0] == "joystick":
                self._update_joystick(self._event_position(event))
            return self._actions_for_finger(identity)

        if event.type == pygame.FINGERUP:
            role = self._finger_roles.pop(identity, None)
            if role is not None and role[0] == "joystick":
                self._joystick_finger = None
                self.thumb_position.update(self.joystick_center)
            return frozenset()

        return frozenset()

    def process_mouse_event(self, event):
        """Translate one mouse pointer on virtual controls into finger events."""
        if not self.enabled or not self.testing_mode:
            return False, None

        if self._mouse_pointer_active:
            if event.type == pygame.MOUSEMOTION:
                return True, self._mouse_as_finger_event(
                    event,
                    pygame.FINGERMOTION,
                )
            if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                if (
                    event.type == pygame.MOUSEBUTTONUP
                    and event.button == 1
                ):
                    self._mouse_pointer_active = False
                    return True, self._mouse_as_finger_event(
                        event,
                        pygame.FINGERUP,
                    )
                return True, None
            return False, None

        if (
            not self.active
            or event.type != pygame.MOUSEBUTTONDOWN
            or event.button != 1
        ):
            return False, None

        position = pygame.Vector2(event.pos)
        if self._role_at_position(position) is None:
            return False, None

        self._mouse_pointer_active = True
        return True, self._mouse_as_finger_event(event, pygame.FINGERDOWN)

    def process_layout_event(self, event):
        """Drag one control during layout editing without emitting actions."""
        if not self.layout_editing:
            return False

        if event.type == pygame.FINGERDOWN:
            if not self.enabled or self._layout_pointer is not None:
                return False
            identity = (event.touch_id, event.finger_id)
            return self._begin_layout_drag(
                "finger",
                identity,
                self._event_position(event),
            )
        if event.type in (pygame.FINGERMOTION, pygame.FINGERUP):
            identity = (event.touch_id, event.finger_id)
            if self._layout_pointer != ("finger", identity):
                return False
            self._move_layout_drag(self._event_position(event))
            if event.type == pygame.FINGERUP:
                self._end_layout_drag()
            return True

        if not self.testing_mode:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self._layout_pointer is not None:
                return False
            return self._begin_layout_drag(
                "mouse",
                1,
                pygame.Vector2(event.pos),
            )
        if self._layout_pointer == ("mouse", 1):
            if event.type == pygame.MOUSEMOTION:
                self._move_layout_drag(pygame.Vector2(event.pos))
                return True
            if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                self._move_layout_drag(pygame.Vector2(event.pos))
                self._end_layout_drag()
                return True
        return False

    def _begin_layout_drag(self, pointer_kind, pointer_id, position):
        for name in _LAYOUT_NAMES:
            center = self._center_for(name)
            if position.distance_to(center) <= self._radius_for(name):
                self._layout_pointer = (pointer_kind, pointer_id)
                self._dragging_control = name
                self._layout_drag_offset = center - position
                return True
        return False

    def _move_layout_drag(self, position):
        name = self._dragging_control
        if name is None:
            return
        center = self._clamp_center(
            name,
            position + self._layout_drag_offset,
        )
        centers = {
            control_name: self._center_for(control_name)
            for control_name in _LAYOUT_NAMES
        }
        centers[name] = center
        if not self._positions_are_valid(centers):
            return
        if name == "joystick":
            self.joystick_center = center
            self.thumb_position.update(center)
        else:
            action = Action.DIG if name == "dig" else Action.INTERACT
            self.button_centers[action] = center
        self.control_settings["positions"] = self._normalized_positions(
            centers
        )

    def _end_layout_drag(self):
        self._layout_pointer = None
        self._dragging_control = None

    def draw(self, screen, font, preview=False, editing=False):
        """Draw the translucent joystick and action buttons when active."""
        if not preview and (not self.enabled or not self.active):
            return

        self._overlay.fill((0, 0, 0, 0))
        center = self._rounded_position(self.joystick_center)
        pygame.draw.circle(
            self._overlay,
            (28, 48, 52, 126),
            center,
            self.joystick_radius,
        )
        pygame.draw.circle(
            self._overlay,
            (235, 221, 185, 190),
            center,
            self.joystick_radius,
            3,
        )
        pygame.draw.circle(
            self._overlay,
            (238, 185, 95, 220),
            self._rounded_position(self.thumb_position),
            self.thumb_radius,
        )
        pygame.draw.circle(
            self._overlay,
            (255, 246, 215, 220),
            self._rounded_position(self.thumb_position),
            self.thumb_radius,
            2,
        )
        if editing:
            pygame.draw.circle(
                self._overlay,
                (246, 210, 135, 230),
                center,
                self.joystick_radius + 5,
                2,
            )

        pressed_actions = {
            action
            for role, action in self._finger_roles.values()
            if role == "button"
        }
        for action in _BUTTON_ACTIONS:
            button_center = self._rounded_position(self.button_centers[action])
            fill = (
                (232, 139, 68, 210)
                if action in pressed_actions
                else (28, 48, 52, 145)
            )
            pygame.draw.circle(
                self._overlay,
                fill,
                button_center,
                self.button_radius,
            )
            pygame.draw.circle(
                self._overlay,
                (255, 238, 197, 210),
                button_center,
                self.button_radius,
                3,
            )

        self._overlay.set_alpha(round(255 * self.opacity / 100))
        screen.blit(self._overlay, (0, 0))
        label_alpha = round(255 * self.opacity / 100)
        if editing:
            label = font.render("MOVE", True, (255, 248, 226))
            label.set_alpha(label_alpha)
            screen.blit(
                label,
                label.get_rect(
                    center=(
                        center[0],
                        center[1] - self.joystick_radius // 2,
                    )
                ),
            )
        for action in _BUTTON_ACTIONS:
            label = font.render(
                _BUTTON_LABELS[action],
                True,
                (255, 248, 226),
            )
            label.set_alpha(label_alpha)
            screen.blit(
                label,
                label.get_rect(center=self._rounded_position(self.button_centers[action])),
            )

    def reset(self):
        """Release all finger ownership and center the joystick thumb."""
        self._finger_roles.clear()
        self._joystick_finger = None
        self.thumb_position.update(self.joystick_center)

    def _role_at_position(self, position):
        if (
            self._joystick_finger is None
            and position.distance_to(self.joystick_center)
            <= self.joystick_radius
        ):
            return ("joystick", None)
        for action, center in self.button_centers.items():
            if position.distance_to(center) <= self.button_radius:
                return ("button", action)
        return None

    def _actions_for_finger(self, identity):
        role = self._finger_roles.get(identity)
        if role is None:
            return frozenset()
        if role[0] == "button":
            return frozenset((role[1],))
        return self._joystick_actions()

    def _event_position(self, event):
        return pygame.Vector2(event.x * self.width, event.y * self.height)

    def _mouse_as_finger_event(self, event, event_type):
        relative = getattr(event, "rel", (0, 0))
        return pygame.event.Event(
            event_type,
            touch_id=-1,
            finger_id=-1,
            x=event.pos[0] / self.width,
            y=event.pos[1] / self.height,
            dx=relative[0] / self.width,
            dy=relative[1] / self.height,
        )

    def _update_joystick(self, position):
        offset = position - self.joystick_center
        if offset.length() > self.thumb_travel:
            offset.scale_to_length(self.thumb_travel)
        self.thumb_position.update(self.joystick_center + offset)

    def _joystick_actions(self):
        offset = self.thumb_position - self.joystick_center
        if offset.length() <= self.dead_zone:
            return frozenset()

        actions = set()
        if abs(offset.x) > abs(offset.y) * 0.414:
            actions.add(
                Action.MOVE_LEFT if offset.x < 0 else Action.MOVE_RIGHT
            )
        if abs(offset.y) > abs(offset.x) * 0.414:
            actions.add(
                Action.MOVE_UP if offset.y < 0 else Action.MOVE_DOWN
            )
        return frozenset(actions)

    @staticmethod
    def _rounded_position(position):
        return round(position.x), round(position.y)
