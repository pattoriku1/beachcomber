"""Cached, crisp pixel-art icons for the permanent treasure index."""

import math
from functools import lru_cache

import pygame

from game import settings
from game.treasure import TREASURE_CATALOG


ICON_SIZE = 32
TREASURES_BY_INDEX = {item.index: item for item in TREASURE_CATALOG}


def _star_points(center, outer_radius, inner_radius, count=5):
    return tuple(
        (
            round(
                center[0]
                + math.cos(-math.pi / 2 + index * math.pi / count)
                * (outer_radius if index % 2 == 0 else inner_radius)
            ),
            round(
                center[1]
                + math.sin(-math.pi / 2 + index * math.pi / count)
                * (outer_radius if index % 2 == 0 else inner_radius)
            ),
        )
        for index in range(count * 2)
    )


def _draw_treasure_art(surface, index):
    dark = (74, 57, 46)
    cream = (250, 229, 183)
    gold = (223, 165, 70)
    coral = (229, 126, 103)
    sea = (65, 157, 164)

    if index == 1:
        pygame.draw.circle(surface, (126, 91, 60), (16, 17), 11)
        pygame.draw.circle(surface, (238, 222, 181), (16, 15), 10)
        pygame.draw.circle(surface, (250, 239, 209), (16, 14), 7, 1)
        for point in _star_points((16, 15), 6, 2):
            pygame.draw.line(surface, (194, 162, 111), (16, 15), point, 1)
        pygame.draw.circle(surface, (194, 162, 111), (16, 15), 2)
    elif index == 2:
        pygame.draw.polygon(
            surface,
            (54, 133, 149),
            ((6, 23), (12, 6), (19, 9), (26, 24), (15, 27)),
        )
        pygame.draw.polygon(
            surface,
            (107, 193, 184),
            ((12, 7), (19, 9), (15, 24), (8, 21)),
        )
        pygame.draw.line(surface, (210, 243, 220), (13, 9), (10, 19), 2)
        pygame.draw.rect(surface, (235, 248, 219), (20, 20, 3, 2))
    elif index == 3:
        pygame.draw.polygon(
            surface,
            (205, 132, 99),
            ((7, 23), (20, 8), (26, 11), (23, 24), (14, 27)),
        )
        pygame.draw.polygon(
            surface,
            (246, 190, 141),
            ((8, 22), (20, 9), (22, 14), (14, 25)),
        )
        pygame.draw.arc(surface, (128, 77, 54), (12, 14, 10, 10), 0.1, 5.7, 2)
        pygame.draw.circle(surface, (255, 225, 175), (11, 23), 2)
        pygame.draw.line(surface, (129, 83, 55), (21, 12), (28, 8), 2)
    elif index == 4:
        pygame.draw.polygon(
            surface,
            (141, 98, 63),
            ((4, 17), (11, 13), (22, 14), (28, 10), (26, 17), (29, 22),
             (20, 20), (10, 22)),
        )
        pygame.draw.polygon(surface, (173, 126, 78), ((8, 17), (21, 15), (23, 19), (11, 20)))
        pygame.draw.polygon(surface, (121, 78, 51), ((13, 15), (16, 8), (19, 15)))
        pygame.draw.polygon(surface, (121, 78, 51), ((14, 20), (18, 26), (20, 20)))
        pygame.draw.circle(surface, cream, (24, 16), 1)
    elif index == 5:
        pygame.draw.line(surface, (130, 81, 53), (16, 19), (18, 28), 2)
        pygame.draw.polygon(surface, (135, 79, 56), _star_points((15, 14), 11, 5))
        pygame.draw.polygon(surface, coral, _star_points((15, 13), 9, 4))
        pygame.draw.circle(surface, (255, 210, 141), (13, 11), 2)
        pygame.draw.circle(surface, gold, (18, 18), 2)
    elif index == 6:
        pygame.draw.rect(surface, (59, 106, 79), (10, 8, 12, 18))
        pygame.draw.ellipse(surface, (68, 139, 103), (9, 19, 14, 9))
        pygame.draw.rect(surface, (79, 152, 116), (12, 5, 8, 5))
        pygame.draw.rect(surface, (123, 80, 51), (11, 3, 10, 3))
        pygame.draw.rect(surface, (239, 220, 174), (12, 13, 8, 7))
        pygame.draw.line(surface, (153, 111, 69), (14, 15), (18, 15), 1)
        pygame.draw.line(surface, (153, 111, 69), (14, 17), (18, 17), 1)
        pygame.draw.line(surface, (186, 233, 198), (11, 10), (11, 17), 1)
    elif index == 7:
        pygame.draw.lines(surface, gold, False, ((8, 3), (11, 10), (16, 12)), 2)
        pygame.draw.lines(surface, gold, False, ((24, 3), (21, 10), (16, 12)), 2)
        pygame.draw.polygon(surface, (123, 77, 51), ((16, 10), (24, 18), (16, 28), (8, 18)))
        pygame.draw.polygon(surface, coral, ((16, 12), (21, 18), (16, 25), (11, 18)))
        pygame.draw.polygon(surface, (255, 196, 146), ((16, 12), (21, 18), (16, 18)))
        pygame.draw.rect(surface, gold, (14, 27, 4, 2))
    elif index == 8:
        pygame.draw.circle(surface, (121, 79, 40), (16, 17), 12)
        pygame.draw.circle(surface, (224, 169, 75), (16, 16), 10)
        pygame.draw.circle(surface, (255, 213, 112), (13, 12), 5, 1)
        for hole in ((13, 14), (19, 14), (13, 20), (19, 20)):
            pygame.draw.circle(surface, (118, 79, 43), hole, 1)
    elif index == 9:
        pygame.draw.arc(surface, (203, 164, 94), (10, 2, 12, 11), math.pi, math.tau, 2)
        pygame.draw.rect(surface, (135, 145, 147), (7, 10, 19, 17))
        pygame.draw.rect(surface, (218, 223, 211), (9, 11, 15, 14))
        pygame.draw.rect(surface, (151, 168, 169), (15, 11, 2, 14))
        pygame.draw.polygon(surface, coral, ((16, 23), (11, 18), (12, 15), (16, 18), (20, 15), (21, 18)))
        pygame.draw.circle(surface, gold, (25, 16), 2)
    elif index == 10:
        pygame.draw.line(surface, (105, 70, 43), (6, 23), (25, 8), 10)
        pygame.draw.line(surface, (226, 173, 82), (7, 22), (24, 9), 6)
        pygame.draw.line(surface, (255, 224, 133), (9, 20), (23, 10), 2)
        pygame.draw.line(surface, (128, 78, 44), (8, 17), (12, 22), 3)
        pygame.draw.line(surface, (128, 78, 44), (21, 7), (25, 12), 3)
        pygame.draw.circle(surface, (79, 149, 160), (25, 8), 3)
    elif index == 11:
        for pearl_index in range(9):
            angle = math.pi + pearl_index * math.pi / 8
            point = (round(16 + math.cos(angle) * 11), round(12 - math.sin(angle) * 11))
            pygame.draw.circle(surface, (135, 103, 70), point, 3)
            pygame.draw.circle(surface, (248, 239, 215), point, 2)
        pygame.draw.circle(surface, (255, 255, 239), (8, 19), 1)
        pygame.draw.circle(surface, gold, (16, 23), 3)
    elif index == 12:
        pygame.draw.rect(surface, (143, 92, 48), (13, 2, 6, 5))
        pygame.draw.rect(surface, gold, (11, 6, 10, 4))
        pygame.draw.circle(surface, (113, 72, 39), (16, 19), 12)
        pygame.draw.circle(surface, (225, 177, 82), (16, 18), 10)
        pygame.draw.circle(surface, (255, 241, 190), (16, 18), 7)
        pygame.draw.line(surface, dark, (16, 18), (16, 12), 2)
        pygame.draw.line(surface, dark, (16, 18), (21, 20), 2)
        pygame.draw.circle(surface, coral, (16, 18), 2)
    elif index == 13:
        pygame.draw.circle(surface, (104, 72, 47), (16, 17), 13)
        pygame.draw.circle(surface, (224, 171, 83), (16, 16), 11, 2)
        pygame.draw.circle(surface, (52, 94, 103), (16, 16), 8)
        pygame.draw.polygon(surface, (228, 107, 88), ((16, 5), (19, 17), (16, 15), (13, 17)))
        pygame.draw.polygon(surface, cream, ((16, 27), (13, 15), (16, 17), (19, 15)))
        pygame.draw.circle(surface, gold, (16, 16), 2)
    elif index == 14:
        pygame.draw.ellipse(surface, (133, 82, 57), (4, 4, 23, 12))
        pygame.draw.ellipse(surface, (236, 179, 129), (6, 5, 20, 9))
        pygame.draw.ellipse(surface, coral, (4, 16, 16, 12))
        pygame.draw.line(surface, (112, 73, 52), (8, 20), (25, 22), 2)
        for tooth in range(6):
            x = 10 + tooth * 3
            pygame.draw.line(surface, cream, (x, 21), (x, 28), 1)
        pygame.draw.circle(surface, gold, (7, 20), 2)
    elif index == 15:
        pygame.draw.arc(surface, (125, 79, 43), (5, 3, 23, 24), math.pi, math.tau, 4)
        pygame.draw.arc(surface, gold, (7, 5, 19, 20), math.pi, math.tau, 2)
        pygame.draw.line(surface, gold, (8, 15), (23, 27), 3)
        pygame.draw.line(surface, (255, 218, 119), (24, 15), (9, 27), 2)
        pygame.draw.circle(surface, sea, (16, 16), 2)
        pygame.draw.rect(surface, (118, 75, 43), (5, 24, 8, 4))
    elif index == 16:
        pygame.draw.circle(surface, (53, 142, 163), (16, 17), 13)
        pygame.draw.circle(surface, (132, 221, 211), (16, 16), 10)
        pygame.draw.circle(surface, (220, 250, 226), (13, 13), 6)
        pygame.draw.circle(surface, (92, 186, 183), (19, 20), 5)
        pygame.draw.circle(surface, (247, 255, 224), (12, 12), 2)
    elif index == 17:
        pygame.draw.rect(surface, (128, 81, 41), (5, 16, 22, 12))
        pygame.draw.polygon(surface, (201, 140, 50), ((5, 17), (7, 5), (13, 13), (16, 3), (20, 13), (26, 5), (27, 17)))
        pygame.draw.rect(surface, (239, 190, 78), (7, 18, 18, 7))
        for x, gem_color in ((10, coral), (16, sea), (22, (155, 112, 192))):
            pygame.draw.rect(surface, gem_color, (x - 2, 19, 4, 4))
    elif index == 18:
        pygame.draw.polygon(surface, (64, 130, 166), ((16, 3), (27, 18), (25, 25), (20, 29), (12, 29), (7, 24), (5, 18)))
        pygame.draw.polygon(surface, (120, 203, 211), ((16, 6), (22, 18), (18, 26), (12, 24), (9, 19)))
        pygame.draw.line(surface, (227, 247, 222), (15, 9), (11, 17), 2)
        pygame.draw.circle(surface, (242, 255, 232), (21, 21), 2)
    elif index == 19:
        pygame.draw.line(surface, (122, 76, 40), (16, 5), (16, 28), 5)
        pygame.draw.line(surface, gold, (16, 6), (16, 27), 3)
        pygame.draw.line(surface, gold, (7, 6), (7, 16), 3)
        pygame.draw.line(surface, gold, (25, 6), (25, 16), 3)
        pygame.draw.line(surface, (255, 213, 113), (7, 7), (16, 15), 3)
        pygame.draw.line(surface, (255, 213, 113), (25, 7), (16, 15), 3)
        pygame.draw.line(surface, gold, (7, 6), (16, 5), 3)
        pygame.draw.line(surface, gold, (16, 5), (25, 6), 3)
        pygame.draw.circle(surface, coral, (16, 15), 2)
    elif index == 20:
        pygame.draw.rect(surface, (119, 78, 47), (5, 6, 23, 21))
        pygame.draw.polygon(surface, (238, 205, 143), ((4, 5), (25, 4), (28, 26), (7, 28)))
        pygame.draw.line(surface, (187, 136, 81), (8, 10), (24, 9), 1)
        pygame.draw.lines(surface, (62, 123, 104), False, ((9, 22), (14, 17), (18, 19), (23, 12)), 2)
        pygame.draw.line(surface, coral, (19, 11), (26, 18), 2)
        pygame.draw.line(surface, coral, (26, 11), (19, 18), 2)
    elif index == 21:
        pygame.draw.circle(surface, (57, 83, 72), (16, 16), 13)
        pygame.draw.circle(surface, (218, 177, 91), (16, 16), 11, 2)
        pygame.draw.circle(surface, (89, 160, 139), (16, 16), 8, 2)
        pygame.draw.polygon(surface, (236, 119, 86), ((16, 4), (19, 16), (16, 14), (13, 16)))
        pygame.draw.polygon(surface, (203, 228, 183), ((16, 27), (13, 16), (16, 18), (19, 16)))
        pygame.draw.line(surface, (245, 220, 137), (16, 8), (16, 24), 1)
        pygame.draw.circle(surface, (250, 230, 160), (16, 16), 2)
    elif index == 22:
        pygame.draw.circle(surface, (92, 68, 45), (9, 9), 7)
        pygame.draw.circle(surface, (235, 190, 95), (9, 9), 5)
        pygame.draw.circle(surface, (81, 93, 79), (9, 9), 2)
        pygame.draw.rect(surface, (195, 139, 63), (13, 7, 15, 5))
        pygame.draw.rect(surface, (231, 184, 88), (15, 8, 12, 3))
        pygame.draw.rect(surface, (143, 92, 48), (21, 11, 3, 8))
        pygame.draw.rect(surface, (143, 92, 48), (26, 11, 3, 5))
        pygame.draw.line(surface, (252, 221, 128), (14, 8), (26, 8), 1)
    else:
        pygame.draw.polygon(surface, (56, 70, 63), ((8, 4), (22, 3), (28, 10), (26, 25), (18, 29), (6, 25), (4, 12)))
        pygame.draw.polygon(surface, (103, 120, 91), ((9, 7), (21, 6), (25, 12), (23, 23), (17, 26), (8, 22), (7, 13)))
        pygame.draw.circle(surface, (42, 75, 70), (16, 16), 7, 2)
        pygame.draw.line(surface, (127, 220, 180), (16, 9), (16, 23), 2)
        pygame.draw.line(surface, (127, 220, 180), (10, 16), (22, 16), 2)
        pygame.draw.circle(surface, (226, 242, 178), (16, 16), 3)
        pygame.draw.line(surface, (193, 173, 113), (8, 8), (11, 11), 1)
        pygame.draw.line(surface, (193, 173, 113), (23, 23), (26, 25), 1)


