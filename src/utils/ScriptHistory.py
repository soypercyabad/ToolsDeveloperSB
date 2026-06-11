import json
from pathlib import Path


class ScriptHistory:
    """Manages history of executed SQL scripts."""
    
    MAX_HISTORY_SIZE = 10
    
    def __init__(self):
        self.history_file = Path.home() / ".toolsdeveloper" / "script_history.json"
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        self._history = self._load_history()
    
    def _load_history(self) -> list[str]:
        """Load history from file."""
        if self.history_file.exists():
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return data.get("scripts", [])
            except (json.JSONDecodeError, IOError):
                return []
        return []
    
    def _save_history(self):
        """Save history to file."""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump({"scripts": self._history}, f, ensure_ascii=False, indent=2)
        except IOError:
            pass
    
    def add_script(self, script_path: str):
        """Add a script to history. Removes duplicates and keeps only last N scripts."""
        if script_path in self._history:
            self._history.remove(script_path)
        
        self._history.insert(0, script_path)
        
        if len(self._history) > self.MAX_HISTORY_SIZE:
            self._history = self._history[:self.MAX_HISTORY_SIZE]
        
        self._save_history()
    
    def get_history(self) -> list[str]:
        """Get list of script paths in history."""
        return self._history.copy()
    
    def clear_history(self):
        """Clear all history."""
        self._history = []
        self._save_history()
