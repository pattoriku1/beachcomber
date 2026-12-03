"""A single pixel-art shadow creature that roams the distant grassland."""

import math
import random

import pygame

from game import settings
from game.difficulty import difficulty_scale


class NightMonster:
    """Roam, watch, and chase within the dark grassland areas."""

    SIZE = (54, 108)
    COLLISION_SIZE = (24, 14)
    COLLISION_OFFSET = (15, 88)
    ATTACK_SECONDS = 0.28
    EATING_SECONDS = 0.52

    def __init__(self, world_bounds, solid_rects, seed=41):
        self.world_bounds = world_bounds.copy()
        self.solid_rects = tuple(solid_rects)
        field_top = settings.GRASS_FIELD_START_Y + 42
        field_bottom = world_bounds.bottom - 48
        self.dark_areas = (
            pygame.Rect(88, field_top, 930, field_bottom - field_top),
            pygame.Rect(
                world_bounds.centerx + 250,
                field_top,
                world_bounds.right - world_bounds.centerx - 340,
                field_bottom - field_top,
            ),
        )
        self.random = random.Random(seed)
        self.position = pygame.Vector2(0, 0)
        self.rect = pygame.Rect(0, 0, *self.SIZE)
        self.collision_rect = pygame.Rect(0, 0, *self.COLLISION_SIZE)
        self.home_area = None
        self.state = "dormant"
        self.state_timer = 0.0
        self.visible_timer = 0.0
        self.cooldown = 0.0
        self.elapsed = 0.0
        self.facing_left = False
        self.moving = False
        self.wander_target = pygame.Vector2(0, 0)
        self._night_active = False
        self.protected_areas = ()
        self.safe_areas = ()
        self.current_difficulty = 0.0
        self.attack_timer = 0.0

    @property
    def visible(self):
        return self.state in (
            "roaming",
            "watching",
            "warning",
            "chasing",
            "eating",
        )

    @property
    def attack_active(self):
        return self.attack_timer > 0

    @property
    def alert(self):
        return self.visible and self.state in (
            "watching",
            "warning",
            "chasing",
        )

    def update(
        self,
        delta_time,
        is_night,
        player_rect,
        survival_days=0,
        protected_areas=(),
        safe_areas=(),
    ):
        """Update the one creature and return True when it catches the player."""
        if delta_time < 0:
            raise ValueError("Elapsed time cannot be negative.")
        scale = difficulty_scale(survival_days)
        self.current_difficulty = scale
        self.protected_areas = tuple(protected_areas)
        self.safe_areas = tuple(safe_areas)
        self.elapsed += delta_time
        self.moving = False

        if not is_night:
            self.state = "dormant"
            self.cooldown = 0.0
            self.attack_timer = 0.0
            self._night_active = False
            self.protected_areas = ()
            self.safe_areas = ()
            return False

        if not self._night_active:
            self._night_active = True
            self.state = "hidden"
            self.cooldown = self.random.uniform(3.0, 7.0) * (1 - 0.45 * scale)

        player_position = pygame.Vector2(player_rect.center)
        if any(area.collidepoint(player_position) for area in self.safe_areas):
            self._hide()
            return False
        if self._position_is_protected(player_position):
            if self.visible:
                self.state = "roaming"
                self.visible_timer = max(self.visible_timer, 5.0)
                self._leave_protected_area(delta_time, player_position, scale)
            return False

        if self.state == "hidden":
            self.cooldown -= delta_time
            if self.cooldown <= 0:
                self._appear(player_rect)
            return False

        if not self.visible:
            return False

        self.visible_timer -= delta_time
        distance = player_position.distance_to(self.rect.center)

        if self.state == "watching":
            self.facing_left = player_position.x < self.rect.centerx
            if distance <= 210 + 45 * scale:
                self.state = "warning"
                self.state_timer = 1.7
            elif distance > 760 + 80 * scale:
                self.state = "roaming"
                self.state_timer = 5.0
                self._choose_wander_target()
            else:
                self.state_timer -= delta_time
                if self.state_timer <= 0:
                    self._hide()
                    return False

        if self.state == "warning":
            self.facing_left = player_position.x < self.rect.centerx
            if distance > 300 + 70 * scale:
                self.state = "watching"
                self.state_timer = 2.2
            else:
                self.state_timer -= delta_time
                if self.state_timer <= 0:
                    self.state = "chasing"

        if self.state == "roaming":
            if distance <= 520 + 160 * scale:
                self.state = "watching"
                self.state_timer = self.random.uniform(
                    3.0 - 1.4 * scale,
                    5.0 - 2.0 * scale,
                )
                return False
            if self.visible_timer <= 0:
                self._hide()
                return False
            if self.wander_target.distance_to(self.rect.center) < 16:
                self._choose_wander_target()
            self._move_toward(
                self.wander_target,
                58 + 22 * scale,
                delta_time,
            )
            if not self.moving:
                self._choose_wander_target()

        elif self.state == "chasing":
            if distance > 760 + 80 * scale:
                self.attack_timer = 0.0
                self.state = "roaming"
                self.visible_timer = 5.0
                self._choose_wander_target()
            elif self.attack_timer > 0:
                if distance > 57:
                    self.attack_timer = 0.0
                else:
                    self.attack_timer = max(
                        0.0,
                        self.attack_timer - delta_time,
                    )
                    if self.attack_timer == 0:
                        return True
                    return False
            elif distance <= 38:
                self.attack_timer = self.ATTACK_SECONDS
                self.moving = False
            else:
                chase_target = player_position + pygame.Vector2(
                    math.sin(self.elapsed * 3.7),
                    math.cos(self.elapsed * 3.1),
                ) * (26 * scale)
                self._move_toward(
                    chase_target,
                    132 + 48 * scale,
                    delta_time,
                )
                if player_position.distance_to(self.rect.center) <= 38:
                    self.attack_timer = self.ATTACK_SECONDS

        return False

    def _appear(self, player_rect):
        player_position = pygame.Vector2(player_rect.center)
        for _ in range(2):
            area = self.random.choice(self.dark_areas)
            if area.width <= self.SIZE[0] or area.height <= self.SIZE[1]:
                continue
            for _ in range(48):
                x = self.random.randint(area.left, area.right - self.SIZE[0])
                y = self.random.randint(area.top, area.bottom - self.SIZE[1])
                self.position.update(x, y)
                self.home_area = area
                self._sync_rects()
                distance = player_position.distance_to(self.rect.center)
                if distance > 175 and self._position_is_clear(self.collision_rect):
                    self.state = "watching" if distance <= 560 else "roaming"
                    self.state_timer = self.random.uniform(
                        3.0 - 1.4 * self.current_difficulty,
                        5.0 - 2.0 * self.current_difficulty,
                    )
                    self.visible_timer = self.random.uniform(13.0, 19.0)
                    self._choose_wander_target()
                    return
        self._hide()

    def _hide(self):
        self.state = "hidden"
        self.cooldown = self.random.uniform(15.0, 24.0) * (
            1 - 0.5 * self.current_difficulty
        )
        self.attack_timer = 0.0
        self.visible_timer = 0.0
        self.moving = False

    def start_eating(self):
        self.state = "eating"
        self.state_timer = self.EATING_SECONDS
        self.attack_timer = 0.0
        self.moving = False

    def advance_eating_animation(self, delta_time):
        if self.state != "eating":
            return
        self.elapsed += max(0.0, delta_time)
        self.state_timer = max(0.0, self.state_timer - max(0.0, delta_time))

    def _position_is_protected(self, position):
        return any(
            pygame.Vector2(position).distance_to(center) <= radius
            for center, radius in self.protected_areas
        )

    def _leave_protected_area(self, delta_time, player_position, scale):
        current_position = pygame.Vector2(self.collision_rect.center)
        for center, radius in self.protected_areas:
            center = pygame.Vector2(center)
            difference = current_position - center
            if difference.length() > radius:
                continue
            if difference.length_squared() == 0:
                difference = current_position - player_position
            if difference.length_squared() == 0:
                difference.update(1, 0)
            target = center + difference.normalize() * (radius + 48)
            self._move_toward(target, 76 + 24 * scale, delta_time)
            return

    def _choose_wander_target(self):
        if self.home_area is None:
            return
        for _ in range(16):
            target = pygame.Vector2(
                self.random.randint(
                    self.home_area.left + 12,
                    self.home_area.right - self.SIZE[0] - 12,
                ),
                self.random.randint(
                    self.home_area.top + 10,
                    self.home_area.bottom - self.SIZE[1] - 8,
                ),
            )
            target_rect = pygame.Rect(
                round(target.x) + self.COLLISION_OFFSET[0],
                round(target.y) + self.COLLISION_OFFSET[1],
                *self.COLLISION_SIZE,
            )
            if self._position_is_clear(target_rect):
                self.wander_target = target
                return
        self.wander_target.update(self.rect.center)

    def _move_toward(self, target, speed, delta_time):
        difference = pygame.Vector2(target) - pygame.Vector2(self.rect.center)
        distance = difference.length()
        if distance <= 1 or delta_time == 0:
            return

        movement = difference.normalize() * min(speed * delta_time, distance)
        self.facing_left = movement.x < 0
        steps = max(1, math.ceil(movement.length() / 6))
        step = movement / steps
        moved = False
        for _ in range(steps):
            if step.x:
                next_x = self.position.x + step.x
                candidate = pygame.Rect(
                    round(next_x) + self.COLLISION_OFFSET[0],
                    self.rect.y + self.COLLISION_OFFSET[1],
                    *self.COLLISION_SIZE,
                )
                if self._position_is_clear(candidate, self.collision_rect):
                    self.position.x = next_x
                    self._sync_rects()
                    moved = True

            if step.y:
                next_y = self.position.y + step.y
                candidate = pygame.Rect(
                    self.rect.x + self.COLLISION_OFFSET[0],
                    round(next_y) + self.COLLISION_OFFSET[1],
                    *self.COLLISION_SIZE,
                )
                if self._position_is_clear(candidate, self.collision_rect):
                    self.position.y = next_y
                    moved = True
            self._sync_rects()
        self.moving = moved

    def _position_is_clear(self, collision_rect, current_rect=None):
        if self.home_area is None or not self.home_area.contains(collision_rect):
            return False
        if not self.world_bounds.contains(collision_rect):
            return False
        if any(collision_rect.colliderect(rect) for rect in self.solid_rects):
            return False
        if any(
            collision_rect.colliderect(area)
            for area in self.safe_areas
        ):
            return False

        candidate_position = pygame.Vector2(collision_rect.center)
        current_position = (
            pygame.Vector2(current_rect.center)
            if current_rect is not None
            else None
        )
        for center, radius in self.protected_areas:
            center = pygame.Vector2(center)
            candidate_distance = candidate_position.distance_to(center)
            if candidate_distance >= radius:
                continue
            if current_position is None:
                return False
            current_distance = current_position.distance_to(center)
            if current_distance >= radius or candidate_distance <= current_distance:
                return False
        return True

    def _sync_rects(self):
        self.rect.topleft = (round(self.position.x), round(self.position.y))
        self.collision_rect.topleft = (
            self.rect.x + self.COLLISION_OFFSET[0],
            self.rect.y + self.COLLISION_OFFSET[1],
        )

    def dismiss(self):
        """Hide the creature after a catch or when leaving the session."""
        self.state = "dormant"
        self.moving = False
        self.attack_timer = 0.0
        self._night_active = False
        self.protected_areas = ()
        self.safe_areas = ()

    def draw(self, screen, camera):
        if not self.visible:
            return

        bob = round(
            math.sin(self.elapsed * 3.2)
            * (1.0 if not self.moving else 2.0)
        )
        sprite = pygame.Surface(self.SIZE, pygame.SRCALPHA)
        pygame.draw.ellipse(
            sprite,
            (7, 13, 24, 125),
            (8, 97 + bob, 39, 9),
        )
        chasing = self.state == "chasing"
        movement_sway = math.sin(self.elapsed * 7.4) * (4 if self.moving else 1)
        attack_progress = (
            1 - self.attack_timer / self.ATTACK_SECONDS
            if self.attack_active
            else 0.0
        )
        attack_reach = (
            round(math.sin(attack_progress * math.pi) * 14)
            if self.attack_active
            else round((math.sin(self.elapsed * 11) + 1) * 4)
            if chasing
            else 0
        )
        eating = self.state == "eating"
        eating_reach = (
            round(abs(math.sin(self.elapsed * 18)) * 10)
            if eating
            else 0
        )
        pygame.draw.line(
            sprite,
            (23, 31, 43),
            (18, 54 + bob),
            (
                7 - attack_reach,
                70 + bob + round(movement_sway) + attack_reach // 2,
            ),
            5,
        )
        pygame.draw.line(
            sprite,
            (19, 28, 40),
            (7, 70 + bob + round(movement_sway)),
            (4, 91 + bob),
            3,
        )
        pygame.draw.line(
            sprite,
            (25, 32, 45),
            (37, 54 + bob),
            (
                48 + attack_reach,
                71 + bob - round(movement_sway) + attack_reach // 2,
            ),
            5,
        )
        pygame.draw.line(
            sprite,
            (18, 27, 40),
            (48, 71 + bob - round(movement_sway)),
            (50, 93 + bob),
            3,
        )
        pygame.draw.polygon(
            sprite,
            (18, 27, 41),
            (
                (17, 40 + bob),
                (13, 27 + bob),
                (18, 14 + bob),
                (24, 20 + bob),
                (28, 8 + bob),
                (34, 19 + bob),
                (43, 12 + bob),
                (47, 31 + bob),
                (42, 48 + bob),
                (40, 74 + bob),
                (33, 84 + bob),
                (19, 82 + bob),
                (13, 68 + bob),
            ),
        )
        pygame.draw.polygon(
            sprite,
            (31, 42, 52),
            (
                (19, 41 + bob),
                (20, 32 + bob),
                (34, 30 + bob),
                (40, 44 + bob),
                (36, 71 + bob),
                (30, 78 + bob),
                (20, 73 + bob),
            ),
        )
        pygame.draw.polygon(
            sprite,
            (14, 22, 35),
            (
                (17, 39 + bob),
                (20, 26 + bob),
                (28, 20 + bob),
                (38, 24 + bob),
                (43, 38 + bob),
                (36, 46 + bob),
                (22, 45 + bob),
            ),
        )
        pygame.draw.line(
            sprite,
            (26, 34, 47),
            (17, 43 + bob),
            (3 - attack_reach - eating_reach, 54 + bob + round(movement_sway)),
            4,
        )
        pygame.draw.line(
            sprite,
            (22, 31, 45),
            (3, 54 + bob + round(movement_sway)),
            (8, 66 + bob + round(movement_sway)),
            2,
        )
        pygame.draw.line(
            sprite,
            (25, 33, 46),
            (40, 42 + bob),
            (52 + attack_reach + eating_reach, 52 + bob - round(movement_sway)),
            4,
        )
        pygame.draw.line(
            sprite,
            (21, 29, 43),
            (52, 52 + bob - round(movement_sway)),
            (47, 65 + bob - round(movement_sway)),
            2,
        )
        pygame.draw.polygon(
            sprite,
            (12, 18, 30),
            ((18, 29 + bob), (23, 11 + bob), (27, 22 + bob)),
        )
        pygame.draw.polygon(
            sprite,
            (12, 18, 30),
            ((34, 22 + bob), (44, 8 + bob), (41, 31 + bob)),
        )
        eye_y = 34 + bob
        pygame.draw.circle(sprite, (107, 30, 48, 80), (25, eye_y), 8)
        pygame.draw.circle(sprite, (107, 30, 48, 80), (37, eye_y), 8)
        pygame.draw.rect(sprite, (244, 79, 91), (23, eye_y - 2, 4, 5))
        pygame.draw.rect(sprite, (244, 79, 91), (35, eye_y - 2, 4, 5))
        pygame.draw.line(sprite, (5, 10, 20), (25, 57 + bob), (34, 60 + bob), 2)

        if self.facing_left:
            sprite = pygame.transform.flip(sprite, True, False)
        target_rect = camera.apply(self.rect)
        target_rect.y += round(bob * camera.zoom)
        if self.attack_active:
            target_rect.x += round(
                (-1 if self.facing_left else 1)
                * attack_reach
                * camera.zoom
            )
        elif eating:
            target_rect.x += round(
                math.sin(self.elapsed * 18) * 5 * camera.zoom
            )
            target_rect.y += round(
                abs(math.sin(self.elapsed * 18)) * 3 * camera.zoom
            )
        if target_rect.size != sprite.get_size():
            sprite = pygame.transform.scale(sprite, target_rect.size)
        screen.blit(sprite, target_rect)

    def draw_warning(self, screen, font):
        if not self.alert:
            return
        label = (
            "RUN! THE SHADOW IS CLOSE"
            if self.state == "chasing"
            else (
                "IT IS COMING"
                if self.state == "warning"
                else "SOMETHING IS WATCHING"
            )
        )
        text = font.render(label, True, (255, 229, 207))
        panel = pygame.Rect(0, 84, text.get_width() + 38, 48)
        panel.centerx = screen.get_width() // 2
        pygame.draw.rect(screen, (37, 35, 48), panel, border_radius=9)
        pygame.draw.rect(
            screen,
            (176, 88, 88),
            panel,
            width=2,
            border_radius=9,
        )
        screen.blit(text, text.get_rect(center=panel.center))
