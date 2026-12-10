"""On-screen detector and digging feedback."""

import math

import pygame

from game import settings
from game.character_art import draw_character
from game.customization import (
    COSMETIC_CATEGORIES,
    COSMETICS_BY_CATEGORY,
)
from game.item_art import draw_item_icon
from game.input_manager import Action, display_action_binding
from game.treasure import (
    SPECIAL_ARTIFACTS,
    TREASURE_CATALOG,
    TREASURE_CONDITIONS,
)
from game.treasure_art import draw_treasure_icon
from game.locations import HIDDEN_LOCATIONS
from game.narrative import HISTORICAL_RECORDS, MONSTER_LORE_ENTRIES
from game.story import STORY_MILESTONES, STORY_TITLE
from game.ui import (
    draw_button,
    get_game_font,
    get_overlay_surface,
    get_scratch_surface,
)
from game.upgrades import (
    MATERIAL_PRICES,
    BATTERY_PACK_PRICE,
    DRY_BAG_PRICE,
    FIELD_REPAIR_KIT_PRICE,
    FLASHLIGHT_PRICE,
    SUPPLY_ITEM_KEYS,
    TIDEGLASS_LENS_PRICE,
    UPGRADE_CATALOG,
)


def draw_watch_icon(screen, center, scale=1):
    """Draw a small pixel-art pocket watch using crisp rectangles."""
    pixel = max(1, int(scale))
    x = center[0] - 10 * pixel
    y = center[1] - 16 * pixel
    pygame.draw.rect(
        screen,
        (129, 83, 39),
        (x + 8 * pixel, y, 4 * pixel, 5 * pixel),
    )
    pygame.draw.rect(
        screen,
        (192, 139, 57),
        (x + 6 * pixel, y + 4 * pixel, 8 * pixel, 5 * pixel),
    )
    pygame.draw.rect(
        screen,
        (105, 68, 34),
        (x + 2 * pixel, y + 8 * pixel, 16 * pixel, 19 * pixel),
    )
    pygame.draw.rect(
        screen,
        (224, 177, 82),
        (x + 3 * pixel, y + 9 * pixel, 14 * pixel, 17 * pixel),
    )
    pygame.draw.rect(
        screen,
        (255, 239, 190),
        (x + 5 * pixel, y + 11 * pixel, 10 * pixel, 13 * pixel),
    )
    pygame.draw.rect(
        screen,
        (64, 69, 58),
        (x + 9 * pixel, y + 13 * pixel, 2 * pixel, 6 * pixel),
    )
    pygame.draw.rect(
        screen,
        (64, 69, 58),
        (x + 10 * pixel, y + 17 * pixel, 4 * pixel, 2 * pixel),
    )


