from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

from ..utils import run_command
from .base import Tweak


@dataclass
class SysctlTweak(Tweak):
    key: str
    value: str

    def __post_init__(self) -> None:
        if not self.tweak_id:
            self.tweak_id = f"sysctl:{self.key}={self.value}"

    def is_supported(self) -> bool:
        return os.path.exists(f"/proc/sys/{self.key.replace('.', '/')}" )

    def apply(self, dry_run: bool = False) -> None:
        cmd = ["sysctl", f"-w", f"{self.key}={self.value}"]
        if dry_run:
            print("DRY-RUN:", " ".join(cmd))
            return
        run_command(cmd, check=True, sudo=True)

    def revert(self, dry_run: bool = False) -> None:
        # Revert to default by reloading from /etc/sysctl.conf
        cmd = ["sysctl", "-p"]
        if dry_run:
            print("DRY-RUN:", " ".join(cmd))
            return
        run_command(cmd, check=False, sudo=True)

    def describe(self) -> str:
        return f"sysctl {self.key}={self.value}"

