"""Shape-based character renderer, ready to be replaced by sprite art later."""

import math

import pygame

from game import settings
from game.animation import AnimationPose
from game.customization import COSMETICS_BY_ID, DEFAULT_EQUIPPED


def _scaled_rect(character_rect, x, y, width, height):
    scale_x = character_rect.width / settings.PLAYER_WIDTH
    scale_y = character_rect.height / settings.PLAYER_HEIGHT
    return pygame.Rect(
        round(character_rect.x + x * scale_x),
        round(character_rect.y + y * scale_y),
        max(1, round(width * scale_x)),
        max(1, round(height * scale_y)),
    )


def _draw_backpack(screen, rect, item_id, direction="down"):
    if item_id == "no_backpack":
        return

    cosmetic = COSMETICS_BY_ID[item_id]
    pack_positions = {
        "down": (25, 24, 10, 17),
        "up": (13, 24, 12, 18),
        "left": (24, 24, 10, 17),
        "right": (4, 24, 10, 17),
    }
    pack_x, pack_y, pack_width, pack_height = pack_positions[direction]
    pack_rect = _scaled_rect(
        rect,
        pack_x,
        pack_y,
        pack_width,
        pack_height,
    )
    pygame.draw.rect(screen, cosmetic.color, pack_rect, border_radius=3)

    if item_id == "turtle_pack":
        pygame.draw.ellipse(
            screen,
            cosmetic.accent_color,
            _scaled_rect(
                rect,
                pack_x + 2,
                pack_y + 3,
                pack_width - 4,
                pack_height - 6,
            ),
        )
        pygame.draw.line(
            screen,
            cosmetic.color,
            (pack_rect.centerx, pack_rect.top + 2),
            (pack_rect.centerx, pack_rect.bottom - 2),
            max(1, round(rect.width / settings.PLAYER_WIDTH)),
        )
    elif item_id == "starfish_pack":
        pygame.draw.polygon(
            screen,
            cosmetic.accent_color,
            [
                (pack_rect.centerx, pack_rect.top + 3),
                (pack_rect.centerx + 2, pack_rect.centery - 1),
                (pack_rect.right - 1, pack_rect.centery),
                (pack_rect.centerx + 2, pack_rect.centery + 2),
                (pack_rect.centerx + 3, pack_rect.bottom - 2),
                (pack_rect.centerx, pack_rect.centery + 3),
                (pack_rect.centerx - 3, pack_rect.bottom - 2),
                (pack_rect.centerx - 2, pack_rect.centery + 2),
                (pack_rect.left + 1, pack_rect.centery),
                (pack_rect.centerx - 2, pack_rect.centery - 1),
            ],
        )
    else:
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(
                rect,
                pack_x + 2,
                pack_y + 5,
                pack_width - 4,
                3,
            ),
            border_radius=2,
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(
                rect,
                pack_x + 3,
                pack_y + pack_height - 5,
                pack_width - 6,
                2,
            ),
        )


