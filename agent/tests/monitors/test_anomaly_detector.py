import pytest

from src.monitors.anomaly_detector import Anomaly, AnomalyDetector, AccessProfile, calculate_risk_score


@pytest.fixture
def profile() -> AccessProfile:
    return AccessProfile(
        user="app_user",
        table="customers",
        daily_queries_avg=48500,
        daily_queries_stddev=3200,
        typical_hours=list(range(8, 18)),
        typical_row_count=1,
        max_row_count_seen=50,
        columns_accessed={"phone", "email", "full_name"},
        source_ips={"10.0.1.5"},
    )


def test_mass_select_detected(profile):
    anomalies = AnomalyDetector({"app_user:customers": profile}).check_query("app_user", "customers", 37200, 10, ["phone"], "10.0.1.5", 3)
    assert "mass_select" in [a.type for a in anomalies]


def test_off_hours_detected(profile):
    anomalies = AnomalyDetector({"app_user:customers": profile}).check_query("app_user", "customers", 1, 3, ["phone"], "10.0.1.5", 3)
    assert "off_hours" in [a.type for a in anomalies]


def test_new_column_detected(profile):
    anomalies = AnomalyDetector({"app_user:customers": profile}).check_query("app_user", "customers", 1, 10, ["national_id"], "10.0.1.5", 4)
    assert "new_column" in [a.type for a in anomalies]


def test_new_accessor_detected(profile):
    anomalies = AnomalyDetector({"app_user:customers": profile}).check_query("app_user", "customers", 1, 10, ["phone"], "10.0.1.99", 3)
    assert "new_accessor" in [a.type for a in anomalies]


def test_no_anomaly_for_normal_query(profile):
    anomalies = AnomalyDetector({"app_user:customers": profile}).check_query("app_user", "customers", 1, 10, ["phone"], "10.0.1.5", 3)
    assert len(anomalies) == 0


def test_risk_score_mass_select():
    score = calculate_risk_score(Anomaly(type="mass_select", nca_level=4, deviation=744))
    assert score >= 81


def test_risk_score_off_hours_low():
    score = calculate_risk_score(Anomaly(type="off_hours", nca_level=2, deviation=1))
    assert score <= 30


def test_risk_score_capped_at_100():
    score = calculate_risk_score(Anomaly(type="privilege_escalation", nca_level=4, deviation=100, is_new_user=True, concurrent_anomalies=3))
    assert score == 100
