"""Procedural SFX + optional background music from the local music/ folder.

Copyrighted commercial tracks are NOT bundled. Drop your own legally obtained
audio files into music/ and the game will play them.
"""

from __future__ import annotations

import math
import random
from array import array
from pathlib import Path

import pygame

SAMPLE_RATE = 44100

# Preferred playlist order / filename hints (case-insensitive match).
PREFERRED_TRACKS = (
    "domination",
    "hollow",
)

AUDIO_EXTS = {".mp3", ".ogg", ".wav", ".flac", ".m4a"}


def _project_music_dir() -> Path:
    # nova_lance/audio.py → nova-lance/music
    return Path(__file__).resolve().parent.parent / "music"


def _render(
    ms: int,
    volume: float,
    sample_fn,
    attack: float = 0.005,
    release: float = 1.0,
) -> pygame.mixer.Sound:
    n = max(1, int(SAMPLE_RATE * ms / 1000))
    atk = max(1, int(n * attack))
    buf = array("h", bytes(n * 2))
    for i in range(n):
        t = i / SAMPLE_RATE
        prog = i / n
        env = min(1.0, i / atk) * ((1.0 - prog) ** release)
        v = sample_fn(t, prog) * env * volume
        buf[i] = int(max(-1.0, min(1.0, v)) * 32767)
    return pygame.mixer.Sound(buffer=buf)


def _square(f: float):
    return lambda t, p: 1.0 if math.sin(math.tau * f * t) >= 0 else -1.0


def _saw(f: float):
    return lambda t, p: 2.0 * ((f * t) % 1.0) - 1.0


def _sine(f: float):
    return lambda t, p: math.sin(math.tau * f * t)


def _noise():
    return lambda t, p: random.uniform(-1.0, 1.0)


def _sweep(f0: float, f1: float, wave="sine"):
    def fn(t, p):
        f = f0 + (f1 - f0) * p
        ph = math.tau * f * t
        if wave == "saw":
            return 2.0 * ((f * t) % 1.0) - 1.0
        if wave == "square":
            return 1.0 if math.sin(ph) >= 0 else -1.0
        return math.sin(ph)

    return fn


def _boom(depth: float = 1.0):
    def fn(t, p):
        rumble = math.sin(math.tau * (90 - 70 * p) * t)
        crack = random.uniform(-1.0, 1.0) * (1.0 - p) ** 0.5
        body = math.sin(math.tau * (200 - 150 * p) * t) * 0.4
        return (rumble * 0.6 + crack * 0.6 + body) * depth

    return fn


class MusicPlayer:
    """Streams local audio files via pygame.mixer.music."""

    def __init__(self, music_dir: Path | None = None, volume: float = 0.45) -> None:
        self.music_dir = music_dir or _project_music_dir()
        self.volume = volume
        self.enabled = True
        self.tracks: list[Path] = []
        self.index = 0
        self.current_name = ""
        self._started = False
        self._end_event = pygame.USEREVENT + 17
        pygame.mixer.music.set_endevent(self._end_event)
        self.reload()

    def reload(self) -> None:
        self.music_dir.mkdir(parents=True, exist_ok=True)
        found = [
            p for p in sorted(self.music_dir.iterdir())
            if p.is_file() and p.suffix.lower() in AUDIO_EXTS and not p.name.startswith(".")
        ]
        # Prefer Domination / Hollow style names first, then the rest.
        ordered: list[Path] = []
        used = set()
        for hint in PREFERRED_TRACKS:
            for p in found:
                if hint in p.stem.lower() and p not in used:
                    ordered.append(p)
                    used.add(p)
                    break
        for p in found:
            if p not in used:
                ordered.append(p)
        self.tracks = ordered

    @property
    def available(self) -> bool:
        return bool(self.tracks)

    @property
    def end_event(self) -> int:
        return self._end_event

    def start(self) -> None:
        if not self.tracks:
            return
        self._play_index(self.index)
        self._started = True

    def _play_index(self, idx: int) -> None:
        if not self.tracks:
            return
        self.index = idx % len(self.tracks)
        path = self.tracks[self.index]
        self.current_name = path.stem
        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(self.volume if self.enabled else 0.0)
            pygame.mixer.music.play()
        except pygame.error as exc:
            print(f"[music] could not play {path.name}: {exc}")
            # Skip broken file
            if len(self.tracks) > 1:
                self.tracks.pop(self.index)
                if self.tracks:
                    self._play_index(self.index % len(self.tracks))

    def next_track(self) -> None:
        if not self.tracks:
            return
        self._play_index(self.index + 1)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == self._end_event:
            self.next_track()

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        if not self.tracks:
            return
        if enabled:
            pygame.mixer.music.set_volume(self.volume)
            if self._started and not pygame.mixer.music.get_busy():
                # resume or restart
                try:
                    pygame.mixer.music.unpause()
                except pygame.error:
                    self.start()
            else:
                try:
                    pygame.mixer.music.unpause()
                except pygame.error:
                    pass
        else:
            pygame.mixer.music.pause()

    def toggle(self) -> bool:
        self.set_enabled(not self.enabled)
        return self.enabled


class Audio:
    """Synthesized SFX + optional disk-based music playlist."""

    def __init__(self) -> None:
        if not pygame.mixer.get_init():
            pygame.mixer.init(SAMPLE_RATE, -16, 2, 1024)
        pygame.mixer.set_num_channels(32)
        self.enabled = True
        self.music = MusicPlayer()

        self.vulcan = _render(45, 0.16, _square(760), release=2.5)
        self.spread = _render(70, 0.15, _sweep(520, 300, "square"), release=2.0)
        self.lance = _render(140, 0.15, _sweep(1200, 220, "saw"), release=1.6)
        self.swarm = _render(120, 0.16, _sweep(180, 520, "saw"), release=1.4)

        self.hit = _render(45, 0.13, _noise(), release=3.0)
        self.pop = _render(180, 0.30, _boom(0.8), release=1.6)
        self.explode = _render(420, 0.42, _boom(1.0), release=1.2)
        self.mega = _render(1100, 0.55, _boom(1.2), release=0.7)
        self.boss_hit = _render(70, 0.22, _sweep(220, 90, "square"), release=2.0)

        self.bomb = _render(900, 0.5, _sweep(420, 40, "saw"), release=0.9)
        self.dash = _render(160, 0.18, _sweep(900, 240, "sine"), release=1.5)
        self.overdrive = _render(600, 0.3, _sweep(220, 900, "saw"), release=0.8)
        self.pickup = _render(200, 0.24, _sweep(600, 1500, "sine"), release=1.2)
        self.hurt = _render(300, 0.32, _sweep(300, 60, "square"), release=1.1)
        self.warn = _render(500, 0.28, _sweep(400, 700, "square"), release=0.6)
        self.select = _render(60, 0.16, _sine(880), release=2.0)
        self.clear = _render(700, 0.3, _sweep(300, 1200, "sine"), release=0.8)

    def play(self, sound: pygame.mixer.Sound, volume: float = 1.0) -> None:
        if not self.enabled:
            return
        ch = pygame.mixer.find_channel(True)
        if ch is not None:
            ch.set_volume(volume)
            ch.play(sound)

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self.music.set_enabled(enabled)

    def toggle(self) -> bool:
        self.set_enabled(not self.enabled)
        return self.enabled
