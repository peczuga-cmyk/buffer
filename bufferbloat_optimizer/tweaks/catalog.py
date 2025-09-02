from __future__ import annotations

from typing import List, Optional

from .base import Tweak
from .sysctl_tweak import SysctlTweak
from .qdisc_tweak import QdiscTweak
from .ethtool_tweak import EthtoolTweak


def generate_tweak_catalog(interface: Optional[str]) -> List[Tweak]:
    tweaks: List[Tweak] = []

    # TCP congestion control candidates
    for cc in ["bbr", "cubic", "reno"]:
        tweaks.append(SysctlTweak(tweak_id="", key="net.ipv4.tcp_congestion_control", value=cc))

    # TCP pacing and timestamps etc.
    tweaks.extend([
        SysctlTweak(tweak_id="", key="net.ipv4.tcp_timestamps", value="0"),
        SysctlTweak(tweak_id="", key="net.ipv4.tcp_timestamps", value="1"),
        SysctlTweak(tweak_id="", key="net.ipv4.tcp_slow_start_after_idle", value="0"),
        SysctlTweak(tweak_id="", key="net.ipv4.tcp_fastopen", value="3"),
        SysctlTweak(tweak_id="", key="net.core.netdev_max_backlog", value="1000"),
        SysctlTweak(tweak_id="", key="net.core.netdev_max_backlog", value="5000"),
        SysctlTweak(tweak_id="", key="net.core.rmem_default", value="262144"),
        SysctlTweak(tweak_id="", key="net.core.rmem_max", value="4194304"),
        SysctlTweak(tweak_id="", key="net.core.wmem_default", value="262144"),
        SysctlTweak(tweak_id="", key="net.core.wmem_max", value="4194304"),
        SysctlTweak(tweak_id="", key="net.ipv4.tcp_notsent_lowat", value="16384"),
    ])

    # Qdisc options (require interface)
    if interface:
        tweaks.extend([
            QdiscTweak(tweak_id="", interface=interface, algo="fq"),
            QdiscTweak(tweak_id="", interface=interface, algo="fq_codel"),
            QdiscTweak(tweak_id="", interface=interface, algo="cake", params="diffserv3"),
            QdiscTweak(tweak_id="", interface=interface, algo="cake", params="diffserv4"),
            QdiscTweak(tweak_id="", interface=interface, algo="cake", params="besteffort"),
        ])

        # Ethtool options
        tweaks.extend([
            EthtoolTweak(tweak_id="", interface=interface, args="-K tso off gso off gro off lro off"),
            EthtoolTweak(tweak_id="", interface=interface, args="-K tso on gso on gro on lro on"),
            EthtoolTweak(tweak_id="", interface=interface, args="-G rx 512 tx 512"),
            EthtoolTweak(tweak_id="", interface=interface, args="-G rx 1024 tx 1024"),
        ])

    # Filter only supported tweaks
    supported: List[Tweak] = []
    for t in tweaks:
        try:
            if t.is_supported():
                supported.append(t)
        except Exception:
            continue
    return supported

