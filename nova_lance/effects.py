"""Explosion / particle / bloom engine.

Bright elements are drawn twice: once crisply on the main surface and once on a
half-resolution `glow` buffer that gets blurred and added back on top. That
blur pass is what produces the bloom, so anything drawn to `glow` reads as
light rather than paint.
"""

from __future__ import annotations

import math
import random

import pygame

MAX_PARTICLES = 2600

FIRE_RAMP = (
    (255, 255, 244),
    (255, 246, 186),
    (255, 214, 106),
    (255, 166, 52),
    (247, 108, 32),
    (200, 62, 26),
    (128, 38, 24),
    (72, 26, 22),
)
SMOKE_RAMP = (
    (128, 122, 120),
    (100, 96, 96),
    (76, 74, 76),
    (54, 54, 58),
    (38, 38, 44),
)


class GlowCache:
    """Pre-tinted additive radial sprites, bucketed by radius."""

    SIZES = (4, 7, 11, 16, 23, 32, 44, 60, 82, 112, 152, 208)

    def __init__(self) -> None:
        self._cache: dict[tuple[int, tuple[int, int, int]], pygame.Surface] = {}

    def bucket(self, radius: float) -> int:
        for s in self.SIZES:
            if radius <= s:
                return s
        return self.SIZES[-1]

    def get(self, radius: float, color: tuple[int, int, int]) -> pygame.Surface:
        size = self.bucket(radius)
        key = (size, color)
        surf = self._cache.get(key)
        if surf is None:
            surf = self._build(size, color)
            self._cache[key] = surf
        return surf

    @staticmethod
    def _build(r: int, color: tuple[int, int, int]) -> pygame.Surface:
        d = r * 2
        s = pygame.Surface((d, d))
        steps = 14
        for i in range(steps, 0, -1):
            t = i / steps
            inten = (1.0 - t) ** 1.8
            col = (int(color[0] * inten), int(color[1] * inten), int(color[2] * inten))
            pygame.draw.circle(s, col, (r, r), max(1, int(r * t)))
        return s


class SmokeCache:
    SIZES = (12, 20, 30, 44, 64, 92, 130)

    def __init__(self) -> None:
        self._cache: dict[tuple[int, tuple[int, int, int]], pygame.Surface] = {}

    def get(self, radius: float, color: tuple[int, int, int]) -> pygame.Surface:
        size = next((s for s in self.SIZES if radius <= s), self.SIZES[-1])
        key = (size, color)
        surf = self._cache.get(key)
        if surf is None:
            d = size * 2
            surf = pygame.Surface((d, d), pygame.SRCALPHA)
            steps = 9
            for i in range(steps, 0, -1):
                t = i / steps
                a = int(150 * (1.0 - t) ** 1.4)
                pygame.draw.circle(surf, (*color, a), (size, size), max(1, int(size * t)))
            self._cache[key] = surf
        return surf


class Particle:
    __slots__ = (
        "kind",
        "x",
        "y",
        "vx",
        "vy",
        "life",
        "max_life",
        "size",
        "grow",
        "color",
        "drag",
        "spin",
        "angle",
        "ramp",
    )

    def __init__(
        self,
        kind: str,
        x: float,
        y: float,
        vx: float,
        vy: float,
        life: float,
        size: float,
        color=(255, 255, 255),
        grow: float = 0.0,
        drag: float = 0.94,
        spin: float = 0.0,
        ramp=None,
    ) -> None:
        self.kind = kind
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.size = size
        self.grow = grow
        self.color = color
        self.drag = drag
        self.spin = spin
        self.angle = random.uniform(0, math.tau)
        self.ramp = ramp


class Ring:
    __slots__ = ("x", "y", "r", "max_r", "life", "max_life", "color", "width", "speed")

    def __init__(self, x, y, max_r, life, color, width=4, start_r=6.0):
        self.x = x
        self.y = y
        self.r = start_r
        self.max_r = max_r
        self.life = life
        self.max_life = life
        self.color = color
        self.width = width


class Beam:
    """Short-lived additive line, used for tracers and lance hits."""

    __slots__ = ("x1", "y1", "x2", "y2", "life", "max_life", "color", "width")

    def __init__(self, x1, y1, x2, y2, life, color, width=3):
        self.x1, self.y1, self.x2, self.y2 = x1, y1, x2, y2
        self.life = life
        self.max_life = life
        self.color = color
        self.width = width


class Floater:
    __slots__ = ("x", "y", "text", "color", "life", "max_life", "scale")

    def __init__(self, x, y, text, color, life=0.85, scale=1.0):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = life
        self.max_life = life
        self.scale = scale


