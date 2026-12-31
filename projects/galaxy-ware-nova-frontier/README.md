# GALAXY WARE: NOVA FRONTIER

An asset-free 2D arcade space shooter built with Python and Pygame. Features five selectable ships, five weapons, an upgrade system, enemy waves, boss encounters, power-ups, particle effects, keyboard/mouse menus, pause/game-over/victory states, and persistent local save data.

## Requirements

- Python 3.10+
- Pygame 2.5+

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Controls

- Move: WASD or arrow keys
- Fire: Space or hold left mouse button
- Dash: Left Shift (right mouse button also works in-game)
- Pause: P or Escape
- Menus: mouse or arrow keys + Enter

## Save data

The game stores progress under `~/.local/share/galaxy-ware/savegame.json`.

## Status

Completed, asset-free playable development snapshot. Audio files are optional; the game continues without them. Not presented as a commercially released or exhaustively QA-tested build.
