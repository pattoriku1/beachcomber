"""Main menu, pause menu, and end-of-session screens."""

import math

import pygame

from game import settings
from game.input_manager import (
    CONTROL_ACTIONS,
    Action,
    display_action_binding,
    display_key_name,
)
from game.ui import draw_button, get_overlay_surface


MENU_OPTIONS = (
    "Continue",
    "New Game",
    "Collection",
    "Story Journal",
    "Settings",
    "Quit",
)
NEW_GAME_CONFIRMATION_OPTIONS = ("Confirm", "Cancel")
NEW_GAME_CONFIRMATION_LINES = (
    "Start a new adventure?",
    "All existing game progress will be permanently reset.",
)
NEW_GAME_CONFIRMATION_TEXT = " ".join(NEW_GAME_CONFIRMATION_LINES)
PAUSE_OPTIONS = ("Resume", "Main Menu", "Quit")
RESULT_OPTIONS = ("Play Again", "Return to Main Menu")
SETTINGS_OPTIONS = (
    "Master Volume",
    "Sound Effects Volume",
    "Ambient Volume",
    "Monster Volume",
    "Mute Audio",
    "Floating Particles",
    "Controls",
    "Mobile Controls",
    "Back",
)
MOBILE_CONTROLS_OPTIONS = (
    "Joystick Size",
    "Button Size",
    "Opacity",
    "Edit Control Layout",
    "Reset Layout to Defaults",
    "Back",
)
CONTROL_ACTION_LABELS = {
    Action.MOVE_LEFT: "Move Left",
    Action.MOVE_RIGHT: "Move Right",
    Action.MOVE_UP: "Move Up",
    Action.MOVE_DOWN: "Move Down",
    Action.INTERACT: "Interact",
    Action.DIG: "Dig / Search",
    Action.SCAN: "Detector Scan",
    Action.TOGGLE_FLASHLIGHT: "Toggle Flashlight",
    Action.OPEN_MAP: "Open Map",
    Action.TOGGLE_MINIMAP: "Toggle Minimap",
    Action.OPEN_INVENTORY: "Open Inventory",
    Action.OPEN_JOURNAL: "Open Journal",
    Action.OPEN_BONFIRE: "Open Bonfire",
    Action.PAUSE: "Pause",
}


def main_menu_button_rects():
    panel = pygame.Rect(380, 42, 520, 636)
    return tuple(
        pygame.Rect(panel.x + 68, panel.y + 168 + index * 58, 384, 50)
        for index in range(len(MENU_OPTIONS))
    )


def new_game_confirmation_button_rects():
    panel = pygame.Rect(220, 190, 840, 340)
    return (
        pygame.Rect(panel.x + 145, panel.y + 238, 230, 56),
        pygame.Rect(panel.x + 465, panel.y + 238, 230, 56),
    )


def pause_menu_button_rects():
    panel = pygame.Rect(420, 146, 440, 428)
    return tuple(
        pygame.Rect(panel.x + 50, panel.y + 112 + index * 78, 340, 62)
        for index in range(len(PAUSE_OPTIONS))
    )


def results_button_rects():
    panel = pygame.Rect(84, 38, settings.WINDOW_WIDTH - 168, 644)
    return (
        pygame.Rect(panel.x + 260, panel.y + 526, 240, 56),
        pygame.Rect(panel.x + 612, panel.y + 526, 280, 56),
    )


def settings_button_rects():
    panel = pygame.Rect(250, 30, 780, 660)
    return tuple(
        pygame.Rect(
            panel.x + 36,
            panel.y + 74 + index * 60,
            panel.width - 72,
            52,
        )
        for index in range(len(SETTINGS_OPTIONS))
    )


def settings_slider_rects():
    """Return tracks for the four audio volume controls."""
    return tuple(
        pygame.Rect(rect.right - 278, rect.centery - 6, 168, 12)
        for rect in settings_button_rects()[:4]
    )


