#!/usr/bin/env python3
"""Capture short action clips from Nova Lance for the GitHub README."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nova_lance.game import Game, Mode, WeaponType  # noqa: E402
from nova_lance.levels import LEVELS  # noqa: E402

MEDIA = ROOT / "media"
FPS = 30
SECONDS = 5
FRAMES = FPS * SECONDS


def encode(clip_dir: Path, stem: str) -> None:
    pattern = str(clip_dir / "frame_%04d.png")
    mp4 = MEDIA / f"{stem}.mp4"
    gif = MEDIA / f"{stem}.gif"
    palette = clip_dir / "palette.png"

    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern,
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
            "-movflags", "+faststart", str(mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern,
            "-vf", "fps=15,scale=640:-1:flags=lanczos,palettegen=stats_mode=diff",
            str(palette),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-framerate", str(FPS), "-i", pattern,
            "-i", str(palette),
            "-lavfi", "fps=15,scale=640:-1:flags=lanczos[x];[x][1:v]paletteuse=dither=bayer:bayer_scale=5",
            "-loop", "0", str(gif),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # keep a poster frame
    shutil.copy(clip_dir / "frame_0015.png", MEDIA / f"{stem}.png")
    print(f"  wrote {mp4.name} + {gif.name}")


def save_frame(g: Game, clip_dir: Path, i: int) -> None:
    g.draw()
    pygame.image.save(g.frame, str(clip_dir / f"frame_{i:04d}.png"))


def tick(g: Game, dt: float = 1 / FPS) -> None:
    g.fx.hitstop = 0
    g.update(dt)


def capture_title(g: Game, clip_dir: Path) -> None:
    g.mode = Mode.TITLE
    for i in range(FRAMES):
        g.t += 1 / FPS
        g.title_bg.update(1 / FPS, 140)
        save_frame(g, clip_dir, i)


def capture_combat(g: Game, clip_dir: Path) -> None:
    g.start_level(0)
    g.mode = Mode.PLAY
    g.intro_t = 0
    g.enemies.clear()
    g._spawn_wave("mixed_flight")
    g._spawn_wave("circle_patrol")
    g._spawn_wave("tank_row")
    for e in g.enemies:
        e.x -= 380
    g.player.x, g.player.y = 240, 320
    g.player.weapon = WeaponType.SPREAD
    g.player.levels[WeaponType.SPREAD] = 2
    g.player.invuln = 99
    for i in range(FRAMES):
        g.player.fire_cd = 0
        if i % 2 == 0:
            g._fire()
        if i % 18 == 0 and g.enemies:
            # keep action dense
            for en in list(g.enemies)[:2]:
                g._kill_enemy(en)
        if i % 25 == 0:
            g._spawn_wave("jet_vee")
            for e in g.enemies[-3:]:
                e.x = min(e.x, 1100)
        g.player.y = 300 + 80 * __import__("math").sin(i / 10)
        tick(g)
        save_frame(g, clip_dir, i)


def capture_bombs(g: Game, clip_dir: Path) -> None:
    g.start_level(1)
    g.mode = Mode.PLAY
    g.enemies.clear()
    g._spawn_wave("tank_convoy")
    g._spawn_wave("mixed_flight")
    for e in g.enemies:
        e.x -= 450
    g.player.x, g.player.y = 280, 220
    g.player.ordnance = 20
    g.player.invuln = 99
    g.player.weapon = WeaponType.LANCE
    for i in range(FRAMES):
        g.player.fire_cd = 0
        g._fire()
        if i in (10, 35, 70, 105):
            g.player.drop_cd = 0
            g._drop_air_bomb()
        if i == 90:
            g.player.bombs = 2
            g._bomb()
        g.player.x = 260 + (i % 40)
        tick(g)
        save_frame(g, clip_dir, i)


def capture_boss(g: Game, clip_dir: Path) -> None:
    g.start_level(4)  # solar core final vibe
    g.mode = Mode.PLAY
    g.enemies.clear()
    g.mid_cleared = True
    g._start_boss(mid=False)
    assert g.boss is not None
    g.boss.entering = False
    g.boss.x = 980
    g.boss.y = 360
    g.player.x, g.player.y = 220, 340
    g.player.weapon = WeaponType.SWARM
    g.player.levels[WeaponType.SWARM] = 3
    g.player.invuln = 99
    g.player.overdrive = 4.0
    for i in range(FRAMES):
        g.player.fire_cd = 0
        g._fire()
        if g.boss and g.boss.dying <= 0:
            g._damage_boss(3)
        if i == 100 and g.boss:
            g.boss.hp = 1
        tick(g)
        save_frame(g, clip_dir, i)


SCENES = [
    ("01-title", capture_title),
    ("02-jet-combat", capture_combat),
    ("03-ag-bombs", capture_bombs),
    ("04-final-boss", capture_boss),
]


def main() -> None:
    MEDIA.mkdir(exist_ok=True)
    tmp = MEDIA / "_frames"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir()

    print("Capturing Nova Lance media…")
    g = Game()
    for stem, fn in SCENES:
        print(f"- {stem}")
        clip_dir = tmp / stem
        clip_dir.mkdir()
        fn(g, clip_dir)
        encode(clip_dir, stem)

    shutil.rmtree(tmp)
    pygame.quit()
    print("Done →", MEDIA)


if __name__ == "__main__":
    main()
