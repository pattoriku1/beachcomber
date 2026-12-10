"""In-game clock and camera-aware nighttime world lighting."""

import math
import random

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
        self.weather = "clear"
        self.weather_target = "clear"
        self.weather_transition = 1.0
        self.weather_timer = 330.0
        self.weather_cooldown = 330.0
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
        self._warm_cone_cache = {}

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
    def weather_label(self):
        if self.weather == "storm":
            return "Storm"
        if self.weather == "rain":
            return "Rainy"
        return {"day": "Sunny", "evening": "Sunset", "night": "Night"}[self.phase]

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
        self.weather_cooldown = max(0.0, self.weather_cooldown - delta_time)
        if self.weather_target != "clear":
            self.weather_transition = min(1.0, self.weather_transition + delta_time / 18.0)
            self.weather_timer -= delta_time
        else:
            self.weather_transition = max(0.0, self.weather_transition - delta_time / 22.0)

        if self.weather_timer <= 0:
            if self.weather != "clear":
                self.weather_target = "clear"
                self.weather_timer = 360.0
                self.weather_cooldown = 360.0
            elif self.weather_cooldown <= 0:
                roll = random.random()
                if roll < 0.02:
                    self.weather_target = "storm"
                    self.weather_timer = 75.0
                elif roll < 0.10:
                    self.weather_target = "rain"
                    self.weather_timer = 110.0
                else:
                    self.weather_timer = 330.0
        if self.weather_transition <= 0:
            self.weather = "clear"
        elif self.weather_target != "clear":
            self.weather = self.weather_target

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
        self.weather = "clear"
        self.weather_target = "clear"
        self.weather_transition = 1.0
        self.weather_timer = 330.0
        self.weather_cooldown = 330.0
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
        elif shape.startswith("cone_"):
            orientation = shape.removeprefix("cone_")
            longitudinal_length = height if orientation in ("up", "down") else width
            lateral_width = width if orientation in ("up", "down") else height
            center_lateral = lateral_width // 2
            lateral_layers = 18
            for step in range(longitudinal_length):
                progress = step / max(1, longitudinal_length - 1)
                width_progress = math.sqrt(progress)
                half_width = max(
                    1,
                    round((lateral_width - 1) * 0.48 * width_progress),
                )
                distance_alpha = center_factor + (1 - center_factor) * self._smoothstep(
                    progress * 1.12
                )
                alpha = round(255 * distance_alpha)
                if orientation == "down":
                    axis_position = step
                elif orientation == "up":
                    axis_position = longitudinal_length - step - 1
                elif orientation == "right":
                    axis_position = step
                else:
                    axis_position = longitudinal_length - step - 1

                for layer in range(lateral_layers, -1, -1):
                    side_ratio = layer / lateral_layers
                    feather = self._smoothstep(
                        max(0.0, min(1.0, (side_ratio - 0.55) / 0.45))
                    )
                    layer_alpha = round(
                        255 * (distance_alpha + (1 - distance_alpha) * feather)
                    )
                    extent = round(half_width * side_ratio)
                    if orientation in ("up", "down"):
                        start = (center_lateral - extent, axis_position)
                        end = (center_lateral + extent, axis_position)
                    else:
                        start = (axis_position, center_lateral - extent)
                        end = (axis_position, center_lateral + extent)
                    pygame.draw.line(mask, (255, 255, 255, layer_alpha), start, end)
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
        step = 24
        fade = 96
        start = max(boundaries[0], math.floor(camera.offset.y / step) * step)
        end = min(
            boundaries[-1],
            math.ceil((camera.offset.y + camera.visible_world_height) / step) * step,
        )
        for world_y in range(start, end, step):
            center_y = world_y + step / 2
            band = next(
                index
                for index, edge in enumerate(boundaries[1:])
                if center_y < edge
            )
            color = colors[band]
            for edge_index, edge in enumerate(boundaries[1:-1], start=1):
                distance = center_y - edge
                if abs(distance) >= fade:
                    continue
                amount = self._smoothstep((distance + fade) / (fade * 2))
                left = colors[edge_index - 1]
                right = colors[edge_index]
                color = tuple(
                    round(a + (b - a) * amount)
                    for a, b in zip(left, right)
                )
                break
            self._draw_world_band(
                self._lighting_surface,
                camera,
                world_y,
                world_y + step,
                color,
                alpha,
            )

    def _daylight_grade(self):
        hour = self.hour
        keyframes = (
            (5.0, (255, 174, 145), 18),
            (6.5, (255, 205, 155), 12),
            (8.0, (255, 244, 215), 6),
            (12.0, (245, 250, 224), 3),
            (16.0, (255, 231, 186), 7),
            (18.0, (255, 142, 111), 22),
            (19.5, (184, 112, 154), 30),
            (21.0, (70, 92, 142), 34),
        )
        if hour < keyframes[0][0]:
            return (70, 92, 142, 34)
        if hour >= keyframes[-1][0]:
            return keyframes[-1][1] + (keyframes[-1][2],)
        for left, right in zip(keyframes, keyframes[1:]):
            left_hour, left_color, left_alpha = left
            right_hour, right_color, right_alpha = right
            if left_hour <= hour <= right_hour:
                amount = self._smoothstep((hour - left_hour) / (right_hour - left_hour))
                color = tuple(round(a + (b - a) * amount) for a, b in zip(left_color, right_color))
                alpha = round(left_alpha + (right_alpha - left_alpha) * amount)
                return color + (alpha,) 
        return None

    def _apply_player_light(self, camera, player_rect, direction):
        if player_rect is None:
            return

        screen_rect = camera.apply(player_rect)
        origin = (screen_rect.centerx, screen_rect.centery)

        direction_vectors = {
            "up": (0, -1),
            "down": (0, 1),
            "left": (-1, 0),
            "right": (1, 0),
        }
        direction_x, direction_y = direction_vectors.get(direction, (0, 1))
        beam_length = max(1, round(370 * camera.zoom))
        beam_width = max(1, round(210 * camera.zoom))
        forward_distance = round(beam_length / 2)
        beam_center = (
            origin[0] + direction_x * forward_distance,
            origin[1] + direction_y * forward_distance,
        )
        horizontal = bool(direction_x)
        beam_size = (beam_length, beam_width) if horizontal else (beam_width, beam_length)
        orientation = direction if direction in ("up", "down", "left", "right") else "down"
        beam_mask = self._light_mask(
            *beam_size,
            f"cone_{orientation}",
            0.34,
        )
        beam_position = (
            beam_center[0] - beam_size[0] // 2,
            beam_center[1] - beam_size[1] // 2,
        )
        self._lighting_surface.blit(
            beam_mask,
            beam_position,
            special_flags=pygame.BLEND_RGBA_MULT,
        )
        return beam_size, orientation, beam_position

    def _warm_cone(self, width, height, orientation, center_factor=0.34):
        key = (width, height, orientation, round(center_factor, 3))
        cached = self._warm_cone_cache.get(key)
        if cached is not None:
            return cached

        warm = pygame.Surface((width, height), pygame.SRCALPHA)
        longitudinal_length = height if orientation in ("up", "down") else width
        lateral_width = width if orientation in ("up", "down") else height
        center_lateral = lateral_width // 2
        lateral_layers = 18
        for step in range(longitudinal_length):
            progress = step / max(1, longitudinal_length - 1)
            half_width = max(
                1,
                round((lateral_width - 1) * 0.48 * math.sqrt(progress)),
            )
            distance_alpha = center_factor + (1 - center_factor) * self._smoothstep(
                progress * 1.12
            )
            axis_position = (
                longitudinal_length - step - 1
                if orientation in ("up", "left")
                else step
            )
            for layer in range(lateral_layers, -1, -1):
                side_ratio = layer / lateral_layers
                feather = self._smoothstep(
                    max(0.0, min(1.0, (side_ratio - 0.55) / 0.45))
                )
                residual_alpha = distance_alpha + (1 - distance_alpha) * feather
                alpha = round(255 * (1 - residual_alpha) * 0.34)
                extent = round(half_width * side_ratio)
                if orientation in ("up", "down"):
                    start = (center_lateral - extent, axis_position)
                    end = (center_lateral + extent, axis_position)
                else:
                    start = (axis_position, center_lateral - extent)
                    end = (axis_position, center_lateral + extent)
                pygame.draw.line(warm, (255, 190, 112, alpha), start, end)
        if len(self._warm_cone_cache) >= 4:
            self._warm_cone_cache.clear()
        self._warm_cone_cache[key] = warm
        return warm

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
        player_light_enabled=True,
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

        if self.weather in ("rain", "storm"):
            rain_alpha = 56 if self.phase == "day" else 34
            self._lighting_surface.fill((36, 52, 74, rain_alpha))
            screen.blit(self._lighting_surface, (0, 0))
            lightning_cycle = self.elapsed_seconds % 17.5
            if 0.0 < lightning_cycle < 0.14:
                self._lighting_surface.fill((220, 236, 255, 42))
                screen.blit(self._lighting_surface, (0, 0))

        alpha = self.darkness_alpha
        if alpha <= 0:
            return

        self._lighting_surface.fill((8, 18, 39, alpha))
        self._draw_terrain_tints(camera, alpha)
        player_beam = None
        if player_light_enabled:
            player_beam = self._apply_player_light(
                camera,
                player_rect,
                facing_direction,
            )
        self._apply_ambient_lights(camera, ambient_lights)
        self._apply_creature_lights(camera, creature_lights)
        self._apply_bonfire_lights(camera, bonfire_lights)
        screen.blit(self._lighting_surface, (0, 0))
        if player_beam is not None:
            beam_size, orientation, beam_position = player_beam
            screen.blit(
                self._warm_cone(*beam_size, orientation),
                beam_position,
            )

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
