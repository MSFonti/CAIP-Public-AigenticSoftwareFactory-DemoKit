# Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: tests/test_threshold_alerts.py
# Purpose: Acceptance tests for spec 014 with "covers: AC-n" annotations that check_ac_coverage.py reads.
#          The function under test is inlined so that the file runs stand-alone with the Python standard library;
#          in a real repository, import it from the service package instead.
# Guidelines: G-L6-6, G-L4-1
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# spec: 014-maintenance-threshold-alerts
import unittest
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

SUPPRESSION_WINDOW = timedelta(minutes=30)
SLOT_HORIZON = timedelta(hours=72)


@dataclass
class Threshold:
    warning: float
    critical: float


@dataclass
class Alert:
    tenant: str
    asset: str
    metric: str
    severity: str
    raised_at: datetime
    proposed_slot: dict = field(default_factory=dict)


class AlertEngine:
    """Minimal reference behaviour for spec 014 (stand-in for the Scheduling engine module)."""

    def __init__(self, thresholds):
        self.thresholds = thresholds  # {(tenant, asset, metric): Threshold}
        self.alerts = []

    def ingest(self, tenant, asset, metric, value, at):
        limit = self.thresholds.get((tenant, asset, metric))
        if limit is None or value < limit.warning:
            return None
        for alert in self.alerts:
            same_key = (alert.tenant, alert.asset, alert.metric) == (tenant, asset, metric)
            if same_key and at - alert.raised_at < SUPPRESSION_WINDOW:
                return None
        severity = "critical" if value >= limit.critical else "warning"
        alert = Alert(tenant, asset, metric, severity, at)
        if severity == "critical":
            alert.proposed_slot = {"start": at + timedelta(hours=24), "state": "proposed"}
        self.alerts.append(alert)
        return alert

    def list_alerts(self, tenant):
        return [a for a in self.alerts if a.tenant == tenant]


T0 = datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc)
P101 = ("tenant-a", "P-101", "vibration")


class ThresholdAlertTests(unittest.TestCase):
    def setUp(self):
        self.engine = AlertEngine({P101: Threshold(warning=7.1, critical=11.0),
                                   ("tenant-b", "K-7", "vibration"): Threshold(warning=5.0, critical=9.0)})

    def test_warning_alert_on_breach(self):
        # covers: AC-1
        alert = self.engine.ingest(*P101, value=7.4, at=T0)
        self.assertIsNotNone(alert)
        self.assertEqual((alert.asset, alert.metric, alert.severity), ("P-101", "vibration", "warning"))
        self.assertEqual(len(self.engine.alerts), 1)

    def test_no_duplicate_within_suppression_window(self):
        # covers: AC-2
        self.engine.ingest(*P101, value=7.4, at=T0)
        self.engine.ingest(*P101, value=7.9, at=T0 + timedelta(minutes=10))
        self.engine.ingest(*P101, value=8.2, at=T0 + timedelta(minutes=29))
        self.assertEqual(len(self.engine.alerts), 1)

    def test_critical_alert_proposes_slot_but_never_books(self):
        # covers: AC-3
        alert = self.engine.ingest(*P101, value=11.2, at=T0)
        self.assertEqual(alert.severity, "critical")
        self.assertEqual(alert.proposed_slot["state"], "proposed")
        self.assertLessEqual(alert.proposed_slot["start"] - T0, SLOT_HORIZON)

    def test_alerts_are_scoped_to_tenant(self):
        # covers: AC-4
        self.engine.ingest(*P101, value=7.4, at=T0)
        self.engine.ingest("tenant-b", "K-7", "vibration", value=6.0, at=T0)
        self.assertEqual({a.tenant for a in self.engine.list_alerts("tenant-a")}, {"tenant-a"})
        self.assertEqual(len(self.engine.list_alerts("tenant-a")), 1)

    def test_reading_without_threshold_creates_no_alert(self):
        # edge case from the spec; no acceptance criterion
        self.assertIsNone(self.engine.ingest("tenant-a", "P-999", "vibration", value=50.0, at=T0))


if __name__ == "__main__":
    unittest.main()
