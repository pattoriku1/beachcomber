"""Player cottage, interior interactions, and persistent home progress."""

import json
import math
import random
from functools import lru_cache
from pathlib import Path

import pygame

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


@lru_cache(maxsize=4)
def _glow_surface(radius, color):
    surface = pygame.Surface(
        (radius * 2 + 1, radius * 2 + 1),
        pygame.SRCALPHA,
    )
    center = (radius, radius)
    for step in range(24, 0, -1):
        ratio = step / 24
        alpha = round(3 + 20 * (1 - ratio))
        pygame.draw.circle(
            surface,
            (*color, alpha),
            center,
            max(1, round(radius * ratio)),
        )
    return surface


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
    BED_RECT = pygame.Rect(235, 190, 270, 178)
    BED_SOLID = pygame.Rect(250, 315, 240, 52)
    BED_INTERACTION_RECT = pygame.Rect(210, 348, 310, 156)
    EXIT_INTERACTION_RECT = pygame.Rect(570, 525, 140, 112)
    TABLE_RECT = pygame.Rect(800, 255, 158, 105)
    TABLE_SOLID = pygame.Rect(818, 294, 122, 62)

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
            self.TABLE_SOLID,
        )
        self.inside = False
        self._return_position = None
        self.elapsed = 0.0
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
        return (907, 278)

    def update(self, delta_time):
        self.elapsed += max(0.0, delta_time)

    def near_entrance(self, player_rect):
        return player_rect.colliderect(self.entrance_rect)

    def near_bed(self, player_rect):
        return player_rect.colliderect(self.BED_INTERACTION_RECT)

    def near_exit(self, player_rect):
        return player_rect.colliderect(self.EXIT_INTERACTION_RECT)

    def reset_session(self):
        self.inside = False
        self._return_position = None

    def enter(self, player):
        if self.inside:
            return False
        self._return_position = player.position.copy()
        player.set_position(self.INTERIOR_SPAWN)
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

    def draw_interior(self, screen, phase):
        screen.fill((38, 57, 55))
        room = pygame.Rect(150, 100, 980, 530)
        pygame.draw.rect(screen, (108, 76, 53), room)
        pygame.draw.rect(screen, (195, 145, 91), room.inflate(-30, -30))
        floor = pygame.Rect(188, 138, 904, 466)
        pygame.draw.rect(screen, (213, 171, 112), floor)
        for plank_y in range(floor.y + 9, floor.bottom, 32):
            pygame.draw.line(
                screen,
                (181, 135, 85),
                (floor.x + 2, plank_y),
                (floor.right - 2, plank_y),
                2,
            )
        for plank_x in range(floor.x + 60, floor.right, 120):
            pygame.draw.line(
                screen,
                (194, 150, 96),
                (plank_x, floor.y),
                (plank_x, floor.bottom),
                1,
            )

        wall_accent = (103, 137, 112)
        for beam_y in (144, 186):
            pygame.draw.rect(
                screen,
                wall_accent,
                (190, beam_y, 900, 5),
            )
        for beam_x in range(218, 1080, 144):
            pygame.draw.rect(screen, (151, 103, 65), (beam_x, 109, 8, 31))

        window_color = (
            (105, 185, 189)
            if phase == "day"
            else (63, 95, 128)
        )
        for window_x in (330, 955):
            window = pygame.Rect(window_x, 164, 90, 76)
            pygame.draw.rect(screen, (100, 68, 47), window.inflate(12, 12))
            pygame.draw.rect(screen, window_color, window)
            pygame.draw.line(screen, (232, 214, 162), window.midtop, window.midbottom, 4)
            pygame.draw.line(screen, (232, 214, 162), window.midleft, window.midright, 4)
            for shutter_x in (window.left - 17, window.right + 5):
                pygame.draw.rect(
                    screen,
                    (120, 82, 54),
                    (shutter_x, window.y - 2, 12, window.height + 4),
                )
                for shutter_y in range(window.y + 8, window.bottom, 14):
                    pygame.draw.line(
                        screen,
                        (164, 117, 74),
                        (shutter_x + 2, shutter_y),
                        (shutter_x + 10, shutter_y),
                        2,
                    )

        lamp_x, lamp_y = self.interior_lamp_position
        glow_radius = 150 + round(math.sin(self.elapsed * 11) * 4)
        glow = _glow_surface(glow_radius, (255, 184, 90))
        screen.blit(glow, glow.get_rect(center=(lamp_x, lamp_y)))

        bed = self.BED_RECT
        pygame.draw.rect(screen, (91, 59, 41), bed.inflate(12, 10))
        pygame.draw.rect(screen, (157, 105, 65), (bed.x, bed.y + 16, bed.width, 138))
        pygame.draw.rect(screen, (246, 230, 190), (bed.x + 12, bed.y + 24, bed.width - 24, 122))
        pygame.draw.rect(screen, (88, 147, 143), (bed.x + 12, bed.y + 83, bed.width - 24, 63))
        pygame.draw.rect(screen, (249, 235, 199), (bed.x + 22, bed.y + 30, 78, 42))
        pygame.draw.rect(screen, (212, 171, 111), (bed.x - 4, bed.y, bed.width + 8, 22))
        for post_x in (bed.x + 4, bed.right - 10):
            pygame.draw.rect(screen, (114, 75, 47), (post_x, bed.y - 16, 8, 18))
            pygame.draw.circle(screen, (218, 169, 98), (post_x + 4, bed.y - 17), 4)

        table = self.TABLE_RECT
        pygame.draw.rect(screen, (105, 70, 47), (table.x + 12, table.y + 37, 12, 65))
        pygame.draw.rect(screen, (105, 70, 47), (table.right - 24, table.y + 37, 12, 65))
        pygame.draw.rect(screen, (159, 107, 65), (table.x, table.y + 20, table.width, 23))
        pygame.draw.rect(screen, (194, 139, 86), (table.x + 3, table.y + 22, table.width - 6, 8))
        pygame.draw.rect(screen, (98, 79, 58), (table.x + 30, table.y + 8, 35, 12))
        pygame.draw.line(screen, (168, 138, 95), (table.x + 32, table.y + 12), (table.x + 62, table.y + 12), 2)
        pygame.draw.rect(screen, (108, 84, 57), (table.x + 101, table.y + 7, 19, 13))
        pygame.draw.rect(screen, (253, 213, 126), (lamp_x - 5, lamp_y - 12, 10, 22))
        pygame.draw.rect(screen, (118, 79, 46), (lamp_x - 13, lamp_y + 8, 26, 4))
        pygame.draw.rect(screen, (255, 237, 177), (lamp_x - 2, lamp_y - 8, 4, 11))

        door = pygame.Rect(574, 565, 132, 66)
        pygame.draw.rect(screen, (110, 75, 51), door)
        pygame.draw.rect(screen, (187, 137, 85), door.inflate(-10, -5))
        for plank_x in range(door.x + 15, door.right - 5, 24):
            pygame.draw.line(
                screen,
                (135, 92, 56),
                (plank_x, door.y + 4),
                (plank_x, door.bottom - 4),
                2,
            )
        pygame.draw.rect(screen, (108, 72, 47), (door.centerx - 7, door.y + 3, 14, 5))

        for index, (x, y, angle, speed) in enumerate(self._dust_motes):
            drift = math.sin(self.elapsed * speed + angle) * 4
            mote_x = round(x + drift)
            mote_y = round(y + math.sin(self.elapsed * 0.7 + angle) * 7)
            alpha = 90 + round((math.sin(self.elapsed * 2 + angle) + 1) * 55)
            pygame.draw.circle(
                screen,
                (255, 239, 192, alpha),
                (mote_x, mote_y),
                1 + (index % 2),
            )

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
