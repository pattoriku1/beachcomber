"""Small cached loader for optional pixel-art PNG assets."""

from functools import lru_cache
import math
import os
from pathlib import Path
import random

import pygame


ASSET_ROOT = Path(__file__).resolve().parents[1] / "assets"


def _asset_file(relative_path):
    """Resolve an asset path while keeping it inside the project asset folder."""
    return _resolve_asset_file(os.fspath(relative_path))


@lru_cache(maxsize=128)
def _resolve_asset_file(relative_path):
    path = Path(relative_path)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("asset path must be relative to the assets directory")

    root = Path(ASSET_ROOT).resolve()
    resolved = (root / path).resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError("asset path must stay inside the assets directory") from exc
    if resolved.suffix.lower() != ".png":
        raise ValueError("load_png only supports PNG files")
    return str(resolved)


@lru_cache(maxsize=64)
def _load_png_file(file_path):
    try:
        image = pygame.image.load(file_path)
        if pygame.display.get_surface() is not None:
            return image.convert_alpha()
        return image.copy()
    except (OSError, pygame.error):
        # Missing art is expected while assets are being added incrementally.
        return None


@lru_cache(maxsize=128)
def _load_scaled_png_file(file_path, width, height):
    image = _load_png_file(file_path)
    if image is None:
        return None
    # pygame.transform.scale uses nearest-neighbor sampling, preserving crisp pixels.
    return pygame.transform.scale(image, (width, height))


@lru_cache(maxsize=64)
def _load_highlight_png_file(
    file_path,
    width,
    height,
    red_min,
    green_min,
    blue_min,
    opacity,
):
    source = _load_png_file(file_path)
    if source is None:
        return None
    highlights = pygame.Surface(source.get_size(), pygame.SRCALPHA, 32)
    fade_width = 32
    for y in range(source.get_height()):
        for x in range(source.get_width()):
            red, green, blue, alpha = source.get_at((x, y))
            if alpha == 0:
                continue
            strength = min(
                (red - red_min + 1) / fade_width,
                (green - green_min + 1) / fade_width,
                (blue - blue_min + 1) / fade_width,
                1.0,
            )
            if strength <= 0:
                continue
            highlights.set_at(
                (x, y),
                (
                    red,
                    green,
                    blue,
                    round(alpha * opacity / 255 * strength),
                ),
            )
    return pygame.transform.scale(highlights, (width, height))


@lru_cache(maxsize=64)
def _load_feathered_tile_file(file_path, width, height, opacity, feather, inset):
    original = _load_png_file(file_path)
    if original is None:
        return None
    if inset and (
        inset * 2 >= original.get_width()
        or inset * 2 >= original.get_height()
    ):
        raise ValueError("inset must leave a non-empty tile")
    source = (
        original.subsurface(
            pygame.Rect(
                inset,
                inset,
                original.get_width() - inset * 2,
                original.get_height() - inset * 2,
            )
        ).copy()
        if inset
        else original
    )
    softened = pygame.Surface(source.get_size(), pygame.SRCALPHA, 32)
    fade_distance = max(1, feather)
    source_width, source_height = source.get_size()
    for y in range(source_height):
        for x in range(source_width):
            red, green, blue, alpha = source.get_at((x, y))
            if alpha == 0:
                continue
            edge_distance = min(
                x,
                y,
                source_width - 1 - x,
                source_height - 1 - y,
            )
            fade = min(1.0, edge_distance / fade_distance)
            result_alpha = round(alpha * opacity / 255 * fade)
            if result_alpha:
                softened.set_at((x, y), (red, green, blue, result_alpha))
    return pygame.transform.scale(softened, (width, height))


def load_png(relative_path, size=None):
    """Load a cached PNG, optionally scaling it with nearest-neighbor sampling.

    Returns ``None`` when the optional asset is not present or cannot be loaded.
    Returned surfaces are cached and should be treated as read-only. Call
    :func:`clear_png_cache` after adding or replacing art while the game is open.
    """
    file_path = _asset_file(relative_path)
    if size is None:
        return _load_png_file(file_path)

    try:
        width, height = size
    except (TypeError, ValueError) as exc:
        raise ValueError("size must contain a width and height") from exc
    if not isinstance(width, int) or not isinstance(height, int):
        raise ValueError("size dimensions must be integers")
    if width <= 0 or height <= 0:
        raise ValueError("size dimensions must be positive")
    return _load_scaled_png_file(file_path, width, height)


