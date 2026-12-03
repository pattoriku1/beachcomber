"""Smooth camera tracking for the larger beach map."""

import math

import pygame

from game import settings


class Camera:
    """Keep a target near the center of the window and clamp to the map."""

    def __init__(self, smoothing=8):
        self.offset = pygame.Vector2(0, 0)
        self.smoothing = smoothing
        self.initialized = False

    @property
    def zoom(self):
        """Return the fixed close-up scale used throughout gameplay."""
        return settings.CAMERA_ZOOM_MAX

    @property
    def visible_world_width(self):
        return settings.WINDOW_WIDTH / self.zoom

    @property
    def visible_world_height(self):
        return settings.WINDOW_HEIGHT / self.zoom

    @staticmethod
    def _clamp_offset(desired, start, end, view_size):
        world_size = end - start
        if view_size >= world_size:
            return start - (view_size - world_size) / 2
        return max(start, min(desired, end - view_size))

    def follow(self, target_rect, delta_time, world_bounds):
        target_offset = pygame.Vector2(
            target_rect.centerx - self.visible_world_width / 2,
            target_rect.centery - self.visible_world_height / 2,
        )
        target_offset.x = self._clamp_offset(
            target_offset.x,
            world_bounds.left,
            world_bounds.right,
            self.visible_world_width,
        )
        target_offset.y = self._clamp_offset(
            target_offset.y,
            world_bounds.top,
            world_bounds.bottom,
            self.visible_world_height,
        )

        if not self.initialized:
            self.offset = target_offset
            self.initialized = True
            return

        blend = 1 - math.exp(-self.smoothing * max(0, delta_time))
        self.offset += (target_offset - self.offset) * blend
        self.offset.x = self._clamp_offset(
            self.offset.x,
            world_bounds.left,
            world_bounds.right,
            self.visible_world_width,
        )
        self.offset.y = self._clamp_offset(
            self.offset.y,
            world_bounds.top,
            world_bounds.bottom,
            self.visible_world_height,
        )

    def apply(self, world_rect):
        """Scale and translate a world rectangle into screen coordinates."""
        return pygame.Rect(
            round((world_rect.x - self.offset.x) * self.zoom),
            round((world_rect.y - self.offset.y) * self.zoom),
            max(1, round(world_rect.width * self.zoom)),
            max(1, round(world_rect.height * self.zoom)),
        )
