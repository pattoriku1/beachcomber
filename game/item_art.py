"""Compact pixel-art icons for tools and equipment shown in the HUD."""

from functools import lru_cache

import pygame


ICON_SIZE = 32
ITEM_IDS = ("shovel", "backpack", "detector", "bonfire", "flashlight")


def _draw_shovel(surface):
    pygame.draw.line(surface, (101, 67, 45), (8, 24), (22, 8), 4)
    pygame.draw.line(surface, (181, 127, 74), (9, 23), (22, 9), 2)
    pygame.draw.line(surface, (112, 76, 49), (19, 9), (24, 4), 4)
    pygame.draw.polygon(
        surface,
        (153, 167, 162),
        ((5, 23), (12, 20), (17, 26), (14, 30), (8, 29)),
    )
    pygame.draw.polygon(
        surface,
        (213, 224, 207),
        ((7, 24), (12, 22), (15, 26), (12, 28), (9, 27)),
    )


def _draw_backpack(surface):
    pygame.draw.rect(surface, (81, 69, 51), (6, 8, 20, 21), border_radius=4)
    pygame.draw.rect(surface, (171, 106, 64), (8, 9, 16, 18), border_radius=4)
    pygame.draw.rect(surface, (204, 139, 83), (10, 4, 12, 8), border_radius=3)
    pygame.draw.rect(surface, (117, 76, 50), (11, 14, 10, 9), border_radius=2)
    pygame.draw.rect(surface, (222, 186, 112), (13, 16, 6, 5))
    pygame.draw.rect(surface, (100, 75, 52), (4, 13, 4, 13))
    pygame.draw.rect(surface, (100, 75, 52), (24, 13, 4, 13))
    pygame.draw.rect(surface, (232, 194, 118), (14, 22, 4, 3))


def _draw_detector(surface):
    pygame.draw.rect(surface, (93, 70, 50), (14, 9, 4, 18))
    pygame.draw.rect(surface, (184, 132, 72), (12, 9, 8, 8))
    pygame.draw.rect(surface, (81, 129, 128), (14, 11, 4, 4))
    pygame.draw.line(surface, (108, 76, 49), (15, 25), (7, 28), 3)
    pygame.draw.arc(surface, (130, 89, 49), (3, 21, 14, 10), 0.1, 3.1, 3)
    pygame.draw.arc(surface, (224, 171, 91), (5, 22, 10, 7), 0.1, 3.1, 2)
    pygame.draw.circle(surface, (244, 224, 156), (16, 13), 1)


def _draw_bonfire(surface):
    pygame.draw.line(surface, (103, 68, 43), (5, 26), (27, 21), 5)
    pygame.draw.line(surface, (139, 90, 51), (8, 21), (25, 27), 5)
    pygame.draw.polygon(
        surface,
        (214, 101, 54),
        ((16, 4), (22, 14), (20, 23), (12, 23), (9, 17)),
    )
    pygame.draw.polygon(
        surface,
        (248, 183, 74),
        ((16, 9), (19, 16), (17, 22), (13, 21), (12, 17)),
    )
    pygame.draw.polygon(
        surface,
        (255, 229, 139),
        ((16, 14), (18, 19), (15, 22), (14, 19)),
    )


def _draw_flashlight(surface):
    pygame.draw.rect(surface, (77, 91, 91), (8, 12, 17, 9), border_radius=3)
    pygame.draw.rect(surface, (158, 173, 158), (5, 13, 7, 7))
    pygame.draw.rect(surface, (221, 204, 129), (2, 14, 4, 5))
    pygame.draw.line(surface, (52, 62, 62), (14, 19), (12, 26), 5)
    pygame.draw.line(surface, (111, 124, 107), (14, 19), (12, 25), 2)


@lru_cache(maxsize=len(ITEM_IDS))
def _item_icon(item_id):
    if item_id not in ITEM_IDS:
        raise KeyError(f"Unknown item icon: {item_id!r}")

    surface = pygame.Surface((ICON_SIZE, ICON_SIZE), pygame.SRCALPHA)
    draw_functions = {
        "shovel": _draw_shovel,
        "backpack": _draw_backpack,
        "detector": _draw_detector,
        "bonfire": _draw_bonfire,
        "flashlight": _draw_flashlight,
    }
    draw_functions[item_id](surface)
    return surface


def draw_item_icon(screen, item_id, center, size=28):
    """Draw a cached pixel-art icon for a Beachcomber tool or item."""
    if size <= 0:
        raise ValueError("Item icon size must be positive.")
    icon = _item_icon(item_id)
    if size != ICON_SIZE:
        icon = pygame.transform.scale(icon, (size, size))
    rect = icon.get_rect(center=center)
    screen.blit(icon, rect)
    return rect
