"""Run-local driftwood gathering, bonfire placement, fuel, and protection."""

import math

import pygame

from game import settings
from game.asset_loader import load_png


class Bonfire:
    """A refuelable fire that lights and protects a small outdoor area."""

    SIZE = (52, 48)
    PROTECTION_RADIUS = 190
    INITIAL_FUEL_SECONDS = 180.0
    MAX_FUEL_SECONDS = 360.0
    REFUEL_SECONDS = settings.BONFIRE_REFUEL_SECONDS
    LOW_FUEL_SECONDS = 30.0
    _glow_cache = {}
    _sprite_cache = {}
    _scaled_sprite_cache = {}

    def __init__(self, position):
        self.position = pygame.Vector2(position)
        self.rect = pygame.Rect(0, 0, *self.SIZE)
        self.rect.center = (round(self.position.x), round(self.position.y))
        self.fuel_seconds = self.INITIAL_FUEL_SECONDS
        self.elapsed = 0.0
        self.burning = True

    @property
    def fuel_ratio(self):
        return self.fuel_seconds / self.MAX_FUEL_SECONDS

    @property
    def fuel_low(self):
        return self.burning and self.fuel_seconds <= self.LOW_FUEL_SECONDS

    def update(self, delta_time):
        if delta_time < 0:
            raise ValueError("Elapsed time cannot be negative.")
        self.elapsed += delta_time
        if self.burning:
            self.fuel_seconds = max(0.0, self.fuel_seconds - delta_time)
            if self.fuel_seconds == 0:
                self.burning = False

    def refuel(self):
        self.fuel_seconds = min(
            self.MAX_FUEL_SECONDS,
            self.fuel_seconds + self.REFUEL_SECONDS,
        )
        self.burning = self.fuel_seconds > 0

    def draw(self, screen, camera):
        sprite = self._sprite_cache.get(self.burning)
        if sprite is None:
            asset = load_png("environment/decorations/campfire.png", self.SIZE)
            if asset is not None:
                sprite = asset.copy()
            else:
                sprite = pygame.Surface(self.SIZE, pygame.SRCALPHA)
                pygame.draw.ellipse(sprite, (47, 35, 29, 100), (5, 33, 42, 11))
                pygame.draw.line(sprite, (101, 65, 39), (10, 34), (40, 30), 7)
                pygame.draw.line(sprite, (137, 83, 44), (12, 30), (39, 36), 6)
            self._sprite_cache[self.burning] = sprite
        target_rect = camera.apply(self.rect)
        if self.burning:
            key = (True, target_rect.size)
            base = self._scaled_sprite_cache.get(key)
            if base is None:
                base = pygame.transform.scale(self._sprite_cache[True], target_rect.size)
                self._scaled_sprite_cache[key] = base
            screen.blit(base, target_rect)
        if self.burning:
            flicker = math.sin(self.elapsed * 11) * 2
            flame_height = round(24 + flicker)
            target = target_rect
            cx = target.centerx
            base_y = target.bottom - max(8, round(13 * camera.zoom))
            scale = camera.zoom
            pygame.draw.polygon(screen, (237, 91, 38), (
                (cx - round(8 * scale), base_y),
                (cx - round(9 * scale), base_y - round((flame_height - 6) * scale)),
                (cx, base_y - round((flame_height + 3) * scale)),
                (cx + round(8 * scale), base_y - round((flame_height - 5) * scale)),
                (cx + round(7 * scale), base_y),
            ))
            pygame.draw.polygon(screen, (255, 194, 75), (
                (cx - round(4 * scale), base_y),
                (cx - round(4 * scale), base_y - round((flame_height - 7) * scale)),
                (cx + round(2 * scale), base_y - round((flame_height - 3) * scale)),
                (cx + round(4 * scale), base_y),
            ))
            for ember_index in range(4):
                ember_cycle = (self.elapsed * 0.9 + ember_index * 0.27) % 1.0
                ember_x = 26 + round(math.sin(self.elapsed * 4.2 + ember_index * 2.1) * 7)
                ember_y = round(26 - ember_cycle * 24)
                ember_color = (255, 212, 108) if ember_index % 2 == 0 else (255, 142, 68)
                point = (target.x + round(ember_x * scale), target.y + round(ember_y * scale))
                pygame.draw.rect(screen, ember_color, (*point, max(1, round(2 * scale)), max(1, round(2 * scale))))

        if not self.burning:
            pygame.draw.ellipse(screen, (47, 35, 29), target_rect.inflate(-10, -9))
            pygame.draw.line(screen, (82, 72, 62), target_rect.bottomleft, target_rect.bottomright, max(2, round(7 * camera.zoom)))
            pygame.draw.line(screen, (106, 88, 69), target_rect.midleft, target_rect.midright, max(2, round(5 * camera.zoom)))
            pygame.draw.circle(screen, (110, 97, 82), target_rect.center, max(2, round(5 * camera.zoom)))
            return

    @classmethod
    def _glow_surface(cls, radius):
        cached = cls._glow_cache.get(radius)
        if cached is not None:
            return cached
        surface = pygame.Surface((radius * 2 + 1, radius * 2 + 1), pygame.SRCALPHA)
        center = (radius, radius)
        for scale, alpha in ((1.0, 5), (0.72, 8), (0.44, 13), (0.2, 20)):
            pygame.draw.circle(
                surface,
                (255, 157, 69, alpha),
                center,
                max(1, round(radius * scale)),
            )
        if len(cls._glow_cache) >= 8:
            cls._glow_cache.clear()
        cls._glow_cache[radius] = surface
        return surface

    def draw_glow(self, screen, camera):
        if not self.burning:
            return
        radius = max(1, round(self.PROTECTION_RADIUS * camera.zoom))
        glow = self._glow_surface(radius)
        glow.set_alpha(round(128 + math.sin(self.elapsed * 8.7) * 18))
        center = (
            round((self.position.x - camera.offset.x) * camera.zoom),
            round((self.position.y - camera.offset.y) * camera.zoom),
        )
        screen.blit(glow, (center[0] - radius, center[1] - radius))


