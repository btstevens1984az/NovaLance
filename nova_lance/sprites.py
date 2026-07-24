"""Procedurally drawn, cached sprites — every pixel is generated at runtime."""

from __future__ import annotations

import math
import random

import pygame

_cache: dict = {}


# ---------------------------------------------------------------------------
# drawing helpers
# ---------------------------------------------------------------------------
def lerp_color(a, b, t):
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


def poly_grad(surf, pts, c_top, c_bot, outline=None, ow=1):
    """Fill a polygon with a vertical gradient (masked), optional outline."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, y0 = int(min(xs)), int(min(ys))
    w = int(max(xs)) - x0 + 2
    h = int(max(ys)) - y0 + 2
    if w <= 1 or h <= 1:
        return
    grad = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(h):
        grad.fill((*lerp_color(c_top, c_bot, i / max(1, h - 1)), 255), (0, i, w, 1))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(mask, (255, 255, 255, 255), [(p[0] - x0, p[1] - y0) for p in pts])
    grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    surf.blit(grad, (x0, y0))
    if outline:
        pygame.draw.polygon(surf, outline, pts, ow)


def ellipse_grad(surf, rect, c_top, c_bot, outline=None):
    x, y, w, h = rect
    if w <= 1 or h <= 1:
        return
    grad = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(h):
        grad.fill((*lerp_color(c_top, c_bot, i / max(1, h - 1)), 255), (0, i, w, 1))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.ellipse(mask, (255, 255, 255, 255), (0, 0, w, h))
    grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    surf.blit(grad, (x, y))
    if outline:
        pygame.draw.ellipse(surf, outline, rect, 1)


def rim_light(surf, pts, color, width=2):
    pygame.draw.lines(surf, color, False, pts, width)


def panel_lines(surf, rect, color, count=4, horizontal=True):
    x, y, w, h = rect
    for i in range(1, count + 1):
        if horizontal:
            yy = y + h * i / (count + 1)
            pygame.draw.line(surf, color, (x, yy), (x + w, yy), 1)
        else:
            xx = x + w * i / (count + 1)
            pygame.draw.line(surf, color, (xx, y), (xx, y + h), 1)


def glow_dot(surf, pos, r, color):
    for i in range(r, 0, -1):
        t = i / r
        c = lerp_color(color, (0, 0, 0), t * 0.75)
        pygame.draw.circle(surf, c, pos, i)


# ---------------------------------------------------------------------------
# player jet
# ---------------------------------------------------------------------------
JET_W, JET_H = 84, 50

BODY_HI = (214, 226, 240)
BODY_LO = (54, 66, 92)
BODY_DARK = (28, 34, 50)
ACCENT = (72, 214, 255)
ACCENT_HOT = (170, 244, 255)
WARN = (255, 158, 54)


def _draw_jet() -> pygame.Surface:
    s = pygame.Surface((JET_W, JET_H), pygame.SRCALPHA)
    cy = 25

    # rear stabilizers
    poly_grad(s, [(20, cy - 4), (2, cy - 22), (12, cy - 20), (28, cy - 3)], (150, 168, 196), (52, 62, 86))
    poly_grad(s, [(20, cy + 4), (2, cy + 22), (12, cy + 20), (28, cy + 3)], (120, 136, 165), (40, 48, 70))

    # main swept wings
    poly_grad(
        s,
        [(52, cy - 5), (24, cy - 24), (8, cy - 22), (18, cy - 8), (34, cy - 2)],
        (198, 212, 232),
        (60, 72, 100),
        outline=(24, 30, 46),
    )
    poly_grad(
        s,
        [(52, cy + 5), (24, cy + 24), (8, cy + 22), (18, cy + 8), (34, cy + 2)],
        (150, 164, 190),
        (40, 50, 74),
        outline=(24, 30, 46),
    )
    # wing accent stripes
    pygame.draw.line(s, ACCENT, (26, cy - 20), (44, cy - 6), 2)
    pygame.draw.line(s, ACCENT, (26, cy + 20), (44, cy + 6), 2)
    pygame.draw.line(s, WARN, (16, cy - 19), (22, cy - 12), 2)
    pygame.draw.line(s, WARN, (16, cy + 19), (22, cy + 12), 2)

    # canards
    poly_grad(s, [(64, cy - 4), (52, cy - 15), (46, cy - 14), (54, cy - 3)], (206, 220, 238), (86, 98, 126))
    poly_grad(s, [(64, cy + 4), (52, cy + 15), (46, cy + 14), (54, cy + 3)], (160, 174, 200), (60, 72, 98))

    # fuselage
    body = [
        (81, cy),
        (62, cy - 8),
        (40, cy - 11),
        (16, cy - 9),
        (6, cy - 6),
        (6, cy + 6),
        (16, cy + 9),
        (40, cy + 11),
        (62, cy + 8),
    ]
    poly_grad(s, body, (232, 240, 250), (44, 54, 78), outline=(18, 24, 38))
    rim_light(s, [(62, cy - 8), (40, cy - 11), (16, cy - 9)], (255, 255, 255), 2)

    # belly shadow + intake
    poly_grad(s, [(58, cy + 7), (22, cy + 9), (18, cy + 4), (56, cy + 3)], (46, 54, 74), (18, 22, 34))
    poly_grad(s, [(46, cy + 8), (30, cy + 9), (30, cy + 4), (46, cy + 4)], (12, 16, 26), (30, 38, 56))

    # panel detail
    pygame.draw.line(s, (30, 38, 56), (24, cy - 5), (60, cy - 5), 1)
    pygame.draw.line(s, (30, 38, 56), (24, cy + 1), (66, cy + 1), 1)
    pygame.draw.line(s, (120, 134, 160), (24, cy - 7), (58, cy - 7), 1)

    # nose sensor + cannon ports
    pygame.draw.polygon(s, (24, 30, 46), [(81, cy), (70, cy - 4), (70, cy + 4)])
    pygame.draw.line(s, WARN, (74, cy), (81, cy), 2)
    pygame.draw.rect(s, (34, 42, 62), (56, cy - 14, 10, 4), border_radius=2)
    pygame.draw.rect(s, (34, 42, 62), (56, cy + 10, 10, 4), border_radius=2)

    # canopy
    ellipse_grad(s, (50, cy - 9, 22, 11), ACCENT_HOT, (16, 92, 140), outline=(190, 240, 255))
    pygame.draw.ellipse(s, (255, 255, 255), (54, cy - 8, 8, 4))

    # engine nozzles
    for oy in (-6, 2):
        pygame.draw.rect(s, (20, 26, 40), (2, cy + oy, 12, 5), border_radius=2)
        pygame.draw.rect(s, (96, 112, 140), (2, cy + oy, 12, 5), 1, border_radius=2)
        pygame.draw.rect(s, (140, 220, 255), (2, cy + oy + 1, 4, 3))

    return s


def player_jet(bank: int = 0) -> pygame.Surface:
    """bank: -2..2 → pitch tilt. Rotations are cached."""
    key = ("jet", bank)
    hit = _cache.get(key)
    if hit is None:
        base = _cache.get(("jet", 0))
        if base is None:
            base = _draw_jet()
            _cache[("jet", 0)] = base
        hit = base if bank == 0 else pygame.transform.rotate(base, -bank * 7)
        _cache[key] = hit
    return hit


def player_ghost() -> pygame.Surface:
    key = "jet_ghost"
    hit = _cache.get(key)
    if hit is None:
        base = player_jet(0).copy()
        base.fill((70, 190, 255, 160), special_flags=pygame.BLEND_RGBA_MULT)
        _cache[key] = base
        hit = base
    return hit


# ---------------------------------------------------------------------------
# enemies
# ---------------------------------------------------------------------------
# (dark, mid, light, accent)
PALETTES = {
    "steel": ((26, 30, 44), (74, 86, 112), (166, 182, 208), (255, 96, 120)),
    "rust": ((38, 22, 16), (112, 62, 34), (206, 132, 68), (255, 176, 60)),
    "neon": ((14, 34, 34), (26, 96, 96), (86, 208, 196), (120, 255, 180)),
    "void": ((26, 16, 44), (72, 42, 118), (162, 122, 226), (226, 110, 255)),
    "solar": ((48, 18, 12), (140, 48, 24), (236, 128, 54), (255, 226, 120)),
}


def _draw_fighter(dark, mid, light, accent) -> pygame.Surface:
    """Standard swept-wing fighter."""
    w, h = 70, 38
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cy = h // 2
    for oy in (-7, 2):
        pygame.draw.rect(s, (18, 22, 34), (w - 18, cy + oy, 16, 6), border_radius=2)
        pygame.draw.rect(s, accent, (w - 8, cy + oy + 1, 7, 4), border_radius=1)
        glow_dot(s, (w - 4, cy + oy + 3), 5, accent)
    poly_grad(s, [(w - 30, cy - 4), (w - 54, 2), (w - 64, 6), (w - 40, cy - 2)], light, dark, outline=dark)
    poly_grad(s, [(w - 30, cy + 4), (w - 54, h - 2), (w - 64, h - 6), (w - 40, cy + 2)], mid, dark, outline=dark)
    pygame.draw.line(s, accent, (w - 52, 5), (w - 36, cy - 4), 2)
    pygame.draw.line(s, accent, (w - 52, h - 5), (w - 36, cy + 4), 2)
    body = [(4, cy), (22, cy - 8), (w - 28, cy - 10), (w - 16, cy - 6), (w - 16, cy + 6), (w - 28, cy + 10), (22, cy + 8)]
    poly_grad(s, body, light, dark, outline=(12, 14, 22))
    rim_light(s, [(22, cy - 8), (w - 28, cy - 10), (w - 16, cy - 6)], (255, 255, 255), 2)
    ellipse_grad(s, (18, cy - 7, 18, 10), (220, 245, 255), accent, outline=(200, 240, 255))
    pygame.draw.rect(s, dark, (0, cy - 2, 10, 4), border_radius=1)
    pygame.draw.rect(s, accent, (0, cy - 1, 4, 2))
    return s


def _draw_dart(dark, mid, light, accent) -> pygame.Surface:
    """Skinny needle interceptor — long and thin."""
    w, h = 78, 26
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cy = h // 2
    poly_grad(s, [(2, cy), (28, cy - 6), (w - 12, cy - 5), (w - 2, cy), (w - 12, cy + 5), (28, cy + 6)], light, dark, outline=dark)
    poly_grad(s, [(40, cy - 5), (58, 2), (52, cy - 1)], mid, dark)
    poly_grad(s, [(40, cy + 5), (58, h - 2), (52, cy + 1)], mid, dark)
    ellipse_grad(s, (22, cy - 5, 16, 10), (240, 250, 255), accent)
    pygame.draw.rect(s, accent, (w - 10, cy - 3, 9, 6), border_radius=1)
    glow_dot(s, (w - 3, cy), 5, accent)
    pygame.draw.rect(s, accent, (0, cy - 1, 8, 2))
    return s


def _draw_delta(dark, mid, light, accent) -> pygame.Surface:
    """Broad delta-wing bomber silhouette."""
    w, h = 76, 50
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cy = h // 2
    poly_grad(s, [(8, cy), (36, 4), (w - 8, cy), (36, h - 4)], light, dark, outline=dark)
    poly_grad(s, [(28, cy - 8), (58, cy - 4), (58, cy + 4), (28, cy + 8)], mid, dark)
    pygame.draw.line(s, accent, (20, cy - 10), (48, cy - 2), 2)
    pygame.draw.line(s, accent, (20, cy + 10), (48, cy + 2), 2)
    ellipse_grad(s, (18, cy - 8, 22, 16), (230, 245, 255), accent, outline=(190, 230, 255))
    pygame.draw.circle(s, (255, 255, 255), (26, cy), 3)
    for oy in (-8, 2):
        pygame.draw.rect(s, (16, 20, 30), (w - 16, cy + oy, 14, 7), border_radius=2)
        pygame.draw.rect(s, accent, (w - 7, cy + oy + 1, 6, 5))
    return s


def _draw_blade(dark, mid, light, accent) -> pygame.Surface:
    """Twin-boom / split-tail attack craft."""
    w, h = 72, 44
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cy = h // 2
    # twin booms
    poly_grad(s, [(24, 6), (w - 6, 4), (w - 2, 14), (28, 16)], light, dark, outline=dark)
    poly_grad(s, [(24, h - 6), (w - 6, h - 4), (w - 2, h - 14), (28, h - 16)], mid, dark, outline=dark)
    # center pod
    poly_grad(s, [(4, cy), (30, cy - 12), (48, cy - 8), (48, cy + 8), (30, cy + 12)], light, dark, outline=(12, 14, 22))
    ellipse_grad(s, (14, cy - 8, 20, 16), (230, 250, 255), accent)
    pygame.draw.circle(s, (255, 255, 255), (22, cy), 3)
    pygame.draw.rect(s, dark, (0, cy - 2, 10, 4), border_radius=1)
    pygame.draw.rect(s, accent, (0, cy - 1, 4, 2))
    glow_dot(s, (w - 4, 9), 5, accent)
    glow_dot(s, (w - 4, h - 9), 5, accent)
    return s


def _draw_raptor(dark, mid, light, accent) -> pygame.Surface:
    """Forward-swept wing air-superiority jet."""
    w, h = 74, 42
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cy = h // 2
    # forward-swept wings (tips ahead of roots)
    poly_grad(s, [(34, cy - 3), (12, 2), (4, 8), (40, cy - 1)], light, dark, outline=dark)
    poly_grad(s, [(34, cy + 3), (12, h - 2), (4, h - 8), (40, cy + 1)], mid, dark, outline=dark)
    body = [(6, cy), (28, cy - 9), (w - 18, cy - 8), (w - 4, cy), (w - 18, cy + 8), (28, cy + 9)]
    poly_grad(s, body, light, dark, outline=(12, 14, 22))
    pygame.draw.line(s, accent, (14, 6), (38, cy - 2), 2)
    pygame.draw.line(s, accent, (14, h - 6), (38, cy + 2), 2)
    ellipse_grad(s, (24, cy - 7, 18, 14), (220, 245, 255), accent)
    pygame.draw.rect(s, accent, (w - 12, cy - 4, 11, 8), border_radius=1)
    glow_dot(s, (w - 3, cy), 6, accent)
    pygame.draw.polygon(s, dark, [(6, cy), (0, cy - 3), (0, cy + 3)])
    return s


def _draw_scarab(dark, mid, light, accent) -> pygame.Surface:
    """Stubby armored gunship — beetle shape."""
    w, h = 68, 46
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cy = h // 2
    ellipse_grad(s, (8, 6, 48, 34), light, dark, outline=dark)
    poly_grad(s, [(40, 10), (w - 4, cy - 10), (w - 4, cy + 10), (40, 36)], mid, dark, outline=dark)
    panel_lines(s, (14, 12, 36, 22), dark, 3)
    ellipse_grad(s, (16, cy - 9, 22, 18), (240, 250, 255), accent, outline=(190, 230, 255))
    glow_dot(s, (26, cy), 8, accent)
    pygame.draw.circle(s, (255, 255, 255), (26, cy), 3)
    for oy in (-12, 6):
        pygame.draw.rect(s, dark, (0, cy + oy, 16, 7), border_radius=2)
        pygame.draw.rect(s, accent, (0, cy + oy + 2, 6, 3))
    glow_dot(s, (w - 2, cy), 6, accent)
    return s


def _draw_heavy_jet(dark, mid, light, accent) -> pygame.Surface:
    """Large twin-engine gunship."""
    w, h = 92, 48
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cy = h // 2
    for oy in (-10, 4):
        pygame.draw.rect(s, (18, 22, 34), (w - 18, cy + oy, 16, 8), border_radius=2)
        pygame.draw.rect(s, accent, (w - 8, cy + oy + 1, 7, 6), border_radius=1)
        glow_dot(s, (w - 4, cy + oy + 4), 5, accent)
    poly_grad(s, [(w - 30, cy - 4), (w - 54, 2), (w - 64, 6), (w - 40, cy - 2)], light, dark, outline=dark)
    poly_grad(s, [(w - 30, cy + 4), (w - 54, h - 2), (w - 64, h - 6), (w - 40, cy + 2)], mid, dark, outline=dark)
    body = [(4, cy), (22, cy - 8), (w - 28, cy - 10), (w - 16, cy - 6), (w - 16, cy + 6), (w - 28, cy + 10), (22, cy + 8)]
    poly_grad(s, body, light, dark, outline=(12, 14, 22))
    rim_light(s, [(22, cy - 8), (w - 28, cy - 10), (w - 16, cy - 6)], (255, 255, 255), 2)
    ellipse_grad(s, (18, cy - 7, 18, 10), (220, 245, 255), accent, outline=(200, 240, 255))
    pygame.draw.rect(s, dark, (0, cy - 2, 10, 4), border_radius=1)
    pygame.draw.rect(s, accent, (0, cy - 1, 4, 2))
    for oy in (-14, 10):
        pygame.draw.rect(s, dark, (28, cy + oy, 14, 4), border_radius=1)
        pygame.draw.rect(s, accent, (28, cy + oy + 1, 4, 2))
    return s


def _draw_enemy_tank(dark, mid, light, accent, heavy: bool = False) -> pygame.Surface:
    """Ground tank / AA tank facing LEFT."""
    w, h = (96, 58) if heavy else (74, 46)
    s = pygame.Surface((w, h), pygame.SRCALPHA)

    # treads
    tread_y = h - 16
    pygame.draw.rect(s, (16, 18, 26), (6, tread_y, w - 12, 14), border_radius=4)
    pygame.draw.rect(s, mid, (6, tread_y, w - 12, 14), 2, border_radius=4)
    for i in range(5 if not heavy else 7):
        pygame.draw.circle(s, dark, (14 + i * (10 if not heavy else 11), tread_y + 7), 4)
        pygame.draw.circle(s, (60, 68, 84), (14 + i * (10 if not heavy else 11), tread_y + 7), 2)

    # hull
    hull = [(10, tread_y - 2), (18, 18), (w - 14, 16), (w - 8, tread_y - 2)]
    poly_grad(s, hull, light, dark, outline=(14, 16, 24))
    panel_lines(s, (22, 20, w - 40, 14), dark, 3)

    # turret
    tx, ty = w // 2 - 4, 14
    ellipse_grad(s, (tx - 16, ty, 36 if heavy else 30, 22), light, mid, outline=dark)
    glow_dot(s, (tx + 2, ty + 10), 6, accent)

    # long barrel aiming left
    barrel_y = ty + 9
    pygame.draw.rect(s, dark, (2, barrel_y - 3, tx - 2, 6), border_radius=2)
    pygame.draw.rect(s, accent, (2, barrel_y - 1, 8, 2))
    pygame.draw.rect(s, mid, (tx - 8, barrel_y - 5, 10, 10), border_radius=2)

    # side armor plates / AA mounts
    if heavy:
        for oy in (tread_y - 18,):
            pygame.draw.rect(s, mid, (w - 28, oy, 18, 12), border_radius=2)
            pygame.draw.rect(s, accent, (w - 24, oy + 3, 6, 6))
        # smoke launcher pods
        pygame.draw.rect(s, dark, (w - 40, 18, 8, 8), border_radius=1)
        pygame.draw.rect(s, dark, (w - 50, 18, 8, 8), border_radius=1)

    # front plow / bumper
    poly_grad(s, [(8, tread_y - 2), (4, tread_y + 6), (16, tread_y + 6), (18, tread_y - 2)], mid, dark)
    return s


def enemy_sprite(kind: str, pal_key: str) -> pygame.Surface:
    key = ("enemy", kind, pal_key)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    dark, mid, light, accent = PALETTES[pal_key]

    builders = {
        "jet": _draw_fighter,
        "fighter": _draw_fighter,
        "interceptor": _draw_fighter,
        "dart": _draw_dart,
        "delta": _draw_delta,
        "blade": _draw_blade,
        "raptor": _draw_raptor,
        "scarab": _draw_scarab,
        "circler": _draw_raptor,
        "heavy_jet": _draw_heavy_jet,
        "gunship": _draw_heavy_jet,
    }
    if kind in builders:
        s = builders[kind](dark, mid, light, accent)
    elif kind in ("tank", "turret"):
        s = _draw_enemy_tank(dark, mid, light, accent, heavy=False)
    elif kind == "heavy_tank":
        s = _draw_enemy_tank(dark, mid, light, accent, heavy=True)
    elif kind == "drone":
        s = pygame.Surface((44, 44), pygame.SRCALPHA)
        poly_grad(s, [(4, 22), (22, 6), (40, 14), (34, 22), (40, 30), (22, 38)], light, dark, outline=dark)
        ellipse_grad(s, (14, 14, 16, 16), (240, 250, 255), accent)
        pygame.draw.circle(s, (255, 255, 255), (22, 22), 3)
        pygame.draw.rect(s, accent, (0, 19, 8, 6), border_radius=1)
        glow_dot(s, (38, 22), 5, accent)
    elif kind == "seeker":
        s = pygame.Surface((48, 30), pygame.SRCALPHA)
        poly_grad(s, [(2, 15), (28, 3), (46, 15), (28, 27)], light, dark, outline=dark)
        poly_grad(s, [(14, 15), (30, 8), (38, 15), (30, 22)], accent, dark)
        pygame.draw.circle(s, (255, 255, 255), (12, 15), 3)
        glow_dot(s, (44, 15), 4, accent)
    elif kind == "mine":
        s = pygame.Surface((48, 48), pygame.SRCALPHA)
        for i in range(10):
            a = i * math.tau / 10
            x1, y1 = 24 + math.cos(a) * 12, 24 + math.sin(a) * 12
            x2, y2 = 24 + math.cos(a) * 22, 24 + math.sin(a) * 22
            pygame.draw.line(s, mid, (x1, y1), (x2, y2), 4)
            pygame.draw.circle(s, accent, (int(x2), int(y2)), 3)
        ellipse_grad(s, (8, 8, 32, 32), light, dark, outline=dark)
        glow_dot(s, (24, 24), 9, accent)
    else:
        s = _draw_fighter(dark, mid, light, accent)

    _cache[key] = s
    return s

def pickup_sprite(color) -> pygame.Surface:
    key = ("pickup", color)
    hit = _cache.get(key)
    if hit is None:
        s = pygame.Surface((40, 40), pygame.SRCALPHA)
        ellipse_grad(s, (6, 6, 28, 28), (255, 255, 255), color)
        pygame.draw.circle(s, color, (20, 20), 17, 2)
        pygame.draw.circle(s, (255, 255, 255), (20, 20), 5)
        _cache[key] = s
        hit = s
    return hit


# ---------------------------------------------------------------------------
# bosses
# ---------------------------------------------------------------------------
def _boss_sentinel() -> pygame.Surface:
    s = pygame.Surface((300, 240), pygame.SRCALPHA)
    d, m, l, a = (18, 26, 46), (60, 78, 112), (168, 188, 216), (255, 92, 120)
    poly_grad(s, [(30, 120), (90, 20), (250, 34), (296, 120), (250, 206), (90, 220)], l, d, outline=(10, 14, 26))
    panel_lines(s, (90, 50, 180, 140), (24, 32, 52), 6)
    poly_grad(s, [(96, 34), (250, 44), (246, 74), (100, 66)], m, d)
    poly_grad(s, [(96, 206), (250, 196), (246, 166), (100, 174)], m, d)
    # shoulder cannons
    for cy in (66, 174):
        poly_grad(s, [(10, cy - 14), (86, cy - 20), (86, cy + 20), (10, cy + 14)], m, d, outline=(10, 14, 26))
        pygame.draw.rect(s, (14, 18, 30), (0, cy - 8, 30, 16), border_radius=4)
        pygame.draw.rect(s, a, (0, cy - 4, 10, 8))
    # central eye
    ellipse_grad(s, (100, 84, 96, 72), (60, 70, 96), (14, 18, 30), outline=(140, 160, 190))
    glow_dot(s, (148, 120), 30, a)
    pygame.draw.circle(s, (255, 240, 240), (148, 120), 11)
    pygame.draw.arc(s, (210, 226, 244), (96, 80, 104, 80), 0.3, 2.8, 4)
    return s


def _boss_magma() -> pygame.Surface:
    s = pygame.Surface((320, 260), pygame.SRCALPHA)
    d, m, l, a = (36, 20, 14), (104, 56, 32), (198, 128, 66), (255, 168, 48)
    rnd = random.Random(7)
    pts = []
    for i in range(16):
        ang = i * math.tau / 16
        r = 118 + rnd.uniform(-22, 18)
        pts.append((160 + math.cos(ang) * r * 1.25, 130 + math.sin(ang) * r))
    poly_grad(s, pts, l, d, outline=(20, 12, 8))
    # craters
    for _ in range(14):
        cx, cy = rnd.randint(60, 260), rnd.randint(50, 210)
        rr = rnd.randint(8, 22)
        pygame.draw.circle(s, (72, 40, 24), (cx, cy), rr)
        pygame.draw.circle(s, m, (cx, cy - 2), rr - 3)
    # lava fissures
    for _ in range(9):
        x, y = rnd.randint(50, 250), rnd.randint(40, 220)
        path = [(x, y)]
        for _ in range(6):
            x += rnd.randint(-22, 26)
            y += rnd.randint(-18, 18)
            path.append((x, y))
        pygame.draw.lines(s, (255, 120, 30), False, path, 5)
        pygame.draw.lines(s, (255, 226, 130), False, path, 2)
    # core maw
    ellipse_grad(s, (86, 86, 116, 92), (255, 236, 150), (140, 30, 10), outline=(255, 180, 60))
    glow_dot(s, (144, 132), 34, (255, 140, 40))
    pygame.draw.circle(s, (255, 250, 220), (144, 132), 13)
    for cy in (60, 200):
        pygame.draw.rect(s, (48, 28, 18), (0, cy - 12, 44, 24), border_radius=6)
        pygame.draw.rect(s, a, (0, cy - 5, 14, 10))
    return s


def _boss_warden() -> pygame.Surface:
    s = pygame.Surface((320, 250), pygame.SRCALPHA)
    d, m, l, a = (10, 30, 32), (24, 92, 92), (96, 216, 204), (128, 255, 190)
    poly_grad(s, [(60, 125), (140, 12), (280, 40), (316, 125), (280, 210), (140, 238)], l, d, outline=(6, 20, 22))
    panel_lines(s, (130, 40, 170, 170), (10, 40, 44), 7)
    panel_lines(s, (130, 40, 170, 170), (10, 40, 44), 5, horizontal=False)
    # hex plating
    for row in range(4):
        for col in range(4):
            cx = 150 + col * 38 + (row % 2) * 18
            cy = 60 + row * 36
            pts = [(cx + math.cos(i * math.tau / 6) * 15, cy + math.sin(i * math.tau / 6) * 15) for i in range(6)]
            pygame.draw.polygon(s, m, pts)
            pygame.draw.polygon(s, (16, 60, 62), pts, 2)
    # prow blades
    poly_grad(s, [(60, 125), (10, 70), (36, 118)], m, d, outline=(6, 20, 22))
    poly_grad(s, [(60, 125), (10, 180), (36, 132)], m, d, outline=(6, 20, 22))
    # emitter
    ellipse_grad(s, (56, 92, 96, 66), (230, 255, 250), (14, 90, 88), outline=a)
    glow_dot(s, (104, 125), 26, a)
    pygame.draw.circle(s, (255, 255, 255), (104, 125), 9)
    for cy in (52, 198):
        pygame.draw.rect(s, (12, 44, 46), (10, cy - 10, 52, 20), border_radius=5)
        pygame.draw.rect(s, a, (10, cy - 4, 14, 8))
    return s


def _boss_spectre() -> pygame.Surface:
    s = pygame.Surface((320, 270), pygame.SRCALPHA)
    d, m, l, a = (22, 14, 40), (70, 40, 116), (168, 126, 230), (232, 112, 255)
    # tendrils
    rnd = random.Random(11)
    for i in range(7):
        y = 40 + i * 32
        path = [(300, y)]
        x, yy = 300, y
        for _ in range(6):
            x -= rnd.randint(18, 34)
            yy += rnd.randint(-16, 16)
            path.append((x, yy))
        pygame.draw.lines(s, m, False, path, 7)
        pygame.draw.lines(s, a, False, path, 2)
    # carapace
    poly_grad(s, [(40, 135), (110, 24), (240, 40), (300, 135), (240, 232), (110, 246)], l, d, outline=(12, 8, 24))
    # chitin ridges
    for i in range(6):
        t = i / 5
        pygame.draw.arc(s, (40, 24, 70), (70 + i * 8, 40 + i * 12, 190 - i * 18, 190 - i * 24), 1.2, 5.1, 4)
    # wing shells
    poly_grad(s, [(110, 30), (60, 0), (30, 60), (86, 70)], m, d, outline=(12, 8, 24))
    poly_grad(s, [(110, 240), (60, 268), (30, 210), (86, 200)], m, d, outline=(12, 8, 24))
    # compound eyes
    for ex, ey, er in ((96, 104, 22), (96, 166, 22), (140, 135, 26)):
        ellipse_grad(s, (ex - er, ey - er, er * 2, er * 2), (255, 220, 255), (90, 20, 120), outline=a)
        glow_dot(s, (ex, ey), er - 6, a)
        pygame.draw.circle(s, (255, 255, 255), (ex - 4, ey - 4), 4)
    return s


def _boss_dreadnought() -> pygame.Surface:
    s = pygame.Surface((380, 300), pygame.SRCALPHA)
    d, m, l, a = (40, 16, 10), (128, 44, 22), (232, 124, 52), (255, 226, 120)
    # hull
    poly_grad(
        s,
        [(20, 150), (70, 30), (300, 10), (376, 90), (376, 210), (300, 290), (70, 270)],
        l,
        d,
        outline=(16, 8, 6),
    )
    panel_lines(s, (70, 40, 300, 220), (56, 22, 14), 8)
    panel_lines(s, (70, 40, 300, 220), (56, 22, 14), 6, horizontal=False)
    # armored spine
    poly_grad(s, [(80, 34), (300, 16), (296, 62), (86, 76)], m, d)
    poly_grad(s, [(80, 266), (300, 284), (296, 238), (86, 224)], m, d)
    # turret batteries
    for cy in (70, 150, 230):
        pygame.draw.rect(s, (28, 12, 8), (2, cy - 16, 66, 32), border_radius=7)
        pygame.draw.rect(s, m, (2, cy - 16, 66, 32), 2, border_radius=7)
        pygame.draw.rect(s, (18, 8, 6), (0, cy - 7, 34, 14), border_radius=3)
        pygame.draw.rect(s, a, (0, cy - 4, 12, 8))
    # reactor core
    ellipse_grad(s, (150, 100, 120, 100), (255, 246, 200), (150, 40, 12), outline=(255, 190, 90))
    glow_dot(s, (210, 150), 40, (255, 150, 50))
    pygame.draw.circle(s, (255, 255, 240), (210, 150), 16)
    for i in range(8):
        ang = i * math.tau / 8
        pygame.draw.line(
            s,
            (255, 190, 90),
            (210 + math.cos(ang) * 46, 150 + math.sin(ang) * 40),
            (210 + math.cos(ang) * 62, 150 + math.sin(ang) * 54),
            4,
        )
    # command tower
    poly_grad(s, [(290, 90), (350, 70), (356, 130), (296, 140)], (250, 190, 120), (110, 40, 20), outline=(16, 8, 6))
    pygame.draw.rect(s, (255, 240, 190), (306, 96, 34, 12), border_radius=3)
    return s


def _boss_raider() -> pygame.Surface:
    """Mid-boss: compact hostile jet ace."""
    s = pygame.Surface((200, 120), pygame.SRCALPHA)
    d, m, l, a = (22, 28, 44), (70, 86, 118), (170, 190, 220), (255, 96, 120)
    poly_grad(s, [(8, 60), (70, 18), (180, 30), (196, 60), (180, 90), (70, 102)], l, d, outline=(10, 14, 24))
    poly_grad(s, [(60, 28), (150, 22), (156, 42), (66, 46)], m, d)
    poly_grad(s, [(60, 92), (150, 98), (156, 78), (66, 74)], m, d)
    pygame.draw.rect(s, d, (0, 52, 36, 16), border_radius=3)
    pygame.draw.rect(s, a, (0, 56, 12, 8))
    ellipse_grad(s, (70, 44, 60, 32), (240, 250, 255), a, outline=(180, 210, 240))
    glow_dot(s, (100, 60), 16, a)
    pygame.draw.circle(s, (255, 255, 255), (100, 60), 6)
    for oy in (-18, 12):
        pygame.draw.rect(s, (16, 20, 32), (170, 52 + oy, 24, 10), border_radius=2)
        pygame.draw.rect(s, a, (184, 54 + oy, 10, 6))
    return s


def _boss_scorpion() -> pygame.Surface:
    s = pygame.Surface((220, 140), pygame.SRCALPHA)
    d, m, l, a = (40, 22, 14), (120, 64, 34), (210, 140, 70), (255, 176, 60)
    poly_grad(s, [(20, 70), (80, 20), (190, 28), (214, 70), (190, 112), (80, 120)], l, d, outline=(20, 10, 8))
    # claws
    poly_grad(s, [(20, 70), (0, 30), (40, 50)], m, d, outline=(20, 10, 8))
    poly_grad(s, [(20, 70), (0, 110), (40, 90)], m, d, outline=(20, 10, 8))
    # tail
    pygame.draw.lines(s, a, False, [(170, 40), (196, 18), (210, 36), (198, 52)], 6)
    pygame.draw.circle(s, a, (210, 36), 10)
    ellipse_grad(s, (80, 48, 70, 44), (255, 230, 180), (120, 40, 20), outline=a)
    glow_dot(s, (115, 70), 18, a)
    return s


def _boss_bastion() -> pygame.Surface:
    s = pygame.Surface((230, 150), pygame.SRCALPHA)
    d, m, l, a = (8, 32, 34), (28, 100, 100), (100, 220, 210), (120, 255, 190)
    poly_grad(s, [(30, 75), (90, 16), (200, 24), (226, 75), (200, 126), (90, 134)], l, d, outline=(6, 22, 24))
    panel_lines(s, (90, 34, 120, 82), (10, 44, 46), 5)
    for cy in (40, 110):
        pygame.draw.rect(s, (10, 40, 42), (4, cy - 12, 48, 24), border_radius=4)
        pygame.draw.rect(s, a, (4, cy - 4, 14, 8))
    ellipse_grad(s, (90, 52, 70, 46), (230, 255, 250), (12, 80, 80), outline=a)
    glow_dot(s, (125, 75), 18, a)
    return s


def _boss_wraith() -> pygame.Surface:
    s = pygame.Surface((220, 150), pygame.SRCALPHA)
    d, m, l, a = (24, 14, 42), (78, 44, 124), (176, 132, 236), (232, 112, 255)
    poly_grad(s, [(24, 75), (90, 18), (190, 30), (214, 75), (190, 120), (90, 132)], l, d, outline=(14, 8, 26))
    for i in range(5):
        y = 35 + i * 20
        pygame.draw.line(s, m, (190, y), (40, 75), 4)
        pygame.draw.line(s, a, (190, y), (40, 75), 1)
    ellipse_grad(s, (70, 52, 64, 46), (255, 220, 255), (80, 20, 120), outline=a)
    glow_dot(s, (102, 75), 18, a)
    pygame.draw.circle(s, (255, 255, 255), (102, 75), 6)
    return s


def _boss_flare() -> pygame.Surface:
    s = pygame.Surface((240, 160), pygame.SRCALPHA)
    d, m, l, a = (44, 16, 10), (140, 50, 24), (240, 140, 60), (255, 226, 120)
    poly_grad(s, [(20, 80), (90, 20), (210, 28), (234, 80), (210, 132), (90, 140)], l, d, outline=(18, 8, 6))
    panel_lines(s, (90, 40, 130, 80), (60, 24, 14), 5)
    for cy in (46, 114):
        pygame.draw.rect(s, (30, 12, 8), (2, cy - 14, 54, 28), border_radius=5)
        pygame.draw.rect(s, a, (2, cy - 5, 14, 10))
    ellipse_grad(s, (100, 52, 80, 56), (255, 246, 200), (160, 40, 16), outline=a)
    glow_dot(s, (140, 80), 24, (255, 160, 50))
    pygame.draw.circle(s, (255, 255, 240), (140, 80), 10)
    return s


_BOSS_BUILDERS = {
    "raider": _boss_raider,
    "scorpion": _boss_scorpion,
    "bastion": _boss_bastion,
    "wraith": _boss_wraith,
    "flare": _boss_flare,
    "sentinel": _boss_sentinel,
    "magma": _boss_magma,
    "warden": _boss_warden,
    "spectre": _boss_spectre,
    "dreadnought": _boss_dreadnought,
}


def boss_sprite(boss_id: str) -> pygame.Surface:
    key = ("boss", boss_id)
    hit = _cache.get(key)
    if hit is None:
        hit = _BOSS_BUILDERS[boss_id]()
        _cache[key] = hit
    return hit


def flashed(surf: pygame.Surface, amount: int = 150) -> pygame.Surface:
    """White-hot copy of a sprite, cached by identity — used for hit feedback."""
    key = ("flash", id(surf), amount)
    hit = _cache.get(key)
    if hit is None:
        hit = surf.copy()
        hit.fill((amount, amount, amount, 0), special_flags=pygame.BLEND_RGBA_ADD)
        _cache[key] = hit
    return hit
