<p align="center">
  <img src="media/01-title.png" alt="NOVA LANCE title" width="920"/>
</p>

<h1 align="center">⚡ NOVA LANCE ⚡</h1>

<p align="center">
  <strong>FIVE-SECTOR JET ASSAULT</strong><br/>
  Hybrid side-scrolling shooter · air superiority · tank hunting · dual bosses per sector
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11+-1f6feb?style=for-the-badge&logo=python&logoColor=white"/>
  <img alt="pygame-ce" src="https://img.shields.io/badge/pygame--ce-2.5-e85d04?style=for-the-badge"/>
  <img alt="License" src="https://img.shields.io/badge/License-MIT-2ea043?style=for-the-badge"/>
  <img alt="Sectors" src="https://img.shields.io/badge/Sectors-5-7b2cbf?style=for-the-badge"/>
  <img alt="Bosses" src="https://img.shields.io/badge/Bosses-10-d00000?style=for-the-badge"/>
</p>

<p align="center">
  <em>Original arcade jet combat. Built in Python. Tuned for explosions.</em>
</p>

---

## 🎬 Live Combat Reels

Real captures from the running game — **5-second loops**. GIFs embed below; MP4s live in [`media/`](./media/).

<table>
  <tr>
    <td align="center" width="50%">
      <strong>TITLE SCREEN</strong><br/>
      <img src="media/01-title.gif" alt="Title screen" width="100%"/><br/>
      <a href="media/01-title.mp4">▶ MP4</a>
    </td>
    <td align="center" width="50%">
      <strong>JET COMBAT</strong><br/>
      <img src="media/02-jet-combat.gif" alt="Jet combat" width="100%"/><br/>
      <a href="media/02-jet-combat.mp4">▶ MP4</a>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <strong>AIR-TO-GROUND BOMBS</strong><br/>
      <img src="media/03-ag-bombs.gif" alt="AG bombs" width="100%"/><br/>
      <a href="media/03-ag-bombs.mp4">▶ MP4</a>
    </td>
    <td align="center" width="50%">
      <strong>FINAL BOSS — SOLAR DREADNOUGHT</strong><br/>
      <img src="media/04-final-boss.gif" alt="Final boss" width="100%"/><br/>
      <a href="media/04-final-boss.mp4">▶ MP4</a>
    </td>
  </tr>
</table>

---

## 🚀 Launch

```bash
git clone https://github.com/btstevens1984az/NovaLance.git
cd NovaLance
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Or with an existing venv:

```bash
./.venv/bin/python3 main.py
```

---

## 🎮 Controls

| Input | Action |
|:------|:-------|
| **↑ ↓ ← →** / **WASD** | Fly the jet |
| **SPACE** | Fire (hold) |
| **Z** | Drop **air-to-ground bombs** on tanks |
| **X** / **Shift** | Dash (i-frames + afterimage) |
| **C** | **Nova burst** — screen clear |
| **V** | Overdrive (fill the combo gauge) |
| **Q / E** · **1–4** | Pulse · Spread · Lance · Swarm |
| **N** | Next music track |
| **M** | Mute |
| **Enter** | Deploy |
| **Esc** | Pause / quit |

---

## 🗺️ Campaign — 5 Sectors · 10 Bosses

Every sector has a **mid-boss** and a **final boss**. Difficulty ramps hard.

| # | Sector | Mid-Boss | Final Boss |
|:-:|:-------|:---------|:-----------|
| 1 | **ORBITAL APPROACH** | Orbit Raider | Aegis Sentinel |
| 2 | **DEBRIS FIELD** | Debris Scorpion | Magma Colossus |
| 3 | **NEON CANYON** | Canyon Bastion | Grid Warden |
| 4 | **VIOLET STORM** | Storm Wraith | Storm Spectre |
| 5 | **SOLAR CORE** | Solar Flare | **Solar Dreadnought** |

### Hostile air wing
Fighter · Dart · Delta · Blade · Raptor · Scarab · Circling patrol jets · Heavy gunships

### Ground threat
Tanks · Heavy tanks — punch them with **Z** bombs from altitude

---

## ✨ Features

- Procedural jet / enemy / boss art (no sprite packs)
- Bloom, shockwaves, oversized death explosions
- Four upgradeable weapons + Nova burst + AG ordnance
- Combo → Overdrive meter
- Optional local soundtrack via the `music/` folder

---

## 🎵 Music (bring your own)

Commercial songs are **not** bundled. Drop your own `.mp3` / `.ogg` / `.wav` files into [`music/`](./music/) (for example tracks you own). The game auto-plays and loops them.

**M** mute · **N** next track

---

## 🛠️ Stack

| Piece | Tech |
|:------|:-----|
| Language | Python 3 |
| Engine | [pygame-ce](https://pyga.me/) |
| Art / FX / SFX | 100% procedural |
| Capture | `scripts/capture_media.py` + ffmpeg |

Refresh README media:

```bash
./.venv/bin/python3 scripts/capture_media.py
```

---

## 📁 Layout

```
NovaLance/
├── main.py
├── requirements.txt
├── media/                 # GIF + MP4 combat reels
├── music/                 # drop your own audio here
├── scripts/capture_media.py
└── nova_lance/
    ├── game.py
    ├── levels.py
    ├── sprites.py
    ├── background.py
    ├── effects.py
    └── audio.py
```

---

## 📜 License

MIT — see [LICENSE](./LICENSE).

Original game. Not affiliated with any console publisher or commercial franchise.

---

<p align="center">
  <strong>PRESS ENTER TO DEPLOY</strong><br/>
  <sub>Built for fun. Built loud. Built to explode.</sub>
</p>