def _draw_hair(screen, rect, item_id):
    cosmetic = COSMETICS_BY_ID[item_id]
    base = cosmetic.color
    highlight = cosmetic.accent_color

    pygame.draw.ellipse(screen, base, _scaled_rect(rect, 11, 4, 17, 15))

    if item_id == "braids":
        pygame.draw.rect(screen, base, _scaled_rect(rect, 10, 12, 4, 17))
        pygame.draw.rect(screen, base, _scaled_rect(rect, 25, 12, 4, 17))
        pygame.draw.rect(
            screen,
            highlight,
            _scaled_rect(rect, 10, 24, 4, 3),
        )
        pygame.draw.rect(
            screen,
            highlight,
            _scaled_rect(rect, 25, 24, 4, 3),
        )
    elif item_id == "curly_bob":
        for x, y in ((10, 8), (14, 3), (20, 2), (25, 7), (10, 14), (26, 14)):
            pygame.draw.circle(
                screen,
                base,
                _scaled_rect(rect, x, y, 5, 5).center,
                max(1, round(2.5 * rect.width / settings.PLAYER_WIDTH)),
            )
        pygame.draw.rect(screen, highlight, _scaled_rect(rect, 17, 4, 5, 2))
    elif item_id == "high_ponytail":
        pygame.draw.ellipse(screen, base, _scaled_rect(rect, 22, 0, 9, 10))
        pygame.draw.rect(screen, base, _scaled_rect(rect, 25, 7, 4, 10))
        pygame.draw.rect(screen, highlight, _scaled_rect(rect, 25, 7, 4, 2))
    elif item_id == "sunny_curls":
        for x, y in ((12, 7), (17, 3), (22, 5), (10, 12), (25, 12)):
            pygame.draw.circle(
                screen,
                base,
                _scaled_rect(rect, x, y, 5, 5).center,
                max(1, round(2.5 * rect.width / settings.PLAYER_WIDTH)),
            )
        pygame.draw.rect(screen, highlight, _scaled_rect(rect, 16, 5, 4, 2))
    else:
        pygame.draw.rect(screen, base, _scaled_rect(rect, 11, 10, 4, 7))
        pygame.draw.rect(screen, base, _scaled_rect(rect, 25, 10, 4, 7))
        pygame.draw.rect(screen, highlight, _scaled_rect(rect, 17, 5, 5, 2))


def _draw_outfit(screen, rect, item_id):
    cosmetic = COSMETICS_BY_ID[item_id]
    body = _scaled_rect(rect, 7, 20, 24, 19)

    if item_id == "sunset_hoodie":
        pygame.draw.ellipse(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 8, 17, 22, 15),
        )

    pygame.draw.rect(
        screen,
        cosmetic.color,
        body,
        border_radius=max(2, round(5 * rect.width / settings.PLAYER_WIDTH)),
    )

    if item_id == "sailor_stripes":
        for y in (25, 31):
            pygame.draw.rect(
                screen,
                cosmetic.accent_color,
                _scaled_rect(rect, 8, y, 22, 2),
            )
    elif item_id == "coral_dress":
        pygame.draw.polygon(
            screen,
            cosmetic.color,
            [
                _scaled_rect(rect, 8, 34, 1, 1).midleft,
                _scaled_rect(rect, 30, 34, 1, 1).midright,
                _scaled_rect(rect, 34, 47, 1, 1).midright,
                _scaled_rect(rect, 4, 47, 1, 1).midleft,
            ],
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 17, 40, 4, 2),
        )
    elif item_id == "tidepool_overalls":
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 12, 23, 3, 10),
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 23, 23, 3, 10),
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 16, 29, 6, 5),
        )
    elif item_id == "sunset_hoodie":
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 17, 31, 5, 4),
            border_radius=2,
        )


def _draw_headwear(screen, rect, item_id):
    if item_id == "no_headwear":
        return

    cosmetic = COSMETICS_BY_ID[item_id]
    if item_id == "straw_sunhat":
        pygame.draw.ellipse(
            screen,
            cosmetic.color,
            _scaled_rect(rect, 5, 4, 28, 8),
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 12, 1, 14, 6),
        )
        pygame.draw.rect(
            screen,
            cosmetic.color,
            _scaled_rect(rect, 12, 5, 14, 2),
        )
    elif item_id == "sailor_cap":
        pygame.draw.rect(
            screen,
            cosmetic.color,
            _scaled_rect(rect, 12, 2, 15, 7),
            border_radius=3,
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 9, 7, 21, 3),
            border_radius=2,
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 18, 3, 3, 3),
        )
    elif item_id == "flower_crown":
        pygame.draw.line(
            screen,
            cosmetic.color,
            _scaled_rect(rect, 11, 8, 17, 1).midleft,
            _scaled_rect(rect, 11, 8, 17, 1).midright,
            max(1, round(2 * rect.width / settings.PLAYER_WIDTH)),
        )
        for x in (13, 18, 23):
            pygame.draw.circle(
                screen,
                cosmetic.accent_color,
                _scaled_rect(rect, x, 5, 4, 4).center,
                max(1, round(2 * rect.width / settings.PLAYER_WIDTH)),
            )
    else:
        pygame.draw.polygon(
            screen,
            cosmetic.color,
            [
                _scaled_rect(rect, 24, 8, 1, 1).center,
                _scaled_rect(rect, 29, 11, 1, 1).center,
                _scaled_rect(rect, 25, 15, 1, 1).center,
                _scaled_rect(rect, 20, 12, 1, 1).center,
            ],
        )
        pygame.draw.circle(
            screen,
            cosmetic.accent_color,
            _scaled_rect(rect, 23, 10, 3, 3).center,
            max(1, round(1.5 * rect.width / settings.PLAYER_WIDTH)),
        )


