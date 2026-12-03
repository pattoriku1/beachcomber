"""Lightweight decorative crab and seabird behavior for the beach."""

import math
import random

import pygame

from game import settings
from game.ui import get_scratch_surface


class Crab:
    """A small sideways-wandering crab that stays inside its beach patch."""

    def __init__(self, area, obstacles, randomizer):
        self.area = area.copy()
        self.obstacles = obstacles
        self.rect = pygame.Rect(0, 0, 24, 15)
        self.direction = randomizer.choice((-1, 1))
        self.speed = randomizer.randint(22, 34)
        self.state = "walking"
        self.state_timer = randomizer.uniform(1.0, 3.2)
        self.phase = randomizer.random() * math.tau
        self.elapsed = 0.0
        for _ in range(60):
            self.rect.topleft = (
                randomizer.randint(area.left, area.right - self.rect.width),
                randomizer.randint(area.top, area.bottom - self.rect.height),
            )
            if not self._touches_obstacle(self.rect):
                break

    def _touches_obstacle(self, candidate):
        return any(candidate.colliderect(obstacle) for obstacle in self.obstacles)

    def update(self, delta_time):
        self.elapsed += max(0, delta_time)
        self.state_timer -= max(0, delta_time)
        if self.state_timer <= 0:
            if self.state == "hidden":
                self.state = "walking"
                self.direction *= -1
                self.state_timer = 1.4 + (self.phase % 2)
            elif math.sin(self.elapsed * 2.3 + self.phase) > 0.6:
                self.state = "hidden"
                self.state_timer = 0.65 + (self.phase % 0.45)
            else:
                self.direction *= -1
                self.state_timer = 1.0 + (self.phase % 2.5)

        if self.state == "hidden":
            return

        candidate = self.rect.move(
            round(self.direction * self.speed * delta_time),
            0,
        )
        if candidate.left < self.area.left or candidate.right > self.area.right:
            self.direction *= -1
            return
        if self._touches_obstacle(candidate):
            self.direction *= -1
            return
        self.rect = candidate

    def draw(self, screen, camera):
        screen_rect = camera.apply(self.rect)
        if screen_rect.size == self.rect.size:
            self._draw_shape(screen, screen_rect)
            return

        actor_surface = get_scratch_surface(self.rect.size)
        self._draw_shape(actor_surface, actor_surface.get_rect())
        scaled_surface = pygame.transform.scale(
            actor_surface,
            screen_rect.size,
        )
        screen.blit(scaled_surface, screen_rect)

    def _draw_shape(self, screen, rect):
        if self.state == "hidden":
            mound = pygame.Rect(
                rect.x - 3,
                rect.y + 5,
                rect.width + 6,
                rect.height - 4,
            )
            pygame.draw.ellipse(screen, (204, 174, 119), mound)
            blink = round(math.sin(self.elapsed * 2.5 + self.phase))
            for eye_x in (rect.centerx - 3, rect.centerx + 3):
                pygame.draw.rect(
                    screen,
                    (67, 55, 42),
                    (eye_x, rect.y + 8, 2, max(1, blink + 2)),
                )
            return

        step = round(math.sin(self.elapsed * 9 + self.phase) * 2)
        shell = pygame.Rect(rect.x + 5, rect.y + 3, 14, 9)
        pygame.draw.ellipse(screen, (214, 91, 62), shell)
        pygame.draw.ellipse(
            screen,
            (242, 138, 82),
            (shell.x + 3, shell.y + 2, 6, 3),
        )
        for leg_index in range(3):
            leg_x = rect.x + 6 + leg_index * 5
            offset = step if leg_index % 2 == 0 else -step
            pygame.draw.line(
                screen,
                (159, 69, 53),
                (leg_x, rect.y + 9),
                (leg_x + offset, rect.y + 14),
                2,
            )
        for side in (-1, 1):
            claw_x = shell.centerx + side * 9
            pygame.draw.line(
                screen,
                (214, 91, 62),
                (claw_x, rect.y + 7),
                (claw_x + side * 3, rect.y + 3),
                2,
            )
            pygame.draw.circle(
                screen,
                (238, 121, 71),
                (claw_x + side * 3, rect.y + 3),
                3,
            )


