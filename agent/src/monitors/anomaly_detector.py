from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class AccessProfile:
    user: str
    table: str
    daily_queries_avg: float = 0
    daily_queries_stddev: float = 0
    typical_hours: list[int] = field(default_factory=list)
    typical_row_count: int = 1
    max_row_count_seen: int = 50
    columns_accessed: set[str] = field(default_factory=set)
    source_ips: set[str] = field(default_factory=set)


@dataclass
class Anomaly:
    type: str
    nca_level: int = 1
    deviation: float = 0
    is_new_user: bool = False
    concurrent_anomalies: int = 0
    detail: str = ""


def calculate_risk_score(anomaly: Anomaly) -> int:
    base_scores = {
        "new_accessor": 30,
        "mass_select": 50,
        "off_hours": 20,
        "new_column": 25,
        "frequency": 35,
        "wildcard_select": 40,
        "privilege_escalation": 70,
        "data_export": 70,
        "tenantless_pii_read": 60,
        "sensitive_column_read": 55,
        "pii_table_join": 55,
        "schema_pii_change": 45,
        "export_file_created": 65,
    }
    score = float(base_scores.get(anomaly.type, 20))
    if anomaly.nca_level == 4:
        score *= 2.0
    elif anomaly.nca_level == 3:
        score *= 1.5
    if anomaly.deviation > 10:
        score *= 1.5
    if anomaly.is_new_user:
        score *= 1.3
    if anomaly.concurrent_anomalies > 1:
        score *= 1 + (anomaly.concurrent_anomalies * 0.3)
    return min(int(score), 100)


class AnomalyDetector:
    def __init__(self, profiles: dict[str, AccessProfile] | None = None):
        self._profiles = profiles or {}

    def check_query(
        self,
        user: str,
        table: str,
        row_count: int,
        hour: int,
        columns: list[str],
        source_ip: str,
        nca_level: int = 1,
    ) -> list[Anomaly]:
        profile = self._profiles.get(f"{user}:{table}")
        if profile is None:
            return []

        anomalies: list[Anomaly] = []
        if row_count > profile.max_row_count_seen * 3:
            anomalies.append(
                Anomaly(
                    type="mass_select",
                    nca_level=nca_level,
                    deviation=row_count / max(profile.max_row_count_seen, 1),
                    detail=f"{user} read {row_count} rows",
                )
            )
        if hour not in profile.typical_hours:
            anomalies.append(Anomaly(type="off_hours", nca_level=nca_level, detail=f"hour={hour}"))
        new_cols = set(columns) - profile.columns_accessed
        if new_cols:
            anomalies.append(Anomaly(type="new_column", nca_level=nca_level, detail=str(new_cols)))
        if source_ip not in profile.source_ips:
            anomalies.append(Anomaly(type="new_accessor", nca_level=nca_level, detail=source_ip))

        for anomaly in anomalies:
            anomaly.concurrent_anomalies = len(anomalies) - 1
        return anomalies
