# 🛠️ IT Automation Toolkit

> A modular, CLI-first Python toolkit for IT infrastructure monitoring, incident tracking, and system health reporting.

[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey?style=flat-square)](https://github.com/kevin-sammy/it-automation-toolkit)

Built from 7+ years of real-world IT infrastructure experience — covering the three most time-consuming parts of daily IT operations:

| Module | What it does |
|---|---|
| `network` | Ping hosts, track latency & packet loss, watch for outages |
| `incident` | Log, resolve & export IT incidents to SQLite + CSV |
| `health` | Monitor CPU, RAM, disk, swap & network I/O with alerts |

---

## 📦 Installation

```bash
git clone https://github.com/kevin-sammy/it-automation-toolkit.git
cd it-automation-toolkit
pip install -r requirements.txt
```

---

## 🚀 Quick Start

```bash
# Check if key hosts are reachable
python main.py network --hosts 8.8.8.8 192.168.1.1

# Watch network continuously every 10 seconds
python main.py network --hosts 8.8.8.8 --watch --interval 10

# Log a critical incident
python main.py incident log --title "Core switch unresponsive" --severity critical --host 192.168.1.1

# List all open high/critical incidents
python main.py incident list --severity high --status open

# Resolve an incident
python main.py incident resolve --id 3 --notes "Replaced faulty SFP module"

# Export all incidents to CSV
python main.py incident export --output monthly_report.csv

# Incident statistics dashboard
python main.py incident stats

# Full system health report
python main.py health

# Watch system health with 5s refresh
python main.py health --watch --interval 5

# Only show alerts (threshold breaches)
python main.py health --alerts-only
```

---

## ⚙️ Configuration

Copy and edit `config.yaml` to customise hosts, thresholds, and intervals:

```yaml
network:
  hosts:
    - 8.8.8.8
    - 192.168.1.1    # Your gateway
  interval: 10
  count: 4

health:
  thresholds:
    cpu_pct: 85
    ram_pct: 90
    disk_pct: 90
```

Pass a custom config with `--config`:

```bash
python main.py --config /etc/it-toolkit/prod.yaml health --watch
```

---

## 📁 Project Structure

```
it-automation-toolkit/
├── main.py                          # CLI entry point (argparse)
├── config.yaml                      # Default configuration
├── requirements.txt
├── setup.py
└── it_toolkit/
    ├── monitors/
    │   ├── network_monitor.py       # Ping & uptime checker
    │   ├── incident_logger.py       # SQLite incident tracker
    │   └── system_health.py        # CPU/RAM/disk monitor
    └── utils/
        ├── config.py               # YAML config loader
        └── logger.py               # Centralised logging
```

---

## 📊 Sample Output

**Network Monitor**
```
HOST                 STATUS         AVG (ms)     MIN      MAX      LOSS %
────────────────────────────────────────────────────────────────────────
8.8.8.8              🟢 UP          12.4         10.1     15.2     0.0
192.168.1.1          🟢 UP          1.2          0.9      1.5      0.0
10.0.0.5             🔴 DOWN        N/A          N/A      N/A      100.0
```

**System Health**
```
───────────────────────────────────────────────────
  🖥️  System Health Report — 2026-03-05 09:00:00
───────────────────────────────────────────────────
  🟢 CPU    : 23.4%  (8 cores @ 2400.0 MHz)
  🟢 RAM    : 61.2%  (9.8 GB used / 16.0 GB total)
  🟢 Disk   : 45.0%  (225.0 GB used / 500.0 GB total)
  🟢 Swap   : 0.0%   (0.0 GB used / 2.0 GB total)
```

---

## 🧰 Tech Stack

- **Python 3.8+** — core language
- **psutil** — cross-platform system metrics
- **SQLite3** — zero-config incident database (stdlib)
- **PyYAML** — config file parsing
- **argparse** — CLI interface (stdlib)
- **subprocess** — native ping execution

---

## 👤 Author

**Kevin Sammy**
- 📧 kmwendwa@bu.edu
- 🎓 MS Software Engineering, Boston University
- 🏅 CCNA | CompTIA Network+ | Azure AZ-900

---

## 📄 License

MIT — free to use, modify, and distribute.
