"""Player cottage, interior interactions, and persistent home progress."""

import json
import math
import random
from functools import lru_cache
from pathlib import Path

import pygame

from game.asset_loader import load_png
from game import settings
from game.ui import draw_button


SLEEP_OPTIONS = ("Sleep", "Cancel")
SLEEP_FADE_SECONDS = 0.38


def sleep_button_rects():
    return (
        pygame.Rect(430, 414, 190, 54),
        pygame.Rect(660, 414, 190, 54),
    )


def draw_house_prompt(screen, font, text):
    lines = []
    line = ""
    max_width = settings.WINDOW_WIDTH - 48
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and font.size(candidate)[0] > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)

    labels = [font.render(line, True, settings.HUD_TEXT_COLOR) for line in lines]
    panel = pygame.Rect(
        0,
        0,
        max(label.get_width() for label in labels) + 24,
        len(labels) * font.get_linesize() + 12,
    )
    panel.midbottom = (
        settings.WINDOW_WIDTH // 2,
        settings.WINDOW_HEIGHT - 32,
    )
    pygame.draw.rect(screen, settings.HUD_PANEL_SHADOW_COLOR, panel.move(3, 3))
    pygame.draw.rect(screen, settings.HUD_PANEL_BORDER_COLOR, panel)
    pygame.draw.rect(screen, settings.HUD_PANEL_COLOR, panel.inflate(-4, -4))
    for index, label in enumerate(labels):
        screen.blit(
            label,
            (
                panel.centerx - label.get_width() // 2,
                panel.y + 6 + index * font.get_linesize(),
            ),
        )


@lru_cache(maxsize=32)
def _glow_surface(radius, color, intensity=72):
    surface = pygame.Surface(
        (radius * 2 + 1, radius * 2 + 1),
        pygame.SRCALPHA,
    )
    center = (radius, radius)
    for step in range(24, 0, -1):
        ratio = step / 24
        alpha = round(intensity * (1 - ratio))
        pygame.draw.circle(
            surface,
            (*color, alpha),
            center,
            max(1, round(radius * ratio)),
        )
    return surface


@lru_cache(maxsize=8)
def _night_overlay(size, phase="night"):
    surface = pygame.Surface(size, pygame.SRCALPHA)
    tint = (88, 60, 43, 28) if phase == "evening" else (17, 26, 40, 62)
    surface.fill(tint)
    return surface