@lru_cache(maxsize=23)
def _treasure_icon(item_index):
    definition = TREASURES_BY_INDEX[item_index]
    surface = pygame.Surface((ICON_SIZE, ICON_SIZE), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, (81, 64, 48, 65), (3, 26, 26, 5))
    _draw_treasure_art(surface, item_index)
    pygame.draw.rect(
        surface,
        settings.RARITY_COLORS[definition.rarity],
        (5, 29, 22, 2),
    )
    if definition.story_artifact:
        pygame.draw.rect(surface, (249, 216, 139), (1, 1, 30, 30), 1)
        for point in ((3, 3), (28, 3), (3, 28), (28, 28)):
            pygame.draw.rect(surface, (255, 235, 167), (*point, 2, 2))
    return surface


@lru_cache(maxsize=1)
def _mystery_icon():
    surface = pygame.Surface((ICON_SIZE, ICON_SIZE), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, (48, 70, 76), (3, 3, 26, 26))
    pygame.draw.ellipse(surface, (109, 146, 143), (5, 5, 22, 22), 2)
    pygame.draw.arc(surface, (219, 217, 180), (10, 8, 12, 10), 3.5, 6.2, 3)
    pygame.draw.line(surface, (219, 217, 180), (21, 13), (17, 18), 3)
    pygame.draw.rect(surface, (219, 217, 180), (15, 20, 3, 3))
    pygame.draw.circle(surface, (219, 217, 180), (16, 25), 1)
    return surface


def draw_treasure_icon(
    screen,
    item_index,
    center,
    size=28,
    discovered=True,
):
    """Draw a cached pixel-art treasure or the same mystery mark for locks."""
    if size <= 0:
        raise ValueError("Treasure icon size must be positive.")
    if discovered and item_index not in TREASURES_BY_INDEX:
        raise KeyError(f"Unknown treasure index: {item_index}")
    icon = _treasure_icon(item_index) if discovered else _mystery_icon()
    if size != ICON_SIZE:
        icon = pygame.transform.scale(icon, (size, size))
    rect = icon.get_rect(center=center)
    screen.blit(icon, rect)
    return rect