def _profile_rect(rect, x, y, width, height, direction):
    """Map a right-facing character part to the left-facing side."""
    if direction == "left":
        x = settings.PLAYER_WIDTH - x - width
    return _scaled_rect(rect, x, y, width, height)


def _draw_profile_hair(screen, rect, item_id, direction):
    cosmetic = COSMETICS_BY_ID[item_id]
    pygame.draw.ellipse(
        screen,
        cosmetic.color,
        _profile_rect(rect, 13, 3, 18, 15, direction),
    )
    pygame.draw.rect(
        screen,
        cosmetic.color,
        _profile_rect(rect, 13, 10, 7, 11, direction),
    )

    if item_id == "braids":
        pygame.draw.rect(
            screen,
            cosmetic.color,
            _profile_rect(rect, 12, 14, 5, 15, direction),
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 12, 26, 5, 3, direction),
        )
    elif item_id == "curly_bob":
        for x, y in ((12, 7), (15, 3), (21, 4), (27, 8), (13, 14), (26, 15)):
            pygame.draw.circle(
                screen,
                cosmetic.color,
                _profile_rect(rect, x, y, 5, 5, direction).center,
                max(1, round(2.5 * rect.width / settings.PLAYER_WIDTH)),
            )
    elif item_id == "high_ponytail":
        pygame.draw.ellipse(
            screen,
            cosmetic.color,
            _profile_rect(rect, 7, 3, 10, 9, direction),
        )
        pygame.draw.rect(
            screen,
            cosmetic.color,
            _profile_rect(rect, 8, 9, 5, 13, direction),
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 9, 9, 4, 2, direction),
        )
    elif item_id == "sunny_curls":
        for x, y in ((13, 6), (18, 3), (23, 5), (11, 12), (26, 12)):
            pygame.draw.circle(
                screen,
                cosmetic.color,
                _profile_rect(rect, x, y, 5, 5, direction).center,
                max(1, round(2.5 * rect.width / settings.PLAYER_WIDTH)),
            )
    else:
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 18, 5, 6, 2, direction),
        )


def _draw_profile_headwear(screen, rect, item_id, direction):
    if item_id == "no_headwear":
        return

    cosmetic = COSMETICS_BY_ID[item_id]
    if item_id == "straw_sunhat":
        pygame.draw.ellipse(
            screen,
            cosmetic.color,
            _profile_rect(rect, 8, 5, 25, 6, direction),
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 15, 1, 15, 7, direction),
        )
        pygame.draw.rect(
            screen,
            cosmetic.color,
            _profile_rect(rect, 15, 6, 15, 2, direction),
        )
    elif item_id == "sailor_cap":
        pygame.draw.rect(
            screen,
            cosmetic.color,
            _profile_rect(rect, 16, 2, 14, 8, direction),
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 13, 8, 19, 3, direction),
        )
    elif item_id == "flower_crown":
        pygame.draw.line(
            screen,
            cosmetic.color,
            _profile_rect(rect, 14, 8, 15, 1, direction).midleft,
            _profile_rect(rect, 14, 8, 15, 1, direction).midright,
            max(1, round(2 * rect.width / settings.PLAYER_WIDTH)),
        )
        for x in (17, 23, 28):
            pygame.draw.circle(
                screen,
                cosmetic.accent_color,
                _profile_rect(rect, x, 5, 4, 4, direction).center,
                max(1, round(2 * rect.width / settings.PLAYER_WIDTH)),
            )
    else:
        pygame.draw.polygon(
            screen,
            cosmetic.color,
            [
                _profile_rect(rect, 25, 8, 1, 1, direction).center,
                _profile_rect(rect, 30, 11, 1, 1, direction).center,
                _profile_rect(rect, 25, 15, 1, 1, direction).center,
                _profile_rect(rect, 20, 12, 1, 1, direction).center,
            ],
        )


