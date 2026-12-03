"""In-game clock and camera-aware nighttime world lighting."""

import math

import pygame

from game import settings


class DayNightCycle:
    """Track a continuous day, evening, and night cycle."""

    def __init__(
        self,
        start_hour=settings.IN_GAME_START_HOUR,
        day_duration_seconds=settings.IN_GAME_DAY_DURATION_SECONDS,
    ):
        if not 0 <= start_hour < 24:
            raise ValueError("The starting hour must be between 0 and 24.")
        if day_duration_seconds <= 0:
            raise ValueError("A day must take a positive number of seconds.")

        self.start_hour = float(start_hour)
        self.day_duration_seconds = float(day_duration_seconds)
        self.total_game_seconds = float(start_hour * 3600)
        self.elapsed_seconds = 0.0
        self._dawn_index = self._dawn_index_for(self.total_game_seconds)
        self.dawns_crossed_last_advance = 0
        self._lighting_surface = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        self._fog_surface = pygame.Surface(
            (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
            pygame.SRCALPHA,
        )
        self._light_mask_cache = {}

    @property
    def hour(self):
        return self._seconds_of_day / 3600

    @property
    def phase(self):
        if 6 * 3600 <= self._seconds_of_day < 18 * 3600:
            return "day"
        if 18 * 3600 <= self._seconds_of_day < 20 * 3600:
            return "evening"
        return "night"

    @property
    def _seconds_of_day(self):
        return round(self.total_game_seconds % 86400, 6)

    @property
    def is_night(self):
        return self.phase == "night"

    @property
    def wildlife_activity(self):
        return {
            "day": 1.0,
            "evening": 0.55,
            "night": 0.18,
        }[self.phase]

    @property
    def time_label(self):
        minute_of_day = int(self._seconds_of_day // 60)
        hour_24, minute = divmod(minute_of_day, 60)
        hour_12 = hour_24 % 12 or 12
        suffix = "AM" if hour_24 < 12 else "PM"
        return f"{hour_12}:{minute:02d} {suffix}"

    @property
    def darkness_alpha(self):
        hour = self.hour
        if 18 <= hour < 20:
            progress = (hour - 18) / 2
            return round(198 * self._smoothstep(progress))
        if hour >= 20 or hour < 5:
            return 224
        if 5 <= hour < 6:
            return round(242 * (1 - self._smoothstep(hour - 5)))
        return 0

    def advance(self, delta_time):
        """Advance the clock and report whether dawn was crossed."""
        if delta_time < 0:
            raise ValueError("Elapsed time cannot be negative.")
        previous_dawn_index = self._dawn_index
        self.elapsed_seconds += delta_time
        self.total_game_seconds += (
            delta_time * 86400 / self.day_duration_seconds
        )
        self._dawn_index = self._dawn_index_for(self.total_game_seconds)
        self.dawns_crossed_last_advance = max(
            0,
            self._dawn_index - previous_dawn_index,
        )
        return self._dawn_index > previous_dawn_index

    def advance_until_morning(self):
        """Skip the remaining nighttime hours and signal the next dawn once."""
        if not self.is_night:
            raise ValueError("The clock can only skip to morning at night.")

        next_dawn = self._dawn_index + 1
        target_seconds = next_dawn * 86400 + 6 * 3600
        skipped_game_seconds = target_seconds - self.total_game_seconds
        skipped_real_seconds = (
            skipped_game_seconds * self.day_duration_seconds / 86400
        )
        return self.advance(skipped_real_seconds)

    def reset(self, start_hour=None):
        """Restore the configured starting time and clear elapsed run time."""
        if start_hour is not None:
            if not 0 <= start_hour < 24:
                raise ValueError("The starting hour must be between 0 and 24.")
            self.start_hour = float(start_hour)
        self.total_game_seconds = self.start_hour * 3600
        self.elapsed_seconds = 0.0
        self._dawn_index = self._dawn_index_for(self.total_game_seconds)
        self.dawns_crossed_last_advance = 0

    @staticmethod
    def _dawn_index_for(total_game_seconds):
        return math.floor(
            (total_game_seconds - 6 * 3600 + 1e-6) / 86400
        )

    @staticmethod
    def _smoothstep(value):
        value = max(0.0, min(1.0, value))
        return value * value * (3 - 2 * value)

    def _light_mask(self, width, height, shape, center_factor):
        key = (width, height, shape, round(center_factor, 3))
        cached_mask = self._light_mask_cache.get(key)
        if cached_mask is not None:
            return cached_mask

        mask = pygame.Surface((width, height), pygame.SRCALPHA)
        mask.fill((255, 255, 255, 255))
        center = (width // 2, height // 2)
        steps = 96
        if shape == "circle":
            maximum_radius = min(width, height) // 2
            for step in range(steps, -1, -1):
                ratio = step / steps
                blend = self._smoothstep(ratio)
                alpha = round(
                    255 * (center_factor + (1 - center_factor) * blend)
                )
                radius = round(maximum_radius * ratio)
                pygame.draw.circle(
                    mask,
                    (255, 255, 255, alpha),
                    center,
                    radius,
                )
        else:
            for step in range(steps, -1, -1):
                ratio = step / steps
                blend = self._smoothstep(ratio)
                alpha = round(
                    255 * (center_factor + (1 - center_factor) * blend)
                )
                ellipse_rect = pygame.Rect(0, 0, width, height)
                ellipse_rect.width = max(1, round(width * ratio))
                ellipse_rect.height = max(1, round(height * ratio))
                ellipse_rect.center = center
                pygame.draw.ellipse(
                    mask,
                    (255, 255, 255, alpha),
                    ellipse_rect,
                )

        if len(self._light_mask_cache) >= 12:
            self._light_mask_cache.clear()
        self._light_mask_cache[key] = mask
        return mask

    @staticmethod
    def _draw_world_band(surface, camera, top, bottom, color, alpha):
        screen_top = round((top - camera.offset.y) * camera.zoom)
        screen_bottom = round((bottom - camera.offset.y) * camera.zoom)
        rect = pygame.Rect(
            0,
            screen_top,
            surface.get_width(),
            max(1, screen_bottom - screen_top),
        )
        pygame.draw.rect(surface, (*color, alpha), rect)

    def _draw_terrain_tints(self, camera, alpha):
        boundaries = (
            -1,
            settings.OCEAN_SHORELINE_Y - 70,
            settings.OCEAN_SHORELINE_Y + 120,
            settings.RIVER_BASE_Y - 135,
            settings.RIVER_BASE_Y + 135,
            settings.WORLD_HEIGHT + 1,
        )
        colors = (
            (10, 28, 48),
            (24, 34, 52),
            (44, 31, 48),
            (13, 38, 48),
            (13, 37, 31),
        )
        for top, bottom, color in zip(
            boundaries,
            boundaries[1:],
            colors,
        ):
            self._draw_world_band(
                self._lighting_surface,
                camera,
                top,
                bottom,
                color,
                alpha,
            )

    def _daylight_grade(self):
        hour = self.hour
        if 5 <= hour < 7:
            strength = max(0.0, 1 - abs(hour - 6))
            return (255, 184, 145, round(15 * strength))
        if 7 <= hour < 16:
            return (255, 242, 211, 6)
        if 16 <= hour < 20:
            progress = (hour - 16) / 4
            return (
                255,
                173,
                132,
                round(7 + 7 * self._smoothstep(progress)),
            )
        return None

    def _apply_player_light(self, camera, player_rect, direction):
        if player_rect is None:
            return

        screen_rect = camera.apply(player_rect)
        origin = (screen_rect.centerx, screen_rect.centery)
        radius = max(1, round(205 * camera.zoom))
        circle_mask = self._light_mask(
            radius * 2 + 1,
            radius * 2 + 1,
            "circle",
            0.18,
        )
        self._lighting_surface.blit(
            circle_mask,
            (origin[0] - radius, origin[1] - radius),
            special_flags=pygame.BLEND_RGBA_MULT,
        )

        direction_vectors = {
            "up": (0, -1),
            "down": (0, 1),
            "left": (-1, 0),
            "right": (1, 0),
        }
        direction_x, direction_y = direction_vectors.get(direction, (0, 1))
        forward_distance = round(195 * camera.zoom)
        beam_center = (
            origin[0] + direction_x * forward_distance,
            origin[1] + direction_y * forward_distance,
        )
        beam_length = max(1, round(470 * camera.zoom))
        beam_width = max(1, round(280 * camera.zoom))
        if direction_x:
            beam_size = (beam_length, beam_width)
        else:
            beam_size = (beam_width, beam_length)
        beam_mask = self._light_mask(
            *beam_size,
            "ellipse",
            0.48,
        )
        self._lighting_surface.blit(
            beam_mask,
            (
                beam_center[0] - beam_size[0] // 2,
                beam_center[1] - beam_size[1] // 2,
            ),
            special_flags=pygame.BLEND_RGBA_MULT,
        )

    def _apply_ambient_lights(self, camera, ambient_lights):
        radius = max(1, round(96 * camera.zoom))
        mask = self._light_mask(
            radius * 2 + 1,
            radius * 2 + 1,
            "circle",
            0.84,
        )
        for world_position in ambient_lights:
            screen_position = (
                round((world_position[0] - camera.offset.x) * camera.zoom),
                round((world_position[1] - camera.offset.y) * camera.zoom),
            )
            self._lighting_surface.blit(
                mask,
                (
                    screen_position[0] - radius,
                    screen_position[1] - radius,
                ),
                special_flags=pygame.BLEND_RGBA_MULT,
            )

    def _apply_creature_lights(self, camera, creature_lights):
        radius = max(1, round(128 * camera.zoom))
        mask = self._light_mask(
            radius * 2 + 1,
            radius * 2 + 1,
            "circle",
            0.46,
        )
        for world_position in creature_lights:
            screen_position = (
                round((world_position[0] - camera.offset.x) * camera.zoom),
                round((world_position[1] - camera.offset.y) * camera.zoom),
            )
            self._lighting_surface.blit(
                mask,
                (
                    screen_position[0] - radius,
                    screen_position[1] - radius,
                ),
                special_flags=pygame.BLEND_RGBA_MULT,
            )

    def _apply_bonfire_lights(self, camera, bonfire_lights):
        radius = max(1, round(210 * camera.zoom))
        mask = self._light_mask(
            radius * 2 + 1,
            radius * 2 + 1,
            "circle",
            0.38,
        )
        for world_position in bonfire_lights:
            screen_position = (
                round((world_position[0] - camera.offset.x) * camera.zoom),
                round((world_position[1] - camera.offset.y) * camera.zoom),
            )
            self._lighting_surface.blit(
                mask,
                (
                    screen_position[0] - radius,
                    screen_position[1] - radius,
                ),
                special_flags=pygame.BLEND_RGBA_MULT,
            )

    def draw_lighting(
        self,
        screen,
        camera,
        player_rect=None,
        facing_direction="down",
        ambient_lights=(),
        creature_lights=(),
        bonfire_lights=(),
    ):
        """Grade daylight and reveal the world through nighttime light sources."""
        if self._lighting_surface.get_size() != screen.get_size():
            self._lighting_surface = pygame.Surface(
                screen.get_size(),
                pygame.SRCALPHA,
            )
            self._fog_surface = pygame.Surface(
                screen.get_size(),
                pygame.SRCALPHA,
            )

        daylight_grade = self._daylight_grade()
        if daylight_grade is not None:
            self._lighting_surface.fill(daylight_grade)
            screen.blit(self._lighting_surface, (0, 0))

        alpha = self.darkness_alpha
        if alpha <= 0:
            return

        self._lighting_surface.fill((8, 18, 39, alpha))
        self._draw_terrain_tints(camera, alpha)
        self._apply_player_light(
            camera,
            player_rect,
            facing_direction,
        )
        self._apply_ambient_lights(camera, ambient_lights)
        self._apply_creature_lights(camera, creature_lights)
        self._apply_bonfire_lights(camera, bonfire_lights)
        screen.blit(self._lighting_surface, (0, 0))

        fog_strength = round(alpha * 0.035)
        if fog_strength <= 0:
            return

        self._fog_surface.fill((0, 0, 0, 0))
        drift = math.sin(self.elapsed_seconds * 0.13) * 22
        fog_banks = (
            (90, settings.RIVER_BASE_Y + 45, 600, 82),
            (930, settings.GRASS_FIELD_START_Y + 95, 680, 110),
            (1780, settings.GRASS_FIELD_START_Y + 235, 620, 105),
            (1250, settings.GRASS_FIELD_START_Y + 385, 740, 115),
        )
        for index, (x, y, width, height) in enumerate(fog_banks):
            drifted_x = round(x + drift * (1 if index % 2 else -1))
            center_x = drifted_x + width // 2
            center_y = y + height // 2
            for scale, opacity in ((1.0, 0.25), (0.78, 0.5), (0.56, 0.75)):
                layer_width = round(width * scale)
                layer_height = round(height * scale)
                world_rect = pygame.Rect(
                    center_x - layer_width // 2,
                    center_y - layer_height // 2,
                    layer_width,
                    layer_height,
                )
                screen_rect = camera.apply(world_rect)
                pygame.draw.ellipse(
                    self._fog_surface,
                    (
                        182,
                        203,
                        202,
                        max(1, round(fog_strength * opacity)),
                    ),
                    screen_rect,
                )
        screen.blit(self._fog_surface, (0, 0))
