"""Reusable pixel-art style buttons and hit testing."""

import math

import pygame

from game import settings


def draw_button(
    screen,
    font,
    rect,
    label,
    mouse_position=None,
    pressed_position=None,
    selected=False,
):
    """Draw a menu button with hover, keyboard focus, and press feedback."""
    hovered = mouse_position is not None and rect.collidepoint(mouse_position)
    pressed = pressed_position is not None and rect.collidepoint(pressed_position)
    fill_color = settings.HUD_PANEL_COLOR
    if hovered or selected:
        fill_color = (255, 232, 175)
    if pressed:
        fill_color = (238, 204, 139)

    pygame.draw.rect(
        screen,
        settings.HUD_PANEL_SHADOW_COLOR,
        rect.move(3, 3),
    )
    pygame.draw.rect(screen, settings.HUD_PANEL_BORDER_COLOR, rect)
    pygame.draw.rect(screen, fill_color, rect.inflate(-4, -4))
    if hovered or selected:
        pygame.draw.rect(
            screen,
            settings.RARITY_COLORS["Uncommon"],
            rect,
            2,
        )

    offset = 2 if pressed else 0
    if label is not None:
        text = font.render(label, True, settings.HUD_TEXT_COLOR)
        screen.blit(
            text,
            text.get_rect(center=(rect.centerx, rect.centery + offset)),
        )
    return rect


def button_at(rectangles, position):
    """Return the index of the button under a screen position, if any."""
    for index, rect in enumerate(rectangles):
        if rect.collidepoint(position):
            return index
    return None


def draw_beach_cursor(screen, position, elapsed=0.0, pressed=False):
    """Draw a small shell-shaped pointer in the screen's UI layer."""
    x, y = position
    pointer = (
        (x, y),
        (x + 18, y + 13),
        (x + 11, y + 15),
        (x + 8, y + 22),
        (x + 5, y + 20),
        (x + 7, y + 13),
    )
    shadow = tuple((point_x + 2, point_y + 3) for point_x, point_y in pointer)
    pygame.draw.polygon(screen, (77, 61, 43), shadow)
    pygame.draw.polygon(
        screen,
        (237, 199, 144) if pressed else (255, 242, 207),
        pointer,
    )
    pygame.draw.lines(screen, (98, 70, 49), True, pointer, 1)

    shell_center = (x + 8, y + 8)
    shell_color = (223, 142, 106) if pressed else (239, 177, 127)
    pygame.draw.circle(screen, (114, 75, 53), shell_center, 5)
    pygame.draw.circle(screen, shell_color, shell_center, 4)
    for rib_x in (-2, 0, 2):
        pygame.draw.line(
            screen,
            (255, 224, 172),
            (shell_center[0] + rib_x, shell_center[1] - 3),
            (shell_center[0], shell_center[1] + 3),
            1,
        )

    glint = round((math.sin(elapsed * 4) + 1) * 0.5)
    pygame.draw.circle(
        screen,
        (105, 189, 176),
        (x + 16, y + 19),
        1 + glint,
    )
