# HOLLOW WARD - psychological horror visual novel (Phase 1: main menu)

Python 3.9+ and Pygame 2.1+. No other dependencies.

## Install & run

    cd horror-game
    python -m venv .venv
    # Windows:  .venv\Scripts\activate        macOS/Linux:  source .venv/bin/activate
    pip install -r requirements.txt
    python main.py

First launch synthesises ~15 placeholder sounds (a few seconds, cached in `assets/audio/_generated/`).
Delete that folder to regenerate them.

## Controls
Mouse or W/S / Up/Down to move, Enter/Space/click to select, Left/Right to adjust settings,
Esc to go back, F11 toggles fullscreen. Move the mouse: it is your flashlight.

## What is placeholder vs. final
Everything visual and audible is **procedural placeholder content** generated in code:
the corridor (`ui/menu_background.py`), all sound effects/ambience (`engine/procedural_audio.py`)
and fonts (system serif fallback). Replace without touching code:
- Sounds: put `<name>.ogg|wav|mp3` in `assets/audio/` (names: drone, wind, hover, click, back, deny, tick,
  static, buzz, whisper, voice_hum, thump, footsteps, creak, sting). Real files override generated ones.
- Fonts: `assets/fonts/title.ttf` (distressed serif works best) and `assets/fonts/ui.ttf`.

## Architecture
    engine/  game loop, display + post-FX, audio, settings, saves, scenes, transitions
    ui/      menu scenes + widgets (no story logic)
    story/   (Phase 2+) story manager, conditions, inventory
    data/    settings.json, scenes.json (story schema preview)
Rendering is separate from story logic; the game draws to a fixed 1280x720 canvas that is scaled and
letterboxed to any window/fullscreen resolution. Frame time is monitored and expensive effects are
dropped automatically on slow machines.

## Roadmap
Phase 2 dialogue + branching engine, Phase 3 inventory/variables/conditions/endings, Phase 4 save/load + polish.
