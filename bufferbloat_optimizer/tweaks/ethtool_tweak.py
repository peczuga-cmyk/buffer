from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ..utils import run_command
from .base import Tweak


@dataclass
class EthtoolTweak(Tweak):
    interface: str
    args: str

    def __post_init__(self) -> None:
        if not self.tweak_id:
            self.tweak_id = f"ethtool:{self.interface}:{self.args}"

    def is_supported(self) -> bool:
        code, _, _ = run_command(["which", "ethtool"], capture=True)
        return code == 0

    def apply(self, dry_run: bool = False) -> None:
        cmd = ["ethtool"] + [x for x in self.args.split() if x] + [self.interface]
        if dry_run:
            print("DRY-RUN:", " ".join(cmd))
            return
        run_command(cmd, check=True, sudo=True)

    def revert(self, dry_run: bool = False) -> None:
        # Best effort: no generic revert since we don't track previous values here
        # Optimizer may store values in state and craft reverse tweaks if desired later
        pass

    def describe(self) -> str:
        return f"ethtool {self.args} {self.interface}"

