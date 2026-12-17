"""Save/load façade. Phase 1 only needs to know whether a save exists (enables CONTINUE).
Phase 4 will serialise StoryManager state here."""
from pathlib import Path


class SaveManager:
    def __init__(self, directory):
        self.directory = Path(directory)

    def has_save(self) -> bool:
        return self.directory.is_dir() and any(self.directory.glob("slot_*.json"))
