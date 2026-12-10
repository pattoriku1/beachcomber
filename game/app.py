"""Application setup and main loop for Beachcomber."""

import math

import pygame

from game import settings
from game.audio import AudioManager
from game.bonfire import BonfireSystem
from game.camera import Camera
from game.collection import CollectionBook
from game.core_progression import CoreProgression
from game.collision_debug import draw_collision_debug
from game.customization import (
    COSMETIC_CATEGORIES,
    COSMETICS_BY_CATEGORY,
    CosmeticWardrobe,
)
from game.detector_indicator import draw_proximity_indicator
from game.day_night import DayNightCycle
from game.effects import EnvironmentEffects
from game.house import (
    HouseProgress,
    SLEEP_FADE_SECONDS,
    SLEEP_OPTIONS,
    draw_house_prompt,
    sleep_button_rects,
)
from game.input_manager import (
    Action,
    BindingCaptureStatus,
    CONTROL_ACTIONS,
    InputManager,
    display_action_binding,
    display_key_name,
)
from game.mobile_controls import (
    MOBILE_CONTROL_OPACITY_LEVELS,
    MOBILE_CONTROL_SIZE_OPTIONS,
    MobileControls,
    default_mobile_control_settings,
    is_mobile_controls_test_mode,
    should_enable_mobile_controls,
)
from game.hud import (
    collection_close_button_rect,
    collection_entry_rects,
    draw_collection_index,
    draw_customization,
    draw_dialogue_box,
    draw_game_hud,
    draw_minimap,
    draw_expanded_map,
    draw_mission_tracker,
    draw_story_journal,
    draw_shop,
    draw_treasure_exchange,
    exchange_close_button_rect,
    exchange_sell_all_button_rect,
    exchange_sell_button_rects,
    STORY_JOURNAL_TABS,
    story_journal_close_button_rect,
    story_journal_tab_rects,
    shop_buy_button_rect,
    shop_close_button_rect,
    shop_lens_button_rect,
    shop_repair_button_rect,
    shop_supply_item_rects,
    shop_upgrade_rects,
    wardrobe_action_button_rects,
    wardrobe_category_rects,
    wardrobe_close_button_rect,
    wardrobe_item_rects,
)
from game.locations import HIDDEN_LOCATIONS, STARTING_STORY_ARTIFACTS
from game.menus import (
    MENU_OPTIONS,
    NEW_GAME_CONFIRMATION_OPTIONS,
    PAUSE_OPTIONS,
    RESULT_OPTIONS,
    SETTINGS_OPTIONS,
    MOBILE_CONTROLS_OPTIONS,
    CONTROL_ACTION_LABELS,
    controls_action_rects,
    controls_button_rects,
    draw_mobile_controls_layout_editor,
    draw_mobile_controls_menu,
    draw_main_menu,
    draw_controls_menu,
    draw_intro_screen,
    draw_new_game_confirmation,
    draw_pause_menu,
    draw_results_screen,
    draw_settings_menu,
    main_menu_button_rects,
    mobile_controls_layout_button_rects,
    mobile_controls_option_rects,
    new_game_confirmation_button_rects,
    pause_menu_button_rects,
    results_button_rects,
    settings_button_rects,
    settings_slider_rects,
)
from game.narrative import (
    DialogueSession,
    NEW_GAME_OPENING_PAGES,
    STORY_EPILOGUE_PAGES,
    npc_dialogue_for,
)
from game.npcs import (
    ShopkeeperManager,
    StoryNPCManager,
    marketplace_services_available,
)
from game.night_monster import NightMonster
from game.player import Player
from game.preferences import GamePreferences
from game.sand_snake import SandSnake
from game.session import GameSession
from game.story import StoryJournal
from game.treasure import (
    ANCIENT_COMPASS_INDEX,
    CarriedTreasure,
    EXPEDITION_KEY_INDEX,
    SPECIAL_ARTIFACTS,
    TREASURE_CATALOG,
    WATCH_TREASURE_INDEX,
    TreasureField,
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
    UpgradeManager,
)
from game.ui import (
    button_at,
    clear_game_font_cache,
    draw_beach_cursor,
    get_game_font,
)
from game.wildlife import BeachWildlife
from game.world import BeachWorld


