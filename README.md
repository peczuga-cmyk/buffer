### Bufferbloat Optimizer (bbopt)

Automated, adaptive optimization to reduce bufferbloat (latency under load). The tool iterates through a catalog of system and network tweaks, testing one at a time, keeping improvements and reverting regressions, to tailor the best config for the current machine, NIC, drivers, and ISP conditions.

### Quick start

1) Install system tools (recommended): flent, netperf, iproute2, ethtool, curl, ping
2) Python 3.9+
3) Run list/test first:

```bash
python -m bufferbloat_optimizer list-tweaks --limit 20
python -m bufferbloat_optimizer test --runner simple --duration 15
```

Run the optimizer (dry-run to preview):

```bash
sudo python -m bufferbloat_optimizer optimize --runner simple --duration 20 --dry-run
sudo python -m bufferbloat_optimizer optimize --runner simple --duration 20
```

View last report:

```bash
python -m bufferbloat_optimizer report
```

### Safety

- The tool modifies kernel networking settings (sysctl), queue disciplines (tc qdisc), and NIC offloads (ethtool). Use at your own risk.
- Use --dry-run to preview changes.
- State is saved at `~/.cache/bbopt/state.json`. Reset with:

```bash
python -m bufferbloat_optimizer reset
```

### How it works

- Tweak catalog: sysctl, qdisc, and ethtool permutations (filtered by support)
- Test loop: measure baseline, then for each tweak: apply -> test -> keep if score improves (lower) else revert and mark bad
- Score: p95 latency under load minus idle median latency (ms). Lower is better.
- Runners: `simple` (ping + background traffic via iperf3/curl) or `flent` (rrul) if installed

### Notes

- This project does not persist changes across reboots. If you want permanence, export the kept tweaks to your system's config files after you are satisfied with the results.
- `flent` typically installs via your OS package manager.
