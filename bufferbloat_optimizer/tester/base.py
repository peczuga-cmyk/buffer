from __future__ import annotations

from typing import Protocol


class TestRunner(Protocol):
    def run(self, duration_seconds: int) -> float:
        """Run latency-under-load test and return score (lower is better, ms).

        Convention: score is (p95 latency under load - idle median), in ms.
        """
        ...