class Seabird:
    """A decorative bird that walks, pecks, and makes short beach flights."""

    def __init__(self, area, obstacles, randomizer):
        self.area = area.copy()
        self.obstacles = obstacles
        self.rect = pygame.Rect(0, 0, 18, 13)
        self.direction = randomizer.choice((-1, 1))
        self.speed = randomizer.randint(22, 34)
        self.flight_speed = randomizer.randint(230, 290)
        self.phase = randomizer.random() * math.tau
        self.elapsed = 0.0
        self.state = "walking"
        self.state_timer = randomizer.uniform(0.7, 2.5)
        self.randomizer = randomizer
        self.pecking = False
        for _ in range(60):
            self.rect.topleft = (
                randomizer.randint(area.left, area.right - self.rect.width),
                randomizer.randint(area.top, area.bottom - self.rect.height),
            )
            if not any(
                self.rect.colliderect(obstacle)
                for obstacle in self.obstacles
            ):
                break

    def _set_flight_direction(self):
        if self.rect.centerx < self.area.centerx:
            self.direction = 1
        else:
            self.direction = -1

    def update(self, delta_time):
        delta_time = max(0, delta_time)
        self.elapsed += delta_time
        self.state_timer -= delta_time

        if self.state_timer <= 0:
            if self.state == "flying":
                self.state = "walking"
                self.state_timer = self.randomizer.uniform(1.2, 3.4)
                self.rect.y = min(
                    max(self.rect.y, self.area.top),
                    self.area.bottom - self.rect.height,
                )
            elif self.state == "pecking":
                self.state = "walking"
                self.state_timer = self.randomizer.uniform(0.8, 2.2)
            elif self.randomizer.random() < 0.22:
                self.state = "flying"
                self.state_timer = self.randomizer.uniform(4.5, 6.0)
                self._set_flight_direction()
            elif self.randomizer.random() < 0.45:
                self.state = "pecking"
                self.state_timer = self.randomizer.uniform(0.35, 0.8)
            else:
                self.direction *= -1
                self.state_timer = self.randomizer.uniform(0.8, 2.0)

        if self.state == "flying":
            self.rect.x += round(self.direction * self.flight_speed * delta_time)
            self.rect.y = min(
                max(
                    self.area.top,
                    round(
                        self.rect.y
                        + math.sin(self.elapsed * 1.7 + self.phase) * delta_time * 8
                    ),
                ),
                self.area.bottom - self.rect.height,
            )
            if self.rect.left < self.area.left or self.rect.right > self.area.right:
                self.direction *= -1
                self.rect.clamp_ip(self.area)
            return

        if self.state == "pecking":
            return

        candidate = self.rect.move(
            round(self.direction * self.speed * delta_time),
            0,
        )
        if (
            candidate.left < self.area.left
            or candidate.right > self.area.right
            or any(candidate.colliderect(item) for item in self.obstacles)
        ):
            self.direction *= -1
            return
        self.rect = candidate

    def draw(self, screen, camera):
        screen_rect = camera.apply(self.rect)
        if screen_rect.size == self.rect.size:
            self._draw_shape(screen, screen_rect)
            return

        actor_surface = get_scratch_surface(self.rect.size)
        self._draw_shape(actor_surface, actor_surface.get_rect())
        scaled_surface = pygame.transform.scale(
            actor_surface,
            screen_rect.size,
        )
        screen.blit(scaled_surface, screen_rect)

    def _draw_shape(self, screen, rect):
        bob = 0 if self.state == "pecking" else round(
            math.sin(self.elapsed * 7 + self.phase)
        )
        center = (rect.centerx, rect.centery + bob)
        body = pygame.Rect(rect.x + 3, center[1] - 4, 12, 8)
        pygame.draw.ellipse(screen, (247, 241, 220), body)

        head_y = center[1] + (3 if self.state == "pecking" else -2)
        head_x = (
            body.right - 1
            if self.direction > 0
            else body.left + 1
        )
        pygame.draw.circle(screen, (250, 246, 230), (head_x, head_y), 4)
        beak_x = head_x + self.direction * 5
        pygame.draw.polygon(
            screen,
            (224, 159, 69),
            [
                (head_x + self.direction * 2, head_y),
                (beak_x, head_y + 1),
                (head_x + self.direction * 2, head_y + 2),
            ],
        )
        pygame.draw.circle(
            screen,
            (57, 61, 55),
            (head_x + self.direction, head_y - 1),
            1,
        )

        wing_offset = (
            round(math.sin(self.elapsed * 13 + self.phase) * 5)
            if self.state == "flying"
            else 1
        )
        pygame.draw.polygon(
            screen,
            (219, 218, 202),
            [
                (body.x + 4, body.y + 3),
                (body.centerx, body.y - wing_offset),
                (body.right - 1, body.y + 4),
            ],
        )
        if self.state != "flying":
            for foot_x in (body.x + 5, body.x + 10):
                pygame.draw.line(
                    screen,
                    (224, 159, 69),
                    (foot_x, body.bottom - 1),
                    (foot_x + self.direction, body.bottom + 2),
                    1,
                )


