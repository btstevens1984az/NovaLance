"""Parallax backdrops. Each level theme layers sky, nebula, stars and props."""

from __future__ import annotations

import math
import random

import pygame

from .sprites import ellipse_grad, lerp_color, poly_grad


def _vertical_gradient(w: int, h: int, top, bottom) -> pygame.Surface:
    s = pygame.Surface((w, h))
    for y in range(h):
        s.fill(lerp_color(top, bottom, y / max(1, h - 1)), (0, y, w, 1))
    return s


def _nebula(w: int, h: int, colors, blobs: int, seed: int) -> pygame.Surface:
    rnd = random.Random(seed)
    small = pygame.Surface((w // 6, h // 6), pygame.SRCALPHA)
    for _ in range(blobs):
        cx = rnd.randrange(small.get_width())
        cy = rnd.randrange(small.get_height())
        r = rnd.randint(14, 46)
        col = rnd.choice(colors)
        for i in range(r, 0, -3):
            a = int(16 * (1 - i / r))
            pygame.draw.circle(small, (*col, a), (cx, cy), i)
    return pygame.transform.smoothscale(small, (w, h))


def _asteroid(size: int, seed: int, palette) -> pygame.Surface:
    rnd = random.Random(seed)
    s = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size // 2
    pts = []
    for i in range(11):
        ang = i * math.tau / 11
        r = c * rnd.uniform(0.66, 0.98)
        pts.append((c + math.cos(ang) * r, c + math.sin(ang) * r))
    poly_grad(s, pts, palette[2], palette[0], outline=palette[0])
    for _ in range(size // 10):
        rr = rnd.randint(2, max(3, size // 9))
        cx, cy = rnd.randint(rr, size - rr), rnd.randint(rr, size - rr)
        pygame.draw.circle(s, palette[1], (cx, cy), rr)
        pygame.draw.circle(s, palette[0], (cx, cy - 1), max(1, rr - 2))
    return s


class Background:
    """One instance per level; `speed` scales with the level's scroll rate."""

    def __init__(self, theme: str, w: int, h: int) -> None:
        self.theme = theme
        self.w = w
        self.h = h
        self.t = 0.0
        self.off = [0.0, 0.0, 0.0, 0.0]
        self.flash = 0.0
        self.bolt: list[tuple[int, int]] = []
        self.bolt_life = 0.0
        rnd = random.Random(hash(theme) & 0xFFFF)
        self.rnd = rnd

        cfg = THEMES[theme]
        self.cfg = cfg
        self.sky = _vertical_gradient(w, h, cfg["sky_top"], cfg["sky_bottom"])
        self.neb = _nebula(w, h, cfg["nebula"], cfg["nebula_blobs"], hash(theme) & 0xFF)
        self.neb2 = _nebula(w, h, cfg["nebula"], cfg["nebula_blobs"] // 2, (hash(theme) >> 8) & 0xFF)

        self.stars = []
        for depth in (0.25, 0.5, 1.0):
            layer = []
            for _ in range(int(90 * depth) + 40):
                layer.append(
                    [
                        rnd.uniform(0, w),
                        rnd.uniform(0, h),
                        rnd.uniform(0.6, 2.2) * depth + 0.6,
                        depth,
                        rnd.uniform(0.4, 1.0),
                    ]
                )
            self.stars.append(layer)

        self.props: list[list] = []
        if theme == "asteroids":
            self.rocks = [_asteroid(rnd.randint(40, 150), i, cfg["rock_palette"]) for i in range(9)]
            for _ in range(11):
                self._spawn_rock(rnd.uniform(0, w * 1.6))
        elif theme == "canyon":
            self.canyon = self._build_canyon()
        elif theme == "space":
            self.planet = self._build_planet()
        elif theme == "solar":
            self.sun = self._build_sun()
        elif theme == "storm":
            self.clouds = _nebula(w, h, ((90, 40, 150), (40, 20, 80), (140, 80, 200)), 40, 99)

    # -- theme props -------------------------------------------------------
    def _spawn_rock(self, x: float) -> None:
        img = self.rnd.choice(self.rocks)
        scale = self.rnd.uniform(0.35, 1.0)
        img = pygame.transform.rotozoom(img, self.rnd.uniform(0, 360), scale)
        self.props.append([img, x, self.rnd.uniform(-40, self.h), 0.25 + scale * 0.7])

    def _build_planet(self) -> pygame.Surface:
        d = 460
        s = pygame.Surface((d, d), pygame.SRCALPHA)
        ellipse_grad(s, (0, 0, d, d), (86, 120, 190), (10, 18, 44))
        rnd = random.Random(3)
        for _ in range(26):
            cx, cy = rnd.randint(40, d - 40), rnd.randint(40, d - 40)
            if math.hypot(cx - d / 2, cy - d / 2) > d / 2 - 30:
                continue
            rr = rnd.randint(14, 52)
            pygame.draw.circle(s, (46, 78, 130, 90), (cx, cy), rr)
        shade = pygame.Surface((d, d), pygame.SRCALPHA)
        pygame.draw.circle(shade, (0, 0, 12, 190), (int(d * 0.34), int(d * 0.52)), int(d * 0.52))
        s.blit(shade, (0, 0))
        mask = pygame.Surface((d, d), pygame.SRCALPHA)
        pygame.draw.ellipse(mask, (255, 255, 255, 255), (0, 0, d, d))
        s.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        pygame.draw.circle(s, (120, 190, 255, 70), (d // 2, d // 2), d // 2, 6)
        return s

    def _build_canyon(self) -> pygame.Surface:
        w = self.w * 2
        s = pygame.Surface((w, self.h), pygame.SRCALPHA)
        rnd = random.Random(21)
        x = 0
        while x < w:
            bw = rnd.randint(60, 150)
            th = rnd.randint(70, 230)
            bh = rnd.randint(70, 250)
            for top in (True, False):
                height = th if top else bh
                rect = (x, 0, bw - 8, height) if top else (x, self.h - height, bw - 8, height)
                poly_grad(
                    s,
                    [
                        (rect[0], rect[1]),
                        (rect[0] + rect[2], rect[1]),
                        (rect[0] + rect[2], rect[1] + rect[3]),
                        (rect[0], rect[1] + rect[3]),
                    ],
                    (18, 58, 62),
                    (6, 22, 28),
                    outline=(40, 130, 130),
                )
                for wy in range(rect[1] + 10, rect[1] + rect[3] - 10, 16):
                    for wx in range(rect[0] + 8, rect[0] + rect[2] - 10, 14):
                        if rnd.random() < 0.35:
                            col = (90, 240, 220) if rnd.random() < 0.7 else (255, 190, 90)
                            pygame.draw.rect(s, col, (wx, wy, 5, 7))
            x += bw + rnd.randint(20, 70)
        return s

    def _build_sun(self) -> pygame.Surface:
        d = 720
        s = pygame.Surface((d, d), pygame.SRCALPHA)
        for i in range(d // 2, 0, -3):
            t = i / (d / 2)
            col = lerp_color((255, 240, 190), (180, 30, 10), t)
            a = int(240 * (1 - t) ** 1.4)
            pygame.draw.circle(s, (*col, a), (d // 2, d // 2), i)
        return s

    # -- update / draw -----------------------------------------------------
    def update(self, dt: float, speed: float) -> None:
        self.t += dt
        for i, mult in enumerate((0.08, 0.22, 0.55, 1.0)):
            self.off[i] = (self.off[i] + speed * mult * dt) % (self.w * 2)

        for layer_i, layer in enumerate(self.stars):
            depth = (0.25, 0.5, 1.0)[layer_i]
            for st in layer:
                st[0] -= speed * depth * 0.9 * dt
                if st[0] < -4:
                    st[0] += self.w + 8
                    st[1] = self.rnd.uniform(0, self.h)

        if self.theme == "asteroids":
            for p in self.props:
                p[1] -= speed * p[3] * dt
            self.props = [p for p in self.props if p[1] > -260]
            while len(self.props) < 12:
                self._spawn_rock(self.w + self.rnd.uniform(40, 500))

        if self.theme == "storm":
            self.bolt_life = max(0.0, self.bolt_life - dt)
            self.flash = max(0.0, self.flash - dt * 4)
            if self.rnd.random() < dt * 0.9:
                self.flash = 0.55
                x = self.rnd.uniform(0, self.w)
                y = 0.0
                self.bolt = [(int(x), 0)]
                while y < self.h:
                    y += self.rnd.uniform(30, 80)
                    x += self.rnd.uniform(-60, 60)
                    self.bolt.append((int(x), int(y)))
                self.bolt_life = 0.16

    def draw(self, surf: pygame.Surface, glow: pygame.Surface) -> None:
        surf.blit(self.sky, (0, 0))

        o = -self.off[0] % self.w
        surf.blit(self.neb, (o - self.w, 0))
        surf.blit(self.neb, (o, 0))
        o2 = -self.off[1] % self.w
        surf.blit(self.neb2, (o2 - self.w, 0))
        surf.blit(self.neb2, (o2, 0))

        if self.theme == "space":
            px = self.w - 300 - self.off[0] * 0.25 % (self.w * 3)
            surf.blit(self.planet, (int(px), 90))
        elif self.theme == "solar":
            pulse = 1.0 + 0.03 * math.sin(self.t * 1.7)
            img = self.sun
            if pulse != 1.0:
                size = int(img.get_width() * pulse)
                img = pygame.transform.smoothscale(img, (size, size))
            sx = self.w - img.get_width() // 2 - 60
            sy = self.h // 2 - img.get_height() // 2
            surf.blit(img, (int(sx), int(sy)), special_flags=pygame.BLEND_ADD)
            small = pygame.transform.smoothscale(img, (img.get_width() // 4, img.get_height() // 4))
            glow.blit(small, (int(sx * 0.5 + img.get_width() * 0.125), int(sy * 0.5 + img.get_height() * 0.125)),
                      special_flags=pygame.BLEND_ADD)
        elif self.theme == "storm":
            co = -self.off[2] % self.w
            surf.blit(self.clouds, (co - self.w, 0))
            surf.blit(self.clouds, (co, 0))
            if self.bolt_life > 0 and len(self.bolt) > 1:
                pygame.draw.lines(surf, (230, 210, 255), False, self.bolt, 3)
                pygame.draw.lines(surf, (255, 255, 255), False, self.bolt, 1)
                pygame.draw.lines(glow, (200, 180, 255), False, [(x // 2, y // 2) for x, y in self.bolt], 2)
            if self.flash > 0:
                ov = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
                ov.fill((150, 120, 220, int(70 * self.flash)))
                surf.blit(ov, (0, 0))

        for layer_i, layer in enumerate(self.stars):
            for x, y, size, depth, bright in layer:
                v = int(150 + 105 * bright)
                col = (v, v, min(255, v + 24))
                surf.fill(col, (int(x), int(y), int(size), int(size)))

        if self.theme == "asteroids":
            for img, x, y, depth in self.props:
                surf.blit(img, (int(x), int(y)))
        elif self.theme == "canyon":
            co = -self.off[2] % (self.w * 2)
            surf.blit(self.canyon, (co - self.w * 2, 0))
            surf.blit(self.canyon, (co, 0))

        # speed streaks sell the forward motion
        streak = self.cfg["streak"]
        for i in range(26):
            sx = (self.t * (520 + i * 37) + i * 211) % (self.w + 300) - 150
            sy = (i * 97 + 41) % self.h
            ln = 40 + (i % 5) * 26
            pygame.draw.line(surf, streak, (self.w - sx, sy), (self.w - sx - ln, sy), 1)


THEMES = {
    "space": {
        "sky_top": (6, 10, 30),
        "sky_bottom": (14, 20, 52),
        "nebula": ((40, 80, 190), (20, 140, 190), (90, 50, 180)),
        "nebula_blobs": 34,
        "streak": (40, 62, 110),
    },
    "asteroids": {
        "sky_top": (24, 12, 12),
        "sky_bottom": (52, 26, 18),
        "nebula": ((190, 80, 30), (140, 40, 30), (90, 50, 20)),
        "nebula_blobs": 40,
        "rock_palette": ((30, 18, 14), (86, 54, 36), (150, 100, 62)),
        "streak": (110, 60, 34),
    },
    "canyon": {
        "sky_top": (4, 20, 26),
        "sky_bottom": (8, 44, 48),
        "nebula": ((20, 150, 140), (30, 90, 120), (60, 200, 170)),
        "nebula_blobs": 26,
        "streak": (30, 96, 96),
    },
    "storm": {
        "sky_top": (14, 6, 30),
        "sky_bottom": (34, 14, 60),
        "nebula": ((110, 50, 200), (60, 20, 130), (180, 90, 240)),
        "nebula_blobs": 44,
        "streak": (90, 50, 150),
    },
    "solar": {
        "sky_top": (40, 10, 6),
        "sky_bottom": (96, 30, 10),
        "nebula": ((240, 120, 40), (200, 60, 20), (255, 180, 60)),
        "nebula_blobs": 38,
        "streak": (170, 80, 30),
    },
}