def collection_entry_rects():
    """Return selectable rectangles for the two-column collection list."""
    panel_x = 50
    panel_y = 36
    list_x = panel_x + 28
    list_y = panel_y + 90
    item_width = 246
    item_height = 32
    gap = 10
    row_count = 12
    return tuple(
        pygame.Rect(
            list_x + (index // row_count) * (item_width + gap),
            list_y + (index % row_count) * 36,
            item_width,
            item_height,
        )
        for index in range(len(TREASURE_CATALOG))
    )


def collection_close_button_rect():
    return pygame.Rect(50 + 1180 - 56, 48, 36, 36)


def story_journal_close_button_rect():
    return pygame.Rect(50 + 1180 - 56, 48, 36, 36)


STORY_JOURNAL_TABS = ("STORY", "SITES", "RECORDS", "CREATURES", "ARTIFACTS")


def story_journal_tab_rects():
    panel = pygame.Rect(50, 36, 1180, 648)
    tab_width = 216
    gap = 8
    return tuple(
        pygame.Rect(
            panel.x + 28 + index * (tab_width + gap),
            panel.y + 92,
            tab_width,
            42,
        )
        for index in range(len(STORY_JOURNAL_TABS))
    )


def shop_upgrade_rects():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    return tuple(
        pygame.Rect(
            panel.x + 28,
            panel.y + 138 + index * 116,
            panel.width - 56,
            106,
        )
        for index, _ in enumerate(UPGRADE_CATALOG)
    )


def shop_buy_button_rect():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    return pygame.Rect(panel.right - 430, panel.y + 58, 190, 48)


def shop_repair_button_rect():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    return pygame.Rect(panel.right - 220, panel.y + 58, 190, 48)


def shop_material_button_rects():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    return (
        pygame.Rect(panel.x + 28, panel.y + 510, 310, 42),
        pygame.Rect(panel.x + 360, panel.y + 510, 310, 42),
    )


def shop_supply_item_rects():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    column_width = (panel.width - 72) // 2
    return tuple(
        pygame.Rect(
            panel.x + 28 + (index % 2) * (column_width + 16),
            panel.y + 130 + (index // 2) * 108,
            column_width,
            94,
        )
        for index, _ in enumerate(SUPPLY_ITEM_KEYS)
    )


def shop_lens_button_rect():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    return pygame.Rect(panel.x + 692, panel.y + 510, 392, 42)


def exchange_item_rects(stack_count):
    panel = pygame.Rect(64, 32, settings.WINDOW_WIDTH - 128, 656)
    column_width = (panel.width - 72) // 2
    count = max(0, int(stack_count))
    return tuple(
        pygame.Rect(
            panel.x + 24 + (index % 2) * (column_width + 16),
            panel.y + 112 + (index // 2) * 70,
            column_width,
            60,
        )
        for index in range(count)
    )


def exchange_sell_button_rects(stack_count):
    return tuple(
        pygame.Rect(rect.right - 132, rect.y + 9, 120, 42)
        for rect in exchange_item_rects(stack_count)
    )


def exchange_sell_all_button_rect():
    panel = pygame.Rect(64, 32, settings.WINDOW_WIDTH - 128, 656)
    return pygame.Rect(panel.right - 252, panel.bottom - 84, 224, 48)


def exchange_close_button_rect():
    panel = pygame.Rect(64, 32, settings.WINDOW_WIDTH - 128, 656)
    return pygame.Rect(panel.right - 52, panel.y + 12, 36, 36)


def shop_close_button_rect():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    return pygame.Rect(panel.right - 56, panel.y + 10, 36, 36)


def wardrobe_category_rects():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    category_x = panel.x + 28
    return tuple(
        pygame.Rect(category_x, panel.y + 82 + index * 94, 190, 78)
        for index, _ in enumerate(COSMETIC_CATEGORIES)
    )


def wardrobe_item_rects(category_index):
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    item_x = panel.x + 28 + 190 + 20
    category = COSMETIC_CATEGORIES[category_index][0]
    return tuple(
        pygame.Rect(item_x, panel.y + 82 + index * 72, 344, 62)
        for index, _ in enumerate(COSMETICS_BY_CATEGORY[category])
    )


def wardrobe_action_button_rects():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    status_y = panel.y + 454
    right = panel.right - 28
    return (
        pygame.Rect(right - 290, status_y + 16, 150, 48),
        pygame.Rect(right - 128, status_y + 16, 112, 48),
    )


def wardrobe_close_button_rect():
    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    return pygame.Rect(panel.right - 56, panel.y + 10, 36, 36)


def _draw_panel(screen, rect):
    pygame.draw.rect(
        screen,
        settings.HUD_PANEL_SHADOW_COLOR,
        rect.move(4, 4),
    )
    pygame.draw.rect(screen, settings.HUD_PANEL_BORDER_COLOR, rect)
    pygame.draw.rect(
        screen,
        settings.HUD_PANEL_COLOR,
        rect.inflate(-6, -6),
    )


def _draw_compass_indicator(screen, small_font, bearing):
    """Draw a small compass that points only at an undiscovered site clue."""
    panel = pygame.Rect(18, 74, 58, 58)
    _draw_panel(screen, panel)
    center = pygame.Vector2(panel.centerx, panel.centery - 2)
    pygame.draw.circle(screen, (218, 210, 178), center, 17, 1)
    pygame.draw.line(
        screen,
        (138, 150, 131),
        (center.x - 12, center.y),
        (center.x + 12, center.y),
        1,
    )
    pygame.draw.line(
        screen,
        (138, 150, 131),
        (center.x, center.y - 12),
        (center.x, center.y + 12),
        1,
    )
    direction = pygame.Vector2(bearing)
    if direction.length_squared() > 0:
        direction.scale_to_length(14)
        perpendicular = pygame.Vector2(-direction.y, direction.x) * 0.28
        tip = center + direction
        base = center - direction * 0.45
        pygame.draw.polygon(
            screen,
            settings.RARITY_COLORS["Epic"],
            (tip, base + perpendicular, base - perpendicular),
        )
    label = small_font.render("POI", True, settings.HUD_TEXT_COLOR)
    screen.blit(label, label.get_rect(midbottom=(panel.centerx, panel.bottom - 3)))


def draw_minimap(screen, world_bounds, player_position, elapsed=0.0, explored_cells=()):
    """Draw a compact live overview that remains readable on the beach."""
    if world_bounds is None or player_position is None:
        return

    panel = pygame.Rect(settings.WINDOW_WIDTH - 202, 16, 186, 166)
    map_rect = pygame.Rect(panel.x + 14, panel.y + 14, 158, 138)
    _draw_panel(screen, map_rect.inflate(8, 8))
    pygame.draw.rect(screen, (4, 7, 8), map_rect)

    explored_set = set(explored_cells)
    for cell_y in range(16):
        for cell_x in range(16):
            if (cell_x, cell_y) not in explored_set:
                continue
            cell_width = map_rect.width / 16
            cell_height = map_rect.height / 16
            rect = pygame.Rect(
                round(map_rect.x + cell_x * cell_width),
                round(map_rect.y + cell_y * cell_height),
                max(1, round((cell_x + 1) * cell_width) - round(cell_x * cell_width)),
                max(1, round((cell_y + 1) * cell_height) - round(cell_y * cell_height)),
            )
            terrain = (102, 151, 134) if cell_y < 8 else (181, 154, 105)
            pygame.draw.rect(screen, terrain, rect)

    px = map_rect.x + round((player_position[0] / world_bounds.width) * map_rect.width)
    py = map_rect.y + round((player_position[1] / world_bounds.height) * map_rect.height)
    px = max(map_rect.left + 4, min(map_rect.right - 4, px))
    py = max(map_rect.top + 4, min(map_rect.bottom - 4, py))
    pulse = round((math.sin(elapsed * 4.2) + 1) * 2)
    pygame.draw.circle(screen, (255, 246, 197), (px, py), 5 + pulse, 2)
    pygame.draw.polygon(
        screen,
        (255, 202, 92),
        ((px, py - 7), (px - 5, py + 6), (px + 5, py + 6)),
    )

    for cell in explored_cells:
        cell_x = map_rect.x + round((cell[0] / world_bounds.width) * map_rect.width)
        cell_y = map_rect.y + round((cell[1] / world_bounds.height) * map_rect.height)
        cell_x = max(map_rect.left + 4, min(map_rect.right - 4, cell_x))
        cell_y = max(map_rect.top + 4, min(map_rect.bottom - 4, cell_y))
        pygame.draw.rect(screen, (255, 255, 255, 128), (cell_x - 4, cell_y - 4, 8, 8))

    label = get_game_font(16).render("MAP", True, settings.HUD_TEXT_COLOR)
    screen.blit(label, (panel.x + 12, panel.y + 14))


def draw_expanded_map(
    screen,
    world_bounds,
    player_position,
    elapsed,
    explored_cells=(),
    mission=None,
    key_bindings=None,
):
    shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    shade.fill((8, 18, 24, 92))
    screen.blit(shade, (0, 0))
    panel = pygame.Rect(0, 0, 820, 500)
    panel.center = screen.get_rect().center
    pygame.draw.rect(screen, (20, 42, 47), panel, border_radius=10)
    pygame.draw.rect(screen, (238, 218, 169), panel.inflate(-8, -8), 2, border_radius=8)
    title = get_game_font(30, bold=True).render("Island Map", True, (255, 244, 208))
    screen.blit(title, (panel.x + 24, panel.y + 18))
    hint = get_game_font(18).render(
        f"Release {display_action_binding(Action.OPEN_MAP, key_bindings)} "
        "to close",
        True,
        (190, 209, 196),
    )
    screen.blit(hint, hint.get_rect(topright=(panel.right - 22, panel.y + 24)))

    map_rect = pygame.Rect(panel.x + 24, panel.y + 64, 772, 392)
    pygame.draw.rect(screen, (4, 7, 8), map_rect, border_radius=4)
    explored_set = set(explored_cells)
    for cell_y in range(16):
        for cell_x in range(16):
            if (cell_x, cell_y) not in explored_set:
                continue
            left = map_rect.x + round(cell_x * map_rect.width / 16)
            top = map_rect.y + round(cell_y * map_rect.height / 16)
            right = map_rect.x + round((cell_x + 1) * map_rect.width / 16)
            bottom = map_rect.y + round((cell_y + 1) * map_rect.height / 16)
            terrain = (70, 132, 142) if cell_y < 5 else (181, 154, 105) if cell_y < 9 else (94, 145, 91)
            pygame.draw.rect(screen, terrain, (left, top, right - left + 1, bottom - top + 1))

    px = map_rect.x + round(player_position[0] / world_bounds.width * map_rect.width)
    py = map_rect.y + round(player_position[1] / world_bounds.height * map_rect.height)
    px = max(map_rect.left + 5, min(map_rect.right - 5, px))
    py = max(map_rect.top + 5, min(map_rect.bottom - 5, py))
    pulse = round((math.sin(elapsed * 5) + 1) * 3)
    pygame.draw.circle(screen, (255, 239, 172), (px, py), 8 + pulse, 2)
    pygame.draw.polygon(screen, (255, 196, 74), ((px, py - 9), (px - 7, py + 8), (px + 7, py + 8)))


def draw_mission_tracker(screen, mission_name, objective, progress_text=""):
    if not mission_name:
        return
    panel = pygame.Rect(settings.WINDOW_WIDTH - 510, 16, 292, 84)
    overlay = pygame.Surface((panel.width, panel.height), pygame.SRCALPHA)
    overlay.fill((24, 49, 50, 150))
    screen.blit(overlay, panel)
    pygame.draw.line(screen, (235, 198, 112), (panel.x, panel.y + 8), (panel.x, panel.bottom - 8), 3)
    name = get_game_font(18, bold=True).render(mission_name, True, (255, 238, 190))
    screen.blit(name, (panel.x + 14, panel.y + 8))
    objective_font = get_game_font(16)
    words = objective.split()
    line = ""
    objective_lines = []
    for word in words:
        candidate = f"{line} {word}".strip()
        if objective_font.size(candidate)[0] > panel.width - 28:
            objective_lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        objective_lines.append(line)
    for index, line in enumerate(objective_lines[:2]):
        text = objective_font.render(line, True, (221, 229, 210))
        screen.blit(text, (panel.x + 14, panel.y + 32 + index * 17))


def draw_game_hud(
    screen,
    font,
    message,
    coins,
    total_collected,
    unique_discovered,
    total_items,
    carried_count,
    carry_capacity,
    dig_progress,
    message_color=None,
    nearby_shop=None,
    nearby_shopkeeper=None,
    days_survived=0,
    driftwood=0,
    nearby_bonfire=None,
    marketplace_phase="day",
    marketplace_dialogue="",
    time_label=None,
    story_notification=None,
    nearby_location_clue=None,
    nearby_historical_record=None,
    nearby_story_npc=None,
    compass_bearing=None,
    nearby_house=False,
    weather="clear",
    key_bindings=None,
    shovel_durability=None,
    shovel_max_durability=None,
    shovel_owned=True,
    detector_durability=None,
    detector_owned=True,
    flashlight_charge=0,
    flashlight_owned=False,
    survival_health=None,
    survival_energy=None,
):
    """Draw survival progress, score, and nearby interaction feedback."""

    if time_label is not None:
        badge_rect = pygame.Rect(18, 16, 236, 54)
        _draw_panel(screen, badge_rect)
        icon_center = (badge_rect.x + 28, badge_rect.centery)
        if weather in ("rain", "storm"):
            pygame.draw.ellipse(screen, (118, 138, 162), (icon_center[0] - 11, icon_center[1] - 9, 22, 12))
            pygame.draw.line(screen, (94, 152, 208), (icon_center[0] - 5, icon_center[1] + 5), (icon_center[0] - 7, icon_center[1] + 10), 2)
            pygame.draw.line(screen, (94, 152, 208), (icon_center[0] + 3, icon_center[1] + 5), (icon_center[0] + 1, icon_center[1] + 10), 2)
            weather_text = "Storm" if weather == "storm" else "Rainy"
        elif marketplace_phase == "night":
            pygame.draw.circle(screen, (72, 92, 134), icon_center, 11)
            pygame.draw.circle(screen, (242, 232, 178), (icon_center[0] - 2, icon_center[1] - 1), 8)
            pygame.draw.circle(screen, (72, 92, 134), (icon_center[0] + 3, icon_center[1] - 3), 7)
            weather_text = "Night"
        elif marketplace_phase == "evening":
            pygame.draw.circle(screen, (238, 138, 72), icon_center, 10)
            pygame.draw.circle(screen, (255, 208, 118), icon_center, 6)
            weather_text = "Sunset"
        else:
            draw_watch_icon(screen, icon_center)
            weather_text = "Sunny"

        time_text = font.render(
            f"Time: {time_label}",
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(time_text, (badge_rect.x + 52, badge_rect.y + 8))
        small_hud_font = get_game_font(19)
        sub_surface = small_hud_font.render(
            f"Day {days_survived + 1}  •  {weather_text}",
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(sub_surface, (badge_rect.x + 52, badge_rect.y + 30))

    if survival_health is not None and survival_energy is not None:
        survival_panel = pygame.Rect(18, 78, 236, 66)
        _draw_panel(screen, survival_panel)
        survival_font = get_game_font(18)
        for index, (label, value, color) in enumerate((
            ("Health", survival_health, (206, 91, 78)),
            ("Energy", survival_energy, (224, 184, 80)),
        )):
            row_y = survival_panel.y + 12 + index * 28
            screen.blit(
                survival_font.render(f"{label} {round(value)}", True, settings.HUD_TEXT_COLOR),
                (survival_panel.x + 12, row_y),
            )
            bar = pygame.Rect(survival_panel.x + 112, row_y + 4, 110, 10)
            pygame.draw.rect(screen, (44, 51, 48), bar, border_radius=4)
            fill = bar.copy()
            fill.width = round(bar.width * max(0.0, min(1.0, value / 100)))
            if fill.width:
                pygame.draw.rect(screen, color, fill, border_radius=4)

    if compass_bearing is not None:
        _draw_compass_indicator(screen, font, compass_bearing)

    stats_height = 300 if nearby_bonfire is not None else 270
    stats_panel = pygame.Rect(settings.WINDOW_WIDTH - 286, 188, 270, stats_height)
    _draw_panel(screen, stats_panel)

    coin_x = stats_panel.x + 16
    coin_y = stats_panel.y + 16
    pygame.draw.rect(screen, (185, 122, 34), (coin_x, coin_y, 18, 18))
    pygame.draw.rect(screen, (244, 194, 80), (coin_x + 3, coin_y + 3, 12, 12))
    pygame.draw.rect(screen, (255, 232, 153), (coin_x + 5, coin_y + 5, 4, 4))

    coin_text = font.render(f"Coins: {coins}", True, settings.HUD_TEXT_COLOR)
    screen.blit(coin_text, (coin_x + 28, coin_y - 4))

    found_text = font.render(f"Found: {total_collected}", True, settings.HUD_TEXT_COLOR)
    screen.blit(found_text, (stats_panel.x + 16, stats_panel.y + 42))

    index_text = font.render(f"Index: {unique_discovered}/{total_items}", True, settings.HUD_TEXT_COLOR)
    screen.blit(index_text, (stats_panel.x + 16, stats_panel.y + 72))

    backpack_text = font.render(f"Bag: {carried_count}/{carry_capacity}", True, settings.HUD_TEXT_COLOR)
    draw_item_icon(
        screen,
        "backpack",
        (stats_panel.x + 27, stats_panel.y + 112),
        size=22,
    )
    screen.blit(backpack_text, (stats_panel.x + 44, stats_panel.y + 102))

    days_text = font.render(f"Days Survived: {days_survived}", True, settings.HUD_TEXT_COLOR)
    screen.blit(days_text, (stats_panel.x + 16, stats_panel.y + 132))
    wood_text = font.render(
        f"Driftwood: {driftwood}",
        True,
        settings.HUD_TEXT_COLOR,
    )
    draw_item_icon(
        screen,
        "bonfire",
        (stats_panel.x + 27, stats_panel.y + 172),
        size=22,
    )
    screen.blit(wood_text, (stats_panel.x + 44, stats_panel.y + 162))

    detector_y = stats_panel.y + 192
    detector_label = (
        f"Detector: {detector_durability}/25"
        if detector_owned and detector_durability is not None
        else "Detector: Not collected"
    )
    detector_color = (
        settings.CONDITION_COLORS["Broken"]
        if detector_durability == 0
        else settings.CONDITION_COLORS["Unusable"]
        if detector_durability is not None and detector_durability <= 5
        else settings.HUD_TEXT_COLOR
    )
    draw_item_icon(screen, "detector", (stats_panel.x + 27, detector_y + 10), size=22)
    screen.blit(font.render(detector_label, True, detector_color), (stats_panel.x + 44, detector_y))

    shovel_y = stats_panel.y + 222
    if shovel_owned and shovel_durability is not None:
        shovel_label = (
            f"Shovel: {shovel_durability}/{shovel_max_durability}"
        )
        if shovel_durability == 0:
            shovel_color = settings.CONDITION_COLORS["Broken"]
        elif (
            shovel_max_durability
            and shovel_durability / shovel_max_durability <= 0.2
        ):
            shovel_color = settings.CONDITION_COLORS["Unusable"]
        else:
            shovel_color = settings.HUD_TEXT_COLOR
    else:
        shovel_label = "Shovel: Not collected"
        shovel_color = settings.HUD_TEXT_COLOR
    draw_item_icon(
        screen,
        "shovel",
        (stats_panel.x + 27, shovel_y + 10),
        size=22,
    )
    shovel_text = font.render(shovel_label, True, shovel_color)
    screen.blit(shovel_text, (stats_panel.x + 44, shovel_y))

    if nearby_bonfire is not None:
        fire_label = (
            "Bonfire: LOW"
            if nearby_bonfire.fuel_low
            else "Bonfire: OUT"
            if not nearby_bonfire.burning
            else f"Bonfire: {math.ceil(nearby_bonfire.fuel_seconds)}s"
        )
        fire_color = (
            settings.CONDITION_COLORS["Unusable"]
            if nearby_bonfire.fuel_low or not nearby_bonfire.burning
            else settings.HUD_TEXT_COLOR
        )
        fire_text = font.render(fire_label, True, fire_color)
        screen.blit(fire_text, (stats_panel.x + 16, stats_panel.y + 252))

    flashlight_label = (
        f"Flashlight: {math.ceil(flashlight_charge)}s"
        if flashlight_owned and flashlight_charge > 0
        else "Flashlight: Empty"
        if flashlight_owned
        else "Flashlight: Not collected"
    )
    flashlight_y = stats_panel.y + (276 if nearby_bonfire is not None else 252)
    flashlight_color = (
        settings.CONDITION_COLORS["Unusable"]
        if flashlight_owned and flashlight_charge <= 0
        else settings.HUD_TEXT_COLOR
    )
    draw_item_icon(
        screen,
        "flashlight",
        (stats_panel.x + 27, flashlight_y + 10),
        size=22,
    )
    screen.blit(
        font.render(flashlight_label, True, flashlight_color),
        (stats_panel.x + 44, flashlight_y),
    )

    hint_text = "  |  ".join(
        (
            f"{display_action_binding(Action.PAUSE, key_bindings)}: Pause",
            f"{display_action_binding(Action.OPEN_INVENTORY, key_bindings)}: Index",
            f"{display_action_binding(Action.OPEN_JOURNAL, key_bindings)}: Journal",
            f"{display_action_binding(Action.INTERACT, key_bindings)}: "
            "Gather / Interact",
            f"{display_action_binding(Action.OPEN_BONFIRE, key_bindings)}: "
            "Bonfire",
            f"{display_action_binding(Action.DIG, key_bindings)}: Dig",
            f"{display_action_binding(Action.TOGGLE_FLASHLIGHT, key_bindings)}: Flashlight",
        )
    )
    hint_lines = _wrap_text_lines(
        font,
        hint_text,
        settings.WINDOW_WIDTH - 40,
    )
    hint_surfaces = [
        font.render(line, True, settings.HUD_TEXT_COLOR)
        for line in hint_lines
    ]
    hint_line_height = font.get_linesize()
    hint_height = len(hint_surfaces) * hint_line_height
    hint_width = max(surface.get_width() for surface in hint_surfaces)
    hint_panel = pygame.Rect(
        10,
        settings.WINDOW_HEIGHT - hint_height - 16,
        hint_width + 20,
        hint_height + 12,
    )
    _draw_panel(screen, hint_panel)
    for index, hint_surface in enumerate(hint_surfaces):
        screen.blit(
            hint_surface,
            (hint_panel.x + 10, hint_panel.y + 6 + index * hint_line_height),
        )

    prompt_text = None
    interact_key = display_action_binding(Action.INTERACT, key_bindings)
    if nearby_house:
        prompt_text = "Walk through the doorway to enter your beach cottage"
    elif nearby_historical_record is not None:
        prompt_text = f"{interact_key}: Read {nearby_historical_record.title}"
    elif nearby_story_npc is not None:
        prompt_text = (
            f"{interact_key}: Talk to {nearby_story_npc.name}, "
            f"{nearby_story_npc.role}"
        )
    elif nearby_location_clue is not None:
        prompt_text = (
            f"{interact_key}: Read the {nearby_location_clue.name} clue"
        )
    elif nearby_shop is not None:
        if marketplace_phase == "night":
            prompt_text = "Marketplace closed until sunrise."
        elif marketplace_phase == "evening" and nearby_shopkeeper is not None:
            dialogue = (
                marketplace_dialogue
                or "We're closing soon. See you at sunrise!"
            )
            prompt_text = (
                f"{nearby_shopkeeper.name}: {dialogue}  |  "
                f"{interact_key} / Click"
            )
        elif marketplace_dialogue and nearby_shopkeeper is not None:
            prompt_text = (
                f"{nearby_shopkeeper.name}: {marketplace_dialogue}"
            )
        elif nearby_shopkeeper is not None:
            prompt_text = (
                f"{nearby_shopkeeper.name}: "
                f"{nearby_shopkeeper.greeting}  |  {interact_key} / Click"
            )
        else:
            prompt_text = (
                f"{interact_key}: {nearby_shop.name}  |  Click the counter"
            )
    if prompt_text is not None:
        prompt_lines = _wrap_text_lines(
            font,
            prompt_text,
            settings.WINDOW_WIDTH - 40,
        )
        prompt_surfaces = [
            font.render(line, True, settings.HUD_TEXT_COLOR)
            for line in prompt_lines
        ]
        prompt_line_height = font.get_linesize()
        prompt_height = len(prompt_surfaces) * prompt_line_height
        prompt_width = max(surface.get_width() for surface in prompt_surfaces)
        prompt_bottom = min(
            settings.WINDOW_HEIGHT - 54,
            hint_panel.top - 10,
        )
        prompt_panel = pygame.Rect(
            0,
            0,
            prompt_width + 24,
            prompt_height + 12,
        )
        prompt_panel.midbottom = (
            settings.WINDOW_WIDTH // 2,
            prompt_bottom,
        )
        _draw_panel(screen, prompt_panel)
        for index, prompt_surface in enumerate(prompt_surfaces):
            screen.blit(
                prompt_surface,
                (
                    prompt_panel.centerx - prompt_surface.get_width() // 2,
                    prompt_panel.y + 6 + index * prompt_line_height,
                ),
            )

    if message:
        text_color = message_color or settings.HUD_TEXT_COLOR
        feedback = font.render(message, True, text_color)
        feedback_rect = feedback.get_rect(
            midtop=(settings.WINDOW_WIDTH // 2, 176)
        )
        background_rect = feedback_rect.inflate(24, 12)
        _draw_panel(screen, background_rect)
        screen.blit(feedback, feedback_rect)

    if story_notification:
        notification = font.render(
            story_notification,
            True,
            settings.RARITY_COLORS["Legendary"],
        )
        notification_rect = notification.get_rect(
            midtop=(settings.WINDOW_WIDTH // 2, 92)
        )
        _draw_panel(screen, notification_rect.inflate(24, 12))
        screen.blit(notification, notification_rect)

    if dig_progress > 0:
        progress_label = font.render(
            "DIGGING",
            True,
            settings.HUD_TEXT_COLOR,
        )
        progress_rect = progress_label.get_rect(
            midbottom=(settings.WINDOW_WIDTH // 2, settings.WINDOW_HEIGHT - 30)
        )
        screen.blit(progress_label, progress_rect)

        progress_bar = pygame.Rect(
            settings.WINDOW_WIDTH // 2 - 120,
            settings.WINDOW_HEIGHT - 24,
            240,
            14,
        )
        draw_item_icon(
            screen,
            "shovel",
            (progress_bar.left - 20, progress_rect.centery),
            size=24,
        )
        pygame.draw.rect(screen, settings.HUD_PANEL_BORDER_COLOR, progress_bar)
        fill_width = round((progress_bar.width - 4) * max(0, min(1, dig_progress)))
        if fill_width > 0:
            pygame.draw.rect(
                screen,
                (231, 137, 66),
                (progress_bar.x + 2, progress_bar.y + 2, fill_width, 10),
            )


def _draw_wrapped_text(screen, font, text, color, x, y, max_width):
    words = text.split()
    line = ""
    line_height = font.get_linesize()

    for word in words:
        candidate = f"{line} {word}".strip()
        if line and font.size(candidate)[0] > max_width:
            screen.blit(font.render(line, True, color), (x, y))
            y += line_height
            line = word
        else:
            line = candidate

    if line:
        screen.blit(font.render(line, True, color), (x, y))


def _wrap_text_lines(font, text, max_width):
    """Split text into measured lines that fit within a maximum width."""
    lines = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and font.size(candidate)[0] > max_width:
            lines.append(line)
            line = word
        else:
            line = candidate
    if line:
        lines.append(line)
    return lines


def draw_dialogue_box(
    screen,
    font,
    small_font,
    dialogue,
    elapsed=0.0,
    key_bindings=None,
):
    """Draw one active conversation page over the lower gameplay area."""
    panel = pygame.Rect(64, 472, settings.WINDOW_WIDTH - 128, 188)
    _draw_panel(screen, panel)
    speaker = font.render(dialogue.speaker, True, settings.HUD_TEXT_COLOR)
    screen.blit(speaker, (panel.x + 24, panel.y + 16))

    page_label = small_font.render(
        f"{dialogue.page_number}/{len(dialogue.pages)}",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        page_label,
        page_label.get_rect(topright=(panel.right - 24, panel.y + 20)),
    )

    visible_text = getattr(dialogue, "visible_text", dialogue.text)
    _draw_wrapped_text(
        screen,
        small_font,
        visible_text,
        settings.HUD_TEXT_COLOR,
        panel.x + 24,
        panel.y + 56,
        panel.width - 48,
    )
    continue_keys = " / ".join(
        (
            display_action_binding(Action.INTERACT, key_bindings),
            display_action_binding(Action.DIG, key_bindings),
            "ENTER",
            "Click",
        )
    )
    pause_key = display_action_binding(Action.PAUSE, key_bindings)
    close_keys = "ESC" if pause_key == "ESC" else f"ESC / {pause_key}"
    controls = (
        f"{continue_keys}: Continue"
        if dialogue.page_number < len(dialogue.pages)
        else f"{continue_keys} / {close_keys}: Close"
    )
    control_lines = _wrap_text_lines(
        small_font,
        controls,
        panel.width - 48,
    )
    control_surfaces = [
        small_font.render(line, True, settings.HUD_TEXT_COLOR)
        for line in control_lines
    ]
    control_line_height = small_font.get_linesize()
    for index, control_surface in enumerate(control_surfaces):
        screen.blit(
            control_surface,
            control_surface.get_rect(
                bottomright=(
                    panel.right - 24,
                    panel.bottom - 12
                    - (len(control_surfaces) - index - 1)
                    * control_line_height,
                )
            ),
        )

    if getattr(dialogue, "typing_complete", True):
        marker_alpha = 165 + round((math.sin(elapsed * 5) + 1) * 45)
        marker = pygame.Surface((12, 12), pygame.SRCALPHA)
        pygame.draw.polygon(
            marker,
            (255, 230, 164, marker_alpha),
            ((2, 3), (10, 6), (2, 9)),
        )
        screen.blit(marker, (panel.right - 38, panel.bottom - 46))


def draw_collection_index(
    screen,
    font,
    small_font,
    title_font,
    collection,
    selected_index,
    mouse_position=None,
    pressed_position=None,
    key_bindings=None,
):
    """Draw a mouse- and keyboard-browseable collection book."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(50, 36, 1180, 648)
    _draw_panel(screen, panel)

    title = title_font.render("SHELL COLLECTION", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, (panel.x + 28, panel.y + 14))

    progress = small_font.render(
        f"{collection.discovered_count}/{len(TREASURE_CATALOG)} discovered"
        f"  |  {collection.total_collected} total finds",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(progress, progress.get_rect(topright=(panel.right - 72, panel.y + 31)))
    draw_button(
        screen,
        small_font,
        collection_close_button_rect(),
        "X",
        mouse_position,
        pressed_position,
    )

    entry_panel = pygame.Rect(panel.x + 28, panel.y + 90, 512, 470)
    detail_panel = pygame.Rect(panel.x + 558, panel.y + 90, 566, 470)
    _draw_panel(screen, entry_panel)
    _draw_panel(screen, detail_panel)

    for index, (definition, rect) in enumerate(
        zip(TREASURE_CATALOG, collection_entry_rects())
    ):
        quantity = collection.quantity(definition.index)
        label = f"{definition.index:02d}. {definition.name if quantity else '???'}"
        draw_button(
            screen,
            small_font,
            rect,
            None,
            mouse_position,
            pressed_position,
            index + 1 == selected_index,
        )
        draw_treasure_icon(
            screen,
            definition.index,
            (rect.x + 19, rect.centery),
            size=26,
            discovered=quantity > 0,
        )
        label_surface = small_font.render(
            label,
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(
            label_surface,
            label_surface.get_rect(
                midleft=(rect.x + 36, rect.centery)
            ),
        )

    definition = TREASURE_CATALOG[selected_index - 1]
    quantity = collection.quantity(definition.index)
    discovered = quantity > 0

    number_text = small_font.render(
        f"INDEX {definition.index:02d} / {len(TREASURE_CATALOG):02d}",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(number_text, (detail_panel.x + 24, detail_panel.y + 20))

    content_x = detail_panel.x + 24
    icon_center = (detail_panel.x + 86, detail_panel.y + 122)
    draw_treasure_icon(
        screen,
        definition.index,
        icon_center,
        size=104,
        discovered=discovered,
    )
    text_x = content_x + 148
    if not discovered:
        name_text = title_font.render("???", True, settings.HUD_TEXT_COLOR)
        screen.blit(name_text, (text_x, detail_panel.y + 64))
        locked_text = font.render(
            "Undiscovered entry - keep exploring to reveal it.",
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(locked_text, (text_x, detail_panel.y + 124))
    else:
        name_text = title_font.render(
            definition.name,
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(name_text, (text_x, detail_panel.y + 56))

        rarity_text = font.render(
            f"Rarity: {definition.rarity}",
            True,
            settings.RARITY_COLORS[definition.rarity],
        )
        screen.blit(rarity_text, (text_x, detail_panel.y + 104))
        if definition.story_artifact:
            artifact_text = small_font.render(
                "STORY ARTIFACT",
                True,
                (143, 97, 45),
            )
            screen.blit(artifact_text, (text_x, detail_panel.y + 143))

        description_y = detail_panel.y + 174
        _draw_wrapped_text(
            screen,
            small_font,
            definition.description,
            settings.HUD_TEXT_COLOR,
            content_x,
            description_y,
            detail_panel.width - 48,
        )

        quantity_text = font.render(
            f"Quantity collected: {quantity}",
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(quantity_text, (content_x, detail_panel.y + 244))

        condition_heading = font.render(
            "Condition finds:",
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(condition_heading, (content_x, detail_panel.y + 286))

        counts = collection.condition_counts(definition.index)
        for condition_index, condition in enumerate(TREASURE_CONDITIONS):
            column = condition_index % 2
            row = condition_index // 2
            condition_x = content_x + column * 260
            condition_y = detail_panel.y + 324 + row * 42
            pygame.draw.rect(
                screen,
                settings.CONDITION_COLORS[condition],
                (condition_x, condition_y + 5, 14, 14),
            )
            condition_text = small_font.render(
                f"{condition}: {counts[condition]}",
                True,
                settings.HUD_TEXT_COLOR,
            )
            screen.blit(condition_text, (condition_x + 24, condition_y))

    controls = small_font.render(
        "Click an entry or use LEFT / RIGHT to browse    "
        f"{display_action_binding(Action.OPEN_INVENTORY, key_bindings)} "
        "/ ESC: Close",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        controls,
        controls.get_rect(
            midbottom=(panel.centerx, panel.bottom - 20)
        ),
    )


def draw_story_journal(
    screen,
    font,
    small_font,
    title_font,
    journal,
    mouse_position=None,
    pressed_position=None,
    selected_tab="STORY",
    key_bindings=None,
):
    """Draw one focused journal section without revealing locked discoveries."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(50, 36, 1180, 648)
    _draw_panel(screen, panel)

    title = title_font.render("STORY JOURNAL", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, (panel.x + 28, panel.y + 12))

    story_title = small_font.render(
        STORY_TITLE,
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(story_title, (panel.x + 28, panel.y + 58))

    progress = small_font.render(
        f"{journal.completed_milestones} / {len(STORY_MILESTONES)} "
        "chapters complete",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        progress,
        progress.get_rect(topright=(panel.right - 72, panel.y + 28)),
    )
    draw_button(
        screen,
        small_font,
        story_journal_close_button_rect(),
        "X",
        mouse_position,
        pressed_position,
    )

    for tab, rect in zip(STORY_JOURNAL_TABS, story_journal_tab_rects()):
        draw_button(
            screen,
            small_font,
            rect,
            tab.title(),
            mouse_position,
            pressed_position,
            selected=tab == selected_tab,
        )

    content = pygame.Rect(panel.x + 28, panel.y + 158, panel.width - 56, 450)
    if selected_tab == "STORY":
        _draw_story_milestones(screen, font, small_font, content, journal)
    elif selected_tab == "SITES":
        _draw_journal_sites(screen, font, small_font, content, journal)
    elif selected_tab == "RECORDS":
        _draw_journal_records(screen, small_font, content, journal)
    elif selected_tab == "CREATURES":
        _draw_journal_creatures(screen, font, small_font, content, journal)
    elif selected_tab == "ARTIFACTS":
        _draw_journal_artifacts(screen, font, small_font, content, journal)
    else:
        raise ValueError(f"Unknown story journal tab: {selected_tab!r}")

    controls = small_font.render(
        "1-5 or LEFT / RIGHT: Browse sections     "
        f"{display_action_binding(Action.OPEN_JOURNAL, key_bindings)} "
        "/ ESC: Close",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        controls,
        controls.get_rect(midbottom=(panel.centerx, panel.bottom - 16)),
    )


def _draw_journal_card(screen, rect, status):
    status_colors = {
        "complete": settings.RARITY_COLORS["Uncommon"],
        "in_progress": settings.RARITY_COLORS["Epic"],
        "locked": settings.CONDITION_COLORS["Unusable"],
        "discovered": settings.RARITY_COLORS["Uncommon"],
        "unlocked": settings.RARITY_COLORS["Rare"],
        "unknown": settings.CONDITION_COLORS["Unusable"],
    }
    pygame.draw.rect(
        screen,
        settings.HUD_PANEL_SHADOW_COLOR,
        rect.move(3, 3),
        border_radius=5,
    )
    pygame.draw.rect(
        screen,
        settings.HUD_PANEL_BORDER_COLOR,
        rect,
        border_radius=5,
    )
    pygame.draw.rect(
        screen,
        settings.HUD_PANEL_COLOR,
        rect.inflate(-4, -4),
        border_radius=4,
    )
    pygame.draw.rect(
        screen,
        status_colors[status],
        (rect.x + 2, rect.y + 2, 5, rect.height - 4),
        border_radius=2,
    )


def _draw_story_milestones(screen, font, small_font, content, journal):
    objectives = {
        "arrival": "Search the beach for the captain's stopped watch.",
        "memories": "Look for the message bottle washed ashore.",
        "expedition": (
            "Search near the old settlement for signs of the missing "
            "expedition."
        ),
        "secret": (
            "Follow the expedition's clues and investigate beyond the "
            "known coast."
        ),
        "truth": (
            "Piece together the expedition's finds to learn what was erased "
            "from the island's history."
        ),
    }
    row_height = 78
    gap = 8
    for index, milestone in enumerate(STORY_MILESTONES):
        row = pygame.Rect(
            content.x,
            content.y + index * (row_height + gap),
            content.width,
            row_height,
        )
        status = journal.milestone_status(milestone.id)
        _draw_journal_card(screen, row, status)
        title_text = (
            milestone.title
            if status != "locked"
            else f"Chapter {index + 1} - Locked"
        )
        title_label = font.render(title_text, True, settings.HUD_TEXT_COLOR)
        screen.blit(title_label, (row.x + 16, row.y + 6))
        status_label = {
            "complete": "COMPLETE",
            "in_progress": "CURRENT",
            "locked": "LOCKED",
        }[status]
        status_color = (
            settings.RARITY_COLORS["Uncommon"]
            if status == "complete"
            else settings.RARITY_COLORS["Epic"]
            if status == "in_progress"
            else settings.CONDITION_COLORS["Unusable"]
        )
        status_text = small_font.render(
            status_label,
            True,
            status_color,
        )
        screen.blit(
            status_text,
            status_text.get_rect(midright=(row.right - 14, row.y + 19)),
        )

        found_clues = journal.clues_for_milestone(milestone.id)
        if found_clues:
            clue, discovery_day = found_clues[0]
            detail = (
                f"{clue.title}  |  Found on Day {discovery_day}  |  "
                f"{clue.description}"
            )
        elif status == "in_progress":
            detail = objectives[milestone.id]
        else:
            detail = (
                "Complete the current chapter to reveal the next part of "
                "the story."
            )
        _draw_wrapped_text(
            screen,
            small_font,
            detail,
            settings.HUD_TEXT_COLOR,
            row.x + 16,
            row.y + 36,
            row.width - 32,
        )


def _draw_journal_sites(screen, font, small_font, content, journal):
    row_height = 134
    gap = 10
    for index, location in enumerate(HIDDEN_LOCATIONS):
        card = pygame.Rect(
            content.x,
            content.y + index * (row_height + gap),
            content.width,
            row_height,
        )
        status = journal.location_status(location.id)
        _draw_journal_card(screen, card, status)
        title_text = (
            location.name
            if status != "locked"
            else f"Uncharted site {index + 1}"
        )
        title_label = font.render(title_text, True, settings.HUD_TEXT_COLOR)
        screen.blit(title_label, (card.x + 16, card.y + 12))
        status_label = {
            "discovered": "RECORDED",
            "unlocked": "READY TO EXPLORE",
            "locked": "LOCKED",
        }[status]
        status_color = (
            settings.RARITY_COLORS["Uncommon"]
            if status == "discovered"
            else settings.RARITY_COLORS["Rare"]
            if status == "unlocked"
            else settings.CONDITION_COLORS["Unusable"]
        )
        status_text = small_font.render(
            status_label,
            True,
            status_color,
        )
        screen.blit(
            status_text,
            status_text.get_rect(midright=(card.right - 14, card.y + 26)),
        )
        if status == "discovered":
            detail = (
                f"Discovered on Day {journal.discovered_locations[location.id]}. "
                f"{location.journal_description}"
            )
        elif status == "unlocked":
            detail = (
                f"{location.journal_description} Explore this area to add "
                "it to your journal."
            )
        else:
            detail = (
                "Continue the main story to uncover another place to explore."
            )
        _draw_wrapped_text(
            screen,
            small_font,
            detail,
            settings.HUD_TEXT_COLOR,
            card.x + 16,
            card.y + 48,
            card.width - 32,
        )


def _draw_journal_records(screen, small_font, content, journal):
    found_count = len(journal.discovered_record_ids)
    heading = small_font.render(
        f"{found_count} / {len(HISTORICAL_RECORDS)} records collected",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(heading, (content.x + 4, content.y - 22))
    record_font = get_game_font(20)
    row_height = 60
    gap = 3
    for index, record in enumerate(HISTORICAL_RECORDS):
        row = pygame.Rect(
            content.x,
            content.y + index * (row_height + gap),
            content.width,
            row_height,
        )
        discovery_day = journal.discovered_records.get(record.id)
        _draw_journal_card(
            screen,
            row,
            "discovered" if discovery_day is not None else "unknown",
        )
        title_text = (
            record.title
            if discovery_day is not None
            else f"Undiscovered record {index + 1}"
        )
        title_label = small_font.render(
            title_text,
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(title_label, (row.x + 14, row.y + 3))
        detail = (
            record.text
            if discovery_day is not None
            else "Find and read this document to add it to the journal."
        )
        _draw_wrapped_text(
            screen,
            record_font,
            detail,
            settings.HUD_TEXT_COLOR,
            row.x + 14,
            row.y + 24,
            row.width - 28,
        )
        if discovery_day is not None:
            day_label = small_font.render(
                f"DAY {discovery_day}",
                True,
                settings.RARITY_COLORS["Uncommon"],
            )
            screen.blit(
                day_label,
                day_label.get_rect(topright=(row.right - 14, row.y + 5)),
            )


def _draw_journal_creatures(screen, font, small_font, content, journal):
    gap = 12
    card_width = (content.width - gap) // 2
    for index, entry in enumerate(MONSTER_LORE_ENTRIES):
        card = pygame.Rect(
            content.x + index * (card_width + gap),
            content.y,
            card_width,
            220,
        )
        discovery_day = journal.monster_lore_discovery_days.get(entry.id)
        discovered = discovery_day is not None
        _draw_journal_card(
            screen,
            card,
            "discovered" if discovered else "unknown",
        )
        title_text = (
            entry.title if discovered else "Unidentified creature"
        )
        title_label = font.render(title_text, True, settings.HUD_TEXT_COLOR)
        screen.blit(title_label, (card.x + 16, card.y + 14))
        status_text = small_font.render(
            f"FOUND - DAY {discovery_day}"
            if discovered
            else "NOT YET IDENTIFIED",
            True,
            (
                settings.RARITY_COLORS["Uncommon"]
                if discovered
                else settings.CONDITION_COLORS["Unusable"]
            ),
        )
        screen.blit(status_text, (card.x + 16, card.y + 48))
        detail = (
            entry.description
            if discovered
            else "An old account may reveal what was seen."
        )
        _draw_wrapped_text(
            screen,
            small_font,
            detail,
            settings.HUD_TEXT_COLOR,
            card.x + 16,
            card.y + 82,
            card.width - 32,
        )


def _draw_journal_artifacts(screen, font, small_font, content, journal):
    row_height = 134
    gap = 10
    for index, artifact in enumerate(SPECIAL_ARTIFACTS):
        card = pygame.Rect(
            content.x,
            content.y + index * (row_height + gap),
            content.width,
            row_height,
        )
        discovery_day = journal.discovered_special_artifacts.get(artifact.index)
        discovered = discovery_day is not None
        _draw_journal_card(
            screen,
            card,
            "discovered" if discovered else "unknown",
        )
        title_text = (
            artifact.name
            if discovered
            else f"Unidentified artifact {index + 1}"
        )
        title_label = font.render(title_text, True, settings.HUD_TEXT_COLOR)
        screen.blit(title_label, (card.x + 16, card.y + 12))
        status_text = small_font.render(
            f"FOUND - DAY {discovery_day}"
            if discovered
            else "NOT YET FOUND",
            True,
            (
                settings.RARITY_COLORS["Uncommon"]
                if discovered
                else settings.CONDITION_COLORS["Unusable"]
            ),
        )
        screen.blit(status_text, (card.x + 16, card.y + 48))
        detail = (
            artifact.description
            if discovered
            else "Find this relic during your exploration to record it here."
        )
        _draw_wrapped_text(
            screen,
            small_font,
            detail,
            settings.HUD_TEXT_COLOR,
            card.x + 16,
            card.y + 78,
            card.width - 32,
        )


def _format_upgrade_value(upgrade, value):
    if upgrade.unit == "sec":
        return f"{value:.2f} sec"
    return f"{value:g} {upgrade.unit}"


def _upgrade_benefit(key, current_value, next_value, unit):
    if key == "shovel":
        time_saved = current_value - next_value
        return f"Digs {time_saved:.2f} sec faster"

    increase = next_value - current_value
    return f"+{increase:g} {unit}"


def draw_treasure_exchange(
    screen,
    font,
    small_font,
    title_font,
    progression,
    inventory_stacks,
    message,
    message_color=None,
    mouse_position=None,
    pressed_position=None,
    key_bindings=None,
):
    """Draw the sellable backpack inventory and individual/Sell All actions."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(64, 32, settings.WINDOW_WIDTH - 128, 656)
    _draw_panel(screen, panel)
    title = title_font.render("TREASURE EXCHANGE", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, (panel.x + 24, panel.y + 14))
    draw_button(
        screen,
        small_font,
        exchange_close_button_rect(),
        "X",
        mouse_position,
        pressed_position,
    )

    total_quantity = sum(stack.quantity for stack in inventory_stacks)
    total_value = sum(
        stack.quantity * stack.unit_price for stack in inventory_stacks
    )
    summary = font.render(
        f"Coins: {progression.coins}  |  Backpack: {total_quantity} items"
        f"  |  Sell all value: {total_value} coins",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(summary, (panel.x + 26, panel.y + 62))
    if message:
        status = small_font.render(
            message,
            True,
            message_color or settings.HUD_TEXT_COLOR,
        )
        screen.blit(status, (panel.x + 26, panel.y + 88))

    if not inventory_stacks:
        empty = font.render(
            "Your backpack is empty. Find buried treasures to bring them here.",
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(
            empty,
            empty.get_rect(center=(panel.centerx, panel.centery)),
        )
    else:
        for stack, row, sell_rect in zip(
            inventory_stacks,
            exchange_item_rects(len(inventory_stacks)),
            exchange_sell_button_rects(len(inventory_stacks)),
        ):
            draw_button(
                screen,
                small_font,
                row,
                None,
                mouse_position,
                pressed_position,
            )
            draw_treasure_icon(
                screen,
                stack.definition.index,
                (row.x + 28, row.y + 21),
                size=28,
            )
            name = font.render(
                stack.definition.name,
                True,
                settings.HUD_TEXT_COLOR,
            )
            screen.blit(name, (row.x + 50, row.y + 6))
            details = small_font.render(
                f"{stack.definition.rarity} | {stack.condition}"
                f" | Qty {stack.quantity} | {stack.unit_price} coins each",
                True,
                settings.RARITY_COLORS[stack.definition.rarity],
            )
            screen.blit(details, (row.x + 50, row.y + 34))
            draw_button(
                screen,
                small_font,
                sell_rect,
                f"SELL 1 ({stack.unit_price})",
                mouse_position,
                pressed_position,
            )

    draw_button(
        screen,
        font,
        exchange_sell_all_button_rect(),
        f"SELL ALL ({total_value})",
        mouse_position,
        pressed_position,
    )
    controls = small_font.render(
        "Click SELL 1 or SELL ALL  |  "
        f"{display_action_binding(Action.INTERACT, key_bindings)}: Sell all  "
        "|  ESC: Leave exchange",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        controls,
        controls.get_rect(
            midbottom=(panel.centerx, panel.bottom - 12)
        ),
    )


def draw_shop(
    screen,
    font,
    small_font,
    title_font,
    progression,
    carried_treasures,
    selected_upgrade_index,
    message,
    message_color=None,
    mouse_position=None,
    pressed_position=None,
    shop_type="upgrade",
):
    """Draw the supply shop upgrades and purchase feedback."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    _draw_panel(screen, panel)

    title_text = "BEACH SUPPLY SHOP" if shop_type == "supply" else "UPGRADE BOOTH"
    title = title_font.render(title_text, True, settings.HUD_TEXT_COLOR)
    screen.blit(title, (panel.x + 28, panel.y + 14))

    draw_button(
        screen,
        small_font,
        shop_close_button_rect(),
        "X",
        mouse_position,
        pressed_position,
    )

    capacity = progression.carry_capacity
    shop_summary = font.render(
        f"Coins: {progression.coins}     Backpack: "
        f"{len(carried_treasures)}/{capacity}     Materials: "
        f"{progression.materials['planks']} planks / "
        f"{progression.materials['metal_scraps']} scrap",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(shop_summary, (panel.x + 30, panel.y + 62))
    if shop_type == "supply":
        supply_data = {
            "planks": (
                "PLANK",
                f"Owned: {progression.materials['planks']}",
                MATERIAL_PRICES["planks"],
            ),
            "metal_scraps": (
                "METAL SCRAP",
                f"Owned: {progression.materials['metal_scraps']}",
                MATERIAL_PRICES["metal_scraps"],
            ),
            "flashlight": (
                "FLASHLIGHT",
                "Owned" if progression.owns_equipment("flashlight") else "Directional night light",
                FLASHLIGHT_PRICE,
            ),
            "battery_pack": (
                "BATTERY PACK",
                f"Charge: {round(progression.flashlight_charge)} sec",
                BATTERY_PACK_PRICE,
            ),
            "repair_kit": (
                "FIELD REPAIR KIT",
                "Repairs the selected worn tool",
                FIELD_REPAIR_KIT_PRICE,
            ),
            "dry_bag": (
                "DRY BAG",
                "Owned (+2 bag slots)" if progression.dry_bag_owned else "Adds 2 bag slots",
                DRY_BAG_PRICE,
            ),
        }
        for item_key, rect in zip(SUPPLY_ITEM_KEYS, shop_supply_item_rects()):
            label, detail, price = supply_data[item_key]
            draw_button(
                screen,
                small_font,
                rect,
                f"BUY {label}  ({price}c)",
                mouse_position,
                pressed_position,
            )
            detail_surface = small_font.render(
                detail,
                True,
                settings.HUD_TEXT_COLOR,
            )
            screen.blit(detail_surface, (rect.x + 14, rect.y + 61))
        if message:
            screen.blit(
                small_font.render(
                    message,
                    True,
                    message_color or settings.HUD_TEXT_COLOR,
                ),
                (panel.x + 30, panel.y + 100),
            )
        help_text = small_font.render(
            "Click or press 1-6 to buy  |  ESC: Leave shop",
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(help_text, help_text.get_rect(midbottom=(panel.centerx, panel.bottom - 16)))
        return

    draw_button(
        screen,
        small_font,
        shop_buy_button_rect(),
        "BUY SELECTED",
        mouse_position,
        pressed_position,
    )
    repair_cost = progression.shovel_repair_cost
    repair_label = (
        f"REPAIR DETECTOR {progression.detector_repair_cost}c"
        if progression.detector_repair_cost > 0
        else f"REPAIR SHOVEL {repair_cost}c"
        if repair_cost > 0
        else "TOOLS OK"
    )
    draw_button(
        screen,
        small_font,
        shop_repair_button_rect(),
        repair_label,
        mouse_position,
        pressed_position,
    )

    if message:
        shop_status = small_font.render(
            message,
            True,
            message_color or settings.HUD_TEXT_COLOR,
        )
        screen.blit(shop_status, (panel.x + 30, panel.y + 100))

    upgrade_keys = tuple(UPGRADE_CATALOG)
    for index, (key, row) in enumerate(
        zip(upgrade_keys, shop_upgrade_rects())
    ):
        upgrade = UPGRADE_CATALOG[key]
        current = progression.current_upgrade(key)
        next_level = progression.next_upgrade(key)
        draw_button(
            screen,
            small_font,
            row,
            None,
            mouse_position,
            pressed_position,
            index == selected_upgrade_index,
        )

        draw_item_icon(
            screen,
            key,
            (row.x + 34, row.y + 42),
            size=38,
        )
        upgrade_name = upgrade.name
        if key == "detector":
            tier_names = ("I", "II", "III", "IV", "V")
            upgrade_name = f"Tidefinder Mk. {tier_names[current.level - 1]}"
        name_text = font.render(upgrade_name, True, settings.HUD_TEXT_COLOR)
        screen.blit(name_text, (row.x + 64, row.y + 8))

        current_text = small_font.render(
            f"Current Level {current.level}: "
            f"{upgrade.effect} {_format_upgrade_value(upgrade, current.value)}"
            + (
                f"  |  Uses: {progression.detector_durability}/25"
                if key == "detector" and progression.owns_equipment("detector")
                else f"  |  Uses: {progression.shovel_durability}/"
                f"{progression.max_shovel_durability}"
                if key == "shovel" and progression.owns_equipment("shovel")
                else ""
            ),
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(current_text, (row.x + 64, row.y + 38))

        if next_level is None:
            next_text = small_font.render(
                "Next level: MAX",
                True,
                settings.HUD_TEXT_COLOR,
            )
            screen.blit(next_text, (row.x + 64, row.y + 66))
        else:
            next_text = small_font.render(
                f"Next Level {next_level.level}: "
                f"{_format_upgrade_value(upgrade, next_level.value)}"
                f"  |  Price: {next_level.price} coins",
                True,
                settings.HUD_TEXT_COLOR,
            )
            screen.blit(next_text, (row.x + 64, row.y + 62))
            benefit = _upgrade_benefit(
                key,
                current.value,
                next_level.value,
                upgrade.unit,
            )
            benefit_text = small_font.render(
                f"Benefit: {benefit}",
                True,
                settings.HUD_TEXT_COLOR,
            )
            screen.blit(benefit_text, (row.x + 64, row.y + 84))

    lens_label = (
        "TIDEGLASS LENS INSTALLED"
        if progression.detector_lens
        else "TIDEFINDER MK. V REQUIRED"
        if progression.levels["detector"] < len(
            UPGRADE_CATALOG["detector"].levels
        )
        else f"TIDEGLASS LENS  (3: {TIDEGLASS_LENS_PRICE}c)"
    )
    draw_button(
        screen,
        small_font,
        shop_lens_button_rect(),
        lens_label,
        mouse_position,
        pressed_position,
        progression.levels["detector"] >= len(
            UPGRADE_CATALOG["detector"].levels
        ),
    )

    controls = small_font.render(
        "SPACE: Upgrade  |  R: Repair  |  1/2: Materials  |  3: Lens  |  ESC: Leave shop",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        controls,
        controls.get_rect(
            midbottom=(panel.centerx, panel.bottom - 16)
        ),
    )


def draw_customization(
    screen,
    font,
    small_font,
    title_font,
    wardrobe,
    coins,
    selected_category_index,
    selected_item_index,
    message,
    message_color=None,
    mouse_position=None,
    pressed_position=None,
):
    """Draw the wardrobe, live preview, and mouse/keyboard actions."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(84, 48, settings.WINDOW_WIDTH - 168, 624)
    _draw_panel(screen, panel)

    title = title_font.render("BEACHCOMBER STYLE", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, (panel.x + 28, panel.y + 14))

    draw_button(
        screen,
        small_font,
        wardrobe_close_button_rect(),
        "X",
        mouse_position,
        pressed_position,
    )

    coin_text = font.render(
        f"Coins: {coins}",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        coin_text,
        coin_text.get_rect(topright=(panel.right - 74, panel.y + 28)),
    )

    for index, ((category, label), category_rect) in enumerate(
        zip(COSMETIC_CATEGORIES, wardrobe_category_rects())
    ):
        draw_button(
            screen,
            font,
            category_rect,
            label,
            mouse_position,
            pressed_position,
            index == selected_category_index,
        )

    category = COSMETIC_CATEGORIES[selected_category_index][0]
    items = COSMETICS_BY_CATEGORY[category]
    selected_item = items[selected_item_index]
    item_rects = wardrobe_item_rects(selected_category_index)

    for index, (item, item_rect) in enumerate(
        zip(items, item_rects)
    ):
        draw_button(
            screen,
            small_font,
            item_rect,
            None,
            mouse_position,
            pressed_position,
            index == selected_item_index,
        )

        name_text = small_font.render(item.name, True, settings.HUD_TEXT_COLOR)
        screen.blit(name_text, (item_rect.x + 12, item_rect.y + 8))

        if wardrobe.equipped[category] == item.item_id:
            state_text = "EQUIPPED"
            state_color = settings.CONDITION_COLORS["Brand New"]
        elif wardrobe.owns(item.item_id):
            state_text = "OWNED"
            state_color = settings.CONDITION_COLORS["Working"]
        else:
            state_text = f"{item.price} coins"
            state_color = settings.CONDITION_COLORS["Broken"]
        state = small_font.render(state_text, True, state_color)
        screen.blit(state, (item_rect.x + 12, item_rect.y + 34))

    preview_rect = pygame.Rect(
        item_rects[0].right + 24,
        panel.y + 82,
        panel.right - (item_rects[0].right + 24) - 28,
        366,
    )
    _draw_panel(screen, preview_rect)
    preview_title = font.render("PREVIEW", True, settings.HUD_TEXT_COLOR)
    screen.blit(
        preview_title,
        preview_title.get_rect(midtop=(preview_rect.centerx, preview_rect.y + 14)),
    )

    preview_cosmetics = wardrobe.equipped.copy()
    preview_cosmetics[category] = selected_item.item_id
    character_surface = get_scratch_surface(
        (settings.PLAYER_WIDTH, settings.PLAYER_HEIGHT)
    )
    draw_character(character_surface, character_surface.get_rect(), preview_cosmetics)
    enlarged_character = pygame.transform.scale(character_surface, (152, 216))
    screen.blit(
        enlarged_character,
        enlarged_character.get_rect(
            center=(preview_rect.centerx, preview_rect.y + 164)
        ),
    )

    _draw_wrapped_text(
        screen,
        small_font,
        selected_item.description,
        settings.HUD_TEXT_COLOR,
        preview_rect.x + 18,
        preview_rect.y + 292,
        preview_rect.width - 36,
    )

    status_panel = pygame.Rect(
        item_rects[0].x,
        panel.y + 454,
        panel.right - item_rects[0].x - 28,
        82,
    )
    _draw_panel(screen, status_panel)
    if message:
        status_text = small_font.render(
            message,
            True,
            message_color or settings.HUD_TEXT_COLOR,
        )
        screen.blit(status_text, (status_panel.x + 16, status_panel.y + 12))

    if wardrobe.equipped[category] == selected_item.item_id:
        action_label = "EQUIPPED"
    elif wardrobe.owns(selected_item.item_id):
        action_label = "EQUIP"
    else:
        action_label = f"BUY {selected_item.price}"
    action_rects = wardrobe_action_button_rects()
    draw_button(
        screen,
        small_font,
        action_rects[0],
        action_label,
        mouse_position,
        pressed_position,
    )
    draw_button(
        screen,
        small_font,
        action_rects[1],
        "UNEQUIP",
        mouse_position,
        pressed_position,
    )

    controls = small_font.render(
        "Click items or use arrows    SPACE: Equip / Buy    "
        "U: Unequip    C / ESC: Close",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        controls,
        controls.get_rect(
            midbottom=(panel.centerx, panel.bottom - 16)
        ),
    )