def _draw_wrapped_controls(screen, font, text, center, bottom, max_width):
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

    line_height = font.get_linesize()
    for index, line in enumerate(lines):
        label = font.render(line, True, settings.HUD_TEXT_COLOR)
        screen.blit(
            label,
            label.get_rect(
                midbottom=(
                    center,
                    bottom - (len(lines) - index - 1) * line_height,
                )
            ),
        )


def controls_action_rects():
    panel = pygame.Rect(200, 20, 880, 680)
    return tuple(
        pygame.Rect(panel.x + 42, panel.y + 70 + index * 40, panel.width - 84, 36)
        for index in range(len(CONTROL_ACTIONS))
    )


def controls_button_rects():
    panel = pygame.Rect(200, 20, 880, 680)
    return (
        pygame.Rect(panel.x + 190, panel.bottom - 68, 220, 48),
        pygame.Rect(panel.x + 470, panel.bottom - 68, 220, 48),
    )


def mobile_controls_option_rects():
    panel = pygame.Rect(200, 40, 880, 640)
    return tuple(
        pygame.Rect(panel.x + 42, panel.y + 88 + index * 68, panel.width - 84, 54)
        for index in range(len(MOBILE_CONTROLS_OPTIONS))
    )


def mobile_controls_layout_button_rects():
    panel = pygame.Rect(200, 20, 880, 680)
    return (
        pygame.Rect(panel.x + 200, panel.bottom - 88, 200, 48),
        pygame.Rect(panel.x + 480, panel.bottom - 88, 200, 48),
    )


def _draw_panel(screen, rect):
    pygame.draw.rect(
        screen,
        (94, 70, 44),
        rect.move(5, 5),
        border_radius=8,
    )
    pygame.draw.rect(screen, settings.HUD_PANEL_BORDER_COLOR, rect, border_radius=6)
    pygame.draw.rect(
        screen,
        settings.HUD_PANEL_COLOR,
        rect.inflate(-6, -6),
        border_radius=4,
    )
    pygame.draw.rect(
        screen,
        (225, 198, 146),
        rect.inflate(-14, -14),
        1,
        border_radius=3,
    )
    for corner in (
        (rect.x + 12, rect.y + 12),
        (rect.right - 12, rect.y + 12),
        (rect.x + 12, rect.bottom - 12),
        (rect.right - 12, rect.bottom - 12),
    ):
        pygame.draw.circle(screen, (186, 141, 69), corner, 3)
        pygame.draw.circle(screen, (242, 211, 129), (corner[0] - 1, corner[1] - 1), 1)


def draw_beachcomber_logo(screen, center_x, top_y, title_font, elapsed=0.0):
    """Draw a layered coastal crest and driftwood title banner."""
    crest_center = (center_x, top_y + 24)
    pygame.draw.circle(screen, (236, 173, 76), crest_center, 26)
    pygame.draw.circle(screen, (255, 224, 138), crest_center, 20)
    for ray_index in range(8):
        angle = ray_index * (math.pi / 4) + elapsed * 0.25
        inner = (
            round(crest_center[0] + math.cos(angle) * 22),
            round(crest_center[1] + math.sin(angle) * 22),
        )
        outer = (
            round(crest_center[0] + math.cos(angle) * 31),
            round(crest_center[1] + math.sin(angle) * 31),
        )
        pygame.draw.line(screen, (236, 173, 76), inner, outer, 2)

    needle_angle = math.sin(elapsed * 1.4) * 0.18 - math.pi / 2
    tip = (
        round(crest_center[0] + math.cos(needle_angle) * 14),
        round(crest_center[1] + math.sin(needle_angle) * 14),
    )
    pygame.draw.line(screen, (147, 74, 53), crest_center, tip, 3)
    pygame.draw.circle(screen, (95, 65, 42), crest_center, 4)

    banner = pygame.Rect(center_x - 196, top_y + 26, 392, 60)
    pygame.draw.rect(screen, (88, 59, 36), banner.move(3, 4), border_radius=8)
    pygame.draw.rect(screen, (120, 81, 47), banner, border_radius=7)
    pygame.draw.rect(screen, (168, 121, 74), banner.inflate(-6, -6), border_radius=5)
    pygame.draw.line(
        screen,
        (194, 146, 94),
        (banner.x + 12, banner.y + 8),
        (banner.right - 12, banner.y + 8),
        2,
    )
    for rivet_x in (banner.x + 14, banner.right - 14):
        for rivet_y in (banner.y + 14, banner.bottom - 14):
            pygame.draw.circle(screen, (234, 194, 96), (rivet_x, rivet_y), 3)

    wave_y = banner.bottom - 5
    for step in range(banner.x + 18, banner.right - 18, 22):
        bob = round(math.sin(elapsed * 3.0 + step * 0.08) * 1.5)
        pygame.draw.arc(
            screen,
            (111, 190, 182),
            (step, wave_y + bob - 4, 20, 8),
            0,
            math.pi,
            2,
        )

    shadow = title_font.render("BEACHCOMBER", True, (68, 43, 27))
    title = title_font.render("BEACHCOMBER", True, (255, 243, 209))
    screen.blit(shadow, shadow.get_rect(center=(banner.centerx + 2, banner.centery + 1)))
    screen.blit(title, title.get_rect(center=(banner.centerx, banner.centery - 1)))


