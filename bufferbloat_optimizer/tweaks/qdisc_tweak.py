from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ..utils import run_command
from .base import Tweak


@dataclass
class QdiscTweak(Tweak):
    interface: str
    algo: str
    params: str = ""

    def __post_init__(self) -> None:
        if not self.tweak_id:
            suffix = (" " + self.params) if self.params else ""
            self.tweak_id = f"qdisc:{self.interface}:{self.algo}{suffix}"

    def is_supported(self) -> bool:
        return True

    def apply(self, dry_run: bool = False) -> None:
        # Replace root qdisc
        cmd = [
            "tc", "qdisc", "replace", "dev", self.interface, "root", "handle", "1:", "" + self.algo,
        ] + ([x for x in self.params.split() if x] if self.params else [])
        if dry_run:
            print("DRY-RUN:", " ".join(cmd))
            return
        run_command(cmd, check=True, sudo=True)

    def revert(self, dry_run: bool = False) -> None:
        # Delete custom qdisc, fallback to pfifo_fast or default
        cmd = ["tc", "qdisc", "del", "dev", self.interface, "root"]
        if dry_run:
            print("DRY-RUN:", " ".join(cmd))
            return
        run_command(cmd, check=False, sudo=True)

    def describe(self) -> str:
        return f"tc qdisc replace dev {self.interface} root {self.algo} {self.params}".strip()

