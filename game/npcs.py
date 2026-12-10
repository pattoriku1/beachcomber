"""Procedural shopkeepers for the beach marketplace."""

import math

import pygame

from game import settings
from game.narrative import STORY_NPCS
from game.ui import get_game_font, get_scratch_surface


def marketplace_services_available(phase):
    """Return whether marketplace transactions are open in the current phase."""
    if phase not in ("day", "evening", "night"):
        raise ValueError(f"Unknown day/night phase: {phase!r}")
    return phase != "night"


class Shopkeeper:
    """A small animated shopkeeper associated with one market location."""

    def __init__(
        self,
        location,
        name,
        greeting,
        skin_color,
        hair_color,
        shirt_color,
        accent_color,
        accessory,
        phase,
    ):
        self.location = location
        self.name = name
        self.greeting = greeting
        self.skin_color = skin_color
        self.hair_color = hair_color
        self.shirt_color = shirt_color
        self.accent_color = accent_color
        self.accessory = accessory
        self.phase = phase
        self.elapsed = 0.0
        self.rect = pygame.Rect(
            location.rect.centerx - 19,
            location.rect.y + 43,
            38,
            54,
        )
        self.name_font = get_game_font(16)

    def update(self, delta_time):
        self.elapsed += max(0, delta_time)

    def draw(self, screen, camera):
        screen_rect = camera.apply(self.rect)
        if screen_rect.size == self.rect.size:
            self._draw_shape(screen, screen_rect)
        else:
            actor_surface = get_scratch_surface(self.rect.size)
            self._draw_shape(actor_surface, actor_surface.get_rect())
            scaled_surface = pygame.transform.scale(
                actor_surface,
                screen_rect.size,
            )
            screen.blit(scaled_surface, screen_rect)
        self._draw_name(screen, screen_rect)

    def _draw_shape(self, screen, rect):
        bob = round(math.sin(self.elapsed * 1.6 + self.phase) * 1.2)
        body_rect = rect.move(0, bob)
        shadow = pygame.Rect(rect.x + 5, rect.bottom - 5, rect.width - 10, 5)
        pygame.draw.ellipse(screen, settings.PLAYER_SHADOW_COLOR, shadow)

        pygame.draw.rect(
            screen,
            self.shirt_color,
            (body_rect.x + 7, body_rect.y + 22, 24, 21),
            border_radius=4,
        )
        pygame.draw.rect(
            screen,
            self.accent_color,
            (body_rect.x + 13, body_rect.y + 25, 12, 16),
        )
        pygame.draw.rect(
            screen,
            self.shirt_color,
            (body_rect.x + 9, body_rect.y + 39, 8, 11),
        )
        pygame.draw.rect(
            screen,
            self.shirt_color,
            (body_rect.x + 21, body_rect.y + 39, 8, 11),
        )
        pygame.draw.rect(
            screen,
            (108, 78, 60),
            (body_rect.x + 8, body_rect.y + 49, 9, 4),
            border_radius=2,
        )
        pygame.draw.rect(
            screen,
            (108, 78, 60),
            (body_rect.x + 21, body_rect.y + 49, 9, 4),
            border_radius=2,
        )

        head = pygame.Rect(body_rect.x + 9, body_rect.y + 4, 20, 20)
        pygame.draw.ellipse(screen, self.skin_color, head)
        pygame.draw.ellipse(
            screen,
            self.hair_color,
            (head.x - 1, head.y - 2, head.width + 2, 11),
        )
        pygame.draw.rect(
            screen,
            self.hair_color,
            (head.x - 1, head.y + 4, 4, 9),
        )
        pygame.draw.rect(
            screen,
            self.hair_color,
            (head.right - 3, head.y + 4, 4, 9),
        )
        blink = math.sin(self.elapsed * 1.9 + self.phase) > 0.97
        eye_height = 1 if blink else 2
        for eye_x in (head.x + 5, head.x + 13):
            pygame.draw.rect(
                screen,
                (57, 61, 55),
                (eye_x, head.y + 10, 2, eye_height),
            )
        pygame.draw.rect(
            screen,
            (177, 103, 88),
            (head.x + 9, head.y + 15, 3, 1),
        )

        if self.accessory == "visor":
            pygame.draw.rect(
                screen,
                self.accent_color,
                (head.x - 3, head.y + 1, 25, 5),
            )
            pygame.draw.rect(
                screen,
                self.shirt_color,
                (head.x + 1, head.y - 3, 17, 5),
            )
        elif self.accessory == "cap":
            pygame.draw.rect(
                screen,
                self.shirt_color,
                (head.x + 1, head.y - 4, 18, 8),
            )
            pygame.draw.rect(
                screen,
                self.accent_color,
                (head.x - 2, head.y + 2, 24, 3),
            )
        elif self.accessory == "fisher_hat":
            pygame.draw.rect(
                screen,
                self.accent_color,
                (head.x - 6, head.y + 2, 32, 4),
            )
            pygame.draw.rect(
                screen,
                self.shirt_color,
                (head.x + 1, head.y - 5, 18, 8),
            )
        elif self.accessory == "spectacles":
            for eye_x in (head.x + 3, head.x + 12):
                pygame.draw.rect(
                    screen,
                    (53, 65, 65),
                    (eye_x, head.y + 9, 7, 5),
                    1,
                )
            pygame.draw.line(
                screen,
                (53, 65, 65),
                (head.x + 10, head.y + 11),
                (head.x + 12, head.y + 11),
                1,
            )
        else:
            pygame.draw.rect(
                screen,
                self.accent_color,
                (head.x - 4, head.y + 4, 28, 4),
            )
            pygame.draw.rect(
                screen,
                self.shirt_color,
                (head.x + 2, head.y - 2, 16, 7),
            )

    def _draw_name(self, screen, rect):
        scale = rect.width / self.rect.width
        bob = round(math.sin(self.elapsed * 1.6 + self.phase) * 1.2)
        name_label = self.name_font.render(
            self.name,
            True,
            settings.HUD_TEXT_COLOR,
        )
        if scale != 1:
            name_label = pygame.transform.scale(
                name_label,
                (
                    max(1, round(name_label.get_width() * scale)),
                    max(1, round(name_label.get_height() * scale)),
                ),
            )
        label_rect = name_label.get_rect(
            midbottom=(
                rect.centerx,
                rect.y - round(3 * scale) + round(bob * scale),
            )
        )
        pygame.draw.rect(
            screen,
            settings.HUD_PANEL_COLOR,
            label_rect.inflate(
                max(1, round(8 * scale)),
                max(1, round(4 * scale)),
            ),
            border_radius=3,
        )
        screen.blit(name_label, label_rect)


