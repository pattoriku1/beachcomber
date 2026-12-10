"""Reusable character animation state and sprite-sheet frame selection."""

import math
from dataclasses import dataclass

import pygame


@dataclass(frozen=True)
class AnimationClip:
    """A row of animation frames in a sprite sheet."""

    row: int
    first_column: int
    frame_count: int
    frames_per_second: int


class SpriteSheet:
    """Read animation frames from clips arranged in a sprite sheet."""

    def __init__(self, image, frame_width, frame_height, clips):
        self.image = image
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.clips = clips

    def frame(self, state, direction, elapsed):
        """Return the frame for an action and direction, or None if absent."""
        clip = self.clips.get((state, direction))
        if clip is None or clip.frame_count <= 0:
            return None

        frame_index = int(elapsed * clip.frames_per_second) % clip.frame_count
        source_rect = pygame.Rect(
            (clip.first_column + frame_index) * self.frame_width,
            clip.row * self.frame_height,
            self.frame_width,
            self.frame_height,
        )
        return self.image.subsurface(source_rect)


@dataclass(frozen=True)
class AnimationPose:
    """Small set of drawing offsets shared by the placeholder renderer."""

    state: str
    direction: str
    frame_index: int
    bob_offset: int
    left_foot_offset: tuple[int, int]
    right_foot_offset: tuple[int, int]
    tool_swing: float
    sprite_frame: object = None


class AnimationController:
    """Select walking, idle, detector-search, and digging poses."""

    def __init__(self, sprite_sheet=None):
        self.sprite_sheet = sprite_sheet
        self.elapsed = 0.0
        self.direction = "down"
        self.state = "idle"
        self.pose = self._make_pose()

    def update(self, delta_time, movement, action="idle", facing_target=None):
        self.elapsed += max(0, delta_time)
        if movement.length_squared() > 0:
            if abs(movement.x) > abs(movement.y):
                self.direction = "right" if movement.x > 0 else "left"
            else:
                self.direction = "down" if movement.y > 0 else "up"
        elif action == "digging" and facing_target is not None:
            direction = pygame.Vector2(facing_target)
            if abs(direction.x) > abs(direction.y):
                self.direction = "right" if direction.x > 0 else "left"
            elif direction.length_squared() > 0:
                self.direction = "down" if direction.y > 0 else "up"
        if action == "digging":
            self.state = "digging"
        elif movement.length_squared() > 0:
            self.state = "walking"
        elif action == "searching":
            self.state = action
        else:
            self.state = "idle"
        self.pose = self._make_pose()

    def _make_pose(self):
        frame_rate = 10 if self.state == "walking" else 4
        frame_count = 6 if self.state == "walking" else 4
        frame_index = int(self.elapsed * frame_rate) % frame_count
        bob_offset = 0
        left_foot_offset = (0, 0)
        right_foot_offset = (0, 0)
        walk_phase = self.elapsed * math.tau * 1.8

        if self.state == "walking":
            step = round(math.sin(walk_phase) * 2)
            bob_offset = round(-abs(math.sin(walk_phase)) * 1.2)
            if self.direction in ("left", "right"):
                left_foot_offset = (step, 0)
                right_foot_offset = (-step, 0)
            else:
                left_foot_offset = (0, max(0, step))
                right_foot_offset = (0, max(0, -step))
        elif self.state == "idle":
            bob_offset = round(math.sin(self.elapsed * math.tau * 0.65))
        elif self.state == "searching":
            bob_offset = round(math.sin(self.elapsed * math.tau * 0.9) * 0.5)
        elif self.state == "digging":
            bob_offset = round(abs(math.sin(self.elapsed * math.tau * 1.35)))

        if self.state == "digging":
            tool_swing = math.sin(self.elapsed * math.tau * 1.35)
        elif self.state == "searching":
            tool_swing = math.sin(self.elapsed * math.tau * 0.9) * 0.35
        else:
            tool_swing = math.sin(walk_phase) * 0.35 if self.state == "walking" else 0
        sprite_frame = None
        if self.sprite_sheet is not None:
            sprite_frame = self.sprite_sheet.frame(
                self.state,
                self.direction,
                self.elapsed,
            )

        return AnimationPose(
            self.state,
            self.direction,
            frame_index,
            bob_offset,
            left_foot_offset,
            right_foot_offset,
            tool_swing,
            sprite_frame,
        )