class Butterfly:
    """A small butterfly that loops gently inside the grassland."""

    COLORS = ((231, 153, 191), (238, 203, 111), (167, 193, 231))

    def __init__(self, area, randomizer):
        self.area = area.copy()
        self.anchor = pygame.Vector2(
            randomizer.randint(area.left + 20, area.right - 20),
            randomizer.randint(area.top + 20, area.bottom - 20),
        )
        self.phase = randomizer.random() * math.tau
        self.color = randomizer.choice(self.COLORS)
        self.elapsed = 0.0
        self.rect = pygame.Rect(round(self.anchor.x), round(self.anchor.y), 14, 11)

    def update(self, delta_time):
        self.elapsed += max(0, delta_time)
        self.rect.center = (
            round(self.anchor.x + math.sin(self.elapsed * 0.7 + self.phase) * 42),
            round(self.anchor.y + math.sin(self.elapsed * 1.1 + self.phase) * 25),
        )
        self.rect.clamp_ip(self.area)

    def draw(self, screen, camera):
        rect = camera.apply(self.rect)
        if not rect.colliderect(screen.get_rect()):
            return
        wing_spread = max(2, round((2 + abs(math.sin(self.elapsed * 13 + self.phase)) * 5) * camera.zoom))
        wing_height = max(2, round(4 * camera.zoom))
        center = rect.center
        for side in (-1, 1):
            pygame.draw.ellipse(
                screen,
                self.color,
                (
                    center[0] + side * wing_spread - wing_spread // 2,
                    center[1] - wing_height,
                    max(2, wing_spread),
                    wing_height,
                ),
            )
        pygame.draw.line(
            screen,
            (76, 78, 70),
            (center[0], center[1] - 3),
            (center[0], center[1] + 3),
            max(1, round(camera.zoom)),
        )


class BeachWildlife:
    """Create and update small, non-colliding beach animals."""

    def __init__(self, world_bounds, obstacles, river=None, shoreline=None):
        randomizer = random.Random(73)
        sand_top = settings.BEACH_OBJECT_MIN_Y + 20
        sand_bottom = settings.BEACH_ZONE_BOTTOM - 40
        beach_regions = [
            pygame.Rect(90, sand_top, 500, 220),
            pygame.Rect(700, sand_top + 180, 520, 220),
            pygame.Rect(120, sand_top + 420, 600, 220),
            pygame.Rect(850, sand_top + 440, 600, 220),
        ]
        if shoreline is not None:
            for region in beach_regions:
                region_bottom = region.bottom
                safe_top = max(
                    shoreline.coastline_y(x)
                    for x in (region.left, region.centerx, region.right)
                ) + settings.OCEAN_WAVE_RUNUP + 20
                region.top = max(region.top, round(safe_top))
                region.height = max(0, region_bottom - region.top)

        grass_top = settings.GRASS_FIELD_START_Y + 70
        grass_regions = [
            pygame.Rect(100, grass_top, 520, 370),
            pygame.Rect(740, grass_top + 80, 540, 390),
            pygame.Rect(220, grass_top + 500, 720, 390),
        ]
        regions = beach_regions + grass_regions
        if river is not None:
            regions.extend(river.river_wildlife_areas())

        bounded_regions = []
        for region in regions:
            clipped = region.clip(world_bounds)
            if region in beach_regions:
                clipped.bottom = min(clipped.bottom, sand_bottom)
            if clipped.width > 40 and clipped.height > 40:
                bounded_regions.append(clipped)

        crabs = []
        for index in range(10):
            region = bounded_regions[index % len(bounded_regions)]
            crab = Crab(region, obstacles, randomizer)
            if not any(crab.rect.colliderect(other.rect) for other in crabs):
                crabs.append(crab)

        birds = []
        if river is not None:
            river_bird_areas = river.river_wildlife_areas()
            birds.extend(
                Seabird(area, obstacles, randomizer)
                for area in river_bird_areas[:2]
                if area.width > 40 and area.height > 20
            )
        birds.extend(
            Seabird(area, obstacles, randomizer)
            for area in grass_regions
            if area.width > 40 and area.height > 20
        )
        birds.extend(
            Seabird(area, obstacles, randomizer)
            for area in beach_regions
        )
        butterfly_regions = [
            area.copy()
            for area in grass_regions
        ]
        butterflies = [
            Butterfly(butterfly_regions[index % len(butterfly_regions)], randomizer)
            for index in range(9)
        ]
        self.crabs = tuple(crabs)
        self.birds = tuple(birds)
        self.butterflies = tuple(butterflies)

    @property
    def actors(self):
        return self.crabs + self.birds + self.butterflies

    def update(self, delta_time):
        for animal in self.actors:
            animal.update(delta_time)