class StoryNPC(Shopkeeper):
    """A story character drawn in the same pixel-art style as shopkeepers."""

    def __init__(self, definition, phase):
        self.npc_id = definition.id
        self.name = definition.name
        self.role = definition.role
        self.personality = definition.personality
        self.location_id = definition.location_id
        self.prop = definition.prop
        self.skin_color = definition.skin_color
        self.hair_color = definition.hair_color
        self.shirt_color = definition.shirt_color
        self.accent_color = definition.accent_color
        self.accessory = definition.accessory
        self.phase = phase
        self.elapsed = 0.0
        self.rect = pygame.Rect(*definition.position, 38, 54)
        self.name_font = get_game_font(16)

    def _draw_shape(self, screen, rect):
        super()._draw_shape(screen, rect)
        if self.prop == "fishing_rod":
            pygame.draw.line(
                screen,
                (104, 76, 52),
                (rect.right - 2, rect.y + 25),
                (rect.right + 8, rect.y - 8),
                max(1, round(rect.width / self.rect.width * 2)),
            )
            pygame.draw.line(
                screen,
                (185, 176, 142),
                (rect.right + 8, rect.y - 8),
                (rect.right + 5, rect.y + 17),
                1,
            )
        elif self.prop == "satchel":
            pygame.draw.line(
                screen,
                (102, 69, 48),
                (rect.x + 11, rect.y + 25),
                (rect.x + 29, rect.y + 37),
                max(1, round(rect.width / self.rect.width * 2)),
            )
            pygame.draw.rect(
                screen,
                (151, 105, 61),
                (rect.x + 25, rect.y + 32, 10, 11),
            )
        elif self.prop == "notebook":
            pygame.draw.rect(
                screen,
                (213, 192, 145),
                (rect.x + 1, rect.y + 30, 11, 14),
            )
            pygame.draw.line(
                screen,
                (106, 102, 77),
                (rect.x + 3, rect.y + 34),
                (rect.x + 10, rect.y + 34),
                1,
            )
            pygame.draw.line(
                screen,
                (106, 102, 77),
                (rect.x + 3, rect.y + 38),
                (rect.x + 10, rect.y + 38),
                1,
            )


