from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass
from typing import List, Optional

from ..utils import percentile, run_command


def _ping(host: str, count: int, interval: float) -> List[float]:
    code, out, _ = run_command(["ping", "-n", "-i", str(interval), "-c", str(count), host], capture=True)
    rtt_ms: List[float] = []
    if code == 0:
        for line in out.splitlines():
            if "time=" in line:
                try:
                    part = line.split("time=")[-1].split()[0]
                    rtt_ms.append(float(part))
                except Exception:
                    pass
    return rtt_ms


def _start_iperf(load_seconds: int) -> None:
    # Try iperf3 to public server if available; otherwise use local stress via dd as a fallback
    code, _, _ = run_command(["which", "iperf3"], capture=True)
    if code == 0:
        # Best-effort servers; user can run their own for more reliability
        server = "iperf3.fr"
        run_command(["iperf3", "-c", server, "-t", str(load_seconds), "-R"], capture=True)
    else:
        # Fallback: TCP upload to example.com via curl, repeatedly
        end = time.time() + load_seconds
        while time.time() < end:
            run_command(["curl", "-s", "https://speed.cloudflare.com/__down?bytes=50000000"], capture=True)


class SimpleLatencyUnderLoadRunner:
    def __init__(self, interface: Optional[str], run_dir: str) -> None:
        self.interface = interface
        self.run_dir = run_dir

    def run(self, duration_seconds: int) -> float:
        idle = _ping("1.1.1.1", count=15, interval=0.2)
        idle_median = percentile(idle, 50) if idle else 1.0

        # Start load in background
        thread = threading.Thread(target=_start_iperf, args=(duration_seconds,))
        thread.daemon = True
        thread.start()
        busy = _ping("1.1.1.1", count=max(15, duration_seconds * 5), interval=0.2)
        p95_busy = percentile(busy, 95) if busy else idle_median

        score = float(p95_busy - idle_median)
        # Persist raw metrics
        with open(os.path.join(self.run_dir, "simple_runner.json"), "w", encoding="utf-8") as f:
            json.dump({
                "idle_median_ms": idle_median,
                "busy_p95_ms": p95_busy,
                "score_ms": score,
                "idle_samples": idle,
                "busy_samples": busy,
            }, f, indent=2)
        return score

