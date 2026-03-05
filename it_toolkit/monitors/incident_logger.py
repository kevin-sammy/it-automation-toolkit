"""
incident_logger.py
------------------
SQLite-backed IT incident tracking system with severity levels,
status management, CSV export, and statistics reporting.
"""

import sqlite3
import csv
import json
from datetime import datetime
from typing import Optional, List, Dict
from it_toolkit.utils.logger import setup_logger

logger = setup_logger("incident-logger")

SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3, "critical": 4}
SEVERITY_ICONS = {"low": "🔵", "medium": "🟡", "high": "🟠", "critical": "🔴"}
STATUS_ICONS = {"open": "🔓", "resolved": "✅"}


class IncidentLogger:
    """
    Log, track, and resolve IT incidents in a local SQLite database.

    Usage:
        logger = IncidentLogger(db_path="incidents.db")
        id = logger.log_incident("Server down", severity="high", host="192.168.1.10")
        logger.resolve_incident(id, notes="Rebooted server")
        logger.list_incidents(severity="high")
        logger.export_to_csv("report.csv")
    """

    def __init__(self, db_path: str = "incidents.db"):
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Create incidents table if it doesn't exist."""
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS incidents (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    title       TEXT NOT NULL,
                    description TEXT DEFAULT '',
                    severity    TEXT NOT NULL DEFAULT 'medium',
                    status      TEXT NOT NULL DEFAULT 'open',
                    host        TEXT DEFAULT 'unknown',
                    created_at  TEXT NOT NULL,
                    resolved_at TEXT,
                    notes       TEXT DEFAULT ''
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_severity ON incidents(severity)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON incidents(status)")
            conn.commit()
        logger.debug(f"Database initialised at {self.db_path}")

    def log_incident(
        self,
        title: str,
        severity: str = "medium",
        description: str = "",
        host: str = "unknown"
    ) -> int:
        """Log a new incident. Returns the new incident ID."""
        if severity not in SEVERITY_ORDER:
            raise ValueError(f"Invalid severity '{severity}'. Choose: {list(SEVERITY_ORDER.keys())}")

        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            cursor = conn.execute(
                """INSERT INTO incidents (title, description, severity, status, host, created_at)
                   VALUES (?, ?, ?, 'open', ?, ?)""",
                (title, description, severity, host, created_at)
            )
            conn.commit()
            incident_id = cursor.lastrowid

        logger.info(f"Incident #{incident_id} logged: [{severity.upper()}] {title} @ {host}")
        return incident_id

    def resolve_incident(self, incident_id: int, notes: str = "") -> bool:
        """Mark an incident as resolved."""
        resolved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._connect() as conn:
            cursor = conn.execute(
                """UPDATE incidents SET status='resolved', resolved_at=?, notes=?
                   WHERE id=? AND status='open'""",
                (resolved_at, notes, incident_id)
            )
            conn.commit()
            if cursor.rowcount == 0:
                logger.warning(f"Incident #{incident_id} not found or already resolved.")
                return False

        logger.info(f"Incident #{incident_id} resolved.")
        return True

    def list_incidents(
        self,
        severity: Optional[str] = None,
        status: str = "all",
        limit: int = 20,
        output_format: str = "table"
    ):
        """Display incidents filtered by severity and/or status."""
        query = "SELECT * FROM incidents WHERE 1=1"
        params: List = []

        if severity and severity != "all":
            query += " AND severity = ?"
            params.append(severity)
        if status and status != "all":
            query += " AND status = ?"
            params.append(status)

        query += " ORDER BY CASE severity WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END, created_at DESC"
        query += f" LIMIT {limit}"

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()

        if not rows:
            print("📭 No incidents found matching the criteria.")
            return

        incidents = [dict(r) for r in rows]

        if output_format == "json":
            print(json.dumps(incidents, indent=2))
        elif output_format == "csv":
            keys = incidents[0].keys()
            print(",".join(keys))
            for inc in incidents:
                print(",".join(str(v or "") for v in inc.values()))
        else:
            self._print_table(incidents)

    def _print_table(self, incidents: List[Dict]):
        header = f"{'ID':<5} {'SEV':<10} {'STATUS':<12} {'HOST':<18} {'TITLE':<30} {'CREATED':<20}"
        print(header)
        print("─" * len(header))
        for inc in incidents:
            sev_icon = SEVERITY_ICONS.get(inc["severity"], "⚪")
            sta_icon = STATUS_ICONS.get(inc["status"], "❓")
            print(
                f"{str(inc['id']):<5} "
                f"{sev_icon + ' ' + inc['severity']:<10} "
                f"{sta_icon + ' ' + inc['status']:<12} "
                f"{str(inc['host']):<18} "
                f"{str(inc['title'])[:28]:<30} "
                f"{str(inc['created_at']):<20}"
            )

    def export_to_csv(self, output_path: str = "incidents_export.csv"):
        """Export all incidents to a CSV file."""
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM incidents ORDER BY created_at DESC").fetchall()

        if not rows:
            print("📭 No incidents to export.")
            return

        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows([dict(r) for r in rows])

        logger.info(f"Exported {len(rows)} incidents to {output_path}")

    def print_stats(self):
        """Print incident summary statistics."""
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
            open_count = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='open'").fetchone()[0]
            resolved_count = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='resolved'").fetchone()[0]
            by_severity = conn.execute(
                "SELECT severity, COUNT(*) as count FROM incidents GROUP BY severity"
            ).fetchall()
            avg_resolution = conn.execute("""
                SELECT AVG((julianday(resolved_at) - julianday(created_at)) * 24)
                FROM incidents WHERE status='resolved' AND resolved_at IS NOT NULL
            """).fetchone()[0]

        print(f"\n{'─' * 40}")
        print("  📊 Incident Statistics")
        print(f"{'─' * 40}")
        print(f"  Total incidents  : {total}")
        print(f"  Open             : {open_count}")
        print(f"  Resolved         : {resolved_count}")
        if avg_resolution:
            print(f"  Avg resolution   : {avg_resolution:.1f} hours")
        print(f"\n  By Severity:")
        for row in by_severity:
            icon = SEVERITY_ICONS.get(row["severity"], "⚪")
            print(f"    {icon} {row['severity']:<10}: {row['count']}")
        print(f"{'─' * 40}\n")