def run():
    """Initialize Pygame and run the application until the window closes."""
    pygame.init()
    screen = pygame.display.set_mode(
        (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT)
    )
    sleep_fade_surface = pygame.Surface(
        (settings.WINDOW_WIDTH, settings.WINDOW_HEIGHT),
        pygame.SRCALPHA,
    )
    pygame.mouse.set_visible(False)
    pygame.display.set_caption(settings.WINDOW_TITLE)
    clock = pygame.time.Clock()
    font = get_game_font(28)
    small_font = get_game_font(23)
    title_font = get_game_font(42, bold=True)
    collection = CollectionBook()
    core_progression = CoreProgression()
    house_progress = HouseProgress()
    story_journal = StoryJournal()
    for artifact in SPECIAL_ARTIFACTS:
        if (
            story_journal.has_found_artifact(artifact.index)
            and collection.quantity(artifact.index) == 0
        ):
            collection.record(
                CarriedTreasure(artifact, "Working", 0)
            )
    progression = UpgradeManager()
    if not progression.collection_discoveries_synced:
        if progression.carried_treasures:
            collection.record_many(progression.carried_treasures)
        progression.mark_collection_discoveries_synced()
    wardrobe = CosmeticWardrobe()
    spawn_player = Player()
    world = BeachWorld(spawn_player.rect)
    house = world.player_house
    bonfire_system = BonfireSystem(world)
    shopkeepers = ShopkeeperManager(world.market_locations)
    story_npcs = StoryNPCManager()
    wildlife = BeachWildlife(
        world.bounds,
        world.solid_rects,
        world.river,
        world.shoreline,
    )
    day_night = DayNightCycle(start_hour=house_progress.start_hour)
    world.update_tide(day_night.hour)
    night_monster = NightMonster(world.bounds, world.solid_rects)
    sand_snake = SandSnake(world.bounds, world.solid_rects)
    world_actors = wildlife.actors
    preferences = GamePreferences()
    audio = AudioManager(preferences)
    camera = Camera()
    effects = EnvironmentEffects(
        settings.WORLD_WIDTH,
        settings.WORLD_HEIGHT,
        shoreline=world.shoreline,
    )
    player = None
    treasures = None
    session = None
    app_state = "menu"
    overlay_return_state = "menu"
    selected_menu_index = 0
    selected_new_game_confirmation_index = 0
    selected_sleep_option_index = 0
    selected_pause_index = 0
    selected_results_index = 0
    selected_settings_index = 0
    selected_controls_index = 0
    selected_mobile_controls_index = 0
    controls_message = ""
    mobile_controls_message = ""
    settings_return_state = "menu"
    particles_enabled = True
    message = ""
    message_color = settings.HUD_TEXT_COLOR
    message_timer = 0
    story_notification = ""
    story_notification_timer = 0
    story_notification_queue = []
    selected_item_index = 1
    selected_story_journal_tab = "STORY"
    selected_upgrade_index = 0
    selected_cosmetic_category_index = 0
    selected_cosmetic_item_index = 0
    shop_message = ""
    shop_message_color = settings.HUD_TEXT_COLOR
    flashlight_active = False
    flashlight_save_elapsed = 0.0
    customization_message = ""
    customization_message_color = settings.HUD_TEXT_COLOR
    dig_progress = 0
    dig_attempted = False
    elapsed = 0
    core_save_elapsed = 0.0
    intro_duration = 2.6
    intro_elapsed = 0.0
    mouse_position = None
    mouse_down_position = None
    click_feedback_position = None
    click_feedback_until = 0
    collision_debug = False
    expanded_map = False
    minimap_visible = True
    explored_map_cells = set()
    active_dialogue = None
    defeat_animation_timer = 0.0
    defeating_monster = None
    sleep_transition_phase = None
    sleep_transition_elapsed = 0.0
    house_transition_phase = None
    house_transition_elapsed = 0.0
    house_transition_entering = False
    house_door_locked = False
    footprint_timer = 0.0
    footprint_side = 1
    dig_particle_timer = 0.0
    running = True
    input_manager = InputManager(preferences.key_bindings)
    mobile_controls_test_mode = is_mobile_controls_test_mode()
    mobile_controls = MobileControls(
        screen.get_size(),
        enabled=should_enable_mobile_controls(),
        testing_mode=mobile_controls_test_mode,
        control_settings=preferences.mobile_control_settings,
    )
    input_manager.set_touch_handler(
        mobile_controls.process_event,
        mobile_controls.reset,
    )

    def sync_mobile_controls():
        controls_active = (
            app_state in ("playing", "house")
            and not expanded_map
        )
        if mobile_controls.set_active(controls_active):
            input_manager.clear_touch_states()

    def begin_session():
        nonlocal player, treasures, session, app_state, flashlight_active
        nonlocal flashlight_save_elapsed
        nonlocal message, message_timer, dig_progress, dig_attempted
        nonlocal active_dialogue, defeat_animation_timer, defeating_monster
        nonlocal house_door_locked
        night_monster.dismiss()
        sand_snake.dismiss()
        house.reset_session()
        house_door_locked = False
        flashlight_active = False
        flashlight_save_elapsed = 0.0
        bonfire_system.reset()
        player = Player()
        treasures = TreasureField(
            settings.TREASURE_COUNT,
            player.rect,
            world.bounds,
            world.treasure_obstacles,
        )
        add_story_artifacts(STARTING_STORY_ARTIFACTS)
        for location in HIDDEN_LOCATIONS:
            if location.id in story_journal.discovered_location_ids:
                add_story_artifacts(location.reward_artifacts)
        session = GameSession()
        app_state = "playing"
        camera.initialized = False
        camera.follow(player.rect, 0, world.bounds)
        message = ""
        message_timer = 0
        dig_progress = 0
        dig_attempted = False
        active_dialogue = None
        defeat_animation_timer = 0.0
        defeating_monster = None

    def return_to_main_menu():
        nonlocal player, treasures, session, app_state
        nonlocal message, message_timer, dig_progress, dig_attempted
        nonlocal active_dialogue, defeat_animation_timer, defeating_monster
        nonlocal house_door_locked
        night_monster.dismiss()
        sand_snake.dismiss()
        house.reset_session()
        house_door_locked = False
        bonfire_system.reset()
        player = None
        treasures = None
        session = None
        app_state = "menu"
        camera.offset.update(0, 0)
        camera.initialized = True
        message = ""
        message_timer = 0
        dig_progress = 0
        dig_attempted = False
        active_dialogue = None
        defeat_animation_timer = 0.0
        defeating_monster = None

    def record_dawn_progress(days_crossed):
        nonlocal message, message_color, message_timer
        if days_crossed <= 0 or session is None:
            return
        session.record_survived_days(days_crossed)
        bonus = settings.NIGHT_SURVIVAL_BONUS * days_crossed
        progression.add_coins(bonus)
        session.record_survival_bonus(bonus)
        message = (
            f"Day {session.days_survived} survived! "
            f"+{bonus} coins."
        )
        message_color = settings.RARITY_COLORS["Uncommon"]
        message_timer = 4.0
        house_progress.save_time(day_night.total_game_seconds)

    def activate_sleep_option(index):
        nonlocal app_state, selected_sleep_option_index
        nonlocal sleep_transition_phase, sleep_transition_elapsed
        selected_sleep_option_index = index
        if SLEEP_OPTIONS[index] == "Cancel":
            app_state = "house"
            return
        if not day_night.is_night:
            app_state = "house"
            return
        night_monster.dismiss()
        sand_snake.dismiss()
        sleep_transition_phase = "out"
        sleep_transition_elapsed = 0.0
        app_state = "sleep_transition"

    def activate_new_game_confirmation(index):
        nonlocal app_state, selected_new_game_confirmation_index
        nonlocal active_dialogue, message, message_color, message_timer
        nonlocal house_door_locked
        selected_new_game_confirmation_index = index
        if NEW_GAME_CONFIRMATION_OPTIONS[index] == "Cancel":
            app_state = "menu"
            return

        collection.reset()
        core_progression.reset()
        progression.reset()
        wardrobe.reset()
        story_journal.reset()
        house_progress.reset()
        day_night.reset(settings.IN_GAME_START_HOUR)
        synchronize_location_access()
        begin_session()
        house.enter(
            player,
            return_position=house.exterior_doorstep_spawn,
            spawn_position=house.STARTING_BED_SPAWN,
        )
        house_door_locked = True
        app_state = "house"
        active_dialogue = DialogueSession(
            "Storm-washed note",
            NEW_GAME_OPENING_PAGES,
        )
        message = "NEW OBJECTIVE: Reach the beach and search with the detector"
        message_color = settings.RARITY_COLORS["Uncommon"]
        message_timer = 8.0

    def begin_house_transition(entering):
        nonlocal app_state, house_transition_phase
        nonlocal house_transition_elapsed, house_transition_entering
        nonlocal house_door_locked, dig_progress, dig_attempted
        if app_state not in ("playing", "house"):
            return
        night_monster.dismiss()
        sand_snake.dismiss()
        if bonfire_system.placement_mode:
            bonfire_system.cancel_placement()
        dig_progress = 0
        dig_attempted = False
        house_transition_entering = entering
        house_transition_phase = "out"
        house_transition_elapsed = 0.0
        house_door_locked = True
        app_state = "house_transition"

    def begin_defeat_animation(monster):
        nonlocal app_state, defeat_animation_timer, defeating_monster
        defeating_monster = monster
        monster.start_eating()
        defeat_animation_timer = monster.EATING_SECONDS
        if monster is sand_snake:
            night_monster.dismiss()
        else:
            sand_snake.dismiss()
        bonfire_system.reset()
        app_state = "defeat_animation"

    def close_overlay():
        nonlocal app_state, dig_progress, dig_attempted
        app_state = overlay_return_state
        dig_progress = 0
        dig_attempted = False

    def nearby_market_location():
        if player is None:
            return None
        return world.nearby_market_location(player.collision_rect)

    def nearby_story_npc():
        if player is None:
            return None
        return story_npcs.nearby_npc(
            player.collision_rect,
            story_journal.unlocked_location_ids,
        )

    def mystery_environment_zone():
        if (
            player is None
            or house.inside
            or app_state != "playing"
            or not day_night.is_night
        ):
            return None
        if player.collision_rect.centery < settings.BEACH_ZONE_BOTTOM:
            return "shore"
        ruins = world.hidden_locations["overgrown_ruins"]
        if (
            ruins.id in story_journal.unlocked_location_ids
            and pygame.Rect(*ruins.bounds).colliderect(
                player.collision_rect
            )
        ):
            return "ruins"
        return None

    def advance_dialogue():
        nonlocal active_dialogue
        if active_dialogue is not None and not active_dialogue.advance():
            active_dialogue = None

    def bonfire_placement_position():
        directions = {
            "up": (0, -64),
            "down": (0, 64),
            "left": (-64, 0),
            "right": (64, 0),
        }
        offset = directions.get(player.animation.pose.direction, (0, 64))
        return (
            player.collision_rect.centerx + offset[0],
            player.collision_rect.centery + offset[1],
        )

    def nearby_shopkeeper():
        location = nearby_market_location()
        if location is None:
            return None
        return shopkeepers.for_location(location.key)

    def open_market_location(location):
        nonlocal app_state, overlay_return_state
        nonlocal shop_message, customization_message
        nonlocal dig_progress, dig_attempted
        nonlocal message, message_color, message_timer
        if not marketplace_services_available(day_night.phase):
            message = "The marketplace is closed until sunrise."
            message_color = settings.CONDITION_COLORS["Unusable"]
            message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
            return
        overlay_return_state = "playing"
        dig_progress = 0
        dig_attempted = False
        if location.key == "exchange":
            app_state = "exchange"
            shop_message = ""
        elif location.key == "supply":
            app_state = "shop"
            shop_message = ""
        elif location.key == "upgrade":
            app_state = "upgrade_shop"
            shop_message = ""
        else:
            message = "The wardrobe is inside your cottage, beside the closet."
            message_color = settings.HUD_TEXT_COLOR
            message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION

    def deny_market_transaction():
        nonlocal shop_message, shop_message_color
        if marketplace_services_available(day_night.phase):
            return False
        shop_message = "The marketplace is closed until sunrise."
        shop_message_color = settings.CONDITION_COLORS["Unusable"]
        return True

    def sell_one_treasure(item_index, condition):
        nonlocal shop_message, shop_message_color
        if deny_market_transaction():
            return
        sold_item = progression.sell_one_treasure(item_index, condition)
        if sold_item is None:
            shop_message = "That item is no longer in your backpack."
            shop_message_color = settings.HUD_TEXT_COLOR
            return

        if session is not None:
            session.record_sale(sold_item.coin_value, ())
        shop_message = (
            f"Sold {sold_item.definition.name} for "
            f"{sold_item.coin_value} coins."
        )
        shop_message_color = settings.CONDITION_COLORS["Brand New"]

    def sell_all_treasures():
        nonlocal shop_message, shop_message_color
        if deny_market_transaction():
            return
        item_count = len(progression.carried_treasures)
        if item_count == 0:
            shop_message = "Your backpack is empty."
            shop_message_color = settings.HUD_TEXT_COLOR
            return

        sale_total = progression.sell_backpack()
        if session is not None:
            session.record_sale(sale_total, ())

        shop_message = (
            f"Sold {item_count} treasure(s) for "
            f"{sale_total} coins!"
        )
        shop_message_color = settings.CONDITION_COLORS["Brand New"]

    def activate_menu_option(index):
        nonlocal app_state, overlay_return_state, selected_menu_index
        nonlocal selected_new_game_confirmation_index
        nonlocal selected_settings_index, settings_return_state
        nonlocal running
        selected_menu_index = index
        choice = MENU_OPTIONS[index]
        if choice == "Continue":
            begin_session()
        elif choice == "New Game":
            selected_new_game_confirmation_index = 0
            app_state = "new_game_confirmation"
        elif choice == "Collection":
            overlay_return_state = "menu"
            app_state = "collection"
        elif choice == "Story Journal":
            overlay_return_state = "menu"
            app_state = "story"
        elif choice == "Settings":
            settings_return_state = "menu"
            selected_settings_index = 0
            app_state = "settings"
        elif choice == "Quit":
            running = False

    def activate_pause_option(index):
        nonlocal app_state, running
        choice = PAUSE_OPTIONS[index]
        if choice == "Resume":
            app_state = "house" if house.inside else "playing"
        elif choice == "Main Menu":
            return_to_main_menu()
        elif choice == "Quit":
            running = False

    def activate_results_option(index):
        nonlocal app_state
        if RESULT_OPTIONS[index] == "Play Again":
            begin_session()
        else:
            return_to_main_menu()

    def purchase_upgrade():
        nonlocal shop_message, shop_message_color
        if deny_market_transaction():
            return
        upgrade_keys = tuple(UPGRADE_CATALOG)
        key = upgrade_keys[selected_upgrade_index]
        next_level = progression.next_upgrade(key)
        if next_level is None:
            shop_message = "This upgrade is already at max level."
            shop_message_color = settings.CONDITION_COLORS["Broken"]
        elif progression.purchase(key):
            upgrade_name = UPGRADE_CATALOG[key].name
            shop_message = (
                f"{upgrade_name} upgraded to level {next_level.level}!"
            )
            shop_message_color = settings.CONDITION_COLORS["Brand New"]
        else:
            shop_message = "Not enough coins for that upgrade."
            shop_message_color = settings.CONDITION_COLORS["Unusable"]

    def repair_shovel():
        nonlocal shop_message, shop_message_color
        if deny_market_transaction():
            return
        if not progression.owns_equipment("shovel"):
            shop_message = "Collect the starter shovel before repairing it."
            shop_message_color = settings.CONDITION_COLORS["Unusable"]
        elif progression.shovel_repair_cost == 0:
            shop_message = "Your shovel is already in good condition."
            shop_message_color = settings.HUD_TEXT_COLOR
        elif progression.repair_shovel():
            shop_message = f"Shovel repaired to {progression.max_shovel_durability} uses."
            shop_message_color = settings.CONDITION_COLORS["Brand New"]
        else:
            shop_message = f"Repair costs {progression.shovel_repair_cost} coins."
            shop_message_color = settings.CONDITION_COLORS["Unusable"]

    def repair_detector():
        nonlocal shop_message, shop_message_color
        if deny_market_transaction():
            return
        if not progression.owns_equipment("detector"):
            shop_message = "Collect the starter detector before repairing it."
            shop_message_color = settings.CONDITION_COLORS["Unusable"]
        elif progression.detector_repair_cost == 0:
            shop_message = "Your detector is already in good condition."
            shop_message_color = settings.HUD_TEXT_COLOR
        elif progression.repair_detector():
            shop_message = "Detector repaired to 25 scans."
            shop_message_color = settings.CONDITION_COLORS["Brand New"]
        else:
            shop_message = (
                f"Detector repair costs {progression.detector_repair_cost} coins."
            )
            shop_message_color = settings.CONDITION_COLORS["Unusable"]

    def repair_selected_equipment():
        if selected_upgrade_index == tuple(UPGRADE_CATALOG).index("detector"):
            repair_detector()
        else:
            repair_shovel()

    def purchase_material(material):
        nonlocal shop_message, shop_message_color
        if deny_market_transaction():
            return
        price = MATERIAL_PRICES[material]
        if progression.purchase_material(material, price):
            label = "plank" if material == "planks" else "metal scrap"
            shop_message = f"Bought 1 {label}."
            shop_message_color = settings.CONDITION_COLORS["Brand New"]
        else:
            shop_message = f"You need {price} coins for that material."
            shop_message_color = settings.CONDITION_COLORS["Unusable"]

    def purchase_supply_item(item_key):
        nonlocal shop_message, shop_message_color
        if deny_market_transaction():
            return
        purchase_actions = {
            "planks": lambda: progression.purchase_material(
                "planks", MATERIAL_PRICES["planks"]
            ),
            "metal_scraps": lambda: progression.purchase_material(
                "metal_scraps", MATERIAL_PRICES["metal_scraps"]
            ),
            "flashlight": progression.purchase_flashlight,
            "battery_pack": progression.purchase_battery_pack,
            "repair_kit": lambda: progression.purchase_field_repair_kit(
                "detector"
                if selected_upgrade_index
                == tuple(UPGRADE_CATALOG).index("detector")
                else "shovel"
            ),
            "dry_bag": progression.purchase_dry_bag,
        }
        if item_key not in purchase_actions:
            raise KeyError(item_key)
        purchased = purchase_actions[item_key]()
        if purchased:
            item_labels = {
                "planks": "Plank purchased.",
                "metal_scraps": "Metal scrap purchased.",
                "flashlight": "Flashlight purchased and charged.",
                "battery_pack": "Battery pack installed.",
                "repair_kit": "Field repair kit restored the selected tool.",
                "dry_bag": "Dry bag added two backpack slots.",
            }
            shop_message = item_labels[item_key]
            shop_message_color = settings.CONDITION_COLORS["Brand New"]
        else:
            shop_message = "That supply is unavailable or you lack the coins."
            shop_message_color = settings.CONDITION_COLORS["Unusable"]

    def purchase_tideglass_lens():
        nonlocal shop_message, shop_message_color
        if deny_market_transaction():
            return
        if progression.detector_lens:
            shop_message = "The Tideglass Lens is already installed."
            shop_message_color = settings.HUD_TEXT_COLOR
        elif progression.levels["detector"] < len(
            UPGRADE_CATALOG["detector"].levels
        ):
            shop_message = "Upgrade the Tidefinder to Mk. V first."
            shop_message_color = settings.CONDITION_COLORS["Unusable"]
        elif progression.purchase_tideglass_lens():
            shop_message = "Tideglass Lens installed. Signals now point to finds."
            shop_message_color = settings.CONDITION_COLORS["Brand New"]
        else:
            shop_message = f"The Tideglass Lens costs {TIDEGLASS_LENS_PRICE} coins."
            shop_message_color = settings.CONDITION_COLORS["Unusable"]

    def equip_selected_cosmetic():
        nonlocal customization_message, customization_message_color
        category = COSMETIC_CATEGORIES[selected_cosmetic_category_index][0]
        selected_cosmetic = COSMETICS_BY_CATEGORY[category][
            selected_cosmetic_item_index
        ]
        result = wardrobe.purchase_or_equip(
            selected_cosmetic.item_id,
            progression,
        )
        if result == "purchased":
            customization_message = (
                f"Purchased and equipped {selected_cosmetic.name}."
            )
            customization_message_color = settings.CONDITION_COLORS["Brand New"]
        elif result == "equipped":
            customization_message = f"Equipped {selected_cosmetic.name}."
            customization_message_color = settings.CONDITION_COLORS["Working"]
        elif result == "already_equipped":
            customization_message = (
                f"{selected_cosmetic.name} is already equipped."
            )
            customization_message_color = settings.HUD_TEXT_COLOR
        else:
            customization_message = "Not enough coins for that cosmetic."
            customization_message_color = settings.CONDITION_COLORS["Unusable"]

    def change_settings_slider(index, screen_x, persist):
        track = settings_slider_rects()[index]
        ratio = max(0.0, min(1.0, (screen_x - track.left) / track.width))
        preference_names = (
            "master_volume",
            "sfx_volume",
            "ambient_volume",
            "monster_volume",
        )
        setattr(preferences, preference_names[index], round(ratio, 2))
        audio.apply_preferences(preferences)

        if persist:
            preferences.save()

    def adjust_settings_slider(index, direction):
        preference_names = (
            "master_volume",
            "sfx_volume",
            "ambient_volume",
            "monster_volume",
        )
        preference_name = preference_names[index]
        current_value = getattr(preferences, preference_name)
        updated_value = max(
            0.0,
            min(1.0, current_value + 0.05 * direction),
        )
        setattr(preferences, preference_name, round(updated_value, 2))
        audio.apply_preferences(preferences)
        preferences.save()

    def activate_settings_option(index):
        nonlocal app_state, particles_enabled, selected_controls_index
        nonlocal controls_message, selected_mobile_controls_index
        nonlocal mobile_controls_message
        if index == 4:
            preferences.muted = not preferences.muted
            audio.apply_preferences(preferences)
            preferences.save()
        elif index == 5:
            particles_enabled = not particles_enabled
        elif index == 6:
            selected_controls_index = 0
            controls_message = (
                "Saved keyboard bindings were invalid; defaults are active."
                if preferences.key_bindings_invalid
                else ""
            )
            app_state = "controls"
        elif index == 7:
            selected_mobile_controls_index = 0
            mobile_controls_message = (
                "Invalid saved mobile settings; defaults are active."
                if preferences.mobile_control_settings_invalid
                else ""
            )
            app_state = "mobile_controls"
        elif index == 8:
            app_state = settings_return_state

    def persist_mobile_control_settings():
        preferences.set_mobile_control_settings(
            mobile_controls.get_settings()
        )
        preferences.save()

    def update_mobile_control_option(index, direction):
        nonlocal mobile_controls_message
        control_settings = mobile_controls.get_settings()
        if index == 0:
            option_values = MOBILE_CONTROL_SIZE_OPTIONS
            setting_name = "joystick_size"
        elif index == 1:
            option_values = MOBILE_CONTROL_SIZE_OPTIONS
            setting_name = "button_size"
        elif index == 2:
            option_values = MOBILE_CONTROL_OPACITY_LEVELS
            setting_name = "opacity"
        else:
            return

        current_index = option_values.index(control_settings[setting_name])
        control_settings[setting_name] = option_values[
            (current_index + direction) % len(option_values)
        ]
        mobile_controls.configure(control_settings)
        persist_mobile_control_settings()
        mobile_controls_message = ""

    def restore_mobile_control_layout():
        nonlocal mobile_controls_message
        preferences.restore_default_mobile_control_layout()
        mobile_controls.configure(preferences.mobile_control_settings)
        mobile_controls_message = (
            "Default mobile-control sizes and layout restored."
        )

    def begin_mobile_layout_edit():
        nonlocal app_state
        input_manager.clear()
        mobile_controls.begin_layout_edit()
        app_state = "mobile_controls_layout"

    def finish_mobile_layout_edit(save_layout):
        nonlocal app_state, mobile_controls_message
        if save_layout:
            preferences.set_mobile_control_settings(
                mobile_controls.finish_layout_edit()
            )
            preferences.save()
            mobile_controls_message = "Mobile-control layout saved."
        else:
            mobile_controls.cancel_layout_edit()
            mobile_controls_message = "Layout edits discarded."
        input_manager.clear()
        app_state = "mobile_controls"

    def activate_mobile_controls_option(index):
        nonlocal app_state
        if index < 3:
            update_mobile_control_option(index, 1)
        elif index == 3:
            begin_mobile_layout_edit()
        elif index == 4:
            restore_mobile_control_layout()
        elif index == 5:
            app_state = "settings"

    def begin_binding_capture(action):
        nonlocal controls_message
        input_manager.begin_binding_capture(action)
        controls_message = (
            f"Press a key for {CONTROL_ACTION_LABELS[action]}. "
            "Escape cancels."
        )

    def restore_keyboard_bindings():
        nonlocal controls_message
        input_manager.reset_bindings()
        preferences.restore_default_key_bindings()
        preferences.save()
        controls_message = "Default keyboard bindings restored."

    def clicked_button_index(rectangles, position):
        index = button_at(rectangles, position)
        if index is None or mouse_down_position is None:
            return None
        if not rectangles[index].collidepoint(mouse_down_position):
            return None
        return index

    def synchronize_location_access():
        world.set_unlocked_locations(story_journal.unlocked_location_ids)
        world.set_sealed_door_opened(story_journal.sealed_door_opened)
        night_monster.solid_rects = world.solid_rects
        sand_snake.solid_rects = world.solid_rects

    def add_story_artifacts(artifact_spawns):
        if treasures is None:
            return
        for spawn in artifact_spawns:
            if story_journal.has_found_artifact(spawn.treasure_index):
                continue
            treasures.add_fixed_treasure(
                spawn.treasure_index,
                spawn.position,
                world.solid_rects,
            )

    synchronize_location_access()

    def click_started_and_ended(rect, position):
        return (
            mouse_down_position is not None
            and rect.collidepoint(mouse_down_position)
            and rect.collidepoint(position)
        )

    while running:
        delta_time = clock.tick(settings.FPS) / 1000
        elapsed += delta_time
        if player is not None and not house.inside:
            cell_x = max(0, min(15, int(player.collision_rect.centerx / 160)))
            cell_y = max(0, min(15, int(player.collision_rect.centery / 160)))
            for y_offset in (-1, 0, 1):
                for x_offset in (-1, 0, 1):
                    explored_map_cells.add((cell_x + x_offset, cell_y + y_offset))

        detector_active = False
        digging_active = False
        player_moving = False
        house_transition_request = None
        sand_snake_moving = False
        sand_snake_warning = False
        sand_snake_position = None
        shadow_monster_position = None
        player_world_position = None
        if app_state == "menu" and intro_elapsed < intro_duration:
            intro_elapsed += delta_time
        if player is None:
            camera.offset.update(
                580 + (math.sin(elapsed * 0.14) + 1) * 160,
                390,
            )
            camera.initialized = True
        effects.update(delta_time)
        world.update_footprints(delta_time)
        house.update(delta_time)
        if active_dialogue is not None:
            active_dialogue.update(delta_time)

        if app_state in ("playing", "house"):
            dawn_crossed = False
            if active_dialogue is None:
                dawn_crossed = day_night.advance(delta_time)
                bonfire_system.update(delta_time)
            if app_state == "playing" and player is not None:
                nearby_fire = bonfire_system.nearby_bonfire(
                    player.collision_rect
                )
                if nearby_fire is not None and nearby_fire.burning:
                    core_progression.heal(2.0 * delta_time)
                    core_progression.restore_energy(4.0 * delta_time)
                    core_save_elapsed += delta_time
                    if core_save_elapsed >= 5.0:
                        core_progression.save()
                        core_save_elapsed = 0.0
            if dawn_crossed:
                record_dawn_progress(day_night.dawns_crossed_last_advance)
        world.update_tide(day_night.hour)
        if app_state != "house_transition":
            wildlife.update(delta_time * day_night.wildlife_activity)

        input_manager.begin_frame()
        sync_mobile_controls()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                continue
            if app_state == "mobile_controls_layout":
                if event.type == pygame.WINDOWFOCUSLOST:
                    mobile_controls.cancel_layout_edit()
                    input_manager.clear()
                    expanded_map = False
                    app_state = "mobile_controls"
                    continue
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        finish_mobile_layout_edit(False)
                    elif event.key in (
                        pygame.K_RETURN,
                        pygame.K_KP_ENTER,
                        pygame.K_SPACE,
                    ):
                        finish_mobile_layout_edit(True)
                    continue
                if event.type == pygame.FINGERDOWN:
                    position = (
                        round(event.x * settings.WINDOW_WIDTH),
                        round(event.y * settings.WINDOW_HEIGHT),
                    )
                    button_index = button_at(
                        mobile_controls_layout_button_rects(),
                        position,
                    )
                    if button_index == 0:
                        finish_mobile_layout_edit(True)
                        continue
                    if button_index == 1:
                        finish_mobile_layout_edit(False)
                        continue
                if mobile_controls.process_layout_event(event):
                    continue
                if event.type in (
                    pygame.FINGERDOWN,
                    pygame.FINGERMOTION,
                    pygame.FINGERUP,
                ):
                    continue
            mouse_event_consumed, touch_event = (
                mobile_controls.process_mouse_event(event)
            )
            if mouse_event_consumed:
                if touch_event is None:
                    continue
                event = touch_event
            input_event = input_manager.process_event(event)
            if event.type == pygame.WINDOWFOCUSLOST:
                expanded_map = False
                continue
            if input_event.binding_capture_status is not None:
                if (
                    input_event.binding_capture_status
                    == BindingCaptureStatus.ASSIGNED
                ):
                    action = input_event.binding_action
                    preferences.set_key_bindings(input_manager.key_bindings)
                    preferences.save()
                    controls_message = (
                        f"{CONTROL_ACTION_LABELS[action]} set to "
                        f"{display_key_name(input_manager.binding_for(action)[0])}."
                    )
                elif (
                    input_event.binding_capture_status
                    == BindingCaptureStatus.CANCELLED
                ):
                    controls_message = "Rebinding cancelled."
                elif (
                    input_event.binding_capture_status
                    == BindingCaptureStatus.REJECTED
                ):
                    controls_message = input_event.binding_message
                continue
            pressed_actions = input_event.pressed_actions
            if Action.OPEN_MAP in pressed_actions:
                if app_state == "playing":
                    expanded_map = True
                continue
            if Action.OPEN_MAP in input_event.released_actions:
                expanded_map = False
                continue
            if event.type == pygame.MOUSEMOTION:
                mouse_position = event.pos
                if (
                    app_state == "settings"
                    and mouse_down_position is not None
                ):
                    slider_index = button_at(
                        settings_slider_rects(),
                        mouse_down_position,
                    )
                    if slider_index is not None:
                        selected_settings_index = slider_index
                        change_settings_slider(
                            slider_index,
                            event.pos[0],
                            persist=False,
                        )
                continue
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                if app_state == "menu" and intro_elapsed < intro_duration:
                    intro_elapsed = intro_duration
            if event.type == pygame.MOUSEBUTTONDOWN:
                mouse_position = event.pos
                if event.button == 1:
                    mouse_down_position = event.pos
                continue
            if event.type == pygame.MOUSEBUTTONUP:
                mouse_position = event.pos
                if event.button == 1:
                    if active_dialogue is not None:
                        advance_dialogue()
                    elif (
                        app_state == "playing"
                        and bonfire_system.placement_mode
                    ):
                        if bonfire_system.place(bonfire_placement_position()):
                            message = "Bonfire built. Its fire keeps the shadow away."
                            message_color = settings.RARITY_COLORS["Uncommon"]
                        else:
                            message = "That is not a safe place for a bonfire."
                            message_color = settings.CONDITION_COLORS["Unusable"]
                        message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                    elif app_state == "playing":
                        for location in world.market_locations:
                            counter_rect = camera.apply(location.counter_rect)
                            shopkeeper = shopkeepers.for_location(location.key)
                            if shopkeeper is None:
                                continue
                            shopkeeper_rect = camera.apply(shopkeeper.rect)
                            if (
                                click_started_and_ended(counter_rect, event.pos)
                                or click_started_and_ended(
                                    shopkeeper_rect,
                                    event.pos,
                                )
                            ):
                                if world.is_near_market_location(
                                    player.collision_rect,
                                    location,
                                ):
                                    open_market_location(location)
                                else:
                                    message = (
                                        f"Walk up to the {location.name} counter "
                                        "to interact."
                                    )
                                    message_color = settings.HUD_TEXT_COLOR
                                    message_timer = (
                                        settings.TREASURE_FOUND_MESSAGE_DURATION
                                    )
                                break
                    elif app_state == "menu":
                        clicked_index = clicked_button_index(
                            main_menu_button_rects(),
                            event.pos,
                        )
                        if clicked_index is not None:
                            activate_menu_option(clicked_index)
                    elif app_state == "new_game_confirmation":
                        clicked_index = clicked_button_index(
                            new_game_confirmation_button_rects(),
                            event.pos,
                        )
                        if clicked_index is not None:
                            activate_new_game_confirmation(clicked_index)
                    elif app_state == "sleep_confirmation":
                        clicked_index = clicked_button_index(
                            sleep_button_rects(),
                            event.pos,
                        )
                        if clicked_index is not None:
                            activate_sleep_option(clicked_index)
                    elif app_state == "paused":
                        clicked_index = clicked_button_index(
                            pause_menu_button_rects(),
                            event.pos,
                        )
                        if clicked_index is not None:
                            selected_pause_index = clicked_index
                            activate_pause_option(clicked_index)
                    elif app_state == "results":
                        clicked_index = clicked_button_index(
                            results_button_rects(),
                            event.pos,
                        )
                        if clicked_index is not None:
                            selected_results_index = clicked_index
                            activate_results_option(clicked_index)
                    elif app_state == "settings":
                        slider_index = (
                            button_at(
                                settings_slider_rects(),
                                mouse_down_position,
                            )
                            if mouse_down_position is not None
                            else None
                        )
                        if slider_index is not None:
                            selected_settings_index = slider_index
                            change_settings_slider(
                                slider_index,
                                event.pos[0],
                                persist=True,
                            )
                        else:
                            clicked_index = clicked_button_index(
                                settings_button_rects(),
                                event.pos,
                            )
                            if clicked_index is not None:
                                selected_settings_index = clicked_index
                                if clicked_index < 4:
                                    track = settings_slider_rects()[
                                        clicked_index
                                    ]
                                    if track.collidepoint(event.pos):
                                        change_settings_slider(
                                            clicked_index,
                                            event.pos[0],
                                            persist=True,
                                        )
                                else:
                                    activate_settings_option(clicked_index)
                    elif app_state == "controls":
                        clicked_index = clicked_button_index(
                            controls_action_rects(),
                            event.pos,
                        )
                        if clicked_index is not None:
                            selected_controls_index = clicked_index
                            begin_binding_capture(
                                CONTROL_ACTIONS[clicked_index]
                            )
                        else:
                            clicked_index = clicked_button_index(
                                controls_button_rects(),
                                event.pos,
                            )
                            if clicked_index == 0:
                                restore_keyboard_bindings()
                            elif clicked_index == 1:
                                app_state = "settings"
                    elif app_state == "mobile_controls":
                        clicked_index = clicked_button_index(
                            mobile_controls_option_rects(),
                            event.pos,
                        )
                        if clicked_index is not None:
                            selected_mobile_controls_index = clicked_index
                            activate_mobile_controls_option(clicked_index)
                    elif app_state == "mobile_controls_layout":
                        clicked_index = clicked_button_index(
                            mobile_controls_layout_button_rects(),
                            event.pos,
                        )
                        if clicked_index == 0:
                            finish_mobile_layout_edit(True)
                        elif clicked_index == 1:
                            finish_mobile_layout_edit(False)
                    elif app_state == "collection":
                        if click_started_and_ended(
                            collection_close_button_rect(),
                            event.pos,
                        ):
                            close_overlay()
                        else:
                            clicked_index = clicked_button_index(
                                collection_entry_rects(),
                                event.pos,
                            )
                            if clicked_index is not None:
                                selected_item_index = clicked_index + 1
                    elif app_state == "story":
                        if click_started_and_ended(
                            story_journal_close_button_rect(),
                            event.pos,
                        ):
                            close_overlay()
                        else:
                            clicked_index = clicked_button_index(
                                story_journal_tab_rects(),
                                event.pos,
                            )
                            if clicked_index is not None:
                                selected_story_journal_tab = (
                                    STORY_JOURNAL_TABS[clicked_index]
                                )
                    elif app_state == "exchange":
                        if click_started_and_ended(
                            exchange_close_button_rect(),
                            event.pos,
                        ):
                            close_overlay()
                        elif click_started_and_ended(
                            exchange_sell_all_button_rect(),
                            event.pos,
                        ):
                            sell_all_treasures()
                        else:
                            clicked_index = clicked_button_index(
                                exchange_sell_button_rects(
                                    len(progression.inventory_stacks)
                                ),
                                event.pos,
                            )
                            if clicked_index is not None:
                                stack = progression.inventory_stacks[clicked_index]
                                sell_one_treasure(
                                    stack.definition.index,
                                    stack.condition,
                                )
                    elif app_state in ("shop", "upgrade_shop"):
                        if click_started_and_ended(
                            shop_close_button_rect(),
                            event.pos,
                        ):
                            close_overlay()
                        elif app_state == "shop":
                            clicked_index = clicked_button_index(
                                shop_supply_item_rects(),
                                event.pos,
                            )
                            if clicked_index is not None:
                                purchase_supply_item(
                                    SUPPLY_ITEM_KEYS[clicked_index]
                                )
                        elif click_started_and_ended(
                            shop_buy_button_rect(),
                            event.pos,
                        ):
                            purchase_upgrade()
                        elif click_started_and_ended(
                            shop_repair_button_rect(),
                            event.pos,
                        ):
                            repair_selected_equipment()
                        elif click_started_and_ended(
                            shop_lens_button_rect(),
                            event.pos,
                        ):
                            purchase_tideglass_lens()
                        else:
                            clicked_index = clicked_button_index(
                                shop_upgrade_rects(),
                                event.pos,
                            )
                            if clicked_index is not None:
                                selected_upgrade_index = clicked_index
                    elif app_state == "wardrobe":
                        if click_started_and_ended(
                            wardrobe_close_button_rect(),
                            event.pos,
                        ):
                            close_overlay()
                        else:
                            clicked_index = clicked_button_index(
                                wardrobe_category_rects(),
                                event.pos,
                            )
                            if clicked_index is not None:
                                selected_cosmetic_category_index = clicked_index
                                selected_cosmetic_item_index = 0
                            else:
                                clicked_index = clicked_button_index(
                                    wardrobe_item_rects(
                                        selected_cosmetic_category_index
                                    ),
                                    event.pos,
                                )
                                if clicked_index is not None:
                                    selected_cosmetic_item_index = clicked_index
                                else:
                                    action_index = clicked_button_index(
                                        wardrobe_action_button_rects(),
                                        event.pos,
                                    )
                                    if action_index == 0:
                                        equip_selected_cosmetic()
                                    elif action_index == 1:
                                        category = COSMETIC_CATEGORIES[
                                            selected_cosmetic_category_index
                                        ][0]
                                        wardrobe.unequip(category)
                                        customization_message = (
                                            "Reset to the free starting look."
                                        )
                                        customization_message_color = (
                                            settings.HUD_TEXT_COLOR
                                        )
                if event.button == 1:
                    click_feedback_position = event.pos
                    click_feedback_until = pygame.time.get_ticks() + 140
                    mouse_down_position = None
                continue
            if event.type != pygame.KEYDOWN:
                if (
                    event.type == pygame.FINGERDOWN
                    and app_state in ("playing", "house")
                    and not expanded_map
                    and pressed_actions.intersection(
                        (Action.INTERACT, Action.DIG)
                    )
                ):
                    event = pygame.event.Event(
                        pygame.KEYDOWN,
                        key=None,
                    )
                else:
                    continue

            cancel_pressed = (
                event.key == pygame.K_ESCAPE
                or Action.PAUSE in pressed_actions
            )
            if active_dialogue is not None:
                if cancel_pressed:
                    active_dialogue = None
                elif (
                    Action.INTERACT in pressed_actions
                    or Action.DIG in pressed_actions
                    or event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                ):
                    advance_dialogue()
                continue

            if Action.TOGGLE_DEBUG in pressed_actions:
                collision_debug = not collision_debug
            elif Action.TOGGLE_MINIMAP in pressed_actions:
                minimap_visible = not minimap_visible
            elif app_state == "menu":
                if event.key == pygame.K_UP:
                    selected_menu_index = (
                        selected_menu_index - 1
                    ) % len(MENU_OPTIONS)
                elif event.key == pygame.K_DOWN:
                    selected_menu_index = (
                        selected_menu_index + 1
                    ) % len(MENU_OPTIONS)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    activate_menu_option(selected_menu_index)
            elif app_state == "new_game_confirmation":
                if cancel_pressed:
                    activate_new_game_confirmation(1)
                elif event.key == pygame.K_UP:
                    selected_new_game_confirmation_index = (
                        selected_new_game_confirmation_index - 1
                    ) % len(NEW_GAME_CONFIRMATION_OPTIONS)
                elif event.key == pygame.K_DOWN:
                    selected_new_game_confirmation_index = (
                        selected_new_game_confirmation_index + 1
                    ) % len(NEW_GAME_CONFIRMATION_OPTIONS)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    activate_new_game_confirmation(
                        selected_new_game_confirmation_index
                    )
            elif app_state == "sleep_confirmation":
                if cancel_pressed:
                    activate_sleep_option(1)
                elif event.key == pygame.K_UP:
                    selected_sleep_option_index = (
                        selected_sleep_option_index - 1
                    ) % len(SLEEP_OPTIONS)
                elif event.key in (
                    pygame.K_RETURN,
                    pygame.K_KP_ENTER,
                ):
                    activate_sleep_option(selected_sleep_option_index)
                elif event.key == pygame.K_SPACE:
                    activate_sleep_option(selected_sleep_option_index)
            elif app_state == "house":
                if cancel_pressed:
                    app_state = "paused"
                    selected_pause_index = 0
                elif Action.INTERACT in pressed_actions:
                    if (
                        progression.starter_kit_available
                        and house.near_starter_kit(player.collision_rect)
                    ):
                        progression.collect_starter_kit()
                        message = (
                            "Starter kit collected: Metal Detector and Shovel."
                        )
                        message_color = settings.CONDITION_COLORS["Brand New"]
                        message_timer = (
                            settings.TREASURE_FOUND_MESSAGE_DURATION
                        )
                    elif house.near_workbench(player.collision_rect):
                        if progression.craft_shovel():
                            message = "Crafted a shovel at the workbench."
                            message_color = settings.CONDITION_COLORS["Brand New"]
                        elif (
                            progression.owns_equipment("shovel")
                            and progression.shovel_durability > 0
                        ):
                            message = "Your shovel is ready to use."
                            message_color = settings.HUD_TEXT_COLOR
                        else:
                            message = (
                                "Workbench recipe: 1 plank + 3 metal scraps. "
                                f"You have {progression.materials['planks']} planks "
                                f"and {progression.materials['metal_scraps']} scraps."
                            )
                            message_color = settings.CONDITION_COLORS["Unusable"]
                        message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                    elif house.near_closet(player.collision_rect):
                        overlay_return_state = "house"
                        app_state = "wardrobe"
                        customization_message = ""
                    elif house.near_bed(player.collision_rect):
                        if day_night.is_night:
                            selected_sleep_option_index = 0
                            app_state = "sleep_confirmation"
                        else:
                            message = "You can only sleep after nightfall."
                            message_color = settings.HUD_TEXT_COLOR
                            message_timer = (
                                settings.TREASURE_FOUND_MESSAGE_DURATION
                            )
            elif app_state == "playing":
                if cancel_pressed:
                    if bonfire_system.placement_mode:
                        bonfire_system.cancel_placement()
                    else:
                        app_state = "paused"
                        selected_pause_index = 0
                        dig_progress = 0
                        dig_attempted = False
                elif Action.OPEN_BONFIRE in pressed_actions:
                    if bonfire_system.placement_mode:
                        bonfire_system.cancel_placement()
                        message = "Bonfire placement cancelled."
                    elif bonfire_system.begin_placement():
                        message = (
                            "Move to a clear outdoor spot, then press ENTER "
                            "or click to place."
                        )
                    elif bonfire_system.driftwood < bonfire_system.BUILD_COST:
                        message = (
                            f"Gather {bonfire_system.BUILD_COST} driftwood "
                            "to build a bonfire."
                        )
                    else:
                        message = "You cannot build any more bonfires this run."
                    message_color = settings.HUD_TEXT_COLOR
                    message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if bonfire_system.placement_mode:
                        if bonfire_system.place(bonfire_placement_position()):
                            message = "Bonfire built. Its fire keeps the shadow away."
                            message_color = settings.RARITY_COLORS["Uncommon"]
                        else:
                            message = "That is not a safe place for a bonfire."
                            message_color = settings.CONDITION_COLORS["Unusable"]
                        message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                elif Action.OPEN_INVENTORY in pressed_actions:
                    overlay_return_state = "playing"
                    app_state = "collection"
                elif Action.OPEN_JOURNAL in pressed_actions:
                    overlay_return_state = "playing"
                    app_state = "story"
                elif Action.INTERACT in pressed_actions:
                    interaction_message = bonfire_system.interact(
                        player.collision_rect
                    )
                    if interaction_message is not None:
                        message = interaction_message
                        message_color = settings.HUD_TEXT_COLOR
                        message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                    else:
                        record = world.nearby_historical_record(
                            player.collision_rect
                        )
                        npc = nearby_story_npc()
                        if record is not None:
                            if story_journal.discover_record(
                                record.id,
                                session.days_survived + 1,
                            ):
                                story_notification_queue.append(
                                    record.notification
                                )
                            active_dialogue = DialogueSession(
                                f"Record: {record.title}",
                                (record.text,),
                            )
                            dig_progress = 0
                            dig_attempted = False
                        elif world.near_sealed_door(player.collision_rect):
                            if story_journal.open_sealed_door():
                                synchronize_location_access()
                                audio.play_discovery()
                                effects.spawn_discovery_burst(
                                    player.collision_rect.center
                                )
                                story_notification_queue.append(
                                    "The Expedition Key turns—the Sealed Door grinds open!"
                                )
                                message = "The Sealed Passage stands open."
                                message_color = settings.RARITY_COLORS["Legendary"]
                                message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                            dig_progress = 0
                            dig_attempted = False
                        elif npc is not None:
                            active_dialogue = DialogueSession(
                                f"{npc.name} - {npc.role}",
                                npc_dialogue_for(npc.npc_id, story_journal),
                            )
                            dig_progress = 0
                            dig_attempted = False
                        else:
                            clue_location = world.nearby_location_clue(
                                player.collision_rect,
                                story_journal.discovered_location_ids,
                                story_journal.discovered_location_clue_ids,
                            )
                            if clue_location is not None:
                                message = clue_location.clue_message
                                if story_journal.discover_location_clue(
                                    clue_location.id,
                                    session.days_survived + 1,
                                ):
                                    story_notification_queue.append(
                                        f"{clue_location.name} clue added "
                                        "to the Story Journal."
                                    )
                                message_color = settings.RARITY_COLORS["Uncommon"]
                                message_timer = (
                                    settings.TREASURE_FOUND_MESSAGE_DURATION
                                )
                            else:
                                location = nearby_market_location()
                                if location is not None:
                                    open_market_location(location)
                                else:
                                    message = (
                                        "Walk up to a shop counter to interact."
                                    )
                                    message_color = settings.HUD_TEXT_COLOR
                                    message_timer = (
                                        settings.TREASURE_FOUND_MESSAGE_DURATION
                                    )
            elif app_state == "paused":
                if cancel_pressed:
                    app_state = "playing"
                elif event.key in (pygame.K_UP, pygame.K_DOWN):
                    direction = 1 if event.key == pygame.K_DOWN else -1
                    selected_pause_index = (
                        selected_pause_index + direction
                    ) % len(PAUSE_OPTIONS)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    activate_pause_option(selected_pause_index)
            elif app_state == "results":
                if cancel_pressed:
                    return_to_main_menu()
                elif event.key in (pygame.K_UP, pygame.K_DOWN):
                    direction = 1 if event.key == pygame.K_DOWN else -1
                    selected_results_index = (
                        selected_results_index + direction
                    ) % len(RESULT_OPTIONS)
                elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    activate_results_option(selected_results_index)
            elif app_state == "settings":
                if cancel_pressed:
                    app_state = settings_return_state
                elif event.key in (pygame.K_DOWN, pygame.K_UP):
                    direction = 1 if event.key == pygame.K_DOWN else -1
                    selected_settings_index = (
                        selected_settings_index + direction
                    ) % len(SETTINGS_OPTIONS)
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    direction = 1 if event.key == pygame.K_RIGHT else -1
                    if selected_settings_index < 4:
                        adjust_settings_slider(
                            selected_settings_index,
                            direction,
                        )
                elif (
                    event.key
                    in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
                ):
                    activate_settings_option(selected_settings_index)
            elif app_state == "controls":
                if cancel_pressed:
                    app_state = "settings"
                elif event.key in (pygame.K_UP, pygame.K_DOWN):
                    direction = 1 if event.key == pygame.K_DOWN else -1
                    selected_controls_index = (
                        selected_controls_index + direction
                    ) % (len(CONTROL_ACTIONS) + 2)
                elif event.key in (
                    pygame.K_RETURN,
                    pygame.K_KP_ENTER,
                    pygame.K_SPACE,
                ):
                    if selected_controls_index < len(CONTROL_ACTIONS):
                        begin_binding_capture(
                            CONTROL_ACTIONS[selected_controls_index]
                        )
                    elif selected_controls_index == len(CONTROL_ACTIONS):
                        restore_keyboard_bindings()
                    else:
                        app_state = "settings"
            elif app_state == "mobile_controls":
                if cancel_pressed:
                    app_state = "settings"
                elif event.key in (pygame.K_UP, pygame.K_DOWN):
                    direction = 1 if event.key == pygame.K_DOWN else -1
                    selected_mobile_controls_index = (
                        selected_mobile_controls_index + direction
                    ) % len(MOBILE_CONTROLS_OPTIONS)
                elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                    direction = 1 if event.key == pygame.K_RIGHT else -1
                    update_mobile_control_option(
                        selected_mobile_controls_index,
                        direction,
                    )
                elif event.key in (
                    pygame.K_RETURN,
                    pygame.K_KP_ENTER,
                    pygame.K_SPACE,
                ):
                    activate_mobile_controls_option(
                        selected_mobile_controls_index
                    )
            elif app_state == "collection":
                if (
                    Action.OPEN_INVENTORY in pressed_actions
                    or cancel_pressed
                ):
                    close_overlay()
                elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
                    selected_item_index = (
                        selected_item_index % len(TREASURE_CATALOG) + 1
                    )
                elif event.key in (pygame.K_LEFT, pygame.K_UP):
                    selected_item_index = (
                        (selected_item_index - 2) % len(TREASURE_CATALOG) + 1
                    )
            elif app_state == "story":
                if (
                    Action.OPEN_JOURNAL in pressed_actions
                    or cancel_pressed
                ):
                    close_overlay()
                elif event.key in (
                    pygame.K_LEFT,
                    pygame.K_RIGHT,
                    pygame.K_1,
                    pygame.K_2,
                    pygame.K_3,
                    pygame.K_4,
                    pygame.K_5,
                ):
                    if event.key == pygame.K_LEFT:
                        direction = -1
                        tab_index = STORY_JOURNAL_TABS.index(
                            selected_story_journal_tab
                        )
                        selected_story_journal_tab = STORY_JOURNAL_TABS[
                            (tab_index + direction) % len(STORY_JOURNAL_TABS)
                        ]
                    elif event.key == pygame.K_RIGHT:
                        tab_index = STORY_JOURNAL_TABS.index(
                            selected_story_journal_tab
                        )
                        selected_story_journal_tab = STORY_JOURNAL_TABS[
                            (tab_index + 1) % len(STORY_JOURNAL_TABS)
                        ]
                    else:
                        selected_story_journal_tab = STORY_JOURNAL_TABS[
                            event.key - pygame.K_1
                        ]
            elif app_state == "exchange":
                if cancel_pressed:
                    close_overlay()
                elif Action.INTERACT in pressed_actions:
                    sell_all_treasures()
            elif app_state == "wardrobe":
                if event.key == pygame.K_c or cancel_pressed:
                    close_overlay()
                elif event.key in (pygame.K_DOWN, pygame.K_UP):
                    direction = 1 if event.key == pygame.K_DOWN else -1
                    selected_cosmetic_category_index = (
                        selected_cosmetic_category_index + direction
                    ) % len(COSMETIC_CATEGORIES)
                    selected_cosmetic_item_index = 0
                elif event.key in (pygame.K_RIGHT, pygame.K_LEFT):
                    category = COSMETIC_CATEGORIES[
                        selected_cosmetic_category_index
                    ][0]
                    items = COSMETICS_BY_CATEGORY[category]
                    direction = 1 if event.key == pygame.K_RIGHT else -1
                    selected_cosmetic_item_index = (
                        selected_cosmetic_item_index + direction
                    ) % len(items)
                elif event.key == pygame.K_SPACE:
                    equip_selected_cosmetic()
                elif event.key == pygame.K_u:
                    category = COSMETIC_CATEGORIES[
                        selected_cosmetic_category_index
                    ][0]
                    wardrobe.unequip(category)
                    customization_message = (
                        f"Reset "
                        f"{COSMETIC_CATEGORIES[selected_cosmetic_category_index][1]} "
                        "to its free default."
                    )
                    customization_message_color = settings.HUD_TEXT_COLOR
            elif app_state in ("shop", "upgrade_shop"):
                if cancel_pressed:
                    close_overlay()
                elif app_state == "shop" and pygame.K_1 <= event.key <= pygame.K_6:
                    purchase_supply_item(
                        SUPPLY_ITEM_KEYS[event.key - pygame.K_1]
                    )
                elif app_state == "upgrade_shop" and event.key in (
                    pygame.K_DOWN,
                    pygame.K_RIGHT,
                ):
                    selected_upgrade_index = (
                        selected_upgrade_index + 1
                    ) % len(UPGRADE_CATALOG)
                elif app_state == "upgrade_shop" and event.key in (
                    pygame.K_UP,
                    pygame.K_LEFT,
                ):
                    selected_upgrade_index = (
                        selected_upgrade_index - 1
                    ) % len(UPGRADE_CATALOG)
                elif app_state == "upgrade_shop" and event.key == pygame.K_SPACE:
                    purchase_upgrade()
                elif app_state == "upgrade_shop" and event.key == pygame.K_r:
                    repair_selected_equipment()
                elif app_state == "upgrade_shop" and event.key == pygame.K_3:
                    purchase_tideglass_lens()

        sync_mobile_controls()
        if (
            running
            and app_state == "playing"
            and active_dialogue is None
        ):
            movement_input = input_manager.movement_vector()
            dig_input = input_manager.is_held(Action.DIG)
            if input_manager.was_pressed(Action.SCAN):
                if progression.use_detector():
                    message = "Detector scan started. Hold F4 to follow the signal."
                    message_color = settings.CONDITION_COLORS["Brand New"]
                else:
                    message = (
                        "Detector is broken. Repair it at the UPGRADE booth."
                        if progression.owns_equipment("detector")
                        else "Collect the detector from the cottage starter kit."
                    )
                    message_color = settings.CONDITION_COLORS["Unusable"]
                message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
            if input_manager.was_pressed(Action.TOGGLE_FLASHLIGHT):
                if not progression.owns_equipment("flashlight"):
                    message = "Purchase a flashlight at the Supply Shop first."
                    message_color = settings.CONDITION_COLORS["Unusable"]
                elif progression.flashlight_charge <= 0:
                    flashlight_active = False
                    message = "Flashlight battery is empty. Buy a battery pack."
                    message_color = settings.CONDITION_COLORS["Unusable"]
                else:
                    flashlight_active = not flashlight_active
                    message = (
                        "Flashlight on."
                        if flashlight_active
                        else "Flashlight off."
                    )
                    message_color = settings.HUD_TEXT_COLOR
                message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
            detector_ready = (
                progression.owns_equipment("detector")
                and progression.detector_durability > 0
            )
            shovel_ready = (
                progression.owns_equipment("shovel")
                and progression.shovel_durability > 0
            )
            digging = (
                dig_input
                and shovel_ready
                and core_progression.energy > 0
            )
            action = "digging" if digging else "searching"
            detector_active = (
                not dig_input
                and detector_ready
                and input_manager.is_held(Action.SCAN)
            )
            if dig_input and not shovel_ready and not dig_attempted:
                message = (
                    "Your shovel is broken. Repair it at the UPGRADE booth."
                    if progression.owns_equipment("shovel")
                    else "Collect the shovel from the cottage starter kit first."
                )
                message_color = settings.CONDITION_COLORS["Unusable"]
                message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                dig_attempted = True
            elif (
                dig_input
                and shovel_ready
                and core_progression.energy <= 0
                and not dig_attempted
            ):
                message = "You are exhausted. Rest at a bonfire or sleep to recover."
                message_color = settings.CONDITION_COLORS["Unusable"]
                message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                dig_attempted = True
            dig_target = (
                treasures.nearest_treasure(player.collision_rect.center)
                if digging and treasures is not None
                else None
            )
            previous_player_position = player.position.copy()
            previous_player_collision = player.collision_rect.copy()
            collision_padding = math.ceil(
                settings.PLAYER_SPEED * max(0.0, delta_time)
            ) + 2
            player.update(
                movement_input,
                delta_time,
                world.bounds,
                world.collision_candidates(
                    player.collision_rect.inflate(
                        collision_padding * 2,
                        collision_padding * 2,
                    )
                ),
                action,
                dig_target.position if dig_target is not None else None,
            )
            player_moving = player.position != previous_player_position
            if house_door_locked:
                if (
                    player.collision_rect.top
                    >= house.exterior_solid_rect.bottom + 72
                ):
                    house_door_locked = False
            if (
                not house_door_locked
                and house.crossed_entrance(
                    previous_player_collision,
                    player.collision_rect,
                    movement_input,
                    delta_time,
                )
            ):
                house_transition_request = "enter"
            if player_moving:
                footprint_timer += delta_time
                if footprint_timer >= 0.24:
                    footprint_timer = 0.0
                    footprint_side *= -1
                    world.add_footprint(player.collision_rect.midbottom, footprint_side)
            else:
                footprint_timer = 0.16
            camera.follow(player.rect, delta_time, world.bounds)
            for location in HIDDEN_LOCATIONS:
                if (
                    story_journal.is_location_unlocked(location.id)
                    and player.collision_rect.colliderect(
                        world.location_discovery_rect(location.id)
                    )
                    and story_journal.discover_location(
                        location.id,
                        session.days_survived + 1,
                    )
                ):
                    story_notification_queue.append(location.notification)
                    add_story_artifacts(location.reward_artifacts)
            if (
                digging
                and not dig_attempted
                and house_transition_request is None
            ):
                backpack_capacity = progression.carry_capacity
                nearest_treasure = treasures.nearest_treasure(
                    player.collision_rect.center
                )
                can_dig_permanent_artifact = (
                    nearest_treasure is not None
                    and nearest_treasure.definition.story_artifact
                    and pygame.Vector2(
                        player.collision_rect.center
                    ).distance_to(nearest_treasure.position)
                    <= settings.DIG_RANGE
                )
                if (
                    len(progression.carried_treasures) >= backpack_capacity
                    and not can_dig_permanent_artifact
                ):
                    message = (
                        "Backpack full! Visit the Treasure Exchange "
                        "to sell items."
                    )
                    message_color = settings.CONDITION_COLORS["Unusable"]
                    message_timer = settings.TREASURE_FOUND_MESSAGE_DURATION
                    dig_attempted = True
                else:
                    dig_progress += delta_time
                    dig_particle_timer += delta_time
                    if dig_particle_timer >= 0.18:
                        dig_particle_timer = 0.0
                        effects.spawn_dig_burst(player.collision_rect.midbottom)
                    dig_time = progression.current_upgrade("shovel").value
                    if dig_target is not None:
                        dig_time *= dig_target.dig_time_multiplier
                    if dig_progress >= dig_time:
                        collected_treasure = treasures.dig(
                            player.collision_rect.center
                        )
                        if collected_treasure is not None:
                            progression.use_shovel()
                            core_progression.consume_energy(5)
                            core_progression.save()
                            audio.play_discovery()
                            effects.spawn_discovery_burst(player.collision_rect.center)
                            definition = collected_treasure.definition
                            session.record_treasure(collected_treasure)
                            if definition.story_artifact:
                                was_passage_unlocked = (
                                    story_journal.is_location_unlocked(
                                        "sealed_passage"
                                    )
                                )
                                if story_journal.discover_special_artifact(
                                    definition.index,
                                    session.days_survived + 1,
                                ):
                                    previous_indexes = (
                                        collection.discovered_indexes
                                    )
                                    collection.record(collected_treasure)
                                    new_indexes = (
                                        collection.discovered_indexes
                                        - previous_indexes
                                    )
                                    session.record_discoveries(
                                        item
                                        for item in TREASURE_CATALOG
                                        if item.index in new_indexes
                                    )
                                    story_notification_queue.append(
                                        definition.discovery_notification
                                    )
                                    story_journal.refresh_location_unlocks()
                                    synchronize_location_access()
                                    if (
                                        story_journal.is_story_ready_to_resolve
                                        and story_journal.resolve_story()
                                    ):
                                        active_dialogue = DialogueSession(
                                            "The Sealed Sanctum",
                                            STORY_EPILOGUE_PAGES,
                                        )
                                        story_notification_queue.append(
                                            "Truth uncovered: The Island That Swallowed Its Past is resolved."
                                        )
                                    if (
                                        definition.index
                                        == EXPEDITION_KEY_INDEX
                                        and not was_passage_unlocked
                                        and story_journal.is_location_unlocked(
                                            "sealed_passage"
                                        )
                                    ):
                                        story_notification_queue.append(
                                            "The Expedition Key unlocks the "
                                            "Sealed Passage."
                                        )
                                    message = (
                                        f"{definition.name} added to your "
                                        "permanent Collection."
                                    )
                                else:
                                    message = (
                                        f"{definition.name} is already "
                                        "recorded."
                                    )
                                message_color = settings.RARITY_COLORS[
                                    definition.rarity
                                ]
                            else:
                                packed_treasure = progression.add_to_backpack(
                                    collected_treasure
                                )
                                story_discoveries = (
                                    story_journal.observe_treasure(
                                        definition.index,
                                        session.days_survived + 1,
                                    )
                                )
                                story_notification_queue.extend(
                                    discovery.clue.notification
                                    for discovery in story_discoveries
                                )
                                story_journal.refresh_location_unlocks()
                                synchronize_location_access()
                                if (
                                    story_journal.is_story_ready_to_resolve
                                    and story_journal.resolve_story()
                                ):
                                    active_dialogue = DialogueSession(
                                        "The Sealed Sanctum",
                                        STORY_EPILOGUE_PAGES,
                                    )
                                    story_notification_queue.append(
                                        "Truth uncovered: The Island That Swallowed Its Past is resolved."
                                    )
                                previous_indexes = (
                                    collection.discovered_indexes
                                )
                                watch_was_unlocked = (
                                    collection.time_display_unlocked
                                )
                                collection.record(packed_treasure)
                                new_indexes = (
                                    collection.discovered_indexes
                                    - previous_indexes
                                )
                                new_entries = [
                                    item
                                    for item in TREASURE_CATALOG
                                    if item.index in new_indexes
                                ]
                                session.record_discoveries(new_entries)
                                if (
                                    definition.index == WATCH_TREASURE_INDEX
                                    and not watch_was_unlocked
                                ):
                                    message = (
                                        "You found a Watch! "
                                        "Time display unlocked!"
                                    )
                                else:
                                    message = (
                                        f"Packed {definition.name} "
                                        f"({definition.rarity}, "
                                        f"{packed_treasure.condition}) - worth "
                                        f"{packed_treasure.coin_value} coins."
                                    )
                                message_color = settings.RARITY_COLORS[
                                    definition.rarity
                                ]
                        else:
                            message = "No treasure close enough to dig."
                            message_color = settings.HUD_TEXT_COLOR
                        if collected_treasure is not None:
                            if progression.shovel_durability == 0:
                                message += (
                                    " Shovel broke; repair it at the UPGRADE booth."
                                )
                                message_color = settings.CONDITION_COLORS[
                                    "Unusable"
                                ]
                            elif (
                                progression.shovel_durability
                                / progression.max_shovel_durability
                                <= 0.2
                            ):
                                message += (
                                    " Shovel is wearing out; repair it at the UPGRADE booth."
                                )
                        message_timer = (
                            settings.TREASURE_FOUND_MESSAGE_DURATION
                        )
                        dig_progress = 0
                        dig_attempted = True
            elif not digging:
                dig_progress = 0
                if not dig_input:
                    dig_attempted = False
            if house_transition_request == "enter":
                begin_house_transition(entering=True)
            digging_active = digging and dig_progress > 0
            if app_state == "playing":
                if flashlight_active:
                    flashlight_save_elapsed += delta_time
                    if not progression.drain_flashlight(delta_time):
                        flashlight_active = False
                        progression.save()
                        flashlight_save_elapsed = 0.0
                    elif flashlight_save_elapsed >= 5.0:
                        progression.save()
                        flashlight_save_elapsed = 0.0
                previous_snake_state = sand_snake.state
                snake_was_attacking = sand_snake.attack_active
                sand_snake_caught = sand_snake.update(
                    delta_time,
                    day_night.is_night,
                    player.collision_rect,
                    session.days_survived,
                    safe_areas=(
                        world.marketplace_safe_area,
                        house.monster_safe_area,
                    ),
                )
                if sand_snake.attack_active and not snake_was_attacking:
                    player.react_to_hit(sand_snake.collision_rect.center)
                sand_snake_moving = sand_snake.moving
                sand_snake_warning = sand_snake.alert
                sand_snake_position = sand_snake.collision_rect.center
                shadow_monster_position = night_monster.rect.center
                player_world_position = player.collision_rect.center
                if (
                    sand_snake.state == "emerging"
                    and previous_snake_state != "emerging"
                ):
                    audio.play_snake_emergence(
                        player_world_position,
                        sand_snake_position,
                    )
                shadow_was_attacking = night_monster.attack_active
                shadow_monster_caught = night_monster.update(
                    delta_time,
                    day_night.is_night,
                    player.collision_rect,
                    session.days_survived,
                    bonfire_system.active_protected_areas,
                    safe_areas=(
                        world.marketplace_safe_area,
                        house.monster_safe_area,
                    ),
                )
                if night_monster.attack_active and not shadow_was_attacking:
                    player.react_to_hit(night_monster.rect.center)
                if sand_snake_caught or shadow_monster_caught:
                    begin_defeat_animation(
                        sand_snake if sand_snake_caught else night_monster
                    )
                    dig_progress = 0
                    dig_attempted = False
                    message = ""
        elif app_state == "house":
            previous_player_position = player.position.copy()
            previous_player_collision = player.collision_rect.copy()
            player.update(
                input_manager.movement_vector(),
                delta_time,
                house.INTERIOR_BOUNDS,
                house.interior_solids,
                "idle",
            )
            player_moving = player.position != previous_player_position
            if house_door_locked:
                exit_threshold = house.interior_solids[3].top
                if player.collision_rect.bottom <= exit_threshold - 72:
                    house_door_locked = False
            if (
                not house_door_locked
                and house.crossed_exit(
                    previous_player_collision,
                    player.collision_rect,
                )
            ):
                begin_house_transition(entering=False)
        elif app_state == "house_transition":
            house_transition_elapsed += delta_time
            if (
                house_transition_phase == "out"
                and house_transition_elapsed >= SLEEP_FADE_SECONDS
            ):
                if house_transition_entering:
                    house.enter(
                        player,
                        return_position=player.position.copy(),
                    )
                else:
                    house.exit(player)
                    camera.initialized = False
                    camera.follow(player.rect, 0, world.bounds)
                house_transition_phase = "in"
                house_transition_elapsed = 0.0
            elif (
                house_transition_phase == "in"
                and house_transition_elapsed >= SLEEP_FADE_SECONDS
            ):
                app_state = (
                    "house" if house_transition_entering else "playing"
                )
                house_transition_phase = None
                house_transition_elapsed = 0.0
        elif app_state == "sleep_transition":
            sleep_transition_elapsed += delta_time
            if (
                sleep_transition_phase == "out"
                and sleep_transition_elapsed >= SLEEP_FADE_SECONDS
            ):
                if day_night.advance_until_morning():
                    house_progress.record_sleep(day_night.total_game_seconds)
                    core_progression.recover_after_sleep()
                    record_dawn_progress(
                        day_night.dawns_crossed_last_advance
                    )
                sleep_transition_phase = "in"
                sleep_transition_elapsed = 0.0
            elif (
                sleep_transition_phase == "in"
                and sleep_transition_elapsed >= SLEEP_FADE_SECONDS
            ):
                app_state = "house"
                sleep_transition_phase = None
                sleep_transition_elapsed = 0.0
        elif app_state == "defeat_animation":
            player.update_hit_reaction(delta_time)
            defeating_monster.advance_eating_animation(delta_time)
            defeat_animation_timer -= delta_time
            if defeat_animation_timer <= 0:
                session.finish_by_monster()
                night_monster.dismiss()
                sand_snake.dismiss()
                bonfire_system.reset()
                player = Player()
                camera.initialized = False
                camera.follow(player.rect, 0, world.bounds)
                app_state = "results"
                selected_results_index = 0
        elif app_state != "playing":
            dig_progress = 0
            dig_attempted = False

        if world.marketplace_phase != day_night.phase:
            world.set_marketplace_phase(day_night.phase)
        if app_state != "house_transition":
            shopkeepers.update(delta_time, day_night.phase)
            story_npcs.update(delta_time)

        nearest_distance = None
        nearest_position = None
        watch_distance = None
        if player is not None and treasures is not None:
            nearest_position = treasures.nearest_position(
                player.collision_rect.center
            )
            nearest_distance = treasures.nearest_distance(
                player.collision_rect.center
            )
        detection_range = progression.detector_range
        detector_anomaly = bool(
            detector_active
            and world.tidefinder_anomaly_near(
                player.collision_rect.center,
                detection_range * 1.5,
            )
        )
        audio.update(
            delta_time,
            detector_active and app_state == "playing",
            nearest_distance,
            detection_range,
            digging_active and app_state == "playing",
            nighttime=app_state == "playing" and day_night.is_night,
            monster_alert=app_state == "playing" and night_monster.alert,
            monster_moving=app_state == "playing" and night_monster.moving,
            player_moving=app_state == "playing" and player_moving,
            monster_position=shadow_monster_position,
            player_position=player_world_position,
            snake_warning=(
                app_state == "playing" and sand_snake_warning
            ),
            snake_moving=(
                app_state == "playing" and sand_snake_moving
            ),
            snake_position=sand_snake_position,
            watch_nearby=(
                detector_active
                and watch_distance is not None
                and watch_distance <= detection_range
            ),
            detector_anomaly=detector_anomaly,
            environment_zone=mystery_environment_zone(),
            weather=day_night.weather,
        )

        if app_state in ("playing", "house"):
            message_timer = max(0, message_timer - delta_time)
            if message_timer == 0:
                message = ""
            story_notification_timer = max(
                0,
                story_notification_timer - delta_time,
            )
            if story_notification_timer == 0:
                story_notification = (
                    story_notification_queue.pop(0)
                    if story_notification_queue
                    else ""
                )
                if story_notification:
                    story_notification_timer = 4.0

        sync_mobile_controls()
        pressed_position = mouse_down_position
        if (
            pressed_position is None
            and pygame.time.get_ticks() < click_feedback_until
        ):
            pressed_position = click_feedback_position

        world.draw_ground(screen, camera, elapsed)
        if app_state == "playing":
            bonfire_system.draw_resources(screen, camera, elapsed)
        if house.inside and player is not None:
            house.draw_interior(
                screen,
                day_night.phase,
                lambda target: player.draw(target, wardrobe.equipped),
                player.collision_rect.bottom,
                progression.starter_kit_available,
            )
            if app_state == "house":
                if message and message_timer > 0:
                    prompt = message
                elif (
                    progression.starter_kit_available
                    and house.near_starter_kit(player.collision_rect)
                ):
                    prompt = (
                        f"{display_action_binding(Action.INTERACT, input_manager.key_bindings)}: "
                        "Take the field kit"
                    )
                elif house.near_workbench(player.collision_rect):
                    prompt = (
                        f"{display_action_binding(Action.INTERACT, input_manager.key_bindings)}: "
                        f"Workbench (1 plank, 3 scraps)  |  "
                        f"Materials: {progression.materials['planks']} / "
                        f"{progression.materials['metal_scraps']}"
                    )
                elif house.near_closet(player.collision_rect):
                    prompt = (
                        f"{display_action_binding(Action.INTERACT, input_manager.key_bindings)}: "
                        "Open the wardrobe"
                    )
                elif house.near_bed(player.collision_rect):
                    prompt = (
                        f"{display_action_binding(Action.INTERACT, input_manager.key_bindings)}: "
                        "Sleep in bed"
                        if day_night.is_night
                        else "You can sleep here after nightfall."
                    )
                elif house.near_exit(player.collision_rect):
                    prompt = "Walk down through the doorway to leave"
                else:
                    move_keys = ", ".join(
                        f"{direction}: "
                        f"{display_action_binding(action, input_manager.key_bindings)}"
                        for direction, action in (
                            ("LEFT", Action.MOVE_LEFT),
                            ("RIGHT", Action.MOVE_RIGHT),
                            ("UP", Action.MOVE_UP),
                            ("DOWN", Action.MOVE_DOWN),
                        )
                    )
                    prompt = (
                        f"Move ({move_keys})  |  "
                        f"{display_action_binding(Action.INTERACT, input_manager.key_bindings)}: "
                        "Use the bed"
                    )
                draw_house_prompt(screen, font, prompt)
        elif player is not None:
            sand_snake.draw_trail(screen, camera)
            active_world_actors = (
                shopkeepers.visible_actors
                + story_npcs.visible_actors(
                    story_journal.unlocked_location_ids
                )
                + world_actors
                + (
                    ((night_monster,) if night_monster.visible else ())
                    + ((sand_snake,) if sand_snake.visible else ())
                    + bonfire_system.actors
                )
            )
            world.draw_objects(
                screen,
                camera,
                elapsed,
                player.rect,
                foreground=False,
                extra_objects=active_world_actors,
            )
            player.draw(
                screen,
                wardrobe.equipped,
                camera.apply(player.rect),
            )
            world.draw_objects(
                screen,
                camera,
                elapsed,
                player.rect,
                foreground=True,
                extra_objects=active_world_actors,
            )
            if app_state == "playing":
                bonfire_system.draw_preview(
                    screen,
                    camera,
                    bonfire_placement_position(),
                )
            effects.draw(screen, camera, particles_enabled)
            if detector_active and treasures is not None:
                draw_proximity_indicator(
                    screen,
                    camera,
                    player.collision_rect.midbottom,
                    nearest_distance,
                    detection_range,
                    elapsed,
                    nearest_position,
                    progression.detector_lens,
                )
            day_night.draw_lighting(
                screen,
                camera,
                player.collision_rect,
                player.animation.pose.direction,
                tuple(
                    location.counter_rect.center
                    for location in world.market_locations
                )
                + (house.exterior_lamp_position,),
                tuple(
                    creature.rect.center
                    for creature in (night_monster, sand_snake)
                    if creature.visible
                    and pygame.Vector2(
                        player.collision_rect.center
                    ).distance_to(creature.rect.center)
                    <= 650
                ),
                bonfire_lights=bonfire_system.active_light_positions,
                player_light_enabled=(flashlight_active and app_state == "playing"),
            )
            bonfire_system.draw_glows(screen, camera)
            house.draw_exterior_glow(
                screen,
                camera,
                day_night.phase != "day",
            )
            if day_night.is_night:
                effects.draw_night_fireflies(screen, camera)
            effects.draw_weather(screen, day_night.weather, particles_enabled)
            world.draw_marketplace_lanterns(screen, camera)
            night_monster.draw_warning(screen, small_font)
            sand_snake.draw_warning(screen, small_font)
            if collision_debug:
                draw_collision_debug(
                    screen,
                    camera,
                    world,
                    player,
                    treasures,
                    detection_range,
                )
            backpack_capacity = progression.carry_capacity
            shovel_dig_time = progression.current_upgrade("shovel").value
            nearest_dig_target = treasures.nearest_treasure(
                player.collision_rect.center
            )
            if nearest_dig_target is not None:
                shovel_dig_time *= nearest_dig_target.dig_time_multiplier
            compass_target = (
                world.nearest_point_of_interest(
                    player.collision_rect.center,
                    story_journal.discovered_location_ids,
                    story_journal.discovered_location_clue_ids,
                )
                if story_journal.has_found_artifact(
                    ANCIENT_COMPASS_INDEX
                )
                else None
            )
            compass_bearing = (
                pygame.Vector2(compass_target)
                - pygame.Vector2(player.collision_rect.center)
                if compass_target is not None
                else None
            )
            draw_game_hud(
                screen,
                font,
                message,
                progression.coins,
                collection.total_collected,
                collection.discovered_count,
                len(TREASURE_CATALOG),
                len(progression.carried_treasures),
                backpack_capacity,
                dig_progress / shovel_dig_time,
                message_color,
                nearby_market_location(),
                nearby_shopkeeper(),
                session.days_survived,
                bonfire_system.driftwood,
                bonfire_system.nearby_bonfire(player.collision_rect),
                marketplace_phase=day_night.phase,
                marketplace_dialogue=shopkeepers.transition_dialogue,
                time_label=(
                    day_night.time_label
                    if collection.time_display_unlocked
                    else None
                ),
                story_notification=story_notification,
                nearby_location_clue=world.nearby_location_clue(
                    player.collision_rect,
                    story_journal.discovered_location_ids,
                    story_journal.discovered_location_clue_ids,
                ),
                nearby_historical_record=(
                    world.nearby_historical_record(player.collision_rect)
                    if active_dialogue is None
                    else None
                ),
                nearby_story_npc=(
                    nearby_story_npc()
                    if active_dialogue is None
                    else None
                ),
                nearby_house=house.near_entrance(
                    player.collision_rect
                ),
                compass_bearing=compass_bearing,
                weather=day_night.weather,
                key_bindings=input_manager.key_bindings,
                shovel_durability=progression.shovel_durability,
                shovel_max_durability=progression.max_shovel_durability,
                shovel_owned=progression.owns_equipment("shovel"),
                detector_durability=progression.detector_durability,
                detector_owned=progression.owns_equipment("detector"),
                flashlight_charge=progression.flashlight_charge,
                flashlight_owned=progression.owns_equipment("flashlight"),
                survival_health=core_progression.health,
                survival_energy=core_progression.energy,
            )
            mission = story_journal.current_milestone
            mission_objectives = {
                "arrival": "Search the beach for the Captain's Stopped Watch.",
                "memories": "Find the Message Bottle along the shore.",
                "expedition": "Search the old settlement for the missing expedition.",
                "secret": "Follow the sextant bearing beyond the known coast.",
                "truth": "Find the Buried Chart and uncover the island's secret.",
            }
            if mission is not None:
                clues = story_journal.clues_for_milestone(mission.id)
                progress = f"{len(clues)}/{len(mission.clue_ids)} clues"
                draw_mission_tracker(
                    screen,
                    mission.title,
                    mission_objectives.get(mission.id, "Continue exploring the island."),
                    progress,
                )
            if minimap_visible:
                draw_minimap(
                    screen,
                    world.bounds,
                    player.collision_rect.center,
                    elapsed,
                    explored_map_cells,
                )
            if active_dialogue is not None:
                draw_dialogue_box(
                    screen,
                    font,
                    small_font,
                    active_dialogue,
                    elapsed,
                    input_manager.key_bindings,
                )
        else:
            world.draw_objects(
                screen,
                camera,
                elapsed,
                extra_objects=(
                    shopkeepers.visible_actors
                    + story_npcs.visible_actors(
                        story_journal.unlocked_location_ids
                    )
                    + world_actors
                ),
            )
            effects.draw(screen, camera, particles_enabled)
            draw_main_menu(
                screen,
                font,
                small_font,
                title_font,
                selected_menu_index,
                progression.coins,
                collection.discovered_count,
                len(TREASURE_CATALOG),
                mouse_position,
                pressed_position,
                elapsed=elapsed,
            )

        if app_state == "new_game_confirmation":
            draw_new_game_confirmation(
                screen,
                font,
                small_font,
                title_font,
                selected_new_game_confirmation_index,
                mouse_position,
                pressed_position,
            )

        if app_state == "sleep_confirmation":
            house.draw_sleep_confirmation(
                screen,
                font,
                small_font,
                selected_sleep_option_index,
                mouse_position,
                pressed_position,
            )

        if app_state == "collection":
            draw_collection_index(
                screen,
                font,
                small_font,
                title_font,
                collection,
                selected_item_index,
                mouse_position,
                pressed_position,
                key_bindings=input_manager.key_bindings,
            )
        elif app_state == "story":
            draw_story_journal(
                screen,
                font,
                small_font,
                title_font,
                story_journal,
                mouse_position,
                pressed_position,
                selected_story_journal_tab,
                key_bindings=input_manager.key_bindings,
            )
        elif app_state == "exchange":
            draw_treasure_exchange(
                screen,
                font,
                small_font,
                title_font,
                progression,
                progression.inventory_stacks,
                shop_message,
                shop_message_color,
                mouse_position,
                pressed_position,
                key_bindings=input_manager.key_bindings,
            )
        elif app_state in ("shop", "upgrade_shop"):
            draw_shop(
                screen,
                font,
                small_font,
                title_font,
                progression,
                progression.carried_treasures,
                selected_upgrade_index,
                shop_message,
                shop_message_color,
                mouse_position,
                pressed_position,
                shop_type=(
                    "supply" if app_state == "shop" else "upgrade"
                ),
            )
        elif app_state == "wardrobe":
            draw_customization(
                screen,
                font,
                small_font,
                title_font,
                wardrobe,
                progression.coins,
                selected_cosmetic_category_index,
                selected_cosmetic_item_index,
                customization_message,
                customization_message_color,
                mouse_position,
                pressed_position,
            )
        elif app_state == "paused":
            draw_pause_menu(
                screen,
                font,
                small_font,
                title_font,
                selected_pause_index,
                mouse_position,
                pressed_position,
                key_bindings=input_manager.key_bindings,
            )
        elif app_state == "results":
            draw_results_screen(
                screen,
                font,
                small_font,
                title_font,
                session,
                selected_results_index,
                mouse_position,
                pressed_position,
                key_bindings=input_manager.key_bindings,
            )
        elif app_state == "settings":
            draw_settings_menu(
                screen,
                font,
                small_font,
                title_font,
                selected_settings_index,
                particles_enabled,
                mouse_position,
                pressed_position,
                master_volume=preferences.master_volume,
                sfx_volume=preferences.sfx_volume,
                ambient_volume=preferences.ambient_volume,
                monster_volume=preferences.monster_volume,
                muted=preferences.muted,
            )
        elif app_state == "controls":
            draw_controls_menu(
                screen,
                font,
                small_font,
                title_font,
                selected_controls_index,
                input_manager.key_bindings,
                input_manager.capturing_action,
                mouse_position,
                pressed_position,
                controls_message,
            )
        elif app_state == "mobile_controls":
            draw_mobile_controls_menu(
                screen,
                font,
                small_font,
                title_font,
                selected_mobile_controls_index,
                mobile_controls.get_settings(),
                mouse_position,
                pressed_position,
                mobile_controls_message,
            )
        elif app_state == "mobile_controls_layout":
            draw_mobile_controls_layout_editor(
                screen,
                font,
                small_font,
                title_font,
                mouse_position,
                pressed_position,
            )
        if app_state in ("sleep_transition", "house_transition"):
            if app_state == "house_transition":
                transition_phase = house_transition_phase
                transition_elapsed = house_transition_elapsed
            else:
                transition_phase = sleep_transition_phase
                transition_elapsed = sleep_transition_elapsed
            progress = min(
                1.0,
                transition_elapsed / SLEEP_FADE_SECONDS,
            )
            alpha = (
                round(255 * progress)
                if transition_phase == "out"
                else round(255 * (1 - progress))
            )
            sleep_fade_surface.fill((0, 0, 0, alpha))
            screen.blit(sleep_fade_surface, (0, 0))
        if app_state == "menu" and intro_elapsed < intro_duration:
            draw_intro_screen(
                screen,
                font,
                small_font,
                title_font,
                intro_elapsed,
                intro_duration,
            )
        draw_beach_cursor(
            screen,
            pygame.mouse.get_pos(),
            elapsed,
            mouse_down_position is not None,
        )
        if mobile_controls.active:
            mobile_controls.draw(screen, small_font)
        elif app_state == "mobile_controls_layout":
            mobile_controls.draw(
                screen,
                small_font,
                preview=True,
                editing=True,
            )
        if expanded_map:
            draw_expanded_map(
                screen,
                world.bounds,
                player.collision_rect.center,
                elapsed,
                explored_map_cells,
                mission.title if mission is not None else "Explore the island",
                input_manager.key_bindings,
            )
        pygame.display.flip()

    house_progress.save_time(day_night.total_game_seconds)
    pygame.mouse.set_visible(True)
    clear_game_font_cache()
    pygame.quit()


if __name__ == "__main__":
    run()