def _draw_side_outfit(screen, rect, item_id, direction):
    cosmetic = COSMETICS_BY_ID[item_id]
    body = _profile_rect(rect, 13, 21, 16, 20, direction)
    if item_id == "sunset_hoodie":
        pygame.draw.ellipse(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 12, 18, 18, 13, direction),
        )

    pygame.draw.rect(screen, cosmetic.color, body, border_radius=3)
    if item_id == "sailor_stripes":
        for y in (26, 32):
            pygame.draw.rect(
                screen,
                cosmetic.accent_color,
                _profile_rect(rect, 13, y, 16, 2, direction),
            )
    elif item_id == "coral_dress":
        pygame.draw.polygon(
            screen,
            cosmetic.color,
            [
                _profile_rect(rect, 14, 35, 1, 1, direction).midleft,
                _profile_rect(rect, 28, 35, 1, 1, direction).midright,
                _profile_rect(rect, 32, 48, 1, 1, direction).midright,
                _profile_rect(rect, 9, 48, 1, 1, direction).midleft,
            ],
        )
    elif item_id == "tidepool_overalls":
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 16, 23, 3, 11, direction),
        )
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 22, 31, 6, 5, direction),
        )
    elif item_id == "sunset_hoodie":
        pygame.draw.rect(
            screen,
            cosmetic.accent_color,
            _profile_rect(rect, 19, 32, 6, 3, direction),
        )


def _tool_geometry(rect, pose, resting=False):
    direction = pose.direction
    direction_vectors = {
        "down": pygame.Vector2(0, 1),
        "up": pygame.Vector2(0, -1),
        "left": pygame.Vector2(-1, 0),
        "right": pygame.Vector2(1, 0),
    }
    active_hand_positions = {
        "down": (27, 31),
        "up": (11, 31),
        "left": (17, 29),
        "right": (21, 29),
    }
    resting_hand_positions = {
        "down": (8, 31),
        "up": (30, 31),
        "left": (24, 34),
        "right": (14, 34),
    }
    scale_x = rect.width / settings.PLAYER_WIDTH
    scale_y = rect.height / settings.PLAYER_HEIGHT
    hand_x, hand_y = (
        resting_hand_positions[direction]
        if resting
        else active_hand_positions[direction]
    )
    start = pygame.Vector2(
        rect.x + round(hand_x * scale_x),
        rect.y + round(hand_y * scale_y),
    )
    facing = direction_vectors[direction]
    perpendicular = pygame.Vector2(-facing.y, facing.x)
    swing = 0 if resting else pose.tool_swing * 5
    tip = start + pygame.Vector2(
        facing.x * 17 * scale_x + perpendicular.x * swing * scale_x,
        facing.y * 17 * scale_y + perpendicular.y * swing * scale_y,
    )
    return start, tip, facing, perpendicular, scale_x, scale_y


def _draw_detector(screen, rect, pose, resting=False):
    """Draw the carried detector, tucked behind the player while digging."""
    start, tip, facing, _, scale_x, scale_y = _tool_geometry(
        rect,
        pose,
        resting,
    )
    line_width = max(2, round(2 * scale_x))
    pygame.draw.line(screen, (105, 78, 51), start, tip, line_width)

    coil_width = max(5, round((12 if facing.y else 4) * scale_x))
    coil_height = max(4, round((4 if facing.y else 12) * scale_y))
    coil = pygame.Rect(0, 0, coil_width, coil_height)
    coil.center = (round(tip.x), round(tip.y))
    pygame.draw.ellipse(screen, (63, 83, 75), coil, max(1, round(scale_x)))
    if pose.state in ("walking", "searching") and not resting:
        pygame.draw.arc(
            screen,
            (246, 207, 100),
            coil.inflate(round(8 * scale_x), round(8 * scale_y)),
            (pose.frame_index % 4) * math.pi / 6,
            math.pi + (pose.frame_index % 4) * math.pi / 6,
            max(1, round(scale_x)),
        )


