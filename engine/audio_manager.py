"""Audio architecture: UI sounds, one-shot SFX (with panning), looping beds, and a random
'ambient event' scheduler (whispers, footsteps, thumps...) used to build dread.

Everything degrades gracefully: with no audio device the manager is a silent no-op."""
import random
import zlib

import pygame

from engine.config import ASSETS_DIR
from engine import procedural_audio as pa

# (name, weight, volume range) for the random distant events
AMBIENT_EVENTS = [("whisper", 3, (0.35, 0.7)), ("footsteps", 3, (0.4, 0.7)), ("thump", 2, (0.5, 0.9)),
                  ("creak", 2, (0.4, 0.7)), ("voice_hum", 1, (0.4, 0.6))]
LOOP_CHANNELS = 4


class AudioManager:
    def __init__(self, settings):
        self.settings = settings
        self.enabled = False
        self.sounds = {}
        self.loops = {}
        self.events_on = False
        self.event_timer = 8.0
        self._last_event = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(LOOP_CHANNELS)
            self.enabled = True
        except pygame.error as exc:
            print(f"[audio] disabled: {exc}")

    # ---------------------------------------------------------------- loading
    def preload(self):
        """Generator yielding (name, index, total) so the boot screen can show progress."""
        names = list(pa.SOUND_LIBRARY)
        for i, name in enumerate(names):
            yield name, i, len(names)
            if self.enabled:
                self._load(name)
        yield "", len(names), len(names)

    def _load(self, name):
        try:
            for ext in (".ogg", ".wav", ".mp3"):  # real assets always override placeholders
                p = ASSETS_DIR / "audio" / (name + ext)
                if p.is_file():
                    self.sounds[name] = pygame.mixer.Sound(str(p))
                    return
            cache = ASSETS_DIR / "audio" / "_generated" / (name + ".wav")
            if not cache.is_file():
                gen, _ = pa.SOUND_LIBRARY[name]
                samples = gen(random.Random(zlib.crc32(name.encode())))
                cache.parent.mkdir(parents=True, exist_ok=True)
                pa.write_wav(cache, samples)
            self.sounds[name] = pygame.mixer.Sound(str(cache))
        except (OSError, pygame.error) as exc:
            print(f"[audio] could not load '{name}': {exc}")

    # ---------------------------------------------------------------- volume
    def _category(self, name):
        return pa.SOUND_LIBRARY.get(name, (None, "sfx"))[1]

    def _volume(self, category):
        s = self.settings
        return s["master_volume"] * (s["music_volume"] if category == "music" else s["sfx_volume"])

    @staticmethod
    def _set_channel(ch, vol, pan=0.0):
        ch.set_volume(vol * (1 - max(0.0, pan)), vol * (1 + min(0.0, pan)))

    def apply_volumes(self):
        for name, (ch, gain) in self.loops.items():
            self._set_channel(ch, self._volume(self._category(name)) * gain)

    # ---------------------------------------------------------------- playback
    def play(self, name, volume=1.0, pan=0.0):
        snd = self.sounds.get(name)
        if not (self.enabled and snd):
            return None
        ch = snd.play()
        if ch:
            self._set_channel(ch, self._volume(self._category(name)) * volume, pan)
        return ch

    def play_loop(self, name, gain=1.0, fade_ms=3500):
        snd = self.sounds.get(name)
        if not (self.enabled and snd) or name in self.loops or len(self.loops) >= LOOP_CHANNELS:
            return
        ch = pygame.mixer.Channel(len(self.loops))
        ch.play(snd, loops=-1, fade_ms=fade_ms)
        self.loops[name] = (ch, gain)
        self.apply_volumes()

    def fade_out_all(self, ms=1000):
        if not self.enabled:
            return
        for ch, _ in self.loops.values():
            ch.fadeout(ms)
        self.loops.clear()
        self.events_on = False
        pygame.mixer.fadeout(ms)

    # ---------------------------------------------------------------- ambience
    def start_menu_ambience(self):
        self.play_loop("drone", 0.9)
        self.play_loop("wind", 0.55)
        self.events_on = True
        self.event_timer = random.uniform(6, 11)

    def update(self, dt):
        if not (self.enabled and self.events_on):
            return
        self.event_timer -= dt
        if self.event_timer <= 0:
            self.event_timer = random.uniform(10, 26)
            pool = [e for e in AMBIENT_EVENTS if e[0] != self._last_event]
            name, _, (lo, hi) = random.choices(pool, weights=[e[1] for e in pool])[0]
            self._last_event = name
            self.play(name, random.uniform(lo, hi), pan=random.uniform(-0.9, 0.9))
