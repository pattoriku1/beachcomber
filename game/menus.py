"""Main menu, pause menu, and end-of-session screens."""

import pygame

from game import settings
from game.ui import draw_button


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
    "Back",
)


def main_menu_button_rects():
    panel = pygame.Rect(370, 48, 540, 624)
    return tuple(
        pygame.Rect(panel.x + 68, panel.y + 136 + index * 62, 404, 54)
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


def _draw_panel(screen, rect):
    pygame.draw.rect(
        screen,
        settings.HUD_PANEL_SHADOW_COLOR,
        rect.move(4, 4),
    )
    pygame.draw.rect(screen, settings.HUD_PANEL_BORDER_COLOR, rect)
    pygame.draw.rect(screen, settings.HUD_PANEL_COLOR, rect.inflate(-6, -6))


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
):
    """Draw the title screen and the available top-level destinations."""
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    overlay.fill((35, 69, 76, 115))
    screen.blit(overlay, (0, 0))

    panel = pygame.Rect(370, 48, 540, 624)
    _draw_panel(screen, panel)

    title = title_font.render("BEACHCOMBER", True, settings.HUD_TEXT_COLOR)
    screen.blit(title, title.get_rect(midtop=(panel.centerx, panel.y + 38)))
    subtitle = small_font.render(
        "Explore the beach to find the village shops",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        subtitle,
        subtitle.get_rect(midtop=(panel.centerx, panel.y + 94)),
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

    progress = small_font.render(
        f"Coins: {coins}     Collection: {discovered_count}/{total_items}",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(progress, progress.get_rect(midtop=(panel.centerx, panel.y + 524)))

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
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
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
):
    """Draw Resume, Main Menu, and Quit over a paused game."""
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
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

    controls = small_font.render(
        "UP / DOWN: Select    ENTER: Choose    ESC: Resume",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        controls,
        controls.get_rect(midbottom=(panel.centerx, panel.bottom - 18)),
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
):
    """Draw the completed session summary and its next-step choices."""
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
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

    controls = small_font.render(
        "UP / DOWN: Select    ENTER: Choose    ESC: Main Menu",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        controls,
        controls.get_rect(midbottom=(panel.centerx, panel.bottom - 12)),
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
    overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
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
        "Back",
    )
    values = (
        f"{master_volume:.0%}",
        f"{sfx_volume:.0%}",
        f"{ambient_volume:.0%}",
        f"{monster_volume:.0%}",
        "MUTED" if muted else "ON",
        "ON" if effects_enabled else "OFF",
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

    hint = small_font.render(
        "UP / DOWN: Select    LEFT / RIGHT: Adjust    ENTER: Choose    ESC: Back",
        True,
        settings.HUD_TEXT_COLOR,
    )
    screen.blit(
        hint,
        hint.get_rect(midbottom=(panel.centerx, panel.bottom - 20)),
    )