class Afterimage:
    __slots__ = ("surf", "x", "y", "life", "max_life", "tint")

    def __init__(self, surf, x, y, life, tint):
        self.surf = surf
        self.x = x
        self.y = y
        self.life = life
        self.max_life = life
        self.tint = tint


class FX:
    def __init__(self, width: int, height: int) -> None:
        self.w = width
        self.h = height
        self.gw = width // 2
        self.gh = height // 2
        self.glow = pygame.Surface((self.gw, self.gh))
        self.blur_small = pygame.Surface((self.gw // 4, self.gh // 4))
        self.glow_cache = GlowCache()
        self.smoke_cache = SmokeCache()

        self.particles: list[Particle] = []
        self.rings: list[Ring] = []
        self.beams: list[Beam] = []
        self.floaters: list[Floater] = []
        self.afterimages: list[Afterimage] = []

        self.shake = 0.0
        self.shake_decay = 6.0
        self.hitstop = 0.0
        self.flash = 0.0
        self.flash_color = (255, 255, 255)
        self.chroma = 0.0

    # -- lifecycle ---------------------------------------------------------
    def clear(self) -> None:
        self.particles.clear()
        self.rings.clear()
        self.beams.clear()
        self.floaters.clear()
        self.afterimages.clear()
        self.shake = self.hitstop = self.flash = self.chroma = 0.0

    def _add(self, p: Particle) -> None:
        if len(self.particles) >= MAX_PARTICLES:
            del self.particles[: len(self.particles) // 8]
        self.particles.append(p)

    def update(self, dt: float) -> None:
        if self.hitstop > 0:
            self.hitstop = max(0.0, self.hitstop - dt)
            return
        self.shake = max(0.0, self.shake - self.shake * self.shake_decay * dt - 6 * dt)
        self.flash = max(0.0, self.flash - dt * 3.4)
        self.chroma = max(0.0, self.chroma - dt * 2.5)

        alive: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            d = p.drag ** (dt * 60)
            p.vx *= d
            p.vy *= d
            if p.kind == "smoke":
                p.vy -= 14 * dt
            elif p.kind == "debris":
                p.vy += 240 * dt
                p.angle += p.spin * dt
            elif p.kind == "ember":
                p.vy += 90 * dt
            p.size += p.grow * dt
            alive.append(p)
        self.particles = alive

        for r in self.rings:
            r.life -= dt
            t = 1.0 - r.life / r.max_life
            r.r = r.max_r * (1.0 - (1.0 - t) ** 2.2)
        self.rings = [r for r in self.rings if r.life > 0]

        for b in self.beams:
            b.life -= dt
        self.beams = [b for b in self.beams if b.life > 0]

        for f in self.floaters:
            f.life -= dt
            f.y -= 46 * dt
        self.floaters = [f for f in self.floaters if f.life > 0]

        for a in self.afterimages:
            a.life -= dt
        self.afterimages = [a for a in self.afterimages if a.life > 0]

    # -- emitters ----------------------------------------------------------
    def explode(
        self,
        x: float,
        y: float,
        scale: float = 1.0,
        tint: tuple[int, int, int] = (255, 150, 60),
        debris_color: tuple[int, int, int] = (90, 100, 120),
    ) -> None:
        """Deliberately oversized enemy death explosion."""
        s = scale
        self.flash_burst(x, y, 90 * s, (255, 240, 200))

        self.rings.append(Ring(x, y, 150 * s, 0.42, (255, 235, 190), width=max(2, int(4 * s))))
        self.rings.append(Ring(x, y, 260 * s, 0.62, tint, width=max(2, int(3 * s))))
        if s >= 1.2:
            self.rings.append(Ring(x, y, 380 * s, 0.85, (255, 120, 60), width=2))

        for _ in range(int(16 * s) + 8):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(30, 260) * s
            self._add(
                Particle(
                    "fire",
                    x + random.uniform(-12, 12) * s,
                    y + random.uniform(-12, 12) * s,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    random.uniform(0.42, 0.95) * (0.7 + 0.5 * s),
                    random.uniform(16, 46) * s,
                    grow=random.uniform(30, 110) * s,
                    drag=0.90,
                    ramp=FIRE_RAMP,
                )
            )

        for _ in range(int(26 * s) + 12):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(180, 720) * s
            self._add(
                Particle(
                    "spark",
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    random.uniform(0.18, 0.55),
                    random.uniform(2, 5),
                    color=random.choice(((255, 250, 220), (255, 210, 120), tint)),
                    drag=0.93,
                )
            )

        for _ in range(int(10 * s) + 5):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(90, 380) * s
            self._add(
                Particle(
                    "debris",
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd - 60,
                    random.uniform(0.6, 1.4),
                    random.uniform(3, 9) * (0.8 + 0.4 * s),
                    color=debris_color,
                    drag=0.985,
                    spin=random.uniform(-14, 14),
                )
            )

        for _ in range(int(9 * s) + 4):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(20, 120) * s
            self._add(
                Particle(
                    "smoke",
                    x + random.uniform(-16, 16) * s,
                    y + random.uniform(-16, 16) * s,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    random.uniform(0.9, 1.9),
                    random.uniform(18, 40) * s,
                    grow=random.uniform(40, 90) * s,
                    drag=0.96,
                    ramp=SMOKE_RAMP,
                )
            )

        self.punch(6.5 * s, 0.03 if s < 1.4 else 0.055)
        self.chroma = min(1.0, self.chroma + 0.25 * s)

    def mega_explode(self, x: float, y: float, scale: float = 2.6) -> None:
        """Boss death / smart bomb — screen-dominating."""
        self.explode(x, y, scale, (255, 190, 90))
        for i in range(5):
            self.rings.append(
                Ring(x, y, 300 + i * 190, 0.7 + i * 0.16, (255, 220 - i * 24, 150 - i * 20), width=6 - i)
            )
        for _ in range(90):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(200, 1000)
            self._add(
                Particle(
                    "spark",
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    random.uniform(0.3, 0.9),
                    random.uniform(2, 6),
                    color=(255, 240, 200),
                    drag=0.96,
                )
            )
        self.whiteout(0.95, (255, 245, 220))
        self.punch(26, 0.10)

    def flash_burst(self, x: float, y: float, radius: float, color) -> None:
        self._add(
            Particle("fire", x, y, 0, 0, 0.16, radius, color=color, grow=radius * 2.2, drag=1.0)
        )

    def impact(self, x: float, y: float, color, n: int = 7) -> None:
        for _ in range(n):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(60, 320)
            self._add(
                Particle(
                    "spark",
                    x,
                    y,
                    math.cos(ang) * spd,
                    math.sin(ang) * spd,
                    random.uniform(0.1, 0.28),
                    random.uniform(1.5, 3.4),
                    color=color,
                )
            )
        self.flash_burst(x, y, 14, color)

    def muzzle(self, x: float, y: float, ang: float, color) -> None:
        self.flash_burst(x, y, 18, color)
        for _ in range(4):
            a = ang + random.uniform(-0.35, 0.35)
            spd = random.uniform(120, 380)
            self._add(
                Particle(
                    "spark",
                    x,
                    y,
                    math.cos(a) * spd,
                    math.sin(a) * spd,
                    0.1,
                    random.uniform(1.5, 3),
                    color=color,
                )
            )

    def thruster(self, x: float, y: float, color, power: float = 1.0, facing: int = -1) -> None:
        # facing -1 = exhaust to the left (player), +1 = exhaust to the right (enemy jets)
        self._add(
            Particle(
                "fire",
                x,
                y,
                facing * random.uniform(120, 260) * power,
                random.uniform(-26, 26),
                random.uniform(0.12, 0.26),
                random.uniform(5, 11) * power,
                grow=18,
                color=color,
                ramp=FIRE_RAMP,
            )
        )

    def ember(self, x: float, y: float, color) -> None:
        self._add(
            Particle(
                "ember",
                x,
                y,
                random.uniform(-40, 40),
                random.uniform(-40, 40),
                random.uniform(0.2, 0.5),
                random.uniform(1.5, 3),
                color=color,
            )
        )

    def trail(self, x: float, y: float, color, size: float = 3.0) -> None:
        self._add(
            Particle("spark", x, y, random.uniform(-20, 20), random.uniform(-20, 20), 0.16, size, color=color)
        )

    def beam(self, x1, y1, x2, y2, color, width=3, life=0.09) -> None:
        self.beams.append(Beam(x1, y1, x2, y2, life, color, width))

    def floater(self, x, y, text, color, scale=1.0) -> None:
        self.floaters.append(Floater(x, y, text, color, scale=scale))

    def afterimage(self, surf: pygame.Surface, x: float, y: float, tint=(90, 200, 255)) -> None:
        self.afterimages.append(Afterimage(surf, x, y, 0.24, tint))

    def punch(self, amount: float, stop: float = 0.0) -> None:
        self.shake = min(46.0, max(self.shake, amount))
        if stop:
            self.hitstop = max(self.hitstop, stop)

    def whiteout(self, amount: float, color=(255, 255, 255)) -> None:
        self.flash = max(self.flash, amount)
        self.flash_color = color

    def shake_offset(self) -> tuple[int, int]:
        if self.shake <= 0.05:
            return 0, 0
        return (
            int(random.uniform(-self.shake, self.shake)),
            int(random.uniform(-self.shake, self.shake) * 0.7),
        )

    # -- rendering ---------------------------------------------------------
    def begin_frame(self) -> pygame.Surface:
        self.glow.fill((0, 0, 0))
        return self.glow

    def draw(self, surf: pygame.Surface, font: pygame.font.Font) -> None:
        glow = self.glow
        gblit = glow.blit
        ADD = pygame.BLEND_ADD

        for a in self.afterimages:
            t = a.life / a.max_life
            img = a.surf.copy()
            img.set_alpha(int(150 * t))
            surf.blit(img, (int(a.x), int(a.y)))
            gblit(img, (int(a.x * 0.5), int(a.y * 0.5)), special_flags=ADD)

        # Smoke sits under the fire, on the main surface only.
        for p in self.particles:
            if p.kind != "smoke":
                continue
            t = 1.0 - p.life / p.max_life
            ramp = p.ramp or SMOKE_RAMP
            col = ramp[min(len(ramp) - 1, int(t * len(ramp)))]
            img = self.smoke_cache.get(p.size, col)
            img.set_alpha(int(190 * (1.0 - t) ** 1.3))
            r = img.get_width() // 2
            surf.blit(img, (int(p.x) - r, int(p.y) - r))

        for p in self.particles:
            k = p.kind
            t = 1.0 - p.life / p.max_life
            if k == "fire":
                ramp = p.ramp
                if ramp:
                    col = ramp[min(len(ramp) - 1, int(t * len(ramp)))]
                else:
                    col = p.color
                img = self.glow_cache.get(p.size, col)
                r = img.get_width() // 2
                surf.blit(img, (int(p.x) - r, int(p.y) - r), special_flags=ADD)
                gr = img.get_width() // 4
                gblit(
                    pygame.transform.scale(img, (r, r)),
                    (int(p.x * 0.5) - gr, int(p.y * 0.5) - gr),
                    special_flags=ADD,
                )
            elif k == "smoke":
                continue
            elif k == "debris":
                col = p.color
                a = p.angle
                s = p.size
                ca, sa = math.cos(a) * s, math.sin(a) * s
                pts = (
                    (p.x + ca, p.y + sa),
                    (p.x - sa * 0.7, p.y + ca * 0.7),
                    (p.x - ca * 0.8, p.y - sa * 0.8),
                )
                pygame.draw.polygon(surf, col, pts)
            else:  # spark / ember
                s = max(1, int(p.size * (1.0 - t * 0.6)))
                col = p.color
                surf.fill(col, (int(p.x), int(p.y), s, s))
                glow.fill(col, (int(p.x * 0.5), int(p.y * 0.5), max(1, s // 2), max(1, s // 2)), ADD)

        for r in self.rings:
            t = r.life / r.max_life
            col = (int(r.color[0] * t), int(r.color[1] * t), int(r.color[2] * t))
            rad = int(r.r)
            if rad < 2:
                continue
            w = max(1, int(r.width * t))
            pygame.draw.circle(surf, col, (int(r.x), int(r.y)), rad, w)
            pygame.draw.circle(glow, col, (int(r.x * 0.5), int(r.y * 0.5)), max(1, rad // 2), w)

        for b in self.beams:
            t = b.life / b.max_life
            col = (int(b.color[0] * t), int(b.color[1] * t), int(b.color[2] * t))
            pygame.draw.line(surf, col, (b.x1, b.y1), (b.x2, b.y2), b.width)
            pygame.draw.line(
                glow,
                col,
                (b.x1 * 0.5, b.y1 * 0.5),
                (b.x2 * 0.5, b.y2 * 0.5),
                max(1, b.width // 2),
            )

        for f in self.floaters:
            t = f.life / f.max_life
            img = font.render(f.text, True, f.color)
            if f.scale != 1.0:
                img = pygame.transform.scale_by(img, f.scale)
            img.set_alpha(int(255 * min(1.0, t * 2.4)))
            surf.blit(img, (int(f.x - img.get_width() / 2), int(f.y)))

    def composite(self, surf: pygame.Surface) -> None:
        """Blur the glow buffer and add it back for bloom."""
        pygame.transform.smoothscale(self.glow, self.blur_small.get_size(), self.blur_small)
        bloom = pygame.transform.smoothscale(self.blur_small, (self.w, self.h))
        surf.blit(bloom, (0, 0), special_flags=pygame.BLEND_ADD)

        if self.flash > 0:
            overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
            overlay.fill((*self.flash_color, int(200 * min(1.0, self.flash))))
            surf.blit(overlay, (0, 0))