def _draw_shovel(screen, rect, pose):
    """Draw the digging tool while leaving the detector attached."""
    start, tip, facing, perpendicular, scale_x, scale_y = _tool_geometry(
        rect,
        pose,
    )
    pygame.draw.line(
        screen,
        (105, 78, 51),
        start,
        tip,
        max(2, round(2 * scale_x)),
    )
    blade_tip = tip + facing * (5 * scale_y)
    blade_side = perpendicular * (4 * scale_x)
    blade = [
        tip,
        tip + blade_side,
        blade_tip + blade_side * 0.6,
        blade_tip - blade_side * 0.6,
        tip - blade_side,
    ]
    pygame.draw.polygon(screen, (176, 185, 172), blade)
    pygame.draw.line(
        screen,
        (223, 229, 213),
        blade_tip + blade_side * 0.5,
        blade_tip - blade_side * 0.5,
        max(1, round(scale_x)),
    )


def _draw_tool(screen, rect, pose):
    if pose.state == "digging":
        _draw_shovel(screen, rect, pose)
    else:
        _draw_detector(screen, rect, pose)


def _draw_front_or_back(screen, rect, equipped, pose, direction):
    """Draw the front or rear view while keeping the feet on a shared baseline."""
    body_rect = rect.move(0, pose.bob_offset)
    _draw_backpack(
        screen,
        body_rect,
        equipped["backpack"],
        direction,
    )

    foot_offsets = (pose.left_foot_offset, pose.right_foot_offset)
    for leg_x, foot_offset in zip((10, 21), foot_offsets):
        pygame.draw.rect(
            screen,
            settings.PLAYER_SHORTS_COLOR,
            _scaled_rect(
                body_rect,
                leg_x,
                35,
                7,
                13,
            ),
        )
        shoe = _scaled_rect(
            rect,
            leg_x - 1 + foot_offset[0],
            48 + foot_offset[1],
            9,
            4,
        )
        pygame.draw.rect(screen, (108, 78, 60), shoe, border_radius=2)
        pygame.draw.line(
            screen,
            (231, 210, 165),
            shoe.midtop,
            shoe.midtop + pygame.Vector2(2, 0),
            max(1, round(rect.width / settings.PLAYER_WIDTH)),
        )

    _draw_outfit(screen, body_rect, equipped["outfit"])
    arm_swing = (
        round(math.sin(pose.frame_index * math.tau / 6) * 2)
        if pose.state == "walking"
        else 0
    )
    arm_y = 25 + (arm_swing if direction in ("up", "down") else 0)
    for arm_x in (4, 30):
        pygame.draw.rect(
            screen,
            settings.PLAYER_SKIN_COLOR,
            _scaled_rect(body_rect, arm_x, arm_y, 4, 12),
            border_radius=2,
        )

    pygame.draw.ellipse(
        screen,
        settings.PLAYER_SKIN_COLOR,
        _scaled_rect(body_rect, 9, 5, 20, 19),
    )
    _draw_hair(screen, body_rect, equipped["hairstyle"])

    if direction == "down":
        pygame.draw.ellipse(
            screen,
            settings.PLAYER_SKIN_COLOR,
            _scaled_rect(body_rect, 12, 13, 14, 8),
        )
        for eye_x in (15, 22):
            pygame.draw.rect(
                screen,
                (54, 59, 55),
                _scaled_rect(body_rect, eye_x, 16, 2, 3),
            )
        pygame.draw.rect(
            screen,
            (183, 107, 92),
            _scaled_rect(body_rect, 18, 20, 2, 1),
        )
    elif direction == "up":
        pygame.draw.ellipse(
            screen,
            COSMETICS_BY_ID[equipped["hairstyle"]].color,
            _scaled_rect(body_rect, 11, 8, 16, 13),
        )

    _draw_headwear(screen, body_rect, equipped["headwear"])


