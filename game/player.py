"""Player character movement and drawing."""

import math

import pygame

from game import settings
from game.animation import AnimationController
from game.character_art import draw_character
from game.ui import get_scratch_surface


class Player:
    """A player character that moves around the larger beach world."""

    HIT_REACTION_SECONDS = 0.32

    def __init__(self):
        start_x = (settings.WORLD_WIDTH - settings.PLAYER_WIDTH) / 2
        beach_depth = settings.BEACH_ZONE_BOTTOM - settings.BEACH_OBJECT_MIN_Y
        start_y = round(settings.BEACH_OBJECT_MIN_Y + beach_depth * 0.35)
        self.position = pygame.Vector2(start_x, start_y)
        self.rect = pygame.Rect(
            round(start_x),
            round(start_y),
            settings.PLAYER_WIDTH,
            settings.PLAYER_HEIGHT,
        )
        self.collision_rect = pygame.Rect(
            self.rect.x + settings.PLAYER_COLLISION_OFFSET[0],
            self.rect.y + settings.PLAYER_COLLISION_OFFSET[1],
            settings.PLAYER_COLLISION_WIDTH,
            settings.PLAYER_COLLISION_HEIGHT,
        )
        self.animation = AnimationController()
        self.hit_timer = 0.0
        self.hit_direction = 1

    def update(
        self,
        pressed_keys,
        delta_time,
        world_bounds=None,
        solid_rects=(),
        action="idle",
    ):
        """Move, resolve solid-object collisions, and advance character animation."""
        if world_bounds is None:
            world_bounds = pygame.Rect(
                0,
                0,
                settings.WORLD_WIDTH,
                settings.WORLD_HEIGHT,
            )

        direction = pygame.Vector2(0, 0)

        if pressed_keys[pygame.K_a] or pressed_keys[pygame.K_LEFT]:
            direction.x -= 1
        if pressed_keys[pygame.K_d] or pressed_keys[pygame.K_RIGHT]:
            direction.x += 1
        if pressed_keys[pygame.K_w] or pressed_keys[pygame.K_UP]:
            direction.y -= 1
        if pressed_keys[pygame.K_s] or pressed_keys[pygame.K_DOWN]:
            direction.y += 1

        if direction.length_squared() > 0:
            direction = direction.normalize()

        movement = direction * settings.PLAYER_SPEED * delta_time
        next_x = max(
            world_bounds.left,
            min(
                self.position.x + movement.x,
                world_bounds.right - self.rect.width,
            ),
        )
        candidate = self.collision_rect.copy()
        candidate.x = round(next_x + settings.PLAYER_COLLISION_OFFSET[0])
        if not any(candidate.colliderect(rect) for rect in solid_rects):
            self.position.x = next_x
            self.collision_rect.x = candidate.x

        next_y = max(
            world_bounds.top,
            min(
                self.position.y + movement.y,
                world_bounds.bottom - self.rect.height,
            ),
        )
        candidate = self.collision_rect.copy()
        candidate.y = round(next_y + settings.PLAYER_COLLISION_OFFSET[1])
        if not any(candidate.colliderect(rect) for rect in solid_rects):
            self.position.y = next_y
            self.collision_rect.y = candidate.y

        self.rect.topleft = (round(self.position.x), round(self.position.y))
        self.collision_rect.topleft = (
            self.rect.x + settings.PLAYER_COLLISION_OFFSET[0],
            self.rect.y + settings.PLAYER_COLLISION_OFFSET[1],
        )
        self.animation.update(delta_time, direction, action)
        self.update_hit_reaction(delta_time)

    def react_to_hit(self, source_position):
        """Start a brief, visual knockback response without changing health."""
        source = pygame.Vector2(source_position)
        self.hit_direction = 1 if source.x <= self.rect.centerx else -1
        self.hit_timer = self.HIT_REACTION_SECONDS

    def update_hit_reaction(self, delta_time):
        self.hit_timer = max(0.0, self.hit_timer - max(0.0, delta_time))

    def set_position(self, position):
        """Move the player and keep its render and collision rectangles aligned."""
        self.position.update(position)
        self.rect.topleft = (
            round(self.position.x),
            round(self.position.y),
        )
        self.collision_rect.topleft = (
            self.rect.x + settings.PLAYER_COLLISION_OFFSET[0],
            self.rect.y + settings.PLAYER_COLLISION_OFFSET[1],
        )
        self.hit_timer = 0.0

    def draw(self, screen, equipped_cosmetics=None, render_rect=None):
        """Draw through the replaceable, animation-aware character renderer."""
        target_rect = render_rect or self.rect
        if self.hit_timer > 0:
            progress = 1 - self.hit_timer / self.HIT_REACTION_SECONDS
            fade = self.hit_timer / self.HIT_REACTION_SECONDS
            target_rect = target_rect.move(
                round(math.sin(progress * math.tau * 2.5) * 5 * fade)
                * self.hit_direction,
                0,
            )
        draw_character(
            screen,
            target_rect,
            equipped_cosmetics,
            self.animation.pose,
        )
        if self.hit_timer > 0:
            scale = target_rect.width / settings.PLAYER_WIDTH
            reaction = get_scratch_surface(
                (target_rect.width + 12, target_rect.height + 12)
            )
            alpha = round(190 * self.hit_timer / self.HIT_REACTION_SECONDS)
            pygame.draw.ellipse(
                reaction,
                (255, 104, 96, alpha),
                reaction.get_rect(),
                width=max(1, round(2 * scale)),
            )
            screen.blit(reaction, target_rect.move(-6, -6))
