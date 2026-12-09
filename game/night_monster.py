"""A single pixel-art shadow creature that roams the distant grassland."""

import math
import random

import pygame

from game import settings
from game.difficulty import difficulty_scale
from game.ui import get_scratch_surface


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
        self.emergence_timer = 0.0
        self.elapsed = 0.0
        self.facing_left = False
        self.moving = False
        self.wander_target = pygame.Vector2(0, 0)
        self._night_active = False
        self.protected_areas = ()
        self.safe_areas = ()
        self._trail_positions = []
        self._trail_timer = 0.0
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
        self.emergence_timer = max(0.0, self.emergence_timer - delta_time)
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
            self.cooldown = self.random.uniform(2.5, 6.0) * (1 - 0.45 * scale)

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
                    self.emergence_timer = 0.62
                    self._choose_wander_target()
                    return
        self._hide()

    def _hide(self):
        self.state = "hidden"
        self.cooldown = self.random.uniform(12.0, 21.0) * (
            1 - 0.5 * self.current_difficulty
        )
        self.attack_timer = 0.0
        self.visible_timer = 0.0
        self.emergence_timer = 0.0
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
        self._trail_positions = []
        self._trail_timer = 0.0
        self.emergence_timer = 0.0

    def draw(self, screen, camera):
        if not self.visible:
            return

        if self.emergence_timer > 0:
            progress = 1 - self.emergence_timer / 0.62
            base = camera.apply(self.rect)
            center_x = base.centerx
            center_y = base.bottom - round(3 * camera.zoom)
            pulse = math.sin(progress * math.pi)
            for ring_index in range(2):
                radius_x = round((18 + progress * 18 + ring_index * 9) * camera.zoom)
                radius_y = max(2, round((3 + pulse * 4 + ring_index) * camera.zoom))
                ring = pygame.Rect(
                    center_x - radius_x,
                    center_y - radius_y,
                    radius_x * 2,
                    radius_y * 2,
                )
                pygame.draw.ellipse(
                    screen,
                    (24, 34, 40) if ring_index == 0 else (39, 51, 51),
                    ring,
                    max(1, round(camera.zoom)),
                )
            for index in range(5):
                offset = round(math.sin(self.elapsed * 8 + index * 1.7) * 3 * camera.zoom)
                tuft_x = center_x - round(19 * camera.zoom) + index * round(9 * camera.zoom)
                tuft_y = center_y + round((index % 2) * 2 * camera.zoom)
                pygame.draw.line(
                    screen,
                    (26, 42, 44),
                    (tuft_x, tuft_y),
                    (tuft_x + offset, tuft_y - round((5 + index % 3) * camera.zoom)),
                    max(1, round(camera.zoom)),
                )

        if self.moving:
            self._trail_timer += 1 / 60
            if self._trail_timer >= 0.08:
                self._trail_timer = 0.0
                self._trail_positions.append(self.rect.topleft)
                if len(self._trail_positions) > 3:
                    self._trail_positions.pop(0)
        elif self._trail_positions:
            self._trail_positions.clear()

        chasing = self.state == "chasing"
        eating = self.state == "eating"
        hunch = 5 if chasing or self.attack_active else 0
        bob = round(
            math.sin(self.elapsed * (4.4 if chasing else 2.6))
            * (2.2 if self.moving else 1.2)
        )
        sprite = get_scratch_surface(self.SIZE)
        sprite.set_alpha(255)

        # Ground shadow pool pulsing beneath the wraith
        pygame.draw.ellipse(
            sprite,
            (5, 9, 18, 135),
            (6, 94 + bob // 2, 43, 11),
        )

        movement_sway = math.sin(self.elapsed * 6.5) * (4.5 if self.moving else 1.5)
        attack_progress = (
            1 - self.attack_timer / self.ATTACK_SECONDS
            if self.attack_active
            else 0.0
        )
        attack_reach = (
            round(math.sin(attack_progress * math.pi) * 16)
            if self.attack_active
            else round((math.sin(self.elapsed * 10) + 1) * 4)
            if chasing
            else 0
        )
        eating_reach = (
            round(abs(math.sin(self.elapsed * 18)) * 10)
            if eating
            else 0
        )

        # Tattered drifting lower shadow tendrils instead of stiff stick legs
        for tendril_index in range(5):
            base_x = 16 + tendril_index * 6
            wave = math.sin(self.elapsed * 5.2 + tendril_index * 1.15) * (
                5.5 if self.moving else 3.0
            )
            tip_y = 95 + (tendril_index % 2) * 5 + bob // 2
            pygame.draw.polygon(
                sprite,
                (11, 16, 28, 215),
                (
                    (base_x - 3, 66 + bob),
                    (base_x + 4, 66 + bob),
                    (round(base_x + wave + movement_sway * 0.4), tip_y),
                ),
            )

        # Looming hunched shadow cloak
        lean = 4 if chasing else 1
        pygame.draw.polygon(
            sprite,
            (13, 19, 32, 242),
            (
                (14 + lean, 44 + bob + hunch),
                (11, 26 + bob + hunch),
                (18, 12 + bob),
                (26, 17 + bob),
                (31, 6 + bob),
                (37, 16 + bob),
                (45, 11 + bob),
                (48 + lean, 32 + bob + hunch),
                (43, 55 + bob),
                (40, 74 + bob),
                (18, 74 + bob),
                (13, 56 + bob),
            ),
        )
        # Inner rib-like shroud highlights
        pygame.draw.polygon(
            sprite,
            (25, 34, 49, 200),
            (
                (20 + lean, 42 + bob + hunch),
                (23, 28 + bob + hunch),
                (36, 27 + bob + hunch),
                (41, 43 + bob),
                (35, 67 + bob),
                (21, 65 + bob),
            ),
        )

        # Curved, asymmetric clawed arms
        left_elbow = (
            round(11 - attack_reach * 0.4),
            50 + bob + round(movement_sway * 0.6),
        )
        left_claw = (
            round(4 - attack_reach - eating_reach),
            65 + bob + round(movement_sway),
        )
        pygame.draw.lines(
            sprite,
            (20, 27, 40),
            False,
            ((18, 40 + bob + hunch), left_elbow, left_claw),
            4,
        )
        for claw_offset in (-3, 0, 3):
            pygame.draw.line(
                sprite,
                (52, 62, 78),
                left_claw,
                (left_claw[0] - 3, left_claw[1] + 5 + claw_offset),
                1,
            )

        right_elbow = (
            round(44 + attack_reach * 0.4),
            48 + bob - round(movement_sway * 0.6),
        )
        right_claw = (
            round(51 + attack_reach + eating_reach),
            63 + bob - round(movement_sway),
        )
        pygame.draw.lines(
            sprite,
            (20, 27, 40),
            False,
            ((39, 39 + bob + hunch), right_elbow, right_claw),
            4,
        )
        for claw_offset in (-3, 0, 3):
            pygame.draw.line(
                sprite,
                (52, 62, 78),
                right_claw,
                (right_claw[0] + 3, right_claw[1] + 5 + claw_offset),
                1,
            )

        # Hooded head & horned wisps
        pygame.draw.polygon(
            sprite,
            (8, 12, 22),
            (
                (17 + lean, 38 + bob + hunch),
                (19, 22 + bob + hunch),
                (29, 15 + bob + hunch),
                (39, 20 + bob + hunch),
                (44 + lean, 36 + bob + hunch),
                (35, 45 + bob + hunch),
                (22, 44 + bob + hunch),
            ),
        )

        # Hollow eye sockets & flickering slit pupils
        eye_y = 31 + bob + hunch
        flicker = 0.72 + 0.28 * math.sin(self.elapsed * 9.0)
        glow_alpha = round(115 * flicker)
        blink = math.sin(self.elapsed * 2.1) > 0.96
        for eye_x in (25 + lean, 36 + lean):
            pygame.draw.ellipse(
                sprite,
                (4, 6, 12, 240),
                (eye_x - 5, eye_y - 4, 10, 7),
            )
            pygame.draw.circle(
                sprite,
                (165, 28, 52, glow_alpha),
                (eye_x, eye_y),
                7,
            )
            if not blink:
                pygame.draw.ellipse(
                    sprite,
                    (255, 86, 98),
                    (eye_x - 3, eye_y - 2, 6, 4),
                )
                pygame.draw.line(
                    sprite,
                    (255, 232, 220),
                    (eye_x, eye_y - 2),
                    (eye_x, eye_y + 2),
                    1,
                )

        # Jagged whispering maw
        maw_y = 40 + bob + hunch
        pygame.draw.lines(
            sprite,
            (4, 7, 14),
            False,
            (
                (24 + lean, maw_y),
                (28 + lean, maw_y + 2),
                (32 + lean, maw_y - 1),
                (36 + lean, maw_y + 2),
            ),
            2,
        )

        if self.facing_left:
            sprite = pygame.transform.flip(sprite, True, False)

        # Draw faint trailing shadow echoes when stalking/chasing
        if self._trail_positions:
            for idx, trail_pos in enumerate(self._trail_positions):
                echo_rect = camera.apply(pygame.Rect(*trail_pos, *self.SIZE))
                echo_surface = sprite.copy()
                echo_surface.set_alpha(32 + idx * 24)
                if echo_rect.size != echo_surface.get_size():
                    echo_surface = pygame.transform.scale(echo_surface, echo_rect.size)
                screen.blit(echo_surface, echo_rect)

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