def _draw_contact_shadow(screen, rect, width_padding=8, height=9):
    """Add a quiet, close shadow under furniture instead of a bright oval."""
    shadow = pygame.Rect(
        rect.x - width_padding // 2 + 2,
        rect.bottom - max(3, height // 2),
        rect.width + width_padding,
        height,
    )
    pygame.draw.ellipse(screen, (105, 78, 58), shadow)
    pygame.draw.ellipse(screen, (128, 94, 66), shadow.inflate(-6, -4))


def _draw_asset(screen, relative_path, rect):
    """Blit one cached atlas sprite at its fixed interior size."""
    sprite = load_png(relative_path, rect.size)
    if sprite is None:
        return False
    screen.blit(sprite, rect.topleft)
    return True


def _draw_rug(screen, rect, colors, stripe_step=18):
    shadow = rect.move(2, 3)
    pygame.draw.rect(screen, (105, 77, 57), shadow)
    pygame.draw.rect(screen, colors[0], rect)
    inner = rect.inflate(-8, -8)
    pygame.draw.rect(screen, colors[1], inner, 1)
    for row, y in enumerate(range(inner.y + 8, inner.bottom - 5, 11)):
        dash_x = inner.x + 5 + (row % 2) * 4
        while dash_x < inner.right - 5:
            dash_width = 4 + (row + dash_x // max(1, stripe_step)) % 4
            pygame.draw.line(
                screen,
                colors[2],
                (dash_x, y),
                (min(inner.right - 4, dash_x + dash_width), y),
                1,
            )
            dash_x += max(10, stripe_step - 4)
    # Short, uneven ends suggest hand-woven fringe without a repeated border motif.
    for offset in (7, 19, 34, 51):
        if offset < rect.width - 7:
            pygame.draw.line(
                screen,
                colors[1],
                (rect.x + offset, rect.bottom - 1),
                (rect.x + offset + (1 if offset % 2 else -1), rect.bottom + 2),
                1,
            )


def _draw_lantern(screen, center, scale=1, lit=False):
    x, y = center
    width = max(1, round(14 * scale))
    height = max(1, round(20 * scale))
    cap_height = max(2, round(4 * scale))
    line_width = max(1, round(2 * scale))
    body = pygame.Rect(
        round(x - width / 2),
        round(y - height / 2),
        width,
        height,
    )
    pygame.draw.ellipse(
        screen,
        (89, 61, 43),
        pygame.Rect(body.x - 4, body.bottom - 1, body.width + 8, 5),
    )
    handle = pygame.Rect(
        body.centerx - width // 3,
        body.y - cap_height * 2,
        width,
        cap_height * 3,
    )
    pygame.draw.arc(
        screen,
        (67, 48, 37),
        handle,
        math.pi,
        math.tau,
        line_width,
    )
    pygame.draw.rect(
        screen,
        (79, 52, 38),
        (body.x - 2, body.y - cap_height, body.width + 4, cap_height),
    )
    pygame.draw.rect(screen, (106, 68, 43), body)
    glass = body.inflate(-max(4, round(6 * scale)), -max(4, round(6 * scale)))
    glass_color = (238, 190, 112) if lit else (172, 137, 91)
    flame_color = (255, 231, 166) if lit else (205, 177, 126)
    pygame.draw.rect(screen, glass_color, glass)
    pygame.draw.rect(
        screen,
        flame_color,
        pygame.Rect(glass.centerx - 1, glass.y + 2, 2, max(2, glass.height - 4)),
    )
    pygame.draw.rect(
        screen,
        (69, 48, 37),
        (body.x - 3, body.bottom - 2, body.width + 6, cap_height),
    )
    pygame.draw.line(
        screen,
        (171, 120, 71),
        (body.left + 2, body.y + 2),
        (body.left + 2, body.bottom - 2),
        1,
    )


def _draw_plant(screen, center_x, bottom_y, scale, pot_color):
    root_y = round(bottom_y - 26 * scale)
    leaf_colors = ((49, 91, 66), (63, 111, 72), (83, 127, 78))
    leaves = (
        ((-2, 0), (-29, -23), (-26, -9), (-7, 6)),
        ((-1, 1), (-28, -12), (-24, 2), (-6, 8)),
        ((-1, 0), (-15, -36), (-8, -38), (2, -5)),
        ((2, 0), (8, -37), (18, -30), (8, -4)),
        ((3, 2), (30, -23), (27, -9), (8, 5)),
        ((2, 2), (13, -26), (20, -16), (7, 7)),
    )
    pot_footprint = pygame.Rect(
        round(center_x - 15 * scale),
        round(bottom_y - 4 * scale),
        max(1, round(30 * scale)),
        max(1, round(4 * scale)),
    )
    _draw_contact_shadow(screen, pot_footprint, width_padding=8, height=6)
    for index, leaf in enumerate(leaves):
        points = [
            (
                round(center_x + x * scale),
                round(root_y + y * scale),
            )
            for x, y in leaf
        ]
        pygame.draw.polygon(screen, leaf_colors[index % len(leaf_colors)], points)
        pygame.draw.line(
            screen,
            (121, 153, 98),
            points[0],
            points[1],
            max(1, round(scale * 2)),
        )
    pygame.draw.line(
        screen,
        (79, 112, 62),
        (round(center_x), root_y),
        (round(center_x), round(bottom_y - 19 * scale)),
        max(1, round(scale * 2)),
    )
    pot = pygame.Rect(
        round(center_x - 15 * scale),
        round(bottom_y - 24 * scale),
        max(1, round(30 * scale)),
        max(1, round(21 * scale)),
    )
    pygame.draw.rect(screen, (77, 51, 40), pot.inflate(4, 3))
    pygame.draw.rect(screen, pot_color, pot)
    pygame.draw.rect(
        screen,
        (195, 139, 86),
        (pot.x - 2, pot.y, pot.width + 4, max(2, round(4 * scale))),
    )
    pygame.draw.rect(
        screen,
        (115, 77, 51),
        (pot.x + 3, pot.bottom - max(4, round(6 * scale)), pot.width - 6, 3),
    )


class HouseProgress:
    """Persist the local time of day and number of successful sleeps."""

    def __init__(self, save_path=None):
        project_folder = Path(__file__).resolve().parent.parent
        self.save_path = (
            Path(save_path)
            if save_path is not None
            else project_folder / "data" / "house.json"
        )
        self.time_seconds = float(settings.IN_GAME_START_HOUR * 3600)
        self.sleep_count = 0
        self._load()

    @property
    def start_hour(self):
        return self.time_seconds / 3600

    def save_time(self, total_game_seconds):
        self.time_seconds = float(total_game_seconds) % 86400
        self.save()

    def record_sleep(self, total_game_seconds):
        self.time_seconds = float(total_game_seconds) % 86400
        self.sleep_count += 1
        self.save()

    def reset(self):
        self.time_seconds = float(settings.IN_GAME_START_HOUR * 3600)
        self.sleep_count = 0
        self.save()

    def save(self):
        save_data = {
            "version": 1,
            "time_seconds": self.time_seconds,
            "sleep_count": self.sleep_count,
        }
        temporary_path = self.save_path.with_suffix(
            self.save_path.suffix + ".tmp"
        )
        self.save_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path.write_text(
            json.dumps(save_data, indent=2),
            encoding="utf-8",
        )
        temporary_path.replace(self.save_path)

    def _load(self):
        if not self.save_path.exists():
            return

        save_data = json.loads(self.save_path.read_text(encoding="utf-8"))
        if (
            not isinstance(save_data, dict)
            or type(save_data.get("version")) is not int
            or save_data["version"] != 1
        ):
            raise ValueError("The home save file has an invalid format.")

        time_seconds = save_data.get("time_seconds")
        sleep_count = save_data.get("sleep_count")
        if (
            isinstance(time_seconds, bool)
            or not isinstance(time_seconds, (int, float))
            or not math.isfinite(time_seconds)
            or not 0 <= time_seconds < 86400
        ):
            raise ValueError("The saved home time is invalid.")
        if type(sleep_count) is not int or sleep_count < 0:
            raise ValueError("The saved sleep count is invalid.")

        self.time_seconds = float(time_seconds)
        self.sleep_count = sleep_count


class PlayerHouse:
    """A fixed cottage in the beach world with a safe, separate interior."""

    EXTERIOR_RECT = pygame.Rect(1350, 1240, 176, 146)
    INTERIOR_BOUNDS = pygame.Rect(150, 100, 980, 530)
    INTERIOR_SPAWN = (620, 492)
    STARTING_BED_SPAWN = (318, 348)
    ROOM_RECT = pygame.Rect(150, 100, 980, 530)
    FLOOR_RECT = pygame.Rect(184, 170, 912, 434)
    BED_RUG_RECT = pygame.Rect(216, 292, 232, 137)
    BED_RUG_ASSET_PATH = "cottage/interior/decorations/rug_seafoam.png"
    BED_RUG_ASSET_SIZE = (232, 122)
    TABLE_RUG_ASSET_PATH = "cottage/interior/decorations/rug_round_woven.png"
    TABLE_RUG_ASSET_SIZE = (154, 116)
    BED_RECT = pygame.Rect(228, 202, 190, 142)
    BED_SPRITE_PATH = "cottage/interior/furniture/bed.png"
    BED_SPRITE_SIZE = (202, 154)
    BED_SPRITE_OFFSET = (-6, -6)
    BED_SOLID = pygame.Rect(218, 190, 210, 166)
    BED_INTERACTION_RECT = pygame.Rect(190, 352, 282, 108)
    BEDSIDE_TABLE_RECT = pygame.Rect(448, 236, 46, 52)
    BEDSIDE_SPRITE_RECT = pygame.Rect(444, 192, 58, 96)
    BEDSIDE_TABLE_SOLID = pygame.Rect(454, 258, 34, 26)
    BOOKSHELF_RECT = pygame.Rect(508, 162, 148, 104)
    BOOKSHELF_SPRITE_RECT = pygame.Rect(500, 118, 164, 166)
    BOOKSHELF_SOLID = pygame.Rect(516, 230, 132, 31)
    CHEST_RECT = pygame.Rect(704, 198, 88, 66)
    CHEST_SPRITE_RECT = pygame.Rect(698, 188, 100, 76)
    CHEST_SOLID = pygame.Rect(710, 228, 76, 30)
    KITCHEN_RECT = pygame.Rect(874, 212, 178, 95)
    KITCHEN_SPRITE_RECT = pygame.Rect(856, 177, 214, 141)
    KITCHEN_SOLID = pygame.Rect(880, 265, 166, 37)
    PANTRY_SPRITE_RECT = pygame.Rect(870, 127, 126, 82)
    HANGING_PAN_SPRITE_RECT = pygame.Rect(1024, 134, 34, 58)
    EXIT_INTERACTION_RECT = pygame.Rect(570, 525, 140, 112)
    TABLE_RUG_RECT = pygame.Rect(605, 360, 198, 115)
    TABLE_RECT = pygame.Rect(647, 369, 116, 66)
    TABLE_SPRITE_RECT = pygame.Rect(635, 350, 140, 94)
    TABLE_SOLID = pygame.Rect(654, 398, 102, 34)
    WORKBENCH_INTERACTION_RECT = pygame.Rect(614, 414, 166, 88)
    CLOSET_RECT = pygame.Rect(994, 340, 82, 126)
    CLOSET_SOLID = pygame.Rect(1002, 423, 66, 34)
    CLOSET_INTERACTION_RECT = CLOSET_RECT.inflate(80, 84)
    STOOL_RECT = pygame.Rect(770, 407, 38, 44)
    STOOL_SPRITE_RECT = pygame.Rect(765, 404, 48, 56)
    STOOL_SOLID = pygame.Rect(776, 428, 26, 20)
    CONSOLE_RECT = pygame.Rect(254, 518, 170, 62)
    CONSOLE_SPRITE_RECT = pygame.Rect(245, 464, 188, 124)
    LOWER_LEFT_PLANT_SPRITE_RECT = pygame.Rect(187, 444, 72, 100)
    LOWER_RIGHT_PLANT_SPRITE_RECT = pygame.Rect(957, 463, 68, 96)
    STORAGE_SACK_SPRITE_RECT = pygame.Rect(1033, 516, 62, 72)
    CONSOLE_SOLID = pygame.Rect(261, 550, 156, 27)
    STARTER_KIT_RECT = pygame.Rect(542, 418, 76, 48)
    STARTER_KIT_INTERACTION_RECT = STARTER_KIT_RECT.inflate(140, 144)
    LEFT_PLANT_SOLID = pygame.Rect(208, 505, 30, 34)
    LOWER_RIGHT_PLANT_SOLID = pygame.Rect(974, 534, 30, 31)
    STORAGE_BASKET_SOLID = pygame.Rect(1043, 558, 39, 29)

    def __init__(self):
        rect = self.EXTERIOR_RECT
        self.exterior_solid_rect = pygame.Rect(
            rect.x + 18,
            rect.y + 52,
            rect.width - 36,
            rect.height - 54,
        )
        self.entrance_rect = pygame.Rect(
            rect.centerx - 54,
            rect.bottom - 8,
            108,
            76,
        )
        self.monster_safe_area = rect.inflate(120, 110)
        self.exterior_spawn = pygame.Vector2(
            rect.centerx - 76,
            rect.bottom + 5,
        )
        self.interior_solids = (
            pygame.Rect(150, 100, 980, 38),
            pygame.Rect(150, 100, 38, 530),
            pygame.Rect(1092, 100, 38, 530),
            pygame.Rect(150, 604, 420, 26),
            pygame.Rect(710, 604, 420, 26),
            self.BED_SOLID,
            self.BEDSIDE_TABLE_SOLID,
            self.BOOKSHELF_SOLID,
            self.CHEST_SOLID,
            self.KITCHEN_SOLID,
            self.TABLE_SOLID,
            self.STOOL_SOLID,
            self.CONSOLE_SOLID,
            self.CLOSET_SOLID,
            self.LEFT_PLANT_SOLID,
            self.LOWER_RIGHT_PLANT_SOLID,
            self.STORAGE_BASKET_SOLID,
        )
        self.inside = False
        self._return_position = None
        self.elapsed = 0.0
        self._interior_phase = "day"
        randomizer = random.Random(17)
        self._dust_motes = tuple(
            (
                randomizer.randrange(215, 1065),
                randomizer.randrange(150, 560),
                randomizer.random() * math.tau,
                randomizer.choice((0.45, 0.7, 0.9)),
            )
            for _ in range(12)
        )

    @property
    def exterior_lamp_position(self):
        rect = self.EXTERIOR_RECT
        return (rect.x + 43, rect.y + 79)

    @property
    def interior_lamp_position(self):
        table = self.TABLE_RECT
        return (table.centerx - 13, table.y + 18)

    @property
    def bedside_lamp_position(self):
        return (
            self.BEDSIDE_SPRITE_RECT.centerx,
            self.BEDSIDE_SPRITE_RECT.y + 28,
        )

    def update(self, delta_time):
        self.elapsed += max(0.0, delta_time)

    def near_entrance(self, player_rect):
        return player_rect.colliderect(self.entrance_rect)

    def near_bed(self, player_rect):
        return player_rect.colliderect(self.BED_INTERACTION_RECT)

    def near_exit(self, player_rect):
        return player_rect.colliderect(self.EXIT_INTERACTION_RECT)

    def near_starter_kit(self, player_rect):
        return player_rect.colliderect(self.STARTER_KIT_INTERACTION_RECT)

    def near_workbench(self, player_rect):
        return player_rect.colliderect(self.WORKBENCH_INTERACTION_RECT)

    def near_closet(self, player_rect):
        return player_rect.colliderect(self.CLOSET_INTERACTION_RECT)

    def _draw_closet(self, screen):
        closet = self.CLOSET_RECT
        _draw_contact_shadow(screen, closet, width_padding=12, height=10)
        pygame.draw.rect(screen, (77, 48, 36), closet)
        pygame.draw.rect(screen, (145, 93, 59), closet.inflate(-6, -6))
        pygame.draw.rect(screen, (111, 69, 48), (closet.x + 37, closet.y + 3, 5, closet.height - 6))
        for door_x in (closet.x + 9, closet.x + 47):
            door = pygame.Rect(door_x, closet.y + 8, 26, closet.height - 18)
            pygame.draw.rect(screen, (171, 119, 75), door)
            pygame.draw.rect(screen, (113, 72, 49), door, 2)
            pygame.draw.line(screen, (198, 148, 98), (door.x + 5, door.y + 6), (door.x + 5, door.bottom - 6), 1)
            pygame.draw.circle(screen, (226, 187, 116), (door.right - 5, door.centery), 2)

    def _draw_starter_kit(self, screen):
        kit = self.STARTER_KIT_RECT
        pygame.draw.ellipse(
            screen,
            (102, 75, 52),
            (kit.x + 4, kit.bottom - 3, kit.width - 8, 10),
        )
        pygame.draw.rect(screen, (101, 64, 43), (kit.x + 5, kit.y + 18, 66, 25))
        pygame.draw.rect(screen, (157, 105, 62), (kit.x + 2, kit.y + 13, 72, 11))
        pygame.draw.rect(screen, (193, 145, 86), (kit.x + 8, kit.y + 16, 60, 4))
        pygame.draw.rect(screen, (73, 52, 39), (kit.x + 34, kit.y + 15, 9, 28))
        pygame.draw.rect(screen, (213, 179, 111), (kit.x + 36, kit.y + 24, 5, 4))

        # Compact silhouettes identify the detector and shovel in the open case.
        pygame.draw.line(
            screen,
            (116, 92, 66),
            (kit.x + 14, kit.y + 13),
            (kit.x + 27, kit.y - 4),
            4,
        )
        pygame.draw.polygon(
            screen,
            (173, 157, 127),
            (
                (kit.x + 23, kit.y - 7),
                (kit.x + 35, kit.y - 4),
                (kit.x + 30, kit.y + 3),
                (kit.x + 22, kit.y + 1),
            ),
        )
        pygame.draw.line(
            screen,
            (72, 87, 81),
            (kit.x + 50, kit.y + 11),
            (kit.x + 60, kit.y - 1),
            3,
        )
        pygame.draw.ellipse(
            screen,
            (74, 111, 101),
            (kit.x + 54, kit.y - 8, 16, 11),
            3,
        )

    def crossed_entrance(
        self,
        previous_rect,
        current_rect,
        movement_input=(0, 0),
        delta_time=0.0,
    ):
        """Return whether the player reached the exterior doorway from below."""
        doorway_half_width = 20
        doorway_left = self.EXTERIOR_RECT.centerx - doorway_half_width
        doorway_right = self.EXTERIOR_RECT.centerx + doorway_half_width
        threshold_y = self.exterior_solid_rect.bottom
        direction = pygame.Vector2(movement_input)
        if direction.length_squared() > 1:
            direction.normalize_ip()
        reached_wall = (
            direction.y < 0
            and current_rect.top > threshold_y
            and current_rect.top - threshold_y
            <= abs(direction.y) * settings.PLAYER_SPEED * max(0.0, delta_time) + 1
        )
        return (
            (
                previous_rect.top > threshold_y
                and current_rect.top <= threshold_y
                or reached_wall
            )
            and doorway_left <= current_rect.centerx <= doorway_right
        )

    def crossed_exit(self, previous_rect, current_rect):
        """Return whether the player moved down through the interior doorway."""
        doorway_left = self.interior_solids[3].right
        doorway_right = self.interior_solids[4].left
        threshold_y = self.interior_solids[3].top
        return (
            previous_rect.bottom < threshold_y
            and current_rect.bottom >= threshold_y
            and current_rect.left >= doorway_left
            and current_rect.right <= doorway_right
        )

    @property
    def exterior_doorstep_spawn(self):
        """A clear outdoor position directly in front of the cottage door."""
        return pygame.Vector2(
            self.EXTERIOR_RECT.centerx - settings.PLAYER_WIDTH // 2,
            self.exterior_solid_rect.bottom
            + 1
            - settings.PLAYER_COLLISION_OFFSET[1],
        )

    def reset_session(self):
        self.inside = False
        self._return_position = None

    def enter(self, player, return_position=None, spawn_position=None):
        if self.inside:
            return False
        self._return_position = pygame.Vector2(
            player.position if return_position is None else return_position
        )
        player.set_position(
            self.INTERIOR_SPAWN if spawn_position is None else spawn_position
        )
        self.inside = True
        return True

    def exit(self, player):
        if not self.inside:
            return False
        position = self._return_position or self.exterior_spawn
        player.set_position(position)
        self._return_position = None
        self.inside = False
        return True

    def draw_exterior(self, screen, rect):
        shadow = pygame.Rect(
            rect.x + 12,
            rect.bottom - 8,
            rect.width - 24,
            16,
        )
        pygame.draw.ellipse(screen, settings.SAND_SHADOW_COLOR, shadow)

        deck = pygame.Rect(rect.x + 8, rect.y + 83, rect.width - 16, 43)
        pygame.draw.rect(screen, (111, 77, 51), deck)
        pygame.draw.rect(screen, (170, 123, 75), deck.inflate(-5, -5))
        for plank_y in range(deck.y + 8, deck.bottom - 2, 9):
            pygame.draw.line(
                screen,
                (137, 96, 59),
                (deck.x + 4, plank_y),
                (deck.right - 4, plank_y),
                1,
            )

        body = pygame.Rect(rect.x + 23, rect.y + 42, rect.width - 46, 75)
        pygame.draw.rect(screen, (121, 78, 51), body)
        for plank_y in range(body.y + 7, body.bottom, 12):
            pygame.draw.line(
                screen,
                (169, 119, 74),
                (body.x + 3, plank_y),
                (body.right - 3, plank_y),
                2,
            )

        roof = (
            (rect.x + 5, rect.y + 48),
            (rect.centerx, rect.y + 5),
            (rect.right - 5, rect.y + 48),
            (rect.right - 15, rect.y + 55),
            (rect.centerx, rect.y + 21),
            (rect.x + 15, rect.y + 55),
        )
        pygame.draw.polygon(screen, (111, 70, 47), roof)
        pygame.draw.lines(
            screen,
            (188, 135, 80),
            False,
            ((rect.x + 17, rect.y + 43), (rect.centerx, rect.y + 13),
             (rect.right - 17, rect.y + 43)),
            4,
        )
        for x in range(rect.x + 25, rect.right - 20, 13):
            pygame.draw.line(
                screen,
                (142, 95, 57),
                (x, rect.y + 39),
                (x + 7, rect.y + 48),
                2,
            )

        for post_x in (rect.x + 20, rect.right - 26):
            pygame.draw.rect(
                screen,
                (111, 72, 48),
                (post_x, rect.y + 72, 8, 58),
            )
            pygame.draw.rect(
                screen,
                (185, 135, 81),
                (post_x + 2, rect.y + 74, 3, 54),
            )

        for window_x in (rect.x + 39, rect.right - 67):
            window = pygame.Rect(window_x, rect.y + 62, 26, 29)
            pygame.draw.rect(screen, (91, 63, 47), window.inflate(4, 4))
            pygame.draw.rect(screen, (116, 188, 183), window)
            pygame.draw.line(screen, (232, 224, 172), window.midtop, window.midbottom, 2)
            pygame.draw.line(screen, (232, 224, 172), window.midleft, window.midright, 2)

        door = pygame.Rect(rect.centerx - 17, rect.y + 74, 34, 55)
        pygame.draw.rect(screen, (71, 52, 42), door)
        pygame.draw.rect(screen, (150, 99, 60), door.inflate(-5, -3))
        pygame.draw.line(
            screen,
            (100, 67, 45),
            (door.centerx, door.y + 2),
            (door.centerx, door.bottom - 2),
            2,
        )
        pygame.draw.circle(
            screen,
            (239, 191, 92),
            (door.right - 6, door.centery),
            2,
        )

        lamp_x, lamp_y = self.exterior_lamp_position
        lamp_x = rect.x + (lamp_x - self.EXTERIOR_RECT.x)
        lamp_y = rect.y + (lamp_y - self.EXTERIOR_RECT.y)
        pygame.draw.rect(screen, (86, 61, 43), (lamp_x - 4, lamp_y - 7, 8, 14))
        pygame.draw.rect(screen, (247, 199, 101), (lamp_x - 2, lamp_y - 5, 4, 9))
        pygame.draw.rect(screen, (105, 75, 48), (lamp_x - 6, lamp_y - 8, 12, 2))
        pygame.draw.rect(screen, (105, 75, 48), (lamp_x - 6, lamp_y + 6, 12, 2))

        for step in range(3):
            stair = pygame.Rect(
                rect.centerx - 29 + step * 3,
                rect.y + 122 + step * 7,
                58 - step * 6,
                7,
            )
            pygame.draw.rect(screen, (126, 84, 52), stair)
            pygame.draw.line(
                screen,
                (190, 142, 88),
                stair.topleft,
                stair.topright,
                2,
            )

    def draw_exterior_glow(self, screen, camera, enabled):
        if not enabled:
            return
        world_x, world_y = self.exterior_lamp_position
        center = (
            round((world_x - camera.offset.x) * camera.zoom),
            round((world_y - camera.offset.y) * camera.zoom),
        )
        radius = max(1, round(88 * camera.zoom))
        glow = _glow_surface(radius, (255, 190, 99))
        if camera.zoom != 1:
            glow = pygame.transform.scale(
                glow,
                (radius * 2 + 1, radius * 2 + 1),
            )
        screen.blit(glow, glow.get_rect(center=center))
        flicker = round((math.sin(self.elapsed * 11) + 1) * 1.5)
        pygame.draw.circle(
            screen,
            (255, 223, 142),
            center,
            max(1, round(camera.zoom * (3 + flicker))),
        )

    def _draw_bed(self, screen):
        bed = self.BED_RECT
        sprite = load_png(self.BED_SPRITE_PATH, self.BED_SPRITE_SIZE)
        if sprite is None:
            self._draw_bed_procedural(screen)
            return

        _draw_contact_shadow(screen, bed.inflate(12, 0), width_padding=10, height=12)
        screen.blit(
            sprite,
            (bed.x + self.BED_SPRITE_OFFSET[0], bed.y + self.BED_SPRITE_OFFSET[1]),
        )

    def _draw_bed_rug(self, screen):
        sprite = load_png(self.BED_RUG_ASSET_PATH, self.BED_RUG_ASSET_SIZE)
        if sprite is None:
            _draw_rug(
                screen,
                self.BED_RUG_RECT,
                ((73, 91, 80), (119, 126, 101), (92, 107, 86)),
                20,
            )
            return

        screen.blit(
            sprite,
            sprite.get_rect(center=self.BED_RUG_RECT.center),
        )

    def _draw_table_rug(self, screen):
        rect = pygame.Rect((0, 0), self.TABLE_RUG_ASSET_SIZE)
        rect.center = self.TABLE_RUG_RECT.center
        if not _draw_asset(screen, self.TABLE_RUG_ASSET_PATH, rect):
            _draw_rug(
                screen,
                self.TABLE_RUG_RECT.inflate(-38, -28),
                ((128, 98, 68), (174, 148, 111), (146, 123, 91)),
                18,
            )

    def _draw_bed_procedural(self, screen):
        bed = self.BED_RECT
        _draw_contact_shadow(screen, bed.inflate(12, 0), width_padding=10, height=12)
        pygame.draw.rect(screen, (68, 43, 35), bed.inflate(10, 8))
        headboard = pygame.Rect(bed.x - 5, bed.y - 5, bed.width + 10, 27)
        pygame.draw.rect(screen, (83, 48, 36), headboard)
        pygame.draw.rect(screen, (150, 83, 49), headboard.inflate(-7, -5))
        pygame.draw.rect(
            screen,
            (194, 126, 73),
            (headboard.x + 5, headboard.y + 4, headboard.width - 10, 4),
        )

        mattress = pygame.Rect(
            bed.x + 8,
            bed.y + 14,
            bed.width - 16,
            bed.height - 27,
        )
        pygame.draw.rect(screen, (194, 158, 125), mattress)
        pygame.draw.rect(screen, (232, 218, 190), mattress.inflate(-8, -8))
        for pillow_x in (mattress.x + 10, mattress.centerx + 2):
            pillow = pygame.Rect(pillow_x, mattress.y + 4, 51, 30)
            pygame.draw.rect(screen, (190, 164, 136), pillow.move(2, 2))
            pygame.draw.rect(screen, (241, 231, 208), pillow)
            pygame.draw.line(
                screen,
                (218, 205, 183),
                (pillow.x + 5, pillow.y + 5),
                (pillow.right - 5, pillow.y + 5),
                2,
            )

        blanket = pygame.Rect(
            mattress.x + 2,
            mattress.y + 47,
            mattress.width - 4,
            mattress.height - 49,
        )
        pygame.draw.rect(screen, (55, 105, 105), blanket)
        pygame.draw.rect(
            screen,
            (76, 130, 128),
            (blanket.x + 3, blanket.y + 3, blanket.width - 6, 6),
        )
        pygame.draw.rect(
            screen,
            (221, 190, 132),
            (blanket.x, blanket.y, blanket.width, 4),
        )
        pygame.draw.line(
            screen,
            (35, 83, 87),
            blanket.midbottom,
            (blanket.midbottom[0], blanket.bottom - 2),
            2,
        )
        pygame.draw.rect(
            screen,
            (143, 88, 52),
            (bed.x - 2, bed.bottom - 19, bed.width + 4, 13),
        )
        for leg_x in (bed.x + 4, bed.right - 12):
            pygame.draw.rect(
                screen,
                (86, 51, 36),
                (leg_x, bed.bottom - 8, 9, 15),
            )
            pygame.draw.rect(
                screen,
                (184, 116, 66),
                (leg_x + 2, bed.bottom - 7, 3, 8),
            )

    def _draw_bedside_table(self, screen):
        table = self.BEDSIDE_TABLE_RECT
        if _draw_asset(
            screen,
            "cottage/interior/furniture/bedside_table_lantern.png",
            self.BEDSIDE_SPRITE_RECT,
        ):
            return
        _draw_contact_shadow(screen, table, width_padding=7, height=7)
        pygame.draw.rect(screen, (79, 47, 36), (table.x + 6, table.y + 25, 8, 34))
        pygame.draw.rect(screen, (79, 47, 36), (table.right - 14, table.y + 25, 8, 34))
        pygame.draw.rect(screen, (103, 56, 38), (table.x, table.y + 16, table.width, 12))
        pygame.draw.rect(screen, (174, 101, 57), (table.x + 2, table.y + 18, table.width - 4, 7))
        pygame.draw.rect(screen, (130, 73, 46), (table.x + 3, table.y + 31, table.width - 6, 20))
        pygame.draw.rect(screen, (208, 154, 91), (table.x + 6, table.y + 34, table.width - 12, 2))
        pygame.draw.circle(screen, (237, 193, 122), (table.centerx, table.y + 42), 2)
        _draw_lantern(
            screen,
            (table.centerx, table.y + 10),
            0.9,
            lit=self._interior_phase != "day",
        )

    def _draw_bookshelf(self, screen):
        shelf = self.BOOKSHELF_RECT
        if _draw_asset(
            screen,
            "cottage/interior/furniture/bookshelf_vine.png",
            self.BOOKSHELF_SPRITE_RECT,
        ):
            return
        _draw_contact_shadow(screen, shelf, width_padding=8, height=8)
        pygame.draw.rect(screen, (70, 43, 34), shelf)
        pygame.draw.rect(screen, (137, 75, 44), shelf.inflate(-7, -6))
        pygame.draw.rect(screen, (191, 117, 64), (shelf.x + 3, shelf.y + 3, shelf.width - 6, 7))
        pygame.draw.rect(screen, (83, 50, 37), (shelf.x + 5, shelf.y + 48, shelf.width - 10, 7))
        pygame.draw.rect(screen, (83, 50, 37), (shelf.x + 5, shelf.y + 84, shelf.width - 10, 7))
        book_colors = (
            (61, 91, 91),
            (139, 82, 60),
            (166, 133, 88),
            (72, 78, 76),
            (133, 111, 79),
            (66, 91, 73),
            (153, 99, 65),
            (79, 108, 105),
            (121, 73, 57),
            (161, 130, 91),
        )
        x = shelf.x + 12
        for index, color in enumerate(book_colors[:7]):
            width = 8 + index % 3
            height = 28 + (index * 7) % 10
            pygame.draw.rect(
                screen,
                color,
                (x, shelf.y + 11 + 39 - height, width, height),
            )
            pygame.draw.line(
                screen,
                (222, 187, 126),
                (x + 2, shelf.y + 15),
                (x + 2, shelf.y + 22),
                1,
            )
            x += width + 3
        x = shelf.x + 10
        for index, color in enumerate(reversed(book_colors[2:7])):
            width = 9 + index % 2
            height = 29 + (index * 5) % 9
            pygame.draw.rect(
                screen,
                color,
                (x, shelf.y + 56 + 34 - height, width, height),
            )
            pygame.draw.line(
                screen,
                (221, 186, 128),
                (x + 2, shelf.y + 62),
                (x + 2, shelf.y + 68),
                1,
            )
            x += width + 4
        pygame.draw.rect(
            screen,
            (187, 121, 68),
            (shelf.x + 4, shelf.y + 48, shelf.width - 8, 6),
        )
        pygame.draw.rect(
            screen,
            (187, 121, 68),
            (shelf.x + 4, shelf.y + 84, shelf.width - 8, 6),
        )
        _draw_plant(screen, shelf.right - 11, shelf.y + 8, 0.46, (122, 91, 67))

    def _draw_storage_chest(self, screen):
        chest = self.CHEST_RECT
        if _draw_asset(
            screen,
            "cottage/interior/furniture/storage_chest.png",
            self.CHEST_SPRITE_RECT,
        ):
            return
        _draw_contact_shadow(screen, chest, width_padding=8, height=8)
        pygame.draw.rect(screen, (66, 43, 35), chest)
        pygame.draw.rect(screen, (126, 68, 43), chest.inflate(-7, -7))
        pygame.draw.rect(
            screen,
            (176, 105, 59),
            (chest.x + 4, chest.y + 6, chest.width - 8, 8),
        )
        pygame.draw.rect(
            screen,
            (91, 54, 39),
            (chest.x + 7, chest.y + 31, chest.width - 14, 5),
        )
        pygame.draw.rect(
            screen,
            (174, 111, 63),
            (chest.x + 8, chest.y + 39, chest.width - 16, 22),
        )
        for band_x in (chest.x + 13, chest.right - 20):
            pygame.draw.rect(
                screen,
                (77, 78, 69),
                (band_x, chest.y + 3, 6, chest.height - 8),
            )
            pygame.draw.rect(
                screen,
                (156, 142, 106),
                (band_x + 1, chest.y + 4, 2, chest.height - 10),
            )
        pygame.draw.rect(
            screen,
            (210, 177, 108),
            (chest.centerx - 5, chest.y + 39, 10, 12),
        )
        pygame.draw.circle(screen, (92, 58, 39), chest.center, 2)

    def _draw_kitchen(self, screen):
        kitchen = self.KITCHEN_RECT
        if _draw_asset(
            screen,
            "cottage/interior/furniture/kitchen_stove_sink.png",
            self.KITCHEN_SPRITE_RECT,
        ):
            _draw_asset(
                screen,
                "cottage/interior/furniture/pantry_jar_shelf.png",
                self.PANTRY_SPRITE_RECT,
            )
            _draw_asset(
                screen,
                "cottage/interior/furniture/hanging_pan.png",
                self.HANGING_PAN_SPRITE_RECT,
            )
            return
        pygame.draw.rect(
            screen,
            (76, 53, 40),
            (kitchen.x + 2, kitchen.y + 62, kitchen.width - 4, 32),
        )
        pygame.draw.rect(
            screen,
            (132, 91, 60),
            (kitchen.x + 5, kitchen.y + 64, kitchen.width - 10, 30),
        )
        pygame.draw.rect(
            screen,
            (177, 124, 78),
            (kitchen.x, kitchen.y + 54, kitchen.width, 10),
        )
        pygame.draw.rect(
            screen,
            (205, 155, 102),
            (kitchen.x + 3, kitchen.y + 55, kitchen.width - 6, 3),
        )

        stove = pygame.Rect(kitchen.x + 9, kitchen.y + 15, 69, 42)
        pygame.draw.rect(screen, (48, 55, 55), stove.inflate(4, 4))
        pygame.draw.rect(screen, (112, 121, 116), stove)
        pygame.draw.rect(screen, (58, 66, 66), (stove.x + 5, stove.y + 5, 59, 22))
        pygame.draw.circle(screen, (35, 40, 40), (stove.x + 23, stove.y + 15), 9)
        pygame.draw.circle(screen, (35, 40, 40), (stove.x + 49, stove.y + 15), 9)
        pygame.draw.circle(screen, (142, 128, 104), (stove.x + 23, stove.y + 15), 5, 1)
        pygame.draw.circle(screen, (142, 128, 104), (stove.x + 49, stove.y + 15), 5, 1)
        pygame.draw.rect(screen, (83, 88, 82), (stove.x + 5, stove.y + 30, 59, 9))
        pygame.draw.circle(screen, (233, 183, 102), (stove.x + 15, stove.y + 35), 2)
        pygame.draw.circle(screen, (233, 183, 102), (stove.x + 27, stove.y + 35), 2)

        sink = pygame.Rect(kitchen.x + 92, kitchen.y + 17, 75, 36)
        pygame.draw.rect(screen, (89, 99, 98), sink)
        pygame.draw.rect(screen, (171, 178, 165), sink.inflate(-6, -6))
        pygame.draw.rect(screen, (101, 117, 116), sink.inflate(-19, -12))
        pygame.draw.line(
            screen,
            (209, 211, 189),
            (sink.centerx, sink.y + 2),
            (sink.centerx, sink.y - 6),
            3,
        )
        pygame.draw.line(
            screen,
            (209, 211, 189),
            (sink.centerx, sink.y - 6),
            (sink.centerx + 10, sink.y - 6),
            3,
        )

        for door_x in (kitchen.x + 8, kitchen.x + 65, kitchen.x + 122):
            pygame.draw.rect(
                screen,
                (153, 105, 69),
                (door_x, kitchen.y + 68, 48, 25),
            )
            pygame.draw.rect(
                screen,
                (93, 66, 49),
                (door_x, kitchen.y + 68, 48, 25),
                2,
            )
            pygame.draw.circle(
                screen,
                (195, 157, 105),
                (door_x + 40, kitchen.y + 80),
                2,
            )

        shelf = pygame.Rect(kitchen.x + 2, kitchen.y - 20, 93, 10)
        pygame.draw.rect(screen, (79, 47, 37), shelf.inflate(0, 4))
        pygame.draw.rect(screen, (178, 104, 57), shelf)
        for jar_x, jar_color in (
            (shelf.x + 8, (103, 146, 132)),
            (shelf.x + 31, (224, 204, 160)),
            (shelf.x + 55, (181, 123, 72)),
        ):
            pygame.draw.rect(screen, (74, 51, 40), (jar_x, shelf.y - 17, 15, 17))
            pygame.draw.rect(screen, jar_color, (jar_x + 2, shelf.y - 14, 11, 11))
            pygame.draw.rect(screen, (80, 57, 43), (jar_x + 4, shelf.y - 21, 7, 4))

        pygame.draw.circle(
            screen,
            (100, 59, 41),
            (kitchen.right - 12, kitchen.y + 17),
            12,
        )
        pygame.draw.circle(
            screen,
            (160, 94, 57),
            (kitchen.right - 12, kitchen.y + 17),
            9,
            2,
        )
        pygame.draw.line(
            screen,
            (80, 51, 39),
            (kitchen.right - 12, kitchen.y + 6),
            (kitchen.right - 12, kitchen.y - 7),
            4,
        )

    def _draw_center_table(self, screen):
        table = self.TABLE_RECT
        if _draw_asset(
            screen,
            "cottage/interior/furniture/table_lantern_mug.png",
            self.TABLE_SPRITE_RECT,
        ):
            return
        lamp_x, lamp_y = self.interior_lamp_position
        _draw_contact_shadow(screen, table, width_padding=12, height=10)
        pygame.draw.rect(
            screen,
            (86, 61, 45),
            (table.x + 11, table.y + 30, 10, table.height - 32),
        )
        pygame.draw.rect(
            screen,
            (86, 61, 45),
            (table.right - 21, table.y + 30, 10, table.height - 32),
        )
        pygame.draw.rect(
            screen,
            (99, 66, 47),
            (table.x, table.y + 17, table.width, 16),
        )
        pygame.draw.rect(
            screen,
            (159, 109, 69),
            (table.x + 3, table.y + 18, table.width - 6, 10),
        )
        pygame.draw.line(
            screen,
            (190, 139, 94),
            (table.x + 7, table.y + 19),
            (table.right - 8, table.y + 19),
            1,
        )
        # A folded island chart marks this as the small field-work table.
        chart = pygame.Rect(table.x + 37, table.y + 7, 39, 19)
        pygame.draw.rect(screen, (105, 91, 66), chart.move(1, 2))
        pygame.draw.rect(screen, (207, 190, 151), chart)
        pygame.draw.line(screen, (151, 135, 101), chart.midtop, chart.midbottom, 1)
        pygame.draw.line(
            screen,
            (145, 131, 99),
            (chart.x + 5, chart.y + 13),
            (chart.right - 5, chart.y + 5),
            1,
        )
        pygame.draw.circle(screen, (118, 118, 90), (chart.x + 28, chart.y + 11), 2)
        _draw_lantern(
            screen,
            (lamp_x, lamp_y),
            0.88,
            lit=self._interior_phase != "day",
        )

        cup_x = table.x + table.width - 15
        cup_y = table.y + 18
        pygame.draw.ellipse(screen, (91, 72, 56), (cup_x - 5, cup_y + 7, 11, 4))
        pygame.draw.rect(screen, (174, 179, 164), (cup_x - 4, cup_y, 8, 8))
        pygame.draw.rect(screen, (210, 207, 181), (cup_x - 3, cup_y + 1, 5, 2))
        pygame.draw.arc(
            screen,
            (169, 174, 160),
            pygame.Rect(cup_x + 2, cup_y + 1, 6, 7),
            -math.pi / 2,
            math.pi / 2,
            1,
        )

    def _draw_stool(self, screen):
        stool = self.STOOL_RECT
        if _draw_asset(
            screen,
            "cottage/interior/furniture/stool.png",
            self.STOOL_SPRITE_RECT,
        ):
            return
        _draw_contact_shadow(screen, stool, width_padding=7, height=7)
        for leg_x in (stool.x + 6, stool.right - 12):
            pygame.draw.rect(
                screen,
                (90, 52, 37),
                (leg_x, stool.y + 20, 7, 24),
            )
        pygame.draw.ellipse(screen, (86, 59, 44), (stool.x, stool.y + 6, stool.width, 28))
        pygame.draw.ellipse(screen, (145, 100, 65), (stool.x + 3, stool.y + 8, stool.width - 6, 20))
        pygame.draw.line(
            screen,
            (186, 135, 91),
            (stool.x + 9, stool.y + 13),
            (stool.right - 9, stool.y + 13),
            2,
        )

    def _draw_console(self, screen):
        cabinet = self.CONSOLE_RECT
        if _draw_asset(
            screen,
            "cottage/interior/furniture/console_plant_seascape.png",
            self.CONSOLE_SPRITE_RECT,
        ):
            return
        _draw_contact_shadow(screen, cabinet, width_padding=9, height=9)
        pygame.draw.rect(screen, (77, 45, 35), (cabinet.x, cabinet.y + 13, cabinet.width, 43))
        pygame.draw.rect(
            screen,
            (139, 74, 46),
            (cabinet.x + 4, cabinet.y + 16, cabinet.width - 8, 35),
        )
        pygame.draw.rect(
            screen,
            (184, 111, 60),
            (cabinet.x - 3, cabinet.y + 9, cabinet.width + 6, 10),
        )
        pygame.draw.rect(
            screen,
            (220, 151, 83),
            (cabinet.x + 1, cabinet.y + 10, cabinet.width - 2, 4),
        )
        for drawer_x in (cabinet.x + 9, cabinet.x + 89):
            pygame.draw.rect(
                screen,
                (171, 98, 55),
                (drawer_x, cabinet.y + 25, 70, 23),
            )
            pygame.draw.rect(
                screen,
                (104, 59, 40),
                (drawer_x, cabinet.y + 25, 70, 23),
                2,
            )
            pygame.draw.circle(screen, (230, 181, 108), (drawer_x + 35, cabinet.y + 36), 2)

        picture = pygame.Rect(cabinet.x + 105, cabinet.y - 25, 42, 30)
        pygame.draw.rect(screen, (78, 49, 38), picture.inflate(6, 6))
        pygame.draw.rect(screen, (204, 151, 92), picture)
        pygame.draw.rect(
            screen,
            (99, 174, 183),
            (picture.x + 3, picture.y + 3, picture.width - 6, 12),
        )
        pygame.draw.polygon(
            screen,
            (237, 217, 171),
            (
                (picture.x + 3, picture.y + 18),
                (picture.x + 15, picture.y + 10),
                (picture.x + 22, picture.y + 17),
                (picture.x + 30, picture.y + 12),
                (picture.right - 3, picture.y + 18),
            ),
        )
        _draw_plant(screen, cabinet.x + 48, cabinet.y + 10, 0.46, (139, 88, 56))

    def _draw_plants_and_storage(self, screen):
        basket = pygame.Rect(1040, 527, 45, 55)
        if _draw_asset(
            screen,
            "cottage/interior/decorations/canvas_sack.png",
            self.STORAGE_SACK_SPRITE_RECT,
        ):
            return
        _draw_contact_shadow(screen, basket, width_padding=8, height=8)
        pygame.draw.rect(screen, (97, 60, 42), basket)
        pygame.draw.rect(screen, (173, 111, 64), basket.inflate(-6, -6))
        for stripe_y in (basket.y + 13, basket.y + 29, basket.y + 43):
            pygame.draw.line(
                screen,
                (99, 63, 43),
                (basket.x + 4, stripe_y),
                (basket.right - 4, stripe_y),
                3,
            )
        for offset, color in ((8, (188, 155, 108)), (20, (219, 191, 142)), (31, (172, 129, 84))):
            pygame.draw.polygon(
                screen,
                color,
                (
                    (basket.x + offset - 5, basket.y + 8),
                    (basket.x + offset + 1, basket.y - 14),
                    (basket.x + offset + 7, basket.y + 9),
                ),
            )
            pygame.draw.line(
                screen,
                (111, 80, 54),
                (basket.x + offset + 1, basket.y - 10),
                (basket.x + offset + 1, basket.y + 7),
                2,
            )

    def _draw_upper_right_plant(self, screen):
        _draw_plant(screen, 1027, 370, 0.66, (129, 83, 56))

    def _draw_lower_left_plant(self, screen):
        if _draw_asset(
            screen,
            "cottage/interior/decorations/palm_large_pot.png",
            self.LOWER_LEFT_PLANT_SPRITE_RECT,
        ):
            return
        _draw_plant(screen, 221, 529, 0.95, (168, 112, 69))

    def _draw_lower_right_plant(self, screen):
        if _draw_asset(
            screen,
            "cottage/interior/decorations/palm_small_pot.png",
            self.LOWER_RIGHT_PLANT_SPRITE_RECT,
        ):
            return
        _draw_plant(screen, 989, 560, 0.85, (115, 77, 54))

    def _draw_entrance_lanterns(self, screen):
        for center_x in (550, 730):
            sprite_rect = pygame.Rect(0, 0, 34, 64)
            sprite_rect.midbottom = (center_x, 604)
            if _draw_asset(
                screen,
                "cottage/interior/lighting/lantern_large.png",
                sprite_rect,
            ):
                continue
            center = (center_x, 582)
            _draw_lantern(screen, center, 0.92, lit=self._interior_phase != "day")

    def _draw_windows_and_wall_decor(self, screen, phase):
        window_specs = (
            (
                "cottage/interior/windows/window_ocean.png",
                pygame.Rect(293, 97, 120, 84),
            ),
            (
                "cottage/interior/windows/window_paned.png",
                pygame.Rect(965, 97, 120, 84),
            ),
        )
        window_sprites = tuple(
            load_png(path, rect.size)
            for path, rect in window_specs
        )
        if all(sprite is not None for sprite in window_sprites):
            for sprite, (_, rect) in zip(window_sprites, window_specs):
                screen.blit(sprite, rect.topleft)
            for path, rect in (
                (
                    "cottage/interior/decorations/frame_shell.png",
                    pygame.Rect(431, 119, 50, 52),
                ),
                (
                    "cottage/interior/decorations/frame_seascape.png",
                    pygame.Rect(679, 119, 56, 56),
                ),
                (
                    "cottage/interior/decorations/ship_wheel.png",
                    pygame.Rect(761, 122, 52, 52),
                ),
                (
                    "cottage/interior/decorations/banner_anchor.png",
                    pygame.Rect(817, 104, 50, 79),
                ),
                (
                    "cottage/interior/decorations/hook_rack.png",
                    pygame.Rect(686, 176, 68, 33),
                ),
            ):
                _draw_asset(screen, path, rect)
            return

        is_day = phase == "day"
        is_evening = phase == "evening"
        for window_x in (316, 988):
            window = pygame.Rect(window_x, 127, 74, 48)
            pygame.draw.rect(screen, (73, 45, 35), window.inflate(10, 10))
            pygame.draw.rect(
                screen,
                (76, 158, 177) if is_day else (190, 124, 103) if is_evening else (37, 61, 80),
                window,
            )
            if is_day:
                pygame.draw.rect(
                    screen,
                    (125, 205, 207),
                    (window.x + 3, window.y + 3, window.width - 6, 20),
                )
                pygame.draw.rect(
                    screen,
                    (56, 139, 150),
                    (window.x + 3, window.y + 27, window.width - 6, 17),
                )
                pygame.draw.line(
                    screen,
                    (244, 229, 188),
                    (window.x + 6, window.y + 24),
                    (window.right - 5, window.y + 24),
                    2,
                )
                pygame.draw.polygon(
                    screen,
                    (59, 110, 83),
                    (
                        (window.x + 2, window.y + 31),
                        (window.x + 19, window.y + 19),
                        (window.x + 30, window.y + 31),
                    ),
                )
                pygame.draw.polygon(
                    screen,
                    (69, 120, 87),
                    (
                        (window.right - 31, window.y + 32),
                        (window.right - 14, window.y + 16),
                        (window.right - 2, window.y + 32),
                    ),
                )
            elif is_evening:
                pygame.draw.rect(
                    screen,
                    (224, 156, 119),
                    (window.x + 3, window.y + 3, window.width - 6, 20),
                )
                pygame.draw.rect(
                    screen,
                    (111, 115, 103),
                    (window.x + 3, window.y + 27, window.width - 6, 17),
                )
                pygame.draw.circle(
                    screen,
                    (232, 193, 135),
                    (window.x + 51, window.y + 29),
                    5,
                )
                pygame.draw.line(
                    screen,
                    (226, 177, 129),
                    (window.x + 5, window.y + 25),
                    (window.right - 5, window.y + 25),
                    2,
                )
            else:
                pygame.draw.circle(
                    screen,
                    (236, 220, 173),
                    (window.x + 51, window.y + 13),
                    5,
                )
                for star_x, star_y in (
                    (window.x + 12, window.y + 10),
                    (window.x + 29, window.y + 19),
                    (window.x + 61, window.y + 28),
                ):
                    pygame.draw.rect(
                        screen,
                        (205, 205, 171),
                        (star_x, star_y, 2, 2),
                    )
                pygame.draw.rect(
                    screen,
                    (39, 82, 91),
                    (window.x + 3, window.y + 32, window.width - 6, 12),
                )
            pygame.draw.rect(screen, (203, 175, 132), window, 2)
            pygame.draw.line(screen, (216, 194, 158), window.midtop, window.midbottom, 2)
            pygame.draw.line(screen, (216, 194, 158), window.midleft, window.midright, 2)
            for curtain_x in (window.x - 12, window.right + 3):
                curtain = pygame.Rect(curtain_x, window.y, 9, window.height - 6)
                pygame.draw.rect(screen, (207, 193, 164), curtain)
                pygame.draw.rect(
                    screen,
                    (176, 160, 133),
                    (curtain.x + 2, curtain.y, 2, curtain.height),
                )
            pygame.draw.rect(
                screen,
                (84, 59, 44),
                (window.x - 13, window.y - 7, window.width + 26, 3),
            )
        # One small sea print keeps a beach-cottage cue without crowding the wall.
        art = pygame.Rect(768, 132, 44, 29)
        pygame.draw.rect(screen, (87, 63, 48), art.inflate(4, 4))
        pygame.draw.rect(screen, (176, 142, 104), art)
        pygame.draw.rect(screen, (99, 151, 157), art.inflate(-4, -4))
        pygame.draw.rect(screen, (170, 135, 102), (art.x + 2, art.y + 14, art.width - 4, 9))
        pygame.draw.circle(screen, (223, 187, 130), (art.x + 31, art.y + 8), 3)
        pygame.draw.line(screen, (221, 200, 161), (art.x + 4, art.y + 20), (art.right - 4, art.y + 20), 1)

    def draw_interior(
        self,
        screen,
        phase,
        draw_player=None,
        player_depth=None,
        starter_kit_available=False,
    ):
        """Draw the cottage and depth-sort an optional player with its furniture."""
        self._interior_phase = phase
        screen.fill((35, 48, 49))
        room = self.ROOM_RECT
        pygame.draw.rect(screen, (52, 37, 32), room.inflate(8, 8))
        pygame.draw.rect(screen, (82, 61, 47), room)
        pygame.draw.rect(screen, (132, 99, 70), room.inflate(-14, -14))
        for index, board_y in enumerate(range(room.y + 12, 155, 18)):
            pygame.draw.rect(
                screen,
                (151, 117, 82) if index % 2 == 0 else (145, 111, 78),
                (room.x + 17, board_y, room.width - 34, 14),
            )
            pygame.draw.line(
                screen,
                (122, 91, 66),
                (room.x + 18, board_y + 11),
                (room.right - 18, board_y + 11),
                1,
            )
        for beam_x in (room.x + 16, 488, 795, room.right - 33):
            pygame.draw.rect(screen, (102, 75, 54), (beam_x, room.y + 12, 9, 59))
            pygame.draw.rect(screen, (160, 122, 86), (beam_x + 2, room.y + 14, 2, 54))

        floor = self.FLOOR_RECT
        pygame.draw.rect(screen, (85, 59, 45), floor.inflate(8, 7))
        pygame.draw.rect(screen, (166, 117, 78), floor)
        plank_colors = ((176, 127, 85), (166, 116, 77), (171, 121, 81), (162, 113, 76))
        seam_rows = (
            (142, 354, 586, 820),
            (252, 492, 738),
            (184, 416, 665, 850),
            (294, 546, 782),
        )
        for index, plank_y in enumerate(range(floor.y + 2, floor.bottom, 32)):
            plank_height = min(30, floor.bottom - plank_y)
            plank = pygame.Rect(floor.x + 2, plank_y, floor.width - 4, plank_height)
            pygame.draw.rect(screen, plank_colors[index % len(plank_colors)], plank)
            pygame.draw.line(
                screen,
                (139, 95, 65),
                (plank.left, plank.bottom),
                (plank.right, plank.bottom),
                1,
            )
            for seam_offset in seam_rows[index % len(seam_rows)]:
                seam_x = floor.x + seam_offset
                if seam_x < plank.right - 8:
                    pygame.draw.line(
                        screen,
                        (139, 97, 68),
                        (seam_x, plank.y + 3),
                        (seam_x, plank.bottom - 3),
                        1,
                    )
            if index in (1, 4, 8, 11):
                grain_x = floor.x + (96 + index * 37) % (floor.width - 95)
                pygame.draw.line(
                    screen,
                    (184, 136, 96),
                    (grain_x, plank.y + 8),
                    (grain_x + 34 + index % 3 * 9, plank.y + 8),
                    1,
                )
        for mark_x, mark_y, mark_length in (
            (512, 326, 13),
            (862, 492, 22),
            (468, 507, 17),
            (901, 340, 15),
        ):
            pygame.draw.line(
                screen,
                (150, 105, 72),
                (mark_x, mark_y),
                (mark_x + mark_length, mark_y - 1),
                1,
            )
        pygame.draw.rect(screen, (84, 49, 37), (floor.x, floor.y - 5, floor.width, 9))
        pygame.draw.rect(screen, (159, 112, 78), (floor.x, floor.y - 5, floor.width, 3))

        self._draw_windows_and_wall_decor(screen, phase)
        self._draw_bed_rug(screen)
        self._draw_table_rug(screen)
        if phase != "day":
            screen.blit(_night_overlay(screen.get_size(), phase), (0, 0))

        if phase != "day":
            flicker = round(math.sin(self.elapsed * 14.2 + 0.4) * 2)
            glow_intensity = (42 if phase == "evening" else 76) + flicker
            lights = (
                (self.bedside_lamp_position, 68 if phase == "evening" else 82),
                (self.interior_lamp_position, 74 if phase == "evening" else 88),
                ((550, 582), 42 if phase == "evening" else 52),
                ((730, 582), 42 if phase == "evening" else 52),
            )
            previous_clip = screen.get_clip()
            screen.set_clip(floor)
            try:
                for light_center, radius in lights:
                    glow = _glow_surface(radius, (245, 171, 94), glow_intensity)
                    screen.blit(glow, glow.get_rect(center=light_center))
            finally:
                screen.set_clip(previous_clip)
        else:
            daylight = _glow_surface(112, (210, 205, 170), 24)
            previous_clip = screen.get_clip()
            screen.set_clip(floor)
            try:
                for window_center in ((353, 182), (1025, 182)):
                    screen.blit(daylight, daylight.get_rect(center=window_center))
            finally:
                screen.set_clip(previous_clip)

        for index, (x, y, angle, speed) in enumerate(self._dust_motes):
            drift = math.sin(self.elapsed * speed + angle) * 4
            mote_x = round(x + drift)
            mote_y = round(y + math.sin(self.elapsed * 0.7 + angle) * 7)
            pygame.draw.circle(
                screen,
                (200, 174, 139),
                (mote_x, mote_y),
                1 + (index % 2),
            )

        pygame.draw.rect(screen, (67, 43, 34), (150, 592, 420, 38))
        pygame.draw.rect(screen, (67, 43, 34), (710, 592, 420, 38))
        pygame.draw.rect(screen, (45, 45, 42), (570, 592, 140, 38))
        pygame.draw.rect(screen, (187, 119, 68), (568, 590, 144, 7))
        pygame.draw.rect(screen, (91, 53, 39), (568, 597, 5, 33))
        pygame.draw.rect(screen, (91, 53, 39), (707, 597, 5, 33))

        drawables = [
            (self.BOOKSHELF_RECT.bottom, self._draw_bookshelf),
            (self.CHEST_RECT.bottom, self._draw_storage_chest),
            (self.KITCHEN_RECT.bottom, self._draw_kitchen),
            (self.CLOSET_RECT.bottom, self._draw_closet),
            (self.BEDSIDE_TABLE_RECT.bottom, self._draw_bedside_table),
            (self.BED_SOLID.bottom, self._draw_bed),
            (self.TABLE_RECT.bottom, self._draw_center_table),
            (self.STOOL_RECT.bottom, self._draw_stool),
            (529, self._draw_lower_left_plant),
            (self.CONSOLE_RECT.bottom, self._draw_console),
            (560, self._draw_lower_right_plant),
            (588, self._draw_plants_and_storage),
            (600, self._draw_entrance_lanterns),
        ]
        if starter_kit_available:
            drawables.append(
                (self.STARTER_KIT_RECT.bottom, self._draw_starter_kit)
            )
        if draw_player is not None:
            drawables.append(
                (
                    self.INTERIOR_BOUNDS.bottom
                    if player_depth is None
                    else player_depth,
                    draw_player,
                )
            )
        for _, draw in sorted(drawables, key=lambda drawable: drawable[0]):
            draw(screen)

    def draw_sleep_confirmation(
        self,
        screen,
        font,
        small_font,
        selected_index,
        mouse_position=None,
        pressed_position=None,
    ):
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((28, 43, 45, 155))
        screen.blit(overlay, (0, 0))

        panel = pygame.Rect(330, 300, 620, 220)
        pygame.draw.rect(screen, settings.HUD_PANEL_SHADOW_COLOR, panel.move(4, 4))
        pygame.draw.rect(screen, settings.HUD_PANEL_BORDER_COLOR, panel)
        pygame.draw.rect(screen, settings.HUD_PANEL_COLOR, panel.inflate(-6, -6))
        title = font.render("Sleep until morning?", True, settings.HUD_TEXT_COLOR)
        screen.blit(title, title.get_rect(center=(panel.centerx, panel.y + 57)))
        for index, (option, rect) in enumerate(zip(SLEEP_OPTIONS, sleep_button_rects())):
            draw_button(
                screen,
                small_font,
                rect,
                option,
                mouse_position,
                pressed_position,
                index == selected_index,
            )
