"""
tests/test_incident_logger.py
------------------------------
Unit tests for the IncidentLogger module.
"""

import os
import pytest
from it_toolkit.monitors.incident_logger import IncidentLogger

TEST_DB = "/tmp/test_incidents.db"


@pytest.fixture(autouse=True)
def clean_db():
    yield
    if os.path.exists(TEST_DB):
        os.remove(TEST_DB)


def get_logger():
    return IncidentLogger(db_path=TEST_DB)


def test_log_incident_returns_id():
    logger = get_logger()
    id1 = logger.log_incident("Switch down", severity="high", host="192.168.1.1")
    id2 = logger.log_incident("Server slow", severity="medium", host="10.0.0.5")
    assert id1 == 1
    assert id2 == 2


def test_invalid_severity_raises():
    logger = get_logger()
    with pytest.raises(ValueError):
        logger.log_incident("Test", severity="extreme")


def test_resolve_incident():
    logger = get_logger()
    inc_id = logger.log_incident("Router reboot", severity="critical")
    result = logger.resolve_incident(inc_id, notes="Rebooted remotely")
    assert result is True


def test_resolve_nonexistent_returns_false():
    logger = get_logger()
    result = logger.resolve_incident(999)
    assert result is False


def test_export_to_csv(tmp_path):
    logger = get_logger()
    logger.log_incident("Disk full", severity="high", host="fileserver01")
    output = str(tmp_path / "export.csv")
    logger.export_to_csv(output)
    assert os.path.exists(output)
    with open(output) as f:
        lines = f.readlines()
    assert len(lines) == 2  # header + 1 row
    assert "Disk full" in lines[1]
