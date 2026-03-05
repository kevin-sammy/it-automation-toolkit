#!/usr/bin/env python3
"""
IT Automation Toolkit
=====================
Author: Kevin Sammy (kevin-sammy)
Description: A modular CLI toolkit for IT infrastructure monitoring,
             incident logging, and system health reporting.
"""

import argparse
import sys
from it_toolkit.monitors.network_monitor import NetworkMonitor
from it_toolkit.monitors.incident_logger import IncidentLogger
from it_toolkit.monitors.system_health import SystemHealthMonitor
from it_toolkit.utils.config import load_config
from it_toolkit.utils.logger import setup_logger

logger = setup_logger("it-toolkit")


def cmd_network(args, config):
    """Run network monitor."""
    hosts = args.hosts or config.get("network", {}).get("hosts", ["8.8.8.8", "1.1.1.1"])
    interval = args.interval or config.get("network", {}).get("interval", 5)
    count = args.count or config.get("network", {}).get("count", 4)

    monitor = NetworkMonitor(hosts=hosts, interval=interval, ping_count=count)

    if args.watch:
        print(f"\n🔁 Watching {len(hosts)} host(s) every {interval}s... Press Ctrl+C to stop.\n")
        try:
            monitor.watch()
        except KeyboardInterrupt:
            print("\n\n⛔ Monitor stopped.")
    else:
        monitor.run_once(output_format=args.format)


def cmd_incident(args, config):
    """Run incident logger."""
    db_path = args.db or config.get("incidents", {}).get("db_path", "incidents.db")
    logger_tool = IncidentLogger(db_path=db_path)

    if args.action == "log":
        if not args.title:
            print("❌ --title is required when logging an incident.")
            sys.exit(1)
        incident_id = logger_tool.log_incident(
            title=args.title,
            severity=args.severity,
            description=args.description or "",
            host=args.host or "unknown"
        )
        print(f"✅ Incident #{incident_id} logged successfully.")

    elif args.action == "list":
        logger_tool.list_incidents(
            severity=args.severity,
            status=args.status,
            limit=args.limit,
            output_format=args.format
        )

    elif args.action == "resolve":
        if not args.id:
            print("❌ --id is required to resolve an incident.")
            sys.exit(1)
        logger_tool.resolve_incident(args.id, notes=args.notes or "")
        print(f"✅ Incident #{args.id} marked as resolved.")

    elif args.action == "export":
        output_file = args.output or "incidents_export.csv"
        logger_tool.export_to_csv(output_file)
        print(f"✅ Incidents exported to {output_file}")

    elif args.action == "stats":
        logger_tool.print_stats()


def cmd_health(args, config):
    """Run system health monitor."""
    thresholds = config.get("health", {}).get("thresholds", {})
    monitor = SystemHealthMonitor(thresholds=thresholds)

    if args.watch:
        interval = args.interval or config.get("health", {}).get("interval", 10)
        print(f"\n🔁 Watching system health every {interval}s... Press Ctrl+C to stop.\n")
        try:
            monitor.watch(interval=interval)
        except KeyboardInterrupt:
            print("\n\n⛔ Health monitor stopped.")
    else:
        monitor.report(output_format=args.format, alert_only=args.alerts_only)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="it-toolkit",
        description="🛠️  IT Automation Toolkit — Network · Incidents · System Health",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  it-toolkit network --hosts 8.8.8.8 192.168.1.1 --watch
  it-toolkit incident log --title "Switch down" --severity high --host 192.168.1.1
  it-toolkit incident list --severity high --format table
  it-toolkit incident resolve --id 3 --notes "Replaced faulty cable"
  it-toolkit incident export --output report.csv
  it-toolkit health --watch --interval 5
  it-toolkit health --alerts-only
        """
    )
    parser.add_argument("--config", default="config.yaml", help="Path to config file (default: config.yaml)")

    subparsers = parser.add_subparsers(dest="command", required=True)

    # ── Network Monitor ──────────────────────────────────────────────────────
    net = subparsers.add_parser("network", help="Ping hosts and check uptime")
    net.add_argument("--hosts", nargs="+", help="Hosts/IPs to monitor")
    net.add_argument("--interval", type=int, help="Seconds between checks (watch mode)")
    net.add_argument("--count", type=int, help="Number of pings per host")
    net.add_argument("--watch", action="store_true", help="Continuously monitor")
    net.add_argument("--format", choices=["table", "json", "csv"], default="table", help="Output format")

    # ── Incident Logger ──────────────────────────────────────────────────────
    inc = subparsers.add_parser("incident", help="Log, list, and resolve IT incidents")
    inc.add_argument("action", choices=["log", "list", "resolve", "export", "stats"])
    inc.add_argument("--title", help="Incident title")
    inc.add_argument("--severity", choices=["low", "medium", "high", "critical"], default="medium")
    inc.add_argument("--description", help="Incident description")
    inc.add_argument("--host", help="Affected host/IP")
    inc.add_argument("--id", type=int, help="Incident ID (for resolve)")
    inc.add_argument("--notes", help="Resolution notes")
    inc.add_argument("--status", choices=["open", "resolved", "all"], default="all")
    inc.add_argument("--limit", type=int, default=20, help="Max records to display")
    inc.add_argument("--output", help="Export output filename")
    inc.add_argument("--db", help="SQLite database path")
    inc.add_argument("--format", choices=["table", "json", "csv"], default="table")

    # ── System Health ─────────────────────────────────────────────────────────
    health = subparsers.add_parser("health", help="Monitor CPU, RAM, and disk usage")
    health.add_argument("--watch", action="store_true", help="Continuously monitor")
    health.add_argument("--interval", type=int, help="Seconds between checks")
    health.add_argument("--alerts-only", action="store_true", help="Only show threshold breaches")
    health.add_argument("--format", choices=["table", "json"], default="table")

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    config = load_config(args.config)

    dispatch = {
        "network": cmd_network,
        "incident": cmd_incident,
        "health": cmd_health,
    }

    dispatch[args.command](args, config)


if __name__ == "__main__":
    main()
