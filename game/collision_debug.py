"""Optional world-space hitbox overlays for development."""

import pygame

from game import settings


def _draw_rect(screen, camera, world_rect, color, width=1):
    if world_rect.width <= 0 or world_rect.height <= 0:
        return
    rect = camera.apply(world_rect)
    if rect.colliderect(screen.get_rect()):
        pygame.draw.rect(screen, color, rect, max(1, round(width * camera.zoom)))


def _draw_world_circle(screen, camera, world_center, radius, color, width=1):
    center = camera.apply(
        pygame.Rect(round(world_center[0]), round(world_center[1]), 1, 1)
    ).center
    pygame.draw.circle(
        screen,
        color,
        center,
        max(1, round(radius * camera.zoom)),
        max(1, round(width * camera.zoom)),
    )


def draw_collision_debug(
    screen,
    camera,
    world,
    player,
    treasures,
    detection_range,
):
    """Show player/environment hitboxes, shop ranges, and treasure radii."""
    for rect in world.environment_solid_rects:
        _draw_rect(screen, camera, rect, (245, 93, 73), 2)
    for rect in world.shoreline.collision_rects:
        _draw_rect(screen, camera, rect, (66, 191, 225), 2)
    for rect in world.river.collision_rects:
        _draw_rect(screen, camera, rect, (63, 135, 230), 2)

    for location in world.market_locations:
        _draw_rect(
            screen,
            camera,
            location.counter_rect,
            (250, 221, 88),
            2,
        )
        _draw_rect(
            screen,
            camera,
            location.interaction_rect,
            (89, 217, 134),
            1,
        )

    if player is None:
        return

    _draw_rect(
        screen,
        camera,
        player.collision_rect,
        (69, 255, 121),
        2,
    )
    center = player.collision_rect.center
    _draw_world_circle(
        screen,
        camera,
        center,
        detection_range,
        (70, 201, 245),
    )
    _draw_world_circle(
        screen,
        camera,
        center,
        settings.DIG_RANGE,
        (255, 249, 183),
        2,
    )
    if treasures is not None:
        for treasure in treasures.treasures:
            position = treasure.position
            point = camera.apply(
                pygame.Rect(round(position.x), round(position.y), 1, 1)
            ).center
            if screen.get_rect().collidepoint(point):
                pygame.draw.circle(screen, (255, 80, 206), point, 4)
