"""A textured, explorable grassland beyond the riverbank."""

import math
import random
from dataclasses import dataclass

import pygame

from game import settings


@dataclass(frozen=True)
class FieldObject:
    kind: str
    rect: pygame.Rect
    solid_rect: pygame.Rect


class GrassField:
    """Procedurally place grass, winding paths, and field decorations."""

    OBJECT_SIZES = {
        "field_tree": (70, 88, (22, 56, 26, 29)),
        "bush": (50, 36, (5, 20, 40, 14)),
        "field_rock": (36, 24, (4, 8, 28, 16)),
        "flower": (18, 19, (0, 0, 0, 0)),
    }

    def __init__(self, world_bounds, river, shoreline, reserved_areas=()):
        self.bounds = world_bounds.copy()
        self.river = river
        self.shoreline = shoreline
        self.reserved_areas = tuple(reserved_areas)
        self.objects = self._create_objects()
        self.texture_marks = self._create_texture_marks()

    def top_y(self, x):
        """Return the irregular grass edge where it meets the riverbank."""
        return (
            self.river.center_y(x)
            + self.river.HALF_WIDTH
            + self.river.BANK_WIDTH
        )

    def path_y(self, x):
        """A long, gently winding trail with a second branch to the south."""
        main_path = settings.GRASS_FIELD_START_Y + 160 + math.sin(x * 0.0026 + 0.8) * 72
        return main_path

    def _create_texture_marks(self):
        randomizer = random.Random(203)
        marks = []
        colors = ((102, 158, 92), (114, 168, 97), (88, 147, 84), (127, 174, 103))
        for _ in range(520):
            for _ in range(30):
                x = randomizer.randrange(self.bounds.width)
                y = randomizer.randrange(
                    round(self.top_y(x) + 35),
                    self.bounds.bottom,
                )
                if y > self.shoreline.coastline_y(x) + settings.OCEAN_WAVE_RUNUP:
                    marks.append(
                        (
                            x,
                            y,
                            randomizer.randint(4, 15),
                            randomizer.randint(2, 7),
                            randomizer.choice(colors),
                        )
                    )
                    break
        return tuple(marks)

    def _create_objects(self):
        randomizer = random.Random(208)
        objects = []
        for kind, count in (
            ("field_tree", 21),
            ("bush", 38),
            ("field_rock", 30),
            ("flower", 110),
        ):
            width, height, solid_offsets = self.OBJECT_SIZES[kind]
            for _ in range(count):
                for _ in range(120):
                    x = randomizer.randint(34, self.bounds.width - width - 34)
                    y = randomizer.randint(
                        round(self.top_y(x) + 38),
                        self.bounds.bottom - height - 24,
                    )
                    rect = pygame.Rect(x, y, width, height)
                    if any(rect.colliderect(area) for area in self.reserved_areas):
                        continue
                    if (
                        rect.top
                        <= self.shoreline.coastline_y(rect.centerx)
                        + settings.OCEAN_WAVE_RUNUP
                    ):
                        continue
                    solid_rect = pygame.Rect(
                        x + solid_offsets[0],
                        y + solid_offsets[1],
                        solid_offsets[2],
                        solid_offsets[3],
                    )
                    if kind == "flower":
                        solid_rect.size = (0, 0)
                    if abs(rect.centery - self.path_y(rect.centerx)) < 56:
                        continue
                    if self.river.blocks_world_object(rect):
                        continue
                    if any(
                        solid_rect.inflate(10, 10).colliderect(item.solid_rect)
                        for item in objects
                        if item.solid_rect.width > 0 and item.solid_rect.height > 0
                    ):
                        continue
                    objects.append(FieldObject(kind, rect, solid_rect))
                    break
        return tuple(sorted(objects, key=lambda item: item.solid_rect.bottom))

    def draw_ground(self, screen, camera):
        """Draw varied grass colors and a curved, walkable dirt trail."""
        viewport = screen.get_rect()
        first_x = max(0, math.floor(camera.offset.x / 48) * 48 - 48)
        last_x = min(
            self.bounds.right,
            math.ceil(camera.offset.x + camera.visible_world_width) + 48,
        )
        for x in range(first_x, last_x, 48):
            next_x = min(x + 48, self.bounds.right)
            top_a = self.top_y(x)
            top_b = self.top_y(next_x)
            polygon = (
                (x, top_a),
                (next_x, top_b),
                (next_x, self.bounds.bottom),
                (x, self.bounds.bottom),
            )
            points = self._screen_points(camera, polygon)
            pygame.draw.polygon(screen, (104, 158, 91), points)

        for x, y, width, height, color in self.texture_marks:
            mark = camera.apply(pygame.Rect(x, y, width, height))
            if mark.colliderect(viewport):
                pygame.draw.ellipse(screen, color, mark)

        path_points = []
        for x in range(first_x, last_x + 65, 64):
            x = min(x, self.bounds.right)
            path_points.append((x, self.path_y(x)))
        if len(path_points) > 1:
            scaled = self._screen_points(camera, path_points)
            pygame.draw.lines(
                screen,
                (185, 157, 111),
                False,
                scaled,
                max(1, round(58 * camera.zoom)),
            )
            pygame.draw.lines(
                screen,
                (205, 178, 131),
                False,
                scaled,
                max(1, round(44 * camera.zoom)),
            )
            pygame.draw.lines(
                screen,
                (171, 144, 102),
                False,
                scaled,
                max(1, round(2 * camera.zoom)),
            )

        branch_points = (
            (self.bounds.centerx - 110, self.path_y(self.bounds.centerx - 110) + 10),
            (self.bounds.centerx - 50, self.path_y(self.bounds.centerx) + 85),
            (self.bounds.centerx + 25, self.bounds.bottom - 180),
        )
        pygame.draw.lines(
            screen,
            (185, 157, 111),
            False,
            self._screen_points(camera, branch_points),
            max(1, round(43 * camera.zoom)),
        )

        self._draw_transition(screen, camera, first_x, last_x)

    def _draw_transition(self, screen, camera, first_x, last_x):
        for x in range(first_x, last_x, 34):
            randomizer = random.Random(841 + x)
            y = self.top_y(x)
            for offset in (-17, -5, 9, 21):
                pebble_x = x + offset
                pebble_y = round(y + randomizer.randint(-4, 7))
                pebble = camera.apply(
                    pygame.Rect(pebble_x, pebble_y, randomizer.randint(3, 7), 3)
                )
                if pebble.colliderect(screen.get_rect()):
                    pygame.draw.ellipse(screen, (201, 181, 139), pebble)
            tuft = camera.apply(pygame.Rect(x + 12, round(y + 5), 10, 8))
            if tuft.colliderect(screen.get_rect()):
                pygame.draw.line(
                    screen,
                    (81, 137, 79),
                    tuft.midbottom,
                    (tuft.x + 2, tuft.y),
                    max(1, round(camera.zoom)),
                )
                pygame.draw.line(
                    screen,
                    (88, 145, 83),
                    tuft.midbottom,
                    (tuft.right - 2, tuft.y + 1),
                    max(1, round(camera.zoom)),
                )

    def draw_object(self, screen, item, rect, elapsed):
        """Render one field decoration in the shared world depth layer."""
        if item.kind == "field_tree":
            sway = math.sin(elapsed * 1.1 + item.rect.x * 0.02) * 2
            trunk = pygame.Rect(rect.centerx - 5, rect.y + 39, 10, rect.height - 39)
            pygame.draw.rect(screen, (129, 94, 58), trunk)
            center = (rect.centerx + round(sway), rect.y + 30)
            for dx, dy, radius, color in (
                (-15, 2, 20, (67, 132, 76)),
                (8, -3, 22, (77, 145, 81)),
                (0, -17, 18, (91, 156, 87)),
                (18, 8, 17, (61, 122, 72)),
            ):
                pygame.draw.circle(
                    screen,
                    color,
                    (center[0] + dx, center[1] + dy),
                    radius,
                )
            pygame.draw.circle(screen, (151, 181, 94), (center[0] - 8, center[1] - 18), 4)
        elif item.kind == "bush":
            pygame.draw.ellipse(screen, (68, 127, 73), rect)
            for offset_x, offset_y, radius in (
                (10, 13, 11),
                (25, 7, 13),
                (39, 15, 10),
            ):
                pygame.draw.circle(
                    screen,
                    (85, 148, 79),
                    (rect.x + offset_x, rect.y + offset_y),
                    radius,
                )
            if (item.rect.x + item.rect.y) % 4 == 0:
                pygame.draw.circle(screen, (227, 119, 111), (rect.centerx, rect.centery), 3)
        elif item.kind == "field_rock":
            pygame.draw.ellipse(screen, (123, 132, 117), rect)
            pygame.draw.ellipse(
                screen,
                (164, 170, 144),
                (rect.x + 5, rect.y + 3, max(2, rect.width // 2), max(2, rect.height // 2)),
            )
        else:
            flower_color = (
                (247, 220, 122),
                (240, 151, 165),
                (242, 235, 213),
                (187, 165, 226),
            )[(item.rect.x + item.rect.y) % 4]
            center = rect.center
            pygame.draw.line(
                screen,
                (77, 132, 72),
                (center[0], rect.bottom),
                (center[0], center[1]),
                max(1, round(2 * rect.width / item.rect.width)),
            )
            pygame.draw.circle(screen, (239, 191, 82), center, max(2, round(rect.width * 0.12)))
            for angle in range(0, 360, 90):
                radians = math.radians(angle)
                petal = (
                    center[0] + round(math.cos(radians) * rect.width * 0.2),
                    center[1] + round(math.sin(radians) * rect.height * 0.2),
                )
                pygame.draw.circle(
                    screen,
                    flower_color,
                    petal,
                    max(2, round(rect.width * 0.14)),
                )

    @staticmethod
    def _screen_points(camera, points):
        return tuple(
            (
                round((x - camera.offset.x) * camera.zoom),
                round((y - camera.offset.y) * camera.zoom),
            )
            for x, y in points
        )
