from __future__ import annotations

import os
from typing import Iterable, List

from .state import OptimizerState
from .tester.base import TestRunner
from .tweaks.base import Tweak
from .utils import write_last_report


class Optimizer:
    def __init__(
        self,
        state: OptimizerState,
        runner: TestRunner,
        tweaks: Iterable[Tweak],
        run_dir: str,
        dry_run: bool = False,
    ) -> None:
        self.state = state
        self.runner = runner
        self.tweaks: List[Tweak] = list(tweaks)
        self.run_dir = run_dir
        self.dry_run = dry_run

    def _test(self, duration_seconds: int) -> float:
        return float(self.runner.run(duration_seconds=duration_seconds))

    def run(self, duration_seconds: int) -> None:
        logs: List[str] = []

        if self.state.baseline_score_ms is None:
            baseline = self._test(duration_seconds)
            self.state.baseline_score_ms = baseline
            self.state.save()
            logs.append(f"Baseline score: {baseline:.2f} ms")
        else:
            logs.append(f"Baseline score (loaded): {self.state.baseline_score_ms:.2f} ms")

        best_score = self.state.baseline_score_ms

        for tweak in self.tweaks:
            if tweak.tweak_id in self.state.applied_tweaks:
                continue
            if tweak.tweak_id in self.state.bad_tweaks:
                continue

            desc = tweak.describe()
            logs.append(f"Trying: {tweak.tweak_id} -> {desc}")
            try:
                tweak.apply(dry_run=self.dry_run)
            except Exception as e:
                logs.append(f"APPLY FAILED: {e}")
                self.state.bad_tweaks.append(tweak.tweak_id)
                self.state.save()
                continue

            try:
                score = self._test(duration_seconds)
            except Exception as e:
                logs.append(f"TEST FAILED: {e}")
                score = float("inf")

            improved = score <= best_score
            logs.append(f"Score: {score:.2f} ms -> {'KEEP' if improved else 'REVERT'}")

            if improved:
                best_score = score
                self.state.applied_tweaks.append(tweak.tweak_id)
            else:
                try:
                    tweak.revert(dry_run=self.dry_run)
                except Exception as e:
                    logs.append(f"REVERT FAILED: {e}")
                self.state.bad_tweaks.append(tweak.tweak_id)
            self.state.save()

        report_lines: List[str] = []
        report_lines.append("Bufferbloat Optimizer Report")
        report_lines.append("")
        base = self.state.baseline_score_ms if self.state.baseline_score_ms is not None else float('nan')
        report_lines.append(f"Baseline score: {base:.2f} ms")
        report_lines.append(f"Final score: {best_score:.2f} ms")
        if best_score != float("inf") and self.state.baseline_score_ms not in (None, 0.0):
            delta = float(self.state.baseline_score_ms - best_score)
            pct = float(delta / self.state.baseline_score_ms * 100.0)
            report_lines.append(f"Improvement: {delta:.2f} ms ({pct:.1f}%)")
        report_lines.append("")
        report_lines.append("Kept tweaks:")
        for tid in self.state.applied_tweaks:
            report_lines.append(f"- {tid}")
        report_lines.append("")
        report_lines.append("Rejected tweaks:")
        for tid in self.state.bad_tweaks:
            report_lines.append(f"- {tid}")
        report_lines.append("")
        report_lines.append("Log:")
        for line in logs:
            report_lines.append(f"- {line}")

        write_last_report("\n".join(report_lines))

    @staticmethod
    def revert_all(state: OptimizerState, dry_run: bool = False) -> None:
        # Stateless best-effort: for sysctl, reload; qdisc, delete root; ethtool no-op generic
        # We do not reconstruct tweaks here; this is a generic system reset helper.
        from .tweaks.sysctl_tweak import SysctlTweak
        from .tweaks.qdisc_tweak import QdiscTweak

        try:
            SysctlTweak(tweak_id="sysctl:reload", key="", value="").revert(dry_run=dry_run)
        except Exception:
            pass
        # Cannot generically revert qdisc without interface. Skipped here.
        # Users can rerun a known-good qdisc via new optimization.

