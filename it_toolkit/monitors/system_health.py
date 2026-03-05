"""
system_health.py
----------------
Real-time system health monitor for CPU, RAM, disk, and network I/O.
Supports threshold-based alerting and continuous watch mode.
"""

import json
import time
from datetime import datetime
from typing import Dict, Optional
from it_toolkit.utils.logger import setup_logger

logger = setup_logger("system-health")

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False
    logger.warning("psutil not installed. Run: pip install psutil")

DEFAULT_THRESHOLDS = {
    "cpu_pct": 85.0,
    "ram_pct": 90.0,
    "disk_pct": 90.0,
    "swap_pct": 70.0,
}


class SystemHealthMonitor:
    """
    Monitor CPU, RAM, disk, and network I/O with configurable alert thresholds.

    Usage:
        monitor = SystemHealthMonitor(thresholds={"cpu_pct": 80})
        monitor.report()
        monitor.watch(interval=10)
    """

    def __init__(self, thresholds: Optional[Dict] = None):
        if not PSUTIL_AVAILABLE:
            raise RuntimeError("psutil is required. Install with: pip install psutil")
        self.thresholds = {**DEFAULT_THRESHOLDS, **(thresholds or {})}

    def collect(self) -> Dict:
        """Collect all system metrics and return as a dict."""
        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        swap = psutil.swap_memory()
        net = psutil.net_io_counters()
        boot_time = datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M:%S")

        per_cpu = psutil.cpu_percent(percpu=True)
        disk_partitions = []
        for part in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(part.mountpoint)
                disk_partitions.append({
                    "mountpoint": part.mountpoint,
                    "device": part.device,
                    "total_gb": round(usage.total / 1e9, 2),
                    "used_gb": round(usage.used / 1e9, 2),
                    "free_gb": round(usage.free / 1e9, 2),
                    "pct": usage.percent
                })
            except PermissionError:
                continue

        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "boot_time": boot_time,
            "cpu": {
                "total_pct": cpu,
                "per_core": per_cpu,
                "core_count": psutil.cpu_count(),
                "freq_mhz": round(psutil.cpu_freq().current, 1) if psutil.cpu_freq() else None,
            },
            "ram": {
                "total_gb": round(ram.total / 1e9, 2),
                "used_gb": round(ram.used / 1e9, 2),
                "available_gb": round(ram.available / 1e9, 2),
                "pct": ram.percent,
            },
            "swap": {
                "total_gb": round(swap.total / 1e9, 2),
                "used_gb": round(swap.used / 1e9, 2),
                "pct": swap.percent,
            },
            "disk": {
                "total_gb": round(disk.total / 1e9, 2),
                "used_gb": round(disk.used / 1e9, 2),
                "free_gb": round(disk.free / 1e9, 2),
                "pct": disk.percent,
                "partitions": disk_partitions,
            },
            "network": {
                "bytes_sent_mb": round(net.bytes_sent / 1e6, 2),
                "bytes_recv_mb": round(net.bytes_recv / 1e6, 2),
                "packets_sent": net.packets_sent,
                "packets_recv": net.packets_recv,
                "errors_in": net.errin,
                "errors_out": net.errout,
            }
        }

    def _check_alerts(self, metrics: Dict) -> list:
        """Return list of threshold breach alerts."""
        alerts = []
        checks = {
            "CPU": (metrics["cpu"]["total_pct"], self.thresholds["cpu_pct"], "%"),
            "RAM": (metrics["ram"]["pct"], self.thresholds["ram_pct"], "%"),
            "Disk": (metrics["disk"]["pct"], self.thresholds["disk_pct"], "%"),
            "Swap": (metrics["swap"]["pct"], self.thresholds["swap_pct"], "%"),
        }
        for name, (value, threshold, unit) in checks.items():
            if value >= threshold:
                alerts.append(f"⚠️  {name} at {value}{unit} (threshold: {threshold}{unit})")
        return alerts

    def _status_icon(self, value: float, threshold: float) -> str:
        if value >= threshold:
            return "🔴"
        if value >= threshold * 0.8:
            return "🟡"
        return "🟢"

    def report(self, output_format: str = "table", alert_only: bool = False):
        """Collect and display a system health report."""
        metrics = self.collect()
        alerts = self._check_alerts(metrics)

        if alert_only and not alerts:
            print("✅ All systems within normal thresholds.")
            return

        if output_format == "json":
            metrics["alerts"] = alerts
            print(json.dumps(metrics, indent=2))
            return

        # Table output
        print(f"\n{'─' * 55}")
        print(f"  🖥️  System Health Report — {metrics['timestamp']}")
        print(f"{'─' * 55}")

        cpu = metrics["cpu"]
        ram = metrics["ram"]
        disk = metrics["disk"]
        swap = metrics["swap"]
        net = metrics["network"]

        cpu_icon = self._status_icon(cpu["total_pct"], self.thresholds["cpu_pct"])
        ram_icon = self._status_icon(ram["pct"], self.thresholds["ram_pct"])
        dsk_icon = self._status_icon(disk["pct"], self.thresholds["disk_pct"])
        swp_icon = self._status_icon(swap["pct"], self.thresholds["swap_pct"])

        print(f"\n  {cpu_icon} CPU     : {cpu['total_pct']}%  ({cpu['core_count']} cores @ {cpu['freq_mhz']} MHz)")
        print(f"  {ram_icon} RAM     : {ram['pct']}%  ({ram['used_gb']} GB used / {ram['total_gb']} GB total)")
        print(f"  {dsk_icon} Disk    : {disk['pct']}%  ({disk['used_gb']} GB used / {disk['total_gb']} GB total)")
        print(f"  {swp_icon} Swap    : {swap['pct']}%  ({swap['used_gb']} GB used / {swap['total_gb']} GB total)")

        print(f"\n  🌐 Network I/O:")
        print(f"     Sent     : {net['bytes_sent_mb']} MB  ({net['packets_sent']:,} pkts)")
        print(f"     Received : {net['bytes_recv_mb']} MB  ({net['packets_recv']:,} pkts)")
        if net["errors_in"] or net["errors_out"]:
            print(f"     Errors   : IN={net['errors_in']}  OUT={net['errors_out']}")

        if len(disk["partitions"]) > 1:
            print(f"\n  💾 Disk Partitions:")
            for p in disk["partitions"]:
                p_icon = self._status_icon(p["pct"], self.thresholds["disk_pct"])
                print(f"     {p_icon} {p['mountpoint']:<12} {p['pct']}%  ({p['used_gb']} / {p['total_gb']} GB)")

        if alerts:
            print(f"\n  {'─' * 45}")
            print("  🚨 ALERTS:")
            for alert in alerts:
                print(f"     {alert}")

        print(f"\n  System up since: {metrics['boot_time']}")
        print(f"{'─' * 55}\n")

    def watch(self, interval: int = 10):
        """Continuously monitor and report at set interval."""
        while True:
            self.report()
            time.sleep(interval)