class BonfireSystem:
    """Manage temporary driftwood resources and placed fires for one run."""

    BUILD_COST = settings.BONFIRE_BUILD_DRIFTWOOD
    INTERACTION_DISTANCE = 96
    MAX_BONFIRES = 4
    RESOURCE_RANGE = 42

    def __init__(self, world):
        self.world = world
        self.resource_rects = tuple(
            item.rect.copy()
            for item in world.objects
            if item.kind == "driftwood"
        )
        self.bonfires = []
        self.driftwood = 0
        self.collected_resources = set()
        self.placement_mode = False

    @property
    def actors(self):
        return tuple(self.bonfires)

    @property
    def active_protected_areas(self):
        return tuple(
            (fire.position, fire.PROTECTION_RADIUS)
            for fire in self.bonfires
            if fire.burning
        )

    @property
    def active_light_positions(self):
        return tuple(
            fire.position
            for fire in self.bonfires
            if fire.burning
        )

    def update(self, delta_time):
        for fire in self.bonfires:
            fire.update(delta_time)

    def reset(self):
        self.bonfires.clear()
        self.driftwood = 0
        self.collected_resources.clear()
        self.placement_mode = False

    def _nearest_bonfire(self, player_rect):
        nearby = (
            fire
            for fire in self.bonfires
            if player_rect.colliderect(
                fire.rect.inflate(
                    self.INTERACTION_DISTANCE * 2,
                    self.INTERACTION_DISTANCE * 2,
                )
            )
        )
        return min(
            nearby,
            key=lambda fire: pygame.Vector2(player_rect.center).distance_to(
                fire.position
            ),
            default=None,
        )

    def nearby_bonfire(self, player_rect):
        fire = self._nearest_bonfire(player_rect)
        if fire is None:
            return None
        if (
            pygame.Vector2(player_rect.center).distance_to(fire.position)
            > self.INTERACTION_DISTANCE
        ):
            return None
        return fire

    def _nearest_resource_index(self, player_rect):
        search_rect = player_rect.inflate(self.RESOURCE_RANGE * 2, self.RESOURCE_RANGE * 2)
        candidates = (
            (index, rect)
            for index, rect in enumerate(self.resource_rects)
            if index not in self.collected_resources and search_rect.colliderect(rect)
        )
        nearest = min(
            candidates,
            key=lambda entry: pygame.Vector2(player_rect.center).distance_to(
                entry[1].center
            ),
            default=None,
        )
        if nearest is None:
            return None
        index, rect = nearest
        if (
            pygame.Vector2(player_rect.center).distance_to(rect.center)
            > self.RESOURCE_RANGE
        ):
            return None
        return index

    def interact(self, player_rect):
        """Gather nearby driftwood or use it to refuel the closest bonfire."""
        fire = self.nearby_bonfire(player_rect)
        if fire is not None:
            if self.driftwood == 0:
                return "Gather driftwood to refuel or relight this bonfire."
            if fire.burning and fire.fuel_seconds >= fire.MAX_FUEL_SECONDS:
                return "This bonfire is already fully fueled."
            self.driftwood -= 1
            fire.refuel()
            return "Added driftwood to the bonfire."

        resource_index = self._nearest_resource_index(player_rect)
        if resource_index is None:
            return None
        self.collected_resources.add(resource_index)
        self.driftwood += 1
        return f"Collected driftwood ({self.driftwood})."

    def begin_placement(self):
        if self.driftwood < self.BUILD_COST:
            return False
        if len(self.bonfires) >= self.MAX_BONFIRES:
            return False
        self.placement_mode = True
        return True

    def cancel_placement(self):
        self.placement_mode = False

    def can_place(self, position):
        fire_rect = pygame.Rect(0, 0, *Bonfire.SIZE)
        fire_rect.center = (round(position[0]), round(position[1]))
        if not self.world.bounds.contains(fire_rect):
            return False

        x, y = position
        beach = (
            settings.BEACH_OBJECT_MIN_Y <= y <= settings.BEACH_ZONE_BOTTOM
            and y
            >= self.world.shoreline.coastline_y(x)
            + settings.OCEAN_WAVE_RUNUP
            + 12
        )
        grass = y >= self.world.grass_field.top_y(x) + 8
        river_distance = abs(y - self.world.river.center_y(x))
        riverbank = (
            self.world.river.HALF_WIDTH
            < river_distance
            <= self.world.river.HALF_WIDTH + self.world.river.BANK_WIDTH
        )
        if not (beach or grass or riverbank):
            return False
        if any(fire_rect.colliderect(rect) for rect in self.world.solid_rects):
            return False
        if fire_rect.colliderect(self.world.river.bridge_rect):
            return False
        if any(
            fire_rect.colliderect(location.rect)
            for location in self.world.market_locations
        ):
            return False
        spacing = Bonfire.SIZE[0] + 36
        if any(
            pygame.Vector2(position).distance_to(fire.position) < spacing
            for fire in self.bonfires
        ):
            return False
        return True

    def place(self, position):
        if not self.placement_mode or self.driftwood < self.BUILD_COST:
            return False
        if len(self.bonfires) >= self.MAX_BONFIRES or not self.can_place(position):
            return False
        self.driftwood -= self.BUILD_COST
        self.bonfires.append(Bonfire(position))
        self.placement_mode = False
        return True

    def draw_resources(self, screen, camera, elapsed):
        pulse = round((math.sin(elapsed * 3.4) + 1) * 2)
        for index, rect in enumerate(self.resource_rects):
            if index in self.collected_resources:
                continue
            point = (
                round((rect.centerx - camera.offset.x) * camera.zoom),
                round((rect.centery - camera.offset.y) * camera.zoom),
            )
            pygame.draw.circle(screen, (255, 222, 147), point, max(2, round(5 * camera.zoom)))
            pygame.draw.circle(
                screen,
                (126, 91, 56),
                (point[0], point[1] + max(3, round(5 * camera.zoom))),
                max(2, round((3 + pulse / 3) * camera.zoom)),
            )

    def draw_preview(self, screen, camera, position):
        if not self.placement_mode:
            return
        center = (
            round((position[0] - camera.offset.x) * camera.zoom),
            round((position[1] - camera.offset.y) * camera.zoom),
        )
        radius = max(1, round(Bonfire.PROTECTION_RADIUS * camera.zoom))
        valid = self.can_place(position)
        color = (87, 190, 113) if valid else (207, 89, 73)
        pygame.draw.circle(screen, color, center, radius, max(1, round(2 * camera.zoom)))
        preview_rect = camera.apply(
            pygame.Rect(
                round(position[0] - Bonfire.SIZE[0] / 2),
                round(position[1] - Bonfire.SIZE[1] / 2),
                *Bonfire.SIZE,
            )
        )
        pygame.draw.rect(screen, color, preview_rect, 2)
        if valid:
            pygame.draw.line(
                screen,
                (126, 91, 56),
                (preview_rect.left + 8, preview_rect.bottom - 5),
                (preview_rect.right - 8, preview_rect.bottom - 10),
                max(2, round(5 * camera.zoom)),
            )
            pygame.draw.polygon(
                screen,
                (242, 133, 52),
                (
                    (preview_rect.centerx, preview_rect.top + 6),
                    (preview_rect.centerx - 7, preview_rect.bottom - 9),
                    (preview_rect.centerx + 8, preview_rect.bottom - 9),
                ),
            )
        else:
            pygame.draw.line(
                screen,
                color,
                preview_rect.topleft,
                preview_rect.bottomright,
                max(2, round(3 * camera.zoom)),
            )

    def draw_glows(self, screen, camera):
        for fire in self.bonfires:
            fire.draw_glow(screen, camera)