class StoryNPCManager:
    """Place story characters and select nearby interactable characters."""

    INTERACTION_PADDING = (72, 48)

    def __init__(self):
        self.story_npcs = tuple(
            StoryNPC(definition, index * 2.1)
            for index, definition in enumerate(STORY_NPCS)
        )

    def update(self, delta_time):
        for npc in self.story_npcs:
            npc.update(delta_time)

    def visible_actors(self, unlocked_location_ids):
        return tuple(
            npc
            for npc in self.story_npcs
            if npc.location_id is None
            or npc.location_id in unlocked_location_ids
        )

    def nearby_npc(self, player_rect, unlocked_location_ids):
        nearby = (
            npc
            for npc in self.visible_actors(unlocked_location_ids)
            if player_rect.colliderect(
                npc.rect.inflate(*self.INTERACTION_PADDING)
            )
        )
        return min(
            nearby,
            key=lambda npc: pygame.Vector2(
                player_rect.center
            ).distance_squared_to(npc.rect.center),
            default=None,
        )


class ShopkeeperManager:
    """Manage named shopkeepers and match them to the existing market stalls."""

    DEFINITIONS = (
        (
            "Marnie",
            "Found something special? I'll give it a fair price!",
            (237, 187, 145),
            (107, 65, 43),
            (60, 128, 139),
            (235, 190, 101),
            "visor",
        ),
        (
            "Theo",
            "Need a sturdier shovel or a better detector?",
            (201, 145, 108),
            (67, 55, 45),
            (69, 137, 108),
            (231, 199, 133),
            "cap",
        ),
        (
            "Lulu",
            "Need a better tool? I can help with upgrades.",
            (246, 202, 164),
            (144, 84, 66),
            (203, 108, 126),
            (247, 214, 150),
            "flower",
        ),
    )

    def __init__(self, locations):
        self.shopkeepers = tuple(
            Shopkeeper(
                location,
                *definition,
                phase=index * 1.8,
            )
            for index, (location, definition) in enumerate(
                zip(locations, self.DEFINITIONS)
            )
        )
        self.phase = "day"
        self.transition_dialogue = ""
        self.dialogue_timer = 0.0

    @property
    def actors(self):
        return self.shopkeepers

    @property
    def visible_actors(self):
        return self.shopkeepers if self.phase != "night" else ()

    def update(self, delta_time, phase=None):
        if phase is not None:
            if phase not in ("day", "evening", "night"):
                raise ValueError(f"Unknown day/night phase: {phase!r}")
            if phase != self.phase:
                previous_phase = self.phase
                self.phase = phase
                if phase == "evening":
                    self.transition_dialogue = (
                        "We're closing soon. See you at sunrise!"
                    )
                    self.dialogue_timer = 5.0
                elif phase == "day" and previous_phase == "night":
                    self.transition_dialogue = (
                        "Welcome back! The marketplace is open."
                    )
                    self.dialogue_timer = 5.0
                else:
                    self.transition_dialogue = ""
                    self.dialogue_timer = 0.0
        self.dialogue_timer = max(
            0.0,
            self.dialogue_timer - max(0.0, delta_time),
        )
        for shopkeeper in self.shopkeepers:
            shopkeeper.update(delta_time)

    def for_location(self, key):
        return next(
            (
                shopkeeper
                for shopkeeper in self.shopkeepers
                if shopkeeper.location.key == key
            ),
            None,
        )
