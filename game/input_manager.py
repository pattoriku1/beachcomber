"""Translate physical input events into device-independent game actions."""

from dataclasses import dataclass
from enum import Enum

import pygame


class Action(str, Enum):
    MOVE_LEFT = "move_left"
    MOVE_RIGHT = "move_right"
    MOVE_UP = "move_up"
    MOVE_DOWN = "move_down"
    INTERACT = "interact"
    DIG = "dig"
    SCAN = "scan"
    TOGGLE_FLASHLIGHT = "toggle_flashlight"
    OPEN_MAP = "open_map"
    TOGGLE_MINIMAP = "toggle_minimap"
    TOGGLE_DEBUG = "toggle_debug"
    OPEN_INVENTORY = "open_inventory"
    OPEN_JOURNAL = "open_journal"
    OPEN_BONFIRE = "open_bonfire"
    PAUSE = "pause"


CONTROL_ACTIONS = (
    Action.MOVE_LEFT,
    Action.MOVE_RIGHT,
    Action.MOVE_UP,
    Action.MOVE_DOWN,
    Action.INTERACT,
    Action.DIG,
    Action.SCAN,
    Action.TOGGLE_FLASHLIGHT,
    Action.OPEN_MAP,
    Action.TOGGLE_MINIMAP,
    Action.OPEN_INVENTORY,
    Action.OPEN_JOURNAL,
    Action.OPEN_BONFIRE,
    Action.PAUSE,
)


DEFAULT_KEY_BINDINGS = {
    Action.MOVE_LEFT: (pygame.K_a, pygame.K_LEFT),
    Action.MOVE_RIGHT: (pygame.K_d, pygame.K_RIGHT),
    Action.MOVE_UP: (pygame.K_w, pygame.K_UP),
    Action.MOVE_DOWN: (pygame.K_s, pygame.K_DOWN),
    Action.INTERACT: (pygame.K_e,),
    Action.DIG: (pygame.K_SPACE,),
    Action.SCAN: (pygame.K_F4,),
    Action.TOGGLE_FLASHLIGHT: (pygame.K_l,),
    Action.OPEN_MAP: (pygame.K_TAB,),
    Action.TOGGLE_MINIMAP: (pygame.K_m,),
    Action.TOGGLE_DEBUG: (pygame.K_F3,),
    Action.OPEN_INVENTORY: (pygame.K_i,),
    Action.OPEN_JOURNAL: (pygame.K_j,),
    Action.OPEN_BONFIRE: (pygame.K_b,),
    Action.PAUSE: (pygame.K_ESCAPE,),
}

SUPPORTED_REBIND_KEYS = frozenset(
    [
        *(getattr(pygame, f"K_{key}") for key in "abcdefghijklmnopqrstuvwxyz"),
        *(getattr(pygame, f"K_{key}") for key in "0123456789"),
        *(getattr(pygame, f"K_F{key}") for key in range(1, 13)),
        pygame.K_SPACE,
        pygame.K_ESCAPE,
        pygame.K_F3,
        pygame.K_TAB,
        pygame.K_LEFT,
        pygame.K_RIGHT,
        pygame.K_UP,
        pygame.K_DOWN,
        pygame.K_BACKSPACE,
        pygame.K_DELETE,
        pygame.K_INSERT,
        pygame.K_HOME,
        pygame.K_END,
        pygame.K_PAGEUP,
        pygame.K_PAGEDOWN,
        pygame.K_COMMA,
        pygame.K_PERIOD,
        pygame.K_SLASH,
        pygame.K_BACKSLASH,
        pygame.K_MINUS,
        pygame.K_EQUALS,
        pygame.K_LEFTBRACKET,
        pygame.K_RIGHTBRACKET,
        pygame.K_SEMICOLON,
        pygame.K_QUOTE,
        pygame.K_BACKQUOTE,
    ]
)

_RESERVED_KEY_ACTIONS = {
    pygame.K_ESCAPE: Action.PAUSE,
    pygame.K_SPACE: Action.DIG,
    pygame.K_F3: Action.TOGGLE_DEBUG,
}
_RESERVED_UI_KEYS = frozenset((pygame.K_RETURN, pygame.K_KP_ENTER))
_DISPLAY_KEY_NAMES = {
    pygame.K_RETURN: "ENTER",
    pygame.K_KP_ENTER: "NUMPAD ENTER",
    pygame.K_ESCAPE: "ESC",
    pygame.K_LEFT: "LEFT ARROW",
    pygame.K_RIGHT: "RIGHT ARROW",
    pygame.K_UP: "UP ARROW",
    pygame.K_DOWN: "DOWN ARROW",
}


class BindingCaptureStatus(str, Enum):
    WAITING = "waiting"
    ASSIGNED = "assigned"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass(frozen=True)
class InputEvent:
    """Actions that began or ended during one physical input event."""

    pressed_actions: frozenset[Action] = frozenset()
    released_actions: frozenset[Action] = frozenset()
    binding_capture_status: BindingCaptureStatus | None = None
    binding_action: Action | None = None
    binding_message: str | None = None