def load_highlight_png(
    relative_path,
    size,
    *,
    color_floor=(80, 145, 160),
    opacity=170,
):
    """Load a cached PNG containing only its brighter color details.

    This is useful for placing wave highlights or foam from a water tile over
    a separately rendered water surface without drawing the tile's square base.
    """
    file_path = _asset_file(relative_path)
    try:
        width, height = size
        red_min, green_min, blue_min = color_floor
    except (TypeError, ValueError) as exc:
        raise ValueError("size and color_floor must contain three values") from exc
    values = (width, height, red_min, green_min, blue_min, opacity)
    if any(not isinstance(value, int) for value in values):
        raise ValueError("highlight dimensions, colors, and opacity must be integers")
    if width <= 0 or height <= 0:
        raise ValueError("size dimensions must be positive")
    if any(not 0 <= channel <= 255 for channel in color_floor):
        raise ValueError("color_floor channels must be between 0 and 255")
    if not 0 <= opacity <= 255:
        raise ValueError("opacity must be between 0 and 255")
    return _load_highlight_png_file(
        file_path,
        width,
        height,
        red_min,
        green_min,
        blue_min,
        opacity,
    )


def load_feathered_tile(
    relative_path,
    size,
    *,
    opacity=180,
    feather=14,
    inset=0,
):
    """Load a cached terrain tile with softened, translucent edges.

    The edge fade hides atlas tile borders when several varied tiles are used
    as a loose terrain texture over an existing base color.
    """
    file_path = _asset_file(relative_path)
    try:
        width, height = size
    except (TypeError, ValueError) as exc:
        raise ValueError("size must contain a width and height") from exc
    if not all(
        isinstance(value, int)
        for value in (width, height, opacity, feather, inset)
    ):
        raise ValueError("tile dimensions, opacity, feather, and inset must be integers")
    if width <= 0 or height <= 0:
        raise ValueError("size dimensions must be positive")
    if not 0 <= opacity <= 255:
        raise ValueError("opacity must be between 0 and 255")
    if feather < 1:
        raise ValueError("feather must be positive")
    if inset < 0:
        raise ValueError("inset must not be negative")
    return _load_feathered_tile_file(
        file_path,
        width,
        height,
        opacity,
        feather,
        inset,
    )


def _surface_for_display(surface):
    if pygame.display.get_surface() is not None:
        return surface.convert()
    return surface


def _harmonize_rgb_grid(pixels, target_color, tone_weight, contrast):
    count = len(pixels)
    avg = (
        sum(pixel[0] for pixel in pixels) / count,
        sum(pixel[1] for pixel in pixels) / count,
        sum(pixel[2] for pixel in pixels) / count,
    )
    if target_color is None:
        base = avg
    else:
        base = tuple(
            avg[channel] * (1.0 - tone_weight) + target_color[channel] * tone_weight
            for channel in range(3)
        )
    return [
        tuple(
            max(0, min(255, round(base[channel] + (pixel[channel] - avg[channel]) * contrast)))
            for channel in range(3)
        )
        for pixel in pixels
    ], base


