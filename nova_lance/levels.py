"""Five escalating levels — each has a mid-boss and a final boss."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class BossSpec:
    boss_id: str
    name: str
    hp: int
    patterns: list[str]
    contact_dmg: int = 2
    is_mid: bool = False


@dataclass
class Level:
    index: int
    name: str
    theme: str
    palette: str
    scroll: float
    mid_at: float             # seconds until mid-boss window opens
    duration: float           # seconds until final-boss window (after mid cleared, clock continues)
    spawn_interval: float
    enemy_hp_mult: float
    enemy_speed_mult: float
    bullet_speed_mult: float
    waves: list[str]
    mid_boss: BossSpec
    boss: BossSpec
    accent: tuple[int, int, int]


LEVELS: list[Level] = [
    Level(
        index=1,
        name="ORBITAL APPROACH",
        theme="space",
        palette="steel",
        scroll=150,
        mid_at=22,
        duration=48,
        spawn_interval=2.4,
        enemy_hp_mult=1.0,
        enemy_speed_mult=1.0,
        bullet_speed_mult=1.0,
        waves=["jet_stream", "mixed_flight", "circle_patrol", "mixed_assault", "tank_row", "jet_vee"],
        accent=(72, 214, 255),
        mid_boss=BossSpec(
            "raider",
            "ORBIT RAIDER",
            160,
            ["aimed_fan", "sweep_beam"],
            is_mid=True,
        ),
        boss=BossSpec(
            "sentinel",
            "AEGIS SENTINEL",
            320,
            ["aimed_fan", "spiral", "sweep_beam"],
        ),
    ),
    Level(
        index=2,
        name="DEBRIS FIELD",
        theme="asteroids",
        palette="rust",
        scroll=180,
        mid_at=24,
        duration=52,
        spawn_interval=2.2,
        enemy_hp_mult=1.25,
        enemy_speed_mult=1.1,
        bullet_speed_mult=1.05,
        waves=["mixed_flight", "tank_convoy", "circle_pair", "heavy_jets", "jet_vee", "circle_patrol"],
        accent=(255, 176, 60),
        mid_boss=BossSpec(
            "scorpion",
            "DEBRIS SCORPION",
            220,
            ["aimed_fan", "ring_burst"],
            is_mid=True,
        ),
        boss=BossSpec(
            "magma",
            "MAGMA COLOSSUS",
            460,
            ["ring_burst", "aimed_fan", "lava_rain"],
        ),
    ),
    Level(
        index=3,
        name="NEON CANYON",
        theme="canyon",
        palette="neon",
        scroll=210,
        mid_at=26,
        duration=56,
        spawn_interval=2.0,
        enemy_hp_mult=1.55,
        enemy_speed_mult=1.2,
        bullet_speed_mult=1.12,
        waves=["tank_row", "jet_pack", "circle_patrol", "mixed_flight", "heavy_jets", "circle_pair"],
        accent=(120, 255, 190),
        mid_boss=BossSpec(
            "bastion",
            "CANYON BASTION",
            300,
            ["cross_laser", "aimed_fan", "wall_gap"],
            is_mid=True,
        ),
        boss=BossSpec(
            "warden",
            "GRID WARDEN",
            640,
            ["cross_laser", "spiral", "aimed_fan", "wall_gap"],
        ),
    ),
    Level(
        index=4,
        name="VIOLET STORM",
        theme="storm",
        palette="void",
        scroll=245,
        mid_at=28,
        duration=60,
        spawn_interval=1.85,
        enemy_hp_mult=1.9,
        enemy_speed_mult=1.35,
        bullet_speed_mult=1.2,
        waves=["jet_pack", "circle_pair", "tank_convoy", "mixed_flight", "circle_patrol", "heavy_jets"],
        accent=(226, 110, 255),
        mid_boss=BossSpec(
            "wraith",
            "STORM WRAITH",
            400,
            ["spiral", "aimed_fan", "homing_swarm"],
            is_mid=True,
        ),
        boss=BossSpec(
            "spectre",
            "STORM SPECTRE",
            900,
            ["spiral", "cross_laser", "aimed_fan", "ring_burst", "wall_gap"],
        ),
    ),
    Level(
        index=5,
        name="SOLAR CORE",
        theme="solar",
        palette="solar",
        scroll=280,
        mid_at=30,
        duration=68,
        spawn_interval=1.7,
        enemy_hp_mult=2.3,
        enemy_speed_mult=1.5,
        bullet_speed_mult=1.3,
        waves=["heavy_jets", "circle_patrol", "tank_convoy", "mixed_flight", "jet_pack", "circle_pair", "tank_row"],
        accent=(255, 226, 120),
        mid_boss=BossSpec(
            "flare",
            "SOLAR FLARE",
            520,
            ["ring_burst", "lava_rain", "aimed_fan"],
            is_mid=True,
        ),
        boss=BossSpec(
            "dreadnought",
            "SOLAR DREADNOUGHT",
            1400,
            ["ring_burst", "cross_laser", "spiral", "aimed_fan", "wall_gap"],
            contact_dmg=3,
        ),
    ),
]
