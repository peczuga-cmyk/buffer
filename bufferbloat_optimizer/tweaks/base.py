from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Tweak:
    tweak_id: str

    def is_supported(self) -> bool:
        return True

    def apply(self, dry_run: bool = False) -> None:
        raise NotImplementedError

    def revert(self, dry_run: bool = False) -> None:
        raise NotImplementedError

    def describe(self) -> str:
        return self.tweak_id