def _equalize_border_drift(width, height, pixels, base_rgb, feather):
    """Dampen slow brightness drift near tile edges while keeping pixel grain."""
    if feather <= 0:
        return pixels
    half = 7
    row_sums = [0, 0, 0]
    output = list(pixels)
    # Compute local 15x15 average around border pixels to remove subtle band seams.
    prefix_r = [0] * ((width + 1) * (height + 1))
    prefix_g = [0] * ((width + 1) * (height + 1))
    prefix_b = [0] * ((width + 1) * (height + 1))
    stride = width + 1
    for y in range(height):
        acc_r = acc_g = acc_b = 0
        row_off = y * width
        prev_off = y * stride
        cur_off = (y + 1) * stride
        for x in range(width):
            r, g, b = pixels[row_off + x]
            acc_r += r
            acc_g += g
            acc_b += b
            prefix_r[cur_off + x + 1] = prefix_r[prev_off + x + 1] + acc_r
            prefix_g[cur_off + x + 1] = prefix_g[prev_off + x + 1] + acc_g
            prefix_b[cur_off + x + 1] = prefix_b[prev_off + x + 1] + acc_b

    for y in range(height):
        for x in range(width):
            edge_distance = min(x, y, width - 1 - x, height - 1 - y)
            if edge_distance >= feather:
                continue
            strength = 1.0 - edge_distance / feather
            strength = strength * strength * 0.72
            x0 = max(0, x - half)
            y0 = max(0, y - half)
            x1 = min(width, x + half + 1)
            y1 = min(height, y + half + 1)
            area = (x1 - x0) * (y1 - y0)
            row_sums[0] = (
                prefix_r[y1 * stride + x1]
                - prefix_r[y0 * stride + x1]
                - prefix_r[y1 * stride + x0]
                + prefix_r[y0 * stride + x0]
            ) / area
            row_sums[1] = (
                prefix_g[y1 * stride + x1]
                - prefix_g[y0 * stride + x1]
                - prefix_g[y1 * stride + x0]
                + prefix_g[y0 * stride + x0]
            ) / area
            row_sums[2] = (
                prefix_b[y1 * stride + x1]
                - prefix_b[y0 * stride + x1]
                - prefix_b[y1 * stride + x0]
                + prefix_b[y0 * stride + x0]
            ) / area
            pixel = pixels[y * width + x]
            output[y * width + x] = tuple(
                max(
                    0,
                    min(
                        255,
                        round(pixel[c] + (base_rgb[c] - row_sums[c]) * strength),
                    ),
                )
                for c in range(3)
            )
    return output


def _make_toroidal_tile(width, height, pixels, feather, seed):
    rng = random.Random(seed)
    half_w = width // 2
    half_h = height // 2
    wrapped = [None] * (width * height)
    for y in range(height):
        for x in range(width):
            edge_distance = min(x, y, width - 1 - x, height - 1 - y)
            c_main = pixels[y * width + x]
            if edge_distance >= feather:
                wrapped[y * width + x] = c_main
                continue
            c_shift = pixels[((y + half_h) % height) * width + ((x + half_w) % width)]
            ratio = edge_distance / feather
            blend = ratio * ratio * (3.0 - 2.0 * ratio)
            if rng.random() < blend:
                wrapped[y * width + x] = (
                    tuple(round(c_main[c] * 0.72 + c_shift[c] * 0.28) for c in range(3))
                    if 0.2 < blend < 0.8
                    else c_main
                )
            else:
                wrapped[y * width + x] = (
                    tuple(round(c_shift[c] * 0.72 + c_main[c] * 0.28) for c in range(3))
                    if 0.2 < blend < 0.8
                    else c_shift
                )
    return wrapped


