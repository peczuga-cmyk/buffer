import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional


STATE_PATH = os.path.expanduser("~/.cache/bbopt/state.json")


def _ensure_state_dir() -> None:
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)


@dataclass
class OptimizerState:
    baseline_score_ms: Optional[float] = None
    applied_tweaks: List[str] = field(default_factory=list)
    bad_tweaks: List[str] = field(default_factory=list)
    saved_values: Dict[str, str] = field(default_factory=dict)

    @classmethod
    def load(cls) -> "OptimizerState":
        _ensure_state_dir()
        if not os.path.exists(STATE_PATH):
            return cls()
        try:
            with open(STATE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls(**data)
        except Exception:
            return cls()

    def save(self) -> None:
        _ensure_state_dir()
        with open(STATE_PATH, "w", encoding="utf-8") as f:
            json.dump({
                "baseline_score_ms": self.baseline_score_ms,
                "applied_tweaks": self.applied_tweaks,
                "bad_tweaks": self.bad_tweaks,
                "saved_values": self.saved_values,
            }, f, indent=2)

    @classmethod
    def reset(cls) -> None:
        _ensure_state_dir()
        try:
            os.remove(STATE_PATH)
        except FileNotFoundError:
            pass