def draw_intro_screen(screen, font, small_font, title_font, elapsed, duration):
    """Draw the animated coastal startup/loading screen."""
    width, height = screen.get_size()
    progress = max(0.0, min(1.0, elapsed / max(0.1, duration)))
    fade_out = 1.0
    if progress > 0.82:
        fade_out = max(0.0, 1.0 - (progress - 0.82) / 0.18)

    sky_bands = (
        (0, 0.25, (20, 44, 62)),
        (0.25, 0.5, (32, 72, 92)),
        (0.5, 0.72, (61, 118, 128)),
        (0.72, 1.0, (190, 152, 108)),
    )
    for start_ratio, end_ratio, color in sky_bands:
        top = round(height * start_ratio)
        bottom = round(height * end_ratio)
        pygame.draw.rect(screen, color, (0, top, width, max(1, bottom - top)))

    for star_index in range(18):
        sx = (star_index * 173 + 57) % width
        sy = (star_index * 97 + 29) % round(height * 0.48)
        twinkle = 1 + round((math.sin(elapsed * 3.5 + star_index) + 1) * 0.5)
        pygame.draw.circle(screen, (255, 242, 205), (sx, sy), twinkle)

    horizon_y = round(height * 0.66)
    pygame.draw.rect(screen, (38, 109, 130), (0, horizon_y, width, height - horizon_y))
    for wave_row in range(3):
        base_y = horizon_y + 18 + wave_row * 34
        wave_color = (56 + wave_row * 18, 136 + wave_row * 16, 152 + wave_row * 10)
        points = [(0, height)]
        for x in range(0, width + 32, 32):
            y = base_y + round(
                math.sin(x * 0.015 + elapsed * (1.8 + wave_row * 0.4) + wave_row) * 7
            )
            points.append((x, y))
        points.append((width, height))
        pygame.draw.polygon(screen, wave_color, points)

    draw_beachcomber_logo(screen, width // 2, round(height * 0.28), title_font, elapsed)

    tagline = font.render(
        "The Island That Swallowed Its Past",
        True,
        (255, 240, 205),
    )
    screen.blit(tagline, tagline.get_rect(center=(width // 2, round(height * 0.47))))

    bar_rect = pygame.Rect(width // 2 - 190, round(height * 0.55), 380, 18)
    pygame.draw.rect(screen, (62, 46, 33), bar_rect, border_radius=9)
    pygame.draw.rect(screen, (255, 242, 207), bar_rect.inflate(-4, -4), border_radius=7)
    fill_width = max(8, round((bar_rect.width - 8) * progress))
    pygame.draw.rect(
        screen,
        (76, 166, 154),
        (bar_rect.x + 4, bar_rect.y + 4, fill_width, bar_rect.height - 8),
        border_radius=5,
    )

    stages = (
        "Charting the shoreline...",
        "Listening to the tide...",
        "Packing your metal detector...",
    )
    stage_label = stages[min(len(stages) - 1, int(progress * len(stages)))]
    status = small_font.render(stage_label, True, (255, 242, 207))
    screen.blit(status, status.get_rect(center=(width // 2, bar_rect.bottom + 24)))

    skip = small_font.render("Press any key or click to continue", True, (226, 218, 194))
    screen.blit(skip, skip.get_rect(center=(width // 2, height - 34)))

    if fade_out < 1.0:
        fade = get_overlay_surface((width, height))
        fade.fill((20, 44, 62, round(255 * (1.0 - fade_out))))
        screen.blit(fade, (0, 0))


def _draw_options(
    screen,
    font,
    options,
    selected_index,
    rects,
    mouse_position=None,
    pressed_position=None,
):
    for index, (option, rect) in enumerate(zip(options, rects)):
        draw_button(
            screen,
            font,
            rect,
            option,
            mouse_position,
            pressed_position,
            index == selected_index,
        )


def draw_main_menu(
    screen,
    font,
    small_font,
    title_font,
    selected_index,
    coins,
    discovered_count,
    total_items,
    mouse_position=None,
    pressed_position=None,
    elapsed=0.0,
):
    """Draw the title screen and the available top-level destinations."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((22, 46, 56, 68))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(380, 42, 520, 636)
    _draw_panel(screen, panel)

    draw_beachcomber_logo(screen, panel.centerx, panel.y + 18, title_font, elapsed)
    subtitle = small_font.render(
        "Search the shore. Uncover the island's past.",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        subtitle,
        subtitle.get_rect(midtop=(panel.centerx, panel.y + 124)),
    )

    _draw_options(
        screen,
        font,
        MENU_OPTIONS,
        selected_index,
        main_menu_button_rects(),
        mouse_position,
        pressed_position,
    )

    badge_y = panel.y + 530
    for badge_x, label in (
        (panel.centerx - 175, f"Coins: {coins}"),
        (panel.centerx + 15, f"Collection: {discovered_count}/{total_items}"),
    ):
        badge = pygame.Rect(badge_x, badge_y, 160, 32)
        pygame.draw.rect(screen, (238, 217, 170), badge, border_radius=6)
        pygame.draw.rect(screen, settings.HUD_PANEL_BORDER_COLOR, badge, 1, border_radius=6)
        text = small_font.render(label, True, settings.HUD_TEXT_COLOR)
        screen.blit(text, text.get_rect(center=badge.center))

    controls = small_font.render(
        "UP / DOWN: Select    ENTER: Choose",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        controls,
        controls.get_rect(midbottom=(panel.centerx, panel.bottom - 16)),
    )


def draw_new_game_confirmation(
    screen,
    font,
    small_font,
    title_font,
    selected_index,
    mouse_position=None,
    pressed_position=None,
):
    """Draw the irreversible new-adventure confirmation over the menu."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((20, 32, 38, 190))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(220, 190, 840, 340)
    _draw_panel(screen, panel)
    title = title_font.render("START A NEW ADVENTURE?", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 42)))

    for index, line in enumerate(NEW_GAME_CONFIRMATION_LINES):
        text = small_font.render(line, True, settings.HUD_TEXT_COLOR)
        screen.blit(
            text,
            text.get_rect(center=(panel.centerx, panel.y + 142 + index * 30)),
        )

    _draw_options(
        screen,
        font,
        NEW_GAME_CONFIRMATION_OPTIONS,
        selected_index,
        new_game_confirmation_button_rects(),
        mouse_position,
        pressed_position,
    )


def draw_pause_menu(
    screen,
    font,
    small_font,
    title_font,
    selected_index,
    mouse_position=None,
    pressed_position=None,
    key_bindings=None,
):
    """Draw Resume, Main Menu, and Quit over a paused game."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(420, 146, 440, 428)
    _draw_panel(screen, panel)
    title = title_font.render("PAUSED", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 34)))

    _draw_options(
        screen,
        font,
        PAUSE_OPTIONS,
        selected_index,
        pause_menu_button_rects(),
        mouse_position,
        pressed_position,
    )

    pause_key = display_action_binding(Action.PAUSE, key_bindings)
    resume_keys = "ESC" if pause_key == "ESC" else f"ESC / {pause_key}"
    _draw_wrapped_controls(
        screen,
        small_font,
        f"UP / DOWN: Select    ENTER: Choose    {resume_keys}: Resume",
        panel.centerx,
        panel.bottom - 18,
        panel.width - 32,
    )


def draw_results_screen(
    screen,
    font,
    small_font,
    title_font,
    session,
    selected_index,
    mouse_position=None,
    pressed_position=None,
    key_bindings=None,
):
    """Draw the completed session summary and its next-step choices."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(84, 38, settings.WINDOW_WIDTH - 168, 644)
    _draw_panel(screen, panel)
    title_label = (
        "CAUGHT IN THE DARK"
        if session.end_reason == "caught"
        else "SESSION RESULTS"
    )
    title = title_font.render(title_label, True, settings.HUD_TEXT_COLOR)
    screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 12)))

    summary_rect = pygame.Rect(panel.x + 28, panel.y + 62, panel.width - 56, 180)
    _draw_panel(screen, summary_rect)
    rarest = session.rarest_treasure
    if rarest is None:
        rarest_text = "Rarest treasure: None found"
    else:
        rarest_text = (
            f"Rarest treasure: {rarest.name} ({rarest.rarity})"
        )

    summary_lines = (
        f"Days survived: {session.days_survived}",
        f"Treasures collected: {session.treasures_collected}",
        f"Coins earned this session: {session.coins_earned}",
        rarest_text,
        (
            "Caught by the night monster; you returned safely."
            if session.end_reason == "caught"
            else (
                f"Survived until morning: +{session.survival_bonus} coins"
                if session.survival_bonus
                else "Survive until morning next time for a coin bonus."
            )
        ),
    )
    for index, line in enumerate(summary_lines):
        text = font.render(line, True, settings.HUD_TEXT_COLOR)
        screen.blit(text, (summary_rect.x + 22, summary_rect.y + 10 + index * 34))

    entries_rect = pygame.Rect(
        panel.x + 28,
        panel.y + 248,
        panel.width - 56,
        278,
    )
    _draw_panel(screen, entries_rect)
    heading = font.render(
        f"New collection entries: {len(session.newly_discovered_entries)}",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(heading, (entries_rect.x + 22, entries_rect.y + 12))

    entries = session.newly_discovered_entries
    if not entries:
        empty_text = small_font.render(
            "No new entries were added to your collection this session.",
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(empty_text, (entries_rect.x + 22, entries_rect.y + 58))
    else:
        for index, definition in enumerate(entries):
            column = index // 12
            row = index % 12
            x = entries_rect.x + 22 + column * 510
            y = entries_rect.y + 48 + row * 19
            entry_text = small_font.render(
                f"{definition.index:02d}. {definition.name}",
                True,
                settings.RARITY_COLORS[definition.rarity],
            )
            screen.blit(entry_text, (x, y))

    _draw_options(
        screen,
        small_font,
        RESULT_OPTIONS,
        selected_index,
        results_button_rects(),
        mouse_position,
        pressed_position,
    )

    pause_key = display_action_binding(Action.PAUSE, key_bindings)
    exit_keys = "ESC" if pause_key == "ESC" else f"ESC / {pause_key}"
    _draw_wrapped_controls(
        screen,
        small_font,
        f"UP / DOWN: Select    ENTER: Choose    {exit_keys}: Main Menu",
        panel.centerx,
        panel.bottom - 12,
        panel.width - 56,
    )


def draw_settings_menu(
    screen,
    font,
    small_font,
    title_font,
    selected_index,
    effects_enabled,
    mouse_position=None,
    pressed_position=None,
    master_volume=settings.DEFAULT_MASTER_VOLUME,
    sfx_volume=settings.DEFAULT_SFX_VOLUME,
    ambient_volume=settings.DEFAULT_AMBIENT_VOLUME,
    monster_volume=settings.DEFAULT_MONSTER_VOLUME,
    muted=False,
):
    """Draw audio and ambient-effect settings."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(250, 30, 780, 660)
    _draw_panel(screen, panel)
    title = title_font.render("SETTINGS", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 22)))

    labels = (
        "Master Volume",
        "Sound Effects Volume",
        "Ambient Volume",
        "Monster Volume",
        "Mute Audio",
        "Floating Particles",
        "Controls",
        "Mobile Controls",
        "Back",
    )
    values = (
        f"{master_volume:.0%}",
        f"{sfx_volume:.0%}",
        f"{ambient_volume:.0%}",
        f"{monster_volume:.0%}",
        "MUTED" if muted else "ON",
        "ON" if effects_enabled else "OFF",
        "OPEN",
        "OPEN",
        "",
    )
    rows = settings_button_rects()
    sliders = settings_slider_rects()
    slider_values = (
        master_volume,
        sfx_volume,
        ambient_volume,
        monster_volume,
    )
    for index, (label, value, rect) in enumerate(zip(labels, values, rows)):
        draw_button(
            screen,
            font,
            rect,
            None,
            mouse_position,
            pressed_position,
            index == selected_index,
        )
        label_surface = font.render(label, True, settings.HUD_TEXT_COLOR)
        screen.blit(
            label_surface,
            label_surface.get_rect(midleft=(rect.x + 18, rect.centery)),
        )
        if index < len(sliders):
            track = sliders[index]
            pygame.draw.rect(
                screen,
                settings.HUD_METER_BACKGROUND_COLOR,
                track,
                border_radius=6,
            )
            fill_width = round((track.width - 8) * slider_values[index])
            if fill_width > 0:
                pygame.draw.rect(
                    screen,
                    settings.RARITY_COLORS["Uncommon"],
                    pygame.Rect(
                        track.x + 4,
                        track.y + 4,
                        fill_width,
                        track.height - 8,
                    ),
                    border_radius=4,
                )
            handle_x = track.x + 4 + fill_width
            pygame.draw.circle(
                screen,
                settings.HUD_PANEL_COLOR,
                (handle_x, track.centery),
                9,
            )
            pygame.draw.circle(
                screen,
                settings.HUD_PANEL_BORDER_COLOR,
                (handle_x, track.centery),
                9,
                2,
            )

        value_surface = small_font.render(
            value,
            True,
            settings.HUD_TEXT_COLOR,
        )
        value_surface_rect = value_surface.get_rect(
            midright=(rect.right - 14, rect.centery)
        )
        screen.blit(value_surface, value_surface_rect)


def draw_controls_menu(
    screen,
    font,
    small_font,
    title_font,
    selected_index,
    key_bindings,
    capturing_action=None,
    mouse_position=None,
    pressed_position=None,
    message="",
):
    """Draw the keyboard binding list and default/back actions."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(200, 20, 880, 680)
    _draw_panel(screen, panel)
    title = title_font.render("KEYBOARD CONTROLS", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 16)))

    for index, (action, rect) in enumerate(
        zip(CONTROL_ACTIONS, controls_action_rects())
    ):
        draw_button(
            screen,
            small_font,
            rect,
            None,
            mouse_position,
            pressed_position,
            index == selected_index,
        )
        label = small_font.render(
            CONTROL_ACTION_LABELS[action],
            True,
            settings.HUD_TEXT_COLOR,
        )
        screen.blit(label, label.get_rect(midleft=(rect.x + 14, rect.centery)))
        key_text = (
            "PRESS A KEY..."
            if capturing_action == action
            else " / ".join(
                display_key_name(key) for key in key_bindings[action]
            )
        )
        key_surface = small_font.render(
            key_text,
            True,
            settings.CONDITION_COLORS["Unusable"]
            if capturing_action == action
            else settings.HUD_TEXT_COLOR,
        )
        screen.blit(
            key_surface,
            key_surface.get_rect(midright=(rect.right - 14, rect.centery)),
        )

    button_labels = ("Restore Defaults", "Back")
    for index, (label, rect) in enumerate(
        zip(button_labels, controls_button_rects())
    ):
        button_index = len(CONTROL_ACTIONS) + index
        draw_button(
            screen,
            small_font,
            rect,
            label,
            mouse_position,
            pressed_position,
            selected_index == button_index,
        )

    help_text = message or "Choose an action and press Enter. Escape cancels rebinding."
    help_surface = small_font.render(help_text, True, settings.HUD_TEXT_COLOR)
    screen.blit(
        help_surface,
        help_surface.get_rect(midbottom=(panel.centerx, panel.bottom - 12)),
    )

    hint = small_font.render(
        "UP / DOWN: Select    LEFT / RIGHT: Adjust    ENTER: Choose    ESC: Back",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        hint,
        hint.get_rect(midbottom=(panel.centerx, panel.bottom - 20)),
    )


def draw_mobile_controls_menu(
    screen,
    font,
    small_font,
    title_font,
    selected_index,
    control_settings,
    mouse_position=None,
    pressed_position=None,
    message="",
):
    """Draw size, opacity, layout editing, and reset options."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(200, 40, 880, 640)
    _draw_panel(screen, panel)
    title = title_font.render("MOBILE CONTROLS", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 18)))

    values = (
        control_settings["joystick_size"].title(),
        control_settings["button_size"].title(),
        f'{control_settings["opacity"]}%',
        "OPEN",
        "RESTORE",
        "",
    )
    for index, (label, value, rect) in enumerate(
        zip(MOBILE_CONTROLS_OPTIONS, values, mobile_controls_option_rects())
    ):
        draw_button(
            screen,
            small_font,
            rect,
            None,
            mouse_position,
            pressed_position,
            index == selected_index,
        )
        label_surface = font.render(label, True, settings.HUD_TEXT_COLOR)
        screen.blit(label_surface, label_surface.get_rect(midleft=(rect.x + 16, rect.centery)))
        value_surface = small_font.render(value, True, settings.HUD_TEXT_COLOR)
        screen.blit(
            value_surface,
            value_surface.get_rect(midright=(rect.right - 16, rect.centery)),
        )

    help_text = message or (
        "Click or LEFT / RIGHT: Change    ENTER: Choose    ESC: Back"
    )
    help_surface = small_font.render(help_text, True, settings.HUD_TEXT_COLOR)
    screen.blit(
        help_surface,
        help_surface.get_rect(midbottom=(panel.centerx, panel.bottom - 38)),
    )
    instruction = small_font.render(
        "Sizes and opacity save immediately. Layout edits save when finished.",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        instruction,
        instruction.get_rect(midbottom=(panel.centerx, panel.bottom - 14)),
    )


def draw_mobile_controls_layout_editor(
    screen,
    font,
    small_font,
    title_font,
    mouse_position=None,
    pressed_position=None,
):
    """Draw layout editor instructions and save/cancel buttons."""
    overlay = get_overlay_surface(screen.get_size())
    overlay.fill((35, 69, 76, 205))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(200, 20, 880, 680)
    _draw_panel(screen, panel)
    title = title_font.render(
        "EDIT MOBILE CONTROL LAYOUT",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 16)))
    instructions = (
        "Drag the joystick and buttons. They stay within the screen "
        "and cannot overlap."
    )
    instruction_surface = small_font.render(
        instructions,
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        instruction_surface,
        instruction_surface.get_rect(
            center=(panel.centerx, panel.y + 86)
        ),
    )

    for label, rect in zip(
        ("Done", "Cancel"),
        mobile_controls_layout_button_rects(),
    ):
        draw_button(
            screen,
            small_font,
            rect,
            label,
            mouse_position,
            pressed_position,
            False,
        )
    hint = small_font.render(
        "ENTER / DONE: Save    ESC / CANCEL: Discard",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        hint,
        hint.get_rect(midbottom=(panel.centerx, panel.bottom - 14)),
    )