def default_key_bindings():
    """Return a mutable copy of the default physical-key bindings."""
    return {
        action: tuple(keys)
        for action, keys in DEFAULT_KEY_BINDINGS.items()
    }


def normalize_key_bindings(bindings):
    """Merge and validate a binding mapping, raising on unusable input."""
    normalized = default_key_bindings()
    for action, keys in bindings.items():
        action = Action(action)
        if isinstance(keys, int) and not isinstance(keys, bool):
            keys = (keys,)
        try:
            normalized[action] = tuple(keys)
        except TypeError as error:
            raise ValueError("A key binding must contain key codes.") from error

    assigned_keys = {}
    for action, keys in normalized.items():
        if not keys:
            raise ValueError(f"{action.value} must have at least one key.")
        if action == Action.TOGGLE_DEBUG and keys != DEFAULT_KEY_BINDINGS[action]:
            raise ValueError("The debug key cannot be customized here.")
        for key in keys:
            if type(key) is int and key in _RESERVED_UI_KEYS:
                raise ValueError("That key is reserved for menu controls.")
            if type(key) is not int or key not in SUPPORTED_REBIND_KEYS:
                raise ValueError("That key is unsupported for gameplay binding.")
            reserved_action = _RESERVED_KEY_ACTIONS.get(key)
            if reserved_action is not None and reserved_action != action:
                raise ValueError("That key is reserved for another action.")
            if key in assigned_keys:
                owner = assigned_keys[key]
                raise ValueError(
                    f"That key is already assigned to "
                    f"{owner.value.replace('_', ' ')}."
                )
            assigned_keys[key] = action
    return normalized


def serialize_key_bindings(bindings):
    """Return validated bindings in the JSON-friendly settings format."""
    normalized = normalize_key_bindings(bindings)
    return {
        action.value: list(keys)
        for action, keys in normalized.items()
    }


def deserialize_key_bindings(data):
    """Decode and validate the optional key-binding settings section."""
    action_names = {action.value: action for action in Action}
    legacy_names = set(action_names) - {Action.SCAN.value}
    older_names = legacy_names - {Action.TOGGLE_FLASHLIGHT.value}
    if not isinstance(data, dict) or set(data) not in (
        set(action_names),
        legacy_names,
        older_names,
    ):
        raise ValueError("The saved key bindings have an invalid format.")

    bindings = dict(DEFAULT_KEY_BINDINGS)
    for name, action in action_names.items():
        if name not in data:
            continue
        keys = data[name]
        if not isinstance(keys, list) or not all(
            type(key) is int for key in keys
        ):
            raise ValueError("The saved key bindings have an invalid format.")
        bindings[action] = tuple(keys)
    return normalize_key_bindings(bindings)


def display_key_name(key):
    """Return a concise, readable label for a key code."""
    return _DISPLAY_KEY_NAMES.get(key, pygame.key.name(key).upper())


def display_action_binding(action, bindings=None):
    """Format the configured keys for an action as a readable label."""
    action = Action(action)
    if bindings is None:
        bindings = DEFAULT_KEY_BINDINGS
    return " / ".join(
        display_key_name(key) for key in bindings[action]
    )


