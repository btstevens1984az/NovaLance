"""NOVA LANCE — side-scrolling jet shooter across five escalating levels."""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from enum import Enum, auto

import pygame

from . import sprites
from .audio import Audio
from .background import Background
from .effects import FX
from .levels import LEVELS, Level

W, H = 1280, 720
FPS = 60
TITLE = "NOVA LANCE"

WHITE = (238, 246, 255)
STEEL = (150, 170, 196)
DIM = (86, 104, 134)
CYAN = (72, 214, 255)
AMBER = (255, 176, 60)
ROSE = (255, 92, 120)
LIME = (120, 255, 180)
VIOLET = (206, 120, 255)


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def norm(x, y):
    d = math.hypot(x, y) or 1e-6
    return x / d, y / d


class Mode(Enum):
    TITLE = auto()
    PLAY = auto()
    BOSS = auto()
    INTERMISSION = auto()
    LEVEL_INTRO = auto()
    VICTORY = auto()
    GAME_OVER = auto()
    PAUSE = auto()


class WeaponType(Enum):
    PULSE = 0
    SPREAD = 1
    LANCE = 2
    SWARM = 3


WEAPONS = {
    WeaponType.PULSE: {"name": "PULSE", "color": CYAN, "cd": 0.10},
    WeaponType.SPREAD: {"name": "SPREAD", "color": AMBER, "cd": 0.17},
    WeaponType.LANCE: {"name": "LANCE", "color": ROSE, "cd": 0.24},
    WeaponType.SWARM: {"name": "SWARM", "color": LIME, "cd": 0.30},
}


@dataclass
class Bullet:
    x: float
    y: float
    vx: float
    vy: float
    dmg: int
    color: tuple
    radius: float = 4.0
    friendly: bool = True
    life: float = 3.0
    homing: bool = False
    pierce: int = 0
    lance: bool = False
    length: float = 0.0
    accel: float = 0.0


@dataclass
class AirBomb:
    """Air-to-ground ordnance dropped from the jet onto tanks."""
    x: float
    y: float
    vx: float = 40.0
    vy: float = 80.0
    life: float = 3.0
    radius: float = 10.0
    dmg: int = 40
    splash: float = 110.0


@dataclass
class Enemy:
    kind: str
    x: float
    y: float
    hp: int
    max_hp: int
    radius: float
    score: int
    vx: float = 0.0
    vy: float = 0.0
    t: float = 0.0
    shoot_cd: float = 1.0
    flash: float = 0.0
    contact: int = 1
    data: dict = field(default_factory=dict)
    sprite_key: tuple = ()


@dataclass
class Boss:
    spec: object
    x: float
    y: float
    hp: int
    max_hp: int
    t: float = 0.0
    flash: float = 0.0
    entering: bool = True
    pattern_i: int = 0
    pattern_t: float = 0.0
    fire_t: float = 0.0
    dying: float = 0.0


@dataclass
class Pickup:
    x: float
    y: float
    weapon: WeaponType
    t: float = 0.0
    kind: str = "weapon"  # weapon | shield | bomb


