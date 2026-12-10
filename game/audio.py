"""Cooldown-limited gameplay, ambient, and nighttime sound playback."""

import io
import logging
import math
import os
import random
import struct
import wave
from pathlib import Path

import pygame


LOGGER = logging.getLogger(__name__)
SAMPLE_RATE = 22050


_MIXER_ARGUMENTS = {
    "frequency": SAMPLE_RATE,
    "size": -16,
    "channels": 2,
    "buffer": 512,
}


class AudioManager:
    """Play cooldown-limited effects on dedicated, reusable mixer channels."""

    SOUND_FILES = {
        "detector_idle": "detector_idle.wav",
        "detector_far": "detector_far.wav",
        "detector_close": "detector_close.wav",
        "detector_near": "detector_near.wav",
        "detector_watch": "detector_watch.wav",
        "detector_distorted": "detector_distorted.wav",
        "discovery": "discovery.wav",
        "dig": "dig.wav",
        "night_ambience": "night_ambience.wav",
        "day_ambience": "day_ambience.wav",
        "rain_ambience": "rain_ambience.wav",
        "day_gull": "day_gull.wav",
        "night_footstep": "night_footstep.wav",
        "monster_warning": "monster_warning.wav",
        "monster_step": "monster_step.wav",
        "sand_movement": "sand_movement.wav",
        "sand_warning": "sand_warning.wav",
        "sand_emergence": "sand_emergence.wav",
        "shore_rustle": "shore_rustle.wav",
        "ruins_creak": "ruins_creak.wav",
    }

    def __init__(self, preferences, audio_folder=None):
        project_folder = Path(__file__).resolve().parent.parent
        self.audio_folder = (
            Path(audio_folder)
            if audio_folder is not None
            else project_folder / "assets" / "audio"
        )
        self.available = False
        self.detector_channel = None
        self.effect_channel = None
        self.ambient_channel = None
        self.monster_channel = None
        self.player_channel = None
        self.snake_channel = None
        self.environment_channel = None
        self.sounds = {}
        self.detector_timer = 0.0
        self.dig_timer = 0.0
        self.monster_warning_timer = 0.0
        self.monster_step_timer = 0.0
        self.player_step_timer = 0.0
        self.snake_warning_timer = 0.0
        self.snake_movement_timer = 0.0
        self.environment_cue_timer = 18.0
        self.day_cue_timer = 12.0
        self.environment_random = random.Random(317)
        self.ambient_playing = False
        self.ambient_mode = None
        self.apply_preferences(preferences)

        try:
            if pygame.mixer.get_init() is None:
                try:
                    pygame.mixer.init(**_MIXER_ARGUMENTS)
                except pygame.error:
                    pygame.mixer.quit()
                    os.environ["SDL_AUDIODRIVER"] = "dummy"
                    pygame.mixer.init(**_MIXER_ARGUMENTS)
            pygame.mixer.set_num_channels(
                max(7, pygame.mixer.get_num_channels())
            )
            self.detector_channel = pygame.mixer.Channel(0)
            self.effect_channel = pygame.mixer.Channel(1)
            self.ambient_channel = pygame.mixer.Channel(2)
            self.monster_channel = pygame.mixer.Channel(3)
            self.player_channel = pygame.mixer.Channel(4)
            self.snake_channel = pygame.mixer.Channel(5)
            self.environment_channel = pygame.mixer.Channel(6)
            self.sounds = self._load_sounds()
            self.available = True
            self.apply_preferences(preferences)
        except pygame.error as error:
            LOGGER.warning("Game audio is unavailable: %s", error)

    def apply_preferences(self, preferences):
        """Apply and immediately reflect saved volume and mute settings."""
        self.master_volume = preferences.master_volume
        self.sfx_volume = preferences.sfx_volume
        self.ambient_volume = preferences.ambient_volume
        self.monster_volume = preferences.monster_volume
        self.muted = preferences.muted
        if self.available:
            self.detector_channel.set_volume(self._mixer_volume)
            self.effect_channel.set_volume(self._mixer_volume)
            self.ambient_channel.set_volume(self._ambient_mixer_volume)
            self.monster_channel.set_volume(self._monster_mixer_volume)
            self.player_channel.set_volume(self._mixer_volume)
            self.snake_channel.set_volume(self._monster_mixer_volume)
            self.environment_channel.set_volume(self._ambient_mixer_volume)

    @property
    def _mixer_volume(self):
        if self.muted:
            return 0.0
        return max(0.0, min(1.0, self.master_volume * self.sfx_volume))

    @property
    def _ambient_mixer_volume(self):
        if self.muted:
            return 0.0
        return max(0.0, min(1.0, self.master_volume * self.ambient_volume))

    @property
    def _monster_mixer_volume(self):
        if self.muted:
            return 0.0
        return max(0.0, min(1.0, self.master_volume * self.monster_volume))

    def _load_sounds(self):
        generated = {
            "detector_idle": self._make_tone(430, 0.07, 0.24),
            "detector_far": self._make_tone(570, 0.075, 0.30),
            "detector_close": self._make_tone(760, 0.085, 0.38),
            "detector_near": self._make_tone(980, 0.10, 0.48),
            "detector_watch": self._make_sequence(
                ((1180, 0.07), (1560, 0.11)),
                0.42,
            ),
            "detector_distorted": self._make_sequence(
                ((191, 0.12), (227, 0.08), (173, 0.16), (301, 0.09)),
                0.30,
            ),
            "discovery": self._make_sequence(
                ((660, 0.11), (830, 0.12), (1040, 0.20)),
                0.42,
            ),
            "dig": self._make_dig_sound(),
            "night_ambience": self._make_night_ambience(),
            "day_ambience": self._make_day_ambience(),
            "rain_ambience": self._make_rain_ambience(),
            "day_gull": self._make_day_gull(),
            "night_footstep": self._make_player_footstep(),
            "monster_warning": self._make_sequence(
                ((218, 0.16), (154, 0.22)),
                0.32,
            ),
            "monster_step": self._make_monster_step(),
            "sand_movement": self._make_sand_movement(),
            "sand_warning": self._make_sequence(
                ((116, 0.16), (92, 0.24), (78, 0.28)),
                0.3,
            ),
            "sand_emergence": self._make_sequence(
                ((64, 0.14), (92, 0.16), (54, 0.26)),
                0.48,
            ),
            "shore_rustle": self._make_environment_rustle(),
            "ruins_creak": self._make_environment_creak(),
        }
        sounds = {}
        for key, filename in self.SOUND_FILES.items():
            path = self.audio_folder / filename
            if not path.is_file():
                sounds[key] = generated[key]
                continue
            try:
                sounds[key] = pygame.mixer.Sound(str(path))
            except (OSError, pygame.error) as error:
                LOGGER.warning(
                    "Could not load %s; using the built-in sound: %s",
                    path,
                    error,
                )
                sounds[key] = generated[key]
        return sounds

    @staticmethod
    def _sound_from_samples(samples):
        audio_file = io.BytesIO()
        with wave.open(audio_file, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(SAMPLE_RATE)
            wav.writeframes(samples)
        audio_file.seek(0)
        return pygame.mixer.Sound(file=audio_file)

    @classmethod
    def _make_tone(cls, frequency, duration, amplitude):
        sample_count = round(SAMPLE_RATE * duration)
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            fade_in = min(1.0, index / (SAMPLE_RATE * 0.006))
            fade_out = min(1.0, (sample_count - index) / (SAMPLE_RATE * 0.02))
            envelope = min(fade_in, fade_out)
            value = math.sin(math.tau * frequency * time) * amplitude * envelope
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_sequence(cls, notes, amplitude):
        samples = bytearray()
        for frequency, duration in notes:
            sample_count = round(SAMPLE_RATE * duration)
            for index in range(sample_count):
                time = index / SAMPLE_RATE
                fade_in = min(1.0, index / (SAMPLE_RATE * 0.008))
                fade_out = min(1.0, (sample_count - index) / (SAMPLE_RATE * 0.025))
                value = (
                    math.sin(math.tau * frequency * time)
                    * amplitude
                    * min(fade_in, fade_out)
                )
                samples.extend(struct.pack("<h", round(value * 32767)))
            samples.extend(bytes(round(SAMPLE_RATE * 0.025) * 2))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_dig_sound(cls):
        randomizer = random.Random(31)
        sample_count = round(SAMPLE_RATE * 0.16)
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            envelope = (1 - index / sample_count) ** 2
            thud = math.sin(math.tau * 135 * time) * 0.50
            grit = randomizer.uniform(-1, 1) * 0.25
            value = (thud + grit) * envelope * 0.52
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_day_ambience(cls):
        """Synthesize rhythmic coastal surf and gentle breeze."""
        randomizer = random.Random(211)
        sample_count = round(SAMPLE_RATE * 3.2)
        samples = bytearray()
        smooth_noise = 0.0
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            edge_fade = min(
                1.0,
                index / (SAMPLE_RATE * 0.16),
                (sample_count - index) / (SAMPLE_RATE * 0.16),
            )
            surf_swell = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(math.tau * time / 3.2))
            raw = randomizer.uniform(-1, 1)
            smooth_noise = smooth_noise * 0.88 + raw * 0.12
            breeze = math.sin(math.tau * 96 * time) * 0.025
            value = (smooth_noise * 0.42 * surf_swell + breeze) * edge_fade * 0.46
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_rain_ambience(cls):
        """Synthesize steady soft coastal rainfall."""
        randomizer = random.Random(223)
        sample_count = round(SAMPLE_RATE * 2.4)
        samples = bytearray()
        smooth_noise = 0.0
        for index in range(sample_count):
            edge_fade = min(
                1.0,
                index / (SAMPLE_RATE * 0.12),
                (sample_count - index) / (SAMPLE_RATE * 0.12),
            )
            raw = randomizer.uniform(-1, 1)
            smooth_noise = smooth_noise * 0.72 + raw * 0.28
            value = (smooth_noise * 0.26 + raw * 0.05) * edge_fade * 0.5
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_day_gull(cls):
        """Synthesize a soft distant seabird call."""
        sample_count = round(SAMPLE_RATE * 0.46)
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            envelope = math.sin(math.pi * index / sample_count) ** 1.4
            freq = 1280 - 340 * (index / sample_count)
            tone = math.sin(math.tau * freq * time) * 0.18
            value = tone * envelope * 0.28
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_night_ambience(cls):
        randomizer = random.Random(72)
        sample_count = SAMPLE_RATE * 3
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            edge_fade = min(1.0, index / (SAMPLE_RATE * 0.18))
            edge_fade = min(
                edge_fade,
                (sample_count - index) / (SAMPLE_RATE * 0.18),
            )
            cricket_pulse = 0.5 + 0.5 * math.sin(math.tau * 0.67 * time)
            wind = math.sin(math.tau * 83 * time) * 0.12
            cricket = math.sin(math.tau * 2180 * time) * 0.035 * cricket_pulse
            noise = randomizer.uniform(-1, 1) * 0.022
            value = (wind + cricket + noise) * edge_fade * 0.58
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_monster_step(cls):
        randomizer = random.Random(83)
        sample_count = round(SAMPLE_RATE * 0.13)
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            envelope = (1 - index / sample_count) ** 2
            thud = math.sin(math.tau * 72 * time) * 0.58
            grit = randomizer.uniform(-1, 1) * 0.14
            value = (thud + grit) * envelope * 0.36
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_player_footstep(cls):
        randomizer = random.Random(94)
        sample_count = round(SAMPLE_RATE * 0.11)
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            envelope = (1 - index / sample_count) ** 2
            soft_thud = math.sin(math.tau * 105 * time) * 0.28
            sand = randomizer.uniform(-1, 1) * 0.20
            value = (soft_thud + sand) * envelope * 0.24
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_sand_movement(cls):
        randomizer = random.Random(105)
        sample_count = round(SAMPLE_RATE * 0.42)
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            envelope = min(
                1.0,
                index / (SAMPLE_RATE * 0.04),
                (sample_count - index) / (SAMPLE_RATE * 0.09),
            )
            rumble = math.sin(math.tau * (48 + 14 * math.sin(time * 4) ) * time) * 0.28
            grit = randomizer.uniform(-1, 1) * 0.13
            value = (rumble + grit) * envelope * 0.55
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_environment_rustle(cls):
        randomizer = random.Random(128)
        sample_count = round(SAMPLE_RATE * 0.72)
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            envelope = min(
                1.0,
                index / (SAMPLE_RATE * 0.08),
                (sample_count - index) / (SAMPLE_RATE * 0.14),
            )
            wind = math.sin(math.tau * 67 * time) * 0.14
            grit = randomizer.uniform(-1, 1) * 0.09
            value = (wind + grit) * envelope * 0.24
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    @classmethod
    def _make_environment_creak(cls):
        sample_count = round(SAMPLE_RATE * 0.88)
        samples = bytearray()
        for index in range(sample_count):
            time = index / SAMPLE_RATE
            envelope = min(
                1.0,
                index / (SAMPLE_RATE * 0.1),
                (sample_count - index) / (SAMPLE_RATE * 0.16),
            )
            tone = (
                math.sin(math.tau * 58 * time)
                + math.sin(math.tau * 61 * time)
            ) * 0.06
            value = tone * envelope * 0.3
            samples.extend(struct.pack("<h", round(value * 32767)))
        return cls._sound_from_samples(bytes(samples))

    def _play(self, channel, sound_name, volume, mixer_volume=None):
        if mixer_volume is None:
            mixer_volume = self._mixer_volume
        if mixer_volume <= 0:
            return
        channel.set_volume(mixer_volume)
        self.sounds[sound_name].set_volume(max(0.0, min(1.0, volume)))
        channel.play(self.sounds[sound_name])

    def _play_positional(
        self,
        channel,
        sound_name,
        volume,
        mixer_volume,
        player_position,
        sound_position,
    ):
        if mixer_volume <= 0:
            return
        distance = math.dist(player_position, sound_position)
        attenuation = max(0.16, min(1.0, 1 - distance / 1050))
        pan = max(
            -0.75,
            min(0.75, (sound_position[0] - player_position[0]) / 700),
        )
        base_volume = max(0.0, min(1.0, volume * attenuation))
        self.sounds[sound_name].set_volume(1.0)
        if pygame.mixer.get_init() and pygame.mixer.get_init()[2] >= 2:
            left = base_volume * (1 - max(0.0, pan))
            right = base_volume * (1 + min(0.0, pan))
            channel.set_volume(mixer_volume * left, mixer_volume * right)
        else:
            channel.set_volume(mixer_volume * base_volume)
        channel.play(self.sounds[sound_name])
    def update(
        self,
        delta_time,
        detector_active,
        nearest_distance,
        detection_range,
        digging=False,
        nighttime=False,
        monster_alert=False,
        monster_moving=False,
        player_moving=False,
        monster_position=None,
        player_position=None,
        snake_warning=False,
        snake_moving=False,
        snake_position=None,
        watch_nearby=False,
        detector_anomaly=False,
        environment_zone=None,
        weather="clear",
    ):
        """Schedule effects and night audio without blocking the game loop."""
        if not self.available:
            return

        delta_time = max(0, delta_time)
        if environment_zone not in (None, "shore", "ruins"):
            raise ValueError(f"Unknown environmental sound zone: {environment_zone!r}")
        if detector_active:
            self.detector_timer -= delta_time
            if self.detector_timer <= 0:
                sound_name, interval, volume = self._detector_beep(
                    nearest_distance,
                    detection_range,
                    watch_nearby,
                    detector_anomaly,
                )
                self._play(self.detector_channel, sound_name, volume)
                self.detector_timer = interval
        else:
            self.detector_channel.stop()
            self.detector_timer = 0.0

        if digging:
            self.dig_timer -= delta_time
            if self.dig_timer <= 0:
                self._play(self.effect_channel, "dig", 0.78)
                self.dig_timer = 0.62
        else:
            self.dig_timer = 0.0

        desired_ambient = (
            "rain_ambience"
            if weather in ("rain", "storm")
            else ("night_ambience" if nighttime else "day_ambience")
        )
        if desired_ambient != self.ambient_mode:
            self.ambient_channel.play(self.sounds[desired_ambient], loops=-1)
            self.ambient_mode = desired_ambient
        self.ambient_playing = bool(nighttime)
        self.ambient_channel.set_volume(self._ambient_mixer_volume)

        if not nighttime and weather not in ("rain", "storm"):
            self.day_cue_timer -= delta_time
            if (
                self.day_cue_timer <= 0
                and not self.environment_channel.get_busy()
            ):
                cue = (
                    "day_gull"
                    if environment_zone != "ruins"
                    else "shore_rustle"
                )
                self._play(
                    self.environment_channel,
                    cue,
                    0.26,
                    self._ambient_mixer_volume,
                )
                self.day_cue_timer = self.environment_random.uniform(14.0, 26.0)

        if nighttime and environment_zone is not None:
            self.environment_cue_timer -= delta_time
            if (
                self.environment_cue_timer <= 0
                and not self.environment_channel.get_busy()
            ):
                sound_name = (
                    "shore_rustle"
                    if environment_zone == "shore"
                    else "ruins_creak"
                )
                self._play(
                    self.environment_channel,
                    sound_name,
                    0.32,
                    self._ambient_mixer_volume,
                )
                self.environment_cue_timer = self.environment_random.uniform(
                    32.0,
                    48.0,
                )
        elif not nighttime and self.environment_channel.get_busy():
            self.environment_channel.stop()

        warning_played = False
        if monster_alert:
            self.monster_warning_timer -= delta_time
            if self.monster_warning_timer <= 0:
                if monster_position is not None and player_position is not None:
                    self._play_positional(
                        self.monster_channel,
                        "monster_warning",
                        0.9,
                        self._monster_mixer_volume,
                        player_position,
                        monster_position,
                    )
                else:
                    self._play(
                        self.monster_channel,
                        "monster_warning",
                        0.9,
                        self._monster_mixer_volume,
                    )
                self.monster_warning_timer = 3.2
                warning_played = True
        else:
            self.monster_warning_timer = 0.0

        if monster_moving:
            self.monster_step_timer -= delta_time
            if self.monster_step_timer <= 0:
                if not warning_played and not self.monster_channel.get_busy():
                    if monster_position is not None and player_position is not None:
                        self._play_positional(
                            self.monster_channel,
                            "monster_step",
                            0.68,
                            self._monster_mixer_volume,
                            player_position,
                            monster_position,
                        )
                    else:
                        self._play(
                            self.monster_channel,
                            "monster_step",
                            0.68,
                            self._monster_mixer_volume,
                        )
                self.monster_step_timer = 0.68
        else:
            self.monster_step_timer = 0.0

        if nighttime and player_moving and not digging:
            self.player_step_timer -= delta_time
            if self.player_step_timer <= 0 and not self.player_channel.get_busy():
                self._play(self.player_channel, "night_footstep", 0.62)
                self.player_step_timer = 0.58
        else:
            self.player_step_timer = 0.0

        if snake_warning:
            self.snake_warning_timer -= delta_time
            if self.snake_warning_timer <= 0 and not self.snake_channel.get_busy():
                self._play_positional(
                    self.snake_channel,
                    "sand_warning",
                    0.78,
                    self._monster_mixer_volume,
                    player_position or (0, 0),
                    snake_position or (0, 0),
                )
                self.snake_warning_timer = 3.0
        else:
            self.snake_warning_timer = 0.0

        if snake_moving:
            self.snake_movement_timer -= delta_time
            if self.snake_movement_timer <= 0 and not self.snake_channel.get_busy():
                self._play_positional(
                    self.snake_channel,
                    "sand_movement",
                    0.55,
                    self._monster_mixer_volume,
                    player_position or (0, 0),
                    snake_position or (0, 0),
                )
                self.snake_movement_timer = 1.15
        else:
            self.snake_movement_timer = 0.0

    def play_snake_emergence(self, player_position, snake_position):
        """Play the snake's distinct emergence cue with distance falloff."""
        if not self.available:
            return
        self._play_positional(
            self.snake_channel,
            "sand_emergence",
            0.9,
            self._monster_mixer_volume,
            player_position,
            snake_position,
        )

    @staticmethod
    def _detector_beep(
        nearest_distance,
        detection_range,
        watch_nearby=False,
        detector_anomaly=False,
    ):
        if watch_nearby:
            return "detector_watch", 0.88, 0.52
        if detector_anomaly:
            return "detector_distorted", 1.34, 0.46
        if nearest_distance is None or nearest_distance >= detection_range:
            return "detector_idle", 2.2, 0.22

        strength = max(
            0.0,
            min(1.0, 1 - nearest_distance / detection_range),
        )
        if strength >= 0.72:
            sound_name = "detector_near"
        elif strength >= 0.38:
            sound_name = "detector_close"
        else:
            sound_name = "detector_far"
        interval = 2.2 - strength * 1.82
        volume = 0.25 + strength * 0.65
        return sound_name, max(0.36, interval), volume

    def play_discovery(self):
        """Play the discovery jingle in place of any ongoing tool sounds."""
        if not self.available:
            return
        self.detector_channel.stop()
        self.detector_timer = 0.58
        self.effect_channel.stop()
        self._play(self.effect_channel, "discovery", 0.9)
