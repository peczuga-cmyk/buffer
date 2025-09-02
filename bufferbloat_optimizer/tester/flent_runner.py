from __future__ import annotations

import json
import os
from typing import Optional

from ..utils import percentile, run_command


class FlentRunner:
    def __init__(self, interface: Optional[str], run_dir: str) -> None:
        self.interface = interface
        self.run_dir = run_dir

    def run(self, duration_seconds: int) -> float:
        # Requires flent and netperf installed
        code, _, _ = run_command(["which", "flent"], capture=True)
        if code != 0:
            raise RuntimeError("flent not found; install flent and netperf or use --runner simple")
        outfile = os.path.join(self.run_dir, "flent.json")
        cmd = [
            "flent", "rrul",
            "-l", str(duration_seconds),
            "-f", "json",
            "-o", outfile,
        ]
        run_command(cmd, check=True)
        with open(outfile, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Flent rrul JSON contains ICMP ping (ping_icmp) series. Compute idle approx from initial window.
        series = data.get("results", {}).get("ping_icmp", [])
        if not series:
            raise RuntimeError("flent JSON missing ping_icmp data")
        # Convert to ms list
        samples = [float(x) for x in series]
        n = len(samples)
        idle_window = samples[: max(5, n // 10)]
        idle_median = percentile(idle_window, 50)
        p95_busy = percentile(samples, 95)
        score = float(p95_busy - idle_median)
        return score

