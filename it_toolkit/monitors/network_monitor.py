"""
network_monitor.py
------------------
Ping-based network availability checker with uptime tracking,
latency stats, and multi-format output.
"""

import subprocess
import platform
import json
import time
import statistics
from datetime import datetime
from dataclasses import dataclass, field
from typing import List, Optional
from it_toolkit.utils.logger import setup_logger

logger = setup_logger("network-monitor")


@dataclass
class PingResult:
    host: str
    timestamp: str
    packets_sent: int
    packets_received: int
    packet_loss_pct: float
    latencies_ms: List[float] = field(default_factory=list)

    @property
    def is_up(self) -> bool:
        return self.packets_received > 0

    @property
    def avg_latency(self) -> Optional[float]:
        return round(statistics.mean(self.latencies_ms), 2) if self.latencies_ms else None

    @property
    def min_latency(self) -> Optional[float]:
        return round(min(self.latencies_ms), 2) if self.latencies_ms else None

    @property
    def max_latency(self) -> Optional[float]:
        return round(max(self.latencies_ms), 2) if self.latencies_ms else None

    @property
    def status_icon(self) -> str:
        if not self.is_up:
            return "🔴 DOWN"
        if self.avg_latency and self.avg_latency > 200:
            return "🟡 SLOW"
        return "🟢 UP"


class NetworkMonitor:
    """
    Ping multiple hosts, track latency, and report availability.

    Usage:
        monitor = NetworkMonitor(hosts=["8.8.8.8", "192.168.1.1"])
        monitor.run_once()
        monitor.watch(interval=10)
    """

    def __init__(self, hosts: List[str], interval: int = 5, ping_count: int = 4):
        self.hosts = hosts
        self.interval = interval
        self.ping_count = ping_count
        self._history: List[PingResult] = []

    def ping(self, host: str) -> PingResult:
        """Ping a single host and return structured result."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        system = platform.system().lower()

        if system == "windows":
            cmd = ["ping", "-n", str(self.ping_count), host]
        else:
            cmd = ["ping", "-c", str(self.ping_count), "-W", "2", host]

        try:
            output = subprocess.run(
                cmd, capture_output=True, text=True, timeout=15
            )
            return self._parse_ping_output(host, output.stdout, timestamp, system)
        except subprocess.TimeoutExpired:
            logger.warning(f"Ping timeout for host: {host}")
            return PingResult(
                host=host, timestamp=timestamp,
                packets_sent=self.ping_count, packets_received=0,
                packet_loss_pct=100.0
            )
        except Exception as e:
            logger.error(f"Ping failed for {host}: {e}")
            return PingResult(
                host=host, timestamp=timestamp,
                packets_sent=self.ping_count, packets_received=0,
                packet_loss_pct=100.0
            )

    def _parse_ping_output(self, host: str, output: str, timestamp: str, system: str) -> PingResult:
        """Parse raw ping output into a PingResult."""
        latencies = []
        packets_received = 0
        packet_loss = 100.0

        for line in output.splitlines():
            # Extract latencies
            if "time=" in line.lower():
                try:
                    time_part = line.lower().split("time=")[-1].split()[0]
                    latencies.append(float(time_part.replace("ms", "").strip()))
                except (ValueError, IndexError):
                    pass

            # Parse packet stats
            if "received" in line.lower() or "packets" in line.lower():
                try:
                    if system == "windows":
                        if "received" in line.lower():
                            packets_received = int(line.split("Received = ")[-1].split(",")[0].strip())
                    else:
                        parts = line.split(",")
                        for part in parts:
                            if "received" in part.lower():
                                packets_received = int(part.strip().split()[0])
                            if "loss" in part.lower():
                                loss_str = part.strip().split("%")[0].split()[-1]
                                packet_loss = float(loss_str)
                except (ValueError, IndexError):
                    pass

        if latencies:
            packet_loss = round((1 - len(latencies) / self.ping_count) * 100, 1)

        return PingResult(
            host=host,
            timestamp=timestamp,
            packets_sent=self.ping_count,
            packets_received=len(latencies) or packets_received,
            packet_loss_pct=packet_loss,
            latencies_ms=latencies
        )

    def run_once(self, output_format: str = "table") -> List[PingResult]:
        """Ping all hosts once and display results."""
        results = [self.ping(host) for host in self.hosts]
        self._history.extend(results)
        self._display(results, output_format)
        return results

    def watch(self, output_format: str = "table"):
        """Continuously ping all hosts at set interval."""
        while True:
            print(f"\n{'─' * 60}")
            print(f"  Network Check — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"{'─' * 60}")
            self.run_once(output_format)
            time.sleep(self.interval)

    def _display(self, results: List[PingResult], fmt: str):
        if fmt == "json":
            print(json.dumps([
                {
                    "host": r.host, "status": r.status_icon,
                    "avg_ms": r.avg_latency, "loss_pct": r.packet_loss_pct,
                    "timestamp": r.timestamp
                } for r in results
            ], indent=2))

        elif fmt == "csv":
            print("host,status,avg_latency_ms,min_ms,max_ms,loss_pct,timestamp")
            for r in results:
                print(f"{r.host},{r.is_up},{r.avg_latency},{r.min_latency},{r.max_latency},{r.packet_loss_pct},{r.timestamp}")

        else:  # table (default)
            header = f"{'HOST':<20} {'STATUS':<14} {'AVG (ms)':<12} {'MIN':<8} {'MAX':<8} {'LOSS %':<8}"
            print(header)
            print("─" * len(header))
            for r in results:
                print(
                    f"{r.host:<20} {r.status_icon:<14} "
                    f"{str(r.avg_latency or 'N/A'):<12} "
                    f"{str(r.min_latency or 'N/A'):<8} "
                    f"{str(r.max_latency or 'N/A'):<8} "
                    f"{r.packet_loss_pct:<8}"
                )
