# HOLLOW WARD
### A reusable, image-based branching horror game engine

HOLLOW WARD is a Python 3.9+ / Pygame framework for building image-led horror stories. The engine is separate from each story's content. **THE DEMON** is the included playable example.

## Run

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python main.py
```

On macOS/Linux, activate with `source .venv/bin/activate`.

## Controls

- Mouse or W/S / Up/Down: select choices
- Enter / Space / click: choose
- F5: save
- Esc: return to the main menu
- F11: fullscreen

## Engine architecture

- `engine/story_runtime.py`: story loading, validation, conditional choices, variables, inventory, flags, history and endings.
- `ui/story_scene.py`: reusable visual-novel presentation, text reveal, input, transitions, threat cues and image loading.
- `engine/save_manager.py`: atomic save slots.
- `engine/audio_manager.py` and `engine/procedural_audio.py`: music, ambience and procedural SFX.
- `engine/renderer.py`: fixed 1280x720 render canvas, scaling and atmospheric post-processing.
- `ui/`: menus and reusable interface widgets.
- `data/the_demon.json`: complete example story; no story branches are hardcoded in Python.
- `assets/stories/the_demon/`: put story-specific art here.
- `assets/audio/`: replace procedural sounds with named .ogg, .wav or .mp3 files.

## Creating another story

1. Copy `data/the_demon.json` to `data/my_story.json`.
2. Change `id`, `title`, and `start`.
3. Add scenes under `scenes`. Every non-ending scene must have at least one choice.
4. Each choice needs `text` and a valid `goto` scene ID.
5. Optional scene fields: `background`, `character`, `speaker`, `text`, `ambience`, `audio`, `jumpscare`, `on_enter`.
6. Optional choice fields: `show_if`, `set`, `give`, `remove`, `flags`.
7. Add images to `assets/stories/<story-id>/`. Missing images use generated atmospheric fallback art, so the story remains playable while art is being made.
8. To launch the new story, pass its path to `StoryScene(game, story_file=...)` from a menu action.

### Conditions

```json
{"show_if": {"has_item": "brass_key"}}
{"show_if": {"has_flag": "heard_voice"}}
{"show_if": {"var": "fear", "op": ">=", "value": 3}}
{"show_if": {"all": [{"has_item": "ledger"}, {"var": "trust", "op": ">", "value": 1}]}}
```

Supported condition operators: `==`, `!=`, `>`, `>=`, `<`, `<=`, `in`, plus `all`, `any`, `not`, `has_item`, and `has_flag`.

Variable changes use `"set": {"fear": {"add": 1}}` or `"set": {"fear": 0}`. Items are strings. Flags persist for the run. An ending is a scene with an `ending` object containing `title` and `description`.

## THE DEMON

The example includes exploration, character encounters, hidden choices, inventory-gated routes, a persistent threat level, proximity cues, four endings, and recoverable mistakes. Audio and demon appearances react to threat pressure. Background and portrait assets are optional; use 1280x720 backgrounds for best results and transparent PNG portraits for characters.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The repository's bundled art is procedural fallback art. Replace it with original/licensed images and audio before commercial release.
