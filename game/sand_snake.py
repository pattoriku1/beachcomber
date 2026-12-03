"""Burrowing sand predator with a single persistent nighttime encounter."""

import math
import random

import pygame

from game import settings
from game.difficulty import difficulty_scale
from game.ui import get_scratch_surface


class SandSnake:
    """Burrow, leave readable trails, emerge, and hunt on the main beach."""

    SIZE = (176, 76)
    COLLISION_SIZE = (34, 24)
    EMERGE_SECONDS = 1.15
    WARNING_SECONDS = 2.2
    ATTACK_SECONDS = 0.24
    EATING_SECONDS = 0.52
    DETECTION_RANGE = 470
    CHASE_RANGE = 340
    CATCH_RANGE = 40

    def __init__(self, world_bounds, solid_rects, seed=103):
        self.world_bounds = world_bounds.copy()
        self.solid_rects = tuple(solid_rects)
        self.territory = pygame.Rect(
            110,
            settings.BEACH_OBJECT_MIN_Y + 18,
            world_bounds.width - 220,
            settings.BEACH_ZONE_BOTTOM
            - settings.BEACH_OBJECT_MIN_Y
            - 36,
        )
        self.random = random.Random(seed)
        self.head_position = pygame.Vector2(0, 0)
        self.rect = pygame.Rect(0, 0, *self.SIZE)
        self.collision_rect = pygame.Rect(0, 0, *self.COLLISION_SIZE)
        self.state = "dormant"
        self.state_timer = 0.0
        self.cooldown = 0.0
        self.elapsed = 0.0
        self.facing_left = False
        self.moving = False
        self.trail_points = []
        self._night_active = False
        self._warning_leads_to_emergence = False
        self.safe_areas = ()
        self.current_difficulty = 0.0
        self._avoidance_direction = 0
        self.attack_timer = 0.0

    @property
    def visible(self):
        return self.state in (
            "emerging",
            "stalking",
            "chasing",
            "retreating",
            "eating",
        )

    @property
    def attack_active(self):
        return self.attack_timer > 0

    @property
    def alert(self):
        return self.state == "warning"

    @property
    def underground(self):
        return self.state in ("buried", "warning", "retreating")

    def update(
        self,
        delta_time,
        is_night,
        player_rect,
        survival_days=0,
        safe_areas=(),
    ):
        """Advance the snake and return True when it reaches the player."""
        if delta_time < 0:
            raise ValueError("Elapsed time cannot be negative.")
        scale = difficulty_scale(survival_days)
        self.current_difficulty = scale
        self.safe_areas = tuple(safe_areas)
        self.elapsed += delta_time
        self.moving = False

        if not is_night:
            self.dismiss()
            return False

        if not self._night_active:
            self._night_active = True
            self.state = "buried"
            self.cooldown = self.random.uniform(3.0, 6.0) * (1 - 0.4 * scale)
            self.trail_points.clear()

        player_position = pygame.Vector2(player_rect.center)
        if any(area.collidepoint(player_position) for area in self.safe_areas):
            self.dismiss()
            self.safe_areas = tuple(safe_areas)
            return False
        player_in_territory = self.territory.collidepoint(player_position)

        if self.state == "buried":
            if not player_in_territory:
                self.cooldown = max(self.cooldown, 1.0)
                return False
            if self.cooldown <= 0 and not self.trail_points:
                self._place_near_player(player_position)
                return False
            if self.cooldown > 0:
                self.cooldown -= delta_time
                if self.cooldown <= 0 and not self.trail_points:
                    self._place_near_player(player_position)
                return False

            distance = player_position.distance_to(self.collision_rect.center)
            detection_range = self.DETECTION_RANGE * (1 + 0.35 * scale)
            if distance <= detection_range:
                self._move_toward(
                    player_position,
                    72 + 28 * scale,
                    delta_time,
                )
            elif not self.moving:
                self._choose_wander_target()
                self._move_toward(
                    self.wander_target,
                    38 + 16 * scale,
                    delta_time,
                )

            distance = player_position.distance_to(self.collision_rect.center)
            if distance <= self.CHASE_RANGE + 60 * scale:
                self._begin_warning(leads_to_emergence=True)
            elif self.random.random() < delta_time * (0.025 + 0.035 * scale):
                self._begin_warning(leads_to_emergence=True)

        elif self.state == "warning":
            if not player_in_territory:
                self._begin_retreat()
                return False
            self._move_toward(
                player_position,
                46 + 18 * scale,
                delta_time,
            )
            self.state_timer -= delta_time
            if self.state_timer <= 0:
                if self._warning_leads_to_emergence:
                    self.state = "emerging"
                    self.state_timer = self.EMERGE_SECONDS
                else:
                    self.state = "chasing"

        elif self.state == "emerging":
            self.state_timer -= delta_time
            if self.state_timer <= 0:
                self.state = "stalking"
                self.state_timer = self.random.uniform(
                    1.0 - 0.35 * scale,
                    1.8 - 0.55 * scale,
                )

        elif self.state == "stalking":
            distance = player_position.distance_to(self.collision_rect.center)
            if (
                not player_in_territory
                or distance > self.DETECTION_RANGE * (1 + 0.35 * scale) + 100
            ):
                self._begin_retreat()
            elif distance <= self.CHASE_RANGE + 60 * scale:
                self._begin_warning(leads_to_emergence=False)
            else:
                self.state_timer -= delta_time
                if self.state_timer <= 0:
                    self.state = "buried"
                    self.cooldown = self.random.uniform(13.0, 21.0) * (
                        1 - 0.55 * scale
                    )

        elif self.state == "chasing":
            distance = player_position.distance_to(self.collision_rect.center)
            if (
                not player_in_territory
                or distance > self.DETECTION_RANGE * (1 + 0.35 * scale) + 180
            ):
                self.attack_timer = 0.0
                self._begin_retreat()
            elif self.attack_timer > 0:
                if distance > self.CATCH_RANGE * 1.5:
                    self.attack_timer = 0.0
                else:
                    self.attack_timer = max(
                        0.0,
                        self.attack_timer - delta_time,
                    )
                    if self.attack_timer == 0:
                        return True
                    return False
            elif distance <= self.CATCH_RANGE:
                self.attack_timer = self.ATTACK_SECONDS
                self.moving = False
            else:
                chase_target = player_position.copy()
                difference = player_position - pygame.Vector2(
                    self.collision_rect.center
                )
                if difference.length_squared() > 0:
                    sideways = pygame.Vector2(-difference.y, difference.x)
                    chase_target += (
                        sideways.normalize()
                        * math.sin(self.elapsed * 4.6)
                        * 22
                        * scale
                    )
                self._move_toward(
                    chase_target,
                    148 + 52 * scale,
                    delta_time,
                )
                if player_position.distance_to(self.collision_rect.center) <= self.CATCH_RANGE:
                    self.attack_timer = self.ATTACK_SECONDS

        elif self.state == "retreating":
            self.state_timer -= delta_time
            if self.state_timer <= 0:
                self.state = "buried"
                self.cooldown = self.random.uniform(14.0, 24.0) * (
                    1 - 0.55 * scale
                )
                self.trail_points.clear()

        return False

    def _place_near_player(self, player_position):
        self._avoidance_direction = 0
        clear_candidates = []
        for distance in (270, 220, 180, 140, 100):
            for angle_index in range(16):
                angle = math.tau * angle_index / 16 + self.random.uniform(-0.12, 0.12)
                candidate = pygame.Vector2(
                    player_position.x + math.cos(angle) * distance,
                    player_position.y + math.sin(angle) * distance,
                )
                self.head_position.update(candidate)
                self.facing_left = candidate.x > player_position.x
                self._sync_rects()
                if self._position_is_clear(self.collision_rect):
                    clear_candidates.append(candidate)

        if clear_candidates:
            candidate = min(
                clear_candidates,
                key=lambda point: point.distance_to(player_position),
            )
            self.head_position.update(candidate)
            self.facing_left = candidate.x > player_position.x
            self._sync_rects()
            self._record_trail(force=True)
            self._choose_wander_target()
            return

        self.head_position.update(
            self.territory.centerx,
            max(self.territory.top + 20, min(player_position.y, self.territory.bottom - 20)),
        )
        self.facing_left = self.head_position.x > player_position.x
        self._sync_rects()
        if not self._position_is_clear(self.collision_rect):
            self.cooldown = 2.0
            return
        self._record_trail(force=True)

    def _begin_warning(self, leads_to_emergence):
        if self.state != "warning":
            self.state = "warning"
            self.state_timer = self.WARNING_SECONDS
            self._warning_leads_to_emergence = leads_to_emergence

    def _begin_retreat(self):
        self.state = "retreating"
        self.state_timer = 0.65
        self.attack_timer = 0.0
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

    def _choose_wander_target(self):
        self._avoidance_direction = 0
        for _ in range(24):
            candidate = pygame.Vector2(
                self.random.randint(self.territory.left + 24, self.territory.right - 24),
                self.random.randint(self.territory.top + 20, self.territory.bottom - 20),
            )
            target_rect = pygame.Rect(0, 0, *self.COLLISION_SIZE)
            target_rect.center = (round(candidate.x), round(candidate.y))
            if self._position_is_clear(target_rect):
                self.wander_target = candidate
                return
        self.wander_target = pygame.Vector2(self.collision_rect.center)

    def _move_toward(self, target, speed, delta_time):
        difference = pygame.Vector2(target) - pygame.Vector2(self.collision_rect.center)
        distance = difference.length()
        if distance <= 1 or delta_time <= 0:
            self.moving = False
            self._avoidance_direction = 0
            return

        movement_budget = min(speed * delta_time, distance)
        self.facing_left = difference.x < 0
        self.moving = False
        while movement_budget > 0.01:
            difference = pygame.Vector2(target) - pygame.Vector2(
                self.collision_rect.center
            )
            if difference.length() <= 1:
                self._avoidance_direction = 0
                break

            step_length = min(5, movement_budget, difference.length())
            direction = difference.normalize()
            step = direction * step_length
            if self._avoidance_direction:
                direct_candidate = self._candidate_after(step)
                if self._position_is_clear(direct_candidate):
                    self._avoidance_direction = 0
                else:
                    perpendicular = pygame.Vector2(-direction.y, direction.x)
                    step = (
                        direction
                        + perpendicular * self._avoidance_direction
                    ).normalize() * step_length

            if self._try_step(step):
                self.moving = True
                if self._avoidance_direction:
                    movement_budget -= step_length
                    continue
            elif self._avoidance_direction:
                perpendicular = pygame.Vector2(-direction.y, direction.x)
                alternate_direction = (
                    direction
                    - perpendicular * self._avoidance_direction
                ).normalize()
                if self._try_step(alternate_direction * step_length):
                    self._avoidance_direction *= -1
                    self.moving = True
                else:
                    self._try_avoidance_step(
                        perpendicular,
                        step_length,
                        target,
                    )
            else:
                perpendicular = pygame.Vector2(-direction.y, direction.x)
                if self._try_avoidance_step(
                    perpendicular,
                    step_length,
                    target,
                ):
                    self.moving = True

            movement_budget -= step_length
        self._record_trail()

    def _candidate_after(self, movement):
        candidate = self.collision_rect.copy()
        candidate.center = (
            round(self.head_position.x + movement.x),
            round(self.head_position.y + movement.y),
        )
        return candidate

    def _try_step(self, movement):
        moved = False
        if movement.x:
            candidate = self.collision_rect.copy()
            candidate.centerx = round(self.head_position.x + movement.x)
            if self._position_is_clear(candidate):
                self.head_position.x += movement.x
                self._sync_rects()
                moved = True
        if movement.y:
            candidate = self.collision_rect.copy()
            candidate.centery = round(self.head_position.y + movement.y)
            if self._position_is_clear(candidate):
                self.head_position.y += movement.y
                self._sync_rects()
                moved = True
        return moved

    def _try_avoidance_step(self, perpendicular, step_length, target):
        choices = []
        for side in (1, -1):
            movement = perpendicular * side * step_length
            candidate = self._candidate_after(movement)
            if self._position_is_clear(candidate):
                distance = pygame.Vector2(candidate.center).distance_squared_to(
                    target
                )
                choices.append((distance, side, movement))
        if not choices:
            return False

        _, side, movement = min(choices, key=lambda choice: choice[0])
        self._avoidance_direction = side
        self.moving = self._try_step(movement)
        return self.moving

    def _position_is_clear(self, collision_rect):
        if not self.territory.contains(collision_rect):
            return False
        if not self.world_bounds.contains(collision_rect):
            return False
        if any(
            collision_rect.colliderect(area)
            for area in self.safe_areas
        ):
            return False
        return not any(
            collision_rect.colliderect(rect)
            for rect in self.solid_rects
        )

    def _sync_rects(self):
        self.rect.center = (
            round(self.head_position.x),
            round(self.head_position.y),
        )
        self.collision_rect.size = self.COLLISION_SIZE
        self.collision_rect.center = (
            round(self.head_position.x),
            round(self.head_position.y),
        )

    def _record_trail(self, force=False):
        current = pygame.Vector2(self.collision_rect.center)
        if (
            force
            or not self.trail_points
            or current.distance_to(self.trail_points[-1]) >= 9
        ):
            self.trail_points.append(current)
            self.trail_points = self.trail_points[-30:]

    def draw_trail(self, screen, camera):
        """Draw a low-contrast moving sand disturbance above the ground."""
        if not self.underground or not self.trail_points:
            return
        total = len(self.trail_points)
        for index, position in enumerate(self.trail_points):
            strength = (index + 1) / total
            center = (
                round((position.x - camera.offset.x) * camera.zoom),
                round((position.y - camera.offset.y) * camera.zoom),
            )
            width = max(2, round((18 + strength * 12) * camera.zoom))
            height = max(2, round((4 + strength * 3) * camera.zoom))
            color = (
                (160, 119, 68)
                if index % 2
                else (193, 153, 94)
            )
            pygame.draw.ellipse(
                screen,
                color,
                (center[0] - width // 2, center[1] - height // 2, width, height),
            )
            if index % 4 == 0:
                pygame.draw.ellipse(
                    screen,
                    (125, 91, 56),
                    (
                        center[0] - width // 3,
                        center[1] - height // 2,
                        max(2, width // 2),
                        height,
                    ),
                )

    def draw(self, screen, camera):
        if not self.visible:
            return

        width = self.SIZE[0]
        sprite = get_scratch_surface(self.SIZE)
        sprite.set_alpha(255)
        bob = round(math.sin(self.elapsed * 3.8) * 2)
        attack_progress = (
            1 - self.attack_timer / self.ATTACK_SECONDS
            if self.attack_active
            else 0.0
        )
        attack_reach = round(math.sin(attack_progress * math.pi) * 14)
        eating = self.state == "eating"
        chew_bob = round(math.sin(self.elapsed * 24) * 3) if eating else 0
        head_x = (28 if self.facing_left else width - 28) + (
            -attack_reach if self.facing_left else attack_reach
        )
        body_direction = 1 if self.facing_left else -1
        body_center_y = 40 + bob + chew_bob

        # Ground shadow beneath the coiling body
        for index in range(11, -1, -1):
            wave_phase = self.elapsed * 5.2 - index * 0.62
            coil_compress = abs(math.cos(wave_phase)) * 2.2
            segment_x = round(head_x + body_direction * (21 + index * 9.5 - coil_compress))
            segment_y = round(
                body_center_y + math.sin(wave_phase) * (4.5 + index * 0.42)
            )
            radius_x = max(3, round(11 - index * 0.58))
            radius_y = max(3, round(9 - index * 0.38))
            pygame.draw.ellipse(
                sprite,
                (15, 13, 12, 90),
                (segment_x - radius_x, segment_y + radius_y - 2, radius_x * 2, max(3, radius_y)),
            )

        # Undulating armored segments with jagged dorsal spines
        for index in range(11, -1, -1):
            progress = index / 11
            wave_phase = self.elapsed * 5.2 - index * 0.62
            coil_compress = abs(math.cos(wave_phase)) * 2.2
            segment_x = round(head_x + body_direction * (21 + index * 9.5 - coil_compress))
            segment_y = round(
                body_center_y + math.sin(wave_phase) * (4.5 + index * 0.42)
            )
            radius_x = max(3, round(11 - index * 0.58))
            radius_y = max(3, round(9 - index * 0.38))
            # Dark scale outline
            pygame.draw.ellipse(
                sprite,
                (34, 27, 22, 255),
                (
                    segment_x - radius_x - 1,
                    segment_y - radius_y - 1,
                    (radius_x + 1) * 2,
                    (radius_y + 1) * 2,
                ),
            )
            body_color = (
                (76, 58, 43, 255)
                if index % 2
                else (108, 82, 54, 255)
            )
            pygame.draw.ellipse(
                sprite,
                body_color,
                (
                    segment_x - radius_x,
                    segment_y - radius_y,
                    radius_x * 2,
                    radius_y * 2,
                ),
            )
            # Dorsal spine ridge
            if index < 10:
                spine_h = max(2, round(5 - index * 0.3))
                pygame.draw.polygon(
                    sprite,
                    (46, 36, 29, 255),
                    (
                        (segment_x - 3, segment_y - radius_y + 2),
                        (segment_x, segment_y - radius_y - spine_h),
                        (segment_x + 3, segment_y - radius_y + 2),
                    ),
                )
            pygame.draw.line(
                sprite,
                (162, 127, 79, 235),
                (segment_x - radius_x // 2, segment_y - 2),
                (segment_x + radius_x // 2, segment_y - 2),
                2,
            )

        # Viper skull & flared hood
        head_rect = pygame.Rect(head_x - 19, body_center_y - 16, 38, 28)
        pygame.draw.ellipse(sprite, (28, 23, 20, 255), head_rect.inflate(2, 2))
        pygame.draw.ellipse(sprite, (54, 45, 38, 255), head_rect)
        snout_x = head_rect.left - 7 if self.facing_left else head_rect.right + 1
        pygame.draw.polygon(
            sprite,
            (74, 52, 42, 255),
            (
                (head_rect.left + 4, head_rect.y + 5),
                (snout_x, head_rect.y + 13),
                (head_rect.left + 5, head_rect.bottom - 3),
            ),
        )
        # Flickering forked tongue
        if math.sin(self.elapsed * 14) > 0.25:
            tongue_dir = -1 if self.facing_left else 1
            tongue_start = (snout_x, head_rect.y + 14)
            tongue_mid = (snout_x + tongue_dir * 7, head_rect.y + 15)
            pygame.draw.line(sprite, (196, 54, 62), tongue_start, tongue_mid, 1)
            pygame.draw.line(
                sprite,
                (196, 54, 62),
                tongue_mid,
                (tongue_mid[0] + tongue_dir * 4, tongue_mid[1] - 3),
                1,
            )
            pygame.draw.line(
                sprite,
                (196, 54, 62),
                tongue_mid,
                (tongue_mid[0] + tongue_dir * 4, tongue_mid[1] + 3),
                1,
            )

        # Glowing slit eye
        eye_x = head_x - 7 if self.facing_left else head_x + 7
        eye_y = body_center_y - 7
        pygame.draw.circle(sprite, (186, 46, 26, 130), (eye_x, eye_y), 8)
        pygame.draw.ellipse(sprite, (255, 132, 48, 255), (eye_x - 3, eye_y - 2, 6, 5))
        pygame.draw.line(sprite, (24, 14, 12, 255), (eye_x, eye_y - 2), (eye_x, eye_y + 2), 1)
        pygame.draw.line(
            sprite,
            (19, 20, 20, 255),
            (head_rect.left + 5, head_rect.bottom - 7),
            (head_rect.right - 5, head_rect.bottom - 7),
            2,
        )
        if eating:
            pygame.draw.ellipse(
                sprite,
                (35, 25, 23, 255),
                (
                    head_rect.centerx - 6,
                    head_rect.bottom - 12 + chew_bob,
                    12,
                    8,
                ),
            )
            for index in range(3):
                angle = self.elapsed * 8 + index * math.tau / 3
                dust_center = (
                    round(head_rect.centerx + math.cos(angle) * 25),
                    round(head_rect.bottom + math.sin(angle) * 6),
                )
                pygame.draw.circle(
                    sprite,
                    (193, 153, 94, 210),
                    dust_center,
                    3,
                )
        for fang_x in (head_rect.left + 10, head_rect.right - 12):
            pygame.draw.polygon(
                sprite,
                (213, 203, 169, 255),
                ((fang_x, head_rect.bottom - 8), (fang_x + 3, head_rect.bottom - 8), (fang_x + 2, head_rect.bottom - 2)),
            )

        if self.state == "emerging":
            progress = 1 - max(0, self.state_timer) / self.EMERGE_SECONDS
            sprite.set_alpha(round(255 * min(1.0, progress * 1.8 + 0.12)))
        elif self.state == "retreating":
            sprite.set_alpha(round(255 * max(0, self.state_timer / 0.65)))
        target_rect = camera.apply(self.rect)
        if target_rect.size != sprite.get_size():
            sprite = pygame.transform.scale(sprite, target_rect.size)
        screen.blit(sprite, target_rect)

    def draw_warning(self, screen, font):
        if not self.alert:
            return
        text = font.render("THE SAND IS MOVING", True, (255, 218, 166))
        panel = pygame.Rect(0, 84, text.get_width() + 38, 48)
        panel.centerx = screen.get_width() // 2
        pygame.draw.rect(screen, (48, 34, 28), panel, border_radius=9)
        pygame.draw.rect(
            screen,
            (190, 125, 67),
            panel,
            width=2,
            border_radius=9,
        )
        screen.blit(text, text.get_rect(center=panel.center))

    def dismiss(self):
        """Return to the dormant state outside a playable session."""
        self.state = "dormant"
        self.moving = False
        self.attack_timer = 0.0
        self._avoidance_direction = 0
        self._night_active = False
        self.safe_areas = ()
        self.trail_points.clear()