class InputManager:
    """Track physical input and expose stable, logical action states."""

    def __init__(self, key_bindings=None):
        bindings = normalize_key_bindings(key_bindings or {})
        self._key_bindings = bindings
        self._capturing_action = None
        self._rebuild_actions_by_key()
        self._keys_down = set()
        self._pressed_actions = set()
        self._released_actions = set()
        self.mouse_buttons = set()
        self.mouse_position = None
        self._touch_actions = {}
        self._touch_handler = None
        self._touch_reset_handler = None

    def _rebuild_actions_by_key(self):
        self._actions_by_key = {}
        for action, keys in self._key_bindings.items():
            for key in frozenset(keys):
                self._actions_by_key.setdefault(key, set()).add(action)

    def begin_frame(self):
        """Clear one-frame transitions before processing the next event batch."""
        self._pressed_actions.clear()
        self._released_actions.clear()

    def process_event(self, event):
        """Update physical state and return transitions caused by this event."""
        if event.type == pygame.WINDOWFOCUSLOST:
            self.clear()
            return InputEvent()

        if self._capturing_action is not None:
            return self._process_binding_capture_event(event)

        if event.type in (
            pygame.FINGERDOWN,
            pygame.FINGERMOTION,
            pygame.FINGERUP,
        ):
            return self._process_touch_event(event)

        if event.type == pygame.KEYDOWN:
            key = event.key
            if key in self._keys_down:
                return InputEvent()
            was_held = self._held_actions()
            self._keys_down.add(key)
            pressed = self._held_actions() - was_held
            self._pressed_actions.update(pressed)
            return InputEvent(frozenset(pressed))

        if event.type == pygame.KEYUP:
            key = event.key
            if key not in self._keys_down:
                return InputEvent()
            was_held = self._held_actions()
            self._keys_down.remove(key)
            released = was_held - self._held_actions()
            self._released_actions.update(released)
            return InputEvent(released_actions=frozenset(released))

        if event.type == pygame.MOUSEMOTION:
            self.mouse_position = event.pos
        elif event.type == pygame.MOUSEBUTTONDOWN:
            self.mouse_position = event.pos
            self.mouse_buttons.add(event.button)
        elif event.type == pygame.MOUSEBUTTONUP:
            self.mouse_position = event.pos
            self.mouse_buttons.discard(event.button)
        return InputEvent()

    def set_touch_handler(self, handler, reset_handler=None):
        """Register a device-independent resolver for Pygame finger events."""
        self._touch_handler = handler
        self._touch_reset_handler = reset_handler
        self.clear_touch_states()

    def clear_touch_states(self):
        """Release all touch-owned actions without disturbing keyboard input."""
        was_held = self._held_actions()
        self._touch_actions.clear()
        if self._touch_reset_handler is not None:
            self._touch_reset_handler()
        self._released_actions.update(was_held - self._held_actions())

    def _process_touch_event(self, event):
        if self._touch_handler is None:
            return InputEvent()

        touch_identity = (event.touch_id, event.finger_id)
        was_held = self._held_actions()
        if event.type == pygame.FINGERUP:
            self._touch_handler(event)
            self._touch_actions.pop(touch_identity, None)
        else:
            actions = self._touch_handler(event) or ()
            self._touch_actions[touch_identity] = frozenset(
                Action(action) for action in actions
            )

        held = self._held_actions()
        pressed = held - was_held
        released = was_held - held
        self._pressed_actions.update(pressed)
        self._released_actions.update(released)
        return InputEvent(
            pressed_actions=frozenset(pressed),
            released_actions=frozenset(released),
        )

    @property
    def capturing_action(self):
        return self._capturing_action

    @property
    def key_bindings(self):
        return {
            action: tuple(keys)
            for action, keys in self._key_bindings.items()
        }

    def binding_for(self, action):
        """Return the physical keys currently assigned to an action."""
        return self._key_bindings[Action(action)]

    def set_binding(self, action, key):
        """Replace one action's binding, rejecting conflicts and reserved keys."""
        action = Action(action)
        if action not in CONTROL_ACTIONS:
            raise ValueError("This action cannot be rebound here.")
        bindings = dict(self._key_bindings)
        bindings[action] = (key,)
        self._key_bindings = normalize_key_bindings(bindings)
        self._rebuild_actions_by_key()
        self.clear()

    def reset_bindings(self):
        """Restore all default keys and clear pending physical input."""
        self._key_bindings = default_key_bindings()
        self._rebuild_actions_by_key()
        self.clear()

    def begin_binding_capture(self, action):
        """Wait for one key to bind to the requested configurable action."""
        action = Action(action)
        if action not in CONTROL_ACTIONS:
            raise ValueError("This action cannot be rebound here.")
        self.clear()
        self._capturing_action = action

    def cancel_binding_capture(self):
        """Cancel an active binding capture without changing any binding."""
        self._capturing_action = None
        self.clear()

    def _process_binding_capture_event(self, event):
        action = self._capturing_action
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.cancel_binding_capture()
                return InputEvent(
                    binding_capture_status=BindingCaptureStatus.CANCELLED,
                    binding_action=action,
                )
            try:
                self.set_binding(action, event.key)
            except ValueError as error:
                return InputEvent(
                    binding_capture_status=BindingCaptureStatus.REJECTED,
                    binding_action=action,
                    binding_message=str(error),
                )
            self._capturing_action = None
            return InputEvent(
                binding_capture_status=BindingCaptureStatus.ASSIGNED,
                binding_action=action,
            )
        return InputEvent(
            binding_capture_status=BindingCaptureStatus.WAITING,
            binding_action=action,
        )

    def is_held(self, action):
        """Return whether any physical binding for an action is held."""
        return Action(action) in self._held_actions()

    def was_pressed(self, action):
        """Return whether an action began during the current event batch."""
        return Action(action) in self._pressed_actions

    def was_released(self, action):
        """Return whether an action ended during the current event batch."""
        return Action(action) in self._released_actions

    def movement_vector(self):
        """Return the raw logical movement vector for the current frame."""
        held = self._held_actions()
        return pygame.Vector2(
            int(Action.MOVE_RIGHT in held) - int(Action.MOVE_LEFT in held),
            int(Action.MOVE_DOWN in held) - int(Action.MOVE_UP in held),
        )

    def clear(self):
        """Clear held keys, mouse buttons, and pending action transitions."""
        self._capturing_action = None
        self._keys_down.clear()
        self._pressed_actions.clear()
        self._released_actions.clear()
        self._touch_actions.clear()
        if self._touch_reset_handler is not None:
            self._touch_reset_handler()
        self.mouse_buttons.clear()
        self.mouse_position = None

    def _held_actions(self):
        held = set()
        for key in self._keys_down:
            held.update(self._actions_by_key.get(key, ()))
        for actions in self._touch_actions.values():
            held.update(actions)
        return held