@dataclass
class Player:
    x: float = 260
    y: float = H / 2
    vx: float = 0.0
    vy: float = 0.0
    hp: int = 100
    max_hp: int = 100
    lives: int = 3
    weapon: WeaponType = WeaponType.PULSE
    levels: dict = field(default_factory=lambda: {w: 1 for w in WeaponType})
    bombs: int = 3
    ordnance: int = 8
    fire_cd: float = 0.0
    drop_cd: float = 0.0
    invuln: float = 0.0
    dash_cd: float = 0.0
    dash_t: float = 0.0
    overdrive: float = 0.0
    shield: float = 0.0
    score: int = 0
    combo: int = 0
    combo_t: float = 0.0
    radius: float = 16.0
    bank: float = 0.0


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((W, H))
        self.frame = pygame.Surface((W, H))
        self.clock = pygame.time.Clock()
        self.audio = Audio()
        self.fx = FX(W, H)

        self.font_xs = pygame.font.SysFont("menlo,consolas,monospace", 13)
        self.font = pygame.font.SysFont("menlo,consolas,monospace", 18)
        self.font_md = pygame.font.SysFont("menlo,consolas,monospace", 26, bold=True)
        self.font_lg = pygame.font.SysFont("menlo,consolas,monospace", 46, bold=True)
        self.font_xl = pygame.font.SysFont("menlo,consolas,monospace", 82, bold=True)

        self.mode = Mode.TITLE
        self.t = 0.0
        self.level_i = 0
        self.bg = Background(LEVELS[0].theme, W, H)
        self.title_bg = Background("space", W, H)
        self.intro_t = 0.0
        self.banner = ""
        self.banner_t = 0.0
        self.reset_full()
        # Start playlist if the user dropped tracks into music/
        self.audio.music.start()
        if not self.audio.music.available:
            print(
                "[music] No tracks found. Drop your own Domination.mp3 / Hollow.mp3 "
                "(or any .mp3/.ogg/.wav) into the music/ folder."
            )

    # ------------------------------------------------------------------ setup
    def reset_full(self) -> None:
        self.player = Player()
        self.level_i = 0
        self.start_level(0)

    def start_level(self, idx: int) -> None:
        self.level_i = idx
        lvl = LEVELS[idx]
        self.level = lvl
        self.bg = Background(lvl.theme, W, H)
        self.bullets: list[Bullet] = []
        self.air_bombs: list[AirBomb] = []
        self.enemies: list[Enemy] = []
        self.pickups: list[Pickup] = []
        self.boss: Boss | None = None
        self.mid_cleared = False
        self.boss_kind = ""  # "mid" | "final"
        self.stage_t = 0.0
        self.spawn_t = 0.35
        self.wave_i = 0
        self.fx.clear()
        self.player.x = 260
        self.player.y = H / 2
        self.player.vx = self.player.vy = 0
        self.player.invuln = 2.0
        self.mode = Mode.LEVEL_INTRO
        self.intro_t = 1.8
        self._seed_opening_enemies()

    def _seed_opening_enemies(self) -> None:
        """Light opening pack — jets + one tank."""
        self._spawn_wave("mixed_assault")
        for en in self.enemies:
            en.x -= 420
            en.shoot_cd = random.uniform(0.8, 1.6)

    def announce(self, text: str, dur: float = 2.0) -> None:
        self.banner = text
        self.banner_t = dur

    # --------------------------------------------------------------- input
    def process_events(self) -> None:
        keys = pygame.key.get_pressed()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self._quit()
            self.audio.music.handle_event(e)
            if e.type != pygame.KEYDOWN:
                continue
            k = e.key
            if k == pygame.K_ESCAPE:
                if self.mode in (Mode.PLAY, Mode.BOSS):
                    self.mode = Mode.PAUSE
                elif self.mode == Mode.PAUSE:
                    self.mode = Mode.BOSS if self.boss else Mode.PLAY
                else:
                    self._quit()
            elif k == pygame.K_m:
                on = self.audio.toggle()
                self.announce("AUDIO ON" if on else "AUDIO MUTED", 1.0)
            elif k == pygame.K_n:
                if self.audio.music.available:
                    self.audio.music.next_track()
                    name = self.audio.music.current_name
                    self.announce(f"NOW PLAYING — {name}", 1.6)
                else:
                    self.announce("NO MUSIC FILES IN music/", 1.6)
            elif k == pygame.K_RETURN:
                if self.mode == Mode.TITLE:
                    self.player = Player()
                    self.start_level(0)
                    self.audio.play(self.audio.select)
                elif self.mode in (Mode.GAME_OVER, Mode.VICTORY):
                    self.mode = Mode.TITLE
            elif k == pygame.K_r and self.mode in (Mode.GAME_OVER, Mode.VICTORY, Mode.PAUSE):
                self.player = Player()
                self.start_level(0)
            elif self.mode in (Mode.PLAY, Mode.BOSS):
                if k in (pygame.K_x, pygame.K_LSHIFT, pygame.K_RSHIFT):
                    self._dash()
                elif k in (pygame.K_c, pygame.K_b, pygame.K_LCTRL, pygame.K_RCTRL):
                    self._bomb()
                elif k == pygame.K_z:
                    self._drop_air_bomb()
                elif k == pygame.K_LALT or k == pygame.K_v:
                    self._overdrive()
                elif k == pygame.K_q:
                    self._cycle(-1)
                elif k == pygame.K_e:
                    self._cycle(1)
                elif k in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                    self.player.weapon = list(WeaponType)[k - pygame.K_1]
                    self.audio.play(self.audio.select)

    def _cycle(self, d: int) -> None:
        vals = list(WeaponType)
        self.player.weapon = vals[(self.player.weapon.value + d) % len(vals)]
        self.audio.play(self.audio.select)

    def _dash(self) -> None:
        p = self.player
        if p.dash_cd > 0:
            return
        p.dash_cd = 0.7
        p.dash_t = 0.16
        p.invuln = max(p.invuln, 0.24)
        self.audio.play(self.audio.dash)
        self.fx.punch(4)

    def _overdrive(self) -> None:
        p = self.player
        if p.overdrive > 0 or p.combo < 8:
            return
        p.overdrive = 5.0
        p.combo = 0
        self.audio.play(self.audio.overdrive)
        self.fx.whiteout(0.4, (200, 240, 255))
        self.fx.punch(8)
        self.announce("OVERDRIVE", 1.4)

    def _bomb(self) -> None:
        p = self.player
        if p.bombs <= 0:
            return
        p.bombs -= 1
        self.audio.play(self.audio.bomb)
        self.audio.play(self.audio.mega)
        self.fx.mega_explode(p.x + 120, H / 2, 2.2)
        self.fx.whiteout(0.9, (220, 245, 255))
        self.bullets = [b for b in self.bullets if b.friendly]
        for en in list(self.enemies):
            self._damage_enemy(en, 40, p.x, p.y, big=True)
        if self.boss:
            self._damage_boss(90)
        self.announce("NOVA BURST", 1.2)

    def _drop_air_bomb(self) -> None:
        """Drop an air-to-ground bomb — especially deadly to tanks."""
        p = self.player
        if p.drop_cd > 0 or p.ordnance <= 0:
            return
        p.drop_cd = 0.4
        p.ordnance -= 1
        self.air_bombs.append(
            AirBomb(
                p.x + 8,
                p.y + 18,
                vx=p.vx * 0.35 + 30,
                vy=140,
                dmg=48,
                splash=120,
            )
        )
        self.audio.play(self.audio.swarm, 0.55)
        self.fx.muzzle(p.x + 8, p.y + 18, math.pi / 2, AMBER)

    def _read_movement(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        p = self.player
        ax = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
        ay = (keys[pygame.K_DOWN] or keys[pygame.K_s]) - (keys[pygame.K_UP] or keys[pygame.K_w])

        base = 430
        speed = base * (1.3 if p.dash_t > 0 else 1.0) * (1.15 if p.overdrive > 0 else 1.0)
        # Critically-damped approach to target velocity for a smooth, weighty feel.
        follow = min(1.0, 15 * dt)
        p.vx += (ax * speed - p.vx) * follow
        p.vy += (ay * speed - p.vy) * follow

        if p.dash_t > 0:
            p.x += (1 if p.vx >= 0 else -1) * 260 * dt
        p.x = clamp(p.x + p.vx * dt, 40, W - 120)
        p.y = clamp(p.y + p.vy * dt, 60, H - 40)

        p.bank += (ay * 2.0 - p.bank) * min(1.0, 10 * dt)

        # engine trail
        col = (120, 210, 255) if p.overdrive <= 0 else (255, 220, 140)
        self.fx.thruster(p.x - 40, p.y - 5, col, 1.4 if p.dash_t > 0 else 1.0)
        self.fx.thruster(p.x - 40, p.y + 6, col, 1.4 if p.dash_t > 0 else 1.0)
        if p.dash_t > 0 and random.random() < 0.6:
            self.fx.afterimage(sprites.player_ghost(), p.x - 42, p.y - 25)

        if keys[pygame.K_SPACE]:
            self._fire()

    # -------------------------------------------------------------- firing
    def _fire(self) -> None:
        p = self.player
        if p.fire_cd > 0:
            return
        meta = WEAPONS[p.weapon]
        lvl = p.levels[p.weapon]
        od = p.overdrive > 0
        p.fire_cd = meta["cd"] * (0.6 if od else 1.0) / (1 + 0.12 * (lvl - 1))
        ox, oy = p.x + 44, p.y
        color = meta["color"]
        self.fx.muzzle(ox, oy, 0.0, color)

        if p.weapon == WeaponType.PULSE:
            spread_n = 1 + (lvl - 1)
            for i in range(spread_n):
                off = (i - (spread_n - 1) / 2) * 8
                self.bullets.append(Bullet(ox, oy + off, 1180, 0, 3 + lvl, color, radius=4.5))
            if od:
                self.bullets.append(Bullet(ox, oy - 14, 1180, -60, 3, color, radius=4))
                self.bullets.append(Bullet(ox, oy + 14, 1180, 60, 3, color, radius=4))
            self.audio.play(self.audio.vulcan, 0.5)
        elif p.weapon == WeaponType.SPREAD:
            angles = {1: (-0.18, 0, 0.18), 2: (-0.28, -0.1, 0.1, 0.28),
                      3: (-0.36, -0.18, 0, 0.18, 0.36)}[min(3, lvl)]
            for a in angles:
                self.bullets.append(Bullet(ox, oy, math.cos(a) * 900, math.sin(a) * 900, 2 + lvl, color, radius=4))
            self.audio.play(self.audio.spread, 0.5)
        elif p.weapon == WeaponType.LANCE:
            self.bullets.append(
                Bullet(ox, oy, 1500, 0, 5 + lvl * 2, color, radius=6,
                       pierce=3 + lvl, lance=True, length=90 + 18 * lvl, life=0.7)
            )
            if lvl >= 3:
                self.bullets.append(Bullet(ox, oy - 20, 1500, 0, 4, color, radius=4, pierce=2, lance=True, length=70, life=0.6))
                self.bullets.append(Bullet(ox, oy + 20, 1500, 0, 4, color, radius=4, pierce=2, lance=True, length=70, life=0.6))
            self.audio.play(self.audio.lance, 0.55)
        else:  # SWARM
            n = 2 + lvl
            for i in range(n):
                a = (i - (n - 1) / 2) * 0.5
                self.bullets.append(
                    Bullet(ox, oy, math.cos(a) * 300 + 120, math.sin(a) * 300, 3 + lvl, color,
                           radius=5, homing=True, life=2.4, accel=1500)
                )
            self.audio.play(self.audio.swarm, 0.5)

    # -------------------------------------------------------------- spawning
    def _spawn_wave(self, name: str) -> None:
        lvl = self.level
        hp = lambda base: max(1, round(base * lvl.enemy_hp_mult))
        sm = lvl.enemy_speed_mult
        rx = W + 80
        pal = lvl.palette
        ground_y = H - 70

        def add(kind, x, y, base_hp, score, radius, vx=0.0, vy=0.0, shoot_cd=1.2, **data):
            e = Enemy(
                kind,
                x,
                y,
                hp(base_hp),
                hp(base_hp),
                radius,
                score,
                vx=vx,
                vy=vy,
                shoot_cd=shoot_cd,
                contact=1,
                data=data,
            )
            e.sprite_key = (kind, pal)
            self.enemies.append(e)
            return e

        air_types = ("fighter", "dart", "delta", "blade", "raptor", "scarab")

        if name in ("stream", "jet_stream"):
            y = random.randint(140, H - 160)
            kinds = random.sample(air_types, 3)
            for i, kind in enumerate(kinds):
                add(kind, rx + i * 90, y + (i - 1) * 28, 4, 140, 18, vx=-230 * sm, shoot_cd=2.2)
        elif name in ("vee", "jet_vee"):
            cy = random.randint(200, H - 200)
            kinds = random.sample(air_types, 3)
            for i, kind in enumerate(kinds):
                yy = cy + (i - 1) * 55
                add(kind, rx + abs(i - 1) * 55, yy, 4, 150, 18, vx=-220 * sm, shoot_cd=2.3)
        elif name == "jet_pack":
            cy = random.randint(180, H - 180)
            a, b = random.sample(air_types, 2)
            add(a, rx, cy - 50, 4, 150, 18, vx=-210 * sm, shoot_cd=2.2)
            add(b, rx + 70, cy + 50, 4, 150, 18, vx=-210 * sm, shoot_cd=2.2)
            add("heavy_jet", rx + 150, cy, 12, 340, 26, vx=-130 * sm, shoot_cd=1.8)
        elif name == "mixed_flight":
            # several different silhouettes in one wave
            cy = random.randint(150, H - 180)
            lineup = random.sample(air_types, 4)
            for i, kind in enumerate(lineup):
                add(kind, rx + i * 75, cy + math.sin(i * 1.2) * 70, 4, 150, 18, vx=-210 * sm, shoot_cd=2.3)
        elif name == "circle_patrol":
            # jets that orbit while drifting left
            cy = random.randint(200, H - 200)
            cx = rx + 40
            n = 3
            for i in range(n):
                ang = i * math.tau / n
                add(
                    "circler",
                    cx + math.cos(ang) * 70,
                    cy + math.sin(ang) * 55,
                    5,
                    180,
                    18,
                    vx=-40 * sm,
                    shoot_cd=2.4,
                    orbit=True,
                    orbit_cx=cx,
                    orbit_cy=cy,
                    orbit_r=70,
                    orbit_speed=1.7 + random.uniform(-0.2, 0.3),
                    orbit_angle=ang,
                    drift=-55 * sm,
                )
        elif name == "circle_pair":
            cy = random.randint(180, H - 200)
            for i, kind in enumerate(("raptor", "blade")):
                ang = i * math.pi
                cx = rx + 20
                add(
                    kind,
                    cx + math.cos(ang) * 90,
                    cy + math.sin(ang) * 60,
                    5,
                    170,
                    18,
                    vx=-35 * sm,
                    shoot_cd=2.3,
                    orbit=True,
                    orbit_cx=cx,
                    orbit_cy=cy,
                    orbit_r=90,
                    orbit_speed=1.35,
                    orbit_angle=ang,
                    drift=-50 * sm,
                )
            # escort dart flying straight
            add("dart", rx + 160, cy - 100, 3, 130, 16, vx=-250 * sm, shoot_cd=2.2)
        elif name in ("gunship_line", "heavy_jets"):
            for i in range(2):
                add("heavy_jet", rx + i * 150, 180 + i * 200, 12, 340, 26, vx=-125 * sm, shoot_cd=1.8)
        elif name in ("tank_row", "turret_row"):
            for i in range(2):
                add("tank", rx + i * 180, ground_y, 16, 260, 24, vx=-90 * sm, shoot_cd=2.1, grounded=True)
        elif name == "tank_convoy":
            add("tank", rx, ground_y, 16, 260, 22, vx=-85 * sm, shoot_cd=2.0, grounded=True)
            add("heavy_tank", rx + 140, ground_y, 24, 400, 28, vx=-80 * sm, shoot_cd=1.7, grounded=True)
            add("tank", rx + 280, ground_y, 16, 260, 22, vx=-85 * sm, shoot_cd=2.0, grounded=True)
        elif name == "mixed_assault":
            cy = random.randint(160, 300)
            a, b = random.sample(air_types, 2)
            add(a, rx, cy, 4, 140, 18, vx=-220 * sm, shoot_cd=2.2)
            add(b, rx + 90, cy + 70, 4, 140, 18, vx=-220 * sm, shoot_cd=2.2)
            add("tank", rx + 60, ground_y, 16, 260, 22, vx=-95 * sm, shoot_cd=2.0, grounded=True)
        elif name == "sine_column":
            for i in range(3):
                by = 180 + i * 110
                add("drone", rx + i * 55, by, 4, 150, 16, vx=-150 * sm, shoot_cd=2.4,
                    amp=45, freq=2.0, base_y=by, phase=i * 0.8)
        elif name == "drone_pack":
            cx, cy = rx + 30, random.randint(220, H - 220)
            for i in range(3):
                a = i * math.tau / 3
                by = cy + math.sin(a) * 50
                add("drone", cx + math.cos(a) * 45, by, 4, 140, 16, vx=-160 * sm, shoot_cd=2.5,
                    amp=30, freq=2.6, base_y=by, phase=i)
        elif name == "seeker_swarm":
            for i in range(3):
                add("seeker", rx + i * 70, random.randint(140, H - 140), 5, 180, 15,
                    vx=-95 * sm, shoot_cd=99, seek=180 * sm)
        elif name == "mine_drop":
            for i in range(3):
                add("mine", rx + i * 100, random.randint(160, H - 160), 6, 160, 18,
                    vx=-120 * sm, shoot_cd=99, drift=random.uniform(-40, 40))

    def _spawn_pickup_maybe(self, x: float, y: float) -> None:
        r = random.random()
        if r < 0.12:
            w = random.choice(list(WeaponType))
            self.pickups.append(Pickup(x, y, w, kind="weapon"))
        elif r < 0.16:
            self.pickups.append(Pickup(x, y, WeaponType.PULSE, kind="bomb"))
        elif r < 0.20:
            self.pickups.append(Pickup(x, y, WeaponType.PULSE, kind="shield"))
        elif r < 0.26:
            self.pickups.append(Pickup(x, y, WeaponType.PULSE, kind="ordnance"))

    # -------------------------------------------------------------- update
    def update(self, dt: float) -> None:
        self.t += dt
        if self.banner_t > 0:
            self.banner_t -= dt

        if self.mode == Mode.TITLE:
            self.title_bg.update(dt, 120)
            return
        if self.mode == Mode.PAUSE:
            return

        self.fx.update(dt)
        if self.fx.hitstop > 0:
            return

        if self.mode == Mode.LEVEL_INTRO:
            self.bg.update(dt, self.level.scroll * 0.6)
            self.intro_t -= dt
            if self.intro_t <= 0:
                self.mode = Mode.PLAY
                self.announce(self.level.name, 1.6)
            return

        if self.mode == Mode.INTERMISSION:
            self.bg.update(dt, self.level.scroll)
            self.intro_t -= dt
            self._update_player(dt)
            self._update_bullets(dt)
            self.fx.update(0)
            if self.intro_t <= 0:
                if self.level_i + 1 >= len(LEVELS):
                    self.mode = Mode.VICTORY
                else:
                    self.start_level(self.level_i + 1)
            return

        if self.mode in (Mode.GAME_OVER, Mode.VICTORY):
            self.bg.update(dt, 80)
            return

        # PLAY / BOSS
        self.bg.update(dt, self.level.scroll)
        self._update_player(dt)
        self._update_bullets(dt)
        self._update_air_bombs(dt)
        self._update_enemies(dt)
        self._update_pickups(dt)

        if self.mode == Mode.PLAY:
            self.stage_t += dt
            # Hold regular spawns while waiting for a boss window to clear leftovers
            waiting_mid = (not self.mid_cleared) and self.stage_t >= self.level.mid_at
            waiting_final = self.mid_cleared and self.stage_t >= self.level.duration
            if not waiting_mid and not waiting_final:
                self.spawn_t -= dt
                if self.spawn_t <= 0:
                    self._spawn_wave(self.level.waves[self.wave_i % len(self.level.waves)])
                    self.wave_i += 1
                    self.spawn_t = self.level.spawn_interval * random.uniform(0.9, 1.2)
            if waiting_mid and not self.enemies:
                self._start_boss(mid=True)
            elif waiting_final and not self.enemies:
                self._start_boss(mid=False)
        elif self.mode == Mode.BOSS:
            self._update_boss(dt)

    def _update_player(self, dt: float) -> None:
        p = self.player
        p.fire_cd = max(0.0, p.fire_cd - dt)
        p.drop_cd = max(0.0, p.drop_cd - dt)
        p.dash_cd = max(0.0, p.dash_cd - dt)
        p.dash_t = max(0.0, p.dash_t - dt)
        p.invuln = max(0.0, p.invuln - dt)
        p.overdrive = max(0.0, p.overdrive - dt)
        p.shield = max(0.0, p.shield - dt)
        if p.combo_t > 0:
            p.combo_t -= dt
            if p.combo_t <= 0:
                p.combo = 0
        if self.mode in (Mode.PLAY, Mode.BOSS):
            self._read_movement(dt)

    def _update_bullets(self, dt: float) -> None:
        p = self.player
        out: list[Bullet] = []
        for b in self.bullets:
            if b.homing and b.friendly:
                tgt = self._nearest_target(b.x, b.y)
                if tgt:
                    tx, ty = norm(tgt[0] - b.x, tgt[1] - b.y)
                    b.vx += tx * b.accel * dt
                    b.vy += ty * b.accel * dt
                    sp = math.hypot(b.vx, b.vy)
                    mx = 560
                    if sp > mx:
                        b.vx, b.vy = b.vx / sp * mx, b.vy / sp * mx
                self.fx.trail(b.x, b.y, b.color, 3)
            elif b.friendly and not b.lance:
                self.fx.trail(b.x, b.y, b.color, 2.4)
            b.x += b.vx * dt
            b.y += b.vy * dt
            b.life -= dt
            if b.life <= 0 or b.x < -80 or b.x > W + 120 or b.y < -80 or b.y > H + 80:
                continue

            if b.friendly:
                hit = False
                for en in self.enemies:
                    if abs(b.x - en.x) < en.radius + b.radius and abs(b.y - en.y) < en.radius + b.radius:
                        self._damage_enemy(en, b.dmg, b.x, b.y)
                        self.fx.impact(b.x, b.y, b.color)
                        if b.pierce > 0:
                            b.pierce -= 1
                        else:
                            hit = True
                            break
                if not hit and self.boss and not self.boss.entering:
                    bx, by = self.boss.x, self.boss.y
                    bs = sprites.boss_sprite(self.boss.spec.boss_id)
                    hw, hh = bs.get_width() * 0.42, bs.get_height() * 0.42
                    if abs(b.x - bx) < hw and abs(b.y - by) < hh:
                        self._damage_boss(b.dmg)
                        self.fx.impact(b.x, b.y, b.color)
                        if b.pierce > 0:
                            b.pierce -= 1
                        else:
                            hit = True
                if hit:
                    continue
            else:
                if p.invuln <= 0 and self.mode in (Mode.PLAY, Mode.BOSS):
                    if abs(b.x - p.x) < p.radius + b.radius and abs(b.y - p.y) < p.radius + b.radius:
                        self._hurt(b.dmg * 8)
                        self.fx.impact(b.x, b.y, ROSE)
                        continue
            out.append(b)
        self.bullets = out

    def _nearest_target(self, x, y):
        best = None
        bd = 1e9
        for en in self.enemies:
            d = (en.x - x) ** 2 + (en.y - y) ** 2
            if d < bd:
                bd, best = d, (en.x, en.y)
        if self.boss and not self.boss.entering:
            d = (self.boss.x - x) ** 2 + (self.boss.y - y) ** 2
            if d < bd:
                best = (self.boss.x, self.boss.y)
        return best

    def _update_enemies(self, dt: float) -> None:
        p = self.player
        alive: list[Enemy] = []
        accent = self.level.accent
        for en in self.enemies:
            en.t += dt
            en.flash = max(0.0, en.flash - dt)
            en.shoot_cd -= dt
            d = en.data
            k = en.kind

            if k == "drone":
                en.x += en.vx * dt
                en.y = d["base_y"] + math.sin(en.t * d["freq"] + d["phase"]) * d["amp"]
            elif k == "seeker":
                dx, dy = norm(p.x - en.x, p.y - en.y)
                seek = d.get("seek", 200)
                en.vx += (dx * seek - en.vx) * min(1, 2.2 * dt)
                en.vy += (dy * seek - en.vy) * min(1, 2.2 * dt)
                en.x += en.vx * dt
                en.y += en.vy * dt
                self.fx.trail(en.x + 16, en.y, ROSE, 2)
            elif k == "mine":
                en.x += en.vx * dt
                en.y += d.get("drift", 0) * dt
                if en.y < 90 or en.y > H - 90:
                    d["drift"] = -d.get("drift", 40)
            elif k in ("tank", "heavy_tank", "turret"):
                en.x += en.vx * dt
                en.y = H - 70  # glued to the ground strip
                if random.random() < 0.25:
                    self.fx.ember(en.x + 20, en.y + 18, (120, 100, 70))
            elif d.get("orbit"):
                # Circling jets: orbit a drifting center point
                d["orbit_cx"] = d.get("orbit_cx", en.x) + d.get("drift", -50) * dt
                d["orbit_angle"] = d.get("orbit_angle", 0.0) + d.get("orbit_speed", 1.6) * dt
                r = d.get("orbit_r", 70)
                en.x = d["orbit_cx"] + math.cos(d["orbit_angle"]) * r
                en.y = d.get("orbit_cy", en.y) + math.sin(d["orbit_angle"]) * (r * 0.75)
                en.y = clamp(en.y, 90, H - 110)
                if random.random() < 0.5:
                    self.fx.thruster(en.x + 26, en.y, accent, 0.65, facing=1)
            else:
                # straight / bobbing flight for all jet silhouettes
                en.x += en.vx * dt
                bob = 22 if k in ("dart", "raptor") else 14
                en.y += en.vy * dt + math.sin(en.t * (3.8 if k == "dart" else 2.8)) * bob * dt
                en.y = clamp(en.y, 80, H - 100)
                if random.random() < 0.55:
                    self.fx.thruster(en.x + 30, en.y - 4, accent, 0.75, facing=1)
                    self.fx.thruster(en.x + 30, en.y + 4, accent, 0.75, facing=1)

            # shooting — sparse, readable bullet density
            air = {"jet", "fighter", "interceptor", "dart", "delta", "blade", "raptor", "scarab", "circler"}
            on_screen = -20 < en.x < W + 20
            if on_screen and en.shoot_cd <= 0:
                if k in air:
                    en.shoot_cd = (2.0 if k == "scarab" else 2.3) * random.uniform(0.95, 1.15)
                    self._enemy_aimed(en, 0)
                    if k in ("delta", "scarab") and random.random() < 0.3:
                        self._enemy_aimed(en, 0, spread=0.12)
                elif k in ("heavy_jet", "gunship"):
                    en.shoot_cd = 1.9 * random.uniform(0.95, 1.1)
                    self._enemy_aimed(en, 0)
                    if random.random() < 0.45:
                        self._enemy_aimed(en, 0, spread=0.14)
                elif k in ("tank", "turret"):
                    en.shoot_cd = 2.2 * random.uniform(0.95, 1.1)
                    self._enemy_aimed(en, 0)
                elif k == "heavy_tank":
                    en.shoot_cd = 1.8 * random.uniform(0.95, 1.1)
                    self._enemy_aimed(en, 0)
                    self._enemy_aimed(en, 0, spread=0.16)
                elif k == "drone" and random.random() < 0.4:
                    en.shoot_cd = 2.5
                    self._enemy_aimed(en, 0)

            if en.x < -100:
                continue

            if p.invuln <= 0 and self.mode in (Mode.PLAY, Mode.BOSS):
                if abs(en.x - p.x) < en.radius + p.radius and abs(en.y - p.y) < en.radius + p.radius:
                    self._hurt(14)
                    self._damage_enemy(en, 6, en.x, en.y)
            alive.append(en)
        self.enemies = alive

    def _enemy_shoot(self, en: Enemy) -> None:
        self._enemy_aimed(en, 0)
        if en.kind in ("heavy_jet", "gunship", "heavy_tank"):
            self._enemy_aimed(en, 0, spread=0.14)

    def _enemy_aimed(self, en: Enemy, _u, spread: float = 0.0) -> None:
        p = self.player
        bs = self.level.bullet_speed_mult
        dx, dy = norm(p.x - en.x, p.y - en.y)
        a = math.atan2(dy, dx) + spread
        spd = 320 * bs
        self.bullets.append(
            Bullet(en.x - 10, en.y, math.cos(a) * spd, math.sin(a) * spd, 1, ROSE, radius=5, friendly=False, life=4.0)
        )
        self.audio.play(self.audio.hit, 0.25)

    def _damage_enemy(self, en: Enemy, dmg: int, hx: float, hy: float, big: bool = False) -> None:
        en.hp -= dmg
        en.flash = 0.09
        if en.hp <= 0:
            self._kill_enemy(en)

    def _kill_enemy(self, en: Enemy) -> None:
        if en not in self.enemies:
            return
        self.enemies.remove(en)
        p = self.player
        p.combo += 1
        p.combo_t = 2.4
        mult = 1 + p.combo // 10
        gained = en.score * mult
        p.score += gained
        scale = 0.7 + en.radius / 26
        self.fx.explode(en.x, en.y, scale, tint=(255, 150, 60))
        self.audio.play(self.audio.explode if en.radius > 20 else self.audio.pop, 0.6)
        if mult > 1:
            self.fx.floater(en.x, en.y - 24, f"+{gained} x{mult}", AMBER, scale=1.1)
        self._spawn_pickup_maybe(en.x, en.y)

    # ------------------------------------------------------------- air bombs
    def _update_air_bombs(self, dt: float) -> None:
        ground = H - 64
        keep: list[AirBomb] = []
        for bomb in self.air_bombs:
            bomb.vy += 980 * dt
            bomb.x += bomb.vx * dt
            bomb.y += bomb.vy * dt
            bomb.life -= dt
            self.fx.trail(bomb.x, bomb.y, AMBER, 3.5)

            detonated = False
            # Direct hit on tanks / grounded units first
            for en in list(self.enemies):
                if abs(bomb.x - en.x) < en.radius + bomb.radius and abs(bomb.y - en.y) < en.radius + bomb.radius:
                    detonated = True
                    break
            if bomb.y >= ground:
                detonated = True
            if bomb.life <= 0:
                detonated = True

            if detonated:
                self._detonate_air_bomb(bomb)
            else:
                keep.append(bomb)
        self.air_bombs = keep

    def _detonate_air_bomb(self, bomb: AirBomb) -> None:
        self.fx.explode(bomb.x, bomb.y, 1.5, tint=(255, 170, 60))
        self.fx.punch(8, 0.03)
        self.audio.play(self.audio.explode, 0.7)
        for en in list(self.enemies):
            dist = math.hypot(en.x - bomb.x, en.y - bomb.y)
            if dist <= bomb.splash:
                # Ground units take full blast; airborne take less
                grounded = en.kind in ("tank", "heavy_tank", "turret") or en.data.get("grounded")
                falloff = 1.0 - dist / bomb.splash
                dmg = int(bomb.dmg * (1.35 if grounded else 0.55) * (0.45 + 0.55 * falloff))
                if dmg > 0:
                    self._damage_enemy(en, dmg, bomb.x, bomb.y)
        if self.boss and not self.boss.entering and self.boss.dying <= 0:
            if math.hypot(self.boss.x - bomb.x, self.boss.y - bomb.y) < bomb.splash + 40:
                self._damage_boss(int(bomb.dmg * 0.35))

    # ------------------------------------------------------------- boss
    def _start_boss(self, mid: bool = False) -> None:
        spec = self.level.mid_boss if mid else self.level.boss
        self.boss_kind = "mid" if mid else "final"
        self.boss = Boss(spec, W + 240, H / 2, spec.hp, spec.hp)
        self.mode = Mode.BOSS
        self.bullets = [b for b in self.bullets if b.friendly]
        self.audio.play(self.audio.warn)
        tag = "MID-BOSS" if mid else "FINAL BOSS"
        self.announce(f"{tag} — {spec.name}", 2.6)
        self.fx.punch(6)

    def _update_boss(self, dt: float) -> None:
        b = self.boss
        p = self.player
        b.t += dt
        b.flash = max(0.0, b.flash - dt)

        if b.dying > 0:
            b.dying -= dt
            b.x -= 20 * dt
            if random.random() < 0.7:
                bx = b.x + random.uniform(-120, 120)
                by = b.y + random.uniform(-90, 90)
                self.fx.explode(bx, by, random.uniform(0.8, 1.6))
                self.audio.play(self.audio.explode, 0.5)
                self.fx.punch(6)
            if b.dying <= 0:
                self._boss_defeated()
            return

        if b.entering:
            b.x += (W - 300 - b.x) * min(1.0, 1.4 * dt)
            if b.x <= W - 296:
                b.entering = False
                b.fire_t = 0.6
            return

        b.y = H / 2 + math.sin(b.t * 0.8) * (H * 0.24)
        b.x = W - 300 + math.sin(b.t * 0.5) * 40

        b.pattern_t += dt
        if b.pattern_t > 4.5:
            b.pattern_t = 0
            b.pattern_i = (b.pattern_i + 1) % len(b.spec.patterns)
        pattern = b.spec.patterns[b.pattern_i]

        b.fire_t -= dt
        if b.fire_t <= 0:
            self._boss_fire(pattern)

        if p.invuln <= 0:
            bs = sprites.boss_sprite(b.spec.boss_id)
            if abs(b.x - p.x) < bs.get_width() * 0.4 and abs(b.y - p.y) < bs.get_height() * 0.4:
                self._hurt(20)

    def _boss_fire(self, pattern: str) -> None:
        b = self.boss
        p = self.player
        bsm = self.level.bullet_speed_mult
        ox, oy = b.x - 120, b.y
        rage = 1.0 if b.hp > b.max_hp * 0.4 else 1.35

        def shoot(ang, spd, color=ROSE, r=6, dmg=1):
            self.bullets.append(Bullet(ox, oy, math.cos(ang) * spd, math.sin(ang) * spd, dmg, color, radius=r, friendly=False, life=6.0))

        mid = getattr(b.spec, "is_mid", False)
        if pattern == "aimed_fan":
            b.fire_t = (1.1 if mid else 0.9) / rage
            base = math.atan2(p.y - oy, p.x - ox)
            for i in range(-1, 2):
                shoot(base + i * 0.14, 340 * bsm, ROSE)
        elif pattern == "spiral":
            b.fire_t = 0.12 if mid else 0.09
            arms = 2 if mid else 3
            for a in range(arms):
                ang = b.t * 2.6 + a * math.tau / arms
                shoot(ang, 240 * bsm, AMBER, r=5)
        elif pattern == "ring_burst":
            b.fire_t = (1.35 if mid else 1.15) / rage
            n = 10 if mid else 12
            for i in range(n):
                shoot(i * math.tau / n + b.t, 220 * bsm, VIOLET, r=5)
        elif pattern == "sweep_beam":
            b.fire_t = 0.12
            ang = math.pi + math.sin(b.t * 1.4) * 0.45
            shoot(ang, 400 * bsm, CYAN, r=7)
        elif pattern == "lava_rain":
            b.fire_t = 0.28
            x = random.uniform(220, W - 120)
            self.bullets.append(Bullet(x, -20, random.uniform(-30, 30), 280 * bsm, 1, AMBER, radius=6, friendly=False, life=6))
            if not mid:
                x2 = random.uniform(220, W - 120)
                self.bullets.append(Bullet(x2, -20, random.uniform(-30, 30), 280 * bsm, 1, AMBER, radius=6, friendly=False, life=6))
        elif pattern == "cross_laser":
            b.fire_t = (0.85 if mid else 0.7) / rage
            for a in (0, math.pi / 2, math.pi, -math.pi / 2):
                ang = math.pi + a + b.t * 0.5
                shoot(ang, 300 * bsm, LIME, r=5)
                if not mid:
                    shoot(ang, 380 * bsm, LIME, r=4)
        elif pattern == "wall_gap":
            b.fire_t = (0.95 if mid else 0.8) / rage
            gap = random.randint(2, 6)
            rows = 8
            for i in range(rows):
                if abs(i - gap) <= 1:
                    continue
                y = 80 + i * (H - 160) / (rows - 1)
                self.bullets.append(Bullet(ox, y, -300 * bsm, 0, 1, ROSE, radius=5, friendly=False, life=6))
        elif pattern == "homing_swarm":
            b.fire_t = 1.2
            n = 2 if mid else 3
            for i in range(n):
                a = math.pi + (i - (n - 1) / 2) * 0.28
                self.bullets.append(Bullet(ox, oy, math.cos(a) * 200, math.sin(a) * 200, 1, VIOLET, radius=6,
                                           friendly=False, homing=True, life=2.8, accel=480))
        else:
            b.fire_t = 0.6
            base = math.atan2(p.y - oy, p.x - ox)
            shoot(base, 340 * bsm)
        self.audio.play(self.audio.hit, 0.3)

    def _damage_boss(self, dmg: int) -> None:
        b = self.boss
        if b is None or b.dying > 0 or b.entering:
            return
        b.hp -= dmg
        b.flash = 0.06
        self.audio.play(self.audio.boss_hit, 0.4)
        if b.hp <= 0:
            b.dying = 1.8
            self.fx.punch(12)
            self.audio.play(self.audio.mega)

    def _boss_defeated(self) -> None:
        b = self.boss
        scale = 2.2 if self.boss_kind == "mid" else 3.2
        self.fx.mega_explode(b.x, b.y, scale)
        self.audio.play(self.audio.mega)
        score = (2500 if self.boss_kind == "mid" else 5000) * (self.level_i + 1)
        self.player.score += score
        self.boss = None
        self.bullets = [x for x in self.bullets if x.friendly]
        self.player.bombs = min(5, self.player.bombs + 1)
        self.player.ordnance = min(12, self.player.ordnance + 3)

        if self.boss_kind == "mid":
            self.mid_cleared = True
            self.mode = Mode.PLAY
            self.spawn_t = 1.2
            self.announce(f"{b.spec.name} DOWN — PUSH FORWARD", 2.2)
            self.boss_kind = ""
            return

        self.mode = Mode.INTERMISSION
        self.intro_t = 3.2
        if self.level_i + 1 >= len(LEVELS):
            self.announce("ALL SECTORS CLEARED", 3.0)
        else:
            self.announce(f"SECTOR {self.level_i + 1} CLEARED", 3.0)

    # ------------------------------------------------------------- pickups
    def _update_pickups(self, dt: float) -> None:
        p = self.player
        keep = []
        for pk in self.pickups:
            pk.t += dt
            pk.x -= 90 * dt
            pk.y += math.sin(pk.t * 3) * 20 * dt
            if pk.x < -40:
                continue
            if abs(pk.x - p.x) < 30 and abs(pk.y - p.y) < 30:
                self._collect(pk)
                continue
            keep.append(pk)
        self.pickups = keep

    def _collect(self, pk: Pickup) -> None:
        p = self.player
        self.audio.play(self.audio.pickup)
        if pk.kind == "bomb":
            p.bombs = min(5, p.bombs + 1)
            self.fx.floater(p.x, p.y - 30, "NOVA +1", CYAN)
        elif pk.kind == "ordnance":
            p.ordnance = min(12, p.ordnance + 3)
            self.fx.floater(p.x, p.y - 30, "AG BOMBS +3", AMBER)
        elif pk.kind == "shield":
            p.shield = 6.0
            self.fx.floater(p.x, p.y - 30, "SHIELD", LIME)
        else:
            if pk.weapon == p.weapon:
                p.levels[pk.weapon] = min(3, p.levels[pk.weapon] + 1)
                self.fx.floater(p.x, p.y - 30, WEAPONS[pk.weapon]["name"] + " UP", WEAPONS[pk.weapon]["color"])
            else:
                p.weapon = pk.weapon
                self.fx.floater(p.x, p.y - 30, WEAPONS[pk.weapon]["name"], WEAPONS[pk.weapon]["color"])
        p.score += 250
        self.fx.impact(pk.x, pk.y, WEAPONS[pk.weapon]["color"], 12)

    # -------------------------------------------------------------- damage
    def _hurt(self, dmg: int) -> None:
        p = self.player
        if p.invuln > 0:
            return
        if p.shield > 0:
            p.shield = 0
            p.invuln = 1.0
            self.fx.impact(p.x, p.y, LIME, 20)
            self.fx.punch(6)
            self.audio.play(self.audio.hurt, 0.6)
            return
        p.hp -= dmg
        p.combo = 0
        p.invuln = 1.3
        self.audio.play(self.audio.hurt)
        self.fx.punch(10, 0.03)
        self.fx.whiteout(0.3, (255, 120, 120))
        self.fx.explode(p.x, p.y, 0.7, tint=(255, 90, 90))
        if p.hp <= 0:
            self._player_died()

    def _player_died(self) -> None:
        p = self.player
        p.lives -= 1
        self.fx.mega_explode(p.x, p.y, 1.8)
        self.audio.play(self.audio.mega)
        if p.lives < 0:
            self.mode = Mode.GAME_OVER
            self.announce("MISSION FAILED", 3.0)
        else:
            p.hp = p.max_hp
            p.invuln = 2.4
            p.x, p.y = 260, H / 2
            self.bullets = [b for b in self.bullets if b.friendly]
            self.announce(f"REDEPLOY — {p.lives} LEFT", 1.8)

    # -------------------------------------------------------------- render
    def draw(self) -> None:
        f = self.frame
        glow = self.fx.begin_frame()

        if self.mode == Mode.TITLE:
            self.title_bg.draw(f, glow)
            self._draw_title(f)
            self.fx.composite(f)
            self.screen.blit(f, (0, 0))
            pygame.display.flip()
            return

        self.bg.draw(f, glow)
        self._draw_pickups(f)
        self._draw_enemies(f)
        if self.boss:
            self._draw_boss(f)
        self._draw_bullets(f, glow)
        self._draw_air_bombs(f, glow)
        if self.mode != Mode.INTERMISSION or self.player.hp > 0:
            self._draw_player(f)
        self.fx.draw(f, self.font_xs)
        self.fx.composite(f)

        self._draw_hud(f)
        self._draw_banner(f)

        if self.mode == Mode.LEVEL_INTRO:
            self._draw_level_intro(f)
        elif self.mode == Mode.PAUSE:
            self._center(f, "PAUSED", "ESC resume · R restart · M mute")
        elif self.mode == Mode.GAME_OVER:
            self._center(f, "MISSION FAILED", f"SCORE {self.player.score}   ·   ENTER title · R retry")
        elif self.mode == Mode.VICTORY:
            self._center(f, "VICTORY", f"FINAL SCORE {self.player.score}   ·   ENTER title")

        sx, sy = self.fx.shake_offset()
        if sx or sy:
            self.screen.fill((0, 0, 0))
            self.screen.blit(f, (sx, sy))
        else:
            self.screen.blit(f, (0, 0))
        pygame.display.flip()

    def _draw_player(self, f) -> None:
        p = self.player
        if p.invuln > 0 and int(p.invuln * 22) % 2 == 0 and self.mode != Mode.INTERMISSION:
            return
        bank = int(round(clamp(p.bank, -2, 2)))
        img = sprites.player_jet(bank)
        rect = img.get_rect(center=(int(p.x), int(p.y)))
        if p.overdrive > 0:
            aura = sprites.player_jet(bank).copy()
            aura.fill((255, 180, 80, 0), special_flags=pygame.BLEND_RGBA_ADD)
            f.blit(aura, rect.topleft, special_flags=pygame.BLEND_ADD)
        f.blit(img, rect.topleft)
        if p.shield > 0:
            r = 34 + int(3 * math.sin(self.t * 8))
            a = int(120 * min(1.0, p.shield / 2))
            sh = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(sh, (120, 255, 190, a), (r, r), r, 3)
            f.blit(sh, (int(p.x) - r, int(p.y) - r))

    def _draw_enemies(self, f) -> None:
        for en in self.enemies:
            img = sprites.enemy_sprite(*en.sprite_key)
            if en.flash > 0:
                img = sprites.flashed(img)
            f.blit(img, img.get_rect(center=(int(en.x), int(en.y))).topleft)

    def _draw_boss(self, f) -> None:
        b = self.boss
        img = sprites.boss_sprite(b.spec.boss_id)
        if b.flash > 0:
            img = sprites.flashed(img, 120)
        rect = img.get_rect(center=(int(b.x), int(b.y)))
        if b.entering and int(self.t * 8) % 2 == 0:
            img = img.copy()
            img.set_alpha(200)
        f.blit(img, rect.topleft)

    def _draw_air_bombs(self, f, glow) -> None:
        for bomb in self.air_bombs:
            x, y = int(bomb.x), int(bomb.y)
            # finned bomb body
            pygame.draw.ellipse(f, (50, 54, 66), (x - 6, y - 12, 12, 24))
            pygame.draw.ellipse(f, AMBER, (x - 4, y - 10, 8, 14))
            pygame.draw.polygon(f, (30, 34, 44), [(x - 6, y + 10), (x, y + 16), (x + 6, y + 10)])
            img = self.fx.glow_cache.get(14, AMBER)
            r = img.get_width() // 2
            f.blit(img, (x - r, y - r), special_flags=pygame.BLEND_ADD)

    def _draw_bullets(self, f, glow) -> None:
        ADD = pygame.BLEND_ADD
        for b in self.bullets:
            x, y = int(b.x), int(b.y)
            if b.lance:
                col = b.color
                pygame.draw.line(f, col, (x, y), (x - int(b.length), y), int(b.radius))
                pygame.draw.line(f, (255, 255, 255), (x, y), (x - int(b.length), y), 2)
                pygame.draw.line(glow, col, (x // 2, y // 2), ((x - int(b.length)) // 2, y // 2), max(1, int(b.radius) // 2))
            else:
                img = self.fx.glow_cache.get(b.radius * 2.4, b.color)
                r = img.get_width() // 2
                f.blit(img, (x - r, y - r), special_flags=ADD)
                core = (255, 255, 255) if b.friendly else (255, 220, 220)
                pygame.draw.circle(f, core, (x, y), max(2, int(b.radius * 0.6)))
                gr = img.get_width() // 4
                glow.blit(pygame.transform.scale(img, (r, r)), (x // 2 - gr, y // 2 - gr), special_flags=ADD)

    def _draw_pickups(self, f) -> None:
        for pk in self.pickups:
            color = {"bomb": CYAN, "shield": LIME, "ordnance": AMBER}.get(pk.kind, WEAPONS[pk.weapon]["color"])
            img = sprites.pickup_sprite(color)
            bob = math.sin(pk.t * 4) * 4
            f.blit(img, img.get_rect(center=(int(pk.x), int(pk.y + bob))).topleft)
            label = {"bomb": "N", "shield": "S", "ordnance": "Z"}.get(pk.kind, WEAPONS[pk.weapon]["name"][0])
            t = self.font_xs.render(label, True, (10, 14, 24))
            f.blit(t, t.get_rect(center=(int(pk.x), int(pk.y + bob))).topleft)

    def _draw_hud(self, f) -> None:
        p = self.player
        bar = pygame.Surface((W, 54), pygame.SRCALPHA)
        bar.fill((6, 10, 22, 180))
        f.blit(bar, (0, 0))

        # hull bar
        pygame.draw.rect(f, (30, 40, 60), (20, 16, 260, 18), border_radius=4)
        ratio = max(0.0, p.hp / p.max_hp)
        hc = LIME if ratio > 0.5 else AMBER if ratio > 0.25 else ROSE
        pygame.draw.rect(f, hc, (20, 16, int(260 * ratio), 18), border_radius=4)
        f.blit(self.font_xs.render(f"HULL {max(0, p.hp)}%", True, WHITE), (26, 18))

        f.blit(self.font.render(f"x{max(0, p.lives)}", True, STEEL), (292, 16))
        f.blit(self.font.render(f"NOVA {p.bombs}", True, CYAN), (340, 16))
        f.blit(self.font.render(f"AG {p.ordnance}", True, AMBER), (440, 16))

        score = self.font_md.render(f"{p.score:09d}", True, WHITE)
        f.blit(score, (W // 2 - score.get_width() // 2, 12))
        if p.combo > 1:
            c = self.font.render(f"COMBO x{p.combo}", True, AMBER)
            f.blit(c, (W // 2 - c.get_width() // 2, 40))

        meta = WEAPONS[p.weapon]
        wt = self.font.render(f"{meta['name']} L{p.levels[p.weapon]}", True, meta["color"])
        f.blit(wt, (W - 220, 8))
        # overdrive gauge
        od_ready = p.combo >= 8 or p.overdrive > 0
        og = min(1.0, p.overdrive / 5) if p.overdrive > 0 else min(1.0, p.combo / 8)
        pygame.draw.rect(f, (30, 40, 60), (W - 220, 32, 180, 12), border_radius=3)
        pygame.draw.rect(f, AMBER if od_ready else DIM, (W - 220, 32, int(180 * og), 12), border_radius=3)
        f.blit(self.font_xs.render("OVERDRIVE" if not od_ready else "READY", True, WHITE), (W - 216, 33))

        lvl = self.level
        lt = self.font_xs.render(f"SECTOR {lvl.index}/5  {lvl.name}", True, lvl.accent)
        f.blit(lt, (20, H - 24))

        if self.mode == Mode.BOSS and self.boss and not self.boss.entering:
            b = self.boss
            bw = W - 120
            pygame.draw.rect(f, (40, 12, 20), (60, H - 42, bw, 14), border_radius=4)
            r = max(0.0, b.hp / b.max_hp)
            pygame.draw.rect(f, ROSE, (60, H - 42, int(bw * r), 14), border_radius=4)
            tag = "MID" if self.boss_kind == "mid" else "FINAL"
            nm = self.font_xs.render(f"{tag} — {b.spec.name}", True, WHITE)
            f.blit(nm, (60, H - 60))

        help_t = self.font_xs.render(
            "ARROWS/WASD move · SPACE fire · Z drop bomb · X dash · C nova · N next track · M mute · ESC pause",
            True, DIM,
        )
        f.blit(help_t, (W - help_t.get_width() - 16, H - 24))

    def _draw_banner(self, f) -> None:
        if self.banner_t <= 0:
            return
        a = min(1.0, self.banner_t * 1.6)
        img = self.font_lg.render(self.banner, True, self.level.accent if hasattr(self, "level") else CYAN)
        img.set_alpha(int(255 * a))
        f.blit(img, (W // 2 - img.get_width() // 2, 130))

    def _draw_level_intro(self, f) -> None:
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((4, 8, 20, 150))
        f.blit(ov, (0, 0))
        lvl = self.level
        s1 = self.font_md.render(f"SECTOR {lvl.index}", True, lvl.accent)
        s2 = self.font_xl.render(lvl.name, True, WHITE)
        threat = "▮" * lvl.index + "▯" * (5 - lvl.index)
        s3 = self.font_md.render(f"THREAT {threat}", True, ROSE)
        f.blit(s1, (W // 2 - s1.get_width() // 2, H // 2 - 120))
        f.blit(s2, (W // 2 - s2.get_width() // 2, H // 2 - 70))
        f.blit(s3, (W // 2 - s3.get_width() // 2, H // 2 + 20))

    def _draw_title(self, f) -> None:
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((4, 8, 20, 120))
        f.blit(ov, (0, 0))
        pulse = 0.72 + 0.28 * math.sin(self.t * 2.4)
        title = self.font_xl.render("NOVA LANCE", True, (int(CYAN[0] * pulse), int(CYAN[1] * pulse), 255))
        f.blit(title, (W // 2 - title.get_width() // 2, 150))
        sub = self.font_md.render("A FIVE-SECTOR JET ASSAULT", True, AMBER)
        f.blit(sub, (W // 2 - sub.get_width() // 2, 240))

        if int(self.t * 2.4) % 2 == 0:
            pr = self.font_md.render("PRESS  ENTER  TO  LAUNCH", True, WHITE)
            f.blit(pr, (W // 2 - pr.get_width() // 2, 330))

        lines = [
            "ARROWS / WASD   Fly your jet freely",
            "SPACE           Fire (hold)",
            "Z               Drop air-to-ground bombs on tanks",
            "X / SHIFT       Dash (i-frames + afterimage)",
            "C               Nova burst — screen-clearing blast",
            "V               Overdrive when combo gauge is full",
            "Q / E · 1-4     Pulse · Spread · Lance · Swarm",
            "5 sectors · each has a mid-boss and final boss",
            "M mute  ·  N next track  ·  ESC pause / quit",
        ]
        for i, ln in enumerate(lines):
            img = self.font.render(ln, True, STEEL if i else DIM)
            f.blit(img, (W // 2 - 250, 400 + i * 24))

        if self.audio.music.available:
            now = self.font_xs.render(
                f"NOW PLAYING  {self.audio.music.current_name}",
                True,
                AMBER,
            )
            f.blit(now, (W // 2 - now.get_width() // 2, H - 48))
        else:
            tip = self.font_xs.render(
                "Add Domination.mp3 / Hollow.mp3 to the music/ folder to play your tracks",
                True,
                DIM,
            )
            f.blit(tip, (W // 2 - tip.get_width() // 2, H - 48))

    def _center(self, f, title: str, sub: str) -> None:
        ov = pygame.Surface((W, H), pygame.SRCALPHA)
        ov.fill((4, 8, 20, 170))
        f.blit(ov, (0, 0))
        t = self.font_xl.render(title, True, WHITE)
        s = self.font.render(sub, True, STEEL)
        f.blit(t, (W // 2 - t.get_width() // 2, H // 2 - 60))
        f.blit(s, (W // 2 - s.get_width() // 2, H // 2 + 30))

    # -------------------------------------------------------------- loop
    def _quit(self) -> None:
        pygame.quit()
        sys.exit(0)

    def run(self) -> None:
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.process_events()
            self.update(dt)
            self.draw()


def main() -> None:
    Game().run()


if __name__ == "__main__":
    main()
