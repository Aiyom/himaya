from src.monitors.alert_pipeline import AlertPipeline
from src.monitors.anomaly_detector import Anomaly


def test_severity_from_score():
    pipeline = AlertPipeline()
    assert pipeline.score_to_severity(10) == "info"
    assert pipeline.score_to_severity(40) == "warning"
    assert pipeline.score_to_severity(70) == "high"
    assert pipeline.score_to_severity(90) == "critical"


def test_deduplication():
    pipeline = AlertPipeline()
    anomaly = Anomaly(type="mass_select", nca_level=3)
    assert pipeline.is_duplicate(anomaly) is False
    pipeline.record_seen(anomaly)
    assert pipeline.is_duplicate(anomaly) is True


def test_dedup_different_types():
    pipeline = AlertPipeline()
    a1 = Anomaly(type="mass_select", nca_level=3)
    a2 = Anomaly(type="off_hours", nca_level=3)
    pipeline.record_seen(a1)
    assert pipeline.is_duplicate(a2) is False


def test_build_monitor_event():
    event = AlertPipeline(agent_id="agent-001").build_event(
        Anomaly(type="mass_select", nca_level=4, deviation=100, detail="dev_mike read 37200 rows"),
        risk_score=85,
    )
    assert event.agent_id == "agent-001"
    assert event.event_type == "mass_select"
    assert event.severity == "critical"
    assert event.risk_score == 85
