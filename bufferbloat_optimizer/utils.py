import json
import os
import re
import subprocess
import time
from datetime import datetime
from typing import List, Optional, Tuple


def run_command(cmd: List[str], capture: bool = True, check: bool = False, sudo: bool = False) -> Tuple[int, str, str]:
    full_cmd = cmd
    if sudo and os.geteuid() != 0:
        full_cmd = ["sudo", "-n"] + cmd
    try:
        proc = subprocess.Popen(full_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        out, err = proc.communicate()
        if check and proc.returncode != 0:
            raise subprocess.CalledProcessError(returncode=proc.returncode, cmd=full_cmd, output=out, stderr=err)
        return proc.returncode, out, err
    except FileNotFoundError as e:
        return 127, "", str(e)


def detect_default_interface() -> Optional[str]:
    # Try: ip route get 1.1.1.1
    code, out, _ = run_command(["ip", "route", "get", "1.1.1.1"], capture=True)
    if code == 0 and out:
        m = re.search(r"dev\s+(\S+)", out)
        if m:
            return m.group(1)
    # Fallback: route -n
    code, out, _ = run_command(["route", "-n"], capture=True)
    if code == 0 and out:
        for line in out.splitlines():
            if line.startswith("0.0.0.0"):
                parts = line.split()
                if len(parts) >= 8:
                    return parts[-1]
    # Final fallback when tooling is missing
    return os.environ.get("BBOPT_IFACE")


def ensure_root_warning() -> None:
    if os.geteuid() != 0:
        print("Warning: you're not running as root. Commands will attempt sudo -n and may fail.")


def percentile(values: List[float], p: float) -> float:
    if not values:
        return float("nan")
    s = sorted(values)
    k = (len(s) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[int(k)]
    d0 = s[f] * (c - k)
    d1 = s[c] * (k - f)
    return d0 + d1


def setup_run_dirs() -> Tuple[str, str]:
    root = os.path.abspath(os.path.join(os.getcwd(), "bbopt_runs"))
    os.makedirs(root, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(root, ts)
    os.makedirs(run_dir, exist_ok=True)
    # Update last symlink/marker
    with open(os.path.join(root, "last_run.json"), "w", encoding="utf-8") as f:
        json.dump({"run_dir": run_dir, "ts": ts}, f)
    return root, run_dir


def write_last_report(content: str) -> None:
    root = os.path.abspath(os.path.join(os.getcwd(), "bbopt_runs"))
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, "last_report.txt"), "w", encoding="utf-8") as f:
        f.write(content)