@lru_cache(maxsize=24)
def _load_seamless_terrain_variants_file(
    file_path,
    width,
    height,
    inset,
    feather,
    target_color,
    tone_weight,
    contrast,
    alt_file_path,
    alt_strength,
    variant_count,
    seed,
):
    original = _load_png_file(file_path)
    if original is None:
        return ()
    orig_w, orig_h = original.get_size()
    if inset * 2 >= orig_w or inset * 2 >= orig_h:
        raise ValueError("inset must leave a non-empty tile")

    crop_w = orig_w - inset * 2
    crop_h = orig_h - inset * 2
    cropped = original.subsurface(pygame.Rect(inset, inset, crop_w, crop_h)).copy()
    raw = pygame.image.tobytes(cropped, "RGB")
    pixels = [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, len(raw), 3)]
    harmonized, base_rgb = _harmonize_rgb_grid(
        pixels,
        target_color,
        tone_weight,
        contrast,
    )
    equalized = _equalize_border_drift(crop_w, crop_h, harmonized, base_rgb, feather)
    seamless_base = _make_toroidal_tile(crop_w, crop_h, equalized, feather, seed)

    alt_pixels = None
    if alt_file_path is not None:
        alt_original = _load_png_file(alt_file_path)
        if alt_original is not None and alt_original.get_size() == (orig_w, orig_h):
            alt_crop = alt_original.subsurface(pygame.Rect(inset, inset, crop_w, crop_h)).copy()
            alt_raw = pygame.image.tobytes(alt_crop, "RGB")
            alt_list = [(alt_raw[i], alt_raw[i + 1], alt_raw[i + 2]) for i in range(0, len(alt_raw), 3)]
            alt_pixels, _ = _harmonize_rgb_grid(
                alt_list,
                target_color,
                tone_weight * 0.9,
                contrast * 0.9,
            )

    rng = random.Random(seed * 97 + 13)
    cx = crop_w / 2.0
    cy = crop_h / 2.0
    max_r = min(crop_w, crop_h) * 0.42
    inner_r = min(crop_w, crop_h) * 0.14
    variants = []
    for index in range(variant_count):
        tile_pixels = list(seamless_base)
        if index > 0:
            shift_x = rng.randrange(11, max(12, crop_w - 11))
            shift_y = rng.randrange(11, max(12, crop_h - 11))
            use_alt = alt_pixels is not None and (index % 3 == 2)
            for y in range(crop_h):
                for x in range(crop_w):
                    dist = math.hypot(x - cx, y - cy)
                    if dist >= max_r:
                        continue
                    falloff = 1.0 - max(0.0, min(1.0, (dist - inner_r) / max(1e-5, max_r - inner_r)))
                    weight = falloff * falloff * (3.0 - 2.0 * falloff)
                    if rng.random() < weight * 0.92:
                        src_x = (x + shift_x) % crop_w
                        src_y = (y + shift_y) % crop_h
                        sample = seamless_base[src_y * crop_w + src_x]
                        if use_alt:
                            alt_sample = alt_pixels[src_y * crop_w + src_x]
                            sample = tuple(
                                round(sample[c] * (1.0 - alt_strength) + alt_sample[c] * alt_strength)
                                for c in range(3)
                            )
                        tile_pixels[y * crop_w + x] = sample

        byte_data = bytes(channel for rgb in tile_pixels for channel in rgb)
        tile_surface = pygame.image.frombytes(byte_data, (crop_w, crop_h), "RGB")
        scaled = (
            tile_surface
            if (crop_w, crop_h) == (width, height)
            else pygame.transform.scale(tile_surface, (width, height))
        )
        variants.append(_surface_for_display(scaled))
    return tuple(variants)


def load_seamless_terrain_variants(
    relative_path,
    size,
    *,
    inset=15,
    feather=22,
    target_color=None,
    tone_weight=0.8,
    contrast=0.75,
    alt_relative_path=None,
    alt_strength=0.35,
    variant_count=6,
    seed=1,
):
    """Build cached, edge-matched seamless tile variants for world-locked terrain."""
    file_path = _asset_file(relative_path)
    alt_file_path = _asset_file(alt_relative_path) if alt_relative_path is not None else None
    try:
        width, height = size
    except (TypeError, ValueError) as exc:
        raise ValueError("size must contain a width and height") from exc
    if not all(
        isinstance(value, int)
        for value in (width, height, inset, feather, variant_count, seed)
    ):
        raise ValueError("terrain tile dimensions, inset, feather, variant_count, and seed must be integers")
    if width <= 0 or height <= 0:
        raise ValueError("size dimensions must be positive")
    if inset < 0:
        raise ValueError("inset must not be negative")
    if feather < 1:
        raise ValueError("feather must be positive")
    if variant_count < 1:
        raise ValueError("variant_count must be positive")
    if target_color is not None:
        try:
            r, g, b = target_color
        except (TypeError, ValueError) as exc:
            raise ValueError("target_color must contain three channels") from exc
        if any(not isinstance(c, int) or not 0 <= c <= 255 for c in (r, g, b)):
            raise ValueError("target_color channels must be integers between 0 and 255")
        target_color = (r, g, b)

    return _load_seamless_terrain_variants_file(
        file_path,
        width,
        height,
        inset,
        feather,
        target_color,
        round(float(tone_weight), 4),
        round(float(contrast), 4),
        alt_file_path,
        round(float(alt_strength), 4),
        variant_count,
        seed,
    )


def clear_png_cache():
    """Release loaded PNGs and their scaled variants from the module caches."""
    _resolve_asset_file.cache_clear()
    _load_scaled_png_file.cache_clear()
    _load_highlight_png_file.cache_clear()
    _load_feathered_tile_file.cache_clear()
    _load_seamless_terrain_variants_file.cache_clear()
    _load_png_file.cache_clear()