def _draw_profile(screen, rect, equipped, pose):
    direction = pose.direction
    body_rect = rect.move(0, pose.bob_offset)
    _draw_backpack(
        screen,
        body_rect,
        equipped["backpack"],
        direction,
    )

    for leg_x, foot_offset in zip(
        (15, 22),
        (pose.left_foot_offset, pose.right_foot_offset),
    ):
        pygame.draw.rect(
            screen,
            settings.PLAYER_SHORTS_COLOR,
            _profile_rect(body_rect, leg_x, 36, 7, 12, direction),
        )
        shoe = _profile_rect(
            rect,
            leg_x + foot_offset[0],
            48 + foot_offset[1],
            9,
            4,
            direction,
        )
        pygame.draw.rect(screen, (108, 78, 60), shoe, border_radius=2)

    _draw_side_outfit(
        screen,
        body_rect,
        equipped["outfit"],
        direction,
    )
    pygame.draw.rect(
        screen,
        settings.PLAYER_SKIN_COLOR,
        _profile_rect(body_rect, 25, 27, 5, 12, direction),
        border_radius=2,
    )
    pygame.draw.ellipse(
        screen,
        settings.PLAYER_SKIN_COLOR,
        _profile_rect(body_rect, 12, 5, 18, 19, direction),
    )
    _draw_profile_hair(
        screen,
        body_rect,
        equipped["hairstyle"],
        direction,
    )

    pygame.draw.ellipse(
        screen,
        settings.PLAYER_SKIN_COLOR,
        _profile_rect(body_rect, 21, 12, 9, 9, direction),
    )
    pygame.draw.rect(
        screen,
        (54, 59, 55),
        _profile_rect(body_rect, 25, 14, 2, 3, direction),
    )
    pygame.draw.rect(
        screen,
        (186, 112, 91),
        _profile_rect(body_rect, 29, 17, 4, 2, direction),
    )
    _draw_profile_headwear(
        screen,
        body_rect,
        equipped["headwear"],
        direction,
    )


def draw_character(screen, rect, equipped_cosmetics=None, pose=None):
    """Draw a directional pixel-art character with replaceable sprite support."""
    equipped = DEFAULT_EQUIPPED.copy()
    if equipped_cosmetics is not None:
        equipped.update(equipped_cosmetics)
    if pose is None:
        pose = AnimationPose("idle", "down", 0, 0, (0, 0), (0, 0), 0)

    shadow = _scaled_rect(rect, 4, 47, settings.PLAYER_WIDTH - 8, 6)
    pygame.draw.ellipse(screen, settings.PLAYER_SHADOW_COLOR, shadow)
    body_rect = rect.move(0, pose.bob_offset)
    if pose.state == "digging":
        _draw_detector(screen, body_rect, pose, resting=True)

    if pose.sprite_frame is not None:
        sprite = pygame.transform.scale(pose.sprite_frame, body_rect.size)
        screen.blit(sprite, body_rect)
        _draw_backpack(
            screen,
            body_rect,
            equipped["backpack"],
            pose.direction,
        )
        if pose.direction in ("left", "right"):
            _draw_side_outfit(
                screen,
                body_rect,
                equipped["outfit"],
                pose.direction,
            )
            _draw_profile_hair(
                screen,
                body_rect,
                equipped["hairstyle"],
                pose.direction,
            )
            _draw_profile_headwear(
                screen,
                body_rect,
                equipped["headwear"],
                pose.direction,
            )
        else:
            _draw_outfit(screen, body_rect, equipped["outfit"])
            _draw_hair(screen, body_rect, equipped["hairstyle"])
            _draw_headwear(screen, body_rect, equipped["headwear"])
    elif pose.direction in ("left", "right"):
        _draw_profile(screen, rect, equipped, pose)
    else:
        _draw_front_or_back(
            screen,
            rect,
            equipped,
            pose,
            pose.direction,
        )
    _draw_tool(screen, body_rect, pose)
