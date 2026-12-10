"""Ground-level visual feedback for the nearest buried treasure."""

import math

import pygame


def _blend_color(first, second, amount):
    return tuple(
        round(start + (end - start) * amount)
        for start, end in zip(first, second)
    )


def draw_proximity_indicator(
    screen,
    camera,
    world_position,
    nearest_distance,
    detection_range,
    elapsed,
    target_world_position=None,
    advanced_detection=False,
):
    """Draw a pulsing, high-contrast ground ring separate from the carried tool."""
    if detection_range <= 0:
        return

    strength = 0.0
    if nearest_distance is not None:
        strength = max(
            0.0,
            min(1.0, 1 - nearest_distance / detection_range),
        )

    pulse = (math.sin(elapsed * 3.2) + 1) / 2
    radius_x = max(
        18,
        round((32 + strength * 12 + pulse * 3) * camera.zoom),
    )
    radius_y = max(
        8,
        round((12 + strength * 5 + pulse * 2) * camera.zoom),
    )
    center = camera.apply(
        pygame.Rect(
            round(world_position[0]),
            round(world_position[1] + 6),
            1,
            1,
        )
    ).center
    color = _blend_color((76, 195, 190), (255, 190, 76), strength)
    glow_alpha = round(8 + strength * 14 + pulse * 4)
    ring_alpha = round(155 + strength * 90)
    surface_size = (radius_x * 2 + 28, radius_y * 2 + 16)
    indicator = pygame.Surface(
        surface_size,
        pygame.SRCALPHA,
    )
    center_point = (surface_size[0] // 2, surface_size[1] // 2)
    outer = pygame.Rect(0, 0, radius_x * 2 + 8, radius_y * 2 + 8)
    outer.center = center_point
    ring = pygame.Rect(0, 0, radius_x * 2, radius_y * 2)
    ring.center = center_point

    pygame.draw.ellipse(indicator, (22, 43, 45, glow_alpha), outer)
    pygame.draw.ellipse(
        indicator,
        (*color, min(255, ring_alpha)),
        ring,
        max(2, round(2 * camera.zoom)),
    )
    if strength >= 0.3:
        ping_radius_x = radius_x + round(5 + pulse * 5)
        ping_radius_y = radius_y + round(2 + pulse * 3)
        ping = pygame.Rect(
            0,
            0,
            ping_radius_x * 2,
            ping_radius_y * 2,
        )
        ping.center = center_point
        pygame.draw.arc(
            indicator,
            (*color, round(105 + strength * 100)),
            ping,
            math.pi * 0.1,
            math.pi * 0.9,
            max(1, round(camera.zoom)),
        )

    indicator_rect = indicator.get_rect(center=center)
    screen.blit(indicator, indicator_rect)
    if (
        advanced_detection
        and target_world_position is not None
        and nearest_distance is not None
        and nearest_distance <= detection_range
    ):
        target_screen = camera.apply(
            pygame.Rect(
                round(target_world_position[0]),
                round(target_world_position[1]),
                1,
                1,
            )
        ).center
        pygame.draw.line(screen, (118, 235, 224), center, target_screen, 2)
        pygame.draw.circle(screen, (206, 255, 225), target_screen, 5)
